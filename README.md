# NicheRadar

[![NicheRadar CI](https://github.com/shuteng8787-sudo/nicheradar/actions/workflows/ci.yml/badge.svg)](https://github.com/shuteng8787-sudo/nicheradar/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Structured, public-data-backed niche intelligence feeds for e-commerce operators, indie software builders, boutique agencies, and autonomous AI agents.

**Live Site:** https://shuteng8787-sudo.github.io/nicheradar/  
**Live Edge API (`x402`-ready):** https://nicheradar-api.veritylab.workers.dev/v1/health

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

## License

[MIT](LICENSE)
