#!/usr/bin/env bash
# Starts a run on PesaTracker. Usage: bash pesa/run.sh [android personas, default anna,malik] [extra -f k=v ...]
# Android only: iOS and web are off. Analytics/Crashlytics hosts are blocked so tests stay out of the funnel.
set -euo pipefail
P=${1:-anna,malik}; shift || true
gh workflow run agent-testers.yml -R macxwhale/pesa-testers \
  -f android_personas="$P" -f ios_personas=none -f web_personas=none \
  -f app_dir=. -f app_id=com.bunisystems.pesatracker -f framework=custom \
  -f android_build="bash pesa/fetch_apk.sh" -f apk_path=app.apk -f brief=briefs/pesatracker.md \
  -f block_hosts="app-measurement.com firebaselogging-pa.googleapis.com crashlyticsreports-pa.googleapis.com firebase-settings.crashlytics.com app.posthog.com graph.facebook.com" \
  "$@"
sleep 5; gh run list -R macxwhale/pesa-testers --workflow agent-testers.yml -L 1
