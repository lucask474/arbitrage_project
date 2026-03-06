#!/bin/bash
# Auto-backup script for macro snapshots to GitHub
# Run via cron: 0 2 * * * cd /opt/arbitrage_project && bash backup_snapshots.sh

set -e

REPO_DIR="/opt/arbitrage_project"
SNAPSHOT_FILE="data/macro_snapshots.json"

# Change to repo directory
cd "$REPO_DIR"

# Check if snapshot file has changes
if ! git diff --quiet "$SNAPSHOT_FILE" 2>/dev/null; then
    echo "[$(date)] Snapshot changes detected. Committing..."
    
    # Configure git if not set
    git config user.email "deploy@arbitrage-edu.local" || \
        git config --global user.email "deploy@arbitrage-edu.local"
    git config user.name "Deploy Bot" || \
        git config --global user.name "Deploy Bot"
    
    # Stage, commit, and push
    git add "$SNAPSHOT_FILE"
    git commit -m "Auto-backup snapshots - $(date +%Y-%m-%d\ %H:%M:%S)"
    
    # Push to origin main (fails gracefully if no network)
    if git push origin main 2>&1; then
        echo "[$(date)] ✓ Backup pushed to GitHub"
    else
        echo "[$(date)] ⚠ Push failed (network issue?). Local backup saved."
    fi
else
    echo "[$(date)] No snapshot changes. Skipping backup."
fi
