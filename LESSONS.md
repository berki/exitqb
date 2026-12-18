# Lessons Learned (Persistent Memory for Daily Improver)

- **[2026-12-18] Reddit anonymous `.json` blocks datacenter IPs (HTTP 403):** Use HN Algolia API (zero auth, 100% open) + Reddit RSS / authenticated free Reddit API credentials when running in GitHub Actions, rather than anonymous `.json` scraping.
- **[2026-12-18] Quota discipline:** Never feed raw posts into LLM prompts. Always classify pain categories and competitor mentions deterministically in Python first, then write a <50-line `DAILY_SNAPSHOT.md` for the daily `/automation` agent.
