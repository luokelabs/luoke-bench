# screen 用到的数据：出处和许可

题和网页都是自己造的。截图打包放在 GitHub Release `screen-data-v1`（`python3 -I vision/get_data.py screen` 下载），不进 git。

| 题库 | 出处和版本 | 许可 | 改了什么 |
|---|---|---|---|
| `webqa/own_en` 60 | 自己造的 30 个英文网页（`webqa/gen_en.py` → `webqa/pages/en*.html`），按网站类型分 6 种版式（落地页、新闻、商店、文档、论坛、表格），带真实网站常见的 Cookie 条、促销条、面包屑、侧栏；照 VisualWebBench 的考法出：问答 30、框内读字 20、读标题 10 | 团队自写，内容全虚构，域名 `.example` | 提示词照 VisualWebBench；`gen_en.py` 用 Playwright 量出红框的位置 |
| `webqa/webqa_zh` | 自己造的中文网页（`webqa/gen.py` → `webqa/pages/*.html`，`render.py` 渲染） | 团队自写，内容全虚构，域名 `.example` | — |
| `todo/todo` | 自己造的截图（`todo/gen.py`）；事件字段参考 MAILEX（CC BY 4.0）的事件结构，没用它的题 | 团队自写 | — |
| `profile/profile` | 自己造的截图（`profile/gen.py`） | 团队自写 | — |

## 引用

- VisualWebBench（`own_en` 照它的考法）：Liu et al., COLM 2024. MAILEX：Srivastava et al., 2023.
