# 素材与授权清单

## 1. 七镜头核心源图（`film/public/shots_raw/`）

所有源图由用户提供（ChatGPT Image / Nano Banana 生成或定向修图），原始文件保持字节级完整（未作改名、删减或二次有损编码）。其中 `P02`、`P03`、`P04`、`P06`、`P07` 字节头为 JPEG（`JPEG-in-.png`），由 [asset_registry.py](../film/scripts/asset_registry.py) 无损解码转存至 `film/public/assets_normalized/`（Git 忽略）。本清单不授予对任何第三方商标或 AI 服务生成内容的通用再分发许可。[OpenAI Terms of Use](https://openai.com/policies/terms-of-use/)

| 试片 ID | 正式分镜映射 | 相对路径 | 像素尺寸 | 实际封装 | 字节 | SHA-256 | 最新几何 / 视觉 / 文化状态 |
|---|---|---|---|---|---:|---|---|
| `P01` | **`S04`** | `film/public/shots_raw/P01.png` | 1672×941 | PNG | 2152521 | `5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P02` | **`S10`** | `film/public/shots_raw/P02.png` | 2720×1530 | JPEG-in-.png | 1587735 | `3d5dbccac781eb541bbdf54eeaff7e6393a6ad48ae87f4f44fe5c977da136e71` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P03` | `S12` 首帧来源 | `film/public/shots_raw/P03.png` | 2720×1530 | JPEG-in-.png | 2316475 | `a47fc20a45a5fcec5bb09043e3f52c98e635f6655c40c2e998dbdeb8a88abc45` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P04` | **`S15`** | `film/public/shots_raw/P04.png` | 2720×1530 | JPEG-in-.png | 2393508 | `a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P05` | **`S17`** | `film/public/shots_raw/P05.png` | 1671×941 | PNG | 1898841 | `e7faf9bb94eb2af65c5b8c3f252789ae0ad9f912882fb67d13bdda3f3e1b30e4` | 几何 `PASS` / 视觉 `PASS` / 文化 `PASS` |
| `P06` | **`S22`（候选）** | `film/public/shots_raw/P06.png` | 2720×1530 | JPEG-in-.png | 2638273 | `bbb890934de9f3323bfd5f6ba7872e08067b4c533271022795cbee3f7b2ee80c` | 几何 `PASS` / 视觉 `PASS` / 文化 **`PENDING_VERIFICATION`**（缺角色级实物照片比对；木质展台属原创布景） |
| `P07` | **`S25`** | `film/public/shots_raw/P07.png` | 2720×1530 | JPEG-in-.png | 1691971 | `0cb26fdf55fa24b7fb185f6330fc77ae0708ad99576d44f1c82a00afcea4eb1e` | **新版**：几何 `PASS`（MAE 3.6px）/ 视觉 `PASS`（“王老古”红纸箱置于弧下中下安全区）/ 发布与文化 **`PENDING_VERIFICATION`**（AI 生成，发布前需核商标合规） |

## 2. 新版精修与 Batch-01 官方浏览器生产资产（2026-12-10）

在绝对不覆盖、不篡改上述 `P01.png`–`P07.png` 与 `P03_motion.mp4` 的前提下，经 Antigravity 官方内置浏览器在 Google Flow（`Nano Banana 3` `0` 积分图片模式与 `Veo 3.1 - Lite` `10` 点/条视频模式，消耗 `30/60` 授权点数，实测余额 `1,040 -> 1,010`）完成本轮首批真实素材产出：

### 2.1 背景氛围精修版（`shots_raw/*_v2_env.jpg`，纳入版本控制）

| 资产 ID | 正式映射 | 相对路径 | 像素 / 格式 | 字节 | SHA-256 | 验收状态（`complex_horizon_detector` + 目视） |
|---|---|---|---|---:|---|---|
| `P01_V2_ENV` | **`S04`** | `film/public/shots_raw/P01_v2_env.jpg` | 2720×1530 JPEG | 2139898 | `93f957c7e4788d744b6fa889d026de52628593696f5276c03929cf5f107729e4` | 几何 `PASS`（`MAE=0.95px`）/ 视觉 `PASS`（岭南橘红果园景深）/ 文化 `PASS` |
| `P02_V2_ENV` | **`S10`** | `film/public/shots_raw/P02_v2_env.jpg` | 2720×1530 JPEG | 2035083 | `dd491f178a3924feb9b406da19c81bb7bdf4d134af078972ae230b10cee8df73` | 几何 `PASS`（`MAE=0.71px`）/ 视觉 `PASS`（传统手工饼坊景深）/ 文化 `PASS` |
| `P07_V2_ENV` | **`S25`** | `film/public/shots_raw/P07_v2_env.jpg` | 2720×1530 JPEG | 2530491 | `a6af6a98ca8384579bb1d6166b5c8685fbff722e69469fe7a912913ad0101228` | 几何 `PASS`（`MAE=0.96px`）/ 视觉 `PASS`（严格保留弧下单个“王老古”红纸箱与年例菜式+粤西村庄灯笼庭院）/ 合规 `PENDING_VERIFICATION` |

### 2.2 Batch-01 合格静帧原图（`shots_raw/S*.jpg`，纳入版本控制；候选未入选版留存本地 `shots_candidates/`）

| 资产 ID | 正式映射 | 相对路径 | 像素 / 格式 | 字节 | SHA-256 | 几何 / 视觉 / 文化真实性状态 |
|---|---|---|---|---:|---|---|
| `S02` | `S02` 首帧来源 | `film/public/shots_raw/S02.jpg` | 2720×1530 JPEG | 3247214 | `1947afd2dbc16c966e01c12bac0e035739053afebbf840d6bb38b46ee43fdd1e` | 几何 `PASS`（`MAE=6.14px` Lab）/ 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S03` | **`S03`** | `film/public/shots_raw/S03.jpg` | 2720×1530 JPEG | 3209246 | `e1f609cd3e091f9fe342f2415c43d1eec3bcffe96cc31b844014365fd3386097` | 几何 `PASS`（`MAE=0.00px` OVR）/ 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S09` | `S09` 首帧来源 | `film/public/shots_raw/S09.jpg` | 2720×1530 JPEG | 3391137 | `e7e865d112274c581b800eefaaa9b425c45f6b229d64c7ed4b3556f6f3090bcf` | 几何 `PASS`（`MAE=0.00px` Lab）/ 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S18` | **`S18`** (`v2`) | `film/public/shots_raw/S18.jpg` | 2720×1530 JPEG | 3938705 | `d53af062aa580a5c8ab2772b8a8cc9925139b131236c979eb0197ad05c4c15d2` | 几何 `PASS`（`MAE=0.00px` OVR，零裁顶）/ 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S21` | `S21` 首帧来源 | `film/public/shots_raw/S21.jpg` | 2720×1530 JPEG | 3838426 | `0d922be63fc0661de3be173aacc9678f20b41fe00e569566e046c87b13df5fcc` | 几何 `PASS`（`MAE=0.00px` OVR）/ 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |
| `S34` | **`S34`** (`v3`) | `film/public/shots_raw/S34.jpg` | 2720×1530 JPEG | 2921887 | `da993375f13b2cd2a375b5dd9f65753ca33db9c361246b65713f759bdb48e9b2` | 几何 `PASS`（`MAE=7.77px` OVR）/ 视觉 `PASS` / 文化 `PENDING_VERIFICATION` |

> 注：同批 `S19`（化州鼓楼，`S19_v3.jpg` `0737f989...`）与 `S20`（文光塔，`S20_v3.jpg` `d076949b...`）虽视觉构图清晰，但在 `16:9` 原图下弧顶位于 `62%–63.5% H` 导致配准裁顶（`-107.6 px` / `-310.2 px`）且仿真 `MAE` `18.29–21.74 px`，均未纳入 `shots_raw/` 与正式时间轴，保持本地 `shots_candidates/` 记录并诚实标为 `PARTIAL / 暂缓`。

## 3. 动态、派生与程序化混合媒介槽位

| 资产 ID | 正式映射 | 媒介类型 | 路径 | 规格 / 指纹 | 当前状态 |
|---|---|---|---|---|---|
| `P03_START` | `P03_MOTION` 首帧 | `still` | `film/out/flow-inputs/P03_START.png` | 1920×1080 PNG | `PASS` |
| `P03_MOTION` | **`S12`** | `video` | `film/public/videos_raw/P03_motion.mp4` | 1280×720 H.264、24 fps、190f、`a069f8b2...c00f` | `PASS`（Veo 3.1 Lite / 10 点数；时序锁 2.58px） |
| `P03_MOTION_30FPS_MCI` | `S12` 派生实验 | `video` | `film/public/videos_derived/P03_motion_30fps_mci.mp4` | 1280×720 H.264、30 fps、60f（2.0s）、`13efb7ac...72fc` | `PASS`（MCI 实验消除周期性卡顿，无重影，推荐正式入片） |
| `S02_MOTION` | **`S02`** | `video` | `film/public/videos_derived/S02_motion_30fps_mci.mp4`（源 `videos_raw/S02_motion.mp4`） | 1280×720 H.264、30 fps MCI、236f、`a03b7ca3...1a15`（源 `c8f419cd...64de`） | 几何/动态 `PASS`（`[0,30)` Lab `MAE 8.41→9.81px`，Veo 3.1 Lite / 10 点）；实景文化 `PENDING_VERIFICATION` |
| `S09_MOTION` | **`S09`** | `video` | `film/public/videos_derived/S09_motion_30fps_mci.mp4`（源 `videos_raw/S09_motion.mp4`） | 1280×720 H.264、30 fps MCI、236f、`382319ae...ed58`（源 `ba255a28...2496`） | 几何 `PASS`（`[0,30)` 栏杆稳固、微幅航流，Veo 3.1 Lite / 10 点）；实景文化 `PENDING_VERIFICATION` |
| `S21_MOTION` | **`S21`** | `video` | `film/public/videos_derived/S21_motion_30fps_mci.mp4`（源 `videos_raw/S21_motion.mp4`） | 1280×720 H.264、30 fps MCI、236f、`2f558208...9a00`（源 `8edf9b38...f831`） | 几何/动态 `PASS`（`[0,30)` 同步划桨水花，Lab 全段均值 `8.39px`，Veo 3.1 Lite / 10 点）；实地文化 `PENDING_VERIFICATION` |
| `PROC_JIANJIANG` | **`S27`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 / 30 FPS / 确定性 SVG | `PASS` |
| `PROC_OPEN_LIMB` / `PROC_END_CARD` | **`S01` / `S36`** | `procedural` | `film/src/Limb.tsx`, `EndCard.tsx` | 1920×1080 / 30 FPS / 确定性 SVG | `PASS`（S36 文案层级 `DRAFT`） |
| `PROC_CITRUS_VEINS` / `CONFLUENCE_INK` / `CITY_DAWN` | **`S31` / `S32` / `S35`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 / 30 FPS / 确定性 SVG | `DRAFT`（已接入导演预演） |

## 4. 工程代码、字体与辅助资产

- **项目原创代码与配置**：[LICENSE](../LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。
- **上游模板与颗粒**：保留 `Copyright (c) 2026 y-wi`（[film/LICENSE](../film/LICENSE)、[THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)）。
- **字体**：`NotoSerifSC.ttf`（25,129,160 字节）与 `Newsreader.ttf`（448,508 字节）均遵循 SIL OFL 1.1。
- **本地隔离目录**：`reference/`、`reference-projects/`、`reports/`、`film/out/`、`film/public/shots_candidates/`、`film/public/shots_registered/`、`film/public/videos_raw/`、`film/public/videos_derived/`、`film/public/assets_normalized/`、`film/public/pilot_shots/` 均已通过 `.gitignore` 排除。
