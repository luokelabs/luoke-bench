# vision 用到的数据：出处和许可

公开集都钉在下面写的版本上，由 `fetch.py` 按固定种子（20261124）抽题；图片保留发布时的原始字节，视频重编码成 480p、去掉声音。打包放在 GitHub Release `vision-data-v1`（`get_data.py vision` 下载），不进 git。

每个公开集都照原许可署名、写明改了什么。题目文字按原数据集的许可给出；图片、视频只收能再分发的，版权归各自的作者。

| 题库 | 出处和版本 | 许可 | 改了什么 |
|---|---|---|---|
| `photo/own` | 自己出的题；照片一部分是 Crossmodal-3600（Open Images 里的 Flickr 照片），一部分是自己用 HTML 渲染的票据、截图 | 照片 **CC BY 2.0**，作者和原图地址逐张在 `photo/own_attribution.json`；渲染的页面团队自写，内容全虚构 | 照片原样；题、答案自写 |
| `photo/own_mc` 61 | 自己出的单选题，类别和每类题数照 MMBench-CN 开发集里和相册有关的 14 个小类；题面、选项、答案自写，没用 MMBench 的题和图 | 照片 **CC BY 2.0**（Crossmodal-3600）；图形、地图、画质对比图团队自己画；作者和原图地址逐张在 `photo/attribution.json` | 画质对比图是同一张照片调暗、去色、模糊后拼在一起（改编，同样按 CC BY 2.0，改了什么记在 `modified`） |
| `photo/own_culture` 49 | 自己出的中国文化单选题，五类照 CCBench（景观建筑、文物、传统表演、书画各 10，菜品服饰 9）；题面、选项、答案自写 | 图来自维基共享资源，只收**公有领域、CC0、CC BY**（不收 SA、NC、ND），作者、许可、页面、取图地址逐张在 `photo/attribution.json` | 维基共享资源给的缩小版，长边不超过 1024 px，非 JPEG 的转成 JPEG |
| `photo/own_hallu` 32 | 自己出的是非题，路子照 HallusionBench（图表、图和常识冲突、改过的图）；图和题都是自己做的 | 图表、错觉图团队自己画；改过的照片来自 Crossmodal-3600（**CC BY 2.0**，原作者和改了什么记在 `photo/attribution.json`） | 故意和常识冲突的图角上写「本图仅供测试」 |
| `album` 40、`compare` 40、`describe` 40 | 自己出的题；照片是 Crossmodal-3600，album、compare 另有自己渲染的截图和小票；compare 的照片对是用 PIL 改过的原图 | 照片 **CC BY 2.0**，作者和原图地址逐张在各目录的 `attribution.json`；渲染的页面团队自写，内容全虚构 | 照片缩到长边 768 px（album）；compare 的 `cmp_*_b.jpg` 是改编（擦除、贴图、换色、翻转），同样按 CC BY 2.0；题、答案自写 |
| `video/mvbench_open` 19 | MVBench 的问法和 10 个任务，各 2 题（状态变化 1 题）。5 题是 HF `OpenGVLab/MVBench`@230a2d4 的原题：数数、藏东西、状态变化 3 类，视频本来就来自 Perception Test。14 题自己照 MVBench 的问法出（动作先后、动作预测、物体交互、反义动作、细粒度动作、场景切换、意外动作）：8 题视频剪自 Perception Test 验证集，6 题剪自维基共享资源（见下表） | Perception Test 的视频和标注 **CC BY 4.0**（Pătrăucean et al., Google DeepMind）；维基共享资源的视频按各自的许可（CC0、CC BY、CC BY-SA）；MVBench 题目 MIT。每题 `source` 记原视频、作者、许可、起止秒数 | 按起止秒数剪，场景切换题是两段不同地方的视频拼接；重编码 480p、去声音；自己出的 14 题题、选项、答案自写 |
| `video/video_zh` 60 | 自己出的中文题，照 VideoVista-CulturalLingo 的 4 组考法（什么时候出现、在画面哪里、先后顺序、接下来会发生什么），各 15：每组 10 题剪自 Perception Test 验证集（一段一题），5 题剪自维基共享资源的中文生活视频（见下表） | Perception Test 的视频 **CC BY 4.0**（Google DeepMind）；维基共享资源的视频按各自的许可（CC0、CC BY、CC BY-SA）。每题 `source` 记原视频、作者、许可、起止秒数 | 「接下来」那组在下一步动作前剪断；重编码 480p、去声音；题、选项、答案自写（Perception Test 的时间、位置、先后照标注定，维基共享资源的照画面定，都看过模型收到的 16 帧） |
| `video/videovista_zh` 38 | HF `Uni-MoE/VideoVista-CulturalLingo`@7f4632a；只取公开了答案（不是 `[MASK]`）的中文题，一个视频一题，七类看画面能答的 | 标注 Apache-2.0；视频来自网络（多是中文生活分享平台），**版权归原作者**，这里只用于评测；每题的 `source.video` 是原数据集里的视频编号 | 重编码 480p、去声音；题和答案原样 |
| `ocr/screens` 67 | 自己做的截图（`ocr/gen.py` 生成 `ocr/pages/*.html`，`screen/render.py` 渲染） | 团队自写，人名、品牌、号码全虚构，域名 `.example` | — |
| `ocr/own_text` 65、`ocr/own_kie` 30、`ocr/own_doc` 30、`ocr/own_qa` 70 | 自己做的图（`ocr/own/gen.py` 生成 `ocr/own/pages/*.html`，`screen/render.py` 渲染）：印刷、表格、票据、竖排、场景招牌用 HTML 和 CSS 画，手写用系统手写字体，渲染后用 `ocr/own/looks.py`（Pillow，固定种子）加拍照、扫描、屏幕翻拍的效果；不用任何外来照片 | 团队自写，人名、单位、号码、地址全虚构，域名 `.example` | 题型、问法、判法照 CC-OCR 和 OCRBench v2 的中文题（CC-OCR 的提示原样用，抽取提示里「图片来自公开 benchmark」一句改成「图片是编的」）；题和答案自写 |
| `photo/pope` 25 | HF `lmms-lab/POPE`@4db1276（random、popular、adversarial 三种抽法：答「没有」的各 5，答「有」的 4、3、3） | POPE：MIT；图片是 COCO val2014，只收 Flickr 许可可再分发的：CC BY 2.0 14 张、CC BY-SA 2.0 10 张、无已知版权限制（Flickr Commons）1 张，作者、许可和原图地址逐张在 `photo/pope_attribution.json` | 问法改成中文「这张照片里有 X 吗？」，物体名照 COCO 80 类译成中文（`fetch.py` 的 `COCO_ZH`）；图片原样；答「有」的只留 COCO 标注里确有那样东西的，另去掉 2 道框的东西不是题里说的（「电视」是电脑显示器，「餐桌」框的是整张台布），见 `fetch.py` 的 `build_pope` |

### 维基共享资源的视频

只收逐个核过许可的 CC0、CC BY、CC BY-SA 视频，作者都是自己拍的（Own work）；不收 YouTube 转来、许可复核还没完成的。CC BY-SA 的片段是改编（剪短、缩小、去声音），照原许可同样按 CC BY-SA 提供。`make_clips.py` 从下表的文件下载（高于 480 px 的用维基共享资源自己转好的 480p 版本）再剪。

| 文件 | 作者 | 许可 | 用在 |
|---|---|---|---|
| [Hainan ceremony procession - 01.ogv](https://commons.wikimedia.org/wiki/File:Hainan_ceremony_procession_-_01.ogv) | Anna Frodesiak | CC0 | vzh041、vzh052 |
| [Puffed grain machine - 02.ogv](https://commons.wikimedia.org/wiki/File:Puffed_grain_machine_-_02.ogv) | Anna Frodesiak | CC0 | vzh042、vzh057 |
| [20260720 183051 Xuetian Road Level Crossing.webm](https://commons.wikimedia.org/wiki/File:20260720_183051_Xuetian_Road_Level_Crossing.webm) | Saimmx | CC0 | vzh043、vzh047 |
| [Commercial ice chipper at Haikou New Port wholesale fish market - 01.ogv](https://commons.wikimedia.org/wiki/File:Commercial_ice_chipper_at_Haikou_New_Port_wholesale_fish_market_-_01.ogv) | Anna Frodesiak | CC0 | vzh044、vzh053 |
| [Laijia Village Level Crossing 20250104.ogg](https://commons.wikimedia.org/wiki/File:Laijia_Village_Level_Crossing_20250104.ogg) | JeanHavoc | CC BY-SA 4.0 | vzh045、mvc002 |
| [Chinese Signal.webm](https://commons.wikimedia.org/wiki/File:Chinese_Signal.webm) | XZise | CC0 | vzh046、vzh055 |
| [Bonvenigado de gastoj en restoracio (Ĉengduo).webm](https://commons.wikimedia.org/wiki/File:Bonvenigado_de_gastoj_en_restoracio_(%C4%88engduo).webm) | RG72 | CC BY-SA 4.0 | vzh048 |
| [Chikuan Road Level Crossing 20241219-1.ogg](https://commons.wikimedia.org/wiki/File:Chikuan_Road_Level_Crossing_20241219-1.ogg) | JeanHavoc | CC BY-SA 4.0 | vzh049、vzh056 |
| [Causeway Bay Time-lapse videos (afternoon).ogv](https://commons.wikimedia.org/wiki/File:Causeway_Bay_Time-lapse_videos_(afternoon).ogv) | 鄒延 | CC0 | vzh050 |
| [Video of Zongzi being made in Hainan, China.webm](https://commons.wikimedia.org/wiki/File:Video_of_Zongzi_being_made_in_Hainan,_China.webm) | Anna Frodesiak | CC BY-SA 3.0 | vzh051、vzh060、mvc004 |
| [Chinese sugar painting - 01.ogv](https://commons.wikimedia.org/wiki/File:Chinese_sugar_painting_-_01.ogv) | Anna Frodesiak | CC0 | vzh054、vzh059 |
| [Latte art flower - 01.ogv](https://commons.wikimedia.org/wiki/File:Latte_art_flower_-_01.ogv) | Anna Frodesiak | CC0 | vzh058 |
| [Park games in Beijing 1.webm](https://commons.wikimedia.org/wiki/File:Park_games_in_Beijing_1.webm) | Rose Abrams | CC BY 4.0 | mvc005 |
| [Fritters in Hainan - 03.ogv](https://commons.wikimedia.org/wiki/File:Fritters_in_Hainan_-_03.ogv) | Anna Frodesiak | CC0 | mvc001、mvc003 |
| [Strato en Mianyang.webm](https://commons.wikimedia.org/wiki/File:Strato_en_Mianyang.webm) | RG72 | CC BY-SA 4.0 | mvc006 |
| [雪竇寺中僧人唸經.webm](https://commons.wikimedia.org/wiki/File:%E9%9B%AA%E7%AB%87%E5%AF%BA%E4%B8%AD%E5%83%A7%E4%BA%BA%E5%94%B8%E7%B6%93.webm) | 源義信 | CC BY-SA 4.0 | mvc006 |

## 引用

- MMBench（own_mc、own_culture 照它的类别出题）：Liu et al., *MMBench: Is Your Multi-modal Model an All-around Player?* ECCV 2024.
- HallusionBench（own_hallu 照它的路子出题）：Guan et al., CVPR 2024. POPE：Li et al., *Evaluating Object Hallucination in Large Vision-Language Models*, EMNLP 2023.
- CC-OCR：Yang et al., 2024 (arXiv 2412.02210). OCRBench v2：Fu et al., 2024 (arXiv 2501.00321).
- MVBench：Li et al., CVPR 2024. Video-MME：Fu et al., CVPR 2025. VideoVista-CulturalLingo：Chen et al., 2025.
- Perception Test：Pătrăucean et al., *Perception Test: A Diagnostic Benchmark for Multimodal Video Models*, NeurIPS 2023 Datasets and Benchmarks.
- Crossmodal-3600：Thapliyal et al., EMNLP 2022；Open Images：Kuznetsova et al., IJCV 2020.
