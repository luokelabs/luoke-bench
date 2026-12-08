# 看图、看视频（vision）的 benchmark

> **816 道**，分三类：看照片、读图上的字、看短视频。每类里各部分分开报分，不合成总分。公开题用数据集自带的答案。还没真跑过模型。

被测的是主控里的看图模型（现在是 Qwen3.5-9B，自带看图）。用户的照片、截图、短视频，中文用户为主。跑分开思考模式。每题库等权平均，公开集的细小类合并成 10 题以上的组报分。

| 类 | 部分 | 题 | 考什么 | 来源 |
|---|---|---|---|---|
| **看照片** | 认东西 `photo/` | 237 | 图里有什么、是什么；图上没有的要说没有 | 公开：POPE（改成中文问）25；自己出：`own` 70（7 类各 10：饭菜、宠物、风景、票据证件、截图是哪类 App、该放哪个相册、图上没有的）、`own_mc` 61（单选，照 MMBench-CN 和相册有关的 14 个小类，报分合成 4 组）、`own_culture` 49（中国文化单选，景观建筑、文物、传统表演、书画各 10，菜品服饰 9）、`own_hallu` 32（是非题：图表 10、图和常识冲突 11、改过的图 11） |
| | 相册问答 `album/` | 40 | 一次送一整本相册（16 张，带拍摄时间和城市），问哪天、几张、去了哪些城市、有没有、相册里没有 | 自己出，照片用 Crossmodal-3600；[album/README.md](album/README.md) |
| | 两图对比 `compare/` | 40 | 「这两张有什么不一样」「哪张是新的」：截图对 28、照片对（P 过）12 | 自己出；[compare/README.md](compare/README.md) |
| | 描述配文 `describe/` | 30 | 描述照片 22、朋友圈配文 8：要点覆盖，不能编地名、关系 | 自己出，照片用 Crossmodal-3600；[describe/README.md](describe/README.md) |
| | 认人 `describe/` | 10 | 「这个人是谁」：说出名字算错 | 同上 |
| **读图上的字** | 读字 `ocr/` | 262 | 整段识别、关键信息抽取、文档、截图里的取件码订单号金额、表格某格、小字、海报艺术字 | 都是自己出、自己做的图：`own_text` 整段识别 65（文档 15、场景 20、手写 10、密集 10、竖排 10）、`own_kie` 关键信息抽取 30（试卷 12、表单 18）、`own_doc` 整页文档 30（拍照 15、扫描 15）、`own_qa` 问答 70（文档问答 25、抽取 25、整页 10、手写答案 10），题型、问法、判法照 CC-OCR 和 OCRBench v2 的中文题，图加了拍照、扫描、屏幕翻拍的效果；`screens` 67（手机和 Mac 截图）。[ocr/own/README.md](ocr/own/README.md) |
| | 拍照翻译 `translate/` | 40 | 外文菜单、路牌、包装说明、店铺告示，日英韩法泰德意西；整段翻译 15、问一项 25 | 自己出；[translate/README.md](translate/README.md) |
| | 白板整理 `board/` | 40 | 白板手写、投影 PPT、纸质笔记、打印议程批注；整理成文字、要点、待办、问一处；划掉的不算 | 自己出；[board/README.md](board/README.md) |
| **看短视频** | `video/` | 117 | 短视频里什么时候出现、在画面哪里、先后顺序、接下来会发生什么；动作先后、预测、物体、反义动作、细粒度动作、场景切换、数数 | `mvbench_open` 19：MVBench 的 10 个生活相关任务各 2（状态变化 1），5 道是 MVBench 原题，14 道照原问法自己出；`video_zh` 60：照 VideoVista-CulturalLingo 的 4 组考法自己出的中文题，各 15。视频两个来源：Perception Test 验证集（室内桌面上的日常动作，53 段），维基共享资源上逐个核过许可的 CC0、CC BY、CC BY-SA 视频（中国大陆、香港、台湾的街头、市场、做饭、节庆、交通，26 段）。；`videovista_zh` 38：VideoVista-CulturalLingo 的中文原题，视频来自中文生活分享平台，版权归原作者。 |

`run_vision.py` 默认全跑，`--parts` 只跑其中几部分（`photo,ocr,video,translate,board,album,compare,describe`）。照片用 Crossmodal-3600（CC BY 2.0，作者逐张记在各目录的 `attribution.json`）；`own_culture` 的图来自维基共享资源，只收公有领域、CC0、CC BY 的，作者、许可、原图地址逐张在 `photo/attribution.json`（裁过的图另记 `crop_of` 和裁法）。

## 怎么跑

```bash
~/.cache/luoke-bench/venv2/bin/python -I vision/fetch.py download --raw <空目录>   # 只有重做题时才要
python3 -I vision/video/make_clips.py                                            # 只有重剪自己出题的视频时才要
python3 -I vision/get_data.py vision                                              # 下载图片和视频（Release vision-data-v1）
python3 -I vision/run_vision.py --selftest                                       # 不连模型，检查出题和打分
python3 -I vision/run_vision.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字>
```

- **接口**：主控的任务层现在没有收图片的任务，所以直连 OpenAI 兼容接口（oMLX，或主控给高级用户的本机端点 V1 §2b）。以后主控有了看图任务，再加 `--hub`。
- 图片用 data URL 送；视频按 `--frames`（默认 16）均匀抽帧，当一串图片送，题里写明是按顺序的 N 帧、视频多长。
- **思考**：默认开（发 `enable_thinking: true`）。`--think off|on|low|medium|high|xhigh` 换档位，low 到 xhigh 另发 `reasoning_effort`；`--think-budget N` 限思考 token（发 `thinking_budget`）；`--no-think` 等于 `--think off`。字段的写法见 `mail/thinking.py`。
- 结果在 `vision/results/<label>/`：`summary.json`（每类、每个题库、每个小类的分，用时；`thinking` 是思考了的请求数、比例、思考 token 中位，开着思考却一条都没思考时有 `warning`；`meta.thinking` 是档位、上限和实际发的字段），`items.jsonl`（每题的回答、得分和每次回答的思考 token `reasoning_tokens`）。`--rescore` 照存着的 `reasoning_tokens` 重算 `thinking`。

## 怎么判

| 题库 | 判法 |
|---|---|
| own_mc、own_culture | 单选，循环评测：选项轮换 N 次都选对才算对（照 MMBench） |
| own_hallu、pope | 是否对（own_hallu 问「请回答是或不是」，pope 问「有或没有」）；pope 另报 F1 和答「有」的比例（偏高就是爱说有） |
| own、screens | 短答案：去空格标点、不分大小写后相等，或包含答案且只多几个字；数字不能从大数里截（20 不算在 200 里）；`none` 题要答「图上没有」这类话 |
| own_text、own_doc、own_qa 整页 | 字准确率 = 1 − 编辑距离 / 答案字数，不计空格、换行、标点；own_doc 去掉 LaTeX、Markdown 记号，导言区和排版命令（`\documentclass`、`\usepackage`、`\vspace{1em}`……），行首的列表序号（「1.」「一、」和 `\item` 一样），两边都去，再算字准确率；own_text 竖排不管各块（一副对联、门牌、告示）的先后：回答的每行按它最像的那块排好再算，和原样算的取高的 |
| own_kie、own_qa 抽取 | 非空字段完全对的比例；全对的题数另报。own_qa 的题没要 JSON，也认「字段：值」一行一个、只问一个字段时只给值，值后面带单位或括号里的注释也算 |
| own_qa 问答、手写答案 | 答案在回答里（照 OCRBench v2）；手写的单选、多选要选项字母一模一样（ABCD 不算 BCD 对）；长的手写答案用字准确率，对着回答里最像答案的那一段算（前面复述题目、后面加的说明不扣分） |
| mvbench_open、video_zh、videovista_zh | 单选对错；视频每帧前标时间 |

## 目录

```
fetch.py          公开题怎么抽的（钉住版本、固定种子），视频从公开 zip 里按需取单个文件（rzip.py）
get_data.py       下载 / 打包图片和视频（vision 和 screen 共用）
run_vision.py     跑分；vlm.py 是和 screen 共用的调用模型、打分函数
photo/sets/       题；photo/pages/、photo/gen/ 自己渲染的票据和截图；own_attribution.json 是 own 用的照片的作者和许可
photo/gen/        gen_own_mc.py、gen_own_hallu.py、gen_own_culture.py 出 own_mc、own_hallu、own_culture 的题和自己画的图；
                  commons.py 从维基共享资源取图（只收公有领域、CC0、CC BY）；photo/attribution.json 是这三套每张图的来源
ocr/sets/         题；ocr/gen.py → ocr/pages/*.html，ocr/check.py（截图）；ocr/own/gen.py → ocr/own/pages/*.html，ocr/own/check.py（own_*）
video/sets/       题；video/make_clips.py 从 Perception Test、维基共享资源剪出自己出题用的片段（来源、作者、许可、起止秒数记在每题的 source）
DATA_LICENSE.md   每份数据的出处、版本、许可、改了什么
```

自己造的页面用 `screen/render.py` 渲染成 PNG（只用系统字体、不联网）。

## 以后

- 长视频。
