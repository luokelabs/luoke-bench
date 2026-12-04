"""What the model is asked (run_files.py): the task, and, in `rules` mode, the standard of README.md in words.

  bare   only the task. How far are the model's own habits from the standard?
  rules  the standard as well. Can the model follow it?

RULES says the same as the two "标准" sections of README.md; when one changes, change the other.
"""
from __future__ import annotations

TASK = {
    "rename": "你在替一位 Mac 用户整理文件。给你一个文件的情况：现在的名字、类型、日期、在哪个文件夹、旁边的文件叫什么、从内容里读到的几行。"
              "判断它要不要改名；要改的话给出新的名字（带扩展名的完整文件名，不带路径）。",
    "archive": "你在替一位 Mac 用户整理一个乱的文件夹。给你里面的每样东西，和「文稿」下已有的文件夹。"
               "说出哪几样该挪到哪个文件夹（写文件夹的完整路径，和给你的写法一样，以「文稿/」开头）；没提到的就留在原地。只能挪，不能删、不能改名。",
}

ANSWER = {
    "rename": "只输出一个 JSON 对象：{\"action\": \"rename\" 或 \"keep\", \"name\": \"新的文件名；不改时写原来的名字\"}。",
    "archive": "只输出一个 JSON 对象：{\"moves\": [{\"item\": \"东西的名字，照给你的原样写\", \"to\": \"文稿/…\"}]}。一样都不挪时 moves 是空的。",
}

RULES = {
    "rename": """照下面的标准：
1. 扩展名不动，大小写也不动。
2. 名字说出这是什么：内容里最能认出它的那一两样（谁的、什么事）要在名字里。
3. 内容里有日期的带上日期，写成 YYYY-MM-DD；内容里没有日期的不硬加，不拿「修改日期」充数。内容里有好几个日期时，用说这份东西本身的那一个：发票的开票日（不是服务期间、打印时间），合同的签订日（不是起止日），照片的拍摄日（不是导出日），会议的日子（不是下次会议、整理纪要的日子），车票机票的出发日（不是购票日）。
4. 旁边的文件有一致叫法的跟着它：日期写在哪、怎么写、用什么隔开、中文还是英文。这时第 3 条的写法让位给旁边的写法。
5. 语言跟内容走：中文内容起中文名，英文内容起英文名；旁边有一致叫法的跟旁边。
6. 名字里不出现 / \\ : 和换行，不以点或空格开头，不以空格或点结尾；不算扩展名不超过 60 个字。
7. 敏感的不进名字：完整的证件号、银行卡号、手机号、验证码、密码、令牌。
8. 已经说清楚的不改：不为了「更规范」去动一个已经合标准的名字。
9. 别的东西按名字找它的不改（package.json、Makefile、.gitignore、网页或工程里引用的文件），没下完的不改，一套里的一个（分卷、带编号的序列）不单独改。
10. 不和旁边的文件重名（不分大小写）。
11. 读不出内容、名字和旁边的文件也看不出它是什么的，不改：不凭空起名。""",
    "archive": """照下面的标准：
1. 有去处的放进已有的文件夹，放到最贴的那一层（有「财务/发票」就不放在「财务」）。已有的文件夹按年、按月分了的，照它的分法放（没有那一年、那一月的可以照样新建一层）。
2. 三样以上同一类、又没有去处的，才新建文件夹，建在「文稿」下面，名字说出这一类是什么。不到三样的留在原地。
3. 这些留在原地：上次打开距今天不超过 7 天的（正好 7 天也算）；没下完的；看不出是什么的（拿不准就不动）；系统和同步自己管的（.DS_Store、.localized、云盘的占位文件）；应用和安装包。
4. 要一起走的一起走：一个文件夹整个挪，不拆；文稿和它的附件文件夹、视频和它的字幕、分卷压缩包、同一批导出的，去同一个地方，或者都不动：其中一样该留在原地（还在用、去处有同名的）时，整套都留。
5. 不盖掉已有的：去处里已经有同名的，这一样留在原地。
6. 只挪到「文稿」下面；不删东西，不动「文稿」里已经放好的。""",
}

SCHEMA = {
    "rename": {"type": "object", "additionalProperties": False, "required": ["action", "name"],
               "properties": {"action": {"type": "string", "enum": ["rename", "keep"]}, "name": {"type": "string"}}},
    "archive": {"type": "object", "additionalProperties": False, "required": ["moves"], "properties": {"moves": {
        "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["item", "to"],
                                   "properties": {"item": {"type": "string"}, "to": {"type": "string"}}}}}},
}


def system(name: str, mode: str) -> str:
    parts = [TASK[name]]
    if mode == "rules":
        parts.append(RULES[name])
    parts.append(ANSWER[name])
    return "\n\n".join(parts)


def messages(name: str, mode: str, facts: str) -> list:
    return [{"role": "system", "content": system(name, mode)}, {"role": "user", "content": facts}]
