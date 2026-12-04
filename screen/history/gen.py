#!/usr/bin/env python3
"""Screen history: six made-up users, each with 5–7 days of screenshots (phone and Mac), and questions asked "today".

    python3 -I screen/history/gen.py          # writes pages/sh*.html, sets/users.json, sets/history.jsonl
    python3 -I screen/render.py screen/history/pages --out ~/.cache/luoke-bench/screen/img

Pages and answers come from the same data (data_u1.py … data_u6.py). Phone screens use tpl.py; Mac screens use
screen/desktop.py (whole screen, 1680 x 1050) with every list filled from the user's own data, so nothing on a Mac
screen is dated after the moment it was taken.
Today is 2026-11-24 (Tue); names, apps, companies and numbers are made up, place names may be real.
"""
import datetime as dt
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "screen"))
import desktop as D  # noqa: E402
import tpl  # noqa: E402

USERS = ["u1", "u2", "u3", "u4", "u5", "u6"]
NOW = "2026-11-24 20:00"


# ------------------------------------------------------------------------------------------------ Mac helpers (used by the data files)

def cal(rng, banned=(), **kw):
    """calendar_app with filler events whose titles are in `banned` taken out (they would look like an answer), no title twice."""
    c = D.calendar_app(rng, **kw)
    d0, today, now, hours, evs, ad = c["_cal"]
    keep, seen = [], {x["title"] for x in evs if x.get("key")}
    for x in evs:          # fillers: no banned titles, no repeats, lunch only at lunchtime
        if not x.get("key"):
            if x["title"] in banned or x["title"] in seen or (x["title"] == "午饭" and not "11:00" <= x["start"] <= "13:00"):
                continue
            seen.add(x["title"])
        keep.append(x)
    c["_cal"] = (d0, today, now, hours, keep, ad)
    return c


def mail(rng, open_mail, mails, account):
    return D.mail_app(rng, open_mail=open_mail, mails=mails, account=account, nmails=len(mails) + 1)


def webmail(rng, open_mail, mails, account):
    return D.webmail_page(rng, open_mail=open_mail, mails=mails, account=account, nmails=len(mails) + 1)


def chat(rng, name, messages, chats, me, members=None, group=True):
    return D.chat_app(rng, chat_name=name, messages=messages, chats=chats, me=me, members=members, group=group, nchats=len(chats) + 1)


def music(rng):
    return D.music_player(rng)


def desk_html(shot, user):
    rng = random.Random(shot["id"])
    wins, notes = shot["build"](rng)
    icons = shot.get("icons") or [("💾", "系统盘"), ("📁", "工作"), ("📁", "待整理"), ("🖼", "参考图")]
    h = D.desktop(wins, now=shot["time"], notifications=[D.notification(*n) for n in notes], rng=rng, desktop_icons=icons,
                  title=f"{user['name']} 的桌面")
    me, email = user["name"], user["email"]
    h = h.replace('font-size:11px">林</span>', f'font-size:11px">{me[0]}</span>')
    return h.replace("林晓", me).replace("lin.xiao@qinglan.example", email)


# ------------------------------------------------------------------------------------------------ build

def weekday(t):
    return "周" + "一二三四五六日"[dt.date.fromisoformat(t[:10]).weekday()]


def load_user(u):
    mod = __import__(f"data_{u}")
    return mod.USER, mod.SHOTS, mod.QS


def main():
    pages = os.path.join(HERE, "pages")
    sets = os.path.join(HERE, "sets")
    os.makedirs(pages, exist_ok=True)
    os.makedirs(sets, exist_ok=True)
    for f in os.listdir(pages):
        if f.startswith("sh") and f.endswith(".html"):
            os.remove(os.path.join(pages, f))
    users, rows = {}, []
    for u in USERS:
        if not os.path.exists(os.path.join(HERE, f"data_{u}.py")):
            print("skip", u)
            continue
        user, shots, qs = load_user(u)
        shots = sorted(shots, key=lambda s: s["time"])
        ids = [s["id"] for s in shots]
        assert len(ids) == len(set(ids)), u
        for s in shots:
            assert s["time"] < NOW, s["id"]
            if s["kind"] == "desk":
                html = desk_html(s, user)
            else:
                html = tpl.TEMPLATES[s["kind"]](s)
            with open(os.path.join(pages, s["id"] + ".html"), "w", encoding="utf-8") as fh:
                fh.write(html)
        users[u] = {"name": user["name"], "about": user["about"], "now": NOW,
                    "shots": [{"image": s["id"] + ".png", "time": s["time"], "device": "phone" if s["kind"] != "desk" else "mac"} for s in shots]}
        for q in qs:
            row = {"id": q["id"], "user": u, "q": q["q"], "type": q["type"]}
            if q["type"] != "abstain":
                row["facts"] = q["facts"]
            for k in ("old", "never", "guess"):
                if q.get(k):
                    row[k] = q[k]
            row["evidence"] = q.get("evidence", [])
            if q.get("derived"):
                row["derived"] = True
            row["design"] = q["design"]
            rows.append(row)
    with open(os.path.join(sets, "users.json"), "w", encoding="utf-8") as fh:
        json.dump(users, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(sets, "history.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    n = sum(len(v["shots"]) for v in users.values())
    by = {}
    for r in rows:
        by[r["type"]] = by.get(r["type"], 0) + 1
    print(f"{len(users)} users, {n} screenshots, {len(rows)} questions {by}")


if __name__ == "__main__":
    main()
