# 输入法语音 benchmark

螺壳输入法的语音（luoke-ime，ADR 0016）：经主控的 `luoke-ime.transcribe` 转写、`luoke-ime.tidy` 整理。400 条：

| 部分 | 题表 | 条数 | 来源 |
|---|---|---|---|
| 真人朗读普通话 | `sets/aishell.tsv` | 150 | AISHELL-1 测试集，20 个说话人分层抽 |
| 真人、众包录音 | `sets/cv.tsv` | 100 | Common Voice 17.0 zh-CN 测试集，100 个说话人各一条 |
| 中英混说（即兴对话） | `sets/ascend.tsv` | 50 | ASCEND 测试集 |
| 新功能：热词、上下文、静音、短词 | `sets/features.tsv`、`sets/hotwords.txt` | 40（跑 64 次） | 自己写、开源 TTS（Qwen3-TTS）合成 |
| 整理 | `sets/tidy.tsv` | 60 | 自己写（纯文字） |

音频都在 `audio/<部分>/<编号>.flac`（16 kHz 单声道，约 28 MB），直接能跑。许可见 `../DATA_LICENSE.md`。

```
python3 ime/voice/run_voice.py --selftest                                   # 打分自检，不连主控
python3 ime/voice/run_voice.py --hub <主控 socket> --label <名字> --ime-ref origin/main [--limit 5]
python3 -I ime/voice/fetch.py --parts aishell,cv,ascend,features             # 重抽、重合成（一般不用）
```

- 要 ffmpeg 或 afconvert（macOS 自带）把 FLAC 转回 PCM16；`--ime` 指向 luoke-ime（默认 `../luoke-ime`），读整理提示词、示例和配件版本。
- 送法、热词和上下文的传法、判分规则写在 `run_voice.py` 开头；结果在 `results/<label>/`（`summary.json`、`items.jsonl`）。
- `fetch.py` 要的磁盘（仓库外，`~/.cache/luoke-bench/voice/`）约 1.8 GB；读 parquet 要 pyarrow。
