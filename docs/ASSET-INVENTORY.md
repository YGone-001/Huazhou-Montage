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

## 2. 动态、派生与程序化混合媒介槽位

| 资产 ID | 正式映射 | 媒介类型 | 路径 | 规格 / 指纹 | 当前状态 |
|---|---|---|---|---|---|
| `P03_START` | `P03_MOTION` 首帧 | `still` | `film/out/flow-inputs/P03_START.png` | 1920×1080 PNG | `PASS` |
| `P03_MOTION` | **`S12`** | `video` | `film/public/videos_raw/P03_motion.mp4` | 1280×720 H.264、24 fps、190f、`a069f8b2...c00f` | `PASS`（Veo 3.1 Lite / 10 点数；时序锁 2.58px） |
| `P03_MOTION_30FPS_MCI` | `S12` 派生实验 | `video` | `film/public/videos_derived/P03_motion_30fps_mci.mp4` | 1280×720 H.264、30 fps、60f（2.0s）、`13efb7ac...72fc` | `PASS`（MCI 实验消除周期性卡顿，无重影，推荐正式入片） |
| `PROC_JIANJIANG` | **`S27`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 / 30 FPS / 确定性 SVG | `PASS` |
| `PROC_OPEN_LIMB` / `PROC_END_CARD` | **`S01` / `S36`** | `procedural` | `film/src/Limb.tsx`, `EndCard.tsx` | 1920×1080 / 30 FPS / 确定性 SVG | `PASS`（S36 文案层级 `DRAFT`） |
| `PROC_CITRUS_VEINS` / `CONFLUENCE_INK` / `CITY_DAWN` | **`S31` / `S32` / `S35`** | `procedural` | `film/src/ProceduralHorizon.tsx` | 1920×1080 / 30 FPS / 确定性 SVG | `DRAFT`（已接入导演预演） |

## 3. 工程代码、字体与辅助资产

- **项目原创代码与配置**：[LICENSE](../LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。
- **上游模板与颗粒**：保留 `Copyright (c) 2026 y-wi`（[film/LICENSE](../film/LICENSE)、[THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)）。
- **字体**：`NotoSerifSC.ttf`（25,129,160 字节）与 `Newsreader.ttf`（448,508 字节）均遵循 SIL OFL 1.1。
- **本地隔离目录**：`reference/`、`reference-projects/`、`reports/`、`film/out/`、`film/public/videos_raw/`、`film/public/videos_derived/`、`film/public/assets_normalized/`、`film/public/pilot_shots/` 均已通过 `.gitignore` 排除。
