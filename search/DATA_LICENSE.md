# 螺壳搜索公开集：数据出处和许可

只做评测、不商用。每块的语料打成一个 `<块>.tar.gz`，作为 luoke-bench 的 GitHub Release `search-corpus-v1` 的附件给同事下载（`get_corpus.py`）；仓库里只放抽样脚本、抽中的 ID、题和 qrels。下面每份数据都允许再分发；**标了 SA 的块，语料和由它做出的题、qrels 按 CC BY-SA 4.0 给出**，再转给别人要保留署名、同样按 SA。

源文件的版本都钉在 `fetch.py` 的 `HF` 里（2026-11-09 取）。种子 20261109。

| 块 | 来源（版本） | 许可 | 我们改了什么 |
|---|---|---|---|
| `xm3600-zh` | Crossmodal-3600 中文描述：HF `mteb/XM3600T2IRetrieval`@963e5fc；每张图的地区和署名：google.github.io/crossmodal-3600 的 `captions.zip`、`image_attributions.csv` | 描述：CC BY 4.0（Google）；MTEB 的打包卡片标 CC BY-SA 4.0，**按 SA 处理**。图：Open Images 里的 Flickr 照片，抽中的 1,500 张全是 **CC BY 2.0**，作者和原图地址逐张在 `ids/xm3600-zh.json` 的 `attribution` | 重新编码成 JPEG（去掉全部元数据，EXIF 里的描述也没了），改名成 `IMG_4xxx.jpg` |
| `mvision-zh` | MIRACL-VISION zh：HF `nvidia/miracl-vision`@309e169 | **CC BY-SA 4.0**（页面是中文维基百科的截图；附加说明 Apache 2.0） | 一半存成 PNG（`截屏….png`），一半几页一份拼成没有文字层的 PDF，改名 |
| `vidore-en` | ViDoRe v3：HF `vidore/vidore_v3_hr`@0cdf097、`vidore_v3_finance_en`@7f432c1、`vidore_v3_industrial`@e26c864，连同各自 `pdfs/` 下的整份 PDF | 标注、qrels：CC BY 4.0（Illuin Technology）。文档按各自 `documents_metadata.license`：hr 14 份是欧盟出版物 **CC BY 4.0**；finance 6 份是 SEC 年报，**公有领域**；industrial 是美国空军技术令，**Distribution Statement A**（准予公开发布，分发不限）。都能再分发；打包的是 hr 14 份、finance 6 份、industrial 25 份：industrial 的 `TO_36-1-191`（371 MB 的扫描件）和 `TO_35-1-18`（107 MB）按用户 11-09 的决定不收；用到前一份的 7 道题换成了同数据集里同题型、同难度的题（不取超过 50 MB 的 PDF，先取有文字层的），后一份没有题用到；规则在 `fetch.py` 的 `DROPPED_ORDER` | 改名；12 份 PDF 删掉了无答案题的答案页（共 21 页，哪份删了哪页见 `ids/vidore-en.json` 的 `removed_pages`），其后的页码顺延 |
| `t2-zh` | T2Retrieval：HF `mteb/T2Retrieval`@921dd3a（段落、问题）；分级相关度：HF `THUIR/T2Ranking`@2a369a4 `data/qrels.dev.tsv` | Apache 2.0（THUIR）；段落取自搜狗等搜索引擎的网页 | 一段一个文件，20% 转成 docx、pptx，改名 |
| `miracl-zh`、`miracl-en` | MIRACL dev（MTEB 的难负例子集）：HF `mteb/MIRACLRetrievalHardNegatives`@332a9ac | 标注 Apache 2.0；段落是维基百科（CC BY-SA 3.0），MTEB 打包标 **CC BY-SA 4.0，按 SA 处理** | 一段一个文件（标题写在开头），20% 转成 docx、pptx，改名 |

“改名”：文件名用中性的模板和随机编号（`笔记/笔记 2696.txt`、`Documents/report 4821.pdf`、`截图/截屏2026-06-15 下午12.17.46.png`），不含答案；源 ID 和文件的对应在 `ids/<块>.json`。

## 署名（引用）

- Crossmodal-3600：Thapliyal, Pont-Tuset, Chen, Soricut. *Crossmodal-3600: A Massively Multilingual Multimodal Evaluation Dataset.* EMNLP 2022. 图片来自 Open Images（Kuznetsova et al., IJCV 2020），每张的作者见上。
- MIRACL-VISION：Osmulski, de Souza P. Moreira, Ak, Xu, Schifferer, Oldridge (NVIDIA). *MIRACL-VISION: A Large, Multilingual, Visual Document Retrieval Benchmark.* 2025.
- ViDoRe v3：Illuin Technology. *ViDoRe V3: a comprehensive evaluation of retrieval for enterprise use-cases.* 2025. 文档：European Commission（Publications Office of the EU）、U.S. SEC EDGAR、U.S. Air Force（Robins AFB technical orders）。
- T2Ranking：Xie, Dong, Wang, Lv, Yao, Gao, Wang, Ma, Liu (THUIR). *T2Ranking: A large-scale Chinese Benchmark for Passage Ranking.* SIGIR 2023.
- MIRACL：Zhang, Thakur, Ogundepo, Kamalloo, Alfonso-Hermelo, Li, Liu, Rezagholizadeh, Lin. *MIRACL: A Multilingual Retrieval Dataset Covering 18 Diverse Languages.* TACL 2023. 段落来自维基百科（Wikipedia contributors）。
- MTEB / MMTEB 的打包：Muennighoff et al. 2023；Enevoldsen et al. 2025。
