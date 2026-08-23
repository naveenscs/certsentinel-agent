# CertSentinel Agent

> Track 3 app for the [Telegraph Protocol Hackathon](https://hackathon.telegraphprotocol.com/) — TLS/mTLS audit agent that **uses live Telegraph miners** for diagnosis and drafts GitOps remediation patches.

CertSentinel probes a TLS endpoint, sends certificate/handshake telemetry to a Telegraph `CHAT_COMPLETION` miner, and turns the miner’s answer into a **human-reviewed** remediation draft. It creates real demand on your Track 1 miner while showing a concrete security workflow.

**Not in v0.2:** automatic ACME/EJBCA issuance, Envoy/Nginx reload, or unsupervised production apply. Those are roadmap items — the agent drafts patches only.

---

## Why this fits Track 3

| Criterion | How CertSentinel addresses it |
|---|---|
| Must use Telegraph miners | Calls live miner `/v1/chat/completions` (fallback `/chat`) |
| Creativity / usefulness | PKI/mTLS incident → miner diagnosis → GitOps draft |
| Users / activity | CLI + optional web demo (`webapp.py`) |
| Demand feedback | Point `--miner-url` at your ranked Track 1 miner |

Primary demo miner: [`groq-llama31-instant-miner`](https://explorer.telegraphprotocol.com/) via `https://telegraph-miner-node.onrender.com`.

### Live demo

| | URL |
|---|---|
| **Web UI** | https://certsentinel-agent.onrender.com |
| **Health** | https://certsentinel-agent.onrender.com/health |

(Free Render tier may cold-start ~30–60s on first hit.)

---

## Repository layout

```
certsentinel-agent/
├── main.py                      # CLI: audit / simulate-failure / remediate
├── webapp.py                    # Optional FastAPI demo UI
├── templates/index.html
├── src/
│   ├── prober.py                # TLS socket + X.509 telemetry
│   ├── telegraph_client.py      # Live miner client
│   └── remediator.py            # Draft GitOps patch writer
├── examples/sample_incident.json
├── docs/HACKATHON.md
├── DESIGN.md
├── requirements.txt
├── runtime.txt                  # Python 3.12 for Render
└── .env.example
```

---

## Quickstart

```bash
git clone https://github.com/naveenscs/certsentinel-agent.git
cd certsentinel-agent

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # edit MINER_BASE_URL if needed
```

Default miner URL (override with env or `--miner-url`):

`https://telegraph-miner-node.onrender.com`

---

## Usage (CLI)

### 1. Infrastructure audit

```bash
python main.py audit \
  --host integrate.telegraphprotocol.com \
  --port 443 \
  --miner-url https://telegraph-miner-node.onrender.com
```

Draft a remediation patch after diagnosis:

```bash
python main.py audit \
  --host integrate.telegraphprotocol.com \
  --miner-url https://telegraph-miner-node.onrender.com \
  --auto-fix
```

### 2. Simulate an mTLS / cert failure

```bash
python main.py simulate-failure \
  --type expired_cert \
  --miner-url https://telegraph-miner-node.onrender.com \
  --auto-fix
```

`--type` values: `expired_cert` | `missing_san` | `hostname_mismatch`

### 3. Remediate from an incident file

```bash
python main.py remediate \
  --incident-file examples/sample_incident.json \
  --miner-url https://telegraph-miner-node.onrender.com
```

Successful remediation writes `gitops_remediation.patch` (review before applying).

---

## Web demo

**Public:** https://certsentinel-agent.onrender.com

Run locally:

```bash
uvicorn webapp:app --host 0.0.0.0 --port 8080
# open http://127.0.0.1:8080
```

`GET /health` returns readiness JSON (use as Render health-check path).

---

## Environment

| Variable | Purpose |
|---|---|
| `MINER_BASE_URL` | Telegraph miner base URL |
| `REMEDIATION_CONFIDENCE_THRESHOLD` | Soft threshold noted when drafting patches (default `0.80`) |
| `HOST` / `PORT` | Web demo bind |

---

## Hackathon notes

See [docs/HACKATHON.md](docs/HACKATHON.md) for Track 3 judging checklist, demo script, and Signal Jury vs CertSentinel strategy.

---

## License

MIT — Telegraph Protocol Hackathon Season I, Track 3.
