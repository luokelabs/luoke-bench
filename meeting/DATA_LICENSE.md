# 会议题用到的公开数据

## AliMeeting（`asr/sets/`、`summary/sets/alimeeting_*.jsonl`、`tidy/sets/tidy.jsonl` 的一部分）

- 来源：AliMeeting Mandarin corpus（阿里巴巴达摩院语音实验室，ICASSP 2022 M2MeT 挑战赛），OpenSLR 119：https://www.openslr.org/119/ 。测试集 `Test_Ali.tar.gz`（9,555,497,666 字节，ETag `21EE833EF74F821338E9DEA468BBB9F9-912`），验证集 `Eval_Ali.tar.gz`（3,673,718,355 字节，ETag `FEA425CB59FEE8781CD152B32022C964-351`）。都在 2026-11-24 下载到 `~/.cache/luoke-bench/meeting/raw/`，不进仓库。
- 许可：CC BY-SA 4.0（https://creativecommons.org/licenses/by-sa/4.0/）。可以复制、改编，须署名、注明改动、给出许可链接，改编后的内容按相同许可分发。
- 署名：Yu et al., "M2MeT: The ICASSP 2022 Multi-Channel Multi-Party Meeting Transcription Challenge", ICASSP 2022。
- 用了什么：测试集 20 场、验证集 8 场的远场人工转写（TextGrid）。`summary/transcripts.py` 把它排成「说话人N：…」一行一句，作为「从现成文字」的输入；录音用于「从录音」和 `asr/`。
- 我们加的：每场的 A、C 两种参考总结、关键事实清单、易错点，是团队照转写自己写的（2026-11-24、11-25），属于 AliMeeting 的改编，**按 CC BY-SA 4.0 对待**。
- 改动：参考答案里不写转写中出现的真实学校、公司、品牌、平台名，以及城区、街道、楼宇、地铁线这类地名（换成泛称或不提；城市名保留）；转写里的人只有称呼（「王经理」「小刘」），照称呼写；没被叫过称呼的人写角色。转写本身不改。
- 录音（`asr/`）：远场阵列第 1 通道，转成 16 kHz 单声道 FLAC（`asr/build.py`），打包放 luoke-bench 的 Release `meeting-audio-v1`；`asr/sets/` 里每段的答案是官方人工转写按时间连起来，没改字。整理题 `tidy/sets/tidy.jsonl` 里 source 为 `alimeeting:…` 的 45 段，src 是人工转写的原样片段，ref、must、never 是我们写的，也按 CC BY-SA 4.0 对待。

## VCSum（`summary/sets/vcsum_test.jsonl`、`vcsum_swapped.jsonl`）

- 来源：VCSum（Wu et al., "VCSum: A Versatile Chinese Meeting Summarization Dataset", Findings of ACL 2023），https://github.com/hahahawu/VCSum ，提交 `8e51d72e4e6f3af4074fd5b260b6f6d2e75e86c7` 的 `vcsum_data/long_test.txt`（20,593 字节）、`long_train.txt`（148,347 字节）、`overall_context.txt`（10,598,249 字节）。
- 许可：VCSum 仓库是 MIT。会议原文是作者从公开视频（B 站）机器转写的，**原视频和讲话内容的版权归原作者**。这里放的是换过名的转写和人写总结（`vcsum_swapped.jsonl`），另有我们写的参考答案和关键事实。
- 用了什么：long_test 的 26 场，加 long_train 的 4 场单人讲课（`vcsum.py` 的 `EXTRA`），用转写和人写总结。转写当「从现成文字」的输入，人写总结当 A 格式参考（只算 ROUGE-L）。
- 我们加的：F 格式参考（总览 + 主要观点）、关键事实清单、易错点、notes（2026-11-24、11-25 写、复核）。
- 改动：转写和人写总结里的真实人名、公司、学校、媒体、机构、品牌、具体活动名都换成虚构的（换名表 1,219 条、复核补丁 44 处）。换好名的转写和人写总结放在 `summary/sets/vcsum_swapped.jsonl`，许可同 VCSum（MIT）；城市、省、国家名，政府机关和国际组织，通用概念，历史和著名人物泛泛举例不换；县区等地名转写里保留、参考答案不写。

## 自己写的（`summary/sets/own.jsonl`、`tidy/sets/tidy.jsonl` 里 source 为 own 的）

- 团队编写（2026-11-24、11-25）：12 场会议转写和参考答案、110 段整理题。人名、公司、产品都是虚构的；整理题里出现的 Zoom、Slack、Figma、Jira、GitHub 等是通用工具名。

## asr2

### AliMeeting 音质变体（`asr2/sets/variants.jsonl`，Release `meeting-audio2-v1` 的 `meeting-audio2-variants.tar`）

- 来源：同 `asr/`，AliMeeting 测试集（OpenSLR 119，`Test_Ali.tar.gz`）远场第 1 通道里的 6 场：R8002_M8002、R8004_M8005、R8008_M8014、R8008_M8015、R8009_M8021、R8009_M8022。
- 许可：CC BY-SA 4.0。署名：Yu et al., ICASSP 2022（M2MeT）。
- 改动：录音加了三种处理（`asr2/build2.py`，参数和种子写在脚本里）：Opus 16 kbps 编解码 + 回声 + 2% 丢帧；300–3400 Hz、8 kHz G.711 编解码；合成房间混响 + −10 dB + 粉红噪声。转出来的 FLAC 是 AliMeeting 录音的改编，按 CC BY-SA 4.0 分发。题表里的段和答案和 `asr/sets/alimeeting_test.jsonl` 同场的一样，没改字。

### AliMeeting 说话人参考（`asr2/rttm/*.rttm`）

- 来源：AliMeeting 测试集 20 场远场 TextGrid 的说话人层和时间。
- 改动：只取每个说话人有话的时段，同一人重叠的合并，写成 RTTM；不含文字。按 CC BY-SA 4.0 对待。

### ASCEND 中英夹杂句子（`asr2/sets/ascend_mixed.jsonl`，Release 的 `meeting-audio2-ascend.tar`，40 条）

- 来源：ASCEND（A Spontaneous Chinese-English Dataset for Code-switching in Multi-turn Conversation，香港科技大学 CAiRE），Hugging Face `CAiRE/ASCEND` 提交 `737e9800ae31be9932ba8464c80366559bd28424` 的 `main/test-00000-of-00001.parquet`（105,756,434 字节；和 `ime/voice` 同一个文件，2026-11-09 下载到 `~/.cache/luoke-bench/voice/raw/ascend/`）。
- 许可：CC BY-SA 4.0（https://creativecommons.org/licenses/by-sa/4.0/）。署名：Lovenia et al., "ASCEND: A Spontaneous Chinese-English Dataset for Code-switching in Multi-turn Conversation", LREC 2022。
- 用了什么：language 为 mixed、4–20 秒的句子里抽 40 条，不和 `ime/voice/sets/ascend.tsv` 的 50 条重；每条的 `source` 写着数据集里的编号。
- 改动：录音存成 16 kHz 单声道 FLAC（原本就是 16 kHz）；答案是数据集的转写原样。按 CC BY-SA 4.0 分发。
