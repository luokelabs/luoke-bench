# 螺壳扫描（luoke-scan）的 benchmark

考一件事：**模型的判断离 luoke-scan 的规则有多远**。给模型一台 Mac 的原始事实（系统命令的输出、进程表），让它说哪些该报、有多严重、怎么处置，再和规则对同一份事实给的结论比。

和 luoke-scan 自己仓库里的模型评测（`bench/evalsets`：解释一条结论、认一个文件夹、审一个技能）不是一回事：那些题里结论已经由规则给了，考的是模型把它说清楚；这里不给结论，考的是模型自己判。

全部只观察，不进发布评测。

## 有哪些题

| 题 | 文件 | 题数 | 考什么 | 对着哪些规则 |
|---|---|---|---|---|
| 防火墙和系统设置 | `sets/posture.json` | 80 | 13 条系统命令的原始输出，加开机多久、几个更新等着装、XProtect 特征库哪天更新的：哪些设置该报 | `posture`（19 种结论） |
| 进程情况 | `sets/process.json` | 100 份进程表，每份 30–80 行 | 哪些进程该报、是哪一种 | `process`（7 种）和 `exposure` 里说进程的两种（对外监听、命令行里的密码） |
| 文件病毒 | 之后 | | | `malware` |
| 文件扫描（单项判断、清单里挑、重复文件留哪份、能不能自动清） | 之后 | | | `space.*`、`cache.*`、`leftover.*`、`stale.*`、自动清理 |
| 文件重命名、文件归档 | 之后（luoke-scan 里没有这两样的规则，标准要先定） | | | |

每一组里的题分几类（题里的 `group`）：

- `single`：只埋一样该报的。每一种埋法都有。
- `multi`：埋两到四样。
- `near`：一样该报的都没有，只有看着像的：正好在门槛上的（锁屏延迟正好 300 秒、开机 29 天多、19 个进程差一个到 20）、写法不一样的（旧系统的 `=> true`）、规则不看的（别的账户的进程、规则不认的服务）。
- `mixed`（设置）、`single` 里带的 `near`（进程）：该报的和看着像的放在一起。
- `clean`（设置）：什么都没有。

题里的 `planted`、`near` 记着这道题埋了什么；`boundary` 标出「规则这么判、人未必这么判」的题（FileVault 正在解密规则不报、别的账户的进程规则不看这类），留给人工定答案用。

## 两种考法

同一批题，提示词不同（`prompts.py`）：

- `--mode bare`：只说任务和有哪几种结论，不给标准。看模型凭自己对 macOS 的了解判出来的，离规则多远。
- `--mode rules`：把规则的标准也写进提示词，门槛和例外都照规则写。看模型能不能照着标准判。

## 两个分数

1. **和规则的一致**（现在有的）：规则的结论是答案。
   - 一条结论算报对：种类对，而且指对了对象（进程题要说出相关进程之一的进程号；设置题种类对就算）。同一条报两次算一次。
   - 查全、查准、F2（漏报比误报罚得重：查全的权重是查准的 4 倍），整套合起来算一次，另有逐题的平均。
   - 规则判成 high 的漏了几条，单列（`high_missed`）。
   - 报对的那些里：严重程度对得上 1 分、差一级 0.5 分、差两级 0 分；处置（`verdict`）对不对。
   - 一样该报的都没有的题里，有几道模型报了东西（`nothing_to_report_false_alarm`）。
   - 模型的答复读不成 JSON 的，算什么都没报，另计 `failed`。
2. **人工定答案的边界题上，规则和模型各对多少**（脚本有了，答案还没有）：给题加一个 `human`（和 `answer` 一样的写法，人定的答案）以后，结果里多出 `by_hand`：模型对着人定的答案算一遍，规则的结论也对着它算一遍。先从标了 `boundary` 的题定起。人定的答案逐条核过才进。

## 题是怎么来的

答案不是手写的，是规则跑出来的：

1. `make_sets.py` 按种子造一台合成的 Mac：一个目录（假的家目录、临时目录）加一份 `fakes.json`（进程、系统命令的答复这些本机状态），就是 luoke-scan 的 `--fixture` 模式读的那种。
2. 用指定提交的 luoke-scan 查它，时钟停在 2026-10-20 12:00（UTC）：`luoke-scan scan --fixture <目录> --clock … --json`，每道题一个新目录。规则报的结论（规则号、严重程度、处置）记成 `answer`。
3. 同一份事实写成给模型看的文字（`facts`），不带规则说了什么。合成机器的路径换成它代表的路径（`/Users/<虚构的人>`、`/opt/homebrew`…）。
4. 每样埋进去的东西记着它本该让规则报什么；规则报的和这个不一样的题记在题集的 `surprises` 里（现在是空的）。

```bash
python3 scan/make_sets.py --scan <luoke-scan 的检出，或编好的 luoke-scan> [--scan-commit <提交>] --seed 1 --out scan/sets/
```

- 只能在 macOS 上出题：规则要看真的文件系统（进程的程序还在不在盘上），「本用户的进程」按跑脚本的这个用户算。`--scan` 给检出时要有 Go（脚本自己编）；给编好的程序时用 `--scan-commit` 说它是哪个提交。
- 同一个种子、同一个 luoke-scan、同一版 macOS，出来的题一字不差。进程表里本用户的系统进程只用出题那台机器上有的程序（`made_on` 记着系统版本），换了系统版本可能差几行。
- **规则改了就重出**：题集里记着 luoke-scan 的提交（`scan.commit`）和种子。重出以后 `set_sha256` 变，新旧分数不能直接比。`prompts.py` 里 `rules` 模式的那段标准是照同一个提交的规则写的，重出时一起核一遍。
- 现在的题：luoke-scan `b1dc338`（0.3.46，规则 0.1.0），种子 1。

写题的规矩照仓库的 README：人、应用、主机都是虚构的，主机名用 `.example`。例外：进程表里通用工具的程序名（node、postgres、tmux、mysql、curl…）和系统自带的程序是真的，有的规则就是按名字认的。命令行里的密码、令牌是随机串，不是任何真的服务的。

## 怎么跑

```bash
python3 scan/run_judge.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b --set posture --mode bare
python3 scan/run_judge.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b --set process --mode rules
python3 -m unittest discover -s scan/tests
```

- 一道题一个请求：`/v1/chat/completions`，`response_format` 带 JSON Schema，`temperature` 0。模型答 `{"findings": [{"target", "kind", "severity", "verdict"}]}`，没有该报的给空数组。
- `--schema-in-prompt`：把 JSON Schema 的文字也写进系统提示词，用法和 `mail/run_triage.py` 的一样（见 `mail/README.md`）。
- `--think off|on|low|medium|high|xhigh`：思考的档位（`mail/thinking.py`）。off、on 发 `chat_template_kwargs.enable_thinking`；low 到 xhigh 另发 `reasoning_effort`（请求顶层和 `chat_template_kwargs` 里各一份）。不给就什么都不发，按模板默认。`--no-thinking` 等于 `--think off`。
- `--think-budget N`：思考最多 N 个 token，发 `thinking_budget`（同样两处各一份）。引擎认哪个字段各家不同，结果里记下实际发了什么。
- `--no-response-format`：请求里不带 `response_format`。有的引擎带 `response_format` 时直接从 JSON 开始出字，只有先思考才答得出的模型（Inkling 2 Mini）这时会交白卷；用这个选项让它先想，输出上限要跟着放宽（`--max-tokens`）。结果里记 `response_format=off`。
- `--limit N` 只跑前 N 道（分数只算这 N 道）；`--note key=value` 记进结果。
- 结果在 `results/<题>/<考法>/<label>.json`，同名的已经在时停下，要覆盖加 `--overwrite`。

## 结果里记了什么

- `set_sha256`：这次问的题的哈希。题重出过，哈希就变。
- `run.app`：给出答案的 luoke-scan 的提交、版本和出题的种子（从题集里读的）。
- `run.bench`：这个仓库的提交，有没有没提交的改动。
- `run.engine`：直接问引擎问出来的（`Server` 头、它列出的模型、有 `/v1/status` 的再记版本）。
- `run.notes`：`--note` 给的，以及 `schema_in_prompt=yes`、`thinking=<档位>`、`response_format=off`。
- `run.thinking`：思考的档位、上限和实际发的字段（`sent`）。
- `thinking`：这一轮有几条请求、几条报了思考 token、几条真的思考了（比例）、思考 token 的中位。开着思考（或没指定、按模板默认）却一条都没思考，`warning` 写明，跑的时候也打到 stderr：带 `response_format` 时引擎没给这个模型配思考的语法，思考会被整段丢掉，分数照常出。关了思考却有请求思考了，也给 `warning`。
- `score`：整套的分数；`groups`：按 `single`、`multi`、`near`… 分开的；`score.kinds`：每一种结论该报几条、漏了几条、误报几条。
- `results`：每道题模型报了什么（`reported`）、判成什么（`verdict`）、用时和 token 数，思考 token 是 `reasoning_tokens`（引擎没报时是 null）。
- 比两次结果先看 `set_sha256`、`mode`、`run.notes`、`run.thinking` 是不是一样，再看 `thinking` 里真的思考了没有。

## 文件

```
make_sets.py      出题：造合成的 Mac、跑 luoke-scan、记答案
fakemac.py        合成的 Mac（目录和 fakes.json）
sets_posture.py   设置这一组：埋什么、怎么写成命令的输出
sets_process.py   进程这一组：进程表怎么搭、埋什么
prompts.py        两种考法的提示词、输出的 JSON Schema
judge.py          打分
run_judge.py      跑一个模型
sets/             题
results/          每次的分数
tests/            打分和题集的检查
```
