#!/usr/bin/env python3
"""Writes the masked SMS (pesa/mask_sms.py output) into the emulator's inbox, before the app opens.
Dates move forward so the newest SMS is an hour old: Home and budgets show the current month.

Usage (CI, after `adb root`): python3 pesa/seed_sms.py sms.json   |   self-test: --test
"""
import json, re, shlex, subprocess, sys, time
from datetime import datetime, timedelta

DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b|\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")


def shift_body(body, days):
    def one(m):
        try:
            if m[1]:
                d = datetime(int(m[1]), int(m[2]), int(m[3])) + timedelta(days=days)
                return d.strftime("%Y-%m-%d")
            dd, mm, yy = m[4], m[5], m[6]
            d = datetime(int(yy) + (2000 if len(yy) == 2 else 0), int(mm), int(dd)) + timedelta(days=days)
            pad = lambda v, s: f"{v:02d}" if len(s) == 2 else str(v)  # "4/6/26" stays unpadded
            y = f"{d.year % 100:02d}" if len(yy) == 2 else str(d.year)
            return f"{pad(d.day, dd)}/{pad(d.month, mm)}/{y}"
        except ValueError:
            return m[0]
    return DATE.sub(one, body)


def main(path):
    sms = json.load(open(path))
    newest = max(s["date"] for s in sms)
    target = (time.time() - 3600) * 1000
    days = int((target - newest) // 86_400_000)
    # `content` splits a binding on every colon ("18:56", "Ref:"): \\: keeps one in the value.
    # It prints [ERROR] and still exits 0, so check the output, not the exit code.
    q = lambda v: shlex.quote(v.replace(":", "\\:"))
    ok = 0
    for s in sms:
        body = shift_body(s["body"], days)
        cmd = ("content insert --uri content://sms/inbox"
               f" --bind address:s:{q(s['address'])} --bind body:s:{q(body)}"
               f" --bind date:l:{s['date'] + days * 86_400_000} --bind read:i:1")
        r = subprocess.run(["adb", "shell", cmd], capture_output=True, text=True)
        ok += r.returncode == 0 and "ERROR" not in r.stdout + r.stderr
    n = subprocess.run(["adb", "shell", "content query --uri content://sms/inbox --projection _id"],
                       capture_output=True, text=True).stdout.count("Row:")
    print(f"Seeded {ok}/{len(sms)} SMS, moved {days} days; inbox now holds {n}")
    return 0 if n else 1


def demo():
    assert shift_body("on 4/6/26 at 9:07 AM due on 14/07/26", 30) == "on 4/7/26 at 9:07 AM due on 13/08/26"
    assert shift_body("at 2026-06-01 03:09:17 PM on 23/06/2026", 1) == "at 2026-06-02 03:09:17 PM on 24/06/2026"
    print("ok")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["--test"] else sys.exit(main(sys.argv[1]))
