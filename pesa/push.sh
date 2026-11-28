#!/usr/bin/env bash
# Run on YOUR machine. Builds a PesaTracker debug APK (test ad units, no Crashlytics), masks an SMS
# backup, encrypts both and uploads them to this repo's "pesa-inputs" release (public, encrypted).
# Usage: bash pesa/push.sh [sms-backup.xml|.csv]   (no file: keeps the SMS already uploaded)
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=macxwhale/pesa-testers APP=${PESA_APP:-$HOME/Github/MPESA}
PASS=$HOME/.mobile-agent-testers/pesa-testers.passphrase
enc() { openssl enc -aes-256-cbc -pbkdf2 -salt -in "$1" -out "$2" -pass file:"$PASS"; }
gh release view pesa-inputs -R $REPO >/dev/null 2>&1 ||
  gh release create pesa-inputs -R $REPO --title "PesaTracker test inputs (encrypted)" --notes "Encrypted with ARTIFACT_PASSPHRASE. Uploaded by pesa/push.sh." >/dev/null
export PATH="$PATH:$HOME/development/flutter/bin"
(cd "$APP" && flutter build apk --debug --target-platform android-x64 >/dev/null)
enc "$APP/build/app/outputs/flutter-apk/app-debug.apk" pesa/app.apk.enc
FILES=(pesa/app.apk.enc)
if [ -n "${1:-}" ]; then
  python3 -I pesa/mask_sms.py "$1" > pesa/sms.json
  echo "Masked SMS in pesa/sms.json: read it before it goes up. Upload? [y/N]"; read -r ok; [ "$ok" = y ] || exit 1
  enc pesa/sms.json pesa/sms.json.enc; FILES+=(pesa/sms.json.enc)
  gh variable set PESA_SMS_URL -R $REPO -b "https://github.com/$REPO/releases/download/pesa-inputs/sms.json.enc"
fi
gh release upload pesa-inputs -R $REPO --clobber "${FILES[@]}"
rm -f pesa/*.enc
echo "Uploaded: ${FILES[*]} (APK from $(git -C "$APP" log -1 --format='%h %s'))"
