# album：看照片·相册问答（40 题）

一次送一整本相册（16 张，长边都不超过 768 px），每张图前面一行元数据「IMG_0512.jpg · 2026-08-03 14:20 · 青岛」，问跨照片的问题：
「上次去海边是哪天」「这个月拍了几张猫」「国庆那几天去了哪些城市」「有没有拍过雪」「最近一次吃火锅是什么时候」。
四本虚构相册（北京、成都、广州、上海的人，2026 年 1–11 月）：XM3600 公开照片 58 张（CC BY 2.0，作者记在 `attribution.json`，
其中 2 张猫和 photo/own 共用）+ 6 张自己渲染的截图和小票（电影票、车票、两张火锅小票、奶茶订单、酒店订单）。
照片是世界各地拍的，城市是我们给的元数据；题只靠「照片内容 + 元数据」能答。今天 2026-11-24（周二）。

| 题型 | 题 | 例 |
|---|---|---|
| when 哪天 | 12 | 上次去海边是哪天（两处海边、要挑最近的）、最近一次吃火锅（要从小票认出火锅） |
| count 几张 / 几次 | 8 | 这个月拍了几张猫（车顶上的是猴子、9 月的不算） |
| where 哪些城市 | 8 | 国庆去了哪些城市（要说全、不能多说） |
| exists 有没有 | 6 | 有没有在北京拍过雪（没有） |
| none 相册里没有 | 6 | 去熊猫基地拍的熊猫是哪天 |

- **多图**：`unit.py` 返回 `media: "images"`、`images`（16 个绝对路径）、`labels`（每张的元数据行），`messages(unit)` 拼好消息
  （每张图前一行 label，最后是题）。run_vision 接法：`messages_for` 里 `if unit["media"] == "images": return part_module(part).messages(unit)`。
- **怎么判**（题后加「只回答答案本身，尽量短。相册里找不到就说「相册里没有」。」）：when 回答里提到的日期（2026-08-03、8月3日、8/3、八月三日）
  去重后只有答案那天；count「一共 / 共」后面的数，没有就是第一个数（日期、时间、文件名里的数字先去掉）；where 答案城市都说到、没提相册里别的城市；
  exists 用 vlm.yes_no；none 要说「相册里没有 / 没拍过」且不报相册里的日期。
- 跑：`python3 -I vision/album/gen.py --xm-dir <XM3600 照片目录>`（或 `--raw`）→ `python3 -I screen/render.py vision/album/pages --out ~/.cache/luoke-bench/vision/img`
  → `python3 -I vision/album/gen.py --shrink` → `python3 -I vision/album/check.py`、`python3 -I vision/album/unit.py`。
