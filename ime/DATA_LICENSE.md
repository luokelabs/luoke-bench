# 输入法题用到的公开数据

## Tatoeba（打字题）

- 用在：`typing/sets/sentences.tsv`（整句）、`typing/sets/fuzzy.tsv`（模糊音）、`typing/sets/typo.tsv`（打错）。
- 来源：Tatoeba（https://tatoeba.org），中文句子导出 `https://downloads.tatoeba.org/exports/per_language/cmn/cmn_sentences.tsv.bz2`，2026-11-09 下载。
- 许可：CC BY 2.0 FR（https://creativecommons.org/licenses/by/2.0/fr/）。
- 署名：句子作者是 Tatoeba 的各位贡献者。每题的「来源」一列写着 `tatoeba:句子编号`，原句和作者在 `https://tatoeba.org/sentences/show/<句子编号>`。
- 改动：去掉了句末标点；拼音是 pypinyin 生成、多音字人工核过的；模糊音题把拼音改成平舌、前鼻音；打错题在按键里改了一处。句子本身没改。
- 生成办法（下载地址、种子、过滤规则、人工改过的拼音和换掉的句子）都在 `typing/make_public.py`，可以重现。

## 语音题（`voice/`）

抽中的音频转成 16 kHz 单声道 PCM16，存成 `voice/audio/<部分>/<编号>.flac`（共 340 个，约 28 MB），每个来源按它自己的许可给出（见下面各节），只做评测、不商用。下载的原始数据包不进仓库（放在 `~/.cache/luoke-bench/voice/raw/`）。抽样办法、数据集的固定提交、种子都在 `voice/fetch.py`，可以重抽；题表里有每条 PCM 的 sha256 前 16 位，可以对。

### AISHELL-1 测试集（`voice/sets/aishell.tsv`，`voice/audio/aishell/`，150 条）

- 来源：AISHELL-1（北京希尔贝壳科技，OpenSLR 33，http://www.aishelltech.com/kysjcp）。答案用官方组织在 Hugging Face 上的 `AISHELL/AISHELL-1`（提交 bbe295d）里的 `aishell_transcript_v0.8.txt`；那个仓库只有训练集的音频，测试集音频取自 `TwinkStart/AISHELL-1`（提交 2a509ef）的测试集 parquet（7176 条，和官方转写逐条对上了）。2026-11-09 下载。
- 许可：Apache License 2.0。引用：Bu et al., "AISHELL-1: An Open-Source Mandarin Speech Corpus and A Speech Recognition Baseline", O-COCOSDA 2017。
- 改动：只重采样存成 FLAC（原本就是 16 kHz）；答案去掉了分词空格。`source` 列是官方句子编号。

### Common Voice 17.0 zh-CN 测试集（`voice/sets/cv.tsv`，`voice/audio/cv/`，100 条）

- 来源：Mozilla Common Voice 17.0，zh-CN 测试集；取自 Hugging Face 的镜像 `fsicoli/common_voice_17_0`（提交 8262c16，不用登录）。2026-11-09 下载。原本想用的 WenetSpeech 要填申请才能下，换成了这份。
- 许可：CC0 1.0（公有领域）。照 Common Voice 的要求：不尝试识别录音人的身份。
- 改动：48 kHz mp3 转成 16 kHz 单声道 FLAC；答案是原句。`source` 列是原文件名。

### ASCEND 测试集（`voice/sets/ascend.tsv`，`voice/audio/ascend/`，50 条）

- 来源：ASCEND: A Spontaneous Chinese-English Dataset for Code-switching in Multi-turn Conversation（香港科技大学 CAiRE），Hugging Face `CAiRE/ASCEND`（提交 737e980）。2026-11-09 下载。
- 许可：CC BY-SA 4.0（https://creativecommons.org/licenses/by-sa/4.0/）。署名：Lovenia et al., LREC 2022。这里抽出来的音频和答案是它的改编，照 BY-SA 同样按 CC BY-SA 4.0。
- 改动：只存成 FLAC（原本 16 kHz）；答案是数据集的转写原样。`source` 列是数据集里的编号。

### 自己写、自己合成的（`voice/sets/features.tsv`、`voice/sets/hotwords.txt`、`voice/sets/tidy.tsv`，`voice/audio/features/`）

- 句子、热词、整理题都是团队自己写的，人名、产品名、公司名都是虚构的。没有用任何人的真实录音、记忆或打字。
- 音频用开源的 Qwen3-TTS 1.7B CustomVoice 合成（Apache-2.0，Hugging Face `mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16`，提交 52f4770；内置声音 vivian），每句挑 Whisper 听着最准的一遍；静音和底噪用固定种子生成。录音和题一样按本仓库的许可发布。

## LCCC-base（带前文的聊天题、联想题）

- 用在：`typing/sets/context_chat.tsv`（150 道，150 个对话轮次）、`predict/sets/predict.tsv` 的「聊天续写」100 道和「句子后半」100 道（共 200 条，取自另外的对话，不和 context_chat 重合）。合计取了 350 条。
- 来源：LCCC（Large-scale Cleaned Chinese Conversation，清华 thu-coai，论文 https://arxiv.org/abs/2008.03946，仓库 https://github.com/thu-coai/CDial-GPT）。用的是 LCCC-base 测试集（10,000 段对话），文件 `lccc_base_test.jsonl.gz`，从 Hugging Face 的镜像 https://huggingface.co/datasets/silver/lccc 下载，2026-11-09。
- 许可：Hugging Face 数据卡写 MIT；原仓库 CDial-GPT 的 LICENSE 是 MIT License（Copyright (c) 2020 lemon234071）。仓库的免责声明要点：数据和模型为促进对话生成研究而发布；数据来自多个社交媒体来源，虽经严格清洗，不保证不当内容全部去掉；内容不代表作者观点。使用时引用论文（Wang et al., 2020, A Large-Scale Chinese Short-Text Conversation Dataset, NLPCC）。
- 改动：去掉词间空格；正确结果只取一轮里的第一句或第一小句并去掉标点；人工去掉粗口、人身攻击、私人昵称、繁体和 GB2312 以外的字；文字本身没改（原文的错别字照留，规范写法放「也算对」）。拼音由 pypinyin 生成，多音字经小鹤引擎核过，改动写在题的说明里。

## ASCEND（中英混输题）

- 用在：`typing/sets/mixed.tsv`（100 道：test 78 条、validation 22 条）。
- 来源：ASCEND（A Spontaneous Chinese-English Dataset for Code-switching in Multi-turn Conversation，香港科技大学 CAiRE，论文 https://arxiv.org/abs/2112.06223），https://huggingface.co/datasets/CAiRE/ASCEND ，只用了 `main/test`、`main/validation` 两个 parquet 里的转写文字（transcription 一列，language 为 mixed 的），没用录音。2026-11-09 下载。
- 许可：CC BY-SA 4.0（https://creativecommons.org/licenses/by-sa/4.0/）。要点：可以复制、改编，须署名、注明改动、给出许可链接；改编后的内容要用相同许可（相同方式共享）分发。所以 `mixed.tsv` 这份题本身按 CC BY-SA 4.0 对待。
- 署名：转写来自 ASCEND 的说话人和标注者（Lovenia et al., 2022, LREC）。每题的「来源」一列写着 `ASCEND:<split>/<id>`。
- 改动：删了「呃、嗯、诶、哦、um、uh」等语气词和多余空格，其余文字照原样；人工去掉 [UNK]、数字、口吃重复、人名和个人信息、太碎的半截话。

## 手写的题（不用公开数据）

- `typing/sets/cases.tsv`：前 85 道照搬 luoke-ime 的 `evals/typing/cases.tsv`（团队自己手写的题）；后 15 道照团队收到的问题反馈改写，句子全部自己写，不含任何人的原话或个人信息。
- `predict/sets/predict.tsv` 的「常用搭配」100 道：手写。
