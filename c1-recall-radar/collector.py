"""NicheRadar C1 (RecallRadar): Unified openFDA & US CPSC Product Recall Feed.

Zero external dependencies (pure Python 3.14 stdlib).
Outputs:
  - data/recalls_latest.json   (normalized recalls across FDA Food/Device & US CPSC)
  - data/recall_history.jsonl  (append-only daily summary log)
  - site/index.html            (searchable public recall compliance radar)
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_DIR = BASE_DIR / "site"
USER_AGENT = "NicheRadar-Recall/0.1 (+https://github.com/shuteng8787-sudo/nicheradar)"


def _fda_severity(classification: str) -> str:
    c = str(classification or "").lower()
    if "class i" in c and "class ii" not in c and "class iii" not in c:
        return "high"
    if "class ii" in c and "class iii" not in c:
        return "medium"
    return "low"


def _cpsc_severity(hazards: str) -> str:
    h = str(hazards or "").lower()
    if any(k in h for k in (
        "death", "fire", "burn", "chok", "strangul", "poison", "lacerat", "shock", "explosion",
        "drown", "lead", "suffocat", "ingest", "entangl", "asphyx", "crush", "battery", "amputat",
    )):
        return "high"
    if any(k in h for k in ("injur", "fall", "tip-over", "entrap")):
        return "medium"
    return "unclassified"


def normalize_fda_results(results: list[dict[str, Any]], agency: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in results:
        rid = str(r.get("recall_number") or r.get("event_id") or "").strip()
        desc = str(r.get("product_description") or "").strip()
        company = str(r.get("recalling_firm") or "").strip()
        reason = str(r.get("reason_for_recall") or "").strip()
        rdate = str(r.get("report_date") or r.get("recall_initiation_date") or "").strip()
        if len(rdate) == 8 and rdate.isdigit():
            rdate = f"{rdate[:4]}-{rdate[4:6]}-{rdate[6:]}"
        sev = _fda_severity(str(r.get("classification") or ""))
        sha = hashlib.sha256(f"{agency}|{rid}|{rdate}|{desc[:120]}".encode("utf-8")).hexdigest()[:16]
        out.append(
            {
                "id": f"{agency}-{rid or sha}",
                "agency": agency,
                "severity": sev,
                "title": desc[:140],
                "company": company[:90],
                "hazard": reason[:180],
                "recall_date": rdate,
                "url": "https://www.accessdata.fda.gov/scripts/ires/index.cfm",
                "sha256": sha,
            }
        )
    return out


def normalize_cpsc_results(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for it in items:
        rid = str(it.get("RecallNumber") or it.get("RecallID") or "").strip()
        title = str(it.get("Title") or it.get("Description") or "").strip()
        rdate = str(it.get("RecallDate") or "")[:10]
        prods = it.get("Products") or []
        prod_name = str(prods[0].get("Name", "")).strip() if prods and isinstance(prods[0], dict) else ""
        company = ""
        for field in ("Manufacturers", "Importers", "Distributors", "Retailers"):
            arr = it.get(field) or []
            if arr and isinstance(arr[0], dict) and str(arr[0].get("Name", "")).strip():
                company = str(arr[0].get("Name", "")).strip()
                break
        hazs = it.get("Hazards") or []
        hazard_text = "; ".join(str(h.get("Name", "")).strip() for h in hazs if isinstance(h, dict) and h.get("Name"))
        url = str(it.get("URL") or "https://www.cpsc.gov/Recalls").strip()
        sev = _cpsc_severity(hazard_text)
        sha = hashlib.sha256(f"US_CPSC|{rid}|{rdate}|{title[:120]}".encode("utf-8")).hexdigest()[:16]
        out.append(
            {
                "id": f"US_CPSC-{rid or sha}",
                "agency": "US_CPSC",
                "severity": sev,
                "title": (prod_name or title)[:140],
                "company": company[:90],
                "hazard": (hazard_text or title)[:180],
                "recall_date": rdate,
                "url": url,
                "sha256": sha,
            }
        )
    return out


def _build_openers() -> list[urllib.request.OpenerDirector]:
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    openers: list[urllib.request.OpenerDirector] = []
    if proxy:
        openers.append(urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy})))
    openers.append(urllib.request.build_opener(urllib.request.ProxyHandler({})))
    return openers


def _fetch_json(url: str, timeout: int = 24, max_retries: int = 3) -> Any:
    openers = _build_openers()
    last_err: Exception | None = None
    for attempt in range(max_retries):
        for opener in openers:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                )
                with opener.open(req, timeout=timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_err = exc
        if attempt < max_retries - 1:
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def render_html(snapshot: dict[str, Any]) -> str:
    rows = "\n".join(
        f"<tr><td><code>{html.escape(r['agency'])}</code></td>"
        f"<td><strong>{html.escape(r['severity'].upper())}</strong></td>"
        f"<td><a href='{html.escape(r['url'])}' target='_blank' rel='noopener'>{html.escape(r['title'][:90])}</a></td>"
        f"<td>{html.escape(r['company'][:45])}</td>"
        f"<td>{html.escape(r['hazard'][:110])}</td>"
        f"<td>{html.escape(r['recall_date'])}</td></tr>"
        for r in snapshot["recalls"][:90]
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>NicheRadar C1 — RecallRadar (FDA + CPSC)</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 1180px; margin: 2rem auto; padding: 0 1rem; color: #111827; background: #f9fafb; }}
  h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  .meta {{ color: #4b5563; font-size: .88rem; margin-bottom: 1rem; }}
  input {{ width: 100%; max-width: 360px; padding: .45rem .7rem; border: 1px solid #d1d5db; border-radius: 6px; margin-bottom: 1rem; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,.06); font-size: .83rem; }}
  th, td {{ padding: .5rem .65rem; border-bottom: 1px solid #e5e7eb; text-align: left; vertical-align: top; }}
  th {{ background: #f3f4f6; font-weight: 600; }}
  a {{ color: #0f766e; text-decoration: none; }}
</style>
</head>
<body>
<p><a href="../">&larr; Back to NicheRadar</a></p>
<h1>C1 — RecallRadar (openFDA Food/Device + US CPSC)</h1>
<p class="meta">Updated: <code>{html.escape(snapshot['generated_at'])}</code> · Recalls tracked: <strong>{snapshot['total_recalls']}</strong> · High severity: <strong>{snapshot['high_severity_count']}</strong> · JSON: <code>data/recalls_latest.json</code></p>
<p style="background:#ecfeff;border:1px solid #a5f3fc;padding:.65rem .9rem;border-radius:8px;font-size:.88rem;margin-bottom:1rem;"><strong>Run via API / MCP (Free Open-Data Tier):</strong> Filter by <code>FDA_FOOD</code>, <code>FDA_DEVICE</code>, or <code>US_CPSC</code> inside n8n/Make/AI agents &rarr; <a href="https://apify.com/veritydata/fda-cpsc-recall-feed" target="_blank" rel="noopener"><strong>Open RecallRadar on Apify Store</strong></a></p>
<input id="q" type="search" placeholder="Filter by agency, product, company, hazard..." oninput="f()" />
<table id="t"><thead><tr><th>Agency</th><th>Severity</th><th>Product</th><th>Firm</th><th>Hazard / Reason</th><th>Date</th></tr></thead><tbody>{rows}</tbody></table>
<script>function f(){{const v=document.getElementById('q').value.toLowerCase();for(const tr of document.querySelectorAll('#t tbody tr'))tr.style.display=tr.textContent.toLowerCase().includes(v)?'':'none';}}</script>
</body>
</html>
"""


def run_collector() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    recalls: list[dict[str, Any]] = []

    for agency, base_url in [
        ("FDA_FOOD", "https://api.fda.gov/food/enforcement.json?sort=report_date:desc&limit=30"),
        ("FDA_DEVICE", "https://api.fda.gov/device/enforcement.json?sort=report_date:desc&limit=30"),
    ]:
        try:
            d = _fetch_json(base_url)
            recalls.extend(normalize_fda_results(d.get("results", []), agency))
        except Exception as exc:
            errors.append(f"{agency}: {exc}")

    since = (datetime.now(timezone.utc) - timedelta(days=60)).strftime("%Y-%m-%d")
    try:
        cpsc = _fetch_json(f"https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallDateStart={since}")
        if isinstance(cpsc, list):
            recalls.extend(normalize_cpsc_results(cpsc[:40]))
    except Exception as exc:
        errors.append(f"US_CPSC: {exc}")

    if not recalls:
        raise RuntimeError(f"All recall sources failed: {errors}")

    recalls.sort(key=lambda r: (r["recall_date"], r["severity"] == "high"), reverse=True)
    high_count = sum(1 for r in recalls if r["severity"] == "high")
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    snapshot = {
        "schema_version": "nicheradar-c1-v1",
        "generated_at": now_iso,
        "total_recalls": len(recalls),
        "high_severity_count": high_count,
        "errors": errors,
        "recalls": recalls,
    }
    (DATA_DIR / "recalls_latest.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    (SITE_DIR / "index.html").write_text(render_html(snapshot), encoding="utf-8")

    with (DATA_DIR / "recall_history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"date": now_iso[:10], "total": len(recalls), "high": high_count}, ensure_ascii=False) + "\n")

    return {
        "ok": True,
        "total_recalls": len(recalls),
        "high_severity_count": high_count,
        "errors": errors,
        "source_errors_count": len(errors),
    }


if __name__ == "__main__":
    print(json.dumps(run_collector(), ensure_ascii=False, indent=2))
