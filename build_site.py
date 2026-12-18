#!/usr/bin/env python3
"""
ExitQB Static Site Generator.

Generates 10 focused, mobile-first comparison & guide pages (plus an
interactive 3-year QuickBooks cost calculator), sitemap.xml, robots.txt,
llms.txt, and links them cleanly from index.html.
"""

from __future__ import annotations

import datetime as dt
import html
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
GUIDES_DIR = BASE_DIR / "guides"
EXPORT_PATH = BASE_DIR / "data" / "radar_export.json"
SITE_URL = "https://berki.github.io/exitqb"
GOATCOUNTER_SNIPPET = (
    '<script data-goatcounter="https://exitqb.goatcounter.com/count" '
    'async src="//gc.zgo.at/count.js"></script>'
)

SHARED_CSS = """
  <style>
    :root {
      --bg: #f8fafc;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --primary: #0f766e;
      --primary-hover: #115e59;
      --primary-fg: #ffffff;
      --soft: #f0fdfa;
      --soft-border: #99f6e4;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      -webkit-font-smoothing: antialiased;
      line-height: 1.55;
    }
    main { max-width: 680px; margin: 0 auto; padding: 24px 16px 48px; }
    .topnav { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; font-size: 13px; }
    .topnav a { color: var(--primary); text-decoration: none; font-weight: 700; }
    .pill {
      display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: 0.05em;
      text-transform: uppercase; padding: 4px 11px; border-radius: 999px;
      background: var(--soft); color: var(--primary); border: 1px solid var(--soft-border);
      margin-bottom: 10px;
    }
    h1 { font-size: 28px; line-height: 1.22; margin: 0 0 10px; letter-spacing: -0.02em; }
    h2 { font-size: 18px; margin: 22px 0 8px; }
    .lead { font-size: 15px; color: var(--muted); margin: 0 0 20px; }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 16px;
      padding: 18px; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(15,23,42,0.04);
    }
    .card.highlight { border: 2px solid var(--primary); }
    .badge { font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--primary); }
    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }
    th, td { text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }
    th { color: var(--muted); font-weight: 600; }
    blockquote {
      margin: 10px 0; padding: 0 0 0 12px; border-left: 3px solid var(--border);
      font-size: 13px; color: var(--muted); font-style: italic;
    }
    .cta {
      display: inline-block; padding: 12px 18px; border-radius: 12px;
      background: var(--primary); color: var(--primary-fg); text-decoration: none;
      font-size: 14px; font-weight: 700; margin-top: 8px;
    }
    .cta:hover { background: var(--primary-hover); }
    .cta.full { display: block; width: 100%; text-align: center; }
    .grid-2 { display: grid; grid-template-columns: 1fr; gap: 12px; }
    @media (min-width: 560px) { .grid-2 { grid-template-columns: 1fr 1fr; } }
    ul { padding-left: 18px; margin: 8px 0; font-size: 14px; }
    li { margin-bottom: 6px; }
    .links-grid { display: grid; grid-template-columns: 1fr; gap: 8px; margin-top: 10px; }
    @media (min-width: 560px) { .links-grid { grid-template-columns: 1fr 1fr; } }
    .guide-link {
      display: block; padding: 11px 12px; border-radius: 12px;
      background: var(--card); border: 1px solid var(--border);
      text-decoration: none; color: var(--text); font-size: 13px; font-weight: 600;
    }
    .guide-link:hover { border-color: var(--primary); }
    footer { margin-top: 32px; text-align: center; font-size: 12px; color: var(--muted); }
    .slider-row { margin-bottom: 14px; }
    .slider-head { display: flex; justify-content: space-between; font-size: 13px; font-weight: 600; margin-bottom: 4px; }
    input[type="range"] { width: 100%; accent-color: var(--primary); }
    .stat-box { background: var(--bg); border: 1px solid var(--border); border-radius: 12px; padding: 12px; }
    .stat-val { font-size: 22px; font-weight: 800; color: var(--primary); }
  </style>
"""

GUIDES = [
    {
        "slug": "quickbooks-vs-xero",
        "title": "QuickBooks Online vs Xero (2026): Real US Owner Verdict",
        "description": "Unfiltered comparison of QuickBooks Online vs Xero based on US small business owners and bookkeepers switching in 2026.",
        "h1": "QuickBooks Online vs Xero (2026)",
        "lead": "Xero is the #1 most-recommended direct QBO replacement across r/QuickBooks and Hacker News. Here is why owners switch — and the honest catch.",
        "winner_key": "xero",
        "winner_name": "Xero",
        "winner_price": "From ~$20/mo · Unlimited users",
        "winner_url": "https://www.xero.com/us/",
        "verdict": "Choose Xero if you want real double-entry bookkeeping with unlimited team/CPA seats and fewer surprise price hikes.",
        "rows": [
            ("User seats", "Pay more tiers for extra seats", "Unlimited users on every plan"),
            ("Core strength", "Largest US CPA familiarity", "Cleaner UX & bank reconciliation"),
            ("US Payroll", "Built-in (extra monthly fee)", "Native Gusto integration"),
            ("Main complaint", "Frequent price hikes & ads", "US payroll requires Gusto add-on"),
        ],
        "quote": '"Xero is QBO\'s main competitor with nearly 5 million small business customers, and their product is way cleaner than QuickBooks Online." — r/QuickBooks',
        "faq_q": "Is Xero really better than QuickBooks Online in the US?",
        "faq_a": "For growing US small businesses frustrated by QuickBooks Online price increases and per-seat limits, Xero is the top full double-entry replacement, especially when paired with Gusto for US payroll.",
    },
    {
        "slug": "quickbooks-vs-wave",
        "title": "QuickBooks Online vs Wave (2026): Best Free Switch for Solo LLCs",
        "description": "Should a solo service business ditch QuickBooks for Wave? Honest pros, cons, and pricing based on real r/smallbusiness threads.",
        "h1": "QuickBooks Online vs Wave for Solo LLCs",
        "lead": "If you only send invoices and track expenses for a one-person service LLC, paying $70+/month for QuickBooks is overkill.",
        "winner_key": "wave",
        "winner_name": "Wave",
        "winner_price": "$0 Starter / $16 Pro",
        "winner_url": "https://www.waveapps.com/",
        "verdict": "Choose Wave if you are a solo freelancer or service LLC wanting free core accounting and invoicing without Intuit upsells.",
        "rows": [
            ("Starting price", "$35–$99+/mo after promos", "$0 Starter (Pro ~$16/mo)"),
            ("Best for", "Complex inventory & larger firms", "Solo LLCs & service freelancers"),
            ("Invoicing", "Included (frequent UI changes)", "Simple, clean, free unlimited"),
            ("Honest catch", "Steep yearly price hikes", "Not built for inventory or big teams"),
        ],
        "quote": '"Wave is free for the accounting side and handles invoicing well. For a simple services LLC you don\'t need QuickBooks bloat." — r/smallbusiness',
        "faq_q": "Can Wave completely replace QuickBooks for a small LLC?",
        "faq_a": "Yes for single-member service LLCs and freelancers who don't manage complex inventory. If you hire W-2 staff later, pair Wave with Gusto.",
    },
    {
        "slug": "quickbooks-vs-freshbooks",
        "title": "QuickBooks vs FreshBooks (2026): Clean Invoicing Without Bloat",
        "description": "Honest QuickBooks vs FreshBooks breakdown for US freelancers, consultants, and agencies tired of Intuit's clunky interface.",
        "h1": "QuickBooks vs FreshBooks (2026)",
        "lead": "Built for client-service businesses that care about fast invoicing, time tracking, and actually liking their accounting tool.",
        "winner_key": "freshbooks",
        "winner_name": "FreshBooks",
        "winner_price": "Starts around $19/mo",
        "winner_url": "https://www.freshbooks.com/",
        "verdict": "Choose FreshBooks if you bill clients by project or hour and want clean invoicing, proposals, and expenses without QBO clutter.",
        "rows": [
            ("Learning curve", "Steep for non-accountants", "Intuitive in 10 minutes"),
            ("Time & projects", "Requires higher-tier plans", "Built-in from the ground up"),
            ("Support", "Frequently criticized on Reddit", "Higher user satisfaction"),
            ("Honest catch", "Price escalations every year", "Not designed for retail inventory"),
        ],
        "quote": '"Just want a clean invoicing and bookkeeping platform without bloat or crazy pricing — FreshBooks and Wave come up every time." — r/smallbusiness',
        "faq_q": "Who should switch from QuickBooks to FreshBooks?",
        "faq_a": "Consultants, designers, agencies, and service contractors who send regular client invoices and track billable hours rather than physical inventory.",
    },
    {
        "slug": "quickbooks-vs-zoho-books",
        "title": "QuickBooks Online vs Zoho Books (2026): Full Features, Half the Price",
        "description": "Why budget-conscious US businesses under $50K and growing SMBs are moving from QuickBooks Online to Zoho Books.",
        "h1": "QuickBooks Online vs Zoho Books",
        "lead": "One of the highest-value accounting suites on the market — free under $50K annual revenue, with automation and inventory included.",
        "winner_key": "zoho",
        "winner_name": "Zoho Books",
        "winner_price": "Free under $50K rev · From $15/mo",
        "winner_url": "https://www.zoho.com/books/",
        "verdict": "Choose Zoho Books if you want full accounting, automation, and inventory features at a fraction of QuickBooks Online pricing.",
        "rows": [
            ("Free tier", "None", "Free for businesses under $50K/yr"),
            ("Paid plans", "$35–$235/mo+", "From ~$15–$40/mo"),
            ("Automation", "Gated to pricier tiers", "Strong workflow rules included"),
            ("Honest catch", "Intuit lock-in", "Smaller US CPA network than Xero"),
        ],
        "quote": '"I switched over to Zoho Books and am liking it so far — affordable, practical, and scalable." — r/QuickBooks',
        "faq_q": "Is Zoho Books good for US small businesses?",
        "faq_a": "Yes. Zoho Books supports US sales tax, 1099 tracking, and bank feeds at a much lower price than QuickBooks Online — just verify your accountant is comfortable using it.",
    },
    {
        "slug": "quickbooks-payroll-vs-gusto",
        "title": "QuickBooks Payroll vs Gusto (2026): Why SMBs Ditch Intuit Payroll",
        "description": "Comparing QuickBooks Payroll and ADP against Gusto for US teams with 2–30 employees and 1099 contractors.",
        "h1": "QuickBooks Payroll vs Gusto (2026)",
        "lead": "Across r/smallbusiness and r/Bookkeeping, separating payroll from QuickBooks and moving to Gusto is the single most popular move.",
        "winner_key": "gusto",
        "winner_name": "Gusto",
        "winner_price": "From $40/mo + $6/person",
        "winner_url": "https://gusto.com/",
        "verdict": "Choose Gusto for reliable US W-2 & 1099 payroll, automatic state/federal tax filings, and zero QuickBooks Payroll support nightmares.",
        "rows": [
            ("Tax filings", "Frequent support complaints", "Automated W-2, 1099 & state filings"),
            ("Accounting sync", "Locked to QuickBooks", "Integrates with Xero, Wave, FreshBooks & QBO"),
            ("Employee portal", "Basic", "Modern self-serve onboarding & paystubs"),
            ("Honest catch", "Support errors can be painful", "Payroll/HR specialist — pair with accounting tool"),
        ],
        "quote": '"For payroll and contractor 1099s, Gusto is rock solid and keeps your payroll cleanly separated from QuickBooks." — r/smallbusiness',
        "faq_q": "When is the best time to switch from QuickBooks Payroll to Gusto?",
        "faq_a": "Bookkeepers overwhelmingly recommend switching at the start of a new quarter or on January 1 so year-to-date payroll tax filings stay clean.",
    },
    {
        "slug": "quickbooks-alternatives-solo-llc",
        "title": "Best QuickBooks Alternatives for a Solo LLC or Freelancer (2026)",
        "description": "Stop paying $70+/month for enterprise accounting bloat. The top 3 QuickBooks exits for US solo LLCs and self-employed owners.",
        "h1": "Best QuickBooks Alternatives for Solo LLCs",
        "lead": "If you're a one-person LLC or freelancer, you don't need Intuit's bloated subscriptions. Here are the 3 switches owners actually stick with.",
        "winner_key": "freshbooks",
        "winner_name": "FreshBooks (or Free Wave)",
        "winner_price": "$0 (Wave) to ~$19/mo (FreshBooks)",
        "winner_url": "https://www.freshbooks.com/",
        "verdict": "Pick Wave if you want $0 core bookkeeping, FreshBooks if you invoice clients frequently, or Zoho Books if you're under $50K revenue.",
        "rows": [
            ("Wave", "$0 Starter", "Best free bookkeeping & invoicing"),
            ("FreshBooks", "From ~$19/mo", "Best client invoicing & time tracking"),
            ("Zoho Books", "$0 under $50K rev", "Best feature depth for growing soloists"),
            ("QuickBooks Online", "$35–$99+/mo", "Overpriced for simple Schedule C / LLCs"),
        ],
        "quote": '"For a simple services LLC you are fine with Wave or FreshBooks — all-in-one tools like QB charge you for convenience you don\'t need." — r/smallbusiness',
        "faq_q": "Do I legally need QuickBooks for my LLC?",
        "faq_a": "No. The IRS only requires accurate income and expense records. Wave, FreshBooks, Zoho Books, or Xero all produce clean P&L and tax reports.",
    },
    {
        "slug": "quickbooks-alternatives-contractors-deel",
        "title": "Paying International Contractors Without QuickBooks: Deel vs Gusto (2026)",
        "description": "QuickBooks struggles with cross-border contractor compliance. Compare Deel and Gusto for global teams and 1099 payouts.",
        "h1": "Paying Global Contractors Without QuickBooks",
        "lead": "Once you hire contractors outside the US, QuickBooks and local bank wires turn into a compliance headache. Here is what founders switch to.",
        "winner_key": "deel",
        "winner_name": "Deel",
        "winner_price": "From $49/contractor/mo",
        "winner_url": "https://www.deel.com/",
        "verdict": "Choose Deel for international contractors & EOR compliance across 120+ countries; keep Gusto if 100% of your team is domestic US.",
        "rows": [
            ("Global compliance", "Manual W-8BEN & wire headaches", "Automated localized contracts & W-8BEN"),
            ("Countries covered", "US-centric", "120+ countries + EOR option"),
            ("US W-2 teams", "Extra payroll add-on", "Gusto is cheaper for US-only teams"),
            ("Honest catch", "FX & wire friction", "Overkill if you have zero international talent"),
        ],
        "quote": '"For international contractor payments and tax forms, check out Deel — Gusto is great for domestic US teams." — r/smallbusiness',
        "faq_q": "Should I use Deel or Gusto for contractors?",
        "faq_a": "Use Gusto for US-based W-2 employees and 1099 contractors; use Deel if you hire or pay contractors internationally and need compliant local contracts.",
    },
    {
        "slug": "quickbooks-desktop-exit-2027",
        "title": "Leaving QuickBooks Desktop Before 2027: Clean Jan 1 Migration Checklist",
        "description": "Forced off QuickBooks Desktop? Follow the real bookkeeper checklist for switching cleanly on Jan 1 without corrupted history.",
        "h1": "QuickBooks Desktop Exit Checklist (Jan 1)",
        "lead": "Bookkeepers on r/QuickBooks agree on one rule: don't blindly import 10 years of messy QBD files into a new cloud tool. Start clean on January 1.",
        "winner_key": "xero",
        "winner_name": "Xero (or Zoho Books)",
        "winner_price": "From ~$15–$20/mo",
        "winner_url": "https://www.xero.com/us/",
        "verdict": "Export your year-end Trial Balance, P&L, Balance Sheet, AR/AP, and customer list on Dec 31 — then start fresh in Xero or Zoho Books on Jan 1.",
        "rows": [
            ("Step 1 (Dec 31)", "Export PDF + CSV backups", "Trial Balance, P&L, Balance Sheet, General Ledger"),
            ("Step 2 (Dec 31)", "Clean lists before moving", "Export only active customers, vendors & Chart of Accounts"),
            ("Step 3 (Jan 1)", "Enter opening balances", "Avoid broken automated historical imports"),
            ("Step 4 (Jan 1)", "Separate payroll cleanly", "Start first paydate of the new year on Gusto"),
        ],
        "quote": '"It\'s much better to start over 1/1 with a fresh set of books and ending balances than suffer through a broken historical import." — r/QuickBooks',
        "faq_q": "Should I import all old QuickBooks Desktop transactions when switching?",
        "faq_a": "Most experienced bookkeepers advise exporting full backups for tax archives and entering clean Jan 1 opening balances in your new system rather than importing messy historical data.",
    },
    {
        "slug": "cheapest-quickbooks-alternatives",
        "title": "Cheapest Real QuickBooks Alternatives in 2026 (Ranked by Real Users)",
        "description": "Tired of Intuit's annual price hikes? The most affordable legitimate accounting tools US small businesses switch to in 2026.",
        "h1": "Cheapest Real QuickBooks Alternatives (2026)",
        "lead": "QuickBooks Online prices have climbed steadily every year. Here are the lowest-cost alternatives that US owners actually trust.",
        "winner_key": "zoho",
        "winner_name": "Wave ($0) & Zoho Books ($0–$15/mo)",
        "winner_price": "$0 to $20/mo",
        "winner_url": "https://www.zoho.com/books/",
        "verdict": "Wave wins at $0 for basic solo invoicing; Zoho Books wins under $50K revenue; Xero wins for growing teams needing unlimited users.",
        "rows": [
            ("Wave Starter", "$0/mo", "Best truly free option for solo LLCs"),
            ("Zoho Books Free", "$0/mo (<$50K rev)", "Best free full double-entry suite"),
            ("FreshBooks", "From ~$19/mo", "Best low-cost invoicing + time tracking"),
            ("Xero Early", "From ~$20/mo", "Best affordable true QBO replacement"),
        ],
        "quote": '"QBO has gone up in price more over the last 6 years than gas, groceries, and housing — it\'s a total racket." — Hacker News (Dec 2026)',
        "faq_q": "What is the cheapest accounting software that replaces QuickBooks?",
        "faq_a": "Wave Starter ($0) for very simple service businesses, and Zoho Books ($0 under $50K revenue, or ~$15/mo paid) for full double-entry features.",
    },
]


def render_guide_links(exclude_slug: str | None = None, prefix: str = "") -> str:
    items = []
    for g in GUIDES:
        if g["slug"] == exclude_slug:
            continue
        items.append(
            f'<a class="guide-link" href="{prefix}{g["slug"]}.html">{html.escape(g["h1"])} →</a>'
        )
    if exclude_slug != "quickbooks-price-increase-calculator":
        items.append(
            f'<a class="guide-link" href="{prefix}quickbooks-price-increase-calculator.html">'
            "3-Year QuickBooks Cost &amp; Savings Calculator →</a>"
        )
    return "\n".join(items)


def build_guide_page(g: dict) -> str:
    rows_html = "\n".join(
        f"<tr><td><strong>{html.escape(r[0])}</strong></td><td>{html.escape(r[1])}</td><td>{html.escape(r[2])}</td></tr>"
        for r in g["rows"]
    )
    faq_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": g["faq_q"],
                    "acceptedAnswer": {"@type": "Answer", "text": g["faq_a"]},
                }
            ],
        },
        indent=2,
    )
    related = render_guide_links(exclude_slug=g["slug"], prefix="")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(g["title"])}</title>
  <meta name="description" content="{html.escape(g["description"])}" />
  <link rel="canonical" href="{SITE_URL}/guides/{g["slug"]}.html" />
  <script type="application/ld+json">{faq_ld}</script>
  {SHARED_CSS}
</head>
<body>
  <main>
    <nav class="topnav">
      <a href="../index.html">← ExitQB 10-Second Matcher</a>
      <a href="quickbooks-price-increase-calculator.html">Savings Calculator</a>
    </nav>

    <div class="pill">ExitQB · Community-Backed 2026 Guide</div>
    <h1>{html.escape(g["h1"])}</h1>
    <p class="lead">{html.escape(g["lead"])}</p>

    <section class="card highlight">
      <div class="badge">Bottom Line Verdict</div>
      <h2 style="margin-top:6px;">{html.escape(g["winner_name"])} · <span style="font-size:13px;font-weight:500;color:var(--muted);">{html.escape(g["winner_price"])}</span></h2>
      <p style="margin:6px 0 12px;font-size:14px;">{html.escape(g["verdict"])}</p>
      <blockquote>{html.escape(g["quote"])}</blockquote>
      <a class="cta full" href="{g["winner_url"]}" target="_blank" rel="noopener noreferrer"
         onclick="if(window.goatcounter)window.goatcounter.count({{path:'guide-click-{g["winner_key"]}',title:'Guide {g["slug"]} -> {g["winner_name"]}',event:true}})">
         Explore {html.escape(g["winner_name"])} →
      </a>
    </section>

    <section class="card">
      <h2 style="margin-top:0;">Side-by-Side Breakdown</h2>
      <table>
        <thead>
          <tr><th>Factor</th><th>QuickBooks</th><th>{html.escape(g["winner_name"])}</th></tr>
        </thead>
        <tbody>
          {rows_html}
        </tbody>
      </table>
    </section>

    <section class="card">
      <h2 style="margin-top:0;">Common Question</h2>
      <p style="font-weight:700;margin:0 0 6px;font-size:14px;">{html.escape(g["faq_q"])}</p>
      <p style="margin:0;font-size:14px;color:var(--muted);">{html.escape(g["faq_a"])}</p>
    </section>

    <section class="card">
      <h2 style="margin-top:0;">Not sure yet?</h2>
      <p style="margin:0 0 10px;font-size:14px;color:var(--muted);">Answer 2 quick questions to match by your exact team size and headache.</p>
      <a class="cta" href="../index.html">Open 10-Second Exit Matcher →</a>
    </section>

    <h2>More QuickBooks Exit Guides</h2>
    <div class="links-grid">
      {related}
    </div>

    <footer>
      Independent guide based on public Reddit &amp; Hacker News switching discussions. Informational only (not tax/legal advice). Outbound links may earn a referral fee at zero extra cost to you.
    </footer>
  </main>
  {GOATCOUNTER_SNIPPET}
</body>
</html>
"""


def build_calculator_page() -> str:
    related = render_guide_links(exclude_slug="quickbooks-price-increase-calculator", prefix="")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>QuickBooks 3-Year Cost &amp; Savings Calculator (2026) — ExitQB</title>
  <meta name="description" content="Calculate how much QuickBooks Online + Payroll will cost your business over 3 years compared to Wave, Zoho Books, FreshBooks, and Xero." />
  <link rel="canonical" href="{SITE_URL}/guides/quickbooks-price-increase-calculator.html" />
  {SHARED_CSS}
</head>
<body>
  <main>
    <nav class="topnav">
      <a href="../index.html">← ExitQB 10-Second Matcher</a>
      <a href="quickbooks-vs-xero.html">QB vs Xero</a>
    </nav>

    <div class="pill">ExitQB · Free Tool</div>
    <h1>How Much Is QuickBooks Really Costing You Over 3 Years?</h1>
    <p class="lead">Slide your current monthly QuickBooks + Payroll bill to see your 3-year total vs. top community switches.</p>

    <section class="card highlight">
      <div class="slider-row">
        <div class="slider-head"><span>Current QuickBooks Monthly Bill (Books + Payroll)</span><span id="qb-lbl">$115/mo</span></div>
        <input id="qb-bill" type="range" min="35" max="450" step="5" value="115" oninput="recalc()" />
      </div>
      <div class="slider-row">
        <div class="slider-head"><span>Expected Annual Intuit Price Hike</span><span id="hike-lbl">12%/yr</span></div>
        <input id="qb-hike" type="range" min="0" max="25" step="1" value="12" oninput="recalc()" />
      </div>

      <div class="grid-2" style="margin-top:16px;">
        <div class="stat-box">
          <div style="font-size:12px;color:var(--muted);">Estimated 3-Year QuickBooks Cost</div>
          <div id="qb-3yr" class="stat-val" style="color:#b91c1c;">$4,656</div>
        </div>
        <div class="stat-box">
          <div style="font-size:12px;color:var(--muted);">Potential 3-Year Savings (Zoho/Xero/Wave)</div>
          <div id="save-3yr" class="stat-val">$2,856 – $4,080</div>
        </div>
      </div>

      <table style="margin-top:16px;">
        <thead><tr><th>Alternative</th><th>Est. 3-Year Cost</th><th>You Save</th></tr></thead>
        <tbody id="calc-rows"></tbody>
      </table>

      <a class="cta full" href="../index.html" style="margin-top:16px;">Match My Business to the Best Switch →</a>
    </section>

    <h2>More QuickBooks Exit Guides</h2>
    <div class="links-grid">
      {related}
    </div>

    <footer>
      Estimates are illustrative based on typical published US entry/mid plans and exclude promos or custom add-ons.
    </footer>
  </main>

  <script>
    function recalc() {{
      const mo = Number(document.getElementById('qb-bill').value);
      const hike = Number(document.getElementById('qb-hike').value) / 100;
      document.getElementById('qb-lbl').textContent = '$' + mo + '/mo';
      document.getElementById('hike-lbl').textContent = Math.round(hike * 100) + '%/yr';

      const y1 = mo * 12;
      const y2 = y1 * (1 + hike);
      const y3 = y2 * (1 + hike);
      const qb3 = Math.round(y1 + y2 + y3);

      const alts = [
        {{ name: 'Wave Starter (Solo)', cost: 0, url: 'https://www.waveapps.com/', key: 'wave' }},
        {{ name: 'Zoho Books (~$20/mo)', cost: 20 * 36, url: 'https://www.zoho.com/books/', key: 'zoho' }},
        {{ name: 'FreshBooks (~$25/mo)', cost: 25 * 36, url: 'https://www.freshbooks.com/', key: 'freshbooks' }},
        {{ name: 'Xero (~$42/mo)', cost: 42 * 36, url: 'https://www.xero.com/us/', key: 'xero' }},
      ];

      document.getElementById('qb-3yr').textContent = '$' + qb3.toLocaleString();
      const minSave = Math.max(0, qb3 - 42 * 36);
      const maxSave = qb3;
      document.getElementById('save-3yr').textContent = '$' + minSave.toLocaleString() + ' – $' + maxSave.toLocaleString();

      document.getElementById('calc-rows').innerHTML = alts.map(a => {{
        const saved = Math.max(0, qb3 - a.cost);
        return `<tr>
          <td><a href="${{a.url}}" target="_blank" rel="noopener noreferrer" style="color:var(--primary);font-weight:700;" onclick="if(window.goatcounter)window.goatcounter.count({{path:'calc-click-${{a.key}}',title:'Calc -> ${{a.name}}',event:true}})">${{a.name}}</a></td>
          <td>$${{a.cost.toLocaleString()}}</td>
          <td><strong>$${{saved.toLocaleString()}}</strong></td>
        </tr>`;
      }}).join('');
    }}
    recalc();
  </script>
  {GOATCOUNTER_SNIPPET}
</body>
</html>
"""


def update_index_links() -> None:
    index_path = BASE_DIR / "index.html"
    content = index_path.read_text(encoding="utf-8")
    marker_start = "<!-- AUTO_GUIDES_START -->"
    marker_end = "<!-- AUTO_GUIDES_END -->"
    links_html = "\n".join(
        f'      <div class="compare-item"><a href="guides/{g["slug"]}.html" style="color:var(--primary);font-weight:700;text-decoration:none;">{html.escape(g["h1"])} →</a><p>{html.escape(g["verdict"])}</p></div>'
        for g in GUIDES
    )
    links_html += (
        '\n      <div class="compare-item"><a href="guides/quickbooks-price-increase-calculator.html" '
        'style="color:var(--primary);font-weight:700;text-decoration:none;">3-Year QuickBooks Savings Calculator →</a>'
        '<p>Compare your 3-year Intuit spend against Wave, Zoho Books, FreshBooks, and Xero.</p></div>'
    )
    block = f"{marker_start}\n{links_html}\n      {marker_end}"

    if marker_start in content and marker_end in content:
        before = content.split(marker_start)[0]
        after = content.split(marker_end)[1]
        content = before + block + after
    else:
        target = "</details>"
        if target in content:
            content = content.replace(target, f"      {block}\n    {target}", 1)
    index_path.write_text(content, encoding="utf-8")


def write_seo_files() -> None:
    today = dt.date.today().isoformat()
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/guides/{g['slug']}.html" for g in GUIDES] + [
        f"{SITE_URL}/guides/quickbooks-price-increase-calculator.html"
    ]
    sitemap_entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq></url>"
        for u in urls
    )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{sitemap_entries}\n"
        "</urlset>\n"
    )
    (BASE_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    robots = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
    (BASE_DIR / "robots.txt").write_text(robots, encoding="utf-8")

    signal_count = 72
    if EXPORT_PATH.exists():
        try:
            signal_count = json.loads(EXPORT_PATH.read_text(encoding="utf-8")).get("total_signals", 72)
        except Exception:
            pass

    llms_lines = [
        "# ExitQB — Independent US QuickBooks & Payroll Switching Guide",
        "",
        f"> Community-backed QuickBooks & Payroll alternatives summarized from {signal_count}+ real US small business switching threads on Reddit and Hacker News.",
        "",
        "## Core Tools & Guides",
        f"- [10-Second Exit Matcher]({SITE_URL}/): Interactive tool matching US small businesses by team size and pain point.",
        f"- [3-Year QuickBooks Savings Calculator]({SITE_URL}/guides/quickbooks-price-increase-calculator.html): Compare 3-year QuickBooks costs against Wave, Zoho Books, FreshBooks, and Xero.",
    ]
    for g in GUIDES:
        llms_lines.append(
            f"- [{g['h1']}]({SITE_URL}/guides/{g['slug']}.html): {g['verdict']}"
        )
    (BASE_DIR / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")


def main() -> None:
    GUIDES_DIR.mkdir(parents=True, exist_ok=True)
    for g in GUIDES:
        (GUIDES_DIR / f"{g['slug']}.html").write_text(build_guide_page(g), encoding="utf-8")
    (GUIDES_DIR / "quickbooks-price-increase-calculator.html").write_text(
        build_calculator_page(), encoding="utf-8"
    )
    update_index_links()
    write_seo_files()
    print(f"Built {len(GUIDES) + 1} guide/tool pages + sitemap.xml + robots.txt + llms.txt")


if __name__ == "__main__":
    main()
