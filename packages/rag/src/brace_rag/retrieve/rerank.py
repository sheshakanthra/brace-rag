"""Cross-encoder rerankers (docs/05 §7). Queries are not reranked in production (ADR-025); Phase 08
retries bge-reranker-v2-m3 as ONNX int8 (:class:`OnnxReranker`). Scores are in 0..1 (sigmoid)."""

import math
import re
from collections.abc import Sequence
from typing import Any, Protocol

DEFAULT_RERANKER = "BAAI/bge-reranker-v2-m3"


class Reranker(Protocol):
    """Scores (query, passage) pairs; higher is more relevant, range 0..1."""

    @property
    def model_id(self) -> str: ...

    def score(self, query: str, passages: Sequence[str]) -> list[float]: ...


class FakeReranker:
    """Deterministic token-overlap reranker for tests: share of query tokens found in the passage,
    squashed into 0..1."""

    model_id = "fake/overlap-reranker"

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        q = set(re.findall(r"\w+", query.casefold()))
        out: list[float] = []
        for p in passages:
            words = set(re.findall(r"\w+", p.casefold()))
            share = len(q & words) / len(q) if q else 0.0
            out.append(1 / (1 + math.exp(-8 * (share - 0.5))))
        return out


class BGEReranker:  # pragma: no cover - needs the model; covered by `slow` tests
    """``BAAI/bge-reranker-v2-m3`` via FlagEmbedding, ``normalize=True`` (sigmoid -> 0..1)."""

    def __init__(
        self, model_id: str = DEFAULT_RERANKER, batch_size: int = 8, max_length: int = 1024
    ) -> None:
        import torch
        from FlagEmbedding import FlagReranker

        from brace_rag.index.embed import local_model_path

        gpu = torch.cuda.is_available()
        self._model = FlagReranker(
            local_model_path(model_id), use_fp16=gpu, devices="cuda:0" if gpu else "cpu"
        )
        self.model_id = model_id
        self._batch = batch_size
        self._max_length = max_length

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        if not passages:
            return []
        scores: Any = self._model.compute_score(
            [(query, p) for p in passages],
            batch_size=self._batch,
            max_length=self._max_length,
            normalize=True,
        )
        if isinstance(scores, float):
            return [scores]
        return [float(s) for s in scores]


class CrossEncoderReranker:  # pragma: no cover - bake-off only; needs model downloads
    """A sentence-transformers ``CrossEncoder`` (offline experiments).

    Models that need ``trust_remote_code`` are never loaded (ADR-025).

    Raw logits are squashed with a sigmoid so the confidence scale matches :class:`BGEReranker`.
    """

    def __init__(self, model_id: str, max_length: int = 1024):
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(
            model_id, device="cpu", max_length=max_length, trust_remote_code=False
        )
        self.model_id = model_id

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        if not passages:
            return []
        logits = self._model.predict([(query, p) for p in passages], batch_size=8)
        return [1 / (1 + math.exp(-float(x))) for x in logits]


ONNX_DIR = "var/models/bge-reranker-v2-m3-onnx-int8"  # export output (gitignored)


def export_onnx_int8(
    out_dir: str = ONNX_DIR, model_id: str = DEFAULT_RERANKER
) -> str:  # pragma: no cover - needs the model and the `rerank-onnx` extra
    """Export ``model_id`` to ONNX (fp32), then quantize its weights to int8 (dynamic quantization,
    Phase 08.7). Returns the path of ``model.int8.onnx``. The model needs no remote code
    (XLM-RoBERTa); ``trust_remote_code`` stays False (ADR-025)."""
    import shutil
    from pathlib import Path

    import torch
    from onnxruntime.quantization import QuantType, quantize_dynamic
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    from brace_rag.index.embed import local_model_path

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    source = local_model_path(model_id)
    tokenizer = AutoTokenizer.from_pretrained(source, trust_remote_code=False)
    model = AutoModelForSequenceClassification.from_pretrained(source, trust_remote_code=False)
    model.eval()
    sample = tokenizer([("query", "passage")], return_tensors="pt", padding=True)
    work = out / "fp32"  # the fp32 graph plus one external file per tensor (2+ GB), deleted below
    work.mkdir(exist_ok=True)
    fp32 = work / "model.onnx"
    with torch.no_grad():
        torch.onnx.export(
            model,
            (sample["input_ids"], sample["attention_mask"]),
            str(fp32),
            input_names=["input_ids", "attention_mask"],
            output_names=["logits"],
            dynamic_axes={
                "input_ids": {0: "batch", 1: "seq"},
                "attention_mask": {0: "batch", 1: "seq"},
                "logits": {0: "batch"},
            },
            opset_version=17,
            dynamo=False,
        )
    int8 = out / "model.int8.onnx"
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)
    tokenizer.save_pretrained(out)
    shutil.rmtree(work)
    return str(int8)


class OnnxReranker:  # pragma: no cover - needs the exported model and the `rerank-onnx` extra
    """bge-reranker-v2-m3 as ONNX int8 on onnxruntime (CPU), batched, ``max_length`` 512, sigmoid
    scores like :class:`BGEReranker`. ``threads``: 2 on the target VM."""

    def __init__(
        self,
        model_dir: str = ONNX_DIR,
        batch_size: int = 16,
        max_length: int = 512,
        threads: int = 2,
    ) -> None:
        from pathlib import Path

        import onnxruntime as ort
        from transformers import AutoTokenizer

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        path = Path(model_dir) / "model.int8.onnx"
        self._session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
        self._tokenizer = AutoTokenizer.from_pretrained(model_dir, trust_remote_code=False)
        self._batch = batch_size
        self._max_length = max_length
        self.model_id = f"{DEFAULT_RERANKER}@onnx-int8"

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        out: list[float] = []
        for start in range(0, len(passages), self._batch):
            batch = [(query, p) for p in passages[start : start + self._batch]]
            enc = self._tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=self._max_length,
                return_tensors="np",
            )
            # onnxruntime's stubs type run() results loosely: here a (batch, 1) float array.
            result: Sequence[Any] = self._session.run(
                ["logits"],
                {
                    "input_ids": enc["input_ids"].astype("int64"),
                    "attention_mask": enc["attention_mask"].astype("int64"),
                },
            )
            out += [1 / (1 + math.exp(-float(x))) for x in result[0].reshape(-1)]
        return out
