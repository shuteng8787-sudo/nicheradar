"""NicheRadar C2 (OrphanRadar): Stale / Abandoned WordPress Plugin Opportunity Scanner.

Zero external dependencies (pure Python 3.14 stdlib).
Source: Official WordPress.org Plugins API (79,000+ indexed plugins).
Outputs:
  - data/orphans_latest.json
  - site/index.html
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_DIR = BASE_DIR / "site"
USER_AGENT = "NicheRadar-Orphan/0.1 (+https://github.com/shuteng8787-sudo/nicheradar)"


def _parse_last_updated_days(raw: str, today: datetime) -> int:
    s = str(raw or "").strip()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if not m:
        return 0
    try:
        dt = datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return max(0, (today - dt).days)
    except ValueError:
        return 0


def score_plugin(plugin: dict[str, Any], today: datetime | None = None) -> dict[str, Any]:
    now = today or datetime.now(timezone.utc)
    slug = str(plugin.get("slug", "")).strip()
    name = html.unescape(str(plugin.get("name", slug))).strip()
    installs = int(plugin.get("active_installs") or 0)
    rating_pct = int(plugin.get("rating") or 0)
    num_ratings = int(plugin.get("num_ratings") or 0)
    threads = int(plugin.get("support_threads") or 0)
    resolved = int(plugin.get("support_threads_resolved") or 0)
    days_stale = _parse_last_updated_days(str(plugin.get("last_updated") or ""), now)
    unresolved_ratio = round((threads - resolved) / threads, 2) if threads > 0 else 0.0

    score = 0
    if installs >= 100_000:
        score += 35
    elif installs >= 50_000:
        score += 28
    elif installs >= 20_000:
        score += 22
    elif installs >= 10_000:
        score += 15
    elif installs >= 5_000:
        score += 8

    if days_stale >= 730:
        score += 40
    elif days_stale >= 540:
        score += 32
    elif days_stale >= 365:
        score += 24
    elif days_stale >= 180:
        score += 14

    if num_ratings >= 10 and rating_pct < 75:
        score += 15
    elif num_ratings >= 10 and rating_pct < 85:
        score += 8

    if threads >= 5 and unresolved_ratio >= 0.7:
        score += 10
    elif threads >= 5 and unresolved_ratio >= 0.4:
        score += 5

    score = min(100, score)
    if days_stale >= 365 and installs >= 10_000:
        status = "abandoned_gold"
    elif days_stale >= 180 and installs >= 10_000:
        status = "aging_opportunity"
    else:
        status = "active"

    return {
        "slug": slug,
        "name": name[:80],
        "active_installs": installs,
        "days_since_update": days_stale,
        "last_updated": str(plugin.get("last_updated") or "")[:10],
        "tested_wp": str(plugin.get("tested") or ""),
        "rating_pct": rating_pct,
        "unresolved_ratio": unresolved_ratio,
        "salvage_score": score,
        "status": status,
        "url": f"https://wordpress.org/plugins/{slug}/" if slug else "https://wordpress.org/plugins/",
    }


def fetch_wp_plugins_page(page: int, per_page: int = 50) -> list[dict[str, Any]]:
    url = (
        "https://api.wordpress.org/plugins/info/1.2/?"
        f"action=query_plugins&request[browse]=popular&request[per_page]={per_page}&request[page]={page}"
        "&request[fields][last_updated]=1&request[fields][active_installs]=1"
        "&request[fields][tested]=1&request[fields][rating]=1&request[fields][num_ratings]=1"
        "&request[fields][support_threads]=1&request[fields][support_threads_resolved]=1"
    )
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=18) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("plugins", []) if isinstance(data, dict) else []
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    return []


def render_html(snapshot: dict[str, Any]) -> str:
    rows = "\n".join(
        f"<tr><td><a href='{html.escape(p['url'])}' target='_blank' rel='noopener'>{html.escape(p['name'][:60])}</a></td>"
        f"<td class='num'>{p['active_installs']:,}</td>"
        f"<td class='num'>{p['days_since_update']}d</td>"
        f"<td class='num'>{p['rating_pct']}%</td>"
        f"<td class='num'><strong>{p['salvage_score']}</strong></td>"
        f"<td><code>{html.escape(p['status'])}</code></td></tr>"
        for p in snapshot["plugins"][:80]
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>NicheRadar C2 — OrphanRadar (Abandoned Plugin Opportunities)</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 1120px; margin: 2rem auto; padding: 0 1rem; color: #111827; background: #f9fafb; }}
  h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  .meta {{ color: #4b5563; font-size: .88rem; margin-bottom: 1rem; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,.06); font-size: .84rem; }}
  th, td {{ padding: .5rem .65rem; border-bottom: 1px solid #e5e7eb; text-align: left; }}
  th {{ background: #f3f4f6; font-weight: 600; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  a {{ color: #0f766e; text-decoration: none; }}
</style>
</head>
<body>
<p><a href="../">&larr; Back to NicheRadar</a></p>
<h1>C2 — OrphanRadar (Stale High-Install WordPress Plugins)</h1>
<p class="meta">Updated: <code>{html.escape(snapshot['generated_at'])}</code> · Scanned: <strong>{snapshot['total_scanned']}</strong> · Abandoned Gold (&ge;365d, &ge;10k installs): <strong>{snapshot['abandoned_gold_count']}</strong> · Aging (&ge;180d): <strong>{snapshot['aging_count']}</strong> · JSON: <code>data/orphans_latest.json</code></p>
<p style="background:#ecfeff;border:1px solid #a5f3fc;padding:.65rem .9rem;border-radius:8px;font-size:.88rem;margin-bottom:1rem;"><strong>Run via API / MCP (Free Open-Data Tier):</strong> Note: stale update dates do not guarantee a plugin is abandoned or for sale. Filter programmatically &rarr; <a href="https://apify.com/veritydata/wp-abandoned-plugin-finder" target="_blank" rel="noopener"><strong>Open OrphanRadar on Apify Store</strong></a></p>
<table><thead><tr><th>Plugin</th><th class="num">Active Installs</th><th class="num">Stale Days</th><th class="num">Rating</th><th class="num">Salvage Score</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>
</body>
</html>
"""


def run_scanner() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)

    seen: set[str] = set()
    scored: list[dict[str, Any]] = []
    # Mid-tier & long-tail popular pages contain high-install abandoned plugins
    for page in (6, 15, 30):
        for p in fetch_wp_plugins_page(page, per_page=50):
            slug = str(p.get("slug", ""))
            if not slug or slug in seen:
                continue
            seen.add(slug)
            scored.append(score_plugin(p, now))

    scored.sort(key=lambda x: (-x["salvage_score"], -x["days_since_update"], -x["active_installs"]))
    gold = sum(1 for x in scored if x["status"] == "abandoned_gold")
    aging = sum(1 for x in scored if x["status"] == "aging_opportunity")
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    snapshot = {
        "schema_version": "nicheradar-c2-v1",
        "generated_at": now_iso,
        "total_scanned": len(scored),
        "abandoned_gold_count": gold,
        "aging_count": aging,
        "plugins": scored,
    }
    (DATA_DIR / "orphans_latest.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    (SITE_DIR / "index.html").write_text(render_html(snapshot), encoding="utf-8")

    return {"ok": True, "total_scanned": len(scored), "abandoned_gold": gold, "aging": aging}


if __name__ == "__main__":
    print(json.dumps(run_scanner(), ensure_ascii=False, indent=2))
