#!/usr/bin/env python3
"""Turn real bill mails into dataset mails: the whole message kept (MIME, charset, encoding, HTML, layout), the person
taken out, the numbers left as printed so every sum on the bill still holds.

  python3 mail/bills/anonymize_bills.py IN_DIR OUT_DIR

IN_DIR holds real mails, NN-*.eml, each with NN-*.eml.meta.json ({"sender", "received"}); keep it out of the
repository. What was found and what it became is kept in the app's data folder (bench/anon_map.json, mode 600), never
next to the output, so the same card or shop gets the same made-up name in every mail. The user's name in pinyin, which
no bill marks as a name, goes into that file's "pinyin" list by hand before a run.

Then two checks, both must pass for a mail to be kept:
  leak    nothing found in the originals (names, addresses, phone and card numbers, ids, merchants, URL tokens) is
          left anywhere in the output, decoded
  same    the parsers read the output as they read the original: same kind, period, totals, account, every
          transaction's date and amount, same spending category; and its checks pass
"""
from __future__ import annotations

import base64
import email
import email.header
import email.policy
import glob
import html as htmlmod
import json
import os
import quopri
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)  # mail/
sys.path.insert(0, BENCH)
import mailrepo  # noqa: E402

ROOT = mailrepo.setup()  # the luoke-mail checkout under test (bills.py, bill_extract.py: branch bench-real-mail)
from luoke_mail import bills, cards, config, spending  # noqa: E402

PRIV = os.path.join(config.CONFIG_DIR, "bench")
MAP = os.path.join(PRIV, "anon_map.json")

FAKE_NAME, FAKE_SURNAME, FAKE_PINYIN = "王小明", "王", "wangxiaoming"
FAKE_EMAIL_LOCAL = "user"
DROP_HEADERS = ("Received", "X-QQ-", "X-RM-", "X-RICHINFO", "X-OP_", "DKIM-Signature", "Authentication-Results",
                "Sender", "X-Original-MailFrom", "Return-Path", "Delivered-To", "X-Mailer-Info")
PERSONAL_DOMAINS = ("qq.com", "139.com", "163.com", "126.com", "gmail.com", "foxmail.com", "sina.com", "outlook.com",
                    "hotmail.com", "189.cn", "wo.cn")
ROLE = re.compile(r"(?:service|services|noreply|no-reply|admin|postmaster|support|kefu|webmaster|10086|10010|10000)$")
# national brands and platforms: kept as printed (a brand says nothing about the person), longest first
BRANDS = sorted("""美团特约商户 美团平台商户 饿了么平台商户 特约商户 平台商户 滴滴出行 滴滴 美团 饿了么 叮咚买菜 盒马 朴朴 星巴克 瑞幸 喜茶 奈雪 蜜雪冰城 古茗 茶百道 霸王茶姬 库迪 麦当劳 肯德基
必胜客 汉堡王 塔斯汀 华莱士 LAWSON 罗森 全家 FamilyMart 7-ELEVEN 7-11 便利蜂 美宜佳 京东 淘宝 天猫 拼多多 抖音 快手 Apple
苹果 腾讯 网易 爱奇艺 优酷 哔哩哔哩 中国铁路 12306 携程 去哪儿 飞猪 同程 中国移动 中国联通 中国电信 国家电网 中国石化 中石化
中国石油 中石油 沃尔玛 永辉 华润万家 山姆 Costco 宜家 IKEA 优衣库 UNIQLO 屈臣氏 万达 高德 哈啰 青桔 中国国际航空 东方航空
南方航空 海南航空 汉庭 全季 如家 亚朵 锦江 华住 希尔顿 万豪 喜来登 小米 华为 网易严选 名创优品 Steam 支付宝 财付通 微信""".split(),
                key=len, reverse=True)
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def letters(n: int) -> str:
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, len(LETTERS))
        s = LETTERS[r] + s
    return s


def load_map() -> dict:
    m = json.load(open(MAP)) if os.path.exists(MAP) else {}
    for k in ("names", "phones", "last4", "longids", "emails", "merchants"):
        m.setdefault(k, {})
    return m


def save_map(m: dict) -> None:
    os.makedirs(PRIV, exist_ok=True)
    with open(MAP, "w") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    os.chmod(MAP, 0o600)


def body_html(msg) -> str:
    return next((p.get_content() for p in msg.walk() if p.get_content_type() == "text/html"), "")


def header_text(v) -> str:
    """A header as it reads, its encoded words decoded."""
    return str(email.header.make_header(email.header.decode_header(str(v))))


def headers_text(msg) -> str:
    return "\n".join(f"{k}: {header_text(v)}" for k, v in msg.items())


def text_parts(msg):
    for p in msg.walk():
        if not p.is_multipart() and p.get_content_maintype() == "text":
            yield p


def decode_part(p) -> tuple[str, str]:
    cs = (p.get_content_charset() or "utf-8").lower()
    raw = p.get_payload(decode=True) or b""
    return raw.decode("gb18030" if cs in ("gbk", "gb2312", "gb18030") else cs, "replace"), cs


def encode_part(p, text: str, cs: str) -> None:
    data = text.encode("gb18030" if cs in ("gbk", "gb2312", "gb18030") else cs)
    cte = (p.get("Content-Transfer-Encoding") or "7bit").lower()
    if cte == "base64":
        p.set_payload(base64.encodebytes(data).decode("ascii"))
    elif cte == "quoted-printable":
        p.set_payload(quopri.encodestring(data).decode("ascii"))
    else:
        p.set_payload(data.decode(cs if cs not in ("gbk", "gb2312") else "gb18030", "replace"))


# ---- what in the originals is the person ---------------------------------------------------------------------
_GREET = re.compile(r"尊敬的\s*(?:<[^>]+>\s*|&nbsp;\s*)*([一-鿿]{2,4})\s*(?:<[^>]+>\s*|&nbsp;\s*)*(?:先生|女士)")
_MASKED_NAME = re.compile(r"([一-鿿])([*＊]{1,3})")
_MOBILE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_MASKED_MOBILE = re.compile(r"(?<!\d)(1[3-9]\d)\*{4}(\d{4})(?!\d)")
_MASKED_CARD = re.compile(r"(?<!\d)(\d{4,6})([*xX]{4,8})(\d{4})(?!\d)")
_LONGID = re.compile(r"(?<![\d.])\d{12,19}(?![\d.])")
_ACCOUNT_ID = re.compile(r"(?<![A-Za-z0-9])[a-z]{2,8}\d{6,11}(?![A-Za-z0-9])")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URLQ = re.compile(r"(https?://[^\s\"'<>?]+)\?([^\s\"'<>#]*)")
_LAST4_CTX = re.compile(r"(?:尾号\s*|末四位\s*|某某\s*|转入卡\s*|卡号[:：]?\s*|(?:还款-\S+?-|入账\s+)[\u4e00-\u9fff·]{2,5}\s*)(\d{4})(?!\d)")


def find_people(text: str, rec: dict, msg) -> dict:
    """Names, numbers and addresses in one original: what must not survive."""
    out = {"names": set(), "phones": set(), "last4": set(), "longids": set(), "emails": set()}
    for m in _GREET.finditer(text):
        out["names"].add(m.group(1))
    for hdr in ("To", "Cc", "Delivered-To"):
        for a in _EMAIL.findall(str(msg.get(hdr, ""))):
            out["emails"].add(a.lower())
    for a in _EMAIL.findall(text):
        if a.lower().split("@")[1] in PERSONAL_DOMAINS and not ROLE.match(a.lower().split("@")[0]):
            out["emails"].add(a.lower())
    for a in list(out["emails"]):
        local = a.split("@")[0]
        if _MOBILE.fullmatch(local):
            out["phones"].add(local)
    out["phones"] |= set(_MOBILE.findall(text))
    for m in _MASKED_MOBILE.finditer(text):
        out["last4"].add(m.group(2))
    for m in _MASKED_CARD.finditer(text):
        out["last4"].add(m.group(3))
    for m in _LAST4_CTX.finditer(text):
        out["last4"].add(m.group(1))
    for t in rec.get("transactions") or []:
        if re.fullmatch(r"\d{4}", str(t.get("card") or "")):
            out["last4"].add(t["card"])
    out["longids"] |= set(_LONGID.findall(text))
    return out


# ---- what they become ------------------------------------------------------------------------------------------
# made-up pairs of characters for names that must keep sharing some (see merchants_of); none is a rule's keyword
_SHARED = ["青禾", "松岚", "柏舟", "云杉", "竹溪", "枫桥", "梧桐", "杏林", "桂苑", "兰亭"]


def fake_merchant(m: dict, merchant: str, desc: str, shared: str = "") -> str | None:
    """Same category after: the rule's keyword is kept, the rest of the name is made up. None: keep it as it is.
    `shared`: two made-up characters every name of one shop gets, so the instalment check still pairs them."""
    if merchant in m["merchants"]:
        return m["merchants"][merchant]
    cat, _ = spending.categorize(desc)
    kw = ""
    if cat not in ("未分类", "转账给个人"):
        for c, rx in spending._RULES:          # a category may have more than one rule
            hit = rx.search(merchant) if c == cat else None
            if hit:
                kw = hit.group(0)
                break
    if kw and kw == merchant:      # the name is the brand itself (星巴克, LAWSON): it says nothing about the person
        return None
    brand = next((b for b in BRANDS if b.lower() in merchant.lower()), None)
    if brand:                      # a national brand stays; a branch's place or a company's full name does not
        if re.fullmatch(rf"(?i){re.escape(brand)}(?:有限公司|股份有限公司|网络有限公司|集团)?", merchant.strip()):
            return None
        fake = f"{brand}店{letters(len(m['merchants']))}"
        if spending.categorize(desc.replace(merchant, fake))[0] == spending.categorize(desc)[0]:
            m["merchants"][merchant] = fake
            return fake
    n = len(m["merchants"])
    # no made-up Chinese shared between names: the instalment check pairs a purchase with its parts by the characters
    # their names share (cards._merchant_chars); 商 户 店 are among the characters it ignores
    fake = (f"{shared}{kw or '商户'}{letters(n)}" if cat != "转账给个人" else ["李雷", "韩梅梅", "张伟", "刘洋", "陈静"][n % 5])
    if spending.categorize(desc.replace(merchant, fake))[0] != cat:
        fake = f"商户{shared}{kw}{letters(n)}" if kw else None
        if fake and spending.categorize(desc.replace(merchant, fake))[0] != cat:
            fake = None
    if fake:
        m["merchants"][merchant] = fake
    return fake


def mapped(table: dict, key: str, make) -> str:
    if key not in table:
        table[key] = make(len(table))
    return table[key]


_B64_ELEMENT = re.compile(r"(<([A-Za-z]+)\b[^>]*>)(\s*)([A-Za-z0-9+/=\s]{16,}?)(\s*)(</\2>)")


def _b64_text(body: str) -> tuple[str, str] | None:
    """A base64 element that is text (139 puts a copy of the bill and its SMS in <WEB>/<NOTI> elements): (text, charset)."""
    try:
        raw = base64.b64decode("".join(body.split()), validate=True)
    except ValueError:
        return None
    for cs in ("utf-8", "gb18030"):
        try:
            t = raw.decode(cs)
        except UnicodeDecodeError:
            continue
        if re.search(r"[\u4e00-\u9fff<]", t):
            return t, cs
    return None


def expand(text: str) -> str:
    """The text with every base64 text element decoded in place: what a check must look at."""
    return _B64_ELEMENT.sub(lambda x: x.group(0) + "\n" + expand(d[0]) if (d := _b64_text(x.group(4))) else x.group(0), text)


def anonymize_text(text: str, people: dict, merchants: dict, m: dict) -> str:
    def nested(x):
        d = _b64_text(x.group(4))
        if not d:
            return x.group(0)
        data = base64.b64encode(anonymize_text(d[0], people, merchants, m).encode(d[1])).decode("ascii")
        if "\n" in x.group(4):
            data = "\n".join(data[i:i + 76] for i in range(0, len(data), 76))
        return x.group(1) + x.group(3) + data + x.group(5) + x.group(6)
    text = _B64_ELEMENT.sub(nested, text)
    # merchants first, longest first, as printed and as HTML writes them
    if merchants:            # one pass: a made-up name holds the rule's keyword, which may be another merchant
        forms = {}
        for orig, fake in sorted(merchants.items()):
            forms[orig] = fake
            forms[htmlmod.escape(orig, quote=False)] = fake
        rx = re.compile("|".join((r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])") if re.match(r"[A-Za-z]", k) else re.escape(k)
                                 for k in sorted(forms, key=len, reverse=True)))
        text = rx.sub(lambda x: forms[x.group(0)], text)
    for name in sorted(people["names"] | set(m["names"]), key=len, reverse=True):
        text = text.replace(name, mapped(m["names"], name, lambda n: FAKE_NAME))
    surnames = {n[0] for n in people["names"] | set(m["names"])}
    text = _MASKED_NAME.sub(lambda x: (FAKE_SURNAME if x.group(1) in surnames else x.group(1)) + x.group(2), text)
    for py in m.get("pinyin", []):
        text = re.sub(re.escape(py), FAKE_PINYIN, text, flags=re.I)

    def email_sub(x):
        a = x.group(0)
        if a.lower() in people["emails"] or (a.lower().split("@")[1] in PERSONAL_DOMAINS and not ROLE.match(a.lower().split("@")[0])):
            local, dom = a.split("@", 1)
            new_local = mapped(m["phones"], local, lambda n: f"138{n:08d}") if _MOBILE.fullmatch(local) else \
                mapped(m["emails"], a.lower(), lambda n: f"{FAKE_EMAIL_LOCAL}{n + 1}")
            return f"{new_local}@{dom}"
        return a
    text = _EMAIL.sub(email_sub, text)
    # the mailbox's own number on its own (a QQ number in a link)
    for a in sorted(people["emails"]):
        local = a.split("@")[0]
        if local.isdigit() and not _MOBILE.fullmatch(local):
            text = re.sub(rf"(?<!\d){local}(?!\d)", mapped(m["emails"], a, lambda n: f"{FAKE_EMAIL_LOCAL}{n + 1}"), text)
    text = _MOBILE.sub(lambda x: mapped(m["phones"], x.group(0), lambda n: f"138{n:08d}"), text)
    text = _MASKED_MOBILE.sub(lambda x: "138****" + mapped(m["last4"], x.group(2), lambda n: f"{n + 1:04d}"), text)
    text = _MASKED_CARD.sub(lambda x: x.group(1) + x.group(2) + mapped(m["last4"], x.group(3), lambda n: f"{n + 1:04d}"), text)
    for l4 in sorted(people["last4"]):
        text = re.sub(rf"(?<![\d.,]){l4}(?![\d.])", mapped(m["last4"], l4, lambda n: f"{n + 1:04d}"), text)
    text = _LONGID.sub(lambda x: mapped(m["longids"], x.group(0), lambda n: str(9 * 10 ** (len(x.group(0)) - 1) + n)), text)
    # an account id made of letters and a phone's digits (139's family group: 「群组成员:ab12345678」)
    text = _ACCOUNT_ID.sub(lambda x: mapped(m.setdefault("accounts", {}), x.group(0), lambda n: f"member{n + 1:08d}"), text)

    def url_sub(x):
        q = re.sub(r"=([^&]*)", lambda y: "=x" if y.group(1) else "=", x.group(2))
        return f"{x.group(1)}?{q}"
    return _URLQ.sub(url_sub, text)


# the parts of a transaction's description that are not the merchant: what was done, through which platform, where
_STRUCT = re.compile(r"^(?:商户分期|退货分期调整|分期付款取消|分\d+期|分期|转账还款|信用卡还款|还款|消费|退货|取现|支付|跨行消费|"
                     r"银联入账|入账|自动购汇还款|购汇|[\d\s.:/]+)$")
_PLATFORM = re.compile(r"支付宝|财付通|微信|云闪付|银联|网银在线|快钱|拉卡拉|京东支付")
_PLACE = re.compile(r"^(?!.*(?:超市|门市|街区|园区|社区)$)[\u4e00-\u9fff]{1,4}[省市县区]$")     # 杭州市, not 某某超市


def merchant_pieces(desc: str) -> list[str]:
    """The merchant's names in a description, without the action, the platform and the place: 「消费 商户分期-支付宝-
    某某网络技术有限公司-某某网络技术有限公-分3期」 -> both spellings of the company."""
    d = re.sub(r":分(?:期\d+/\d+)?$|<\d+/\d+>$|:分期\d+/\d+", "", desc or "")
    out = []
    pieces = []
    for part in re.split(r"\s*-\s*", d):          # Latin names keep their spaces: 「NTT DATA Japan」 is one name
        pieces += re.split(r"\s+", part) if re.search(r"[\u4e00-\u9fff]", part) else [part]
    for piece in pieces:
        piece = piece.strip()
        piece = re.sub(r"^[(（]分期交易\d+期[)）]", "", piece)        # 招行: 「(分期交易03期)商户」
        if not re.search(r"[\u4e00-\u9fff]", piece) and " " not in piece and len(piece) < 6:
            continue                                           # PAID, Tokyo: a word or a place, not a shop's name
        if (len(piece) < 2 or _STRUCT.match(piece) or _PLATFORM.search(piece) or _PLACE.match(piece)
                or not re.search(r"[\u4e00-\u9fffA-Za-z]", piece)):
            continue
        out.append(piece)
    return out


def _shops(rec: dict) -> dict:
    """Names that are one shop to the instalment check (cards._merchant_chars: 「上海浦东青禾专业设计」 and 「上海青禾设计」
    share 「青禾」) -> a made-up pair for them to share. Without it the whole price of an instalment is counted."""
    names = sorted({p for t in rec.get("transactions") or [] for p in merchant_pieces(t["desc"])})
    pairs = {n: cards._merchant_chars(n) for n in names}
    out, k = {}, 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if pairs[a] & pairs[b]:
                code = out.get(a) or out.get(b) or _SHARED[k % len(_SHARED)]
                if code not in (out.get(a), out.get(b)):
                    k += 1
                out[a] = out[b] = code
    return out


def merchants_of(rec: dict, m: dict, full: str = "") -> dict:
    out = {}
    shops = _shops(rec)
    for t in rec.get("transactions") or []:
        if re.search(r"还款|入账", t["desc"]) or spending.categorize(t["desc"])[0] == "金融保险":
            continue
        for mer in merchant_pieces(t["desc"]):
            if "\ufffd" in mer:          # the parsers' decoding lost a character the mail has (gb2312 label, GBK text)
                # one lost character shows as U+FFFD, often followed by its second byte read as ASCII: 「某餐\ufffdd」
                pat = "".join("[\u4e00-\u9fff]" if p.startswith("\ufffd") else re.escape(p)
                              for p in re.findall(r"\ufffd[\x21-\x7e]?|.", mer))
                hit = re.search(pat, full)
                if not hit:
                    continue
                mer = hit.group(0)
            if mer in out:
                continue
            fake = fake_merchant(m, mer, t["desc"], shops.get(mer, ""))
            if fake:
                out[mer] = fake
    return out


def read(sender: str, msg, received) -> dict:
    return bills.read(sender, str(msg.get("Subject", "")), body_html(msg), received) or {}


def drop_attachments(msg) -> None:
    """Attachments (a statement PDF, images) are dropped: they are the original documents, nothing in them is
    anonymized, and the bill is read from the mail's text, so they are not part of the question."""
    for part in [x for x in msg.walk() if x.is_multipart()]:
        keep = [p for p in part.get_payload() if p.is_multipart() or not (p.get_filename() or
                p.get_content_maintype() in ("application", "image", "audio", "video"))]
        part.set_payload(keep)


def anonymize_file(path: str, out_dir: str, m: dict, n: int) -> tuple[str, dict, dict]:
    meta = json.load(open(path + ".meta.json"))
    raw = open(path, "rb").read()
    msg = email.message_from_bytes(raw, policy=email.policy.compat32)
    full = headers_text(msg) + "\n" + "\n".join(expand(decode_part(p)[0]) for p in text_parts(msg))
    rec = read(meta["sender"], email.message_from_bytes(raw, policy=email.policy.default), meta["received"])
    people = find_people(full, rec, msg)
    merchants = merchants_of(rec, m, full)
    for k in list(msg.keys()):
        if any(k.lower().startswith(d.lower()) for d in DROP_HEADERS):
            del msg[k]
    drop_attachments(msg)
    for h in ("To", "Cc", "From", "Subject", "Reply-To"):
        if msg.get(h):                   # decoded first: a display name may be an encoded address (「=?gbk?B?…?=」)
            v = anonymize_text(header_text(msg[h]), people, merchants, m)
            if v == header_text(msg[h]):
                continue                 # left as sent: re-encoding a header changes how some readers decode it
            del msg[h]
            msg[h] = email.header.Header(v, "utf-8").encode() if not v.isascii() else v
    if msg.get("Message-ID"):
        del msg["Message-ID"]
        msg["Message-ID"] = f"<bill-{n:03d}@dataset.luoke.test>"
    msg["X-Luoke-Dataset"] = "anonymized: names, addresses, phone and card numbers, ids, merchants and link tokens replaced; amounts and dates as printed"
    for i, part in enumerate(x for x in msg.walk() if x.is_multipart()):
        part.set_boundary(f"=_dataset_{n:03d}_{i}")        # a sender's boundary carries its ids and times
    for p in text_parts(msg):
        text, cs = decode_part(p)
        encode_part(p, anonymize_text(text, people, merchants, m), cs)
    out = os.path.join(out_dir, os.path.basename(path))
    with open(out, "wb") as f:
        f.write(msg.as_bytes(policy=email.policy.compat32.clone(linesep="\r\n")))
    json.dump(meta, open(out + ".meta.json", "w"))
    return out, {"people": people, "merchants": merchants}, rec


# ---- checks ----------------------------------------------------------------------------------------------------
def leak(out_path: str, found: dict) -> list[str]:
    msg = email.message_from_bytes(open(out_path, "rb").read(), policy=email.policy.compat32)
    hay = headers_text(msg) + "\n" + "\n".join(expand(decode_part(p)[0]) for p in text_parts(msg))
    hay_l = hay.lower()
    left = []
    p = found["people"]
    for kind in ("names", "emails", "phones", "longids"):
        for v in p[kind]:
            if v.lower() in hay_l:
                left.append(f"{kind}:{v}")
            if kind == "emails" and v.split("@")[0] in hay:
                left.append(f"email-local:{v.split('@')[0]}")
    for v in p["phones"]:
        if v[-8:] in hay:
            left.append(f"phone-digits:{v[-8:]}")
    for v in p["last4"]:
        for mm in re.finditer(rf"(?<![\d.,]){v}(?![\d.])", hay):
            ctx = hay[max(0, mm.start() - 12):mm.end() + 4]
            if not re.search(r"\d{4}[-/年.]\d|[\d,]\.\d", ctx):        # a year in a date is not a card number
                left.append(f"last4:{v} …{ctx!r}")
    for n in p["names"]:
        if re.search(rf"{n[0]}[*＊]", hay):
            left.append(f"masked-name:{n[0]}*")
    for py in found.get("pinyin", []):
        if py.lower() in hay_l:
            left.append(f"pinyin:{py}")
    for orig in found["merchants"]:
        if orig in hay:
            left.append(f"merchant:{orig}")
    for mm in _URLQ.finditer(hay):
        if re.search(r"=(?!x?(?:&|$))", mm.group(2)):
            left.append(f"url-query:{mm.group(0)[:60]}")
    return left


def same(rec_o: dict, rec_a: dict) -> list[str]:
    diff = []
    if rec_a.get("problems") != rec_o.get("problems"):      # a bill the checks refuse must still be refused, the same way
        diff.append(f"checks: {rec_o.get('problems')} -> {rec_a.get('problems')}")
    for k in ("kind", "issuer", "period", "due", "balance", "minimum", "last", "credits", "spend", "total", "account", "sum"):
        if rec_o.get(k) != rec_a.get(k):
            diff.append(f"{k}: {rec_o.get(k)!r} -> {rec_a.get(k)!r}")
    for k in ("items", "topups"):
        a = [(x.get("paid"), x.get("amount"), x.get("date")) for x in rec_o.get(k) or []]
        b = [(x.get("paid"), x.get("amount"), x.get("date")) for x in rec_a.get(k) or []]
        if a != b:
            diff.append(f"{k} differ")
    to, ta = rec_o.get("transactions") or [], rec_a.get("transactions") or []
    if len(to) != len(ta):
        diff.append(f"transactions: {len(to)} -> {len(ta)}")
    for i, (x, y) in enumerate(zip(to, ta)):
        if (x["date"], x["amount"], x["currency"], x["kind"]) != (y["date"], y["amount"], y["currency"], y["kind"]):
            diff.append(f"tx {i}: {x['date']} {x['amount']} -> {y['date']} {y['amount']}")
        elif spending.categorize(x["desc"])[0] != spending.categorize(y["desc"])[0]:
            diff.append(f"tx {i} category: {spending.categorize(x['desc'])[0]} -> {spending.categorize(y['desc'])[0]}")
    return diff


def main() -> None:
    src, dst = sys.argv[1], sys.argv[2]
    if any(r in os.path.abspath(src) for r in (ROOT, os.path.dirname(BENCH))):
        sys.exit("the real mails stay out of the repository")
    os.makedirs(dst, exist_ok=True)
    m = load_map()
    m.setdefault("pinyin", [])
    report = []
    for n, path in enumerate(sorted(glob.glob(os.path.join(src, "*.eml"))), 1):
        out, found, rec_o = anonymize_file(path, dst, m, n)
        meta = json.load(open(out + ".meta.json"))
        rec_a = read(meta["sender"], email.message_from_bytes(open(out, "rb").read(), policy=email.policy.default), meta["received"])
        found["pinyin"] = m["pinyin"]
        found["people"]["names"] |= set(m["names"])
        lk, sm = leak(out, found), same(rec_o, rec_a)
        p = found["people"]
        report.append({"file": os.path.basename(out), "replaced": {k: len(v) for k, v in p.items()} | {"merchants": len(found["merchants"])},
                       "leak": lk, "same": sm, "ok": not lk and not sm,
                       "tx": len(rec_a.get("transactions") or rec_a.get("items") or [])})
    save_map(m)
    for r in report:
        print(("OK  " if r["ok"] else "FAIL"), r["file"], "| tx", r["tx"], "| replaced", r["replaced"])
        for x in r["leak"]:
            print("     leak:", x)
        for x in r["same"]:
            print("     diff:", x)


if __name__ == "__main__":
    main()
