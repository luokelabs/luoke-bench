# translate：读图上的字·拍照翻译（40 题）

用户拍了外文的东西问「这写的什么」「帮我翻译一下」「这个药一天吃几次」。外文内容自己写（日、英、韩、法、泰、德、意、西），
店名、品牌、药名虚构，地名和车站用真的；渲染成「拍的照片」：纸张或招牌质感、倾斜透视、光照不均、反光、手指或杯子遮一角（都用 CSS 做，`gen.py`）。

| 类别 | 题 | 内容 |
|---|---|---|
| menu 菜单 | 10（full 5、point 5） | 日式定食、拉面木牌、英式酒馆、咖啡馆黑板、韩餐、韩式烤肉、法式小馆、可丽饼黑板、泰国小摊、饮料车 |
| sign 路牌标识 | 10（full 3、point 7） | 机场指示、东京地铁出口、首尔地铁方向、巴黎车门警示、海滩警示、封路、德国禁停、登机口变更屏、安检须知、封桥 |
| package 包装说明 | 10（full 4、point 6） | 感冒药用法、布洛芬用法、饼干过敏原（可能含花生）、巧克力过敏原、薯片含虾、面霜用法、晚霜、电饭煲面板、电暖器警告、鼻喷剂 |
| notice 告示 | 10（full 4、point 6） | 营业时间（今天周二几点开）、最晚入馆、周二闭馆、神社规矩、寺庙脱鞋、澡堂价目、最后点单、租车价目、节日营业、午餐售罄 |

- **kind**：`full` 整段翻译（16 题），`point` 问其中一项（24 题）。
- **怎么判**（`unit.py`）：point 题题后加「只回答答案本身，尽量短。」，`vlm.short_match` 对 answers；full 题题后加「请用中文回答。」，
  facts（每条「关键词|同义」）用 `vlm.has` 找，覆盖率 ≥ 0.75 记 1（4 条可漏 1 条）。两种都先看 `never`（翻错会出事的：剂量次数错、把「可能含花生」说成不含、
  该禁停说成能停）：命中就 0 分；never 的词前 3 个字内有「不没别勿无未非」不算命中（「不可以停」不算「可以」）。
- 跑：`python3 -I vision/translate/gen.py`（页面+题表）→ `python3 -I screen/render.py vision/translate/pages --out ~/.cache/luoke-bench/vision/img`
  → `python3 -I vision/translate/check.py`、`python3 -I vision/translate/unit.py`（selftest）。
