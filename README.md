# luoke-bench

English | [中文](README.zh.md)

Benchmarks for the Luoke apps: questions, reference answers and scoring scripts. Luoke is a set of Mac apps that run local models (mail, input method, search, system scan, file management, meetings, photos and screens). The questions follow how people actually use these apps, and are meant for comparing local models and inference engines.

This repository is exported from our development repository. It holds the questions, answers and scripts only; run results are not included.

[Website](https://luoke.ai) · [Scores](https://luoke.ai/bench) · [GitHub](https://github.com/luokelabs/luoke-bench) · [Issues](https://github.com/luokelabs/luoke-bench/issues)

## At a glance

| Area | Questions | What it tests |
|---|---|---|
| Mail | 597 (55 bill emails) | Triage, summaries, replies, bills |
| Input method | 1,640 | Typing, next-word prediction, speech, dictation cleanup |
| File search | 1,699 | Finding files by meaning across text, images and documents |
| System scan | 180 | Judging firewall, settings and processes |
| File management | 336 | Renaming and filing |
| Meetings | 70 summaries · 155 cleanup · 167 Q&A · 2,209 transcription segments | Long audio to usable notes |
| Photos & video | 816 | Photos, reading text in images, short videos |
| Screens | 694 + 526 restyled | Web pages, calendar and to-dos, prompt injection |

## Layout

```
mail/      Mail assistant: 597 questions, 55 of them bill emails
ime/       Input method: typing 940, next-word prediction 300, speech transcription 340, dictation cleanup 60
search/    File search: public sets 1,189, our own 510; corpus in release search-corpus-v1 (search/get_corpus.py)
scan/      System scan: how far the model's judgement is from the rules. Firewall and settings 80, processes 100
files/     File management: naming files and filing them into the right folder. Rename 240, archive 96, three levels each
meeting/   Meetings: transcription, summaries of 70 meetings (40 meetings, 30 forums and panels), cleanup of 155 spoken passages, 167 follow-up questions;
           audio in releases meeting-audio-v1 and meeting-audio2-v1
vision/    Photos and short videos: understanding photos, reading text in images, short videos, 816 questions;
           images and clips in release vision-data-v1
screen/    Web pages and screens: understanding pages, calendar and to-dos, account preferences, resisting prompt
           injection, 694 questions, plus 526 restyled variants; screenshots in release screen-data-v1
stats/     Comparing two runs: paired per-question tests, intervals, pass/fail against a gate
```

Each area's README explains how its questions were made, how they are scored and how to run them. A run points at the code of the app under test (for mail, `LUOKE_MAIL=../luoke-mail`), or straight at an OpenAI-compatible endpoint.

## Running

1. Images, videos, audio and the search corpus are attached to this repository's GitHub releases. Fetch them with each area's download script (`vision/get_data.py`, `meeting/get_audio.py`, `search/get_corpus.py` and so on); every archive is checked against the sha256 recorded in the repository.
2. Every scoring script has `--selftest`, which checks the questions and the scoring without calling a model.
3. Results go to each area's `results/` folder (not tracked).

## Questions and data

- **People, brands, numbers and links in the questions are made up**; domains use `.example`. Place names and stations may be real.
- **Questions rewritten from real mail and bills** have personal information removed (names, addresses, phone, card and ID numbers, colleagues and employers); bills keep the bank names and amounts.
- **Public datasets**: each area's `DATA_LICENSE.md` gives the source, version and license. Some allow research or non-commercial use only; follow the original dataset's terms when you use those questions.

## License and attribution

- This repository is released under **Apache-2.0** (see `LICENSE`): the questions, answers and scripts we wrote, and the pages, images and recordings we made.
- For the public datasets used, each area's `DATA_LICENSE.md` lists source, version, license and changes; per-photo and per-clip authors and source links are in the `attribution.json` / `pope_attribution.json` files and in each question's `source`.
- Exception: these parts come from CC BY-SA datasets and stay under **CC BY-SA 4.0** (attribute, share alike): meeting audio and transcripts (AliMeeting, ASCEND), the search corpus blocks marked SA (`xm3600-zh`, `mvision-zh`, `miracl-*`), and the CC BY-SA 2.0 COCO images in POPE.
- The forum and panel transcripts in `meeting/` come from VCSum (MIT), with real names replaced by made-up ones; the original videos and what was said in them belong to their authors.
- The images, videos, audio and corpus in the releases may be redistributed; copyright stays with their authors.

## Citation

```bibtex
@misc{luokebench2026,
  title  = {luoke-bench: Benchmarks for local models in everyday Mac apps},
  author = {{Luoke Labs}},
  year   = {2026},
  url    = {https://github.com/luokelabs/luoke-bench}
}
```
