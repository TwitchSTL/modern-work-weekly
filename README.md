<div align="center">

![Modern Work Weekly](https://raw.githubusercontent.com/TwitchSTL/modern-work-weekly/main/site/static/images/og-card.png)

[![Hugo Build](https://github.com/TwitchSTL/modern-work-weekly/actions/workflows/hugo-build.yml/badge.svg)](https://github.com/TwitchSTL/modern-work-weekly/actions/workflows/hugo-build.yml)
[![Site](https://img.shields.io/badge/site-modernworkweekly.com-0078d4?style=flat&logo=microsoftedge&logoColor=white)](https://modernworkweekly.com)
[![Python](https://img.shields.io/badge/python-3.12-3776ab?style=flat&logo=python&logoColor=white)](https://python.org)
[![Hugo](https://img.shields.io/badge/hugo-0.128+-ff4088?style=flat&logo=hugo&logoColor=white)](https://gohugo.io)
[![Last Commit](https://img.shields.io/github/last-commit/TwitchSTL/modern-work-weekly?color=0078d4&style=flat)](https://github.com/TwitchSTL/modern-work-weekly/commits/main)
[![License: MIT](https://img.shields.io/badge/license-MIT-22c55e?style=flat)](LICENSE)
[![Support on Ko-fi](https://img.shields.io/badge/support-Ko--fi-ff5e5b?style=flat&logo=ko-fi&logoColor=white)](https://ko-fi.com/ryanarbuckle)

**A self-hosted, fully automated Microsoft 365 change digest.**  
Scraped from 30+ Microsoft sources · Drafted by Claude · Published every Tuesday

</div>

---

![Site preview](docs/screenshots/homepage.png)

<details>
<summary>More screenshots — a digest post, the Executive's Guide, Key Dates</summary>

|  |  |
|---|---|
| ![Technical digest post, with the review-and-send tray open](docs/screenshots/digest-post.png) | ![Executive's Guide](docs/screenshots/exec-guide.png) |

![Key Dates calendar](docs/screenshots/deadlines.png)

</details>

---

## What this is

**Modern Work** is Microsoft's umbrella for identity and access, endpoint and device management, collaboration and productivity, AI and Copilot, employee experience, and security and compliance. Microsoft ships updates across all six continuously.

**Modern Work Weekly** scrapes the official portals across all six, uses the Claude API to draft a structured digest, and publishes it every Tuesday - so engineers can stay current without manually tracking a dozen portals.

Zero Trust is the lens, not a category. Items can carry an optional hidden tag from Microsoft's current Zero Trust vocabulary (Identity, Endpoints, Data, Applications, Infrastructure, Network, AI, SecOps, DevSecOps), so a Copilot DLP change can live under AI & Copilot and still be found as a Data story.

A companion **Executive's Guide** is generated alongside each digest - plain-language briefings for leadership, compliance officers, and IT directors. A **LinkedIn newsletter draft** (long-form, for the Newsletter edition) and a separate **short announcement/teaser post** are also produced, ready to review and post.

No marketing. No filler. Operational signal only.

---

## ⚙️ How it works

```mermaid
flowchart LR
    A["🔍 scraper.py"] --> B[("pending_draft.json")]
    A --> C[("health.json")]
    B --> D["🤖 digest.py"]
    D --> E{{"Claude API\n× 4 calls"}}
    E --> F["📰 Technical Digest"]
    E --> G["📋 Executive's Guide"]
    E --> L["📨 LinkedIn Newsletter Draft"]
    E --> N["📣 LinkedIn Announcement Draft"]
    F --> H["git push"]
    G --> H
    C --> H
    H --> I["⚡ GitHub Actions\nbuild check only"]
    H --> K["🔁 deploy.sh\nLXC cron, every 5 min"]

    K --> J["🌐 modernworkweekly.com"]
    L -.->|"✍️ manual review & post"| M["📣 LinkedIn newsletter"]
    N -.->|"✍️ manual review & post"| M

    classDef labelbox fill:#30363d,stroke:#6e7681,color:#c9d1d9;
    class M labelbox
```

`git push` triggers two independent things: GitHub Actions runs a build check (does `hugo --minify` still succeed?) and stops there - it does **not** deploy. The actual publish path is pull-based: a cron on the LXC itself polls GitHub and does the real build + deploy, entirely separate from GitHub Actions.

The dashed line is the one manual step in the whole pipeline: Claude drafts the LinkedIn edition, but it doesn't get auto-published. Reviewing it, linking the content, and writing the summary before posting is done by hand.

Three cron jobs run automatically on a self-hosted LXC:

| Schedule | Script | What it does |
|---|---|---|
| **Every 5 min** | `deploy.sh` | Git pull → if new commits, Hugo build → deploy. No-op (near-instant) if nothing changed. |
| **Tuesday mornings** | `weekly-run.sh` | Full scrape → Claude draft → push |
| **Every 8 hours** | `health-run.sh` | Known issues refresh + deadline purge → push if changed |

> [!NOTE]
> **Rolling draft:** The scraper accumulates new items into `pending_draft.json` across every run since the last publish. When Tuesday fires, it consumes everything accumulated - nothing gets lost between runs.

> [!NOTE]
> **Why polling instead of a webhook:** the LXC has zero inbound ports open - Cloudflare Tunnel only makes outbound connections, by design. A webhook-triggered deploy would need an inbound endpoint to receive it, which breaks that model. Polling every 5 minutes keeps deployment entirely pull-based, at the cost of up to a 5-minute publish delay - a deliberate tradeoff, not an oversight.

---

## 🔍 Sources scraped

| Category | Sources |
|---|---|
| 🪪 Identity & Access | Entra ID |
| 💻 Endpoint & Device Management | Intune, Autopilot, Intune Customer Success, Windows 365, Windows Autopatch |
| 💬 Collaboration & Productivity | Teams, SharePoint / OneDrive, Exchange Online |
| 🤖 AI & Copilot | Microsoft 365 Copilot, Copilot Studio, Agent 365, Power Platform |
| 🌱 Employee Experience | Microsoft Viva |
| 🛡️ Security & Compliance | Defender XDR, Defender for Endpoint, Defender for Identity, Defender for Office 365, Microsoft Security Response Center, Purview, Global Secure Access, Microsoft Security Blog |
| 📊 Spans multiple pillars | AI at Work Roadmap (renamed from Microsoft 365 Roadmap, 2026-08-25), Microsoft Mechanics |
| 🩺 Known Issues *(every 8h)* | Intune, Autopilot, Windows 365, Defender XDR, Purview, Entra ID, Windows Release Health, Azure Status, M365 Service Status |

---

## 📁 Repository layout

<details>
<summary><strong>scraper/</strong> - Data collection and digest drafting</summary>

| File | Description |
|---|---|
| `scraper.py` | Fetches all sources via RSS, JSON API, or HTML scraping; deduplicates; appends to rolling draft; refreshes `health.json` and `deadlines.json` |
| `digest.py` | Reads `pending_draft.json`, calls Claude API (×4) for technical digest, Executive's Guide, LinkedIn newsletter draft, and LinkedIn announcement post; updates health baseline |
| `sources.py` | Source definitions - URLs, RSS feeds, health flags, and per-source scraping hints |
| `docs_updates.py` | Fetches recent commits to Microsoft's documentation GitHub repos, feeding the digest's optional "Documentation Updates" section |
| `classification_report.py` | Reads `state/classification_stats.json` and prints per-category totals + fallback rate - quick health check on the classification taxonomy |
| `generate_search_index.py` | Builds `site/static/search.json` from all published posts - runs automatically at the end of every `digest.py` publish |
| `generate_graph.py` | Regenerates the Tag Universe globe's data (`site/static/universe/index.html`) from published posts - runs from `weekly-run.sh` right after `digest.py` |
| `linkedin_only.py` | Regenerates only the LinkedIn newsletter draft, announcement post, and tag candidates for an already-published week, without touching the post, Executive's Guide, or search index |
| `og-card.html` | Source for the 1200x627 social preview card (`og-card.png`) |
| `dateutils.py` | Shared date parsing for `scraper.py` and `digest.py` - normalizes the inconsistent date formats across feed types |
| `deploy.sh` | Pulls latest commits, rebuilds Hugo, and rsyncs to the web root |
| `weekly-run.sh` | Tuesday cron entrypoint - scrape → draft → push → build & deploy |
| `health-run.sh` | 8-hour cron entrypoint - health sources + deadline purge → push if changed |
| `combine_posts.py`, `retroactive_exec.py`, `retroactive_reformat.py`, `regen_linkedin_only.py` | One-off maintenance utilities (merging posts, backfilling missed Executive's Guides, reformatting to a new style, regenerating a single LinkedIn draft) - not part of the automated weekly run |

</details>

<details>
<summary><strong>state/</strong> - Run state written on the LXC (some files committed, some gitignored)</summary>

| File | Description |
|---|---|
| `pending_draft.json` | Rolling accumulator - items build across runs, cleared after each publish |
| `seen_items.json` | Dedup tracker - SHA-256 hashes of all previously seen items |
| `health_baseline.json` | Known issue titles at last digest publish - used to diff what's new since last week |
| `weekly_draft_*.json` | Per-run snapshots retained for reference |
| `classification_stats.json` | Per-run category counts and fallback rate, read by `classification_report.py` |
| `deadline_candidates.json` | Retirement and GA items flagged for review as possible Key Dates |
| `archive/` | Pending drafts archived after each publish |

</details>

<details>
<summary><strong>site/</strong> - Hugo static site</summary>

| Path | Description |
|---|---|
| `content/posts/` | Weekly technical digest posts (one `.md` per week) |
| `content/exec/` | Executive's Guide posts (generated alongside each digest) |
| `data/health.json` | Known issues with `is_new` diff flags - homepage shows all, digest pages show new-only |
| `data/deadlines.json` | Key dates calendar - auto-purged of expired entries every 8 hours |
| `layouts/` | Hugo templates - 3-column digest layout with context-aware sidebars |
| `static/css/` | Custom dark-theme styles |
| `static/js/` | Collapsible sections, calendar logic, admin portal links |
| `static/universe/index.html` | Tag Universe - interactive globe of tags/posts, regenerated by `generate_graph.py` each week |
| `static/search.json` | Generated search index, regenerated by `generate_search_index.py` each week |

</details>

<details>
<summary><strong>linkedin/</strong> - LinkedIn newsletter formatting reference</summary>

| File | Description |
|---|---|
| `template.md` | Article-format reference for posting the weekly LinkedIn newsletter edition |
| `formatter.py` | Standalone CLI tool that converts a Hugo digest post (`site/content/posts/*.md`) into a plain-text, LinkedIn-ready paste with emoji section markers and a hashtag block |

</details>

<details>
<summary><strong>infra/</strong> - Infrastructure configuration</summary>

| File | Description |
|---|---|
| `lxc/bootstrap.sh` | Fresh Ubuntu 24.04 LXC setup - installs all dependencies |
| `caddy/Caddyfile` | Caddy reverse proxy config (serves on :8080 behind Cloudflare Tunnel) |
| `cloudflare/tunnel.yml` | Cloudflare Tunnel config reference |

</details>

<details>
<summary><strong>docs/</strong> - Reference documentation</summary>

| File | Description |
|---|---|
| `SETUP.md` | Full initial setup guide - LXC to live site |
| `WEEKLY_WORKFLOW.md` | Weekly pipeline reference and troubleshooting |
| `PIPELINE.md` | Claude API and digest pipeline internals |
| `FRONTEND_HANDOFF.md` | Front-end enhancement plan: design tokens, pillar colors, and sequencing |

Also at the repo root: `MAINTENANCE.md` (day-to-day command reference) and `PROJECT_OVERVIEW.md` (quick re-orientation).

</details>

---

## 🛠️ Tech stack

| Component | Tool |
|---|---|
| Hosting | Ubuntu 24.04 LXC (Proxmox) |
| Web server | Caddy |
| Tunnel | Cloudflare Tunnel → `modernworkweekly.com` |
| Static site | Hugo v0.128+ |
| Scraper | Python 3.12 - requests, BeautifulSoup, feedparser |
| Digest drafting | Claude API (`claude-sonnet-4-6`) |
| CI | GitHub Actions - build check only (`hugo --minify` on push); deploy is pull-based via the LXC cron above, not GitHub Actions |

---

## 📋 Requirements

- Python 3.12+ with dependencies from `scraper/requirements.txt`
- Hugo Extended v0.128+
- Cloudflare Tunnel configured for your domain
- `ANTHROPIC_API_KEY` stored in `/opt/modern-work-weekly/.env` on the LXC

> [!IMPORTANT]
> The API key is never committed to the repo. Store it only in `/opt/modern-work-weekly/.env` on the LXC with `chmod 600`.

---

## ☕ Support

This project is free and open. If it saves you time, [contributions on Ko-fi](https://ko-fi.com/ryanarbuckle) help offset the API costs and keep it running.
