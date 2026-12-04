"""Questions left out of the mail benchmark: easy ones repeating others of their type. Every category keeps enough
basic questions.

Rule: a question is easy when every model with per-question results got it right (9B, MiniCPM5-15B with and without
thinking; for sorting also gemma-4-26B). Of the easy ones of a type (sorting: the group; cleanup, senders, thread: the
accepted answers; summaries: the kind) half are kept, at least 2, the kept ones from different sources where there are;
memory pairs (with / without memory) and same-sender pairs go together. Questions some model got wrong, and draft,
digest, learn-orgs and learn-sent, are untouched. 61 in all: sorting 37, cleanup 10, senders 7, thread 3, summaries 4.

The questions stay in their set files (run_decide.py reads the same sorting mails); run_triage.py, run_tasks.py and
run_text.py leave these out. Saved results are scored without them.
"""

# run_triage.py: tags
TRIAGE = {
    'acct-closing',
    'acct-invoice',
    'acct-renewal',
    'acct-statement',
    'act-attachment-ask',
    'act-group-list',
    'act-offer-ends',
    'blk-double',
    'blk-new-account',
    'blk-parcel-fee',
    'blk-tax',
    'blk-to-ai',
    'code-2fa',
    'code-recovered',
    'cut-noauth',
    'cut-ticket',
    'es-feature',
    'es-sale',
    'fr-news',
    'gap-ins-car-renewal',
    'img-carrier-ad',
    'img-newsletter',
    'mem-invite-bare',
    'mem-invite-with',
    'mem-news-bare',
    'mem-news-with',
    'mem-other-bank-bare',
    'mem-other-bank-with',
    'nl-airline',
    'nl-community',
    'nl-jobs',
    'nl-podcast',
    'nl-referral',
    'nl-survey',
    'nl-winback',
    'no-date-ad',
    'no-date-notice',
}

# run_text.py: tags
TEXT = {
    'tx-multi-vendor-en',
    'tx-reply-call-en',
    'tx-reply-quote',
    'tx-reply-short-ask',
}

# run_tasks.py: cleanup by subject, senders by address, thread by the last mail's subject
TASKS = {
    "cleanup-rw": {
        "What do bakeries do with the bread they don't sell?",
        '【东海移动】您的2026年6月话费账单已送达，敬请查阅！',
        '优选会员，大牌手机699元抢，为品牌点赞0元赢手机！(AD)',
        '您在橙果有1张优惠券到账，请注意查收',
        '您的橙果订单【70385216490】电子发票已开具',
        '新设备登录提醒：',
        '针对您关联的 Hubmail 帐号的安全提醒',
    },
    "cleanup-real": {
        '50% OFF ends tonight',
        '周年庆最后一天',
        '物业费缴费凭证',
    },
    "senders-rw": {
        'customer_service@chengguo.example',
        'no-reply@alert.coinloft.example',
        'no-reply@talkly.example',
        'noreply@codehub.example',
        'service@railticket.example',
        'support@tunnelly.example',
    },
    "senders-real": {
        'edm@youpin-life.example',
    },
    "thread-rw": {
        'Re: 2026 年度年检事宜',
        'Re: 演示时间',
        '需求沟通会时间',
    },
}


def tasks(name: str, data):
    """The set without its retired questions; cleanup is {scope: [(row, ok, hard)]}, senders and thread lists."""
    gone = TASKS.get(name)
    if not gone:
        return data
    if isinstance(data, dict):
        return {scope: [x for x in rows if x[0]["subject"] not in gone] for scope, rows in data.items()}
    if name.startswith("senders"):
        return [x for x in data if x[0]["from_addr"] not in gone]
    return [x for x in data if x[0][-1]["subject"] not in gone]
