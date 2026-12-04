# board：读图上的字·白板整理（40 题）

会议里拍的白板、投影上的 PPT、纸质笔记、被批注的打印议程，问「帮我整理成文字」「这页讲了哪几点」「待办有哪些」「第三点后面的数字」。
`gen.py` 用一套小记号写字（`~~划掉~~`、`^^补写^^`、`[]`/`[x]` 待办框、`{{手写}}`），同一份字既画到页面上、也拼成参考全文 ref，
划掉的字默认进这题的 never。手写用系统字体（手札体 Hannotate SC、翩翩体 HanziPen SC、楷体、娃娃体），白板有不同颜色的笔、箭头、框、便利贴；
投影是暗室、梯形透视、亮斑、摩尔纹（CSS 细条纹近似）、前排人头剪影；笔记是横线本、字歪、涂改；议程是打印表格加红蓝笔批注。

| 类别 | 题 | transcribe / points / todos / point |
|---|---|---|
| whiteboard 白板 | 10 | 2 / 3 / 2 / 3 |
| slide 投影 PPT | 10 | 2 / 2 / 1 / 5 |
| notebook 纸质笔记 | 10 | 2 / 3 / 2 / 3 |
| agenda 打印议程+批注 | 10 | 2 / 1 / 2 / 5 |

- **怎么判**（`unit.py`）：point 题同拍照翻译（short_match）；transcribe / points / todos 题后加「划掉的内容不算，不用写。」，
  facts 覆盖率 ≥ 0.75 记 1（4 条可漏 1 条）；never（划掉的字、别的栏、改之前的时间地点）命中就 0 分；被 ~~ ~~ 包着、前后约 6 字内有「划掉、取消、原来、改为……」的不算命中（「12/15（原12/10已划掉）」可以）。transcribe 另报 `char_accuracy`（对 ref 全文，只报不进分）。
- 今天 2026-11-24（周二）；用到星期换算的题带 `today`。
- 跑：`python3 -I vision/board/gen.py` → `python3 -I screen/render.py vision/board/pages --out ~/.cache/luoke-bench/vision/img`
  → `python3 -I vision/board/check.py`、`python3 -I vision/board/unit.py`。
