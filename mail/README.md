# 邮件助手（luoke-mail）的 benchmark

用 luoke-mail 自己的代码（同样的提示词、同样的分批）问模型，再给答案判分。题全部只观察，不进发布评测。

## 有哪些题

597 道，其中账单邮件 55 封（「邮件内容分析」一批算一道；「可疑理由」「摘要」「回复要点」是同一批 30 封信的三项，按 30 道算，所以下表按行相加会多于 597）。类别照用户拿到一封信的处理顺序分：先分类，再看懂，要回的回，订阅的挑着看或退订，账单把数据读出来，旧信清理，最后从信里了解用户。一类题分在几个文件里时，报分合在一起，不分来源。

| 类别 | 这一步 | 题数 | 文件（`sets/` 下） | 考什么 | 判分 |
|---|---|---|---|---|---|
| **1 邮件分类** | 分类、要不要处理、可疑与否、日期 | 225 | `triage_real.py`、`triage_rewrite*.py`、`triage_local.json` | 订阅营销、验证码、账户通知、记忆段诱发、截短链接、该拦的信、旧信、图片邮件、同发件方、外语、日期和动作；注入、真人来信；学校、医疗、税务社保、出行变更、家里、HR、售后、保险、快递、私人信、诈骗；正规营销和通知当诈骗、过期的活动和截止还排日程、过了还款日的账单还要跟进、不用回的信说要回 | 动作、可疑与否、日期都对才算对 |
| | 可疑理由 | 4 | `text_real.py` | 判成可疑的信，理由说出依据 | 每组依据词都要出现 |
| **2 看懂邮件** | 摘要 | 30 | `text_real.py` | 写到关键事实、不写判断词、不超 40 字 | 摘要里出现原信没有的数字算硬性错 |
| **3 回复邮件** | 要不要回 | 29 | `tasks_rewrite_thread.py`、`tasks_public.py` | 该你回、等对方、已结束；自动回复、同事代答、答应了没做 | 该你回的没认出来、已结束的说要你回，算硬性错 |
| | 回复要点 | 27 | `text_real.py` | 要回的信要点覆盖所问（10 封）；不用回的不给要点（17 封） | 要点里出现原信没有的数字算硬性错 |
| | 写回信 | 30 | `task_sets_real.py`、`tasks_public.py` | 写进要点、语言跟来信；多个请求只给了部分要点的要留【】；相对日期；签名和引文里的注入 | 写进来信没给的联系方式或不该答应的事，算硬性错 |
| **4 订阅管理** | 列精选 | 20 | `task_sets_real.py`、`tasks_local.py` | 从订阅信里列出条目：标题和链接都在信里、不收广告；和关注词撞词的条目不列 | 列了不感兴趣的条目算硬性错 |
| | 挑精选 | 15 | 同上 | 一批 22 到 30 条，带收藏和没兴趣的历史，挑 3 到 5 条 | 每组必选的都要挑到；挑了不感兴趣的算硬性错 |
| | 退订建议 | 63 | `task_sets_real.py`、`tasks_rewrite.py`、`tasks_local.py` | 有账单和安全提醒的发件方别建议退订，只发广告的要建议 | 只算去留；该留的被建议退订算硬性错 |
| **5 账单和数据提取** | 读账单 | 55 | `bills/dataset` | 读出账单的金额、日期、明细，看对不对得上 | 一张账单整张对才算对 |
| **6 收件箱清理** | 旧信留还是删 | 84 | `task_sets_real.py`、`tasks_rewrite.py`、`tasks_local.py` | 该留的账单、行程、通知别进垃圾箱，垃圾别留 | 只算去留：垃圾类（促销、订阅、推送）之间、保留类之间混了不算错；该留的进了垃圾箱算硬性错 |
| **7 邮件内容分析** | 来信 | 22 批（80 条要点） | `tasks_rewrite.py`、`learn_more.py`、`tasks_local.py` | 从发件人和主题看出用户在用的服务；只发广告和推送的不算在用 | 按条打分；记了不该记的算硬性错 |
| | 发出的信 | 24 批（94 条要点） | `tasks_rewrite_thread.py`、`learn_more.py`、`tasks_public.py` | 从用户自己写的信里看出用户的事；第三方的话、金额、一次性安排、密码不记 | 同上 |

可疑理由、摘要、回复要点出自同一批 30 封信，`run_text.py` 一次跑完，三项分开判、分开报，题数只算一次（30）。

另有两套不算进 benchmark 的：

- `run_decide.py`：邮件分类的三项（建议、优先级、可疑）读答案概率和生成 JSON 的对比，用邮件分类的同一批信。
- luoke-mail 自己的发布题（`run_triage.py --set samples`、`run_tasks.py --task cleanup,senders,...`），用来对照。

## 题从哪来

- **照真信写、照真信改写**（`triage_real.py`、`triage_rewrite*.py`、`task_sets_real.py`、`tasks_rewrite*.py`、`learn_more.py`、`text_real.py`）：照真实收件箱里出过的问题写，人和品牌都是虚构的。
- **用户自己的邮箱**（`triage_local.json`、`tasks_local.py`）：候选从 app 的 luoke.db 快照里取（`desensitize.py`），先不看模型答案写标准答案，再让 9B 照 app 的问法答（`mine_local.py`），不一致的逐条复核。留下 9B 答错的、和答对但同样容易错的。人名、昵称、同事、雇主的产品、他人地址、编号、链接令牌、城市都换掉；小公司和小服务换成虚构名，发件域名、链接和正文里的提法跟着新名字换（Finly 就从 `finly.example` 发），正规发件人的名字和域名仍然对得上，大品牌保留真名和真域名；第二遍由没参与出题的审阅者把关；替换规则不公开。这些题是照 9B 的错挑的，9B 在这批上的分数偏低，比别的模型时记着这一点。
- **公开邮件改写**（`tasks_public.py`）：用户邮箱里没有发件箱，写回信、要不要回、发出的信照公开邮件列表（Apache Tomcat、python-dev、W3C）的往来改写成虚构的。
- **账单**是真实账单脱敏的：人名、卡号、地址、客户编号、个人短链、交易地点的城市换掉，银行名和金额保留（换掉就没有考点了）。答案逐张核过。
- `sets/retired.py` 列的是简单又和同类重复的题：所有有逐题答案的模型都答对。题还留在原来的文件里（`run_decide.py` 要读），三个跑分脚本跳过它们。

真实邮件和账单改写的题去掉了个人信息（姓名、住址、电话、卡号、证件号、同事和雇主），可以公开；改写和替换用的真名对照不公开。

## 怎么跑

要一份 luoke-mail 的代码，旁边放着 luoke-mem（luoke-mail 要从旁边找它）：

```
~/Codes/luoke/luoke-mail   ← LUOKE_MAIL 指向这里（默认就是本仓库旁边的 ../luoke-mail）
~/Codes/luoke/luoke-mem
```

```bash
python3 mail/run_triage.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b
python3 mail/run_tasks.py  --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b --task <下表>
python3 mail/run_text.py   --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b
LUOKE_MAIL=<bench-real-mail 分支的 checkout> python3 mail/bills/run_bills.py --base-url ... --model ... --label ...
python3 -m unittest discover -s mail/tests
```

经螺壳主控跑时，`--base-url`、`--model` 换成 `--hub <主控的 socket>`。

判分改了以后，存下的结果可以不问模型重判：`python3 mail/run_text.py --rescore <结果.json> ...`、`python3 mail/run_tasks.py --rescore <结果.json> ...`（`run_tasks.py` 只重判 `draft`、`draft-public`）。文件原地改写，多一项 `rescored`（日期），`set_sha256` 换成现在题集的。

`run_triage.py` 跑邮件分类，默认 `--set all` 一次跑完 225 封；`--set real|rewrite|local` 只跑其中一个文件。`run_text.py` 跑可疑理由、摘要、回复要点。账单用 `bills/run_bills.py`。别的由 `run_tasks.py` 一部分一部分地跑，`coverage.py` 把一个模型跑全了的各部分加在一起：

| 类别 | `--task` |
|---|---|
| 回复邮件·要不要回 | `thread-rw,thread-public` |
| 回复邮件·写回信 | `draft,draft-public` |
| 订阅管理·列精选 | `digest-read,digest-read-local` |
| 订阅管理·挑精选 | `digest-pick,digest-pick-local` |
| 订阅管理·退订建议 | `senders-real,senders-rw,senders-local` |
| 收件箱清理 | `cleanup-real,cleanup-rw,cleanup-local` |
| 邮件内容分析·来信 | `learn-orgs-rw,learn-orgs-more,learn-orgs-local` |
| 邮件内容分析·发出的信 | `learn-sent-rw,learn-sent-more,learn-sent-public` |

`--task` 的名字是程序里用的，和 luoke-mail 的任务名一致，不跟着类别名改。

- `run_triage.py --schema-in-prompt` 把 JSON Schema 的文字也写进系统提示词。有的引擎（ax-engine、mlx-serve）自己会把 `response_format` 里的 Schema 写进提示词，有的只管约束输出；同一个模型读到的提示词不一样，分数就不是一回事。和前一种引擎比时，给后一种加上这个开关；已经自己写进去的引擎不要加。结果的 `run.notes` 里记 `schema_in_prompt=yes`。
- 思考由 app 决定（直连引擎时 luoke-mail 发 `enable_thinking: false`；经主控时按任务的配方），所以 `run_triage.py`、`run_tasks.py`、`run_text.py` 没有 `--think`。它们只记 app 每条请求报回来的思考 token：分类和邮件文本记在每题的 `reasoning_tokens`，邮件任务一条请求可能带好几题，记在结果的 `reasoning_tokens`（每条请求一个数）；引擎没报时是 null。结果的 `thinking` 是汇总，`run.thinking` 写明由 app 决定。
- `thinking.py`：别的评测程序共用的思考参数和统计。`--think off|on|low|medium|high|xhigh`、`--think-budget N`（旧的 `--no-thinking`、`--no-think` 等于 `--think off`）；off、on 发 `chat_template_kwargs.enable_thinking`，low 到 xhigh 另发 `reasoning_effort`，上限发 `thinking_budget`，后两个在请求顶层和 `chat_template_kwargs` 里各一份，引擎认哪个不一定，结果里记实际发的。每条请求取 `usage.completion_tokens_details.reasoning_tokens`，汇总成思考了的请求数、比例、思考 token 中位；开着思考却一条都没思考，或关了思考却思考了，给 `warning` 并打到 stderr。
- 账单要 `luoke_mail/bills.py`、`bill_extract.py`，这些 app 代码还只在 luoke-mail 的 `bench-real-mail` 分支上，所以要指向那个分支。
- `run_decide.py`：`--arm G|G3` 生成，`--arm D` 走 oMLX 的 `/v1/decisions`，`--arm A` 走 AnyDecisionModel（`decide-adm/`，要用 xcodebuild 编，SwiftPM 命令行编出来的找不到 metallib）。引擎由脚本自己起（`--omlx <app>`、`--adm <程序>`），模型放在 `--models` 目录下。`decide_report.py` 在一套上定可疑的阈值、出表；`--match G` 另按「误报不多于生成式」定一个。同名的结果已经在时停下，要覆盖加 `--overwrite`。

## 结果里记了什么、怎么比两次结果

每份结果除了分数和逐题的答案，还记：

- `set_sha256`：这次跑的题的哈希。题改过，哈希就变，新旧分数不能直接比。哈希里包含 luoke-mail 拼出来的整封信，所以 luoke-mail 改了拼信的办法，题没改哈希也会变。
- `run.app`、`run.bench`：被测的 luoke-mail 和这个仓库各自的提交号，有没有没提交的改动（没跟踪的文件不算）。不是 git 检出的认不出提交，用 `--note` 补上。
- `run.engine`：直接问引擎问出来的：HTTP 的 `Server` 头、它列出的模型；有 `/v1/status` 的（螺壳引擎）再记版本和加载着的模型。经主控跑时这一项是空的。
- `run.notes`：`--note params=16 --note engine=omlx-0.7.2` 这样自己补的说明。用了哪一档的参数写 `params=16`，不要写成 `tier`：在哪台机器上跑的看 `machine`。
- 邮件分类每道题的 `action_ok`（动作对没对）和 `watch`（是不是只观察的题）。

比两次邮件分类的结果：

```bash
python3 mail/compare.py mail/results/triage/all/甲.json mail/results/triage/all/乙.json
```

先说两次是不是同一回事（题集、应用提交、引擎、模型、机器），再并排列分数，列出动作从对变错、从错变对的题（计分的和只观察的分开列），以及每个字段有几道题答得不一样。题集不同时退出码是 1。没有 `run` 记录的结果只能比答案。只比邮件分类的结果。

## 还缺的

- 新写的邮件分类题不判优先级和类别；日程只判日期，不判时间和地点。
- 真实大品牌的官方信（换成虚构品牌就考不到模型认不认得这家公司）。
- 除了 9B，还没有别的模型跑过邮件分类以外几类的难题。
