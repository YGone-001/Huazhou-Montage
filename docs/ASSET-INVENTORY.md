# 素材与授权清单

## 独立静态母版

实际工作底图、播放位、S 编号、等比配准参数、源图指纹与单镜及两侧切点状态见 [static-visual-master.json](../film/data/static-visual-master.json)。正式混合媒介来源独立登记在 [asset-registry.json](../film/data/asset-registry.json)。

单镜通过且已采用的公开原创图放在 `film/public/working_master/`。暂用图放在本地 `film/public/working_master_local/`，年例商业标识限于本地审阅。生成原稿、失败候选、报告及第三方实物资料均按原路径保留。发布档仅含获准的工作图，完整工作母版恢复需要本地备份。

跨设备恢复时先同步仓库，再从备份复制 [静态设计清单](../film/data/static-visual-design.json) 每个 `imageCandidate.path` 所需文件。若尚有 `originalCandidate`，可从该原稿按原字节复制到工作路径，用 PowerShell `Get-FileHash -Algorithm SHA256` 对照 `sha256`。本地逐项清单 `reports/static-visual-master/working-master-local-restore.json` 提供现役本地图和派生输入的指纹，新增图像工具及实物参考见 `reports/static-visual-master/remaining-qualification/native-image-ledger.json`。复核后执行生产状态页的静态生成命令。未拿到本地图时应暂停该镜并追溯原稿。

## 六章摄影重建

[正式分镜](FORMAL-STORYBOARD.md) 保留每镜 S 编号及历史播放资产，播放位和帧位以新时间轴为准。`film/data/static-visual-master.json` 记录实际承载的静态图、来源指纹和 `historicalComparisonOnly`。标记为历史对照的源图保持原文件并退出正式静态覆盖率；新作品候选及其工具记录保存在本地候选目录与 `reports/static-visual-master/`。通过地域、摄影、几何和文字各项验收后，正式采用的图像以独立文件登记。

第三方照片只作为实际形制核对和生成参考。ChatGPT Image 输出在候选台账中注明为 AI 视觉重构，并保留原始栅格、输入与输出的 SHA-256。

## V7 审片素材与时间基

| 正式镜头 | 实际入片资产 | 来源与当前验收 |
|---|---|---|
| `S07` | `S07_v3_cinematic.png` | ChatGPT Image 编辑既有果园源图，取连续坡肩。真实园区背景有地方资料，AI 画面机位仍 `PENDING_VERIFICATION`。[茂名市政府园区资料](https://www.maoming.gov.cn/zlmm/yzmm/content/post_1641931.html) |
| `S26` | `S26_v3_lantern_row.png` | ChatGPT Image 编辑既有年例夜景，保留石桥、人物、灯火和水面，调整第一排灯绳。场景为艺术重构，C25/C26 几何仍开放。[茂名市政府年例资料](https://www.maoming.gov.cn/zt/mmjxzlzgc/jcmm/content/post_113496.html) |
| `S27` | `S27_v2_railway_wheel.png` | ChatGPT Image 生成钢轮微距作为河茂铁路意象。C27 实体几何通过，C26 及导演审片待确认。[河茂铁路项目资料](https://gdxk.southcn.com/mm/zdgcxmzl/content/post_748421.html) |
| `S02` | `P03_MOTION` | 24 FPS 原片与 30 FPS MCI 派生文件分别登记内容指纹。实际合成 `[48,80)` 读取派生文件 `[6,38)`，本地派生文件不入 Git。 |
| `S29` | `PA_S29` | 实际为静态 JPEG，由全局相机驱动。 |

源文件、Remotion 实际输入和程序化版本分别记录于 `film/data/asset-registry.json`。候选与费用详档留本地 `reports/`。

## 1. 七镜头历史源图（`film/public/shots_raw/`）

所有源图由用户提供（ChatGPT Image / Nano Banana 生成或定向修图），原始文件保持字节级完整（未作改名、删减或二次有损编码）。其中 `P02`、`P03`、`P04`、`P06`、`P07` 字节头为 JPEG（`JPEG-in-.png`），由 [asset_registry.py](../film/scripts/asset_registry.py) 无损解码转存至 `film/public/assets_normalized/`（Git 忽略）。本清单不授予对任何第三方商标或 AI 服务生成内容的通用再分发许可。[OpenAI Terms of Use](https://openai.com/policies/terms-of-use/)

| 试片 ID | 方案 A 正式映射 | 相对路径 | 像素尺寸 | 实际封装 | 字节 | SHA-256 | 最新几何 / 视觉 / 文化状态 |
|---|---|---|---|---|---:|---|---|
| `P01` | 源图保留（`S05` 改用 `P01_V2_ENV`） | `film/public/shots_raw/P01.png` | 1672×941 | PNG | 2152521 | `5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P02` | 源图保留（`S16` 改用 `PA_S16_MOTION`） | `film/public/shots_raw/P02.png` | 2720×1530 | JPEG-in-.png | 1587735 | `3d5dbccac781eb541bbdf54eeaff7e6393a6ad48ae87f4f44fe5c977da136e71` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P03` | **`S02`** 首帧来源 | `film/public/shots_raw/P03.png` | 2720×1530 | JPEG-in-.png | 2316475 | `a47fc20a45a5fcec5bb09043e3f52c98e635f6655c40c2e998dbdeb8a88abc45` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P04` | 源图保留（`S13` 改用 `PA_S13_MOTION`） | `film/public/shots_raw/P04.png` | 2720×1530 | JPEG-in-.png | 2393508 | `a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P05` | 源图保留（`S19` 改用 `PA_S19_MOTION`） | `film/public/shots_raw/P05.png` | 1671×941 | PNG | 1898841 | `e7faf9bb94eb2af65c5b8c3f252789ae0ad9f912882fb67d13bdda3f3e1b30e4` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P06` | 暂不纳入方案 A（缺实物参考） | `film/public/shots_raw/P06.png` | 2720×1530 | JPEG-in-.png | 2638273 | `bbb890934de9f3323bfd5f6ba7872e08067b4c533271022795cbee3f7b2ee80c` | 几何 `PASS` / 视觉 `PASS` / 文化 **`PENDING_VERIFICATION`** |
| `P07` | 暂不纳入方案 A（归档烟火专题） | `film/public/shots_raw/P07.png` | 2720×1530 | JPEG-in-.png | 1691971 | `0cb26fdf55fa24b7fb185f6330fc77ae0708ad99576d44f1c82a00afcea4eb1e` | 几何 `PASS` / 视觉 `PASS` / 合规 **`PENDING_VERIFICATION`** |

## 2. 氛围精修、Batch-01 与阶段 2 正式底图（`film/public/shots_raw/`）

### 2.1 背景氛围精修版（`shots_raw/*_v2_env.jpg`）

| 资产 ID | 方案 A 映射 | 相对路径 | 像素 / 格式 | 字节 | SHA-256 | 验收状态 |
|---|---|---|---|---:|---|---|
| `P01_V2_ENV` | **`S05`**（化橘红鲜果） | `film/public/shots_raw/P01_v2_env.jpg` | 2720×1530 JPEG | 2139898 | `93f957c7e4788d744b6fa889d026de52628593696f5276c03929cf5f107729e4` | 几何 `PASS`（`MAE=0.95px`）/ 视觉 `PASS` / 文化 `PASS` |
| `P02_V2_ENV` | 历史保留（`S16` 升级 `PA_S16_MOTION`） | `film/public/shots_raw/P02_v2_env.jpg` | 2720×1530 JPEG | 2035083 | `dd491f178a3924feb9b406da19c81bb7bdf4d134af078972ae230b10cee8df73` | 几何 `PASS`（`MAE=0.71px`）/ 视觉 `PASS` / 文化 `PASS` |
| `P07_V2_ENV` | 归档（留存《烟火专题》参考） | `film/public/shots_raw/P07_v2_env.jpg` | 2720×1530 JPEG | 2530491 | `a6af6a98ca8384579bb1d6166b5c8685fbff722e69469fe7a912913ad0101228` | 几何 `PASS` / 合规 `PENDING_VERIFICATION` |

### 2.2 Batch-01 实景与地标静帧原图（`shots_raw/S*.jpg`）

| 资产 ID | 方案 A 映射 | 相对路径 | 像素 / 格式 | 字节 | SHA-256 | 几何 / 视觉 / 文化真实性状态 |
|---|---|---|---|---:|---|---|
| `S02` | `S04` 首帧来源 | `film/public/shots_raw/S02.jpg` | 2720×1530 JPEG | 3247214 | `1947afd2dbc16c966e01c12bac0e035739053afebbf840d6bb38b46ee43fdd1e` | 几何 `PASS` / 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S03` | **`S03`**（石龙山） | `film/public/shots_raw/S03.jpg` | 2720×1530 JPEG | 3209246 | `e1f609cd3e091f9fe342f2415c43d1eec3bcffe96cc31b844014365fd3386097` | 几何 `PASS` / 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S09` | `S01` 首帧来源 | `film/public/shots_raw/S09.jpg` | 2720×1530 JPEG | 3391137 | `e7e865d112274c581b800eefaaa9b425c45f6b229d64c7ed4b3556f6f3090bcf` | 几何 `PASS` / 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S18` | **`S12`**（化州学宫） | `film/public/shots_raw/S18.jpg` | 2720×1530 JPEG | 3938705 | `d53af062aa580a5c8ab2772b8a8cc9925139b131236c979eb0197ad05c4c15d2` | 几何 `PASS`（零裁顶）/ 文化 `PENDING_VERIFICATION`（待核大成门/匾额实景） |
| `S21` | `S22` 首帧来源 | `film/public/shots_raw/S21.jpg` | 2720×1530 JPEG | 3838426 | `0d922be63fc0661de3be173aacc9678f20b41fe00e569566e046c87b13df5fcc` | 几何 `PASS` / 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S34` | **`S33` + `S36`**（两江夜灯） | `film/public/shots_raw/S34.jpg` | 2720×1530 JPEG | 2921887 | `da993375f13b2cd2a375b5dd9f65753ca33db9c361246b65713f759bdb48e9b2` | 几何 `PASS` / 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |

### 2.3 阶段 2 新增 `20` 镜与 `3` 镜饮食动作关键帧（`shots_raw/PA_S*.jpg`，`2720×1530` JPEG）

| 资产 ID | 方案 A 映射 | 相对路径 | 字节 | SHA-256 | 状态 / 备注 |
|---|---|---|---:|---|---|
| `PA_S07` | **`S07`**（热带农业公园） | `film/public/shots_raw/PA_S07_agro_park.jpg` | 3039263 | `ff04ff598df66ec5bc680dc0e0a6a58b530402bddda342f8c5c52f496d8929f0` | 配准 `PASS` / 地标实景 `PENDING_VERIFICATION` |
| `PA_S08` | `S08` 源图（已升级 `PA_S08_MOTION`） | `film/public/shots_raw/PA_S08_longwan.jpg` | 3412169 | `ffe962437710fa004194fe0885d9baf54fc41780550ea89ee2d19eb708898725` | 阶段 3 动态母版首帧 |
| `PA_S09` | `S09` 源图（已升级 `PA_S09_MOTION`） | `film/public/shots_raw/PA_S09_pomelo_roast.jpg` | 2305762 | `d4b69d125dc6d3d92030c30ae9bcc5597f1afeaefabf06abffc63cd7b28f4e2e` | 阶段 3 动态母版首帧 |
| `PA_S10` | **`S10`**（宝山塔） | `film/public/shots_raw/PA_S10_baoshan_pagoda.jpg` | 2724011 | `e06eb6bbf61b6e3729c70f73227cb4e86513b54b698d5eea6a7d4f913b563906` | 零裁塔尖 / 地标实景 `PENDING_VERIFICATION` |
| `PA_S11` | **`S11`**（橘红茶青瓷盏） | `film/public/shots_raw/PA_S11_juhong_tea.jpg` | 1751301 | `e4f368f3beec3affc527b709779908fa1df88cb2fe377733b50bd67b569a3577` | 配准 `PASS` / 文化 `PENDING_VERIFICATION` |
| `PA_S13_ACTION` | `S13` 源图（已升级 `PA_S13_MOTION`） | `film/public/shots_raw/PA_S13_chicken_action.jpg` | 2536671 | `d14359c53cc7a04a25c530e9d2a31eebaac59f1451b71f9a0114ccfb2764f1d0` | 阶段 3 饮食动作母版首帧 |
| `PA_S14` | **`S14`**（化州鼓楼两层六开间） | `film/public/shots_raw/PA_S14_drum_tower.jpg` | 3283462 | `e354d43fdfe54e258dba354477b0aac09142c9576850bf465842d4f76243a780` | 宽幅完整屋脊 / 地标实景 `PENDING_VERIFICATION` |
| `PA_S15` | **`S15`**（中国化橘红博览馆） | `film/public/shots_raw/PA_S15_juhong_museum.jpg` | 2185229 | `f6f483aea0d82267c945296ba1309c50bd4d3307ebc30fee8b80ca2e9778cff5` | 配准 `PASS` / 场馆实景 `PENDING_VERIFICATION` |
| `PA_S16_ACTION` | `S16` 源图（已升级 `PA_S16_MOTION`） | `film/public/shots_raw/PA_S16_tuoluo_action.jpg` | 2752104 | `f6ee34519611d34199612c1f8023b3e9241ea9661f5b2317ab26d6b658478b3b` | 阶段 3 饮食动作母版首帧 |
| `PA_S17` | **`S17`**（南山寺飞檐金瓦） | `film/public/shots_raw/PA_S17_nanshan_temple.jpg` | 3258093 | `74be1f2fc2c4d0e44eb7ac793ebe21cca0f03b43c162c13c0d149a125e090b59` | 配准 `PASS` / 地标实景 `PENDING_VERIFICATION` |
| `PA_S19_ACTION` | `S19` 源图（已升级 `PA_S19_MOTION`） | `film/public/shots_raw/PA_S19_sweetsoup_action.jpg` | 2702886 | `9c280b8278e16867e8d43990a4ed481d55dd0d9a2d064aac49590492378e7c3d` | 阶段 3 饮食动作母版首帧 |
| `PA_S20` | **`S20`**（南路革命柑村） | `film/public/shots_raw/PA_S20_gancun_arch.jpg` | 3149540 | `15e9e4a879434714f3d81c7a907c51cc9b1aaacedd83207e9a6e3dcec9e91501` | 配准 `PASS` / 地标实景 `PENDING_VERIFICATION` |
| `PA_S21` | **`S21`**（簸箕炊玉盏芝麻） | `film/public/shots_raw/PA_S21_bojichui.jpg` | 2214410 | `7823d0369ce90af0d81ba46789ece4251285a5a70ebaa52ab0b003cc992e8732` | 配准 `PASS` / 地方风味 `PENDING_VERIFICATION` |
| `PA_S23` | **`S23`**（化州木偶戏鎏金冠） | `film/public/shots_raw/PA_S23_puppet_crown.jpg` | 2400898 | `a48540f37696312d93c589508f67dfddd155b71a7b47ceff7a7ce5b1b6c1982d` | 配准 `PASS` / 非遗实景 `PENDING_VERIFICATION` |
| `PA_S24` | **`S24`**（鉴江大桥银索飞虹） | `film/public/shots_raw/PA_S24_jianjiang_bridge.jpg` | 2584385 | `89f2506e6bede83c2f98345adff7c11f8f63bef0a4a90044a614c3ec527b6539` | 完整钢拱 / 地标实景 `PENDING_VERIFICATION` |
| `PA_S25` | **`S25`**（禾楼舞岭南金鼓） | `film/public/shots_raw/PA_S25_helou_drum.jpg` | 2542388 | `81f528f8a4c0e4db5dedb7f3af8853df3eaec4aec0654ee48ce94a75009dc55a` | 配准 `PASS` / 非遗实景 `PENDING_VERIFICATION` |
| `PA_S26` | **`S26`**（化州年例万家灯火） | `film/public/shots_raw/PA_S26_nianli_lanterns.jpg` | 2686382 | `dddbbd90208799b2b3832139893d20a83321afc21ad5557e01c3239d88c5d7ff` | 万家红灯拱桥夜色 / 文化 `PENDING_VERIFICATION` |
| `PA_S27` | **`S27`**（分镜题材为化州站时代轨弧） | `film/public/shots_raw/PA_S27_huazhou_station.jpg` | 2251760 | `3f2c5b92b8d774b40803bf6a73c23776837971957d4deb496a0822192672be87` | V5 实渲为归属未证的多孔桥，C26/C27 目视失配，地标 `PENDING_VERIFICATION` |
| `PA_S29` | **`S29`**（南药科技精粹器穹） | `film/public/shots_raw/PA_S29_herbal_tech.jpg` | 1913880 | `2457ad5041395c492dad900dadbc2acfe43aee7662a457b0c271f5fcd28838a0` | 配准 `PASS` / 产业实景 `PENDING_VERIFICATION` |
| `PA_S30` | **`S30`**（文光塔翠岭文笔） | `film/public/shots_raw/PA_S30_wenguang_day.jpg` | 2629567 | `eb4b35cad2e93d26a0585875b6adc1737aef736028a6e14f1fb1b227fdc181ae` | 零裁塔尖 / 地标实景 `PENDING_VERIFICATION` |
| `PA_S32` | **`S32`**（罗江洲头翠水沙弧） | `film/public/shots_raw/PA_S32_luojiang_sandbar.jpg` | 3025423 | `aff5b20f3fff92374ff7effc49b3b31046667b3cc13e56dc12d07c19d6b91634` | 配准 `PASS` / 水域实景 `PENDING_VERIFICATION` |
| `PA_S34` | `S34` 源图（已升级 `PA_S34_MOTION`） | `film/public/shots_raw/PA_S34_wenguang_night.jpg` | 2503290 | `207e6db9aec6880c423e215706a2d579e866e5dbad619b3e61fb601cf0b1b1d2` | 阶段 3 夜景动态母版首帧 |
| `PA_S35` | `S35` 源图（已升级 `PA_S35_MOTION`） | `film/public/shots_raw/PA_S35_dawn_clouds.jpg` | 1916812 | `91be15f716b64cdf976133848cf984a601654319a106785d38b213dd98e0337f` | 阶段 3 晨晖云海动态首帧 |

`S27` 的地域证据可用于核对铁路题材。茂名市发展改革局资料确认河茂铁路途经化州，现场站牌照片记录了化州站及拍摄地点。茂名日报记述了化州铁路桥的历史，现有多孔桥与当地实桥的形制对应仍待查证。站牌照片作者 Lhzss8，许可 CC BY-SA 4.0，本轮仅作查证。[河茂铁路项目资料](https://gdxk.southcn.com/mm/zdgcxmzl/content/post_748421.html) · [化州站站牌实拍](https://commons.wikimedia.org/wiki/File:化州站站牌.jpg) · [茂名日报《家乡的桥》](https://www.mm111.net/mpaper/2022-12/01/content_991280776.html)

## 3. 动态（11 镜）与方案 A 程序化（4 镜）媒介清单

| 资产 ID | 方案 A 映射 | 媒介 | 路径 / 代码模块 | 规格 / 指纹 / 入片区间 | 当前状态 |
|---|---|---|---|---|---|
| `P03_MOTION` | **`S02`** | `video` | `film/public/videos_raw/P03_motion.mp4` | 1280×720 H.264 24fps 190f、`a069f8b2...c00f`（可用 `[6, 60)`） | `PASS`（Veo 3.1 Lite / 10 点） |
| `S02_MOTION` | **`S04`** | `video` | `film/public/videos_derived/S02_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`a03b7ca3...1a15`（可用 `[0, 30)`） | 几何/动态 `PASS`；文化 `PENDING_VERIFICATION` |
| `S09_MOTION` | **`S01`**（开篇） | `video` | `film/public/videos_derived/S09_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`382319ae...ed58`（可用 `[0, 60)`） | 几何/动态 `PASS`；文化 `PENDING_VERIFICATION` |
| `S21_MOTION` | **`S22`**（合江龙舟） | `video` | `film/public/videos_derived/S21_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`2f558208...9a00`（可用 `[0, 30)`） | 几何/动态 `PASS`；文化 `PENDING_VERIFICATION` |
| `PA_S08_MOTION` | **`S08`**（龙湾瀑布） | `video` | `film/public/videos_derived/PA_S08_longwan_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`b16e84c9...659a`（可用 `[24, 72)`） | 动态/视觉 `PASS`；地标 `PENDING_VERIFICATION` |
| `PA_S09_MOTION` | **`S09`**（古法七爪炭焙） | `video` | `film/public/videos_derived/PA_S09_pomelo_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`cbc903ef...96d6`（可用 `[64, 120)`） | 动态/几何/视觉 `PASS`；文化 `PENDING_VERIFICATION` |
| `PA_S13_MOTION` | **`S13`**（化州香油鸡） | `video` | `film/public/videos_derived/PA_S13_action_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`2c40aec7...555d`（可用 `[50, 90)`） | **`PASS`**（Veo 3.1 Lite / 10 点） |
| `PA_S16_MOTION` | **`S16`**（化州拖罗饼） | `video` | `film/public/videos_derived/PA_S16_action_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`9ff84bbd...9b79`（可用 `[64, 108)`） | **`PASS`**（Veo 3.1 Lite / 10 点） |
| `PA_S19_MOTION` | **`S19`**（化州糖水） | `video` | `film/public/videos_derived/PA_S19_action_motion_v2_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`065b5df9...8a9d`（可用 `[50, 95)`） | **`PASS`**（v2 校准，总 20 点） |
| `PA_S34_MOTION` | **`S34`**（文光塔夜月） | `video` | `film/public/videos_derived/PA_S34_wenguang_night_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`f24626d3...ee16`（可用 `[96, 126)`） | 动态/视觉 `PASS`；地标 `PENDING_VERIFICATION` |
| `PA_S35_MOTION` | **`S35`**（破云晨晖） | `video` | `film/public/videos_derived/PA_S35_dawn_clouds_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`8fd9fa82...522f`（可用 `[114, 214)`） | 动态/视觉 `PASS`；景观 `PENDING_VERIFICATION` |
| `PROC_XUEGONG_BLUEPRINT` | **`S06`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性青花建筑蓝图线稿 | `PASS` |
| `PROC_BAIMEI_INK` | **`S18`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性宣纸古墨书院拱弧 | `PASS` |
| `PROC_LINGNAN_WOODBLOCK` | **`S28`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性套色木刻波浪弧 | `PASS` |
| `PROC_CITRUS_GOLD_FLOW` | **`S31`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性纯黑底炽金药香流纹 | `PASS` |

## 4. 本地废弃原片与独立归档候选（未入正式正片、Git 已忽略）

- `film/public/videos_raw/PA_S19_action_motion.mp4`（`5ce87d82...d3ee`）：`S19` v1 失败候选（`f0_mae = 90.86` 偏离 `S17_v4_START.png`），保留本地审计，未进入 `Animatic V5`。
- `film/public/shots_candidates/S25_v5_living_banquet.jpg`（`f456f7d5...7f8e`）：独立留存未来《化州烟火专题》。
- `film/public/shots_candidates/S27_v2_railway_wheel.png`（`c9bc184b574096c192c5c231a388bf866ea18716f6582d0ea13a452ea0ccab08`）：ChatGPT Image 原创铁路车轮微距，作为河茂铁路的视觉意象。仅用于 V6 审片候选，C26 连续性仍 `FAIL`，C27 待完成专项验收。
- `film/public/shots_candidates/S26_v4_lantern_arc.jpg`（`f766a5b6d95d77361eaa1aec792f6177f7df11ce11194720e3fd92da0d831a61`）：2026-12-11 Nano Banana 3 无参考文本生成，`2720×1530` JPEG，灯笼顶缘弓高 `102.5 px`，对基准弧 `MAE 11.1 px`，未进入正式母版。
- `film/public/shots_candidates/S26_v5_lantern_arc.jpg`（`91e67667993d44b4c7e6465015b29010197f85b564dab9e1645bce363972eeab`）：同日 Nano Banana 3 第二张候选，`2720×1530` JPEG，弓高 `189.7 px`，对基准弧 `MAE 31.7 px`，未进入正式母版。两次生成的提示词、费用与工具限制见 `reports/static-visual-master/S26-NANOBANANA-RECORD.md`。

## 5. 工程代码、字体与许可证

- **项目原创代码与配置**：[LICENSE](../LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。
- **上游模板与颗粒**：保留 `Copyright (c) 2026 y-wi`（[film/LICENSE](../film/LICENSE)、[THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)）。
- **字体**：`NotoSerifSC.ttf`、`LXGWWenKai-Regular.ttf`（`v1.530`，SIL OFL 1.1）与 `Newsreader.ttf`（SIL OFL 1.1）。
- **本地隔离目录**：`reference/`、`reference-projects/`、`reports/`、`film/out/`、`film/public/shots_candidates/`、`film/public/shots_registered/`、`film/public/videos_raw/`、`film/public/videos_derived/`、`film/public/assets_normalized/`、`film/public/pilot_shots/` 均已通过 `.gitignore` 排除。
