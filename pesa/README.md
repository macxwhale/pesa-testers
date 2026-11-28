# PesaTracker on agent testers

Android-only setup of this template for PesaTracker (private repo `macxwhale/pesatracker`, no app
source here). The APK and the test SMS are uploaded encrypted to the `pesa-inputs` release; runs
decrypt them with the `ARTIFACT_PASSPHRASE` secret (local copy: `~/.mobile-agent-testers/pesa-testers.passphrase`).
Results are encrypted with `results_public.pem` (private key: `~/.mobile-agent-testers/macxwhale_pesa-testers.pem`).

1. `bash pesa/push.sh <sms-backup.xml>`: builds a debug APK (test ads, no Crashlytics), masks the
   SMS (`mask_sms.py`: money senders only; names → fake, phones/refs/accounts → random, amounts
   and dates kept) and uploads both. Without a file, only the APK is replaced.
2. `bash pesa/run.sh [anna,malik]`: starts a run (Android personas from `personas.json`).
3. `bash pesa/collect.sh [run id]`: decrypts into `runs/<id>/` and deletes the run from GitHub.

On the phone, `seed_sms.py` writes the SMS into the inbox before the first launch, with the dates
moved so the newest is an hour old. The brief is `briefs/pesatracker.md`.
Self-tests: `python3 pesa/mask_sms.py --test`, `python3 pesa/seed_sms.py --test`.
