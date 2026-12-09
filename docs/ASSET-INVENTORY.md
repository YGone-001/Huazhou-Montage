# 素材与授权清单

## 1. 七镜头试片源图（`film/public/shots_raw/`）

所有源图由用户提供（ChatGPT Image / Nano Banana 生成或定向修图），按制作基线纳入版本管理；原始文件始终保持字节级完整，未作改名、删减或重编码。**注意**：当前 `P02.png`、`P03.png`、`P04.png`、`P06.png`、`P07.png` 虽使用 `.png` 扩展名，实际字节头为 JPEG（`ffd8ffe0`）；工程通过 [asset_registry.py](../film/scripts/asset_registry.py) 在派生目录 `film/public/assets_normalized/`（已忽略，不入库）执行无损解码转存 PNG，同时在 [asset-registry.json](../film/data/asset-registry.json) 精确记录其 `actualFormat`。`P07.png` 桌心仍含“王老古”红色商业纸箱，仅作如实记录与返工依据，严禁进入正式成片。本清单不授予对任何第三方商标或 AI 服务生成内容的通用再分发许可。[OpenAI Terms of Use](https://openai.com/policies/terms-of-use/)

| 镜头 | 相对路径 | 像素尺寸 | 实际封装 | 字节 | SHA-256 | 本轮实际验收 |
|---|---|---:|---|---:|---|---|
| P01 化橘红 | `film/public/shots_raw/P01.png` | 1672×941 | PNG | 2152521 | `5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040` | 几何 / 视觉 / 文化 PASS |
| P02 化州拖罗饼 | `film/public/shots_raw/P02.png` | 2720×1530 | JPEG-in-.png | 1587735 | `3d5dbccac781eb541bbdf54eeaff7e6393a6ad48ae87f4f44fe5c977da136e71` | 几何 / 视觉 / 文化 PASS（椰丝馅已修正） |
| P03 化州牛杂 | `film/public/shots_raw/P03.png` | 2720×1530 | JPEG-in-.png | 2316475 | `a47fc20a45a5fcec5bb09043e3f52c98e635f6655c40c2e998dbdeb8a88abc45` | 几何 / 视觉 / 文化 PASS |
| P04 化州香油鸡 | `film/public/shots_raw/P04.png` | 2720×1530 | JPEG-in-.png | 2393508 | `a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523` | 几何 / 视觉 / 文化 PASS |
| P05 化州糖水 | `film/public/shots_raw/P05.png` | 1671×941 | PNG | 1898841 | `e7faf9bb94eb2af65c5b8c3f252789ae0ad9f912882fb67d13bdda3f3e1b30e4` | 几何 / 视觉 / 文化 PASS（已接受当前品种） |
| P06 跳花棚 | `film/public/shots_raw/P06.png` | 2720×1530 | JPEG-in-.png | 2638273 | `bbb890934de9f3323bfd5f6ba7872e08067b4c533271022795cbee3f7b2ee80c` | 几何 / 视觉 PASS；文化 `PENDING_VERIFICATION` |
| P07 化州年例 | `film/public/shots_raw/P07.png` | 2720×1530 | JPEG-in-.png | 2324080 | `c90a6250e2d8cf2660afa8485b538b3f107506865eb0369d4724e52aa5aa7c57` | 几何 PASS；视觉 / 文化 FAIL（桌心仍含“王老古”） |

所有七张图片均已通过 PIL 解码与 126 帧渲染实测校验，SHA-256 指纹与 [pilot-shotlist.json](../film/data/pilot-shotlist.json) 及 [asset-registry.json](../film/data/asset-registry.json) 严格绑定。

## 2. 动态与程序化混合媒介槽位

| 镜头 / 资产 ID | 媒介类型 | 本地路径（不入库） | 规格 / 指纹 | 当前状态 |
|---|---|---|---|---|
| `P03_START` | still（导出首帧） | `film/out/flow-inputs/P03_START.png` | 1920×1080 PNG，2,902,556 字节，`292297425e537df46c64a6e2c6c4c170536cba5448552f0b8949de8b7c7d8cab` | 已交付验证（`arc MAE = 3.485 px`） |
| `P03_MOTION` | video | `film/public/videos_raw/P03_motion.mp4` | 1280×720 H.264/MP4，24 fps，190 帧（7.9167s），3,806,764 字节，`a069f8b2ee90c74dc3c28129705bf2daeff57831d85544ec3ee9bfc98601c00f` | **PASS**（Veo 3.1 Lite / 10 点数；时序锁 MAE 2.58px；已入混合试片实测） |
| `PROC_JIANJIANG` | procedural | `film/src/ProceduralHorizon.tsx` | 1920×1080 / 30 FPS / 24 帧程序化 SVG 共享圆弧场景 | **PASS**（已在 `HUAZHOU-HYBRID-MEDIA-PILOT.mp4` 实测 MAE `4.11 px`） |

## 3. 工程代码、字体与辅助资产

| 资产 | 许可与归属说明 |
|---|---|
| 项目原创代码与配置 | 适用根目录 [LICENSE](../LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。 |
| `film/` 上游基础模板与 `film/public/grain/` | 保留 `Copyright (c) 2026 y-wi` 与 MIT 许可，详见 [film/LICENSE](../film/LICENSE) 与 [THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)。 |
| `film/public/fonts/NotoSerifSC.ttf` | 思源宋体 2.02 可变字体，遵循 SIL OFL 1.1（`Copyright 2017-2023 Adobe`），见 [NotoSerifSC-OFL.txt](../film/public/fonts/NotoSerifSC-OFL.txt)。 |
| `film/public/fonts/Newsreader.ttf` | Newsreader 衬线字体，遵循 SIL OFL 1.1（`Copyright 2020 The Newsreader Project Authors`），见 [Newsreader-OFL.txt](../film/public/fonts/Newsreader-OFL.txt)。 |
| `film/reference/arc-guide.png` 及标注版 | 本项目原创数学曲线构图与验收基准图。 |
| `reference/`、`reference-projects/`、`film/public/videos_raw/` | 仅限本地研究或本地动态生产中间资产使用，均已通过 `.gitignore` 排除出版本控制。 |
