# 🍳 Contest Kitchen

A personal agent that lives on a Fly.io Sprite, built for **Fly.io Hack-mas 2026**.

It screens hackathon/contest leads against hard gates learned the hard way — on-site finals, local-company-only prize payout, entry fees, card binding, real-name verification, region exclusions — **before** any work is spent building. Survivors are filed as GitHub issues through a **Sprites connector**, so the GitHub credential never enters the Sprite; the gateway injects it.

No model API required: gate logic is deterministic rules, Python standard library only.

## Run

```bash
python3 agent.py          # CLI demo: REJECT / ENTER / REJECT
python3 agent.py serve    # web demo on $PORT (default 8080)
```

## On a Sprite

1. Create a Sprite named `contest-kitchen`.
2. Dashboard → organization → Connectors → Add connection → GitHub (OAuth), then authorize the `contest-kitchen` Sprite in Access Configuration.
3. Inside the Sprite: `sprite-env connectors find github --json` should return `"match": "connected"`. The agent discovers `gateway_base_url` itself — no token in code or env.
4. Clone this repo in the Sprite, run `python3 agent.py` (files a real GitHub issue via the connector) and `python3 agent.py serve` for the demo page.

Optional env: `CONNECTOR_GATEWAY` (override gateway URL), `GITHUB_REPO` (default `boliny25-crypto/contest-kitchen`), `PORT`.

## Demo output

```
REJECT Dubai-style chambers challenge ($150000, due 2026-12-28 Beijing)
       blocked: final must be attended in person
       blocked: prize payout requires a local company
ENTER  Fly.io Hack-mas 2026 ($2500, due 2027-01-02 16:00 Beijing)
REJECT Pay-to-enter AI film contest ($50000, due 2027-01-07 Beijing)
       blocked: entry fee required
```
