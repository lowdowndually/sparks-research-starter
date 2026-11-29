# Personal Research Source Finder (Raspberry Pi)

**Status: Prototype; Reddit Data API access not yet approved.** This is a small, read-only example to accompany a developer access request. It does **not** function without an explicitly approved Reddit OAuth client. It is not yet integrated with Open WebUI or the Hailo accelerator.

## Intended purpose

Search public Reddit submissions *only when a user explicitly requests a search*. Record minimal source metadata (IDs, subreddit names, source links, timestamps) in a local SQLite database for deduplication and citation. The prototype does **not** download full posts, comments, user profiles or attachments; does **not** crawl websites or evade access controls; does **not** train or fine-tune AI models; and does **not** post/vote/message.

The long-term goal is a source-grounded personal research workflow for PDFs, forums and other **authorized** data sources, with permitted summaries in an independently reviewed search index. That additional workflow is not implemented in this prototype.

## Reddit requirements

- Explicit authorization to use Reddit's Data API is required **before** attempting API calls. A Reddit account or Devvit app alone does not grant API access.
- Use an OAuth client **approved for this project**; credentials and permissions depend on Reddit's approval.
- The 0.64-second minimum interval is a client-side ceiling, **not** permission to make ~94 requests/minute. The script stops on HTTP 429 and respects near-exhausted API rate-limit headers; lower limits can apply.
- Content use, retention, deletions and AI-related use must remain within Reddit's current terms and your specific grant. Avoid persisting user content without explicit permission and deletion compliance.
- A personal project can become commercial if used to support a business. Accurately describe your uses in the application.

Reddit policies: [Data API Wiki](https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki), [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy), [Data API Terms](https://redditinc.com/policies/data-api-terms).

## Pi setup (after Reddit approval)

```bash
sudo apt update
sudo apt install -y python3-venv
cd ~/sparks-research-starter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
```

Edit `.env` with your **approved** OAuth client credentials, actual Reddit username in the user-agent, and `REDDIT_API_APPROVED=yes`. Do not share or upload `.env`.

Then load your local settings and search:

```bash
set -a; source .env; set +a
python research.py 'raspberry pi overheating' --subreddit raspberry_pi --limit 10
```

Results print as JSON, with minimal metadata stored at `RESEARCH_DB`. All scripts are on demand; no scheduled scraper is included. You can browse a source URL manually. Do not imply API approval from an HTTP response or app creation screen.

## Reddit access request overview

This is the source-code link you can share **once you publish this repository**. Mention that it is a prototype, not an operational bot. The code is intended to be read-only, on-demand, rate-aware and to store limited source metadata, with no raw Reddit content archive or AI training. Reddit must approve external Data API use before operation.

## Before expanding the project

Build consent/access checks, a deletion and retention mechanism for any future user content, test rate-limit handling, strengthen token handling, and assess whether a particular Reddit API grant actually permits local summarization and indexing. Do not plug raw Reddit posts into an AI knowledge base without appropriate authorization.
