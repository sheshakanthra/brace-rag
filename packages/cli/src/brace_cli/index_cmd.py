"""``brace index build | export | load | alias | status`` (docs/05 §6)."""

from pathlib import Path
from typing import Annotated

import typer

from brace_cli import runtime
from brace_cli.paths import RepoPaths
from brace_rag.index.artifact import export_collection, load_artifact
from brace_rag.index.build import build_index
from brace_rag.index.embed import DEFAULT_MODEL, EmbeddingCache
from brace_rag.index.qdrant_store import ALIAS, alias_target, describe, set_alias
from brace_rag.ingest.pipeline import load_chunks

RootOption = Annotated[
    Path | None,
    typer.Option("--root", help="Repo root (default: search upward from the current folder)."),
]
MAX_ARTIFACT_MB = 50  # rag rule: data/index/ is committed only if every file is under 50 MB


def _mb(n: int) -> str:
    return f"{n / 1_000_000:.2f} MB"


def build(
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
    dense_only: Annotated[bool, typer.Option(help="Skip the sparse vectors.")] = False,
    alias: Annotated[
        bool, typer.Option(help="Point the `chunks` alias at the new collection.")
    ] = True,
) -> None:
    """Embed data/processed/chunks.jsonl and build a Qdrant collection (blue/green)."""
    paths = RepoPaths.resolve(root)
    if not paths.chunks.exists():
        typer.echo(f"{paths.rel(paths.chunks)} not found: run `make ingest` first.", err=True)
        raise typer.Exit(1)
    chunks = load_chunks(paths.chunks)
    embedder = runtime.make_embedder(model)
    cache = EmbeddingCache(paths.embedding_cache_dir, embedder.model_id)
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        res = build_index(
            client, chunks, embedder, cache, use_sparse=not dense_only, swap_alias=alias
        )
    typer.echo(
        f"built {res.collection}: {res.count} chunks "
        f"({res.embedded} embedded, {res.cached} from cache) in {res.seconds:.1f}s"
    )
    if res.alias_set:
        typer.echo(f"alias {ALIAS} -> {res.collection} (previous: {res.alias_previous or 'none'})")


def export(
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    collection: Annotated[
        str | None, typer.Option(help="Collection to export (default: the `chunks` alias target).")
    ] = None,
    out: Annotated[Path | None, typer.Option(help="Output folder (default: data/index).")] = None,
) -> None:
    """Write data/index/{chunks.parquet,meta.json} from a collection."""
    paths = RepoPaths.resolve(root)
    out_dir = out or paths.index_dir
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        name = collection or alias_target(client)
        if not name:
            typer.echo(
                "no collection given and no `chunks` alias: run `brace index build`.", err=True
            )
            raise typer.Exit(1)
        res = export_collection(client, name, out_dir)
    typer.echo(f"exported {name}: {res.count} points")
    too_big = False
    for p, size in ((res.parquet, res.parquet_bytes), (res.meta, res.meta_bytes)):
        flag = size > MAX_ARTIFACT_MB * 1_000_000
        too_big |= flag
        typer.echo(
            f"  {paths.rel(p)}  {_mb(size)}{'  OVER 50 MB: ask about Git LFS' if flag else ''}"
        )
    if too_big:
        raise typer.Exit(2)


def load(
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    index_dir: Annotated[
        Path | None, typer.Option(help="Artifact folder (default: data/index).")
    ] = None,
    collection: Annotated[
        str | None, typer.Option(help="Target collection (default: the name in meta.json).")
    ] = None,
    alias: Annotated[bool, typer.Option(help="Point the `chunks` alias at it.")] = True,
) -> None:
    """Rebuild a collection from the data/index artifact (production path: no embedding)."""
    paths = RepoPaths.resolve(root)
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        meta, name = load_artifact(client, index_dir or paths.index_dir, collection)
        previous = set_alias(client, name) if alias else None
    typer.echo(f"loaded {name}: {meta.count} points ({meta.model_id}, sparse={meta.has_sparse})")
    if alias:
        typer.echo(f"alias {ALIAS} -> {name} (previous: {previous or 'none'})")


def alias_cmd(
    to: Annotated[str, typer.Option("--to", help="Collection the `chunks` alias should point at.")],
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
) -> None:
    """Blue/green swap: point the `chunks` alias at another collection."""
    paths = RepoPaths.resolve(root)
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        try:
            previous = set_alias(client, to)
        except KeyError as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(1) from exc
    typer.echo(f"alias {ALIAS} -> {to} (previous: {previous or 'none'})")


def status(
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
) -> None:
    """List collections, their sizes and the alias target."""
    paths = RepoPaths.resolve(root)
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        target = alias_target(client)
        names = sorted(c.name for c in client.get_collections().collections)
        for name in names:
            count, model, sparse = describe(client, name)
            mark = f"  <- {ALIAS}" if name == target else ""
            typer.echo(f"{name:40} {count:6} points  {model or '?'}  sparse={sparse}{mark}")
        if not names:
            typer.echo("no collections")
