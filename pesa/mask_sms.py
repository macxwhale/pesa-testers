#!/usr/bin/env python3
"""Turn an SMS backup into masked test SMS for the emulator. Runs on YOUR machine only.

Usage: python3 pesa/mask_sms.py <sms-backup.xml | export.csv> [max] > pesa/sms.json

Input: an "SMS Backup & Restore" XML, or a CSV with Type/Date/Sender/Content columns.
Keeps only inbox SMS from money senders (M-Pesa, Airtel, banks; never personal numbers),
the newest <max> (default 400). The wording, sender, amounts, balances, dates and times are kept,
because the parsers need them. Names become fake names (the same person always gets the same
one), and every other number (phones, refs, accounts, till numbers) gets random digits and
letters in the same shape. Check the output before you upload it.
"""
import csv, json, random, re, sys
from datetime import datetime
import xml.etree.ElementTree as ET

# Normalised sender (upper case, letters and digits only) must contain one of these.
MONEY = ("MPESA", "MSHWARI", "AIRTEL", "KCB", "EQUITY", "NCBA", "STANCHART", "CRDB", "NMB",
         "TIGO", "MIXX", "VODACOM", "IANDM", "COOP", "ABSA", "FAMILY", "DTB")
# Capitalised words that are wording, not names (same list as lib/data/sms/mask_sms.dart).
VOCAB = set("""KES KSH KSHS TZS TSH USD UGX EUR GBP BAL BALANCE AVAILABLE ACTUAL ACCOUNT ACC AC REF
REFERENCE ID TID TXN MPESA AIRTEL MONEY PM AM FEE FEES CHARGE CHARGES TRANSACTION COST DATE TIME ON
AT TO FROM IN FOR OF WITH VIA AND BY THE YOUR YOU HAVE HAS BEEN IS WAS WE DEAR CUSTOMER CONFIRMED
THANK THANKS TOTAL AMOUNT NEW CARD DEBIT CREDIT DEBITED CREDITED PAID RECEIVED SENT TRANSFER
TRANSFERRED WITHDRAWN WITHDRAWAL DEPOSIT DEPOSITED PURCHASE PAYMENT SUCCESSFUL SUCCESSFULLY MR MRS
MS MISS DR NO NUMBER CALL HELLO HI BANK MOBILE LOAN OUTSTANDING LIMIT DUE MERCHANT TILL PAYBILL
FULIZA ACCESS DIAL QUERY SELECT DOWNLOAD MY ONEAPP SAFARICOM KCB EQUITY NCBA MSHWARI LOCK SAVINGS
DAILY OK GIVE GET BUY GOODS SERVICES AIRTIME REVERSAL REVERSED PLEASE NOTE CASH AGENT""".split())
TITLES = {"MR", "MRS", "MS", "MISS", "DR"}
TRIGGERS = {"to", "from", "by", "Dear", "Hi", "Hello", "TO", "FROM", "BY", "DEAR"}
FIRST = "JOHN MARY PETER GRACE JAMES ANN DAVID LUCY SAMUEL JANE PAUL ESTHER BRIAN FAITH KEVIN MERCY".split()
LAST = "KAMAU WANJIKU OTIENO AKINYI MWANGI NJERI KIPROTICH MUTHONI OCHIENG ATIENO KARIUKI CHEBET WAFULA".split()
FAKE = [f"{f} {l}" for l in LAST for f in FIRST]  # 208 distinct names
# M-Pesa / bank wording: whatever sits between these and the number, "for account" or the date is a name,
# whatever its case ("sent to Dennis  lusweti 07...").
PARTY = re.compile(r"(?:(?<=\bto )|(?<=\bfrom )|(?<=\bDear ))([A-Za-z][A-Za-z'.&-]*(?:\s+[A-Za-z][A-Za-z'.&-]*){0,4}?)"
                   r"(?=\s+(?:\+?\d|for account|on \d|account|,)|,)")

WORD = re.compile(r"(?<![A-Za-z0-9])[A-Za-z][A-Za-z'&-]*(?![A-Za-z0-9])")
EMAIL = re.compile(r"\S+@\S+\.\w+")
# Kept as they are: dates, times, amounts ("1,896.27", "100.00", "Ksh1,000").
KEEP = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}-\d{1,2}-\d{2,4}|\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}:\d{2}(?::\d{2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+\.\d{1,2}")
TOKEN = re.compile(r"[A-Za-z0-9]*\d[A-Za-z0-9]*")
CURRENCY = re.compile(r"^(KES|KSHS?|TZS|TSH|USD|UGX)(\d+)$", re.I)


def norm(s):
    return re.sub("[^A-Z0-9]", "", s.upper())


class Masker:
    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.names, self.tokens = {}, {}

    def fake_name(self, real, words):
        key = norm(real)
        if key not in self.names:
            self.names[key] = FAKE[len(self.names) % len(FAKE)]
        fake = self.names[key]
        if words == 1:
            fake = fake.split()[0]
        return fake if real.isupper() else fake.title()

    def shape(self, tok):
        # Same token, same replacement: a ref that appears in two SMS still pairs up.
        if tok not in self.tokens:
            r = self.rng
            out = "".join(str(r.randrange(10)) if c.isdigit() else
                          (r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") if c.isupper() else r.choice("abcdefghjkmnpqrstuvwxyz")) if c.isalpha() else c
                          for c in tok)
            if tok.startswith(("07", "01")): out = tok[:2] + out[2:]
            if tok.startswith("254"): out = "254" + out[3:]
            self.tokens[tok] = out
        return self.tokens[tok]

    def names_in(self, t):
        t = PARTY.sub(lambda m: m[0] if norm(m[0]) in VOCAB or m[0].lower() in ("your", "you", "customer")
                      else self.fake_name(m[0], len(m[0].split())), t)
        words = list(WORD.finditer(t))
        masked = [False] * len(words)
        cap = lambda w: w[0].isupper()
        known = lambda w: norm(w) in VOCAB
        def joined(i, dot=False):
            gap = t[words[i - 1].end():words[i].start()]
            return re.fullmatch(r"\.?\s+" if dot else r"\s+", gap) is not None
        for i, m in enumerate(words):
            w = m[0]
            if norm(w) in TITLES:
                for j in range(i + 1, min(i + 5, len(words))):
                    if not joined(j, dot=j == i + 1) or known(words[j][0]): break
                    masked[j] = True
            elif w in TRIGGERS:
                for j in range(i + 1, min(i + 6, len(words))):
                    v = words[j][0]
                    if not joined(j) or not cap(v) or known(v): break
                    masked[j] = True
        i = 0
        while i < len(words):
            j = i
            while j < len(words) and cap(words[j][0]) and not known(words[j][0]) and (j == i or joined(j)): j += 1
            if j - i >= 2: masked[i:j] = [True] * (j - i)
            i = j if j > i else i + 1
        out, pos, i = [], 0, 0
        while i < len(words):
            if not masked[i]: i += 1; continue
            end = i
            while end + 1 < len(words) and masked[end + 1] and joined(end + 1): end += 1
            real = t[words[i].start():words[end].end()]
            out += [t[pos:words[i].start()], self.fake_name(real, end - i + 1)]
            pos, i = words[end].end(), end + 1
        return "".join(out) + t[pos:]

    def body(self, t):
        t = self.names_in(EMAIL.sub("test@example.com", t))
        def tok(m):
            s = m[0]
            if m["keep"] or CURRENCY.match(s): return s  # amounts, dates, times; "Ksh100" too
            short = len(re.sub(r"\D", "", s)) < 4 and not re.search("[A-Za-z]", s)  # "*334#"
            return s if short else self.shape(s)
        return re.sub(f"(?P<keep>{KEEP.pattern})|{TOKEN.pattern}", tok, t)


def read(path):
    if path.endswith(".xml"):
        for s in ET.parse(path).getroot().iter("sms"):
            if s.get("type") == "1":
                yield s.get("address") or "", int(s.get("date") or 0), s.get("body") or ""
    else:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("Type", "Received") != "Received": continue
                ms = int(datetime.strptime(row["Date"], "%d %b %Y %H:%M:%S").timestamp() * 1000)
                yield row.get("Sender") or row.get("Name / Number") or "", ms, row.get("Content") or ""


def main():
    path, cap = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 400
    rows = [r for r in read(path) if any(k in norm(r[0]) for k in MONEY) and not norm(r[0]).isdigit()]
    rows.sort(key=lambda r: r[1])
    m = Masker()
    out = [{"address": a, "date": d, "body": m.body(b)} for a, d, b in rows[-cap:]]
    json.dump(out, sys.stdout, ensure_ascii=False, indent=0)
    print(f"{len(out)} SMS from {len({o['address'] for o in out})} senders, {len(m.names)} names replaced",
          file=sys.stderr)


def demo():
    m = Masker()
    s = m.body("UGCMQAZ1V7 Confirmed. Ksh100.00 sent to EDWARD  OMBAM 0727273819 on 12/7/26 at 6:57 PM. "
               "New M-PESA balance is Ksh1,896.27. Transaction cost, Ksh0.00.")
    assert "EDWARD" not in s and "OMBAM" not in s and "0727273819" not in s and "UGCMQAZ1V7" not in s, s
    assert "Ksh100.00" in s and "Ksh1,896.27" in s and "12/7/26" in s and "6:57 PM" in s, s
    s2 = m.body("Ksh290.00 sent to Dennis  lusweti 0745164258 on 8/6/26 at 9:21 AM.")
    assert "lusweti" not in s2 and "Dennis" not in s2, s2
    assert "2026-06-01 03:09:17" in m.body("from X Y - 126****898 at 2026-06-01 03:09:17 PM via KCB.")
    assert "on 23-06-2026 at 17:03" in m.body("YZLZ03VKP7 on 23-06-2026 at 17:03"), "dashed dates kept"
    assert m.body("UGCMQAZ1V7 x").split()[0] == s.split()[0], "same ref, same replacement"
    s = m.body("Dear Maxwell, KES 10000.00 was transferred from Acc. ending with 0100 to Acc. ending with 3647")
    assert "Maxwell" not in s and "0100" not in s and "3647" not in s and "10000.00" in s, s
    print("ok")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["--test"] else main()
