# Environment check (Phase 00 · task 00.1)

Checked 2026-12-02 on the developer machine. **Native Windows, not WSL** (see ADR-013). Commands were run
from Git Bash; Linux-only commands from the phase file were replaced with Windows equivalents (noted).

## Machine
| Item | Value | How checked |
|---|---|---|
| OS | Windows 11 Home Single Language, 10.0.26300 (build 26300), x64 | `systeminfo` (replaces `/etc/os-release`) |
| CPU | Intel64 Family 6 Model 154 (12th-gen class), **16 logical CPUs** | `nproc` → 16; Python `platform` |
| RAM | **16 GB** total (16,077 MB); ~2.0 GB free at check time | `systeminfo`, `/proc/meminfo` (replaces `free -h`) |
| GPU | No NVIDIA GPU: `nvidia-smi` not present. CPU-only, as planned | `nvidia-smi` lookup |
| Docker VM | 16 CPUs, 9.7 GiB memory available to containers | `docker info` |

16 GB host RAM with ~2 GB free is tight for Phase 02/03 (bge-m3 ≈ 2.3 GB + reranker ≈ 2.3 GB fp32 + Docker
VM). Close other heavy apps during embedding runs.

## Toolchain
| Tool | Version | Status |
|---|---|---|
| Python (system) | 3.14.0 | present, **not used** |
| Python (project) | **3.12.13**, uv-managed via `.python-version` | ✅ |
| uv | 0.11.30 | ✅ |
| node | v24.21.0 | ✅ |
| pnpm | 12.25.1 | ✅ |
| docker | 28.3.3 (Docker Desktop, daemon running) | ✅ |
| docker compose | v2.39.2-desktop.1 | ✅ |
| **make** | **not installed** (`make: command not found`) | ❌ → install below |
| tesseract | v5.5.3.20260724 (`C:\Program Files\Tesseract-OCR`) | ✅ |
| tesseract langs | `eng`, `osd`, `script/Tamil` + 37 other scripts | ⚠️ **`tam` missing** → install below |
| git | Git for Windows (Git Bash) | ✅ |

`script/Tamil` is a script-level model, not the `tam` language model the plan requires.

## Ollama
- Host: `curl -s localhost:11434/api/tags` → **reachable**. Installed model: `qwen2.5:3b-instruct`
  (3.1B, Q4_K_M, 32k context).
- From containers: verified from the `qdrant` container over `/dev/tcp` →
  `GET http://host.docker.internal:11434/api/tags` → **HTTP 200** with the same model list.
  Use `OLLAMA_BASE_URL=http://host.docker.internal:11434/v1` inside containers (already set in
  `docker-compose.yml` for the `api` service).
- KICKOFF suggests a stronger multilingual fallback model (e.g. `gemma3:4b`, which fits 16 GB RAM).
  `qwen2.5:3b` is small for Tamil generation; optional pull below.

## Local network notes
- **Port 8000 is already in use** on `0.0.0.0` and `[::1]` by `com.docker.backend.exe` / `wslrelay.exe`
  (another Docker container or WSL app on this machine publishes 8000). Our dev API still binds
  `127.0.0.1:8000`, so use `http://127.0.0.1:8000`; `http://localhost:8000` reaches the **other** app.
  To avoid confusion, stop that app or run ours on another port: `make dev-api API_PORT=8010`.
- `localhost` resolves to `::1` first on Windows. Calls to Docker services published on IPv4 (Qdrant)
  took ~1.3 s extra, so `.env.example` uses `127.0.0.1`.

## 🧑 Install commands for the human (Claude did not run these)
1. **GNU make** (user scope, no admin), then open a new Git Bash:
   ```powershell
   winget install --id ezwinports.make -e
   ```
   Run `make` from **Git Bash** (the Makefile uses bash). Alternative, admin PowerShell:
   `choco install make`.
2. **Tesseract Tamil language pack**, in an **admin** PowerShell:
   ```powershell
   Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata/raw/main/tam.traineddata" -OutFile "C:\Program Files\Tesseract-OCR\tessdata\tam.traineddata"
   tesseract --list-langs
   ```
   `--list-langs` must then show `tam`. If Phase 02 OCR quality is low, swap in the `tessdata_best`
   model (same command with `tessdata_best` in the URL).
3. *(Optional)* a better multilingual Ollama fallback: `ollama pull gemma3:4b`.
