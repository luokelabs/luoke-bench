#!/usr/bin/env python3
"""Candidate sorting questions from the user's own mailbox, with personal details replaced. Takes the mails straight from a snapshot of the app's luoke.db; the models
are asked later, on the replaced text, the way the benchmark asks them.

  sqlite3 "file:$HOME/.luoke-mail/luoke.db?mode=ro" ".backup <snap>/luoke.db"     # snapshots, never the live files
  sqlite3 "file:$HOME/.luoke/mem.db?mode=ro" ".backup <snap>/mem.db"
  "/Applications/螺壳.app/Contents/Resources/python/bin/python3" -I mail/desensitize.py --snap <snap> \
      --limit 300 --out <dir>/triage_candidates.json

Runs on the app's own Python and imports the app's luoke_mail (0.20.2) for reading the store and the memory block,
with its home and memory pointed at the snapshot folder. Mails are spread over the actions the app gave them, at most
--per-kind (2) of one sender's one kind of subject (the same CI failure 40 times is one question); each
candidate keeps the app's verdict (what the app answered back then: a disagreement with a model now marks a
candidate worth a look) and the day the app analysed it (the prompt's 「今天是」).

Works on the mail's fields (sender, recipients, subject, body, attachments) and the memory block, not on the
finished prompt, so a candidate is a mail dict like sets/triage_real.py's and run_triage.py can ask it the app's way.
What is replaced, the same way everywhere in one run (one person keeps one fake name):

- the user's own addresses and every address at a personal mail provider (qq, 163, gmail...) or at the user's own
  domains; company and service senders keep theirs (the domain is part of what makes a mail suspicious or not).
  The questions kept from it went through one more pass by hand: small companies and services got made-up names, and
  their domains follow the new name, so a genuine sender's name and domain still agree
- people's names: senders and recipients from personal addresses, names in greetings and signatures
  (「X 你好」「Hi X」「尊敬的 X」「X 老师 / 先生 / 女士 / 经理」), and the user's names from the memory
- phone numbers, card / account / order / ID numbers (8+ digits, same length), 「尾号 1234」, verification codes
- links: host and the readable path kept (/settings, /pull/12), ids and tokens in the path and every query value
  replaced by junk of the same length and shape, so a link still looks like the service's own link
- GitHub owners and repos (`owner/repo`, github.com/owner/repo, @handle) -> dev-N / project-N; big orgs kept
- attachment names (extension kept), street addresses (a line with 路 / 街 / 号 / 室 replaced as a whole)
- the memory block: run through the same replacements

Amounts and dates stay: they are not who someone is, and the answers hang on them. What a rule cannot catch is
listed per candidate under `review` (possible names, long numbers left, other addresses): a person reads every
candidate before it becomes a question. Output stays in ~/.cache (mode 600); the map of real to fake is not written.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys

APP = "/Applications/螺壳.app/Contents/Resources/python/lib/python3.12/site-packages"

PERSONAL = {"qq.com", "foxmail.com", "163.com", "126.com", "yeah.net", "139.com", "189.cn", "sina.com", "sina.cn",
            "sohu.com", "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com",
            "icloud.com", "me.com", "mac.com", "yahoo.com", "proton.me", "protonmail.com", "aliyun.com", "tom.com"}
SURNAMES = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董袁潘于蒋蔡余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫孔向汤"
FAKE_CN = ["林晓", "周远", "陈嘉", "沈一凡", "顾宁", "许安", "唐悦", "宋知", "孟川", "梁小语", "叶舟", "韩青", "方澄", "苏禾",
           "程朗", "白露", "江遥", "秦朗", "温言", "陆迟"]
FAKE_EN = ["Alex", "Jamie", "Taylor", "Morgan", "Casey", "Riley", "Jordan", "Avery", "Quinn", "Rowan", "Sam", "Drew"]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
URL = re.compile(r"https?://([A-Za-z0-9.-]+)(:\d+)?(/[^\s<>\"'）)】]*)?")
PHONE = re.compile(r"(?<!\d)(\+?86[ -]?)?1[3-9]\d[ -]?\d{4}[ -]?\d{4}(?!\d)|(?<!\d)0\d{2,3}-\d{7,8}(?!\d)|\+\d{1,3}[ -]\d[\d -]{6,14}\d")
LONGNUM = re.compile(r"(?<![\d.])\d{8,}[Xx]?(?![\d.])")
TAIL = re.compile(r"(尾号|末四位|后四位|ending in|ends in)\s*[:：]?\s*(\d{3,4})", re.I)
CODE = re.compile(r"(验证码|校验码|动态码|code|Code|CODE|OTP)[^\d\n]{0,12}(\d{4,8})(?!\d)")
ADDR = re.compile(r"[^\n]{0,30}(省|市|区|县)[^\n]{0,30}(路|街|道|巷|弄)[^\n]{0,12}\d+\s*号[^\n]{0,20}")
GREET = [re.compile(p) for p in (
    r"(?:^|\n)\s*([一-鿿]{2,3})(?:你好|您好|，你好|,你好)",
    r"(?:尊敬的|亲爱的)\s*([一-鿿]{2,3})(?=[，,\s先女老同用会])",
    r"([" + SURNAMES + r"][一-鿿]{1,2})(?=\s?(?:老师|先生|女士|经理|总|同学|主任|医生))",
    r"(?:^|\n)\s*(?:Hi|Hello|Dear|Hey)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)",
    r"(?:Hi|Hello|Dear|Hey|致|To)\s*([一-鿿]{2,3})(?=[,，:：\s])",
    r"(?:^|\n)\s*([一-鿿]{2,3})\s*[,，:：]\s*\n",
    r"(?:Best|Regards|Thanks|Cheers|Sincerely)[,，]?\s*\n\s*([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)",
)]


class Scrub:
    def __init__(self, own: set[str], own_names: set[str], seed: int, handles: set[str] = frozenset()):
        self.rng = random.Random(seed)
        self.own_domains = {a.split("@")[1].lower() for a in own if "@" in a} - PERSONAL
        self.own = {a.lower() for a in own}
        self.own_locals = {a.split("@")[0].lower() for a in own if "@" in a}
        self.names: dict[str, str] = {}
        self.addrs: dict[str, str] = {}
        self.brands: set[str] = set()                       # words naming the companies that write (see main)
        self.gh: dict[str, str] = {}
        self.repos: dict[str, str] = {}
        for n in own_names:
            self.name(n, sure=True)
        self.handles = sorted({h for h in handles | self.own_locals if len(h) >= 4}, key=len, reverse=True)

    NOT_NAMES = {"Your", "You", "Team", "There", "All", "Everyone", "Sir", "Madam", "Customer", "User", "Friend",
                 "Friends", "Member", "Members", "Folks", "Guys", "Developer", "Admin", "Support", "Thanks", "Hello",
                 "Hi", "Dear", "The", "This", "We", "Our", "And", "So", "Uni", "Hue", "Yes", "No", "Ok", "Okay", "Please",
                 "Welcome", "Congrats", "Congratulations", "Good", "Great", "New", "Just", "Now", "Today", "谢谢", "感谢", "用户", "客户", "会员", "朋友", "同学", "大家", "您好"}

    def name(self, real: str, sure: bool = False) -> str:
        real = real.strip()
        if not real or real in self.NOT_NAMES or real.split()[0] in self.NOT_NAMES:
            return real
        if not sure and any(w.lower() in self.brands for w in real.split()):     # 「Thanks, GitHub」 is a company
            return real
        if not sure and re.search(r"[一-鿿]", real) and (real[0] not in SURNAMES or real[-1] in "的了们是在和"):
            return real                                     # 「帐号：」「钱包的」 are not names
        if not sure and not re.search(r"[一-鿿]", real) and len(real) < 3:
            return real
        if real not in self.names:
            pool = FAKE_CN if re.search(r"[一-鿿]", real) else FAKE_EN
            used = set(self.names.values())
            free = [x for x in pool if x not in used] or [f"{pool[0]}{len(self.names)}"]
            self.names[real] = free[0]
        return self.names[real]

    def addr(self, a: str) -> str:
        low = a.lower()
        local, _, dom = low.partition("@")
        if low in self.own:
            return "me@inbox.example"
        if local in self.own_locals:                        # the user under another domain (an alias, a forward)
            if low not in self.addrs:
                self.addrs[low] = f"me{len(self.addrs) + 1}@alias.example"
            return self.addrs[low]
        if dom in PERSONAL or dom in self.own_domains or any(dom.endswith("." + d) for d in self.own_domains):
            if low not in self.addrs:
                self.addrs[low] = f"user{len(self.addrs) + 1}@{'mail' if dom in PERSONAL else 'work'}.example"
            return self.addrs[low]
        return a                                            # a company's or a service's address: kept

    def recipient(self, a: str) -> str:
        if a.endswith(".example"):
            return a
        low = a.lower()
        if low not in self.addrs:
            self.addrs[low] = f"user{len(self.addrs) + 1}@{low.partition('@')[2].split('.')[-2] if '.' in low else 'x'}-mail.example"
        return self.addrs[low]

    def junk(self, tok: str) -> str:
        """Same length and the same kinds of characters: a token still looks like a token."""
        out = []
        for c in tok:
            if c.isdigit():
                out.append(str(self.rng.randrange(10)))
            elif c.isalpha() and c.isascii():
                x = self.rng.choice("abcdefghijkmnpqrstuvwxyz")
                out.append(x.upper() if c.isupper() else x)
            else:
                out.append(c)
        return "".join(out)

    @staticmethod
    def tokenish(seg: str) -> bool:
        """A path piece that carries an id or a token, not a word someone reads (/settings, /pull/12, /unsubscribe)."""
        if re.fullmatch(r"\d{5,}", seg):
            return True
        if len(seg) >= 24:
            return not re.fullmatch(r"[a-z]+([-_][a-z]+)*(\.[a-z]{2,5})?", seg)
        return len(seg) >= 10 and bool(re.search(r"\d", seg)) and bool(re.search(r"[A-Za-z]", seg)) \
            and not re.fullmatch(r"[a-z]+(-[a-z]+)*-?\d{1,4}", seg)

    def url(self, m: re.Match) -> str:
        host, port, rest = m.group(1), m.group(2) or "", m.group(3) or ""
        path, _, query = rest.partition("?")
        path = path.split("#")[0]
        segs = [self.junk(x) if self.tokenish(x) else x for x in path.split("/")]
        if host.lower() in ("github.com", "www.github.com") and len(segs) > 2 and segs[1]:     # /owner/repo/...
            segs[1] = self.gh_owner(segs[1])
            segs[2] = self.gh_repo(segs[1], segs[2])
        out = "https://" + host + port + "/".join(segs)
        if query:
            out += "?" + "&".join(k + ("=" + self.junk(v[:16]) if v else "") for k, _, v in (q.partition("=") for q in query.split("&")))
        return out

    # GitHub owners and repos: a personal handle (colin925/EverPieces) says who the user is; big orgs stay
    GH_KEEP = {"github", "microsoft", "apple", "google", "googleapis", "facebook", "meta", "openai", "anthropics",
               "vercel", "supabase", "python", "rust-lang", "golang", "nodejs", "npm", "docker", "kubernetes",
               "huggingface", "pytorch", "tensorflow", "ml-explore", "orgs", "settings", "notifications", "apps",
               "marketplace", "sponsors", "features", "pricing", "login", "about", "site", "contact", "security",
               "users", "user", "topics", "explore", "codespaces", "copilot", "enterprise", "account", "organizations"}
    GH_PAIR = re.compile(r"(?<![\w./-])([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100})(?=[\]\s:,，)）]|$)")
    GH_AT = re.compile(r"(?<![\w.@])@([A-Za-z0-9][A-Za-z0-9-]{1,38})(?![\w.@-])")

    def gh_owner(self, o: str) -> str:
        if o.lower() in self.GH_KEEP or o.startswith("dev-"):
            return o
        if o not in self.gh:
            self.gh[o] = f"dev-{len(self.gh) + 1}"
        return self.gh[o]

    def gh_repo(self, owner_fake: str, r: str) -> str:
        if owner_fake.lower() in self.GH_KEEP or r.startswith("project-"):
            return r
        if r not in self.repos:
            self.repos[r] = f"project-{len(self.repos) + 1}"
        return self.repos[r]

    def learn_gh(self, s: str) -> None:
        for m in re.finditer(r"github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]+)", s):
            self.gh_repo(self.gh_owner(m.group(1)), m.group(2))
        for m in re.finditer(r"\[([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100})\]", s):
            self.gh_repo(self.gh_owner(m.group(1)), m.group(2))

    def gh_text(self, s: str) -> str:
        s = self.GH_PAIR.sub(lambda m: (self.gh.get(m.group(1), m.group(1)) + "/" + self.repos.get(m.group(2), m.group(2)))
                             if m.group(1) in self.gh else m.group(0), s)
        s = self.GH_AT.sub(lambda m: "@" + self.gh.get(m.group(1), m.group(1)), s)
        for real in sorted(self.gh, key=len, reverse=True):              # a handle on its own (「colin925 pushed」)
            if len(real) >= 4:
                s = re.sub(r"(?<![A-Za-z0-9-])" + re.escape(real) + r"(?!\.?[A-Za-z0-9-])", self.gh[real], s)
        for real in sorted(self.repos, key=len, reverse=True):         # 「EverPieces」 alone; not 「support」
            if len(real) >= 5 and re.search(r"[a-z][A-Z]|\d|[-_]", real):
                s = re.sub(r"(?<![A-Za-z0-9_.-])" + re.escape(real) + r"(?!\.?[A-Za-z0-9_-])", self.repos[real], s)
        return s

    def digits(self, m: re.Match) -> str:
        s = m.group(0)
        return "".join(str(self.rng.randrange(10)) if c.isdigit() else c for c in s)

    def text(self, s: str) -> str:
        if not s:
            return s
        s = EMAIL.sub(lambda m: self.addr(m.group(0)), s)
        self.learn_gh(s)
        s = URL.sub(self.url, s)
        s = self.gh_text(s)
        for g in GREET:                                     # names in greetings and signatures become known names
            for m in g.finditer(s):
                self.name(m.group(1))
        for d in sorted(self.own_domains, key=len, reverse=True):   # the user's own company, named by its domain
            s = re.sub(re.escape(d), "work.example", s, flags=re.I)
            label = d.split(".")[0]
            if len(label) >= 3:                                         # and by name: 「Lay2 工作区」
                s = re.sub(r"(?<![A-Za-z0-9])" + re.escape(label) + r"(?![A-Za-z0-9])", "Workco", s, flags=re.I)
                s = re.sub(r"[A-Za-z0-9_-]*" + re.escape(label) + r"[A-Za-z0-9_-]*", "workco-user", s, flags=re.I)
        for real in sorted(self.names, key=len, reverse=True):
            if len(real) < 2:
                continue
            if re.search(r"[一-鿿]", real):
                s = s.replace(real, self.names[real])
            else:                                           # 「Sam」 is not the start of 「Sampling」
                s = re.sub(r"(?<![A-Za-z])" + re.escape(real) + r"(?![A-Za-z])", self.names[real], s)
        for h in self.handles:
            s = re.sub(r"(?<![A-Za-z0-9])@?" + re.escape(h) + r"[A-Za-z0-9_]*", "me-user", s, flags=re.I)
        s = PHONE.sub(self.digits, s)
        s = CODE.sub(lambda m: m.group(0)[:m.start(2) - m.start(0)] + "".join(str(self.rng.randrange(10)) for _ in m.group(2)), s)
        s = TAIL.sub(lambda m: m.group(1) + "".join(str(self.rng.randrange(10)) for _ in m.group(2)), s)
        s = LONGNUM.sub(self.digits, s)
        s = ADDR.sub("上海市示例区示范路 100 号 1 栋 101 室", s)
        return s

    # what triage.analyze reads of a mail (0.20.2); the app's stored answers (summary, reply_points...) are left out
    FIELDS = ("from_name", "from_addr", "reply_to", "to", "cc", "date", "subject", "attachments", "body", "auth",
              "images", "bulk", "sender_seen")

    def mail(self, m: dict) -> dict:
        out = {k: m.get(k) for k in self.FIELDS if k in m}
        personal = lambda a: (a or "").lower().partition("@")[2] in PERSONAL or (a or "").lower() in self.own  # noqa: E731
        if personal(m.get("from_addr")) and m.get("from_name"):
            out["from_name"] = self.name(m["from_name"])
        out["from_addr"] = self.addr(m.get("from_addr") or "") if m.get("from_addr") else m.get("from_addr")
        if (m.get("from_addr") or "").lower().endswith("github.com") and m.get("from_name"):
            out["from_name"] = self.name(m["from_name"])          # the person who pushed or commented
        if m.get("reply_to"):
            rt = m["reply_to"]
            if "noreply.github.com" in rt.lower():               # <repo>@noreply.github.com
                self.learn_gh(rt)
                rt = re.sub(r"[^\s<@]+(?=@noreply\.github\.com)", lambda x: self.repos.get(x.group(0), "project-0"), rt, flags=re.I)
            out["reply_to"] = EMAIL.sub(lambda x: self.addr(x.group(0)), rt)
        for k in ("to", "cc"):                              # recipients are the user or people near them: all replaced
            out[k] = [EMAIL.sub(lambda x: self.recipient(x.group(0)), self.text(x)) for x in (m.get(k) or [])]
        out["subject"] = self.text(m.get("subject") or "")
        out["body"] = self.text(m.get("body") or "")
        out["attachments"] = [f"附件{i}{os.path.splitext(a)[1]}" for i, a in enumerate(m.get("attachments") or [], 1)]
        return out


def kind(r) -> tuple:
    """A sender and the shape of a subject: digits, hashes and bracketed ids out, so 「Run failed: CI - main (a1b2c3)」
    of one repo is one kind however many times it came."""
    subj = re.sub(r"[0-9a-f]{6,}|\d+", "#", (r["subject"] or "").lower())
    subj = re.sub(r"\s+", " ", re.sub(r"[（(][^)）]*[)）]", "", subj)).strip()
    return ((r["from_addr"] or "").lower(), subj[:40])


def leftovers(m: dict, about: str) -> list[str]:
    """What a person should look at: possible names and numbers the rules did not replace."""
    blob = "\n".join(str(m.get(k) or "") for k in ("from_name", "subject", "body")) + "\n" + about
    hits = set()
    for g in GREET:                                         # a greeting or signature name left as it was
        hits |= {x for x in g.findall(blob) if x not in FAKE_CN and x not in FAKE_EN}
    hits |= set(re.findall(r"(?<![\d-])\d{6,7}(?!\d)", blob))
    hits |= {x.group(0) for x in EMAIL.finditer(blob) if not x.group(0).endswith(".example")
             and x.group(0).partition("@")[2].lower() in PERSONAL}
    return sorted(hits)[:40]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snap", required=True)
    ap.add_argument("--limit", type=int, default=300, help="how many mails, spread over the app's actions")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20261127)
    ap.add_argument("--per-kind", type=int, default=2, help="at most this many of one sender's one kind of mail")
    ap.add_argument("--per-sender", type=int, default=6)
    ap.add_argument("--own-handle", action="append", default=[],
                    help="the user's account names on services (GitHub, Steam...), replaced wherever they appear")
    a = ap.parse_args()
    snap = os.path.abspath(a.snap)
    os.environ["LUOKE_MAIL_HOME"] = os.path.join(snap, "home")   # nothing reaches the real files
    os.environ["LUOKE_HOME"] = snap                              # memory.path() -> <snap>/mem.db
    sys.path.insert(0, APP)
    from luoke_mail import memory, store as store_mod, triage   # noqa: E402
    st = store_mod.Store(os.path.join(a.snap, "luoke.db"))
    about = memory.about(memory.open_memory())
    own = {r[0] for r in st.db.execute("select distinct account from items")}
    cfg = json.load(open(os.path.expanduser("~/.luoke-mail/config.json"), encoding="utf-8"))
    own_names = {str((cfg.get("profile") or {}).get(k) or "") for k in ("name", "display_name", "signature")} - {""}
    sc = Scrub(own, {n for n in own_names if len(n) <= 12}, a.seed, {h.lower() for h in a.own_handle})
    rng = random.Random(a.seed)
    every = st.db.execute("select * from items where analyzed_at is not null and account != 'demo'").fetchall()
    by: dict = {}
    for r in every:
        by.setdefault(r["action"] or "", []).append(r)
    kinds: dict = {}                                        # one sender's one kind of mail (the same CI failure, the
    senders: dict = {}                                      # and one sender at most --per-sender
    def room(r) -> bool:                                    # same newsletter): at most --per-kind of it
        k, f = kind(r), kind(r)[0]
        if kinds.get(k, 0) >= a.per_kind or senders.get(f, 0) >= a.per_sender:
            return False
        kinds[k] = kinds.get(k, 0) + 1
        senders[f] = senders.get(f, 0) + 1
        return True
    pick = []
    for _, rs in sorted(by.items()):                        # each of the app's actions evenly, then fill at random
        rng.shuffle(rs)
        pick += [r for r in rs if room(r)][:max(1, a.limit // max(1, len(by)))]
    taken = {r["id"] for r in pick}
    kinds.clear()                                           # the per-action pass counted ones it then cut off
    senders.clear()
    for r in pick:
        kinds[kind(r)] = kinds.get(kind(r), 0) + 1
        senders[kind(r)[0]] = senders.get(kind(r)[0], 0) + 1
    rest = [r for r in every if r["id"] not in taken]
    rng.shuffle(rest)
    pick += [r for r in rest if room(r)][:max(0, a.limit - len(pick))]
    rows = {r["id"]: st._item(r) for r in pick}
    for m in rows.values():                                 # a company sender's name and domain are not people
        f = (m.get("from_addr") or "").lower()
        if f.partition("@")[2] not in PERSONAL and f not in sc.own:
            sc.brands |= {w.lower() for w in re.findall(r"[A-Za-z]{3,}", (m.get("from_name") or "") + " "
                                                          + f.partition("@")[2].replace(".", " "))}
    sc.brands -= {"via", "team", "the", "and", "com", "mail", "info", "news", "hello", "noreply", "reply"}
    for m in rows.values():                                 # first pass: learn every name, so a name met in a later
        sc.mail(m)                                          # mail is replaced in the earlier ones too
    sc.text(about)
    clean_about = sc.text(about)
    out = []
    for mail in rows.values():
        rule = st.match_rule(mail)
        if mail.get("auth") == "pass":                       # as App._pipeline: only for a sender seen before
            mail = {**mail, "sender_seen": st.sender_seen(mail["account"], triage.seen_as(mail.get("from_addr")),
                                                          mail.get("message_id"))}
        cm = sc.mail(mail)
        out.append({"tag": f"local-{len(out) + 1:03d}", "today": str(mail.get("analyzed_at") or "")[:10] or None,
                    "mail": cm, "about": clean_about, "rule": rule and {k: rule.get(k) for k in ("kind", "action")},
                    "app_verdict": {k: mail.get(k) for k in ("action", "priority", "category", "suspicious", "due_date")},
                    "review": leftovers(cm, clean_about)})
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    os.chmod(a.out, 0o600)
    if os.environ.get("SHOW_NAMES"):                        # for checking the rules locally; never saved
        print(sorted(sc.names), file=sys.stderr)
    print(f"{len(out)} candidates -> {a.out}; {sum(1 for c in out if c['review'])} have something to look at; "
          f"{len(sc.names)} names and {len(sc.addrs)} addresses replaced")


if __name__ == "__main__":
    main()
