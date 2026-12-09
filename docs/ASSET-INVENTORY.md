# 素材与授权清单

## 1. 新版七镜头试片源图（`film/public/shots_raw/`）

来源为用户提供的 ChatGPT Image 生成图像（2026-12-09 替换旧版七图）。七张原图按制作基线纳入版本管理；**注意**：`P02.png`、`P03.png`、`P04.png`、`P07.png` 虽使用 `.png` 扩展名，实际文件头为 JPEG（`ffd8ffe0`），已保留用户原始文件未作改名或重编码；另新版 `P07.png` 画面中央仍含明显“王老古”商业包装箱，仅作本轮如实记录与返工对照，严禁直接进入正式成片。本清单不授予对任何第三方商标或 AI 服务生成内容的通用再分发许可。[OpenAI Terms of Use](https://openai.com/policies/terms-of-use/)

| 镜头 | 相对路径 | 像素尺寸 | 实际封装 | 字节 | SHA-256 | 本轮验收 |
|---|---|---:|---|---:|---|---|
| P01 化橘红 | `film/public/shots_raw/P01.png` | 1672×941 | PNG | 2152521 | `5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040` | 几何与视觉通过 |
| P02 化州拖罗饼 | `film/public/shots_raw/P02.png` | 2720×1530 | JPEG-in-.png | 2609529 | `035d57eb067cb1a336037b7a877b91b28bd851a677567dec9ec92b1dcfec5935` | 几何与取景修复；馅料偏五仁待核对 |
| P03 化州牛杂 | `film/public/shots_raw/P03.png` | 2720×1530 | JPEG-in-.png | 2316475 | `a47fc20a45a5fcec5bb09043e3f52c98e635f6655c40c2e998dbdeb8a88abc45` | 几何与视觉通过 |
| P04 化州香油鸡 | `film/public/shots_raw/P04.png` | 2720×1530 | JPEG-in-.png | 2393508 | `a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523` | 几何与视觉通过 |
| P05 化州糖水 | `film/public/shots_raw/P05.png` | 1671×941 | PNG | 1898841 | `e7faf9bb94eb2af65c5b8c3f252789ae0ad9f912882fb67d13bdda3f3e1b30e4` | 几何与背景明度修复；品种非绿豆海带 |
| P06 跳花棚 | `film/public/shots_raw/P06.png` | 1671×941 | PNG | 2207663 | `812602c8b62670720ff411659728cc7a8dfaa6d64cb50bf6d8b0145dcd043184` | **未通过**（弧陡、错字、缺实证形制） |
| P07 化州年例 | `film/public/shots_raw/P07.png` | 2720×1530 | JPEG-in-.png | 2451415 | `956f8e9f7a2c0778916e566247060e5177e263903b993dd254d08e6eaf0f0949` | **未通过**（含“王老古”箱、后沿碗越弧） |

所有七张图片均已通过 PIL 解码校验，哈希与 [独立镜头表](../film/data/pilot-shotlist.json) 严格绑定。

## 2. 工程代码、字体与辅助资产

| 资产 | 许可与归属说明 |
|---|---|
| 项目原创代码与配置 | 适用根目录 [LICENSE](../LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。 |
| `film/` 上游基础模板与 `film/public/grain/` | 保留 `Copyright (c) 2026 y-wi` 与 MIT 许可，详见 [film/LICENSE](../film/LICENSE) 与 [THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)。 |
| `film/public/fonts/NotoSerifSC.ttf` | 思源宋体 2.02 可变字体，遵循 SIL OFL 1.1（`Copyright 2017-2023 Adobe`），见 [NotoSerifSC-OFL.txt](../film/public/fonts/NotoSerifSC-OFL.txt)。 |
| `film/public/fonts/Newsreader.ttf` | Newsreader 衬线字体，遵循 SIL OFL 1.1（`Copyright 2020 The Newsreader Project Authors`），见 [Newsreader-OFL.txt](../film/public/fonts/Newsreader-OFL.txt)。 |
| `film/reference/arc-guide.png` 及标注版 | 本项目原创数学曲线构图与验收基准图。 |
| `reference/` 与 `reference-projects/` | 仅限本地研究使用，已通过 `.gitignore` 排除出版本控制与公开分发范围。 |
