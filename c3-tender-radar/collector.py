"""NicheRadar C3 (TenderRadar): UK Contracts Finder OCDS SMB Tech/AI Tender Filter.

Zero external dependencies (pure Python 3.14 stdlib).
Outputs:
  - data/tenders_latest.json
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
USER_AGENT = "NicheRadar-Tender/0.1 (+https://github.com/shuteng8787-sudo/nicheradar)"

TECH_KEYWORDS_RE = re.compile(
    r"\b(?:software|artificial\s+intelligence|\bai\b|machine\s+learning|data\s+platform|analytics|"
    r"cloud|saas|cyber(?:\s*security)?|digital\s+transformation|api|automation|web\s+portal|crm|erp|app\s+development)\b",
    re.I,
)
NOISE_RE = re.compile(
    r"\b(?:roofing|cleaning\s+services|janitorial|catering|grass\s+cutting|tarmac|asbestos|plumbing|scaffolding|play\s+area|playground)\b",
    re.I,
)


def parse_ocds_release(release: dict[str, Any], today_str: str | None = None) -> dict[str, Any]:
    ref_today = today_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ocid = str(release.get("ocid") or "").strip()
    tender = release.get("tender") or {}
    buyer_obj = release.get("buyer") or {}
    title = str(tender.get("title") or "").strip()
    desc = str(tender.get("description") or "").strip()
    buyer = str(buyer_obj.get("name") or "").strip()
    pub = str(release.get("date") or "")[:10]
    period = tender.get("tenderPeriod") or {}
    deadline = str(period.get("endDate") or "")[:10]
    val = tender.get("value") or {}
    amount = val.get("amount")
    try:
        amount_num = float(amount) if amount is not None else None
    except (TypeError, ValueError):
        amount_num = None
    currency = str(val.get("currency") or "GBP")

    blob = f"{title} {desc}"
    hits = sorted({m.group(0).lower() for m in TECH_KEYWORDS_RE.finditer(blob)})
    is_noise = bool(NOISE_RE.search(title))
    score = 0
    if not is_noise and hits:
        score += min(60, len(hits) * 20)
        if amount_num is not None and 15_000 <= amount_num <= 500_000:
            score += 30
        elif amount_num is not None and amount_num <= 1_500_000:
            score += 15
        if deadline:
            score += 10
    score = min(100, score)
    if deadline and deadline >= ref_today:
        tender_status = "open"
        days_remaining: int | None = (datetime.strptime(deadline, "%Y-%m-%d").date() - datetime.strptime(ref_today, "%Y-%m-%d").date()).days
    elif deadline and deadline < ref_today:
        tender_status = "expired"
        days_remaining = (datetime.strptime(deadline, "%Y-%m-%d").date() - datetime.strptime(ref_today, "%Y-%m-%d").date()).days
    else:
        tender_status = "unspecified"
        days_remaining = None

    notice_url = "https://www.contractsfinder.service.gov.uk/"
    if ocid:
        if ocid.startswith("ocds-h6vhtk-"):
            notice_url = f"https://www.find-tender.service.gov.uk/Notice/{ocid}"
        else:
            notice_url = f"https://www.contractsfinder.service.gov.uk/Notice/{ocid}"

    return {
        "ocid": ocid,
        "title": title[:140],
        "buyer": buyer[:90],
        "published_date": pub,
        "deadline": deadline,
        "days_remaining": days_remaining,
        "tender_status": tender_status,
        "value_amount": amount_num,
        "currency": currency,
        "tech_keywords": hits[:6],
        "smb_tech_score": score,
        "is_tech_match": score >= 20,
        "url": notice_url,
    }


def fetch_uk_ocds(size: int = 100, days_back: int = 21) -> list[dict[str, Any]]:
    """Fetch recent UK Contracts Finder + UK Find a Tender OCDS releases, deduplicated by ocid."""
    pub_from = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%dT00:00:00Z")
    cf_urls = [
        f"https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search?stages=tender&publishedFrom={pub_from}&size={size}",
        f"https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search?stages=tender&size={size}",
    ]
    fts_url = f"https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages?limit={min(100, max(50, size))}&stages=tender"

    merged: dict[str, dict[str, Any]] = {}
    fallback_list: list[dict[str, Any]] = []

    def _get_releases(url: str) -> list[dict[str, Any]]:
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    rels = data.get("releases", []) if isinstance(data, dict) else []
                    if rels:
                        return rels
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
                if attempt < 1:
                    time.sleep(1.5)
        return []

    for url in cf_urls:
        rels = _get_releases(url)
        if rels:
            for rel in rels:
                ocid = str(rel.get("ocid") or "").strip()
                if ocid:
                    merged.setdefault(ocid, rel)
                else:
                    fallback_list.append(rel)
            break

    for rel in _get_releases(fts_url):
        ocid = str(rel.get("ocid") or "").strip()
        if ocid:
            merged.setdefault(ocid, rel)
        else:
            fallback_list.append(rel)

    if merged or fallback_list:
        out = list(merged.values()) + fallback_list
        out.sort(key=lambda r: str(r.get("date") or ""), reverse=True)
        return out
    raise RuntimeError("Failed to fetch UK Contracts Finder / Find a Tender OCDS API")


def render_html(snapshot: dict[str, Any]) -> str:
    row_list = []
    for t in snapshot["tech_matches"][:60]:
        val_str = f"{t['currency']} {t['value_amount']:,.0f}" if t["value_amount"] is not None else "-"
        kws = ", ".join(t["tech_keywords"][:3]) or "-"
        st_label = t.get("tender_status") or "unspecified"
        badge = " <span style='color:#b91c1c;font-size:.75rem;font-weight:700;'>[EXPIRED]</span>" if st_label == "expired" else (" <span style='color:#0f766e;font-size:.75rem;font-weight:700;'>[OPEN]</span>" if st_label == "open" else "")
        row_list.append(
            f"<tr><td><a href='{html.escape(t['url'])}' target='_blank' rel='noopener'>{html.escape(t['title'][:90])}</a>{badge}</td>"
            f"<td>{html.escape(t['buyer'][:45])}</td>"
            f"<td class='num'>{html.escape(val_str)}</td>"
            f"<td><code>{html.escape(kws)}</code></td>"
            f"<td class='num'><strong>{t['smb_tech_score']}</strong></td>"
            f"<td>{html.escape(t['deadline'] or t['published_date'])}</td></tr>"
        )
    rows = "\n".join(row_list)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>NicheRadar C3 — TenderRadar (SMB Tech Procurement)</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 1180px; margin: 2rem auto; padding: 0 1rem; color: #111827; background: #f9fafb; }}
  h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  .meta {{ color: #4b5563; font-size: .88rem; margin-bottom: 1rem; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,.06); font-size: .83rem; }}
  th, td {{ padding: .5rem .65rem; border-bottom: 1px solid #e5e7eb; text-align: left; vertical-align: top; }}
  th {{ background: #f3f4f6; font-weight: 600; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  a {{ color: #0f766e; text-decoration: none; }}
</style>
</head>
<body>
<p><a href="../">&larr; Back to NicheRadar</a></p>
<h1>C3 — TenderRadar (UK OCDS SMB Tech / AI Tenders)</h1>
<p class="meta">Updated: <code>{html.escape(snapshot['generated_at'])}</code> · Notices scanned: <strong>{snapshot['total_scanned']}</strong> · Tech matches: <strong>{snapshot['tech_match_count']}</strong> (Open: <strong>{snapshot.get('open_tech_match_count', 0)}</strong> · Expired: <strong>{snapshot.get('expired_tech_match_count', 0)}</strong>) · JSON: <code>data/tenders_latest.json</code></p>
<table><thead><tr><th>Title</th><th>Buyer</th><th class="num">Value</th><th>Keywords</th><th class="num">Score</th><th>Deadline/Pub</th></tr></thead><tbody>{rows}</tbody></table>
</body>
</html>
"""


def run_collector() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DIR.mkdir(parents=True, exist_ok=True)

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    releases = fetch_uk_ocds(size=80)
    parsed = [parse_ocds_release(r, today_str=today_str) for r in releases]
    status_rank = {"open": 0, "unspecified": 1, "expired": 2}
    matches = sorted(
        [p for p in parsed if p["is_tech_match"]],
        key=lambda x: (status_rank.get(x["tender_status"], 2), -x["smb_tech_score"], x["deadline"] or "9999"),
    )
    open_count = sum(1 for m in matches if m["tender_status"] == "open")
    expired_count = sum(1 for m in matches if m["tender_status"] == "expired")
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    snapshot = {
        "schema_version": "nicheradar-c3-v2",
        "generated_at": now_iso,
        "total_scanned": len(parsed),
        "tech_match_count": len(matches),
        "open_tech_match_count": open_count,
        "expired_tech_match_count": expired_count,
        "tech_matches": matches,
    }
    (DATA_DIR / "tenders_latest.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    (SITE_DIR / "index.html").write_text(render_html(snapshot), encoding="utf-8")

    return {"ok": True, "total_scanned": len(parsed), "tech_match_count": len(matches), "open_tech_match_count": open_count, "expired_tech_match_count": expired_count}


if __name__ == "__main__":
    print(json.dumps(run_collector(), ensure_ascii=False, indent=2))
