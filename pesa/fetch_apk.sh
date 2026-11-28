#!/usr/bin/env bash
# android_build command: downloads the encrypted debug APK that pesa/push.sh uploaded, decrypts it to app.apk.
set -euo pipefail
curl -fsSL -o app.apk.enc "https://github.com/macxwhale/pesa-testers/releases/download/pesa-inputs/app.apk.enc"
openssl enc -d -aes-256-cbc -pbkdf2 -in app.apk.enc -out app.apk -pass env:ARTIFACT_PASSPHRASE
rm app.apk.enc
