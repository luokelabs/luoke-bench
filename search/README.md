# 螺壳搜索（luoke-search）的 benchmark

七块：六块从公开数据集抽题（语料落成本地文件：图片、截图、PDF、txt/md/docx/pptx），一块 `own` 是我们自己写的 510 题（说明见 `own/README.md`）。都用 luoke-search 自己的命令行建索引、跑分。公开集的出处和许可见 `DATA_LICENSE.md`。

**一共 1,699 题，其中无答案 170 题**：公开集 1,189（无答案 119），own 510（无答案 51）。

| 大类 | 分类（块 / 小项） | 考什么 | 题（其中无答案） | 语料 | 包 |
|---|---|---|---|---|---|
| 公开 · 中文 | `xm3600-zh` ¹ | 中文描述搜照片（XM3600） | 300（30） | 1,500 张照片 | 105 MB |
| | `mvision-zh` | 维基页面截图和扫描 PDF 里的字（MIRACL-VISION） | 189（19） | 2,000 页：1,000 张截图 + 176 份 PDF 共 1,000 页 | 454 MB |
| | `t2-zh` | 中文网页段落，按相关度分层（T2Retrieval） | 300（30） | 5,000 段 | 26 MB |
| | `miracl-zh` | 中文维基段落（MIRACL zh dev） | 150（15） | 2,500 段 | 10 MB |
| 公开 · 英文 | `vidore-en` | 英文 PDF 指到页（ViDoRe v3 hr、finance、industrial） | 150（15） | 45 份整份 PDF，共 8,773 页 | 200 MB |
| | `miracl-en` | 英文维基段落（MIRACL en dev） | 100（10） | 2,000 段 | 8 MB |
| 自建 `own`（中文，一个索引） | `names` | 凭印象找文件名、同名多版本 | 100（10） | 241 个文件（文档、PDF、截图、照片、录音、视频），整块一个语料 | 11 MB |
| | `screenshots` | 截图里的字（OCR） | 80（8） | 〃 | 〃 |
| | `pdf` | 文字层 PDF 和扫描件，指到页 | 80（8） | 〃 | 〃 |
| | `office` | xlsx、pptx、docx、csv、tsv、rtf、odt | 60（6） | 〃 | 〃 |
| | `same-topic` ¹ | 同一件事的文档、截图、照片、录音里挑对的 | 50（5） | 〃 | 〃 |
| | `filter` ² | 带时间、类型筛选 | 60（6） | 〃 | 〃 |
| | `media` ¹ | 录音、视频里说的话，指到秒 | 40（4） | 〃 | 〃 |
| | `short` | 随手搜的短词、中英混 | 40（4） | 〃 | 〃 |

¹ **只在 32、128 档有意义**（开了图片和声音向量）：`xm3600-zh`，own 的 `same-topic`、`media`；`filter` 里问照片、录音、视频的几题也是。别的档只按字词，这几项的分数不代表搜图、搜录音。
² `luoke-search eval` 不传类型和时间，这组由 `run_search.py` 逐题用 `search --kind … --since … --until …` 搜、自己算（见下）。

- `sets/<块>.json`：有答案的题（luoke-search `eval` 的格式，`base` 是 `~/DigUpTestbed/<块>`）；`sets/<块>-noanswer.json`：无答案的题（`expect` 为空，tag `none-near`：它们的正例从语料里删了）；`sets/<块>.qrels.tsv`：原始分级，算 nDCG@10。
- `ids/<块>.json`：抽中的源 ID、文件对应、PDF 页数；`corpus.sha256`：各包的校验和。
- 抽法：种子 20261109；有 BM25 难度的块按“BM25 能不能把正例排进前 10”各一半（够的话），ViDoRe 每份 50 题再按题型分，XM3600 按图的地区分，T2 先按最高相关度（3 或 2）分。

## 怎么跑

```bash
python3 search/get_corpus.py                 # 从 release search-corpus-v1 下载、校验、解到 ~/.cache/luoke-bench/search
python3 search/run_search.py --check         # 题、qrels、文件对得上（不建索引、不连主控）
(cd ../luoke-search && swift build)          # 要它的命令行
LUOKE_HUB_SOCKET=<实验室主控的 socket> python3 search/run_search.py --label <名字> --tier 32
```

每块在自己的数据目录建索引：`~/.cache/luoke-bench/search-data/<label>/<块>`（`LUOKE_BENCH_SEARCH_DATA` 可改），luoke-search 每条命令都带 `--index` 它，环境里 `LUOKE_SEARCH_HOME` 也设成它；碰到 `~/.luoke-search`、用户自己的 `LUOKE_SEARCH_HOME` 或语料目录就停。没设 `LUOKE_HUB_SOCKET` 只按字词搜；设成本机正在用的主控（`~/Library/Application Support/luoke-core/run/hub.sock`）要加 `--allow-installed-hub`。结果在 `results/<label>/`：`summary.md`（公开集中英文分开，own 按八个小项）、每块的 `eval`、`refusal`、逐题排名。

own：整个 `own/` 建一个索引，八组题都在上面跑，按题的 `tags`（题库名）分开报分。没有筛选的题走 `eval`；`filter.json` 的题带 `kinds`、`since`、`until`，逐题跑 `search --json`，每个类型一个 `--kind`，日期写成东八区的完整时间：`--since 2026-10-01T00:00:00+08:00 --until 2026-10-31T23:59:59+08:00`（两头都算；只写日期的话 luoke-search 按本机时区算）。`now`（2026-11-10）没有参数可传，也不需要：“上个月”这类已经由出题人按 `now` 换成了日期，luoke-search 不按新旧排序。`expect` 列了几个文件的，任何一个排进前 k 都算。无答案题：`none-near`、`none-far` 进 `eval --refusal`（`none-near` 算近似题）；`none-filter` 带筛选，按“筛完没有结果”算拒掉，单独报。解包会保留文件的修改时间，筛选题靠它。

重做语料：`fetch.py download / build / pack`（要 huggingface_hub、pyarrow、pillow、python-docx、python-pptx、pypdf、numpy，装在自己的虚拟环境里）。
