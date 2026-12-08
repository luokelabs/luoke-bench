# 螺壳输入法（luoke-ime）的 benchmark

我们自己的独立评测，不依赖 luoke-ime 仓库里的评测和题。只观察，不进发版。数据都在仓库里（语音音频约 28 MB），clone 下来就能跑。许可和出处见 `DATA_LICENSE.md`。

## 题：四个大类，分开报分，不合成总分

| 大类 | 分类 | 题数 | 考什么 | 题文件 |
|---|---|---|---|---|
| **打字**（940） | 公开整句 | 450 | 一整句拼音打出来，首选对不对；按句长 4–8、9–14、15–22、23–30 字分四档 | `typing/sets/sentences.tsv`（Tatoeba） |
| | 带前文的聊天 | 150 | 有上一轮聊天时按语境选字 | `typing/sets/context_chat.tsv`（LCCC） |
| | 真实踩坑 | 100 | 试用和 issue 里出过的误选、改错、同音、模糊音、自然码、混输 | `typing/sets/cases.tsv` |
| | 中英混输 | 100 | 拼音和英文连着打（功能还没做，分数低是预期的） | `typing/sets/mixed.tsv`（ASCEND 文字） |
| | 打错 | 80 | 漏打、按到旁边的键、两键打反 | `typing/sets/typo.tsv`（Tatoeba） |
| | 模糊音 | 60 | 平翘舌、前后鼻音打错，开模糊音能不能出对 | `typing/sets/fuzzy.tsv`（Tatoeba） |
| **联想**（300） | 聊天续写 / 句子后半 / 常用搭配 | 100 / 100 / 100 | 给不给联想、给得对不对 | `predict/sets/predict.tsv`（LCCC、手写） |
| **语音转写**（340） | 真人朗读普通话 | 150 | 字准确率 | `voice/sets/aishell.tsv`（AISHELL-1） |
| | 真人、众包录音 | 100 | 字准确率 | `voice/sets/cv.tsv`（Common Voice） |
| | 中英混说 | 50 | 英文不被翻成中文 | `voice/sets/ascend.tsv`（ASCEND） |
| | 热词、上下文、静音、短词 | 40（跑 64 次） | 热词用上；热词表和光标前的字不被吐出；不说话不出字 | `voice/sets/features.tsv` |
| **语音整理**（60） | 停顿逗号、语气词、改口、数字、英文后数字、英文空格、拼回词、口述标点、不该改、像指令 | 60 | 整理后的文字 | `voice/sets/tidy.tsv` |

共 1,640 道。打字的「all」题小鹤、全拼、自然码各打一遍，分数按方案、按选项（off 不开模型、full、small）分开报。

## 怎么跑

被测的 luoke-ime 用 `LUOKE_IME` 指定，默认是本仓库旁边的 `../luoke-ime`；引擎要先编好。语音要一个运行着的螺壳主控。

```bash
python3 ime/typing/run_typing.py --check                                  # 只核题
python3 ime/typing/run_typing.py --label <名字> [--schemes xiaohe] [--combos off,full]
python3 ime/predict/run_predict.py --label <名字> [--hub <主控 socket>]
python3 ime/voice/run_voice.py --selftest                                 # 打分自检，不连主控
python3 ime/voice/run_voice.py --hub <主控 socket> --label <名字>
```

结果分别在 `typing/results/`、`predict/results/`、`voice/results/` 下，按 label 存。

## 题怎么定的（核对记录）

- 公开整句：多音字逐条核过，改拼音 26 道、换掉 9 道（`typing/make_public.py` 的 OVERRIDES、DROP）；他、她、它写进「也算对」。
- 模糊音：模糊以后本来就同音、句子也通的（橙汁 / 橙子、半数 / 半熟），另一种也算对；的、地、得不放宽。
- 语音整理：60 道答案 11-09 逐条人工核过；口述标点（说「逗号」「句号」）现在的整理提示词还没写，这 6 道先只观察。
- 语音的「真人、众包录音」也是照稿念的，口语程度有限；真口语以后可以换 WenetSpeech 的会议录音测试集（要申请）。

## 语音整理要等多久（换底座模型时量）

整理题看答得对不对；换底座模型（或者换它的量化）以后响应有没有变慢，用 `voice/run_tidy_latency.py` 量。它不经主控，直接对着一个引擎：

```bash
LUOKE_API_KEY=<引擎的密钥> python3 ime/voice/run_tidy_latency.py --base-url http://127.0.0.1:<端口>/v1 --model <模型> --label <名字> --ime <luoke-ime 的 checkout>
```

- **请求和输入法发的一样**：luoke-ime 的整理提示词和 5 轮示例、`<<< >>>` 包着的原文、JSON Schema、流式、`temperature` 0、不思考。要看开思考慢多少，`--think on|low|medium|high|xhigh`、`--think-budget N`（`mail/thinking.py`），只改整理的请求，占着引擎的那条别的任务照旧不思考。每条记思考 token（`reasoning_tokens`），结果的 `thinking` 是档位、实际发的字段和汇总。
- **原文是脚本里写死的 9 段**（编的口述，带语气词和改口）：短（一句回复）、中（一条消息）、长（口述一段话）各 3 段。不是整理题，不看对错，只看答复是不是合格的 JSON。
- **四种情形**，每种每段 3 遍：

| 情形 | 是什么 | 看什么 |
|---|---|---|
| `warm` | 模型装着、刚做过一次整理、引擎上没有别的请求 | 平时连着说话时等多久 |
| `after-other` | 每次整理之前先让引擎做完一条别的任务（另一个系统提示） | 整理的前缀还接不接得上缓存 |
| `busy` | 一条别的任务正在出字时整理到了 | 要不要等它，慢多少 |
| `cold` | 模型卸掉、重新装上以后的第一次整理 | 装模型加上从头读提示要多久 |

- **记什么**：从发出到最后一个字（整句）、到第一个字（首字）、出了几个 token、提示词里几个 token 是从前缀缓存接上的。输入法拿到完整的 JSON 才上屏，主要看整句；首字用来分清慢在读提示还是慢在出字。
- **怎么比**：候选和现在的底座在同一台机器上、同一轮里各跑一遍，比每种情形、每种长度的整句 p50；p90 只记（9 个样本上不稳）。只在同一轮的两份结果之间比。
- **在哪台机器上量**：这一档内存最小的真机（9B 是 16 GB 的）。读提示在小内存的机器上慢得多，大机器上的数只说明脚本通了。
