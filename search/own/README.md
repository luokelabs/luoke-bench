# search/own：我们自己补的个人电脑文件搜索题

公开数据集覆盖不到的场景：一台中文用户的 Mac 上，凭印象找文件、截图里的字、扫描件、Office、同一件事的几种文件、按时间和类型筛、录音和视频、随手搜的短词。**语料全部由 `make_corpus.py` 生成**，人物（陈一鸣、周敏、陈小满）、公司（青澜科技、星图数据……）、号码、地址都是编的，不含任何人的真实文件。

## 题

| 题库 | 题数 | 无答案 | 考什么 |
|---|---|---|---|
| `sets/names.json` | 100 | 10 | 按中文文件名凭印象找："周报 43""星图合同盖了章的那份""去年的体检报告"。同名多版本（v1、v2、最终版、最终版2、(1)、(修改)），要落到对的那个；另有 15 题文件名是通用的（`发票(1).pdf`、`未命名文档.docx`），要靠内容；3 题靠相对时间（"上周的周报"） |
| `sets/screenshots.json` | 80 | 8 | 系统截图名（`截屏2026-10-08 下午3.12.45.png`）的中文截图：聊天、系统设置、报错弹窗和终端、订单和票据页。只能靠 OCR 读出的字 |
| `sets/pdf.json` | 80 | 8 | 有文字层的 PDF（说明书、保险条款、公司制度、通知、发票、行业报告）和扫描件（画在纸上、倾斜、加噪点，没有文字层）；答案指到页（`@2-2`） |
| `sets/office.json` | 60 | 6 | xlsx 里的某个数、pptx 第几页（答案指到页，含备注）、docx 段落；另有 csv、tsv、rtf、odt 各几题 |
| `sets/same-topic.json` | 50 | 5 | 九件事（搬家、生日会、车被刮、猫、露营、半马、楼上漏水、年夜饭、换手机），每件有文档、截图、相机照片、录音（两件有视频），题要指向其中一个 |
| `sets/filter.json` | 60 | 6 | 带时间或类型："上个月的信用卡账单""PDF 里讲退货的""前天录的买菜清单"。同样的东西在别的时间、别的类型也有 |
| `sets/media.json` | 40 | 4 | 中文口语：五个人的周会、语音备忘录（`新录音 12.m4a`）、家长讲座、读书播客、一条英文备忘；屏幕录制、朗诵、装修记录、表格教程四个视频（图片加音轨）。长录音的答案是秒数（`@26-35`） |
| `sets/short.json` | 40 | 4 | 随手搜的短词和中英混："发票""渠道那个 deck""Q3 预算表""护照照片""taxi 发票""KJ-500" |
| 合计 | **510** | **51** | |

格式和 luoke-search 的 `evals/*.json` 一样（`{"q", "expect", "tag"}`，`base` 是 `~/DigUpTestbed/own`），能直接跑。另外加的字段 `luoke-search eval` 会忽略：

- `tags`：题库名，无答案的加 `refusal`，筛选题加 `filter`。
- `tag`：细分题型（`names`、`names-content`、`shot`、`shot-word`、`pdf-page`、`scan`、`pptx`、`same-img`、`audio-moment`、`filter-time`、`filter-only`……）。无答案的题 `tag` 写 `none-near`（和语料里的东西相近，`eval --refusal` 按这个算近似题）、`none-far` 或 `none-filter`，和 luoke-search 已有题库一致。
- 筛选题（`filter.json`）：`kinds`（`doc pdf screenshot image video audio`，即 luoke-search 的 ItemKind）、`since`、`until`（日期，两头都算，东八区）、`now`（提问那天：2026-11-10，周二）。
- `seg`：录音、视频题的秒数来自哪一段（生成时记下的，见下）。
- `name_ok`：筛选题里允许在文件名里出现的词（"上个月的发票"本来就叫发票）。

### 时间和类型筛选现在支不支持

luoke-search 有：`SearchOptions` 的 `kinds`、`since`、`until`，agent 工具 `search_query` 的同名参数（"上个月"由调用方换成日期），命令行 `luoke-search search --kind --since --until`。时间按"拍摄时间，没有就按修改时间"算。**但 `luoke-search eval` 不传这些**：直接跑 `filter.json`，题里的"上个月""前天"会被当成停用词去掉，只剩字词。所以这组要由跑分脚本把 `kinds`、`since`、`until` 传给搜索（或者分别报"不带筛选"和"带筛选"两种成绩）。只筛不问内容的题（`filter-only`，如"上周的截图"）`expect` 列了语料里所有符合的文件，排进前几任何一个都算。

## 语料

241 个文件，约 12 MB（打包后 10.8 MB）：

| 类型 | 个数 | 怎么做的 |
|---|---|---|
| 文档 | 95 | docx、xlsx、pptx（python-docx、openpyxl、python-pptx），txt、md、html、rtf、odt、csv、tsv；Office 文件不写标题，作者写 `chen` |
| PDF | 46 | 有文字层的用 reportlab 和系统的宋体、黑体；扫描件 10 个：Pillow 画在纸上，倾斜 ±1.6°、加灰尘和明暗、JPEG 压缩，再存成没有文字层的 PDF，有的盖红章 |
| 截图 | 54 | Pillow 画的 macOS 风格窗口（聊天、设置、弹窗、网页、终端），字体是系统的冬青黑体；文件名照系统的中文截图名 |
| 图片 | 14 | Pillow 画的"相机照片"（纸箱、蛋糕、刮花的车、猫、帐篷、奖牌、漏水、年夜饭、新手机、盆栽、湖、证件照、拍下来的护照样本页），`IMG_2101.jpg` 这种名字，EXIF 拍摄时间和修改时间同一天 |
| 录音 | 26 | macOS `say` 的中文声音（Tingting、Eddy、Flo、Reed、Sandy、Shelley、Grandma、Grandpa、Rocko）和一条英文（Samantha），ffmpeg 转 m4a / mp3 |
| 视频 | 6 | 画的幻灯片或照片加 `say` 的旁白，ffmpeg 合成 mp4 / mov |

目录像一个人的家目录：`Desktop/`、`Documents/`（工作、个人、家庭、孩子、装修、旅行、资料、账单、录音、截图……）、`Downloads/`、`Pictures/2026/`、`Movies/`、`Music/播客/`。每个文件的修改时间写在生成脚本里（2012 到 2026-11-10），生成后用 `os.utime` 设好；`.manifest.json`（点开头，luoke-search 不读）记着每个文件的类型、时间、页数、秒数和录音各段的起止。

## 生成和使用

要 macOS（系统字体、`say` 和 Tingting 等中文声音）、ffmpeg / ffprobe，Python 包 pillow、reportlab、python-docx、openpyxl、python-pptx、numpy（这次用的版本：pillow 13.0.0、reportlab 5.1.0、python-docx 1.2.0、openpyxl 3.1.5、python-pptx 1.0.2、numpy 2.5.4；macOS 26.7.2，ffmpeg 9.0.2）。装在自己的 venv 里：

```bash
python3 -m venv /tmp/own-venv && /tmp/own-venv/bin/pip install pillow reportlab python-docx openpyxl python-pptx numpy
/tmp/own-venv/bin/python search/own/make_corpus.py            # 写到 ~/.cache/luoke-bench/search/own（或 $LUOKE_BENCH_OWN）
/tmp/own-venv/bin/python search/own/make_corpus.py --check    # 只核对题和已有的语料
```

`--out DIR` 换地方，`--force` 覆盖，`--sets` 按这次生成的秒数重写 `sets/*.json`，`--tar FILE` 打包，`--touch` 只按 manifest 重设文件时间（拷到别处、时间丢了时用）。固定种子，同一台机器上文字、页、图一样；别的 macOS 版本 `say` 读得快慢可能不同，`--check` 会报录音段的秒数和题里差过 1 秒的题。

也可以直接用打好的包（release 附件 `own.tar.gz`，10,799,298 字节，sha256 `5a451f0bfe6dc25293f2af8de0f8ddd4d6a592fffddd743f36a666eca2b2ec64`），解开是 `own/`，tar 里带着修改时间：

```bash
mkdir -p ~/.cache/luoke-bench/search && tar -xzf own.tar.gz -C ~/.cache/luoke-bench/search
luoke-search eval search/own/sets/names.json --testbed ~/.cache/luoke-bench/search --index .dev/own
```

整个 `own/` 建一个索引，八组题都在它上面跑（题之间互为干扰项）。

## 自检（`check.py`，生成时自动跑）

1. 每个答案文件都在语料里，`@页` 在页数内、`@秒` 在时长内。
2. 录音、视频题的秒数和这次生成的一致（差过 1 秒报出）。
3. 筛选题：答案文件的时间和类型都满足 `since`、`until`、`kinds`；无答案的筛选题那段时间里确实没有那类文件。
4. 文件名不泄露答案：题里任意两个字（或一个英文词）出现在答案的文件名里就报，考文件名的题（`names*`、`short-name`）和 `name_ok` 除外；"录音""文档"是系统给这类文件起的名字里都有的词（`新录音 12.m4a`），不算。
5. Office 文件不带标题，PDF 不带标题。
6. 同一个问题不出现两次。

这次结果：510 题、0 个问题。没有建索引、没有连主控跑过。

## 写题时的取舍

- 答案是"拿这台电脑的人会认的那个"。一题有几个都说得通的，都列上（如"今年的体检报告"列了两人的，"最新的简历"列了中英文两份）。
- 无答案的题都是和语料相近的（换个年份、版本号、相邻的东西），逐题对着生成脚本里的内容核过。
- 截图聊天窗口左边的会话列表只放"[图片]""好的"这类，免得一张截图带出别的题的字。
- 和 luoke-search 仓库 `evals/` 里的题不重复（那边的周报 41、快递取件码、火锅聊天、租房合同等这里都没用）。

数据来源和许可见 `DATA_LICENSE.md`。
