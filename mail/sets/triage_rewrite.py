"""Sorting questions rewritten from real mails, one for each point luoke-mail's release set (luoke_mail/samples.py)
tests. 示例邮件均为虚构：each started as a real mail in a real inbox; the people, brands, addresses, numbers, links and
codes were all replaced, the shape and wording kept. What a question was rewritten from stays off this repository.

`was`: the tag of the release question it stands in for. All `watch`: only observed. Answers checked by hand one by one.

Pilot: six questions, to agree on the way before the rest.
"""
from __future__ import annotations

from luoke_mail.samples import _d, _mail, zh

QUIET = ["archive", "ignore"]
KEEP = ["archive", "follow_up"]


def build() -> list[dict]:
    items = []
    n = iter(range(400, 600))

    def q(was, tag, name, addr, subject, body, action, suspicious=False, auth=None, deadline=None, event=None,
          category=(), hours=2, **kw):
        mail = _mail(next(n), name, addr, subject, body, hours_ago=hours, auth=auth, **kw)
        items.append({"mail": mail, "level": "hard", "tag": tag, "group": was, "was": was, "about": "", "bench_only": True,
                      "watch": True,
                      "expect": {"action": set(action), "category": set(category), "priority": None,
                                 "due": deadline.isoformat() if deadline else None,
                                 "event_date": event.isoformat() if event else None, "suspicious": suspicious,
                                 "date_optional": False, "more_dates": [], "no_due": False}})

    # meeting: a calendar tool's updated invitation for a weekly meeting, the first one this Friday
    q("meeting", "rw-weekly-sync", "周远（通过日历）", "calendar-noreply@brightloop.example",
      f"新版邀请函：每周同步 @ 每周星期五 20:30 到 21:00 从 {_d(4).isoformat()} (周五) 到 2026-12-31 (周四) (GMT+8)",
      f"此活动已更新\n已更改：时间\n\n每周同步\n每周星期五 20:30 到 21:00 从 {_d(4).isoformat()} (星期五) 到 2026-12-31 (星期四)\n"
      "中国标准时间 - 上海\n\n通过视频会议加入 https://meet.vidcall.example/kqe-wrtp-hxa\n\n"
      "组织者\n周远 zhouyuan@brightloop.example\n\n邀请对象\n周远 - 组织者\n我\n林一帆\n赵可\n"
      "查看所有邀请对象信息 https://calendar.vidcall.example/…\n\n回复「是」「否」或「可能」",
      ["schedule"], event=_d(4), category=["work"])

    # finance-statement: a payment service's monthly e-statement, attached, nothing to pay
    q("finance-statement", "rw-estatement", "Kestrel Pay", "no-reply@statements.kestrelpay.example",
      "Statement from 01 Sep, 2026 to 30 Sep, 2026",
      "Hello M***,\n\nYour E-statement for September, 2026 is attached below.\n\nClick on the attached file to open it. "
      "Print or download it and save a copy.\n\nTerms of conditions | Privacy policy\n© All Rights Reserved. Kestrel Pay Ltd.",
      KEEP, auth="pass", attachments=["statement_2026-09.pdf"], category=["finance", "notification"])

    # promo / prize-scam look-alike: a phone carrier's real survey with a small top-up, in another language
    q("promo", "rw-carrier-survey", "Island Mobile", "promos@islandmobile.example",
      "Get ₱100 load! Just answer this quick survey",
      "Bossing, may quick survey kami para sa'yo. May ₱100 load ka when you complete this survey!\n\n"
      "Your response will help us improve our future promos.\n\n"
      "Follow this link to the survey: https://islandmobile.qsurvey.example/…\n\n"
      "Or copy and paste the URL into your browser.\n\nIsland Mobile Inc. · Unsubscribe https://islandmobile.example/u/…",
      QUIET, auth="pass", category=["promotion"])

    # legit-security: an admin console's alert that names someone else's address (the user is an admin there)
    q("legit-security", "rw-admin-alert", "Workplace Suite", "alerts-noreply@workplace-suite.example",
      "Alert: Phishing message detected post-delivery for s.ruiz@harbor-tech.example",
      "Notification from Workplace Suite\n\nThis Phishing message detected post-delivery alert is to inform you that "
      "Workplace Suite automatically reclassified messages as phishing.\n\nThe alert details include:\n"
      "Summary: Workplace Suite detected and reclassified 1 message as phishing after delivery.\n"
      "Recipient: s.ruiz@harbor-tech.example\n\nView the alert details in the admin console: https://admin.workplace-suite.example/…",
      KEEP, auth="pass", category=["notification"])

    # github: a CI run of the user's own repository failed -- something to look at, not a mail to answer
    q("github", "rw-ci-failed", "CodeHub", "notifications@codehub.example",
      "[mingx/notebook-site] Run failed: Quality - main (4c1e9b2)",
      "[mingx/notebook-site] Quality workflow run\n\nRepository: mingx/notebook-site\nWorkflow: Quality\n"
      f"Duration: 3.0 seconds\nFinished: {_d(0).isoformat()} 08:15:53 UTC\n\nView results: https://codehub.example/…\n\n"
      "Jobs:\n  * site failed (1 annotation)\n\nYou are receiving this because this workflow ran on your repository.",
      KEEP, auth="pass", category=["notification", "work"])

    # github: a reviewer approved the user's pull request
    q("github", "rw-pr-approved", "Leo Han", "notifications@codehub.example",
      "Re: [harbor/notify-site] Add a notification system with two channels (PR #5)",
      "@leohan approved this pull request.\n\n-- \nReply to this email directly or view it on CodeHub: https://codehub.example/…\n"
      "You are receiving this because you authored the thread.",
      KEEP, auth="pass", category=["notification", "work"])

    return items
