# luoke-bench

[English](README.md) | 中文

螺壳（Luoke）各应用的 benchmark：题、标准答案和判分脚本。螺壳是一组在 Mac 上用本地模型的应用（邮件、输入法、搜索、扫描、文件管理、会议、看图、看屏幕）；这里的题照这些应用真实的问法出，用来比较本地模型和引擎。

这个仓库由我们的开发库导出，只放题、答案和脚本，不放跑出来的结果。

[官网](https://luoke.ai) · [分数](https://luoke.ai/bench) · [GitHub](https://github.com/luokelabs/luoke-bench) · [问题反馈](https://github.com/luokelabs/luoke-bench/issues)

## 一览

| 块 | 题 | 考什么 |
|---|---|---|
| 邮件 | 597（含账单邮件 55 封） | 分类、摘要、回复、读账单 |
| 输入法 | 1,640 | 打字、联想、语音转写、语音整理 |
| 文件搜索 | 1,699 | 按意思在文字、图片、文档里找文件 |
| 扫描 | 180 | 判断防火墙、系统设置和进程 |
| 文件管理 | 336 | 起名、归档 |
| 会议 | 总结 70 场 · 整理 155 段 · 问答 167 · 转写 2,209 段 | 长录音变成能用的笔记 |
| 看图、看视频 | 816 | 看照片、读图上的字、看短视频 |
| 看网页和屏幕 | 694，另有换样子 526 | 看网页、日程待办、不被网页带偏 |

## 目录

```
mail/      邮件助手：597 道（含账单邮件 55 封）
ime/       输入法：打字 940、联想 300、语音转写 340、语音整理 60
search/    文件搜索：公开集 1,189、自建 510；语料放在 Release search-corpus-v1，用 search/get_corpus.py 下载
scan/      扫描：模型的判断离规则多远。防火墙和系统设置 80、进程情况 100 份
files/     文件管理：给文件起名、把文件归到该去的文件夹。重命名 240、归档 96，各分三档难度
meeting/   会议：会议转写、会议总结 70 场（会议 40、论坛圆桌 30）、口语整理 155 段、会后问答 167；录音放 Release meeting-audio-v1、meeting-audio2-v1
vision/    看图、看视频：看照片、读图上的字、看短视频，共 816 道；图片和视频放 Release vision-data-v1
screen/    看网页和屏幕：看懂网页、记日程待办、记账号偏好、不被网页带偏，共 694 道，另有换样子 526；截图放 Release screen-data-v1
stats/     两份结果怎么比：逐题的配对检验、区间、对门槛过没过
```

每块的 README 写了题怎么出、怎么判、怎么跑。跑的时候指向被测应用的代码（比如邮件用 `LUOKE_MAIL=../luoke-mail`），或者直接连一个 OpenAI 兼容接口。

## 怎么跑

1. 图片、视频、录音、搜索语料在本仓库的 GitHub Release 里，用各块的下载脚本取（`vision/get_data.py`、`meeting/get_audio.py`、`search/get_corpus.py` 等），下载后按仓库里记的 sha256 校验。
2. 每个跑分脚本都有 `--selftest`：不连模型，检查题和判分。
3. 结果写在各块的 `results/` 下（不进仓库）。

## 题和数据

- **题里的人、品牌、号码、链接都是虚构的**，域名用 `.example`；地名、车站可以是真实的。
- **照真实邮件、账单改写的题**去掉了个人信息（姓名、住址、电话、卡号、证件号、同事和雇主），账单保留了银行名和金额。
- **公开数据集**的出处和许可写在各块的 `DATA_LICENSE.md`。其中有的只许研究、非商业使用，用这些题时请照原数据集的条款。

## 署名和许可

- 本仓库按 **Apache-2.0** 发布（见 `LICENSE`）：我们自己写的题、答案、脚本，和自己做的页面、图、录音。
- 用到的公开数据集，每块的 `DATA_LICENSE.md` 写了出处、版本、许可和改了什么；照片、视频逐个的作者和原图地址在各自的 `attribution.json`、`pope_attribution.json`、题里的 `source`。
- 例外：下面这些部分来自 CC BY-SA 的数据集，仍按 **CC BY-SA 4.0** 给出，再分发要署名、同样按 SA：会议录音和转写（AliMeeting、ASCEND），搜索语料里标了 SA 的块（`xm3600-zh`、`mvision-zh`、`miracl-*`），POPE 里 CC BY-SA 2.0 的 COCO 图。
- `meeting/` 的论坛圆桌转写来自 VCSum（MIT），真实人名都换成了虚构的；原视频和讲话内容的版权归原作者。
- Release 里的图片、视频、录音、语料都可以再分发；版权归各自的作者。

## 引用

```bibtex
@misc{luokebench2026,
  title  = {luoke-bench: Benchmarks for local models in everyday Mac apps},
  author = {{Luoke Labs}},
  year   = {2026},
  url    = {https://github.com/luokelabs/luoke-bench}
}
```
