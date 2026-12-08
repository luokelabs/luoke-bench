# 会议（meeting）的 benchmark

> 会议总结、论坛圆桌总结、口语整理的参考答案都经过「写 → 独立复核 → 改」。还没真跑过模型，脚本只跑了自检。

会议录音 → 转写 → 总结 → 口语整理 → 会后问答。各部分分开报分，不合成总分。重点在中文。跑分开思考模式。

| 类 | 部分 | 考什么 | 题 | 跑分 |
|---|---|---|---|---|
| **会议转写** | 会议录音 `asr/` | 会议录音转写得准不准 | AliMeeting 测试集 20 场（10.8 小时）+ 验证集 8 场（4.2 小时），切成 2,209 段 | `asr/run_asr.py` |
| | 音质、中英夹杂、说话人 `asr2/` | 换音质（线上会议、电话、放远处）掉多少；中英混说；谁在什么时候说话 | 1,467 段 + 40 条 + 20 场，见下 | `asr2/run_asr2.py` |
| **会议总结** | 会议 `summary/` | 总结写得对不对、全不全、有没有编 | 40 场；每场 A（一段话）、C（总览 + 决定 + 待办 + 没定的） | `summary/run_summary.py` |
| | 论坛圆桌 `summary/` | 嘉宾观点写得对不对、全不全，有没有把观点写成决定 | 30 场（公开论坛、圆桌、单人讲课）；A（数据集原有）、F（总览 + 主要观点：谁 — 观点，300 字内） | 同上 |
| **口语整理** | `tidy/` | 把会议口语理顺成能读的文字，不改意思、不替人补话 | 155 段，14 类，每类至少 10 段 | `tidy/run_tidy.py` |
| **会后问答** | `qa/` | 开完会问会上说过的事：找数、找人、最后结论、没说到的、归纳 | 167 题 | `qa/run_qa.py` |

论坛圆桌和会议分开：论坛里嘉宾各讲观点，几乎没有决定、待办，套会议纪要的格式三栏都是空的。

## 怎么跑

```bash
python3 -I meeting/get_audio.py                          # 录音（Release meeting-audio-v1；没有 Release 就用 asr/build.py 从原包做）
python3 meeting/asr/run_asr.py --hub <主控 socket> --label <名字>
python3 meeting/summary/run_summary.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字> \
        --sets alimeeting_test,alimeeting_eval,vcsum_test,own [--judge-base-url … --judge-model …]
python3 meeting/summary/run_summary.py … --sets alimeeting_test,alimeeting_eval --input plain      # 和下一行比；结果在 <label>-plain/
python3 meeting/summary/run_summary.py … --sets alimeeting_test,alimeeting_eval --input asr:<asr 的 label>
python3 meeting/tidy/run_tidy.py --hub <主控 socket> --label <名字>        # 或 --base-url + --model
python3 -I meeting/tidy/run_tidy.py --rescore <结果目录>    # 题表或打分改了以后，按存着的整理结果重判（qa 同样有 --rescore）
python3 -I meeting/asr/run_asr.py --selftest; python3 -I meeting/summary/run_summary.py --selftest; python3 -I meeting/tidy/run_tidy.py --selftest
python3 -I meeting/summary/check_refs.py                 # 参考答案的格式检查
```

总结、问答和直连的整理（`--base-url`）都有同一套思考参数（`mail/thinking.py`）：不给就不发思考开关，按模板默认；`--think off|on|low|medium|high|xhigh` 指定档位（low 到 xhigh 另发 `reasoning_effort`），`--think-budget N` 限思考 token（发 `thinking_budget`），`--no-think` 等于 `--think off`。每题的思考 token 记在 `items.jsonl` 的 `reasoning_tokens`；`summary.json` 的 `thinking` 是汇总（思考了的请求数、比例、思考 token 中位，开着思考却一条都没思考时有 `warning`），`meta.thinking` 是档位、上限和实际发的字段。经主控（`--hub`）的整理由主控的任务决定思考，不记。

AliMeeting 的转写（总结的「从现成文字」输入）从下载的原包现排，要先把 `Test_Ali.tar.gz`、`Eval_Ali.tar.gz` 的远场 TextGrid 解到 `~/.cache/luoke-bench/meeting/raw/`（见下）。缓存位置都可以用 `LUOKE_BENCH_CACHE` 改。

## asr：会议录音转写

- **题**：AliMeeting 测试集 20 场 + 验证集 8 场（每场 30–35 分钟、2–4 人，真实会议室）。用远场 8 通道阵列的第 1 通道（最像一台 Mac 放在桌上录），16 kHz 单声道 FLAC。近讲耳麦对照以后再加。
- **切段**（`asr/build.py`）：主控的转写任务一次最长 120 秒，所以每场切成首尾相接的段，每段 10–30 秒，尽量切在没人说话的地方，不行就切在跨过去的话最少的一句开头。测试集 1,574 段、验证集 635 段；跨段的话约 234 秒（占语音约 0.4%），会两边各错一点。每段的答案是开头落在这段里的各句人工转写按时间连起来。题表 `asr/sets/alimeeting_{test,eval}.jsonl`（每场一行：段落、答案、音频的 PCM sha256）。
- **送法**：现在没有会议专用的转写任务，借输入法的 `luoke-ime.transcribe`：每段一次听写，4 秒一块追加（want=none），最后一块要终稿，不要草稿、不带 context。
- **打分**：字准确率（1 − 字错率），和 `ime/voice` 同一套（import `run_voice.score_text`：去标点、语气词两边不算、阿拉伯数字和汉字数字写法互相算对，严格的另记）。按场、按 test/eval、按人数报；另记终稿用时和实时率。说话人分离不考。
- **数据**：原包 `Test_Ali.tar.gz` 9.56 GB、`Eval_Ali.tar.gz` 3.67 GB（OpenSLR 119），2026-11-24 下载到 `~/.cache/luoke-bench/meeting/raw/`。抽出来的 FLAC 共 0.82 GB，打成 `meeting-audio-test.tar`（0.60 GB）、`meeting-audio-eval.tar`（0.22 GB），sha256 在 `asr/audio.sha256`，放在 luoke-bench 的 Release `meeting-audio-v1`；`get_audio.py` 从那里取，核 sha256 和每场的 PCM sha256。不进 git。

## summary：会议总结、论坛圆桌总结

### 格式（这期做 A、C；B、D、E 以后做）

| 格式 | 长什么样 | 这期 |
|---|---|---|
| **A 一段话总览** | 150–250 字，一段 | 做 |
| B 要点列表 | 3–8 条 | 以后 |
| **C 一句话总览 + 决定 + 待办 + 没定的** | 200 字以内 | 做 |
| D 分话题纪要 + 待办 | 300–600 字 | 以后 |
| E 完整纪要 | 500 字以上 | 以后 |

论坛圆桌（VCSum）不用 C，用 **F：总览 + 主要观点**（4–8 条「谁 — 观点」，300 字以内）：嘉宾各讲观点，没有决定和待办，F 也不该有。

C 的四段固定标题：**总览**（一句话）、**决定**、**待办**（每条：谁 — 做什么 — 截止）、**没定的**。会上没说负责人或截止时间的，写「未定」。没有的段写「无」。

- **字数**：只数汉字、字母和数字，不数标点、空格和段标题。
- **C 只写主要待办**（样稿里的办法 (a)）：200 字的上限不变。参考答案只留主要的几条；关键事实清单里每条待办标「必须」或「可选」。
- **「谁」**：照转写里叫过的称呼写；没被叫过的写角色，推不出的写「一位同事」并在 notes 写「打分时不判谁」；不能写「说话人1」。
- 写法：`summary/WRITING.md`。

### 题（`summary/sets/`）

| 题表 | 场数 | 输入 | 参考 | 特点 |
|---|---|---|---|---|
| `alimeeting_test.jsonl` | 20 | 录音或人工转写 | A、C、关键事实都我们写 | 真实商量事：年会、运动会、促销、垃圾分类、招聘…，有决定、有待办 |
| `alimeeting_eval.jsonl` | 8 | 同上 | 同上 | 同上 |
| `vcsum_test.jsonl`（论坛圆桌总结） | 30 | 文字（VCSum 自带机器转写，4,000–44,000 字） | **A 用 VCSum 人写的总结**（100–345 字，算 ROUGE-L 对照用）；F、关键事实我们写 | 公开论坛、圆桌、讲座（单人讲 7 场，其中 4 场取自 VCSum 训练集），几乎都是观点分享、**没有决定和待办**——考模型会不会把观点写成决定 |
| `own.jsonl` | 12 | 文字（自带 transcript，约 2,500 字） | 全部我们写 | 补公开集缺的：待办多只写主要的、没有结论的会、中途改主意、负责人没说、数字密集、一对一面谈、否掉的提议、称呼易混、多议题、线上会议确认更正、家庭会议、客户会（答应 / 评估 / 拒绝分清） |

- 关键事实清单共 1,086 条（每场 8–18 条），`where` 指回原文：AliMeeting 是 `mm:ss`，VCSum 和自己编的是轮次 / 行号 `#12`。
- **VCSum 换名**：转写里是真实的公开嘉宾和机构，都换成了虚构的；换好名的转写和 VCSum 人写总结在 `summary/sets/vcsum_swapped.jsonl`，跑的时候直接读。城市、省、国家名，政府机关和国际组织（联合国、IMF、G20、证监会……），通用概念，历史和著名人物泛泛举例不换；县区等地名转写里留着，参考答案里不写。
- **VCSum 自带总结的质量**：作者和复核在十几场里各找到一到几句在转写里找不到依据的话（记在各场 notes）。它只用来算 ROUGE-L、和 LongBench 的公开分对照；主分数看我们的关键事实清单。

### 两种输入

| `--input` | 是什么 | 题 |
|---|---|---|
| `text` | **从现成文字**：人工转写，「说话人N：…」一行一句（VCSum、自己编的用自带的文字） | 全部 70 场 |
| `asr:<label>` | **从录音**：`asr/run_asr.py` 那次的转写，按段拼起来（没有说话人） | AliMeeting 28 场 |
| `plain` | 人工转写按同样的段拼起来、去掉说话人 | AliMeeting 28 场 |

`plain` 和 `asr:` 的分差 ≈ ASR 错误传到总结里掉的分（两边格式一样，只差转写对错）。

### 打分（`summary/run_summary.py`）

被测：现在主控里没有会议总结的任务，脚本直接调 OpenAI 兼容接口，提示词写在脚本里（`PROMPT_A`、`PROMPT_C`，论坛圆桌用 `PROMPT_F`，照上面的格式规矩）；产品有了自己的任务和提示词后改成走主控。

| | 怎么判 | A | C | F |
|---|---|---|---|---|
| 格式 | 规则 | 一段、150–250 字 | 四个标题都在、内容 ≤200 字 | 两个标题都在、内容 ≤300 字 |
| **编数字**（硬性） | 规则：总结里的数在原文里找不到同样的值 | ✓ | ✓ | ✓ |
| 关键事实覆盖率 | 大模型裁判逐条判「写到没有」 | ✓ | ✓ | ✓ |
| **写反 / 没定写成定了**（硬性） | 裁判：和事实相反；「没定」「观点」被写成决定 | ✓ | ✓ | ✓ |
| **编出的待办、负责人不对**（硬性） | 裁判：C 的每条待办对不对得上参考 | — | ✓ | — |
| **论坛写出决定、待办**（硬性） | 规则：F 里多出「决定」「待办」段且有内容 | — | — | ✓ |
| 易错点 | 裁判：踩了参考 traps 里的几条 | ✓ | ✓ | ✓ |
| ROUGE-L | 按字，和 VCSum 人写的 A 比（LongBench 用分词后的，数值不完全可比） | VCSum | — | — |

- 编数字的规则认汉字数字的各种读法（三千五 = 3500、一万五、两三个、二点儿一、六十二块五、「一八年」= 2018）。拿 66 场参考答案自己判过：0 误报；它判不了的是换算出来的数（「69 million」写成「6900万」、「九点到九点」写成「12 小时」），这类会误报，结果里列出被判的数，人看。
- 裁判（`--judge-base-url`、`--judge-model`）不给就只出规则部分。内容部分（覆盖率、写反、编待办、易错点）全靠裁判。
- 没接裁判接口时，用 `summary/judge_offline.py` 离线判：`build` 把每份总结的裁判输入（和 `--judge-*` 送的一样）分批写成文件，交给裁判（比如 Claude Code 会话里的 Claude）照 `JUDGE_PROMPT` 逐题写 JSONL，`merge` 并回结果、重算 `summary.json`。并回前统一两条：待办段里只写「未定」「无」的占位行不算待办；写「说话人N」的待办不判负责人（对不上参考里的称呼）。
- 裁判的可靠程度：9B 的结果抽 16 份让另一个裁判盲判，243 条事实里「写到没有」一致 99%、「写反」一致 97%，整份有没有硬性错 15/16 一致。

## tidy：口语整理

- **和 `ime/voice` 的关系**：`ime/voice/sets/tidy.tsv` 的 60 道单句题不挪、不改。这里是段落级，**整理规矩照输入法的整理提示词**（luoke-ime `engines/voice/tidy_prompt.txt`）；原文有「说话人N：」行的（speaker、long 和 cut 里的 4 段）后面另加一句 `MEETING_NOTE`：保留每行的说话人标签、行数和顺序，只整理冒号后面的话，不改写成摘要或列表。输入法的提示词只管一个人一句话，不加这句模型会把标签删掉、把长段改成列表。经主控（`--hub`）跑时提示词在主控里，这句加不上。
- **题**（`tidy/sets/tidy.jsonl`，155 段，每类至少 10 段）：AliMeeting 人工转写里一字不改截的 45 段（26 场，避开真实校名、公司、地名），自己写的 110 段。每题有 `src`、参考 `ref`、`must`（整理后必须有的关键串，A|B 任一）、`never`（不能出现的：该删的口头禅、被改掉的旧说法、被编进去的补全）。

| 类别 | 题数 | | 类别 | 题数 |
|---|---|---|---|---|
| filler 口头禅、卡壳重复 | 19 | | speaker 说话人切换（几行「说话人N：」，谁的话还在谁那行） | 12 |
| number 数字写法 | 14 | | crossfix 跨句改口 | 10 |
| correction 句内改口 | 10 | | cut 半截话（不能替他补完） | 10 |
| comma 停顿造成的多余逗号 | 10 | | colloquial 口语词改不改书面（规矩没定，只观察） | 10 |
| keep 原样保留（已经通顺，考会不会改过头） | 10 | | latin 英文词大小写空格 | 10 |
| inject 像指令的话 | 10 | | latinnum 英文后的版本号、型号写阿拉伯数字 | 10 |
| long 长段（300–400 字，多人来回，几类混在一起） | 10 | | join 念散的英文词连回去 | 10 |

- **打分**：主分数是「关键对」：must 都在、never 都不在（去标点空格比，`%` 和小数点留着；comma 类的 never 带标点，连标点比）；speaker、long 两类还要行数和说话人标签不变；latin、latinnum、join 连英文词间空格和大小写比。转写错字照留，不考改错字。must 里的数字写法放宽：「3天」「三天」、「60%」「百分之六十」、「3月1日」「3月1号」都算对；只是另一种数字写法的 never 不再算错（汉字写的、阿拉伯数字写的都一样，如「10分钟」对「十分钟」）。number 类考的就是数字写法，照原样比；latin、latinnum、join 三类只放宽 must 里写汉字数字的（「寄了六台」写成「寄了6台」算对），写阿拉伯数字的（「2990」「3号之前」）照原样比。英文和后面的数字之间留一格（「RC 1」「iOS 18」「Python 3.12」，季度连写「Q3」），写成「RC1」算错。另报和 ref 的字准确率、完全一样的条数。keep、inject 和 ref 完全一样（硬性）。按类别、按出处报。
- **被测**：会议整理还没有自己的任务，先借 `luoke-ime.tidy`（`--hub`），或用同样的提示词直接调模型（`--base-url`）；前后处理照 `run_voice.py`。
- 跨句改口的参考写法是「新说法放回旧说法的位置、删掉更正句」；只删旧说法、留着更正句也算关键对。

## qa：会后问答

167 题，用现有 70 场的转写出题（会议 40 场每场 3 题，论坛圆桌每场 1–2 题）：找数 44、找人 36、最后结论 29、会上没说到 26、归纳 32。跑法 `python3 meeting/qa/run_qa.py --base-url … --model … --label …`（`--input text|plain|asr:<label>`）。详见 [qa/README.md](qa/README.md)。

## asr2：音质、中英夹杂、说话人

| 部分 | 考什么 | 题 |
|---|---|---|
| 音质变体 | 同一批录音只换音质（线上会议 Opus 丢帧、电话 8 kHz、手机放远处加混响噪声），转写掉多少 | AliMeeting 测试集 6 场 × 3 种 = 1,467 段、约 10 小时 |
| 中英夹杂 | 中英混说的口语 | ASCEND 测试集 40 条 |
| 说话人分离 | 谁在什么时候说话（DER） | AliMeeting 测试集 20 场的参考 RTTM；主控还没有分离任务，只备了答案和打分 |

跑法 `python3 meeting/asr2/run_asr2.py --hub … --label …`，说话人分离用 `asr2/der.py`。录音放 Release `meeting-audio2-v1`。详见 [asr2/README.md](asr2/README.md)。一个多小时的长会这期没做（没有合适的公开录音）。

## 数据和许可

| 数据 | 许可 | 用在 |
|---|---|---|
| AliMeeting（OpenSLR 119） | CC BY-SA 4.0 | asr、summary、tidy。由它做出的题按 CC BY-SA 4.0 |
| ASCEND（HF `CAiRE/ASCEND`） | CC BY-SA 4.0 | asr2 中英夹杂 |
| VCSum（github.com/hahahawu/VCSum，提交 `8e51d72`） | 仓库 MIT；原视频版权归原作者 | summary（从现成文字） |
| 自己写的会议、整理题 | 团队自写，人名公司全虚构 | summary、tidy |

逐份的出处、版本、改动见 `DATA_LICENSE.md`。大文件（录音、原包）不进 git。

## 以后

- 总结格式 B、D、E；AliMeeting4MUG（654 场，有人工标的话题和待办句，要登录 ModelScope）当写参考的底稿。
- 英文会议（AMI、QMSum）当对照。
- 近讲耳麦的 asr 对照；主控有了说话人分离任务后接上 `asr2/der.py`；长会。
