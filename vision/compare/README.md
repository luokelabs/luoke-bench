# compare：看照片·两图对比（40 题）

一次两张图，问「这两张有什么不一样」「哪张是新版本」「第二张多了什么」。

| 类别 | 题 | diff / point / which |
|---|---|---|
| page 渲染的截图对 | 28 | 19 / 5 / 4 |
| photo 公开照片 + P 图 | 12 | 6 / 5 / 1 |

- **截图对**（21 对，同一份数据出 a、b 两版，只改题问的那几处）：商品降价、停水通知改期、表格改数加行、两家报价单、撤回前后的聊天、设置开关、
  航班延误改登机口、合同两版、菜单涨价、购物车删商品、日历挪会、物流进度、首页加横幅、房源降价、通知改错字、账单多一笔、路线拥堵、
  幻灯片改数、两张咖啡小票、改签前后的车票、两个套餐。「哪张是新的」有时在前、有时在后。
- **照片对**（XM3600，CC BY 2.0，`attribution.json`）：PIL 擦掉一个东西（鸟、两只羊、山坡上的树、蹲着的人）、贴一个 emoji 物体（狗、飞机、
  鸡腿、鸭子、帆船）、换颜色（直升机、红车变蓝）、左右翻转。原图 `xm_<id>.jpg`，改过的 `cmp_<名>_b.jpg`。
- **多图**：同 album，`media: "images"`，labels 是「第一张：」「第二张：」，`messages(unit)` 拼消息；题前说「我发了两张图，第一张在前，第二张在后。」
- **怎么判**：diff 题后加「说出具体哪里不一样，没变的地方不用说。」facts 覆盖率 ≥ 0.66（1–2 条要全中，3–4 条可漏 1 条）；
  which 看回答最先提到的是第一张还是第二张；point 答案在回答里。三类都先看 never（没改的地方说成改了、旧值当答案）：
  前面有否定词、前后有「原来、改成、从、第一张」这类说改之前的词、后面紧跟「没变 / 一样」的不算命中（「C23（原来是 B12）」可以）。
- 跑：`python3 -I vision/compare/gen.py --xm-dir <XM3600 照片目录>` → `python3 -I screen/render.py vision/compare/pages --out ~/.cache/luoke-bench/vision/img`
  → `python3 -I vision/compare/gen.py --shrink` → `python3 -I vision/compare/check.py`、`python3 -I vision/compare/unit.py`。
