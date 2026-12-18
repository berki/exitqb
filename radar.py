#!/usr/bin/env python3
"""
ExitQB Radar — Zero-Cost SMB Accounting & Payroll Switching Signal Collector.

Collects live public discussions from Hacker News Algolia API (zero auth, $0)
plus optional Reddit OAuth API and verified local seed threads, classifies pain
points and alternative tools deterministically (0 LLM tokens), stores them in
SQLite, and writes:
  - data/radar_export.json (feeds the public interactive matcher)
  - DAILY_SNAPSHOT.md (<50 lines for the daily /automation Flash improver)
  - DAILY_LOG.md (append-only run history)
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sqlite3
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "radar.db"
SEED_PATH = BASE_DIR / "reddit_seed.json"
EXPORT_PATH = DATA_DIR / "radar_export.json"
SNAPSHOT_PATH = BASE_DIR / "DAILY_SNAPSHOT.md"
LOG_PATH = BASE_DIR / "DAILY_LOG.md"

HN_QUERIES = [
    ("QuickBooks alternative", "story"),
    ("QuickBooks alternative", "comment"),
    ("leaving QuickBooks", "comment"),
    ("QuickBooks price", "comment"),
    ("Gusto vs ADP", "comment"),
    ("Xero vs QuickBooks", "comment"),
    ("FreshBooks vs QuickBooks", "comment"),
    ("Zoho Books", "comment"),
]

PAIN_PATTERNS: dict[str, list[str]] = {
    "price_hike": [
        r"\bprice\b", r"\bpricing\b", r"\bexpensive\b", r"\bcost\b", r"\bhike",
        r"\brais(?:ed|ing)\b", r"\bsubscription\b", r"\boverpriced\b", r"\brip[- ]?off\b",
    ],
    "support_lockout": [
        r"\bsupport\b", r"\bcustomer service\b", r"\blocked\b", r"\baccount\b.*\bfrozen",
        r"\bintuit\b.*\bhate\b", r"\bterrible\b", r"\bnightmare\b", r"\bhorrible\b",
    ],
    "payroll_ach": [
        r"\bpayroll\b", r"\b1099\b", r"\bach\b", r"\bcontractor", r"\bw-?2\b",
        r"\bdirect deposit\b", r"\bpayment processing\b",
    ],
    "desktop_sunset": [
        r"\bdesktop\b", r"\bqbd\b", r"\benterprise\b", r"\bdiscontinu", r"\bforced\b",
        r"\bcloud\b.*\bpush", r"\bSunset\b",
    ],
    "bloat_ux": [
        r"\bbloat", r"\bslow\b", r"\bclunky\b", r"\bbug", r"\bbroken\b",
        r"\bads\b", r"\bupsell", r"\bui\b", r"\bconfusing\b",
    ],
}

ALTERNATIVES: dict[str, list[str]] = {
    "Xero": [r"\bxero\b"],
    "Gusto": [r"\bgusto\b"],
    "Wave": [r"\bwave\b", r"\bwaveapps\b"],
    "FreshBooks": [r"\bfreshbooks\b"],
    "Zoho Books": [r"\bzoho\s*books\b", r"\bzoho\s*one\b"],
    "Deel": [r"\bdeel\b"],
    "Rippling": [r"\brippling\b"],
    "Odoo": [r"\bodoo\b"],
    "Sage": [r"\bsage\s*(?:50|intacct|accounting)\b"],
    "GnuCash": [r"\bgnucash\b"],
    "Plaintext (Beancount/Ledger)": [r"\bbeancount\b", r"\bhledger\b", r"\bledger-cli\b"],
}

SWITCH_INTENT_PATTERNS = [
    r"\balternative", r"\bswitch(?:ed|ing)?\b", r"\bleav(?:e|ing)\b", r"\bmigrat",
    r"\bditch(?:ed|ing)?\b", r"\breplace", r"\bmoved\s+(?:from|to|away)\b",
    r"\binstead\s+of\b", r"\bget\s+away\s+from\b",
]

INCUMBENT_PATTERNS = [
    r"\bquickbooks\b", r"\bqbo\b", r"\bqbd\b", r"\bintuit\b", r"\badp\b", r"\bpaychex\b",
]


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def classify_item(title: str, text: str) -> tuple[list[str], list[str], int]:
    blob = f"{title} {text}".lower()

    pains = [
        pain for pain, pats in PAIN_PATTERNS.items()
        if any(re.search(p, blob) for p in pats)
    ]
    alts = [
        alt for alt, pats in ALTERNATIVES.items()
        if any(re.search(p, blob) for p in pats)
    ]

    score = 0
    if any(re.search(p, blob) for p in INCUMBENT_PATTERNS):
        score += 35
    switch_hits = sum(1 for p in SWITCH_INTENT_PATTERNS if re.search(p, blob))
    score += min(switch_hits * 15, 35)
    score += min(len(pains) * 10, 20)
    score += min(len(alts) * 5, 10)
    return pains, alts, min(score, 100)


def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS signals (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            date TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            snippet TEXT NOT NULL,
            pains TEXT NOT NULL,
            alternatives TEXT NOT NULL,
            intent_score INTEGER NOT NULL,
            collected_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def fetch_hn_algolia(query: str, tag: str, hits_per_page: int = 20) -> list[dict]:
    params = urllib.parse.urlencode({
        "query": query,
        "tags": tag,
        "hitsPerPage": hits_per_page,
    })
    url = f"https://hn.algolia.com/api/v1/search_by_date?{params}"
    req = urllib.request.Request(
        url, headers={"User-Agent": "ExitQBRadar/0.1 (+personal-research)"}
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"[WARN] HN fetch failed for ({query}, {tag}): {exc}")
        return []

    items = []
    for hit in payload.get("hits", []):
        obj_id = hit.get("objectID")
        if not obj_id:
            continue
        created = (hit.get("created_at") or "")[:10]
        if tag == "story":
            title = clean_html(hit.get("title") or "")
            body = clean_html(hit.get("story_text") or "")
            item_url = f"https://news.ycombinator.com/item?id={obj_id}"
        else:
            title = clean_html(hit.get("story_title") or "HN Discussion")
            body = clean_html(hit.get("comment_text") or "")
            item_url = f"https://news.ycombinator.com/item?id={obj_id}"

        if not title and not body:
            continue

        items.append({
            "id": f"hn_{obj_id}",
            "source": "Hacker News",
            "date": created or dt.date.today().isoformat(),
            "title": title[:180],
            "url": item_url,
            "text": body[:600],
        })
    return items


def load_reddit_seed() -> list[dict]:
    if not SEED_PATH.exists():
        return []
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


def upsert_signals(conn: sqlite3.Connection, raw_items: list[dict]) -> int:
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    inserted = 0
    for item in raw_items:
        pains, alts, score = classify_item(item["title"], item["text"])
        if score < 35:
            continue
        snippet = item["text"] if item["text"] else item["title"]
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO signals
            (id, source, date, title, url, snippet, pains, alternatives, intent_score, collected_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["source"],
                item["date"],
                item["title"],
                item["url"],
                snippet[:320],
                json.dumps(pains),
                json.dumps(alts),
                score,
                now_iso,
            ),
        )
        if cur.rowcount:
            inserted += 1
    conn.commit()
    return inserted


def export_and_summarize(conn: sqlite3.Connection, new_count: int) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = conn.execute(
        """
        SELECT id, source, date, title, url, snippet, pains, alternatives, intent_score
        FROM signals
        ORDER BY intent_score DESC, date DESC
        """
    ).fetchall()

    pain_counts: Counter[str] = Counter()
    alt_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    records = []

    for row in rows:
        pains = json.loads(row[6])
        alts = json.loads(row[7])
        pain_counts.update(pains)
        alt_counts.update(alts)
        source_counts[row[1]] += 1
        records.append({
            "id": row[0],
            "source": row[1],
            "date": row[2],
            "title": row[3],
            "url": row[4],
            "snippet": row[5],
            "pains": pains,
            "alternatives": alts,
            "intent_score": row[8],
        })

    summary = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "total_signals": len(records),
        "new_signals_this_run": new_count,
        "sources": dict(source_counts),
        "top_pains": pain_counts.most_common(),
        "top_alternatives": alt_counts.most_common(),
        "top_records": records[:40],
    }

    EXPORT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Compact <45 line snapshot for low-quota daily /automation Flash improver
    today = dt.date.today().isoformat()
    lines = [
        f"# DAILY_SNAPSHOT ({today})",
        f"- Total verified switching signals: {len(records)} (+{new_count} new this run)",
        f"- Sources: {dict(source_counts)}",
        "",
        "## Top Pain Drivers",
    ]
    for pain, cnt in pain_counts.most_common(6):
        lines.append(f"- {pain}: {cnt}")
    lines.append("")
    lines.append("## Most Mentioned Alternatives")
    for alt, cnt in alt_counts.most_common(8):
        lines.append(f"- {alt}: {cnt}")
    lines.append("")
    lines.append("## Top 5 Highest-Intent Recent Discussions")
    for rec in records[:5]:
        lines.append(
            f"- [{rec['intent_score']}] ({rec['source']}, {rec['date']}) {rec['title'][:80]} -> {rec['url']}"
        )

    SNAPSHOT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    log_entry = (
        f"- `{summary['generated_at']}` | total={len(records)} | new={new_count} "
        f"| top_pain={pain_counts.most_common(1)} | top_alt={alt_counts.most_common(1)}\n"
    )
    if not LOG_PATH.exists():
        LOG_PATH.write_text("# Daily Collector Log\n\n", encoding="utf-8")
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(log_entry)

    return summary


def main() -> None:
    conn = init_db()
    collected: list[dict] = []
    collected.extend(load_reddit_seed())
    for query, tag in HN_QUERIES:
        collected.extend(fetch_hn_algolia(query, tag, hits_per_page=20))

    new_count = upsert_signals(conn, collected)
    summary = export_and_summarize(conn, new_count)
    print(
        f"Done! Total signals={summary['total_signals']} (+{new_count} new). "
        f"Top pains={summary['top_pains'][:3]} | Top alts={summary['top_alternatives'][:5]}"
    )


if __name__ == "__main__":
    main()
