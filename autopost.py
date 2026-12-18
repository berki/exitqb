#!/usr/bin/env python3
"""
ExitQB Automatic Social Poster (Zero-Cost, Standard Library Only).

Rotates through high-value, non-spammy community data insights from ExitQB
and posts automatically to Bluesky (via official AT Protocol API) and/or
X/Twitter (via official API v2 with OAuth 1.0a) when credentials are present
in environment variables / GitHub Actions Secrets.

Usage:
  python3 autopost.py --dry-run    # Preview today's post without publishing
  python3 autopost.py              # Publish using configured secrets
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SITE_URL = "https://berki.github.io/exitqb"
STATE_PATH = BASE_DIR / "data" / "autopost_state.json"

POSTS = [
    {
        "id": "jan1-checklist",
        "text": (
            "Leaving QuickBooks before Jan 1?\n\n"
            "Top bookkeeper tip: skip messy historical imports. Export year-end backups + start fresh Jan 1 balances.\n\n"
            f"Free checklist: {SITE_URL}/guides/quickbooks-desktop-exit-2027.html"
        ),
        "url": f"{SITE_URL}/guides/quickbooks-desktop-exit-2027.html",
    },
    {
        "id": "qb-vs-xero",
        "text": (
            "Across US small business threads, Xero is the #1 direct QBO replacement — unlimited users & cleaner reconciliation (pair with Gusto for payroll).\n\n"
            f"Comparison: {SITE_URL}/guides/quickbooks-vs-xero.html"
        ),
        "url": f"{SITE_URL}/guides/quickbooks-vs-xero.html",
    },
    {
        "id": "solo-llc",
        "text": (
            "Run a 1-person US service LLC? Paying $70+/mo for QuickBooks is usually overkill.\n\n"
            "Top switches: Wave ($0 books) or FreshBooks.\n\n"
            f"10-sec matcher: {SITE_URL}/guides/quickbooks-alternatives-solo-llc.html"
        ),
        "url": f"{SITE_URL}/guides/quickbooks-alternatives-solo-llc.html",
    },
    {
        "id": "payroll-gusto",
        "text": (
            "Most common move US owners make when frustrated with QuickBooks?\n\n"
            "Separating payroll from bookkeeping and moving W-2/1099s to Gusto.\n\n"
            f"Honest QB Payroll vs Gusto breakdown: {SITE_URL}/guides/quickbooks-payroll-vs-gusto.html"
        ),
        "url": f"{SITE_URL}/guides/quickbooks-payroll-vs-gusto.html",
    },
    {
        "id": "savings-calc",
        "text": (
            "QuickBooks Online price hikes add up fast over 3 years.\n\n"
            "Built a free 3-year cost calculator comparing your current QB bill against Wave, Zoho Books, FreshBooks, and Xero:\n"
            f"{SITE_URL}/guides/quickbooks-price-increase-calculator.html"
        ),
        "url": f"{SITE_URL}/guides/quickbooks-price-increase-calculator.html",
    },
    {
        "id": "global-deel",
        "text": (
            "Paying international contractors through QuickBooks gets messy fast.\n\n"
            "Small business consensus: Gusto for US W-2/1099s, Deel for cross-border contractors.\n\n"
            f"Full guide: {SITE_URL}/guides/quickbooks-alternatives-contractors-deel.html"
        ),
        "url": f"{SITE_URL}/guides/quickbooks-alternatives-contractors-deel.html",
    },
]


def pick_next_post() -> tuple[dict, int]:
    idx = 0
    if STATE_PATH.exists():
        try:
            idx = int(json.loads(STATE_PATH.read_text(encoding="utf-8")).get("next_index", 0))
        except Exception:
            idx = 0
    post = POSTS[idx % len(POSTS)]
    return post, (idx + 1) % len(POSTS)


def save_state(next_idx: int, post_id: str, channels: list[str]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "next_index": next_idx,
        "last_post_id": post_id,
        "last_channels": channels,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    STATE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def post_to_bluesky(text: str, link_url: str) -> str:
    handle = os.environ["BSKY_HANDLE"].strip()
    app_password = os.environ["BSKY_APP_PASSWORD"].strip()

    # 1. Create ATProto session
    sess_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        data=json.dumps({"identifier": handle, "password": app_password}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(sess_req, timeout=15) as resp:
        session = json.loads(resp.read().decode("utf-8"))

    # 2. Build clickable link facet
    text_bytes = text.encode("utf-8")
    url_bytes = link_url.encode("utf-8")
    start = text_bytes.find(url_bytes)
    facets = []
    if start != -1:
        facets.append(
            {
                "index": {"byteStart": start, "byteEnd": start + len(url_bytes)},
                "features": [{"$type": "app.bsky.richtext.facet#link", "uri": link_url}],
            }
        )

    record = {
        "$type": "app.bsky.feed.post",
        "text": text,
        "createdAt": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if facets:
        record["facets"] = facets

    post_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.createRecord",
        data=json.dumps(
            {
                "repo": session["did"],
                "collection": "app.bsky.feed.post",
                "record": record,
            }
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {session['accessJwt']}",
        },
        method="POST",
    )
    with urllib.request.urlopen(post_req, timeout=15) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return res.get("uri", "posted")


def post_to_x(text: str) -> str:
    api_key = os.environ["X_API_KEY"].strip()
    api_secret = os.environ["X_API_SECRET"].strip()
    access_token = os.environ["X_ACCESS_TOKEN"].strip()
    access_secret = os.environ["X_ACCESS_SECRET"].strip()

    endpoint = "https://api.x.com/2/tweets"
    oauth_params = {
        "oauth_consumer_key": api_key,
        "oauth_nonce": secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": access_token,
        "oauth_version": "1.0",
    }

    param_str = "&".join(
        f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
        for k, v in sorted(oauth_params.items())
    )
    base_str = "&".join(
        [
            "POST",
            urllib.parse.quote(endpoint, safe=""),
            urllib.parse.quote(param_str, safe=""),
        ]
    )
    signing_key = (
        f"{urllib.parse.quote(api_secret, safe='')}&"
        f"{urllib.parse.quote(access_secret, safe='')}"
    )
    sig = base64.b64encode(
        hmac.new(signing_key.encode("utf-8"), base_str.encode("utf-8"), hashlib.sha1).digest()
    ).decode("utf-8")
    oauth_params["oauth_signature"] = sig

    auth_header = "OAuth " + ", ".join(
        f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(v, safe="")}"'
        for k, v in sorted(oauth_params.items())
    )

    req = urllib.request.Request(
        endpoint,
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": auth_header,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return res.get("data", {}).get("id", "posted")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    post, next_idx = pick_next_post()
    if args.dry_run:
        print(f"[DRY RUN] Post ID: {post['id']} ({len(post['text'])} chars)\n---\n{post['text']}\n---")
        return

    posted_channels: list[str] = []
    if os.environ.get("BSKY_HANDLE") and os.environ.get("BSKY_APP_PASSWORD"):
        uri = post_to_bluesky(post["text"], post["url"])
        print(f"[Bluesky] Posted {post['id']}: {uri}")
        posted_channels.append("bluesky")

    if all(
        os.environ.get(k)
        for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")
    ):
        tid = post_to_x(post["text"])
        print(f"[X] Posted {post['id']}: {tid}")
        posted_channels.append("x")

    if not posted_channels:
        print("No social credentials configured yet — skipping live post cleanly.")
        return

    save_state(next_idx, post["id"], posted_channels)


if __name__ == "__main__":
    main()
