# CertSentinel — Architecture

Track 3 application for the Telegraph Protocol Hackathon. CertSentinel connects **local TLS telemetry** to **live Telegraph miners** and drafts remediation artifacts for human review.

## Pipeline

```
Trigger (CLI / web / CI)
        │
        ▼
┌───────────────────┐
│  TLSProber        │  socket TLS + X.509 leaf parse
│  (src/prober.py)  │  expiry, SAN, subject/issuer
└─────────┬─────────┘
          │ telemetry JSON
          ▼
┌───────────────────┐
│ TelegraphClient   │  POST /v1/chat/completions
│ (telegraph_       │  (fallback /chat)
│  client.py)       │  prefers miner `output` field
└─────────┬─────────┘
          │ diagnosis (root_cause, confidence, …)
          ▼
┌───────────────────┐
│ AutoRemediator    │  writes gitops_remediation.patch
│ (remediator.py)   │  does NOT ACME-issue or reload proxies
└───────────────────┘
```

## Components

1. **Prober** — Active TLS connection with verify disabled so expired/broken chains can still yield leaf cert fields when possible.
2. **Telegraph bridge** — Formats telemetry as a `CHAT_COMPLETION` request to a **live** miner (`MINER_BASE_URL`). Parses JSON diagnosis when returned; always keeps `raw_response`.
3. **Remediator** — Emits a draft GitOps-style patch for review. ACME renewal, EJBCA, and Envoy/Nginx reload are **out of scope for v0.2**.

## Design choices for Track 3

- **Live miners only** — no embedded mock LLM path for diagnosis.
- **Honest scope** — diagnosis is miner-backed; apply steps are drafted, not auto-executed against production.
- **Demand loop** — demos target the builder’s Track 1 miner.

## Non-goals (v0.2)

- Full x402 wallet payment UX
- WASM evaluation scripts (Track 2)
- Unattended certificate issuance
- Multi-miner jury (see Signal Jury for that product)
