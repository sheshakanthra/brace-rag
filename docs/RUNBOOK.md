# RUNBOOK: run BRACE in production ($0)

This runbook covers BRACE on one Oracle Cloud Always Free Ampere A1 VM (2 OCPU / 12 GB, arm64). The VM
runs Docker Compose with Caddy (TLS, static site), the API and Qdrant. A free DuckDNS name points at it.
The design is in `docs/10-DEPLOYMENT.md`; this file has the commands.

Conventions:
- `laptop$` is your machine: WSL (recommended) or Git Bash, in the repo root.
- `vm$` is the VM, as user `ubuntu`, in `~/brace`.
- `C` is shorthand for the compose command on the VM. Set it in each new shell:
  ```bash
  vm$ cd ~/brace && C="docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env"
  ```
- Secrets live only in `deploy/.env` on the VM. They never go in git, chat or logs.

| Section | When |
|---|---|
| [1. Provision the VM](#1-provision-the-oracle-a1-vm) | once |
| [2. Prepare the host](#2-prepare-the-host) | once |
| [3. DuckDNS](#3-duckdns-name-and-ip-updater) | once |
| [4. Server secrets](#4-server-secrets-deployenv) | once, and on key rotation |
| [5. First deploy](#5-first-deploy) | once |
| [6. Monitoring](#6-monitoring) | once |
| [7. Routine deploys](#7-routine-deploys-code-corpus-rules-index) | every release |
| [8. Rollback](#8-rollback) | when a deploy goes wrong |
| [9. Backup and restore](#9-backup-and-restore) | weekly cron, plus a drill |
| [10. Incident switches](#10-incident-switches) | during an incident |
| [11. Key rotation](#11-key-rotation) | on a leak, or yearly |
| [12. Troubleshooting](#12-troubleshooting) | when something is off |

---

## 1. Provision the Oracle A1 VM
1. Sign up at <https://signup.cloud.oracle.com>. Pick a **home region** near your users, such as India
   South (Hyderabad) or India West (Mumbai). You cannot change it later. A card is checked at sign-up but
   Always Free resources are not charged. Keep the account on Always Free and do not upgrade it to Pay As
   You Go unless you mean to.
2. Make an SSH key on your laptop, if you have none:
   ```bash
   laptop$ ssh-keygen -t ed25519 -f ~/.ssh/brace_oci -C brace-vm
   ```
3. Console → **Compute → Instances → Create instance**:
   - Image: **Canonical Ubuntu 24.04** (the aarch64 build is picked automatically for A1).
   - Shape: **Ampere → VM.Standard.A1.Flex**, **2 OCPU, 12 GB** memory.
   - Networking: create a new VCN with a public subnet, and **assign a public IPv4 address**.
   - SSH keys: paste `~/.ssh/brace_oci.pub`.
   - Boot volume: the default (about 47 GB) is enough. Always Free covers 200 GB of block storage in all.
   - "Out of capacity" is common for A1. Try another availability domain, or retry later.
4. Note the public IP. Optional but recommended: Networking → the instance's VNIC → IPv4 → edit, and make
   the IP **reserved** so it survives a stop/start.
5. Log in:
   ```bash
   laptop$ ssh -i ~/.ssh/brace_oci ubuntu@<vm-ip>
   ```
   Add a block to `~/.ssh/config` so `ssh brace` and `make deploy HOST=brace` work:
   ```
   Host brace
       HostName <vm-ip>
       User ubuntu
       IdentityFile ~/.ssh/brace_oci
   ```

### 1a. Open ports 80 and 443 in the VCN
Console → Networking → Virtual cloud networks → your VCN → **Security Lists → Default Security List →
Add Ingress Rules**. Add each:

| Source CIDR | Protocol | Destination port | Why |
|---|---|---|---|
| `0.0.0.0/0` | TCP | 80 | Let's Encrypt HTTP challenge, redirect to HTTPS |
| `0.0.0.0/0` | TCP | 443 | HTTPS |
| `0.0.0.0/0` | UDP | 443 | HTTP/3 (optional) |

Port 22 is already open. To limit SSH to your own IP, edit that rule's source CIDR.

### 1b. Open them on the host too
Oracle's Ubuntu images ship iptables rules that reject everything except SSH. The VCN rule alone is not
enough. Insert the accept rules **before** the final REJECT and save them:
```bash
vm$ sudo iptables -L INPUT --line-numbers      # note the line number of the REJECT rule (often 5 or 6)
vm$ sudo iptables -I INPUT 5 -m state --state NEW -p tcp --dport 80 -j ACCEPT
vm$ sudo iptables -I INPUT 5 -m state --state NEW -p tcp --dport 443 -j ACCEPT
vm$ sudo iptables -I INPUT 5 -m state --state NEW -p udp --dport 443 -j ACCEPT
vm$ sudo netfilter-persistent save               # survives reboots (/etc/iptables/rules.v4)
```
Use the REJECT rule's line number in place of `5`. Do not run `ufw enable` on top of this, because the two
fight each other. Docker adds its own forwarding rules for published ports. That is expected.

## 2. Prepare the host
Install the Docker Engine and Compose plugin from Docker's apt repository (docs.docker.com/engine/install/ubuntu):
```bash
vm$ sudo apt-get update && sudo apt-get -y upgrade
vm$ sudo apt-get install -y ca-certificates curl rsync
vm$ sudo install -m 0755 -d /etc/apt/keyrings
vm$ sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
vm$ sudo chmod a+r /etc/apt/keyrings/docker.asc
vm$ echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
vm$ sudo apt-get update
vm$ sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
vm$ sudo usermod -aG docker ubuntu && exit       # log in again so the group applies
laptop$ ssh brace
vm$ docker run --rm hello-world && docker compose version
```
Turn on security updates and automatic reboots at a quiet hour:
```bash
vm$ sudo apt-get install -y unattended-upgrades
vm$ sudo dpkg-reconfigure -plow unattended-upgrades          # answer Yes
vm$ echo 'Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "03:30";' | sudo tee /etc/apt/apt.conf.d/52brace-reboot
```
Every container has `restart: unless-stopped`, so the stack comes back after a reboot.

There is **no Ollama on the VM**. 12 GB does not fit bge-m3, the reranker and a useful local LLM side by
side. The answer chains use the Gemini and Groq free tiers. When both are out, the app answers in
sources-only mode (docs/09 §7).

## 3. DuckDNS name and IP updater
1. Sign in at <https://www.duckdns.org>, add a subdomain (e.g. `brace-tn`), and set its IP to the VM's
   public IP. Copy the **token** shown on that page.
2. Put the name and token in `deploy/.env` on the VM ([§4](#4-server-secrets-deployenv)).
3. After the first deploy has copied the scripts, add the cron job:
   ```bash
   vm$ chmod +x ~/brace/deploy/scripts/*.sh
   vm$ ~/brace/deploy/scripts/duckdns.sh && tail -1 ~/brace/var/duckdns.log   # expect "... OK"
   vm$ (crontab -l 2>/dev/null; echo '*/5 * * * * $HOME/brace/deploy/scripts/duckdns.sh >/dev/null 2>&1') | crontab -
   ```
   The script reads the token from `deploy/.env` and never prints it. With a reserved IP the cron job is a
   safety net, not a necessity.

To use your own domain instead (D5), point an `A` record at the VM's IP and set `DOMAIN` to it. Nothing
else changes: the CSP is `'self'`-based and does not name the host.

## 4. Server secrets: `deploy/.env`
Create it **on the VM** and keep it there. `make deploy` never copies `.env` files in either direction.
```bash
vm$ mkdir -p ~/brace/deploy
laptop$ scp deploy/.env.example brace:brace/deploy/.env.example
vm$ cd ~/brace && cp deploy/.env.example deploy/.env && chmod 600 deploy/.env && nano deploy/.env
```
Fill in `DOMAIN` (e.g. `brace-tn.duckdns.org`), `DUCKDNS_SUBDOMAIN`, `DUCKDNS_TOKEN`, `GEMINI_API_KEY`
and `GROQ_API_KEY`. Every key is described in `deploy/.env.example`. The keys come from:
- Gemini: <https://aistudio.google.com> → Get API key. Use a project **without** a billing account, so
  it stays on the free tier.
- Groq: <https://console.groq.com> → API Keys. Use the free plan, no card. Check its limits page and set
  `LLM_BUDGET_GROQ_RPD` below its requests-per-day figure.

## 5. First deploy
Run this on your laptop, from the folder state you want live. Your committed state is best, so the
deployed version has a tag.
```bash
laptop$ make check                      # optional, but cheap insurance
laptop$ make deploy HOST=brace          # builds apps/web/out, copies the tree, builds and starts on the VM
```
What it does (`deploy/scripts/deploy.sh`):
1. Copies the working tree with rsync, or with tar over SSH when rsync is missing (Git Bash). It skips
   `.git`, `.env*` secrets, `data/raw`, `data/processed`, caches, `var/`, `backups/` and `node_modules`.
2. On the VM it tags the running `brace-api:latest` as `brace-api:prev`, builds the API image **on the
   VM** (native arm64), starts Qdrant, recreates the API, then starts Caddy.
3. It waits up to 20 minutes for the API to report healthy.

The first deploy is slow:
- The arm64 image build installs CPU-only torch and the rest of `uv.lock`. Later builds reuse the cached
  layers.
- The first API start downloads the embedding and reranking models into the `model-cache` volume, about
  2.3 GB for bge-m3 alone.
- The API then loads `data/index` into a fresh Qdrant collection and points the `chunks` alias at it
  (`index_synced` in the log). No embedding happens on the server.

Watch it:
```bash
vm$ $C logs -f api            # model download, "index_synced", then uvicorn startup
vm$ $C ps                     # api "healthy", caddy and qdrant "running"/"healthy"
```
Caddy gets a Let's Encrypt certificate on the first HTTPS request. That needs DNS pointing at the VM and
port 80 open in both places from §1.

Check it from your laptop:
```bash
laptop$ make smoke URL=https://brace-tn.duckdns.org
```
The smoke test checks healthz, readyz, meta, a wizard evaluate, a Tamil and an English ask, `/ta/` and
`/en/` pages, the security headers and HSTS, and that no `Server` header leaks. `SMOKE_RATE_LIMIT=1` also
checks that the 11th ask in a minute gets a 429. Leave that off on a live site you share, because it uses
up your own IP's ask allowance for the minute.

## 6. Monitoring
- **Uptime:** `.github/workflows/uptime.yml` calls `https://<domain>/api/readyz` every 30 minutes and
  fails when the answer is not `"status":"ready"`. GitHub then emails you. Set it up once:
  - GitHub → the repo → Settings → Secrets and variables → Actions → **Variables** → New variable
    `BRACE_URL` = `https://brace-tn.duckdns.org`.
  - The workflow does nothing until `BRACE_URL` is set.
  - GitHub pauses schedules after 60 days without repo activity. Push something, or re-enable the
    workflow in the Actions tab.
- **Free-tier usage:** `GET /api/v1/meta` shows the versions and the LLM models in use. The daily
  per-provider budgets (`LLM_BUDGET_*_RPD`) are counted in SQLite. When they run out, the app moves to
  the next provider and then to sources-only, and it keeps answering. Each LLM call logs one `llm_call`
  line with provider, outcome and latency, never content:
  `$C logs --since 24h api | grep -c '"outcome": *"ok"'`.
- **Disk:** `docker system df` and `df -h /` once a month. Logs are capped at 5 × 10 MB per container.

## 7. Routine deploys: code, corpus, rules, index
### Code or UI change
```bash
laptop$ make check && make e2e
laptop$ make deploy HOST=brace
laptop$ make smoke URL=https://<domain>
```

### Corpus, rules or index change
1. Locally: `make corpus-fetch ingest index`, and review `docs/reports/CORPUS_AUDIT.md` and the ingest
   reports. Rules changes go through the human review flow (`brace rules review`, done by you).
2. `make rules-validate`, `make eval-retrieval`, plus `make eval-full` if prompts or models changed.
   Compare the result with the baseline in `eval/baselines/`.
3. You commit (and tag, if it is a release), then run `make deploy HOST=brace`.
4. At start-up the API compares `data/index/meta.json` with the `chunks` alias. If they differ, it loads
   the new artifact into a new collection and swaps the alias (`index_synced` in the log). The old
   collection stays in Qdrant for rollback.
5. Check: `curl -s https://<domain>/api/v1/meta` shows the new `index`, `corpus_version` and
   `rules_version`.

Rules and config are baked into the image and also mounted read-only from `~/brace/rules` and
`~/brace/config`. `deploy.sh` always recreates the API, so a new index, rules or config apply on every
deploy.

## 8. Rollback
### Bad code
```bash
laptop$ make rollback HOST=brace        # brace-api:prev -> latest, recreate the api, wait for healthy
```
This rolls back **only the API image**. The rules, config and index on the VM stay as deployed.

### Bad index, rules or config
Deploy the previous folder state: check out the previous tag on your laptop, then run
`make deploy HOST=brace`. The old index collection is still in Qdrant. At start-up the alias swaps back
to it without re-loading.

To flip the alias by hand, without a deploy:
```bash
vm$ $C exec api python -c "from qdrant_client import QdrantClient; c=QdrantClient(url='http://qdrant:6333'); print([x.name for x in c.get_collections().collections])"
vm$ $C exec api python -c "from qdrant_client import QdrantClient; from brace_rag.index.qdrant_store import set_alias; print(set_alias(QdrantClient(url='http://qdrant:6333'), '<collection>'))"
vm$ $C restart api
```
The next deploy re-syncs the alias to whatever `data/index` then holds.

Old collections take disk space. Once a release has been stable for a week, list them with the first
command and delete the ones the alias does not point to. Deleting a collection is irreversible, so
double-check the name first:
```bash
vm$ $C exec api python -c "from qdrant_client import QdrantClient; QdrantClient(url='http://qdrant:6333').delete_collection('<old-collection>')"
```

## 9. Backup and restore
**What to back up:** the SQLite files in the `brace_app-var` volume (feedback, LLM cache, budget
counters). Everything else can be rebuilt from git plus `data/index`. `deploy/scripts/backup.sh` also
stores `rules/`, the index metadata and a sha256 fingerprint of `deploy/.env`, never its contents.

```bash
vm$ cd ~/brace && deploy/scripts/backup.sh          # -> backups/brace-backup-<UTC stamp>.tar.gz, keeps 8
vm$ (crontab -l; echo '15 3 * * 0 cd $HOME/brace && deploy/scripts/backup.sh >>var/backup.log 2>&1') | crontab -
laptop$ scp brace:brace/backups/brace-backup-<stamp>.tar.gz ~/brace-backups/   # keep a copy off the VM
```

**Restore** (checksums and `PRAGMA integrity_check` run before anything is written):
```bash
vm$ $C stop api
vm$ deploy/scripts/restore.sh backups/brace-backup-<stamp>.tar.gz
vm$ $C start api
```

**Drill** (run it once after the first deploy, and after changing the scripts). Restore into a scratch
volume, never the live one:
```bash
vm$ VOLUME=brace-drill deploy/scripts/restore.sh backups/brace-backup-<stamp>.tar.gz && docker volume rm brace-drill
```

**Lost VM:** provision again (§1–4), `make deploy`, then restore the latest backup. Qdrant is rebuilt from
`data/index` at start-up.

## 10. Incident switches
Edit `deploy/.env` on the VM, then **recreate** the API. A plain `restart` does not re-read the env file.
```bash
vm$ nano deploy/.env && $C up -d --no-deps --force-recreate api
```

| Situation | Switch | Effect |
|---|---|---|
| LLM output looks wrong, a provider misbehaves, or quota trouble | `LLM_ENABLED=false` | Ask answers in **sources-only** mode: retrieved official passages with citations, no generation. The wizard is unaffected, because it never calls an LLM. |
| One provider is bad | Remove it from `QU_CHAIN` / `GEN_CHAIN` | The chain skips it |
| Quota burning too fast | Lower `LLM_BUDGET_GEMINI_RPD` / `LLM_BUDGET_GROQ_RPD` | The app degrades to the next provider, then to sources-only |
| Abuse or a traffic spike | Tighten `RATE_LIMIT_ASK`, e.g. `3/minute;30/day` | Per-IP 429 with `Retry-After` |
| SSE broken behind a proxy | `STREAMING_ENABLED=false` | Ask returns one JSON response |
| Slow upstream LLMs | Lower `ASK_TIMEOUT_S` | Ask fails fast with a 504 problem response |
| Take the whole site down | `$C stop caddy` | Nothing is served. `$C start caddy` brings it back. |

After every switch, run `make smoke URL=https://<domain>`. With `LLM_ENABLED=false` the ask checks still
pass: the answer abstains with sources.

## 11. Key rotation
Rotate on any suspicion of a leak, and otherwise once a year.

| Secret | Rotate at | Then |
|---|---|---|
| `GEMINI_API_KEY` | aistudio.google.com → API keys → create a new key | Put it in `deploy/.env`, recreate the API (§10), smoke, **then** delete the old key |
| `GROQ_API_KEY` | console.groq.com → API Keys | Same as above |
| `DUCKDNS_TOKEN` | duckdns.org → "recreate token" | Update `deploy/.env`. The cron job reads it on its next run. Check `var/duckdns.log`. |
| SSH key | `ssh-keygen` a new one, add it to `~/.ssh/authorized_keys` on the VM, test it | Remove the old line from `authorized_keys` |

A key that leaked into git must be revoked at the provider. Removing it from history is not enough. Also
run `docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:v8.30.1 detect --source /repo` on your laptop to
look for others.

## 12. Troubleshooting
| Symptom | Look at | Usual cause |
|---|---|---|
| Site unreachable on 80/443 | `curl -I http://<vm-ip>` from your laptop; `sudo iptables -L INPUT -n` | A port missing in the VCN list or the host iptables (§1a, §1b) |
| Caddy keeps failing to get a certificate | `$C logs caddy` | DNS not pointing at the VM yet, or port 80 closed. Let's Encrypt rate-limits repeated failures, so fix the cause first. |
| API not healthy after 20 min | `$C logs --tail 100 api` | Model download still running or failed (check `df -h`); `deploy/.env` missing |
| `/api/readyz` 503 | `$C ps qdrant`, `$C logs qdrant` | Qdrant down. Ask returns a 503 with `Retry-After`; the wizard keeps working. |
| Answers are all sources-only | `$C logs --since 1h api \| grep llm_call` (`outcome`, `error` per call); `llm_chain_empty` at start-up | Daily free quota or our own `LLM_BUDGET_*_RPD` spent (resets daily), a revoked key, or `LLM_ENABLED=false` |
| Out of disk | `docker system df`, `df -h /` | Old images and collections: `docker image prune` (keeps tagged `:prev`), then delete old collections (§8) |
| Out of memory | `docker stats` | Should not happen within the 12 GB limit. Check `INFERENCE_WORKERS=1`. |

API logs are JSON with metadata only. Questions, answers and IPs are not logged (docs/09).
