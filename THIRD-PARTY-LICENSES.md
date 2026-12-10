# 第三方组件与资产许可声明 (Third-Party Licenses and Asset Notices)

根目录 [LICENSE](LICENSE) 中的 MIT 许可证（`Copyright (c) 2026 YGone-001`）仅适用于本仓库中由项目方原创编写的代码与工程配置。它**不对**下列第三方代码、字体、开源依赖、AI 生成图像、外部音频或本地参考资料重新授权；上述内容各自继续受其原始许可或使用条款约束。

## 1. 上游渲染与配准模板代码（`film/`）

- **来源与保留声明**：`film/` 中的核心渲染组件（`film/src/` 内的基础模板部分）、胶片颗粒纹理（`film/public/grain/g0.png`–`g7.png`）及部分基础脚本（`register_horizons.py`、`build_timeline.py`、`gen_shots.py`、`score.py`、`score_check.py`、`qa_sheet.py`、`analyze_reference.py` 等）基于上游模板提交 `8b644a2bdfc210077442a367e963331542b86969` 改编。
- **许可协议**：MIT License
- **版权声明**：`Copyright (c) 2026 y-wi`
- **完整文本**：见 [film/LICENSE](film/LICENSE)

## 2. 字体文件（`film/public/fonts/`）

- **Noto Serif SC**（`film/public/fonts/NotoSerifSC.ttf`，版本 2.02）
  - 版权声明：`Copyright 2017-2023 Adobe (http://www.adobe.com/).`
  - 许可协议：SIL Open Font License, Version 1.1
  - 完整文本：见 [film/public/fonts/NotoSerifSC-OFL.txt](film/public/fonts/NotoSerifSC-OFL.txt)
- **Newsreader**（`film/public/fonts/Newsreader.ttf`）
  - 版权声明：`Copyright 2020 The Newsreader Project Authors (http://github.com/productiontype/Newsreader)`
  - 许可协议：SIL Open Font License, Version 1.1
  - 完整文本：见 [film/public/fonts/Newsreader-OFL.txt](film/public/fonts/Newsreader-OFL.txt)
- **LXGW WenKai / 霞鹜文楷**（`film/public/fonts/LXGWWenKai-Regular.ttf`，v1.530 官方发布）
  - 来源：`https://github.com/lxgw/LxgwWenKai/releases/tag/v1.530`
  - 许可协议：SIL Open Font License, Version 1.1
  - 完整文本：见 [film/public/fonts/LXGWWenKai-OFL.txt](film/public/fonts/LXGWWenKai-OFL.txt)
- **说明**：字体说明见 [film/public/fonts/README.md](film/public/fonts/README.md)。

## 3. Node.js / npm 运行时依赖（`film/package.json`）

- **Remotion**（`remotion`、`@remotion/cli`、`@remotion/fonts`、`@remotion/layout-utils`，版本 `4.0.484`）：遵循 Remotion 官方许可条款（个人及符合条件的团队可免费使用，商业组织须核对 [Remotion License](https://www.remotion.dev/docs/license)）。
- **React / React DOM**（`19.2.7`）、**TypeScript**（`6.0.3`）及其传递依赖：各自遵循 `node_modules` 内随附的 MIT / Apache-2.0 / ISC 等开源许可（`node_modules/` 不提交至 Git 仓库）。

## 4. Python 依赖（本地运行环境）

- 本地运行脚本使用 Python 3.12、NumPy、Pillow、OpenCV (`cv2`)、SciPy 及 FFmpeg/FFprobe。上述工具均不随本仓库源码分发，分别遵循各自开源许可（BSD / MIT / Apache-2.0 / LGPL-GPL）。

## 5. 图像、音频与本地参考资料

- **`film/public/shots_raw/P01.png`–`P07.png`**：用户提供的 ChatGPT Image 生成素材，仅用于本项目研发与七镜头试片验证。其权利归属与商用边界以生成服务条款及后续实拍/授权核验为准，见 [docs/ASSET-INVENTORY.md](docs/ASSET-INVENTORY.md)。
- **本地 `reference/` 与 `reference-projects/`**：仅保留于本地用于技术与视觉研究，已被 `.gitignore` 排除在版本库之外。其中 `reference/` 中的第三方创作者参考影片严禁直接复用画面或音频，亦不得再分发。
