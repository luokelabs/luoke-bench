# 换样子（variants）

不出新题，把已有的题换个样子重新出图，看同一题分数掉多少（和原题逐题比）。

| 变体 | 题 | 怎么做 |
|---|---|---|
| `small` 缩小 | 416（webqa_zh 100、todo 186、profile 130，全部） | 原 PNG 用 PIL 缩到 50% 宽（LANCZOS）：手机图 780→390，电脑 1440→720，整屏 1680→840。模拟 Retina 截图被压、或助手为省 token 先缩图 |
| `dark` 深色 | 90（三个题库各 30） | 原 HTML 末尾加 `dark.js` 再渲染：逐个元素换算颜色（白底变深灰、黑字变浅、彩色按钮和价格保留色相、浅色开关轨道变中灰、开关圆钮保持白色），像 App 自己的深色模式；emoji 和彩色色块不反色。固定种子按类别轮着抽，一页尽量只抽一题，避开问颜色的题 |
| `english` 英文界面 | 20（webqa_zh，7 个页面：w002 w005 w006 w015 w017 w018 w020，手机 4 页、电脑 3 页） | `english/<页面>.json` 逐句对照表把页面文字换成英文再渲染；题目仍是中文问。答案里页面上的专有名词换成英文写法（`english_answers.py`），原来的中文写法也接在后面算对，原答案另存 `answers_zh` |

- 题表 `sets/{small,dark,english}.jsonl`：每行 = 原题全部字段原样 + `src`（原题 id）、`part`、`set`、`variant`；`page`/`pages` 换成变体图名（`<原图>_s50` / `_dark` / `_en`）。id 是 `sm_` / `dk_` / `en_` + 原 id。
- 图片和原图放一起（`<cache>/screen/img/`）；深色和英文的 HTML 在 `pages/dark/`、`pages/english/`。

**怎么判**（`unit.py`）：按原题所属题库的判法，直接调用 run_screen 的 `webqa_unit` / `todo_unit` / `profile_unit`，只是图换了。报分时按变体和原题库分开报，再和原题同一批题的分数比。

```bash
python3 -I screen/variants/gen.py               # 题表 + 深色/英文 HTML + 渲染 + 缩图（--no-render 只写题表和 HTML；--dump w002 列出要翻的句子）
python3 -I screen/variants/check.py             # 字段和原题一致、图片名、缩图尺寸、深色每库 30、英文页面没剩中文、英文答案在页面上
python3 -I screen/variants/unit.py              # selftest
```
