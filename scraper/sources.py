"""
sources.py — Microsoft portal source definitions for the scraper.

Each source has:
  - name: display name (also used as the "source" field on scraped items,
    the item_id hash input, and the name shown in Exec Guide citations)
  - url: the "What's New" or release notes page
  - cadence: how often it updates
  - rss: RSS feed URL if available (preferred over HTML scraping)
  - selector: CSS selector for HTML fallback (if no RSS)
  - health: True if this is a known-issues/service-health source (routed separately)
  - json_api: True if the rss field is a JSON endpoint (not RSS/Atom) — uses fetch_json_status()
  - no_item_dates: True if this feed has no real per-item publish date (see
    AI at Work Roadmap below) — tells fetch_rss() to record date=None
    instead of faking "now"

Note: sources used to carry a "category" field ("default classification
bucket"). It was removed 2026-07-17 because it was never actually read
anywhere — classify_item() in scraper.py always classified purely from the
item's title/body text against CLASSIFICATION_KEYWORDS below, regardless of
source. It had drifted into a stale mix of old and new taxonomy labels
across different sources, confusing to read and implying a behavior it
didn't have.

A related-but-different mapping was added back 2026-08-04: SOURCE_PILLARS
below (used by classify_item()) IS actively read, as a priority override
before keyword scoring runs. The distinction that keeps it from rotting the
same way: it's deliberately short, covering only sources whose product name
maps to exactly one pillar with no real ambiguity (e.g. Intune is always
Endpoint & Device Management). Sources that legitimately span multiple
pillars (Microsoft Security Blog, AI at Work Roadmap, Microsoft Security
Response Center, Microsoft Mechanics) are deliberately left out so they
keep going through keyword scoring. See classify_item()'s docstring for why
this was needed — keyword-only classification was misfiring on sources
whose product name contains another pillar's keyword (e.g. "Defender for
**Office** 365" tripping the Collaboration & Productivity "office" keyword,
or "Defender for **Endpoint**" tripping the Endpoint & Device Management
"endpoint" keyword).

Last reviewed: 2026-08-04
Changes from prior version:
  - Added SOURCE_PILLARS (see above) and wired it into classify_item() as a
    priority override for unambiguous single-pillar sources. Confirmed live
    on the 2026-08-04 draft: all 4 non-CVE "Defender for Office 365"
    whats-new items had landed under Collaboration & Productivity instead
    of Security & Compliance, because their titles/bodies contain "Office
    365" and "office" is a Collaboration & Productivity keyword.
  - Added whatsnew_html=True to Intune, Entra ID, Purview, Defender XDR,
    Defender for Endpoint, Defender for Identity, and Defender for Office 365.
    Every source here has an rss field, so run_scraper()'s fetch dispatch
    (json_api > rss > html) always took the rss branch — the whats-new doc
    pages in the url field were configured but never actually scraped, just
    used as citation links. For monthly-cadence TechCommunity blogs, that
    meant a source could return 0 items for weeks at a time whenever the
    blog itself didn't post that week, even though the product's real
    whats-new changelog kept updating. fetch_whatsnew() in scraper.py now
    supplements (not replaces) the RSS fetch for these seven sources.
  - Fixed Defender for Endpoint and Defender for Office 365 rss: both were
    pointing at the generic microsoft-security-blog board, identical to
    Defender XDR and Defender for Identity. Since all four "sources" shared
    one feed, run_scraper()'s cross-source URL dedup kept only the first
    occurrence (Defender XDR) and silently dropped the other three every
    run. Endpoint and Office 365 each have their own dedicated
    TechCommunity board (MicrosoftDefenderATPBlog and
    MicrosoftDefenderforOffice365Blog); Defender for Identity has no
    dedicated board and stays pointed at the shared feed (harmless — it
    just dedups against Defender XDR) but now gets real coverage from
    whatsnew_html instead.
Changes from 2026-07-17 version:
  - Removed the unused per-source "category" field (see note above)
  - Renamed "Microsoft Security Blog (Zero Trust)" to "Microsoft Security
    Blog" — the parenthetical was left over from the old Zero Trust pillar
    taxonomy and no longer reflects how the site is organized
Changes from 2026-06-01 version:
  - Teams: switched from /officeupdates/teams-admin (per-build admin changelog) to
    TechCommunity Teams blog, which publishes monthly "What's New" feature digests
  - SharePoint / OneDrive: switched from support.microsoft.com consumer article to
    learn.microsoft.com admin-oriented page (static, scrapable)
  - Global Secure Access: switched from Windows client release history to the service
    what's-new page (/entra/global-secure-access/whats-new)
  - Defender for Endpoint: URL slug verified — old slug is the LIVE page;
    /whats-new-mde is the archive. No change made.
  - Added rss= entries for 13 sources that previously had rss=None
  - Added Windows Autopatch (was TODO with blank URL)
  - Added Defender for Identity (separate what's-new page from Defender XDR)
  - Added Azure Status and M365 Service Status as public health sources
  - Updated comments on scoped known-issues pages (Purview, Entra, MDE)
"""

SOURCES = [
    # ── Release & Feature Update Sources ──────────────────────────────────────
    {
        "name": "Intune",
        "url": "https://learn.microsoft.com/en-us/intune/intune-service/fundamentals/whats-new",
        "cadence": "weekly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoftintuneblog",
        "selector": "h2, h3, p",
        # RSS-only was returning 0 items on weeks the Intune blog didn't post,
        # even though the whats-new page updates weekly with "Week of ..."
        # service-release sections. See fetch_whatsnew() in scraper.py.
        "whatsnew_html": True,
    },
    {
        "name": "Defender XDR",
        "url": "https://learn.microsoft.com/en-us/defender-xdr/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoft-security-blog",
        "selector": "h2, h3, p",
        "whatsnew_html": True,
    },
    {
        "name": "Entra ID",
        "url": "https://learn.microsoft.com/en-us/entra/fundamentals/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoft-entra-blog",
        "selector": "h2, h3, p",
        "whatsnew_html": True,
    },
    {
        "name": "Teams",
        # Switched from /officeupdates/teams-admin (per-build admin changelog) to the
        # TechCommunity Teams blog, which publishes monthly "What's New in Microsoft Teams"
        # feature digests — the right content level for a weekly digest.
        # Per-build release notes remain at: learn.microsoft.com/en-us/officeupdates/teams-admin
        "url": "https://techcommunity.microsoft.com/t5/microsoft-teams-blog/bg-p/MicrosoftTeamsBlog",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoftteamsblog",
        "selector": "h2, h3, p",
        # Confirmed 2026-08-04: this board's RSS feed doesn't reliably expose a
        # stable per-item publish date for at least one entry ("What's New in
        # Microsoft Teams | April 2026" — clearly April content per its own
        # body text, but recorded with a date of 2026-08-03, matching scrape
        # time rather than true publish time). That entry sat unpublished in
        # pending_draft.json's rolling accumulator since at least 2026-06-02
        # (present in 4+ consecutive weekly archives), its recorded date
        # drifting toward "now" on every re-scrape, until it finally slipped
        # inside the freshness window and got published on 2026-08-04 looking
        # brand new. Same bug class as AI at Work Roadmap below —
        # no_item_dates tells fetch_rss() to record date=None instead of
        # faking "now", so item_age_days() honestly reports unknown age
        # (kept, never wrongly aged out or wrongly certified as fresh)
        # instead of silently laundering stale content as current.
        "no_item_dates": True,
    },
    {
        "name": "Microsoft Security Blog",
        "url": "https://www.microsoft.com/en-us/security/blog/",
        "cadence": "rolling",
        "rss": "https://www.microsoft.com/en-us/security/blog/feed/",
        "selector": None,
    },
    {
        "name": "Purview",
        "url": "https://learn.microsoft.com/en-us/purview/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoft-purview-blog",
        "selector": "h2, h3, p",
        "whatsnew_html": True,
    },
    {
        "name": "SharePoint / OneDrive",
        # Switched from support.microsoft.com consumer article (JS-heavy, not scrapable)
        # to the learn.microsoft.com admin-oriented page — static, consistently structured,
        # and aligned with the rest of the SOURCES entries.
        "url": "https://learn.microsoft.com/en-us/sharepoint/what-s-new-in-sharepoint",
        "cadence": "rolling",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=SPBlog",
        "selector": "h2, h3, p",
    },
    {
        # Renamed by Microsoft from "Microsoft 365 Roadmap" to "AI at Work Roadmap"
        # (MC1461528, ~2026-08-25), which also folded in Dynamics 365/Power
        # Platform/Dataverse content. URL and RSS endpoint are unchanged, only
        # the branding. Forward-only per the 2026-07-17 taxonomy norm: this is
        # a config-level rename only — already-published posts/exec guides and
        # archived state/*.json keep saying "Microsoft 365 Roadmap" and are not
        # retroactively touched.
        "name": "AI at Work Roadmap",
        "url": "https://www.microsoft.com/en-us/microsoft-365/roadmap",
        "cadence": "rolling",
        "rss": "https://www.microsoft.com/en-us/microsoft-365/RoadmapFeatureRSS",
        "selector": None,
        # Confirmed 2026-07-17: this feed has no per-entry publish date — every
        # item comes back stamped with the scrape time itself, which made the
        # freshness filter think every item was brand new regardless of true
        # age. no_item_dates tells fetch_rss() to record date=None instead of
        # faking "now", so age-based filtering correctly treats these items as
        # unknown-age (kept, never wrongly aged out) rather than falsely fresh.
        "no_item_dates": True,
    },
    {
        "name": "Agent 365",
        # Using /category/ URL as no legacy /t5/ path was confirmed for this blog.
        # RSS falls back to M365 blog feed — no dedicated Agent 365 RSS confirmed yet.
        "url": "https://techcommunity.microsoft.com/category/microsoft365/blog/agent-365-blog",
        "cadence": "monthly",
        "rss": "https://www.microsoft.com/en-us/microsoft-365/blog/feed/",
        "selector": "h2, h3, p",
    },
    {
        "name": "Defender for Endpoint",
        # URL slug verified: /whats-new-in-microsoft-defender-endpoint is the LIVE page
        # (active content as of Dec 2025). /whats-new-mde is the ARCHIVE. No change.
        "url": "https://learn.microsoft.com/en-us/defender-endpoint/whats-new-in-microsoft-defender-endpoint",
        "cadence": "monthly",
        # Was pointing at the generic microsoft-security-blog board, same as
        # Defender XDR/Identity/Office 365 below — since all four "sources"
        # shared one feed, cross-source URL dedup in run_scraper() kept only
        # the first occurrence (Defender XDR), so this source and the other
        # two Defender variants never actually got attributed any items.
        # Confirmed 2026-08-04: Defender for Endpoint has its own dedicated
        # TechCommunity blog/board.
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=MicrosoftDefenderATPBlog",
        "selector": "h2, h3, p",
        "whatsnew_html": True,
    },
    {
        "name": "Defender for Identity",
        # Has its own what's-new page separate from the Defender XDR rollup page.
        # Actively updated — confirmed May 2026 content.
        # Confirmed 2026-08-04: unlike Endpoint/Office 365, there is no
        # dedicated TechCommunity blog board for Defender for Identity —
        # its content is folded into the general microsoft-security-blog
        # board. Left pointed there (harmless — dedups against Defender XDR
        # rather than contributing noise) and relies on whatsnew_html for
        # its real coverage.
        "url": "https://learn.microsoft.com/en-us/defender-for-identity/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoft-security-blog",
        "selector": "h2, h3, p",
        "whatsnew_html": True,
    },
    {
        "name": "Defender for Office 365",
        "url": "https://learn.microsoft.com/en-us/defender-office-365/defender-for-office-365-whats-new",
        "cadence": "monthly",
        # Confirmed 2026-08-04: has its own dedicated TechCommunity blog/board,
        # same fix as Defender for Endpoint above.
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=MicrosoftDefenderforOffice365Blog",
        "selector": "h2, h3, p",
        "whatsnew_html": True,
    },
    {
        "name": "Exchange Online",
        "url": "https://learn.microsoft.com/en-us/exchange/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=exchange",
        "selector": "h2, h3, p",
    },
    {
        "name": "Windows 365",
        "url": "https://learn.microsoft.com/en-us/windows-365/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=windows-itpro-blog",
        "selector": "h2, h3, p",
    },
    {
        "name": "Windows Autopatch",
        # No year-specific what's-new page exists for Autopatch.
        # Microsoft publishes monthly "Windows news you can use" posts on the Windows IT Pro
        # blog that serve as the canonical Autopatch update digest.
        "url": "https://techcommunity.microsoft.com/t5/windows-it-pro-blog/bg-p/Windows10Blog",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=windows-itpro-blog",
        "selector": "h2, h3, p",
    },
    {
        "name": "Autopilot",
        "url": "https://learn.microsoft.com/en-us/autopilot/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoftintuneblog",
        "selector": "h2, h3, p",
    },
    {
        # Added 2026-08-29: Ryan flagged that Autopilot device-association /
        # unattended Remote Help content lives on the Intune Customer Success
        # blog specifically, a distinct TechCommunity board from the main
        # Intune blog the "Autopilot" source above already tracks. Confirmed
        # live 2026-08-29: this board's first two items were exactly the
        # gaps flagged — "Introducing device association for Windows
        # Autopilot device preparation" and "Remote Help on Windows:
        # Unattended Support with Remote Sign-In Is Here".
        "name": "Intune Customer Success",
        "url": "https://techcommunity.microsoft.com/category/microsoftintune/blog/intunecustomersuccess",
        "cadence": "rolling",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=IntuneCustomerSuccess",
        "selector": "h2, h3, p",
    },
    {
        "name": "Microsoft 365 Copilot",
        # Monthly "What's New in Microsoft 365 Copilot" posts — the primary Copilot
        # feature update signal for Modern Work engineers.
        # Blog: techcommunity.microsoft.com/category/microsoft365copilot/blog/microsoft365copilotblog
        "url": "https://techcommunity.microsoft.com/category/microsoft365copilot/blog/microsoft365copilotblog",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=Microsoft365CopilotBlog",
        "selector": "h2, h3, p",
        # Added 2026-11-28: the dated Learn changelog alongside the blog.
        # Needs its own parser (see _parse_release_notes_page in
        # scraper.py): releases are full-date h2s with h3 product-area
        # dividers, and only Copilot/agent/AI items are kept (max 10).
        "whatsnew_html": True,
        "whatsnew_mode": "release_notes",
        "whatsnew_url": "https://learn.microsoft.com/en-us/copilot/microsoft-365/release-notes",
    },
    {
        "name": "Copilot Studio",
        # TechCommunity blog for Copilot Studio (formerly Power Virtual Agents) —
        # covers agent-building, connectors, and platform updates.
        # Blog: techcommunity.microsoft.com/category/microsoft365copilot/blog/copilot-studio-blog
        "url": "https://techcommunity.microsoft.com/category/microsoft365copilot/blog/copilot-studio-blog",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=copilot-studio-blog",
        "selector": "h2, h3, p",
        # Added 2026-11-28: Learn "What's new in Copilot Studio". Month
        # headings are h3 under a non-dated h2, so the generic whats-new
        # parser finds nothing; see _parse_month_bullets_page in scraper.py.
        "whatsnew_html": True,
        "whatsnew_mode": "month_bullets",
        "whatsnew_url": "https://learn.microsoft.com/en-us/microsoft-copilot-studio/whats-new",
    },
    {
        "name": "Power Platform",
        # Microsoft Power Platform blog — Power Automate, Power Apps, Power BI updates
        # relevant to Modern Work automation. Hosted at powerplatform.microsoft.com.
        "url": "https://powerplatform.microsoft.com/en-us/blog/",
        "cadence": "monthly",
        "rss": "https://powerplatform.microsoft.com/en-us/blog/feed/",
        "selector": None,
    },
    {
        "name": "Microsoft Viva",
        # TechCommunity blog covering Viva Insights, Viva Learning, Viva Engage,
        # and the broader Viva suite — monthly cadence.
        # Blog: techcommunity.microsoft.com/category/microsoft-viva/blog/microsoftvivablog
        "url": "https://techcommunity.microsoft.com/category/microsoft-viva/blog/microsoftvivablog",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=MicrosoftVivaBlog",
        "selector": "h2, h3, p",
    },
    {
        "name": "Microsoft Security Response Center",
        # MSRC publishes CVE advisories and patch guidance for Windows, Edge, and
        # M365 apps. High-signal source for security-conscious Modern Work engineers.
        "url": "https://msrc.microsoft.com/update-guide/",
        "cadence": "rolling",
        "rss": "https://api.msrc.microsoft.com/update-guide/rss",
        "selector": None,
    },
    {
        "name": "Microsoft Mechanics",
        # Microsoft's official technical how-to YouTube channel — step-by-step videos
        # on deploying and configuring M365 services. YouTube Atom feed via feedparser.
        "url": "https://www.youtube.com/@MicrosoftMechanics",
        "cadence": "rolling",
        "rss": "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ9905MRHxwLZ2jeNQGIWxA",
        "selector": None,
    },
    {
        "name": "Global Secure Access",
        # Switched from Windows client release history (version numbers only) to the
        # service-level what's-new page, which covers feature announcements and updates.
        # Client version tracking (if needed): /entra/global-secure-access/reference-windows-client-release-history
        "url": "https://learn.microsoft.com/en-us/entra/global-secure-access/whats-new",
        "cadence": "monthly",
        "rss": "https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=microsoft-entra-blog",
        "selector": "h2, h3, p",
    },

    # ── Service Health & Known Issues ──────────────────────────────────────────
    # health=True sources are routed to site/data/health.json, not the weekly draft
    {
        "name": "Intune Known Issues",
        "url": "https://learn.microsoft.com/en-us/troubleshoot/mem/intune/known-issues",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    {
        "name": "Windows 365 Known Issues",
        "url": "https://learn.microsoft.com/en-us/troubleshoot/windows-365/known-issues-enterprise",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    {
        "name": "Autopilot Known Issues",
        "url": "https://learn.microsoft.com/en-us/autopilot/known-issues",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    # Autopatch Known Issues — no dedicated known-issues page confirmed.
    # Windows Release Health (below) covers Autopatch-related issues inline.
    # {
    #     "name": "Autopatch Known Issues",
    #     "url": "TODO",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    # Defender for Endpoint Known Issues — removed. The troubleshoot-microsoft-defender-antivirus
    # page is an event log reference (bare numeric event IDs as headings), not a known issues
    # tracker. No MDE-wide known-issues page exists. Re-enable if Microsoft publishes one.
    # {
    #     "name": "Defender for Endpoint Known Issues",
    #     "url": "https://learn.microsoft.com/en-us/defender-endpoint/troubleshoot-microsoft-defender-antivirus",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    # Defender for Office 365 Known Issues — no dedicated known-issues page confirmed.
    # Re-enable if Microsoft publishes one.
    # {
    #     "name": "Defender for Office 365 Known Issues",
    #     "url": "TODO",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    {
        "name": "Defender XDR Known Issues",
        "url": "https://learn.microsoft.com/en-us/defender-xdr/troubleshoot",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    {
        "name": "Purview Known Issues",
        # Scoped to data governance — does not cover DLP, IRM, or communication compliance.
        # No broader /purview/known-issues page was confirmed. Update URL if Microsoft
        # publishes a wider-scoped known-issues page.
        "url": "https://learn.microsoft.com/en-us/purview/data-governance-known-issues",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    {
        "name": "Entra ID Known Issues",
        # Scoped to app provisioning — no single Entra-wide known-issues page exists.
        # The what's-new page (/entra/fundamentals/whats-new) includes deprecation and
        # breaking-change notices, which partially fills the gap.
        "url": "https://learn.microsoft.com/en-us/entra/identity/app-provisioning/known-issues",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    # Teams Known Issues — removed. The page's heading structure results in
    # duplicate URLs across items (all pointing to the same anchor), making
    # the sidebar entries redundant and unhelpful.
    # {
    #     "name": "Teams Known Issues",
    #     "url": "https://learn.microsoft.com/en-us/microsoftteams/known-issues",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    # SharePoint Known Issues — candidate URL needs manual validation before enabling:
    # https://learn.microsoft.com/en-us/troubleshoot/sharepoint/
    # {
    #     "name": "SharePoint Known Issues",
    #     "url": "TODO",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    # OneDrive Known Issues — no dedicated page confirmed.
    # Best proxy is the SharePoint troubleshoot index above.
    # {
    #     "name": "OneDrive Known Issues",
    #     "url": "TODO",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    # Exchange Known Issues — candidate URL needs manual validation before enabling:
    # https://learn.microsoft.com/en-us/troubleshoot/exchange/exchange-online-welcome
    # {
    #     "name": "Exchange Known Issues",
    #     "url": "TODO",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    # Viva Known Issues — candidate URL needs manual validation before enabling:
    # https://learn.microsoft.com/en-us/troubleshoot/viva/
    # {
    #     "name": "Viva Known Issues",
    #     "url": "TODO",
    #     "cadence": "rolling",
    #     "rss": None,
    #     "selector": "h2, h3, p",
    #     "health": True,
    # },
    {
        "name": "Windows Release Health",
        "url": "https://learn.microsoft.com/en-us/windows/release-health/",
        "cadence": "rolling",
        "rss": None,
        "selector": "h2, h3, p",
        "health": True,
    },
    {
        "name": "Azure Status",
        # Public Atom feed, no auth required. Covers Azure infrastructure incidents that
        # can affect M365-dependent services (Exchange Online, Teams, SharePoint).
        "url": "https://status.azure.com",
        "cadence": "rolling",
        "rss": "https://azurestatuscdn.azureedge.net/en-us/status/feed/",
        "selector": None,
        "health": True,
    },
    {
        "name": "Microsoft 365 Service Status",
        # Public JSON endpoint, no auth required. Returns a messages array.
        # json_api=True routes this to fetch_json_status() instead of feedparser.
        # If Graph API access is added later, Message Center replaces this entirely.
        "url": "https://status.office365.com",
        "cadence": "rolling",
        "rss": "https://status.office365.com/api/messages",
        "selector": None,
        "health": True,
        "json_api": True,
    },
]

# Source → pillar overrides, checked by classify_item() before it falls
# back to keyword scoring. See the module docstring above for why this
# exists and why it's safe against the same staleness that killed the old
# per-source "category" field: only sources whose product name is
# unambiguously one pillar are listed here. A source not listed here is
# not an oversight — it's a deliberate signal that the source spans
# multiple pillars and keyword scoring is the right tool for it.
#
# Keys must match SOURCES[]["name"] exactly. Values must be a key of
# CLASSIFICATION_KEYWORDS below.
SOURCE_PILLARS = {
    "Intune": "Endpoint & Device Management",
    "Entra ID": "Identity & Access",
    "Teams": "Collaboration & Productivity",
    "Purview": "Security & Compliance",
    "SharePoint / OneDrive": "Collaboration & Productivity",
    "Defender XDR": "Security & Compliance",
    "Defender for Endpoint": "Security & Compliance",
    "Defender for Office 365": "Security & Compliance",
    # Defender for Identity deliberately NOT locked here (removed 2026-08-11).
    # Unlike the other Defender variants, a meaningful share of its real
    # content (domain investigation, password protection posture) is
    # substantively Identity & Access material, not just Security-flavored
    # detection/response. Falls through to keyword scoring instead, which
    # (combined with the source-name-stripping fix in classify_item()) was
    # verified against 5 historical items: 2 correctly stay Security &
    # Compliance (sensor migration, RPC auditing — "identity" there was only
    # the product's own name), 2 correctly move to Identity & Access (domain
    # investigation, password protection — "identity" reflects real content).
    "Exchange Online": "Collaboration & Productivity",
    "Windows 365": "Endpoint & Device Management",
    "Windows Autopatch": "Endpoint & Device Management",
    "Autopilot": "Endpoint & Device Management",
    "Intune Customer Success": "Endpoint & Device Management",
    "Microsoft 365 Copilot": "AI & Copilot",
    "Copilot Studio": "AI & Copilot",
    "Power Platform": "AI & Copilot",
    "Agent 365": "AI & Copilot",
    "Microsoft Viva": "Employee Experience",
    # Global Secure Access deliberately NOT locked here (removed 2026-08-11,
    # audited alongside the other four Security-locked sources). Unlike
    # Defender XDR/Endpoint/Office 365 and Purview — which were audited at
    # the same time and kept locked because their cross-pillar keyword hits
    # were overwhelmingly single-keyword false positives (e.g. "forms"
    # substring-matching inside "platforms", a stray "endpoint" mention
    # nearly misrouting this week's real "(Preview) AI agent posture risk in
    # Microsoft Defender" Top 5 item into Endpoint & Device Management) —
    # Global Secure Access showed a strong, clean signal: 4/14 historical
    # items were genuine Entra ID identity content sitting in its feed, one
    # hitting 6 Identity & Access keywords at once ("Microsoft Entra ID
    # security updates: What organizations..."). Falls through to keyword
    # scoring (with source-name-stripping) instead.
    # Deliberately NOT listed (span multiple pillars — keep keyword scoring):
    # Microsoft Security Blog, AI at Work Roadmap,
    # Microsoft Security Response Center, Microsoft Mechanics.
}

# Classification keywords — Modern Work practice-area alignment
# Pillars: Identity & Access, Endpoint & Device Management, Collaboration &
# Productivity, AI & Copilot, Employee Experience, Security & Compliance
#
# Reframed 2026-07 from the prior Zero Trust security-pillar taxonomy
# (Identity, Devices, Apps, Data, Network, Visibility & Automation) so the
# site's categories reflect Modern Work practice areas rather than a purely
# security lens. Every keyword from the old taxonomy was preserved and
# redistributed below — nothing was dropped, only regrouped — plus new
# Employee Experience terms since "viva"/"yammer" alone weren't enough
# surface area for that pillar to reliably trigger. Historical posts (through
# 2026-07-14) keep their original Zero Trust category labels; this taxonomy
# applies starting with the next digest (forward-only, no retroactive
# relabeling — avoids breaking links into already-published category
# sections).
CLASSIFICATION_KEYWORDS = {
    "Identity & Access": [
        # unchanged from prior "Identity"
        "entra", "azure ad", "conditional access", "mfa", "passwordless",
        "passkey", "sso", "saml", "oauth", "identity", "authentication",
        "hard-match", "cloud sync", "connect sync", "privileged", "pim",
        "lifecycle workflows", "external mfa", "certificate-based", "cba",
        "entitlement management", "access review", "identity governance",
    ],
    "Endpoint & Device Management": [
        # unchanged from prior "Devices"
        "intune", "autopatch", "mdm", "enrollment", "compliance policy",
        "configuration profile", "remediation", "hotpatch", "windows update",
        "endpoint", "device management", "managed device", "linux", "macos",
        "android enterprise", "apple", "tvos", "visionos", "epm",
        "endpoint privilege", "laps", "firmware",
        # Added 2026-08-11 after a full-corpus keyword-gap audit found this
        # pillar (and Collaboration/AI & Copilot/Employee Experience below)
        # was ~3-4x thinner than Security & Compliance, causing real
        # Endpoint/Windows 365/Autopilot content with no matching keyword to
        # silently default to Security & Compliance. Each addition here was
        # validated against every archived item before landing — "windows
        # 365" and "cloud pc" were confirmed missing entirely despite
        # Windows 365 being a whole locked source; "autopilot" likewise.
        # Two rejected candidates worth remembering: bare "csp" was pulled
        # because it collides with "Cloud Solution Provider" (misrouted real
        # Security Blog content into this pillar); bare "provisioning" was
        # narrowed to "pre-provision" because it collided with Entra ID's
        # HR-driven identity-lifecycle provisioning content (a different,
        # Identity & Access sense of the same word).
        "windows 365", "cloud pc", "settings catalog", "pre-provision",
        "autopilot",
        # Added 2026-08-29 during an Intune classification audit (prompted
        # by Ryan questioning whether locked sources were masking real
        # substance mismatches). Bare "compliance" below (Security &
        # Compliance) has no Endpoint-side counterpart for real
        # device-compliance language that isn't the literal phrase
        # "compliance policy" — confirmed at least one Intune item would
        # score purely on that bare hit with nothing competing. Ties
        # resolve to Endpoint & Device Management (listed first in this
        # dict), so this gives genuine device-compliance content a fair
        # shot instead of defaulting to Security on a technicality.
        "device compliance",
    ],
    "Collaboration & Productivity": [
        # from prior "Apps", minus copilot/viva/yammer/power apps (moved below)
        "teams", "sharepoint", "onedrive", "outlook", "calendar",
        "meeting", "channel", "loop", "planner",
        # Narrowed from bare "forms" to "microsoft forms" 2026-08-29: bare
        # "forms" substring-matches inside "platforms", misrouting Intune
        # items merely mentioning multi-tenant/partner "platforms" into this
        # pillar. Same fix style as the rejected bare "notebook" above.
        "microsoft forms",
        "microsoft 365 apps", "office", "exchange",
        # Added 2026-08-11 (see Endpoint & Device Management comment above
        # for the full audit context). Confirmed real Exchange Online
        # content — GAL visibility settings, distribution list management —
        # had no matching keyword and was defaulting to Security &
        # Compliance. Rejected candidate: "notebook"/"notebooks" — collides
        # with Microsoft 365 Copilot's own "Notebooks" feature name and
        # wrongly pulled several Copilot monthly changelogs out of AI &
        # Copilot; do not re-add without a narrower qualifier.
        "global address list", "distribution list", "resource mailbox",
    ],
    "AI & Copilot": [
        # copilot/ai charts/power apps from prior "Apps" + the AI/agent/Power
        # Platform terms from prior "Visibility & Automation"
        "copilot", "ai charts", "power apps", "copilot studio", "agent 365",
        "shadow ai", "ai gateway", "prompt injection", "llm", "generative ai",
        "power automate", "power platform", "mcp", "ai agent",
        # Added 2026-08-11 (see Endpoint & Device Management comment above).
        # Power Platform is a locked source (SOURCE_PILLARS), so these
        # mainly matter if it's ever unlocked later — but confirmed real,
        # unambiguous Dataverse/Power Pages/Dynamics 365 content with zero
        # prior keyword coverage across the full archive.
        "dataverse", "power pages", "dynamics 365",
        # Added 2026-11-28: newer Copilot/agent product vocabulary that was
        # falling through to DEFAULT_CATEGORY or landing in the wrong pillar
        # (e.g. "Copilot Chat in Outlook" matched Collaboration via "outlook").
        # Microsoft-specific phrases only; Foundry intentionally left out
        # (Azure platform, not Modern Work).
        "copilot chat", "copilot agent", "agent builder", "declarative agent",
        "copilot control system", "copilot credits", "copilot connector",
        "model context protocol", "ai governance", "responsible ai",
        "dspm for ai", "agent mode", "work iq", "researcher agent",
        "analyst agent", "ai builder", "power fx",
    ],
    "Employee Experience": [
        # viva/yammer moved from prior "Apps"; rest are new additions
        "viva", "yammer", "viva engage", "viva insights", "viva learning",
        "viva goals", "employee experience", "engagement", "wellbeing",
        "workplace analytics", "worklab",
        # Added 2026-08-11 (see Endpoint & Device Management comment above).
        # "Research Drop" is Viva's own recurring research-content series
        # title — confirmed real, unambiguous, no collision risk found
        # across the full archive. Employee Experience remains the
        # thinnest pillar (Viva is its only locked source); expanding
        # further needs more real content to validate against, not
        # speculative additions.
        "research drop",
    ],
    "Security & Compliance": [
        # prior "Data" + "Network" + the security-ops portion of prior
        # "Visibility & Automation" (everything except AI/agent terms, which
        # moved to "AI & Copilot" above)
        "purview", "dlp", "sensitivity label", "insider risk", "dspm",
        "information protection", "data loss", "data governance",
        "compliance", "retention", "ediscovery", "communications compliance",
        "records management", "data lifecycle",
        "global secure access", "gsa", "network", "vpn", "firewall", "ztna",
        "remote network", "traffic forwarding", "private access",
        "internet access", "cloud firewall", "network segmentation",
        "defender", "sentinel", "attack disruption", "predictive shielding",
        "secure score", "vulnerability", "threat", "incident", "hunting",
        "secure boot", "security baseline", "cve",
        "xdr", "siem", "soar", "graph api", "powershell", "rest api",
        "automation", "logic app", "workflow", "api", "sdk", "webhook",
    ],
}

# Fallback category for an item that scores zero keyword hits across every
# pillar above. Kept security-leaning on purpose — better to have an
# unrecognized item surface under Security & Compliance for a human to
# reclassify than have it silently disappear into a busy, unrelated pillar.
# See classify_item() in scraper.py: it now reports whether an item's
# category came from a real keyword match or this fallback, and
# write_classification_stats() tracks the fallback rate per run so a rising
# trend is visible instead of discovered by accident.
DEFAULT_CATEGORY = "Security & Compliance"

# Content-emphasis tags — Microsoft's own Zero Trust vocabulary, added
# 2026-08-29 forward-only (no retroactive tagging of already-published
# items, same policy as the 2026-07-17 taxonomy migration and the AI at
# Work Roadmap rename).
#
# These are DELIBERATELY SEPARATE from the six Modern Work practice-area
# pillars above (CLASSIFICATION_KEYWORDS / SOURCE_PILLARS decide primary
# site structure — which section an item lives under). Emphasis tags are a
# secondary, optional, cross-cutting layer: an item keeps its one primary
# pillar for navigation, but can also carry emphasis tags describing what
# it's substantively about when that diverges from its product-driven
# pillar. Motivating case (Ryan, 2026-08-29): DLP for Copilot is correctly
# filed under AI & Copilot as its primary pillar (that's the right site
# section), but its real substance is a Data Security story — Microsoft's
# own RBAC even has a dedicated "Purview Data Security AI Admin" role
# distinct from general Copilot administration. A single-bucket
# classification can't represent that; this can.
#
# The nine EMPHASIS_TAGS follow Microsoft's current Zero Trust vocabulary
# (revised 2026-11-29 against learn.microsoft.com/security/zero-trust/deploy/overview
# and the Zero Trust Workshop delivery guide). Learn now lists seven
# technologies: Identity, Endpoints, Data, Applications, Infrastructure,
# Network and AI. The Workshop adds two pillars that Learn maps to security
# disciplines instead of technologies: SecOps and DevSecOps. AI is no longer
# "emerging"; it is a full pillar with its own workshop. Where the Workshop
# says "Devices", we use Learn's "Endpoints". "Apps" was renamed
# "Applications" to match Learn; "Apps" stays accepted as a legacy alias
# (see EMPHASIS_LEGACY_ALIASES) because a few already-published items carry
# it as a hidden marker and the policy is forward-only.
EMPHASIS_TAGS = [
    "Identity", "Endpoints", "Data", "Applications", "Infrastructure",
    "Network", "AI", "SecOps", "DevSecOps",
]

# Old tag name -> current tag name. Accepted by check_emphasis_tags() so
# already-published markers don't get flagged as unknown.
EMPHASIS_LEGACY_ALIASES = {"Apps": "Applications"}

# The three CISA Zero Trust Maturity Model cross-cutting capabilities
# (Microsoft explicitly aligns its own guidance to CISA's model — see
# learn.microsoft.com/security/zero-trust/cisa-zero-trust-maturity-model-intro).
# Optional, orthogonal to EMPHASIS_TAGS above: describes the *kind* of
# capability an item delivers (visibility tooling vs. automation vs.
# governance/policy) rather than *what* it protects.
EMPHASIS_CAPABILITY_TAGS = [
    "Visibility & Analytics", "Automation & Orchestration", "Governance",
]

# Lightweight keyword sanity-check for emphasis tags Claude assigns during
# digest generation (see digest.py's SYSTEM_PROMPT/EXEC_SYSTEM_PROMPT and
# check_emphasis_tags()). This is NOT how emphasis tags are decided — that
# needs real reading comprehension (e.g. recognizing DLP-for-Copilot is a
# Data story), which keyword matching can't reliably do, per the 2026-08-29
# Intune classification audit. This dict exists only to flag drift: if
# Claude's tag and the keyword signal disagree, or Claude tagged something
# with zero keyword support, it's logged to state/emphasis_stats.json for
# human review, never auto-corrected.
EMPHASIS_KEYWORDS = {
    "Identity": [
        "entra", "azure ad", "conditional access", "mfa", "passwordless",
        "sso", "identity", "authentication", "privileged", "pim",
    ],
    "Endpoints": [
        "intune", "autopatch", "mdm", "enrollment", "endpoint",
        "device management", "managed device", "autopilot",
    ],
    "Data": [
        "purview", "dlp", "sensitivity label", "insider risk", "dspm",
        "information protection", "data loss", "data governance",
        "retention", "ediscovery", "data lifecycle", "data security",
    ],
    "Applications": [
        "teams", "sharepoint", "onedrive", "outlook", "exchange",
        "microsoft 365 apps", "office", "app management", "saas",
    ],
    "Infrastructure": [
        "virtual machine", "container", "kubernetes", "server",
        "hybrid", "on-premises", "workload",
    ],
    "Network": [
        "global secure access", "gsa", "vpn", "firewall", "ztna",
        "remote network", "traffic forwarding", "network segmentation",
    ],
    "SecOps": [
        "defender", "sentinel", "attack disruption", "secure score",
        "vulnerability", "threat", "incident", "hunting", "xdr", "siem",
    ],
    "AI": [
        "copilot", "ai agent", "agent 365", "shadow ai", "ai gateway",
        "prompt injection", "llm", "generative ai", "mcp",
    ],
    "DevSecOps": [
        "github", "azure devops", "devops", "devsecops", "supply chain",
        "ci/cd", "pipeline", "source code", "infrastructure as code",
        "iac", "dependabot", "code scanning", "secret scanning",
    ],
}


# Top 5 "reason tag" -- replaces the bare 1-5 numbering on the site's Top 5
# badges (see digest.py's SYSTEM_PROMPT and tag_top5_categories()'s sibling,
# the {{< reason >}} shortcode). The numbering implied a priority ranking
# that was never really true -- Top 5 selection is Claude's own judgment
# call on newsworthiness each week, not a maintained ranking -- and Ryan
# flagged that readers had no way to tell WHY an item made the cut. Each
# item gets exactly one of these instead, describing the reason it's here:
REASON_TAGS = [
    "Patch Now", "Deadline", "Governance Move", "New Capability",
    "Worth Watching",
]

# Lightweight keyword sanity-check for REASON_TAGS, same pattern and same
# caveat as EMPHASIS_KEYWORDS above: this does not decide the tag (reading
# comprehension can't be replaced by keyword matching -- "Governance Move"
# vs. "New Capability" for a GA feature often turns on what the feature
# actually DOES, not any single word in its description), it only flags
# disagreement for human review in check_reason_tags().
REASON_KEYWORDS = {
    "Patch Now": [
        "cve", "patch", "vulnerability", "rce", "elevation of privilege",
        "security update", "exploited", "critical severity", "cvss",
    ],
    "Deadline": [
        "deadline", "retire", "retirement", "deprecat", "sunset",
        "enforcement", "throttl", "blocked", "must", "before", "expires",
    ],
    "Governance Move": [
        "governance", "policy", "control", "registry", "compliance",
        "conditional access", "audit", "restrict", "block", "approve",
    ],
    "New Capability": [
        "ga", "generally available", "preview", "now available",
        "rolling out", "launches", "introducing", "new feature",
    ],
    # Deliberately no keyword list for "Worth Watching" -- it's the
    # catch-all for anything notable but not urgent, not a topic with its
    # own vocabulary, so there's nothing meaningful to check it against.
}


# Rollout phase keywords
PHASE_KEYWORDS = {
    "Preview": ["preview", "public preview", "private preview", "beta", "in development"],
    "GA": ["generally available", "now available", "ga", "released"],
    "Targeted": ["targeted release", "targeted rollout", "first release"],
    "Broad": ["broad deployment", "full rollout", "all tenants", "worldwide"],
}
