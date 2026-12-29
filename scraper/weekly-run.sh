#!/bin/bash
# weekly-run.sh — Full Tuesday digest pipeline
#
# 1. Pull latest repo
# 2. Scrape all sources
# 3. Generate digest via Claude API
# 4. Commit new post + health data and push
#
# Cron: 55 11 * * 2 /opt/modern-work-weekly/repo/scraper/weekly-run.sh
# (11:55 AM UTC = 5:55 AM CST / 6:55 AM CDT every Tuesday)

set -euo pipefail

REPO="/opt/modern-work-weekly/repo"
SCRAPER_DIR="$REPO/scraper"
VENV="/opt/modern-work-weekly/scraper/.venv/bin/activate"
LOG="/var/log/mww-weekly.log"
DATE=$(date +%Y-%m-%d)

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

# Hold the same lock deploy.sh and health-run.sh use for their git
# operations, so this run's pull/commit/push/build can't race with either
# of them and corrupt refs/remotes/origin/main -- exactly what silently
# skipped a real deploy on 2026-08-29. This blocks rather than skipping,
# since missing a Tuesday digest is worse than a short wait: deploy.sh's
# own critical section is just a git pull plus at most a Hugo build, so
# normally this clears in seconds. Held for the rest of the script via the
# open file descriptor, released automatically on exit. See MAINTENANCE.md.
LOCK="/var/lock/mww-git.lock"
exec 200>"$LOCK"
flock 200

log "===== Weekly run starting (week of $DATE) ====="

# Activate Python venv
# shellcheck disable=SC1090
source "$VENV"

# Sync repo — discard any local health.json drift first so pull succeeds
cd "$REPO"
git checkout -- site/data/health.json 2>/dev/null || true
git checkout -- site/data/deadlines.json 2>/dev/null || true
git pull origin main >> "$LOG" 2>&1
log "Repo up to date"

# Scrape all sources
log "Running scraper..."
python3 "$SCRAPER_DIR/scraper.py" --force-all >> "$LOG" 2>&1
log "Scraper done"

# Generate digest
log "Running digest..."
python3 "$SCRAPER_DIR/digest.py" >> "$LOG" 2>&1
log "Digest done"

# Add Microsoft Learn page updates in code; the model drops them. Never fatal.
log "Adding documentation pages..."
python3 "$SCRAPER_DIR/add_doc_pages.py" >> "$LOG" 2>&1 || log "WARNING: adding documentation pages failed"

# Regenerate the Tag Universe globe's data from the just-published posts
log "Regenerating Tag Universe graph..."
python3 "$SCRAPER_DIR/generate_graph.py" >> "$LOG" 2>&1
log "Tag Universe graph done"

# Commit anything new
cd "$REPO"
git add site/content/posts/ \
        site/content/exec/ \
        site/static/search.json \
        site/static/universe/index.html \
        site/data/health.json \
        state/health_baseline.json 2>/dev/null || true

if git diff --cached --quiet; then
  log "Nothing new to commit — skipping push"
else
  git commit -m "digest: week of $DATE"
  git push origin main >> "$LOG" 2>&1
  log "Committed and pushed digest for $DATE"

  # Build and deploy immediately — deploy.sh would skip this since the
  # server itself just made the commit (git pull returns "already up to date")
  log "Building Hugo site..."
  cd "$REPO/site"
  hugo --minify --cleanDestinationDir --baseURL "https://modernworkweekly.com" >> "$LOG" 2>&1
  log "Syncing to web root..."
  rsync -a --delete "$REPO/site/public/" /opt/modern-work-weekly/site/public/ >> "$LOG" 2>&1
  log "Site deployed"
fi

log "===== Weekly run complete ====="
