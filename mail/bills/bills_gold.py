#!/usr/bin/env python3
"""Build the answer set for mail/bills/run_bills.py from the user's own mailboxes: every phone bill and card statement the
parsers (luoke_mail/bills.py, cards.py) read *and* that passes their checks, with the text it was read from.

  python3 mail/bills/bills_gold.py [--out ~/.luoke-mail/bench/bills_gold.jsonl] [--per-issuer 40]

Read-only (BODY.PEEK). The file holds real mail -- names, amounts, merchants -- so it stays on this machine, under the
app's data folder, never in the repository (CONTRIBUTING: no real mail in issues or tests). Stdlib only, Python 3.9.
"""
from __future__ import annotations

import argparse
import email
import email.policy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)  # mail/
sys.path.insert(0, BENCH)
import mailrepo  # noqa: E402

ROOT = mailrepo.setup()  # the luoke-mail checkout under test (bills.py, bill_extract.py: branch bench-real-mail)

from luoke_mail import bills, cards, config  # noqa: E402
from luoke_mail.credstore import KeychainStore  # noqa: E402
from luoke_mail.mailbox import Mailbox  # noqa: E402

SENDERS = ["10086@139.com"] + list(cards.SENDERS)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(config.CONFIG_DIR, "bench", "bills_gold.jsonl"))
    ap.add_argument("--per-issuer", type=int, default=40, help="newest N per issuer and kind (daily notices: N too)")
    a = ap.parse_args()
    if any(r in os.path.abspath(a.out) for r in (ROOT, os.path.dirname(BENCH))):
        sys.exit("the answer set holds real mail: keep it out of the repository")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    kept: dict[tuple, list] = {}
    for acct in json.load(open(config.CONFIG_PATH))["accounts"]:
        mb = Mailbox(acct["provider"], acct["address"], KeychainStore().get("imap", acct["address"]),
                     host=acct.get("host"), port=acct.get("port"))
        try:
            mb.open(readonly=True)
        except Exception as ex:  # noqa: BLE001
            print(acct["address"].split("@")[1], "skipped:", ex, file=sys.stderr)
            continue
        for sender in SENDERS:
            typ, d = mb.conn.uid("SEARCH", None, "FROM", f'"{sender}"')
            for u in reversed((d[0] or b"").split()):                       # newest first
                typ, data = mb.conn.uid("FETCH", u.decode(), "(INTERNALDATE BODY.PEEK[])")
                raw = next((p[1] for p in data if isinstance(p, tuple)), None)
                if not raw:
                    continue
                meta = next((p[0] for p in data if isinstance(p, tuple)), b"").decode("utf-8", "replace")
                idate = re.search(r'INTERNALDATE "([^"]+)"', meta)
                msg = email.message_from_bytes(raw, policy=email.policy.default)
                subject = str(msg.get("Subject", ""))
                if not (bills.is_bill(sender, subject) or cards.is_statement(sender, subject)):
                    continue
                html = next((p.get_content() for p in msg.walk() if p.get_content_type() == "text/html"), "")
                rec = bills.read(sender, subject, html, idate.group(1) if idate else None)
                if not rec or rec.get("problems"):
                    continue
                key = (rec.get("issuer"), rec.get("kind"))
                if len(kept.setdefault(key, [])) >= a.per_issuer:
                    continue
                kept[key].append({"sender": sender, "subject": subject, "received": idate.group(1) if idate else None,
                                  "kind": rec["kind"], "issuer": rec.get("issuer"), "text": bills.bill_text(html),
                                  "record": rec})
        mb.close()
    with open(a.out, "w") as f:
        for rows in kept.values():
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.chmod(a.out, 0o600)
    for (issuer, kind), rows in sorted(kept.items(), key=lambda x: str(x[0])):
        print(f"{issuer} {kind}: {len(rows)}")
    print("->", a.out)


if __name__ == "__main__":
    main()
