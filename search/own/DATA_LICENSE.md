# search/own 的数据来源和许可

**没有用任何外部数据集。** 没有用 DuReader-vis 或别的公开数据，也没有用任何人的真实文件、照片、邮件、聊天记录。所有文字（合同、说明书、聊天、录音稿……）都是为这套题写的，人名、公司、品牌、门牌、电话、单号都是编的；网址用 `.example`。

生成时用到、会进到语料里的别人的东西：

| 东西 | 在哪 | 说明 |
|---|---|---|
| macOS 系统字体：华文黑体（STHeiti）、宋体（Songti）、冬青黑体（Hiragino Sans GB）、Menlo | PDF 里嵌入的字形子集；截图、扫描件、照片、视频画面上的字 | Apple 随系统提供的字体，按 macOS 的许可使用 |
| macOS `say` 的合成声音（Tingting、Eddy、Flo、Reed、Sandy、Shelley、Grandma、Grandpa、Rocko、Samantha） | 全部录音和视频的音轨 | Apple 随系统提供；luoke-search 仓库因为类似原因不把系统示例图片和声音放进 git（它的 `evals/README.md`），这里同样**不进 git**，只在 release 附件里给团队内部评测用，不对外公开、不商用 |

所以：

- `make_corpus.py` 和 `sets/*.json` 是我们写的，随 luoke-bench 仓库发布。
- 生成的语料（`own.tar.gz`）只给团队里跑评测的人，用于非商业的评测；不要放到公开仓库或公开的 release。需要对外时，在一台 Mac 上用 `make_corpus.py` 自己生成。
- Python 包（Pillow、reportlab、python-docx、openpyxl、python-pptx、numpy）和 ffmpeg 只用来生成，不进语料。
