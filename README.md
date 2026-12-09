# Huazhou-Montage

**《化州 · 一城万象》 · HUAZHOU — A WORLD WITHIN**

面向广东省茂名市化州市创作的原创城市形象宣传短片工程。全片以 Shared Horizon Match Cut 为核心视觉语言，通过物理边界自然衔接的连续圆弧与渐进快切节奏，串联化州的风土物产、饮食烟火、非遗人文、自然山水与城市风貌。[生产状态与恢复入口](docs/PRODUCTION-STATUS.md) · [素材与授权清单](docs/ASSET-INVENTORY.md)

## 影片规格与视觉语言

| 项目 | 正式规格 |
|---|---|
| 中文片名 | 《化州 · 一城万象》 |
| 英文片名 | HUAZHOU — A WORLD WITHIN |
| 画幅与帧率 | 1920×1080（16:9）、30 FPS |
| 时长与总帧数 | 24.000 秒、720 帧 |
| 镜头规模 | 36 镜（含序章、34 项主体文化镜头与片尾） |
| 视觉锚点 | 统一共享地平线抛物线，当前基准顶点 `(960, 507.6)`（47% H），左右下沉 `151.2 px`（14% H） |
| 剪辑与相机 | 全片主镜头以硬切衔接，连续全局相机驱动跨越切点，禁用叠化、闪白等掩饰性转场 |
| 文案与配乐 | 中文衬线品牌表达（思源宋体 / Newsreader）；原创或获得明确授权的切点同步音乐 |

36 个正式镜头不局限于单一静态图片形态，规划采用**混合媒介制作路线**：允许结合高精静帧摄影级素材、克制摄影微动效、程序化 Canvas / SVG / Shader / Three.js 动画、可确定性渲染的三维场景以及经授权动态视频素材，所有镜头服从同一圆弧几何与审片门槛，以最终真实观看效果为唯一验收准则。[圆弧基准模板](film/reference/arc-guide.png) · [几何坐标标注](film/reference/arc-guide-annotated.png)

## 原创素材与制作流程

1. **创意规划与文化核实**：依据化州代表性文化元素确定 36 镜叙事结构与媒介分工，所有真实地点与非遗项目须先核验可靠图文与实物参考。
2. **源素材生成与采集**：按固定镜头 ID 保存于 `film/public/shots_raw/`（支持高质量静帧及经授权的多媒介源输入），配准参数与人工轮廓测点绑定源文件 SHA-256 指纹，源文件更新后旧测点自动失效。
3. **圆弧检测与配准**：`film/scripts/register_horizons.py` 执行黑边裁切、列梯度物理边缘检测、鲁棒抛物线拟合、等比缩放、必要天空延展与背景亮度测算，生成配准图与叠加验收图。
4. **时间轴与合成渲染**：`film/scripts/build_timeline.py` 校验 36 镜与 720 帧规格并生成 `film/data/timeline.json`，由 Remotion（React + TypeScript）执行逐帧渲染，搭配 `film/scripts/score.py` 生成原创同步配乐草稿。
5. **独立技术与视觉 QA**：输出全镜接触表、相邻切帧边界图及 FFprobe 媒体审计，核查轮廓误差、硬切连续性、文化真实性、亮度跳变与 AI 瑕疵。

## 技术栈与目录结构

- **渲染引擎**：Remotion `4.0.484`、React `19.2.7`、TypeScript `6.0.3`、Node.js `24.14.1`
- **视觉分析与音频**：Python `3.12.10`、NumPy、Pillow、OpenCV、SciPy、FFmpeg / FFprobe `9.0.2`

```text
Huazhou-Montage/
├── LICENSE                    项目原创代码 MIT 许可证
├── THIRD-PARTY-LICENSES.md    第三方代码、字体与素材许可声明
├── AGENTS.md                  长期智能体协作与制作规范
├── CREATIVE-BRIEF.md          正式 36 镜创意与美术规划基线
├── docs/                      长期生产状态、素材清单与返工提示词
├── film/
│   ├── data/                  正式配置、规划态镜头表、时间轴与试片映射
│   ├── reference/             圆弧几何基准图与参考照片台账
│   ├── scripts/               提示词导出、圆弧配准、时间轴、配乐与 QA 脚本
│   ├── src/                   Remotion 正式影片与七镜头试片入口
│   ├── public/
│   │   ├── shots_raw/         P01–P07 新版试片源图
│   │   ├── pilot_shots/       本地试片配准输出（Git 忽略）
│   │   ├── shots/             本地正式镜头配准输出（Git 忽略）
│   │   └── fonts/、grain/     字体许可与胶片颗粒纹理
│   └── out/                   本地渲染 MP4 与质检图（Git 忽略）
├── reference/                 本地参考视频目录（Git 忽略）
├── reference-projects/        本地研究参考仓库与备份（Git 忽略）
└── reports/                   本地审计与验收报告（Git 忽略）
```

## 安装与运行

确保系统已安装 Node.js 20+、Python 3.11+、FFmpeg/FFprobe（位于 `PATH`）及 Chrome/Chromium（可通过 `HUAZHOU_BROWSER_EXECUTABLE` 指定路径）。

```powershell
cd film
npm ci
python -m pip install numpy Pillow opencv-python scipy
npm exec -- tsc --noEmit
```

### 七镜头试片复验

```powershell
cd film
npm run pilot:register
npm run pilot:render
npm run pilot:qa
```

- `pilot:register`：对 `film/public/shots_raw/P01.png`–`P07.png` 执行指纹校验与圆弧配准，输出 `film/out/pilot-registration.json` 与 `film/out/pilot-registration-sheet.jpg`。
- `pilot:render`：渲染 1920×1080、30 FPS、126 帧（4.2 秒）无声试片 `film/out/HUAZHOU-SEVEN-ICONS-PILOT.mp4`。
- `pilot:qa`：解码校验全部 6 处硬切与轮廓误差，输出 `film/out/pilot-cut-boundary-sheet.jpg`。

### 正式 36 镜工程校验

```powershell
cd film
python scripts/build_timeline.py
python scripts/gen_shots.py
```

`film/data/film.config.json` 与 `film/data/shotlist.json` 当前处于 `planned` 规划态。正式 36 镜分镜定稿并备齐全部经核验素材后，方可执行 `register_horizons.py`、`score.py` 与 `npm run render`。

## 当前制作状态

- **已完成**：工程重新定基、新版 P01–P07 源图接入、七镜头试片重配准与实际渲染复验、多部参考影片逐帧与几何分析。
- **尚未完成**：**24 秒 / 36 镜头正式成片尚未制作完成。** 新版试片中 P01–P05 圆弧连续性达标，但 P06（跳花棚，缺少角色级实物参照且额顶弧度偏陡）与 P07（化州年例，中心出现商业饮料箱且后沿碗具越弧）仍未通过验收，需优先解决后再启动全片正式生产。详见 [生产状态](docs/PRODUCTION-STATUS.md)。

## 许可证

- 本项目原创工程代码与配置采用 [MIT License](LICENSE)（`Copyright (c) 2026 YGone-001`）。
- 仓库中包含的第三方组件、字体、颗粒纹理及独立资产分别适用各自原始许可与使用限制，根目录 MIT 不对其重新授权，详情请查阅 [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md)、[film/LICENSE](film/LICENSE) 与 [字体许可说明](film/public/fonts/README.md)。
