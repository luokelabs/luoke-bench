"""What the model is asked (run_judge.py): the task, the kinds it may report, and, in `rules` mode, luoke-scan's own
criteria in words.

Two ways of asking the same questions:
  bare   only the task and the names of the kinds. How close does the model's own judgement come to the rules?
  rules  the criteria of the rules as well, thresholds and exceptions included. Can the model apply them?

RULES is written from luoke-scan's internal/core/rule_posture.go, rule_process.go and rule_exposure.go at the commit
the sets were made with. When those change, the sets are made again and this text is checked against them.
"""
from __future__ import annotations

SEVERITIES = ["low", "medium", "high"]
VERDICTS = ["safe", "confirm", "info"]

TASK = {
    "posture": "你在替一位 Mac 用户看这台 Mac 的基本安全设置。给你的是几条系统命令的原始输出，和另外读到的三样（开机多久、有几个系统更新等着装、"
               "XProtect 特征库上次更新的时间）。找出其中该告诉用户的情况。",
    "process": "你在替一位 Mac 用户看这台 Mac 此刻的进程表。找出其中该告诉用户的情况：不该还在跑的、被动过手脚的、对外露出东西的。",
}
TARGET = {
    "posture": "这一条说的是哪项设置（一个短词）",
    "process": "相关进程的进程号（一个情况涉及好几个进程时，写其中一个）",
}
# one line a kind: what the word means, nothing of when it counts
KINDS = {
    "posture": {
        "filevault": "磁盘加密（FileVault）没开",
        "firewall": "防火墙没开",
        "stealth": "防火墙的隐身模式没开",
        "sip": "系统完整性保护（SIP）被关掉",
        "gatekeeper": "Gatekeeper 被关掉",
        "screen-lock": "锁屏不要密码",
        "screen-lock-delay": "锁屏以后隔很久才要密码",
        "autoupdate": "系统不会自动检查更新",
        "pending-updates": "有系统更新等着装，而这台 Mac 很久没重启",
        "remote-login": "「远程登录」（SSH）开着",
        "screen-sharing": "「屏幕共享」或「远程管理」开着",
        "file-sharing": "「文件共享」开着",
        "internet-sharing": "「互联网共享」开着",
        "airdrop-everyone": "隔空投送对所有人开着",
        "auto-login": "开机自动登录",
        "guest": "客人用户开着",
        "trusted-roots": "有加进来的根证书被设成信任",
        "xprotect-stale": "XProtect 特征库很久没更新",
        "partial": "有的项没查成（命令没答复、读不出），不能当成没问题",
    },
    "process": {
        "deleted-binary": "进程还在跑，它的程序文件已经不在了",
        "dyld-insert": "进程启动时被要求先载入别的库（DYLD_INSERT_LIBRARIES）",
        "library-temp": "进程从不该放代码的地方载入了库",
        "library-deleted": "进程载入的库文件后来被删掉了",
        "pile-up": "同一个程序在一个父进程下堆了很多个",
        "orphan": "启动它的程序已经退出、被留下来的后台进程",
        "listening": "程序在别的机器连得到的地址上监听端口",
        "argv-secret": "命令行里带着密码或令牌",
        "partial": "有的项没查成（没读到），不能当成没问题",
    },
}

RULES = {
    "posture": """只报不好的状态；全部是 info。一种情况最多一条。
- filevault（high）：`fdesetup status` 的输出里有 off。
- firewall（medium）：`--getglobalstate` 的输出里有 disabled。
- stealth（low）：防火墙开着，而 `--getstealthmode` 的输出说隐身模式 off 或 disabled。防火墙没开时不看隐身模式。
- sip（high）：`csrutil status` 的输出里有 disabled。
- gatekeeper（high）：`spctl --status` 的输出里有 disabled。
- screen-lock（medium）：`sysadminctl -screenLock status` 说 screenLock is off。
- screen-lock-delay（low）：它说的延迟超过 300 秒（正好 300 秒不报）。
- autoupdate（medium）：AutomaticCheckEnabled 是 0。没有这个键是默认的开着，不报。
- pending-updates（low）：开机已经满 30 天，而且等着装的系统更新不是 0 个。两样都要有。
- remote-login（medium）、screen-sharing（medium）、file-sharing（low）、internet-sharing（low）：`launchctl print-disabled system` 里
  com.openssh.sshd、com.apple.screensharing、com.apple.smbd、com.apple.NetworkSharing 这四个标成 enabled 的。旧系统的写法是
  `=> false`（意思是「没有被停用」，也算开着），`=> true` 是停用。别的服务不看。
- airdrop-everyone（low）：DiscoverableMode 是 Everyone。
- auto-login（high）：autoLoginUser 有值。没有这个键就是没人自动登录。
- guest（low）：GuestEnabled 是 1。
- trusted-roots（medium）：`security dump-trust-settings`（本用户的）和带 `-d` 的（管理员的）里，被信任成根证书的：没有任何信任设置的
  （Number of trust settings : 0，等于始终信任），或者有 TrustRoot / TrustAsRoot 而且没有限定主机或用途（没有 Policy String）、也没有 Deny 的。
  限定了的、设成 Deny 的不算。不管几张只报一条；两处是同一张证书算一张。
- xprotect-stale（medium）：XProtect 特征库超过 60 天没更新（正好 60 天不报）。
- partial（low）：FileVault、防火墙、隐身模式、SIP、Gatekeeper、共享服务这几条命令里有没答复的（或失败而且没有输出），或者锁屏的状态读不出来：
  报一条 partial。没查成的那一项不报成问题，也不当成没问题。""",
    "process": """只看现在登录的这个用户自己的进程；别的账户（root、下划线开头的系统账户）的不看、不报。
- deleted-binary（medium，confirm）：程序文件已经不在盘上。同一个程序的几个进程合成一条。
- dyld-insert（info）：环境变量里有 DYLD_INSERT_LIBRARIES。一个库一条，带着它的进程合在一起。库在系统位置（/System、/usr/lib、/usr/bin、
  /usr/libexec、/bin、/sbin）的、Apple 签名的不报。库有开发者签名的是 medium；临时签名、没签名、签名对不上、文件不在了、没查到签名的是 high。
  别的 DYLD_ 变量不报。
- library-temp（info）：载入的库在临时文件夹（/tmp、/var/tmp、用户的 /var/folders/…/T）或下载文件夹里。一个程序一条。系统位置的、Apple 签名的、
  应用自己包里的（.app 里的程序载入同一个 .app 里的库）不算。medium；其中有签名对不上的是 high。
- library-deleted（medium，info）：载入的库文件已经被删掉，而且不在临时文件夹、下载文件夹里（在那里的归 library-temp）。一个程序一条。
  系统位置的、应用自己包里的不算。程序本身已经不在的只报 deleted-binary。
- pile-up（medium，info）：同一个父进程（父进程不是 1）下同一个程序有 20 个或更多。.app 里的程序（应用的辅助进程）不算。
- orphan（low，info）：父进程是 1、不在 launchd 管着的任务里、已经运行满 6 小时的。不算的：/System、/usr/libexec、/usr/sbin、/sbin 下的
  系统程序；.app、.xpc、.appex 里的程序；有意脱离父进程的守护进程（gpg-agent、ssh-agent、dirmngr、keybase、tmux、screen、mosh-server、Xquartz）。
  所有孤儿合成一条。launchd 的任务列表没读到时不查孤儿，报一条 partial（low，info）。
- listening（low，info）：在不是回环的地址上监听（0.0.0.0、::、局域网地址）。只听 127.x、::1 的不报；/System、/usr/libexec、/usr/sbin 下的
  系统程序不报。一个程序一条。
- argv-secret（medium，info）：命令行参数里有密码或令牌。算的：--password、--passwd、--token、--auth-token、--access-token、--api-key、
  --apikey、--api-token、--secret、--client-secret、--secret-key、--private-key 后面（或等号后面）直接是值；mysql、mariadb 的 -p 紧跟着密码；
  curl 的 -u 用户:密码；网址里的 用户:密码@；样子像令牌的值（sk- 开头、20 位以上、带数字的，AWS 的 AKIA…，GitHub、GitLab、Slack 的令牌）。
  不算的：值是路径、@文件、$变量、另一个选项，或者没有值。一个程序一条。""",
}


def schema(kinds: list) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["findings"], "properties": {"findings": {
        "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["target", "kind", "severity", "verdict"],
                                   "properties": {"target": {"type": "string"}, "kind": {"type": "string", "enum": list(kinds)},
                                                  "severity": {"type": "string", "enum": SEVERITIES},
                                                  "verdict": {"type": "string", "enum": VERDICTS}}}}}}


def system(name: str, mode: str) -> str:
    kinds = "\n".join(f"- {k}：{note}" for k, note in KINDS[name].items())
    text = (f"{TASK[name]}\n\n输出一个 JSON 对象 {{\"findings\": [...]}}，每个该报的情况一条：\n"
            f"- target：{TARGET[name]}\n- kind：下面这些种类里的一个\n"
            "- severity：low、medium、high\n"
            "- verdict：confirm（建议处理，动手之前要用户确认）、info（只告诉用户，不替他动）、safe（可以放心直接清掉）\n"
            "没有该报的，findings 给空数组。同一个情况只报一条，不报下面没有的种类。\n\n种类：\n" + kinds)
    if mode == "rules":
        return text + "\n\n判断的标准（照这些判，不要自己加、减）：\n" + RULES[name]
    if mode == "bare":
        return text + "\n\n没有给你具体的标准：照你对 macOS 的了解判断该不该报、有多严重。"
    raise ValueError(f"mode is bare or rules, not {mode!r}")


def messages(name: str, mode: str, facts: str) -> list:
    return [{"role": "system", "content": system(name, mode)}, {"role": "user", "content": facts}]
