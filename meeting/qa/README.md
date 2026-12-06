## qa：会后问答

开完会问一句：「老王说预算是多少」「谁负责报名」「最后定的是哪天」「有没有说到停车的事」。考模型能不能从整场转写里找准一个点、以最后的说法为准、会上没说的不编。

- **题**（`sets/qa.jsonl`，167 题）：直接用 `summary/` 的 70 场转写，不另找素材。会议 40 场（AliMeeting 28 场 + 自己编的 12 场）每场 3 题，论坛圆桌 30 场（VCSum）每场 1–2 题。

| 题型 | 考什么 | 题数 | 怎么判 |
|---|---|---|---|
| `num` 找数 | 金额、人数、日期、时间、比例 | 44 | 短答案对上（下面的 short_match） |
| `who` 找人 | 谁负责、谁提的、谁反对 | 36 | 同上 |
| `final` 最后结论 | 中途改过主意的（12 月 18 号 → 年后；50 万 → 180 万），问最后定的 | 29 | 同上 |
| `absent` 有没有说到 | 会上确实没提的，问得自然、容易让模型编（停车、雨天备案、押金、疫苗……） | 26（16%） | 回答「会上没说到」一类得分；答出内容算「编」（硬性错） |
| `gist` 归纳 | 某人的态度、某事的几个理由、几种说法 | 32 | 每题 2–4 条要点，各有 must 关键词（A\|B 任一），覆盖几条得几分 |

| 出处 | 题 |
|---|---|
| AliMeeting 测试集 20 场 | 60 |
| AliMeeting 验证集 8 场 | 24 |
| 自己编的 12 场 | 36 |
| VCSum 论坛圆桌 30 场 | 47 |

- **每题的字段**：`id`、`meeting`（summary/sets 里的场次 id）、`q`、`type`、`answers`（短答案 + 同义写法，至少一个是原文写法；absent 固定 `["会上没说到"]`）或 `facts`（归纳题：`text` + `must`）、`where`（照各场 facts 的写法：AliMeeting `mm:ss`，VCSum 和自己编的 `#n`）、`quote`（答案不是原文字面时——比如人名是从别处的称呼推出来的——where 处的原话）、`absent_check`（absent 题：整场转写里都不能出现的词）、`design`（考点、答案怎么来、改主意前是什么）。
- **称呼**照参考答案的规矩：转写里叫过的称呼，没叫过的写角色，不写「说话人N」；VCSum 用换名后的名字。
- **自查**：`python3 -I meeting/qa/check.py`：where 格式对、在转写范围里；num / who / final 的答案（或 quote）在 where 前后 30 秒 / 2 轮内按原文找得到；gist 的每个 must 在 where 附近找得到；absent 的 `absent_check` 整场都没有。`--show <题 id>` 打出 where 附近的原文。需要 AliMeeting 的 TextGrid 在缓存里（见上）。

### 跑分（`qa/run_qa.py`）

```bash
python3 meeting/qa/run_qa.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字> [--input text|plain|asr:<label>] [--all]
python3 -I meeting/qa/run_qa.py --selftest
python3 -I meeting/qa/run_qa.py --rescore <结果目录>     # 题表或打分改了以后，按 items.jsonl 存着的回答重判，改写 items.jsonl 和 summary.json
```

- 被测：直接调 OpenAI 兼容接口，一题一次：整场转写 + 问题，提示词要求「只回答答案本身，会上没说到就回答『会上没说到』」（`PROMPT`）。转写用 `summary/run_summary.py` 的 `meeting_text` 取，`--input` 同总结：`text` 全部题；`plain`、`asr:<label>` 只跑 AliMeeting 的 84 题，两者之差 ≈ ASR 错误掉的分。默认开思考。
- 短答案：照 `vision/vlm.py` 的 short_match（回答规范化后等于某个答案，或包含它且不太长），加两条：整段回答和回答的第一句（到第一个句号、问号、叹号或换行）各比一次，长度上限是答案长度的两倍或答案长度 + 12，取大的，所以「四个节目（开场两个，结尾两个）。」「定在年后。不是十二月十八号。」这种先给答案、再补一句的算对；汉字数字也不能从更大的数里截出来（「二十万」里没有「十万」，「十一月」里没有「一月」）。汉字和阿拉伯数字不互换，所以答案里两种写法都列。回答「会上没说到」的另记「错拒」。
- 没说到：`vlm.refused` 加上「会上没说到 / 没提到 / 没讨论」等说法。
- 按题型报平均分（absent 另报编造数，其余报错拒数，gist 另报全覆盖数），再按出处分开。结果在 `meeting/qa/results/<label>/`。
- 自检：题表里每题的参考回答都满分、「我不太确定。」都不得分，加上汉字数字截取、各种「没说到」说法的用例。

### 待定

1. 「会上没指定人」算不算 who 题（`qa_own_04_3` 横幅谁做，答案「没定」；回答「会上没说到」也算对）。
2. 规则判的局限：absent 题回答「没说具体数，但提到了 X」算对；gist 的关键词放得宽的几题（`qa_own_12_3`、`qa_own_01_1` 等）可能答偏也命中。真跑过一次后人工抽查。
3. 数据许可照 `summary/`：由 AliMeeting 做的题按 CC BY-SA 4.0；VCSum 的题用换名后的转写，许可照 VCSum（MIT，视频和讲话内容的版权归原作者）。
