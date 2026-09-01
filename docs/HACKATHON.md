# Hackathon checklist — Track 3 (CertSentinel)

Source: [Telegraph Hackathon](https://hackathon.telegraphprotocol.com/)

## Track 3 judging

- [ ] Users acquired & activity
- [ ] Usage and adoption
- [x] Creativity and usefulness (PKI/mTLS audit agent)
- [x] Must use Telegraph miners (live HTTPS miner; no mock diagnosis path)
- [x] Prefer Track 3 **consume path**: Engine `POST /engine/v1/ask` (`TELEGRAPH_CONSUME_MODE=engine_first`) with direct miner fallback
- [ ] Engagement on X posts showcasing the project

## Consume mode

Set in `.env` / Render:

- `TELEGRAPH_CONSUME_MODE=engine_first|engine_only|direct`
- `TELEGRAPH_ENGINE_URL=https://devnode.telegraphprotocol.com`
- Optional `TELEGRAPH_MINER_ID`, `TELEGRAPH_PAYMENT_HEADER` if using paid Engine asks

Diagnosis JSON includes `consume_path` (`engine_ask` or `direct_miner`).

## Before / during Track 3 window

- [x] Repo scaffold + README + DESIGN
- [x] CLI: `audit` / `simulate-failure` / `remediate`
- [x] Optional web demo (`webapp.py`)
- [x] Host public HTTPS demo: https://certsentinel-agent.onrender.com
- [ ] Verify miner receives traffic while demoing (Render logs / explorer)
- [ ] X thread with `@Telegraphprotoc` + short demo clip or screenshots
- [ ] Keep Track 1 miner (`groq-llama31-instant-miner`) online

## Demo script (~2 minutes)

1. Show README + live miner URL.
2. Run:
   ```bash
   python main.py audit --host integrate.telegraphprotocol.com \
     --miner-url https://telegraph-miner-node.onrender.com
   ```
3. Show miner diagnosis (`root_cause` / `confidence`).
4. Run with `--auto-fix` and open `gitops_remediation.patch`.
5. Optional: open web UI, same host audit.
6. Link Explorer page for your Groq miner.

## Submit package

- Public GitHub: https://github.com/naveenscs/certsentinel-agent
- Live demo URL (when hosted)
- Short README “Why / Run / Use”
- X posts + demo video or screenshots
- Optional one-pager: problem → Telegraph miner → CertSentinel → metrics

## Strategy note (Signal Jury vs CertSentinel)

| App | Role |
|---|---|
| **Signal Jury** | Multi-miner forecast brief — strong “apps using miners” narrative |
| **CertSentinel** | Domain agent (PKI) — creativity / vertical usefulness |

Pick **one primary** Track 3 submission; keep the other as supporting demand + portfolio. CertSentinel defaults to your Track 1 miner so demos feed supply-side storytelling.

## Out of scope for v0.2

- Unattended ACME / EJBCA issuance
- Automatic proxy reload
- Full x402 checkout UI
- WASM scripts (Track 2)
