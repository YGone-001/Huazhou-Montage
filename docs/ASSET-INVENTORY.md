# 素材与授权清单

## 1. 七镜头历史源图（`film/public/shots_raw/`）

所有源图由用户提供（ChatGPT Image / Nano Banana 生成或定向修图），原始文件保持字节级完整（未作改名、删减或二次有损编码）。其中 `P02`、`P03`、`P04`、`P06`、`P07` 字节头为 JPEG（`JPEG-in-.png`），由 [asset_registry.py](../film/scripts/asset_registry.py) 无损解码转存至 `film/public/assets_normalized/`（Git 忽略）。本清单不授予对任何第三方商标或 AI 服务生成内容的通用再分发许可。[OpenAI Terms of Use](https://openai.com/policies/terms-of-use/)

| 试片 ID | 方案 A 正式映射 | 相对路径 | 像素尺寸 | 实际封装 | 字节 | SHA-256 | 最新几何 / 视觉 / 文化状态 |
|---|---|---|---|---|---:|---|---|
| `P01` | 源图保留（`S05` 改用 `P01_V2_ENV`） | `film/public/shots_raw/P01.png` | 1672×941 | PNG | 2152521 | `5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P02` | 源图保留（`S16` 改用 `P02_V2_ENV`） | `film/public/shots_raw/P02.png` | 2720×1530 | JPEG-in-.png | 1587735 | `3d5dbccac781eb541bbdf54eeaff7e6393a6ad48ae87f4f44fe5c977da136e71` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P03` | **`S02`** 首帧来源 | `film/public/shots_raw/P03.png` | 2720×1530 | JPEG-in-.png | 2316475 | `a47fc20a45a5fcec5bb09043e3f52c98e635f6655c40c2e998dbdeb8a88abc45` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P04` | **`S13`**（化州香油鸡） | `film/public/shots_raw/P04.png` | 2720×1530 | JPEG-in-.png | 2393508 | `a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P05` | **`S19`**（化州糖水） | `film/public/shots_raw/P05.png` | 1671×941 | PNG | 1898841 | `e7faf9bb94eb2af65c5b8c3f252789ae0ad9f912882fb67d13bdda3f3e1b30e4` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P06` | 暂不纳入方案 A（缺实物参考） | `film/public/shots_raw/P06.png` | 2720×1530 | JPEG-in-.png | 2638273 | `bbb890934de9f3323bfd5f6ba7872e08067b4c533271022795cbee3f7b2ee80c` | 几何 `PASS` / 视觉 `PASS` / 文化 **`PENDING_VERIFICATION`** |
| `P07` | 暂不纳入方案 A（归档烟火专题） | `film/public/shots_raw/P07.png` | 2720×1530 | JPEG-in-.png | 1691971 | `0cb26fdf55fa24b7fb185f6330fc77ae0708ad99576d44f1c82a00afcea4eb1e` | 几何 `PASS` / 视觉 `PASS` / 合规 **`PENDING_VERIFICATION`** |

## 2. 氛围精修与 Batch-01 城市景观资产（`film/public/shots_raw/`）

### 2.1 背景氛围精修版（`shots_raw/*_v2_env.jpg`）

| 资产 ID | 方案 A 映射 | 相对路径 | 像素 / 格式 | 字节 | SHA-256 | 验收状态 |
|---|---|---|---|---:|---|---|
| `P01_V2_ENV` | **`S05`**（化橘红鲜果） | `film/public/shots_raw/P01_v2_env.jpg` | 2720×1530 JPEG | 2139898 | `93f957c7e4788d744b6fa889d026de52628593696f5276c03929cf5f107729e4` | 几何 `PASS`（`MAE=0.95px`）/ 视觉 `PASS` / 文化 `PASS` |
| `P02_V2_ENV` | **`S16`**（化州拖罗饼） | `film/public/shots_raw/P02_v2_env.jpg` | 2720×1530 JPEG | 2035083 | `dd491f178a3924feb9b406da19c81bb7bdf4d134af078972ae230b10cee8df73` | 几何 `PASS`（`MAE=0.71px`）/ 视觉 `PASS` / 文化 `PASS` |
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

## 3. 动态、派生与方案 A 新增程序化媒介

| 资产 ID | 方案 A 映射 | 媒介 | 路径 / 代码模块 | 规格 / 指纹 | 当前状态 |
|---|---|---|---|---|---|
| `P03_MOTION` | **`S02`** | `video` | `film/public/videos_raw/P03_motion.mp4` | 1280×720 H.264 24fps 190f、`a069f8b2...c00f`（可用 `[6, 60)`） | `PASS`（Veo 3.1 Lite / 10 点） |
| `S02_MOTION` | **`S04`** | `video` | `film/public/videos_derived/S02_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`a03b7ca3...1a15`（可用 `[0, 30)`） | 几何/动态 `PASS`；文化 `PENDING_VERIFICATION` |
| `S09_MOTION` | **`S01`**（开篇） | `video` | `film/public/videos_derived/S09_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`382319ae...ed58`（可用 `[0, 60)`） | 几何/栏杆稳固 `PASS`；文化 `PENDING_VERIFICATION` |
| `S21_MOTION` | **`S22`**（合江龙舟） | `video` | `film/public/videos_derived/S21_motion_30fps_mci.mp4` | 1280×720 30fps MCI 236f、`2f558208...9a00`（可用 `[0, 30)`） | 几何/划桨动态 `PASS`；文化 `PENDING_VERIFICATION` |
| `PROC_XUEGONG_BLUEPRINT` | **`S06`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性青花建筑蓝图线稿 | `PASS` |
| `PROC_BAIMEI_INK` | **`S18`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性宣纸古墨书院拱弧 | `PASS` |
| `PROC_LINGNAN_WOODBLOCK` | **`S28`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性套色木刻波浪弧 | `PASS` |
| `PROC_CITRUS_GOLD_FLOW` | **`S31`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 确定性纯黑底炽金药香流纹 | `PASS` |
| `PROC_DAWN_REVEAL` | **`S35`**（预演） | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 30FPS 破云金光晨曦研究（阶段 3 升级 Flow 视频） | `PASS`（预演阶段） |

## 4. 本地归档候选（留存未来《化州烟火专题》，不进入方案 A 提交与成本消耗）

- `film/public/shots_candidates/S10_v7_action.jpg`（`f6ee3451...8b3b` → `S10_v7_START.png` `10b484f2...26de`）
- `film/public/shots_candidates/S15_v2_action.jpg`（`d14359c5...f1d0` → `S15_v2_START.png` `2d1afd3f...33ce`）
- `film/public/shots_candidates/S17_v4_action.jpg`（`9c280b82...7c3d` → `S17_v4_START.png` `86948968...7b01`）
- `film/public/shots_candidates/S25_v5_living_banquet.jpg`（`f456f7d5...7f8e` → `S25_v5_START.png` `79664301...e493`）

## 5. 工程代码、字体与许可证

- **项目原创代码与配置**：[LICENSE](../LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。
- **上游模板与颗粒**：保留 `Copyright (c) 2026 y-wi`（[film/LICENSE](../film/LICENSE)、[THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)）。
- **字体**：`NotoSerifSC.ttf`、`LXGWWenKai-Regular.ttf`（`v1.530`，SIL OFL 1.1）与 `Newsreader.ttf`（SIL OFL 1.1）。
- **本地隔离目录**：`reference/`、`reference-projects/`、`reports/`、`film/out/`、`film/public/shots_candidates/`、`film/public/shots_registered/`、`film/public/videos_raw/`、`film/public/videos_derived/`、`film/public/assets_normalized/`、`film/public/pilot_shots/` 均已通过 `.gitignore` 排除。
