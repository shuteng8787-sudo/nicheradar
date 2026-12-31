# NicheRadar

[![NicheRadar CI](https://github.com/shuteng8787-sudo/nicheradar/actions/workflows/ci.yml/badge.svg)](https://github.com/shuteng8787-sudo/nicheradar/actions/workflows/ci.yml)
[![Live Portal](https://img.shields.io/badge/Live_Portal-GitHub_Pages-0f766e)](https://shuteng8787-sudo.github.io/nicheradar/)
[![Release](https://img.shields.io/github/v/release/shuteng8787-sudo/nicheradar)](https://github.com/shuteng8787-sudo/nicheradar/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Structured, public-data-backed niche intelligence feeds for e-commerce operators, indie software builders, boutique agencies, and autonomous AI agents.

- **Live Portal:** <https://shuteng8787-sudo.github.io/nicheradar/>
- **Edge API Template (`x402`-ready):** `edge-worker/` (`https://nicheradar-api.veritylab.workers.dev/v1/health`)

## What It Answers

- **Which consumer products were just recalled by openFDA or US CPSC?** → Normalized, severity-graded recall feeds with SHA-256 provenance ([`/c1/`](https://shuteng8787-sudo.github.io/nicheradar/c1/)).
- **Which WordPress.org plugins have ≥10,000 active installs yet haven't been updated in ≥365 days?** → Deterministic salvage-opportunity scores across 150 scanned plugins ([`/c2/`](https://shuteng8787-sudo.github.io/nicheradar/c2/)).
- **Which UK OCDS / Find a Tender public procurement notices match SMB software, AI, and cloud keywords?** → Filtered public tender feed ([`/c3/`](https://shuteng8787-sudo.github.io/nicheradar/c3/)).

## 30-Second Local Check (Zero External Dependencies)

```bash
# Inspect the latest live recall or orphan-plugin JSON feed
curl -s https://shuteng8787-sudo.github.io/nicheradar/c2/data/orphans_latest.json | python -m json.tool

# Or clone and run deterministic unit tests locally
git clone --depth 1 https://github.com/shuteng8787-sudo/nicheradar.git && cd nicheradar
python -m unittest discover -s c1-recall-radar/tests -v
```

## Three Open-Data Feeds

| Feed | Directory | Live View | What It Tracks |
| :--- | :--- | :--- | :--- |
| **C1. RecallRadar** | `c1-recall-radar/` | [/c1/](https://shuteng8787-sudo.github.io/nicheradar/c1/) | Unified public product safety recall feed from openFDA (Food & Device) and US CPSC (`saferproducts.gov`) with severity grading and SHA-256 provenance. |
| **C2. OrphanRadar** | `c2-orphan-radar/` | [/c2/](https://shuteng8787-sudo.github.io/nicheradar/c2/) | Scans popular WordPress.org plugins for high-install, stale/unmaintained software opportunities with deterministic salvage scores (`0–100`). |
| **C3. TenderRadar** | `c3-tender-radar/` | [/c3/](https://shuteng8787-sudo.github.io/nicheradar/c3/) | Filters UK Contracts Finder OCDS public procurement notices for SMB-sized software, AI, data, cloud, and cybersecurity opportunities. |

## Edge API Endpoints

- `GET /v1/health` — status & route index
- `GET /v1/c1/recalls?agency=US_CPSC&severity=high&q=` — product recall lookup
- `GET /v1/c2/orphans?status=abandoned_gold&min_installs=10000` — stale plugin opportunity feed
- `GET /v1/c3/tenders?q=cloud` — filtered SMB tech tenders

## Quick Start

```bash
python -m unittest discover -s c1-recall-radar/tests -v
python -m unittest discover -s c2-orphan-radar/tests -v
python -m unittest discover -s c3-tender-radar/tests -v
node --test edge-worker/test/worker.test.js

python ops/build_site.py
```

## Disclaimer

Independent Layer-1 open-data sandbox publishing objective technical aggregations from public APIs (openFDA, US CPSC, WordPress.org, UK Contracts Finder / Find a Tender). Informational telemetry only — not legal, compliance, procurement, or commercial advice.

## License

[MIT](LICENSE)
