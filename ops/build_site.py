"""NicheRadar unified static site builder for GitHub Pages."""

from __future__ import annotations

import html
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist-site"


def _read_json(p: Path) -> dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _copy(src: Path, dst: Path) -> None:
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _render_home(c1: dict[str, Any], c2: dict[str, Any], c3: dict[str, Any], built_at: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>NicheRadar — Unsexy Public-Data Intelligence Feeds</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 1060px; margin: 2.5rem auto; padding: 0 1.25rem; color: #111827; background: #f9fafb; line-height: 1.55; }}
  h1 {{ font-size: 1.9rem; margin-bottom: .3rem; }}
  .sub {{ color: #4b5563; margin-top: 0; margin-bottom: 1.75rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; }}
  .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 1.2rem; box-shadow: 0 1px 2px rgba(0,0,0,.04); }}
  .card h2 {{ font-size: 1.1rem; margin-top: 0; }}
  .stat {{ font-size: 1.45rem; font-weight: 700; color: #0f766e; margin: .35rem 0; }}
  .meta {{ font-size: .84rem; color: #6b7280; }}
  a.btn {{ display: inline-block; margin-top: .65rem; padding: .42rem .75rem; background: #111827; color: #fff; text-decoration: none; border-radius: 6px; font-size: .85rem; }}
  footer {{ margin-top: 2.25rem; font-size: .82rem; color: #6b7280; border-top: 1px solid #e5e7eb; padding-top: 1rem; }}
</style>
</head>
<body>
<h1>NicheRadar</h1>
<p class="sub">High-signal, open-data niche intelligence built directly on official public JSON APIs for e-commerce operators, indie builders, SMB agencies, and AI agents.</p>
<div class="grid">
  <section class="card">
    <h2>C1. RecallRadar</h2>
    <div class="stat">{c1.get('total_recalls', 0)} Recalls</div>
    <p class="meta">openFDA + US CPSC · High severity: <strong>{c1.get('high_severity_count', 0)}</strong></p>
    <a class="btn" href="./c1/">Open C1</a>
  </section>
  <section class="card">
    <h2>C2. OrphanRadar</h2>
    <div class="stat">{c2.get('abandoned_gold_count', 0)} Gold Gems</div>
    <p class="meta">Scanned: <strong>{c2.get('total_scanned', 0)}</strong> WP plugins · Aging: {c2.get('aging_count', 0)}</p>
    <a class="btn" href="./c2/">Open C2</a>
  </section>
  <section class="card">
    <h2>C3. TenderRadar</h2>
    <div class="stat">{c3.get('tech_match_count', 0)} Tech Tenders</div>
    <p class="meta">UK OCDS scanned: <strong>{c3.get('total_scanned', 0)}</strong> notices</p>
    <a class="btn" href="./c3/">Open C3</a>
  </section>
</div>
<footer>
  Edge API: <a href="https://nicheradar-api.veritylab.workers.dev/v1/health"><code>nicheradar-api.veritylab.workers.dev</code></a> · Built at <code>{html.escape(built_at)}</code> · MIT License
</footer>
</body>
</html>
"""


def build_all() -> dict[str, Any]:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")

    c1 = _read_json(ROOT_DIR / "c1-recall-radar" / "data" / "recalls_latest.json")
    c2 = _read_json(ROOT_DIR / "c2-orphan-radar" / "data" / "orphans_latest.json")
    c3 = _read_json(ROOT_DIR / "c3-tender-radar" / "data" / "tenders_latest.json")

    built_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (DIST_DIR / "index.html").write_text(_render_home(c1, c2, c3, built_at), encoding="utf-8")

    for sub, src, fname in [
        ("c1", ROOT_DIR / "c1-recall-radar", "recalls_latest.json"),
        ("c2", ROOT_DIR / "c2-orphan-radar", "orphans_latest.json"),
        ("c3", ROOT_DIR / "c3-tender-radar", "tenders_latest.json"),
    ]:
        _copy(src / "site" / "index.html", DIST_DIR / sub / "index.html")
        _copy(src / "data" / fname, DIST_DIR / sub / "data" / fname)

    return {
        "ok": True,
        "built_at": built_at,
        "c1_recalls": c1.get("total_recalls", 0),
        "c2_gold": c2.get("abandoned_gold_count", 0),
        "c3_tenders": c3.get("tech_match_count", 0),
    }


if __name__ == "__main__":
    print(json.dumps(build_all(), ensure_ascii=False, indent=2))
