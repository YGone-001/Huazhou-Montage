# Huazhou-Montage 智能体长期协作与制作规范

## 1. 项目定位与分工

《化州 · 一城万象》（`HUAZHOU — A WORLD WITHIN`）是一部面向广东省茂名市化州市的原创城市形象宣传短片，独立制作，最终目标为 **24.000 秒、1920×1080、30 FPS、720 帧、36 个镜头**的高质量成片。

- **唯一主力开发及制作 Agent**：Codex 负责工程、分镜、地域查证、生成、素材归档、配准、剪辑、渲染、审片、文档和 Git。
- **多工具协同生产方式**：
  - **ChatGPT Image**：由 Codex 使用客户端原生能力自主完成静帧、局部编辑、动作首帧、提示词及文件归档。`film/reference/arc-guide.png` 提供共享圆弧坐标，真实地标及民俗另附可信实物参考。保留可溯源候选版本（`v2`、`v3`、`v2_env`）。历史素材须保留真实生成工具记录。新增静帧、局部编辑和动作关键帧统一由 Codex 调用原生 ChatGPT Image。原生调用不可用时记录实际阻塞。
  - **Google Flow 视频模式（已登录的官方内置浏览器）**：基于本地导出且完成配准的 `1920×1080` 首帧制作动态镜头。每批须先核实当前页面报价及余额，列出候选数和重试上限，并取得明确授权。
  - **自主执行**：已授权的工程、图像生成、归档、取景、测量及渲染由 Codex 执行。账户权限、费用、不可替代资料或重大艺术方向变更需用户介入。局部阻塞期间继续处理其余工作。

核心原则：**最终真实渲染画面与实际观看效果，优先于代码规模、技术复杂度和自动化比例。** 编译通过、产出 MP4 或单脚本数值通过仅属于技术检查，不能替代目视审片与地域文化真实性验收。

## 2. 开发与制作规范

- **开始前核对上下文**：阅读本文件、[README](README.md)、[视觉规范](docs/VISUAL-DIRECTION.md)、[正式分镜](docs/FORMAL-STORYBOARD.md)、[生产状态](docs/PRODUCTION-STATUS.md)、[素材与授权清单](docs/ASSET-INVENTORY.md) 及本地 `reports/` 中最新报告，确认当前分支、工作树、HEAD 与本轮交付边界。
- **新设备可移植运行规范**：代码、配置与脚本中严禁硬编码旧设备绝对路径（如 `F:\AI_Project\...`）；所有运行路径必须基于 `Path(__file__).resolve()` 或仓库相对路径。跨设备迁移后须重建或核对 `node_modules`、Python 依赖（`numpy`、`Pillow`、`opencv-python`、`scipy`、`matplotlib`）与系统工具（Node.js、Python、FFmpeg/FFprobe、Chrome），不得导入旧设备浏览器会话、Cookie 或凭据。
- **原始素材保护与可追溯版本管理**：`film/public/shots_raw/` 中既有原图与历史验收证据（`P01.png`–`P07.png`、`P03_motion.mp4`、`HUAZHOU-DIRECTOR-ANIMATIC.mp4`）严禁被覆盖、重命名或删除。新生成与氛围精修候选统一在 `film/public/shots_candidates/` 编号留存（`_v2`、`_v3`、`_v2_env`），经目视与配准验收后再以独立文件纳入 `shots_raw/` 及 `asset-registry.json`；扩展名与字节格式不一致（如 `JPEG-in-.png`）须通过 [asset_registry.py](film/scripts/asset_registry.py) 在 `film/public/assets_normalized/` 无损派生归一化，配准裁剪产物写入 `film/public/shots_registered/`、`pilot_shots/` 或 `shots/`。
- **指纹绑定与复杂背景强制配准复验**：人工轮廓测点（`edgeSamples`）与 `registration_overrides` 必须绑定原始文件 SHA-256。复杂背景下须采用 Lab 约束搜索与每镜头物理边缘提示 [complex_horizon_detector.py](film/scripts/complex_horizon_detector.py)，输出真实边缘覆盖率与视觉对照接触表，不得只抓最上方强对比边缘，不得靠减少采样点或更改阈值掩盖不合格；一旦替换或更新任何源图，旧测点与旧验收结论自动作废。
- **映画视觉基线与文字安全边界（[VISUAL-DIRECTION.md](docs/VISUAL-DIRECTION.md)）**：
  - **真实化州与纪实摄影**：按山水化州、南药之乡、舌尖化州、非遗烟火、古城文脉、今日化州六章连续播放。舌尖化州为七镜、144 帧，采用自然光、真实器物与地方动作。允许弧上保留天空、远景、人物与建筑等可核环境，铭文区域仍需留足清晰空间。地标、非遗、餐饮细节与实物参考逐项比对。
  - **后期文字只能出现在实际渲染圆弧上方**：正文与片尾统一采用居中平行于共享圆弧的双语弯曲铭文（`ArcInscription`），在 1080p 下须满足 `pixelsBelowArc = 0` 且距圆弧保留至少 `32 px` 安全垂直间距（`verify_arc_inscriptions_1080p.py` 实测校验）。
  - **纯净观看版本禁止调试信息**：所有面向审片与发布的版本（`DirectorAnimaticV3`、`HorizonFilm`）严禁出现 `PLACEHOLDER`、`PASS`/`FAIL`/`DRAFT`、镜头 ID、文件名、四角状态角标、底部 HUD 或白色/绿色虚线圆弧线；诊断信息与配准辅助线仅能出现在独立诊断版或画面外部边距条中。
- **可复核证据**：所有几何误差、切帧连续性、亮度与音频曲线均须来自真实解码帧与脚本实测输出，严禁伪造测点、调低阈值、用占位预演冒充正式成片或将“渲染成功”等同于“美术/文化验收通过”。
- **跨镜头验收**：使用 `film/scripts/cross_shot_horizon_qa.py` 从纯净 1080p 原尺寸渲染复验实际硬切。更换素材、时窗、局部配准、全局相机或文字位置后复验两侧切点。拟合列和真实验收列独立，目标曲线只作参照。几何、正常速度美术、地域文化和发布许可分别记录。
- **化州地域真实性及既有创意例外规则**：
  - 正式选题以 [HUAZHOU-CULTURAL-CATALOG.md](docs/HUAZHOU-CULTURAL-CATALOG.md) 的 35 项化州文化元素为主库，搭配鉴江、罗江、两江交汇与化州城市夜景。真实地点与非遗项目须以可信实物或实地参考核对，严禁拿外地建筑、外地菜式或臆造地标冒充化州风物。
  - **`P06` 跳花棚约束**：当前 `P06.png` 圆形木质展台属于原创摄影布景（非传统仪式道具），其圆弧几何与面部完整性虽可通过技术检查，但在取得化州市文化馆/国家级非遗档案等可信角色实物证据并逐项比对前，**严禁将 `P06` 文化真实性虚假标为通过**，必须保持 `PENDING_VERIFICATION`（`CULTURAL_AUTHENTICITY_PENDING`），正式发布前须关闭核验或替换。
  - **`P07` 化州年例最新创意规则**：依用户明确创意决策与审阅结论，允许保留一个位于圆桌中间偏下区域的“王老古”红色饮料纸箱；前提是**纸箱完整位于共享圆弧下方、不遮挡圆桌远侧边缘、不干扰圆弧测量、不成为宴席压倒性主体、配准后与核心菜品均完整保留、不得增加其他商业包装且不得暗示真实品牌赞助**。保留其 AI 生成属性，正式公开发布前须另行核对商业标识与合规问题，不得因允许保留纸箱而自动将其全部文化/发布合规项标为通过。
- **费用与外部生成积分授权规范**：
  - 未经用户明确授权，严禁调用任何收费图像、视频或音频生成 API；严禁将本地 `reference/` 视频或未公开素材上传至外部服务。
  - 使用 Codex 官方浏览器集成操作 Google Flow 时，不得绕过登录、MFA、CAPTCHA 或平台权限限制，严禁安装第三方 Cookie 桥接插件或未审 MCP 服务。
  - **任何消耗外部生成积分（如 Google Flow 视频生成、付费超分辨率）或批量生产素材的操作前，必须展示实际模型、分辨率、时长、候选数与当期页面实测积分消耗并取得用户明确授权**（历史余额记录仅作参考，不可当作当前实测余额）。
  - 所有外部生成任务必须在本地 `reports/` 保留真实记录：模型名称、完整提示词、输入素材 SHA-256、实际积分消耗、原始输出文件路径、解码校验及验收状态。
- **专项模块提前说明原则**：涉及中文动态排版、复杂水墨 Shader、三维器物序列、原创配乐同步、多批次调度或最终发布质检等非最小化能力扩展时，必须先输出缺口审计与专项开发方案（明确对应镜头、实现方案、输入输出、负责 Agent 及验收标准），经用户确认后再行开发。

## 3. 正式 36 镜头生产工作流

1. **分镜与时间轴锁定**：以 `film/data/film.config.json`、`film/data/shotlist.json` 和 `film/scripts/build_timeline.py` 为唯一时间轴真值。六个主题章节依次播放，开篇归入山水化州，落版归入今日化州。镜头 ID 作为稳定素材标识，播放顺序以时间轴为准。全片 36 镜、720 帧、24.000 秒，30 FPS。
2. **分批参考与生产任务单**：每批先落实真实参考照片与物理圆弧载体，静帧及首帧交由 `ChatGPT Image`，视频交由 `Google Flow`。依现有实帧量测和取景测试决定重制范围，每个换源镜头都复验实际入片首尾及所涉及的全部切点。
3. **动态帧率与时序锁定**：`P03` 等 24 FPS 动态素材须经 `TemporalHorizonLock`、`MotionStabilityAnalyzer` 与 `minterpolate` 30 FPS 对照验证无重影/畸变后再入片。
4. **预演与正式合成双轨验证**：未齐备全部正式素材前，使用 `director-animatic.tsx` 同时提供 **纯净观看版**（`DirectorAnimaticV3`，不含任何调试文字/占位标签）与 **外置顶栏诊断版**（`DirectorAnimaticV3Diagnostic`）核对节奏与高留白统一感；仅当全量 36 镜通过几何、视觉、文化、排版安全与许可五重门禁，方可执行 `HorizonFilm` 1080p 最终渲染与发行质检。

### 静态母版与后续动态生产

- Codex 使用原生 ChatGPT Image 完成必要静图、修图与动作关键帧，普通图像制作由 Codex 直接执行。静态母版和正式混合媒介各自登记，先逐镜审查实际无字图片与带字渲染，再验收实际首尾及全部 35 处静态硬切。实体、几何、文化、铭文和目视结论独立记录。
- 36 镜实际图片、真实几何、35 处切点、目视构图、文化、排字与无占位七项门禁齐备后，统一编码一次完整静态审阅版。局部修改仅重新导出关联图片及切点证据。真实轮廓以硬切连接，禁用遮罩、闪白、叠化与模糊过渡掩饰错位。
- 用户明确确认 `IMAGE_LOCK` 后才进入新增 Google Flow 动态生产，并按批次核对新生成费用与授权。优先复用有效动态，遇到失败先检查实际入片时窗、运动约束和相关关键帧。全部动作及实际动态切点达到 `MOTION_LOCK` 后才统一渲染新的混合媒介正片。

### 静态优先的长期生产顺序

工作母版可逐镜推进。原始候选为 `CANDIDATE`，通过当下单镜验收的文件另记 `SHOT_QUALIFIED`，实际入表另记 `WORKING_MASTER_SELECTED`。摄影和地域形制达标的改进版可先采用并继续验收邻接切点。仍在复核的工作暂用图须明确标注缺项。只有用户确认后的全片资产才标记 `FINAL_IMAGE_LOCKED`。

单镜回归基准为 `6ab481b01fd988929465506a11dbe4be8be8236a` 的 S11、S02、S13、S29、S21、S31、S16、S19 及 C12–C17。保护源图与输入指纹、配准、物理边缘、铭文、首中末帧和未来动作空间。若相邻切点确有必要，先以独立候选验证两侧真实首末帧，再决定是否入表。新增合格镜头可另存带指纹的回归记录。

`IMAGE_LOCK` 在静态验收期间记为 `PENDING_VERIFICATION`。七项门禁、审片编码和实际解码切点复验全部通过，且登记审片文件与设计、时间轴指纹后，才进入 `PENDING_DIRECTOR_APPROVAL`。文化形制与发行许可分别记录。

非核心题材经过一次针对性的资料核对仍缺足够实物证据时，可在同章节、同播放位和同帧长内换为有更可靠化州实物依据的对象。保留历史 S 编号、旧源和替换因由。化橘红、拖罗饼、牛杂、香油鸡、糖水、跳花棚、年例须保留。圆弧几何须服从真实物理边缘，不以杜撰设施换取数值。

静态 `N23 / S26` 的唯一“王老古”纸箱采用日常整箱比例，与相邻的主要菜盘比较尺度。纸箱和主要菜盘需在首、末帧完整保留，保持前景同桌互动及中远景有人吃席。

1. 图像生成、修图与关键帧由主力 Agent 自主完成，不把普通生图任务转交用户手动操作。
2. 静态母版与正式混合媒介资产分别登记，互不覆盖。
3. 先用真实参考与物理边缘生产 36 镜静态母版，再验收单镜圆弧，再做 35 处相邻切点，最后统一渲染一次静态审阅版。
4. 禁止每修少量图片就重渲整片；局部修改只重出关联图片与切点证据。
5. 36 镜实际图片、真实几何、35 处切点、目视构图、文化、排字与无占位七项门禁齐备前，不编码完整静态审阅版。
6. `IMAGE_LOCK` 必须经用户导演审片确认，Agent 不得自行宣布通过。
7. 未完成 `IMAGE_LOCK` 前不启动新增 Google Flow 动态生成，不消耗视频积分。
8. 已有有效动态视频优先复用；动态失败先调整选段、运动约束与关键帧，不随意推翻已确认的静态母版。
9. 全部动态素材及实际动态切点达到 `MOTION_LOCK` 后，才统一渲染完整混合媒介正片。
10. 禁止用叠化、闪白、模糊、圆形遮罩或非等比变形掩盖真实物理轮廓错位。
11. 几何通过不代表文化真实性、导演美术或发行许可通过；四类结论分别记录。
12. 不为增加报告数量或版本数量制造无意义制作工作；未通过的项不得改成 `PASS`。

## 4. 本地研究资料

以下两个本地目录专用于技术研究与视觉对照，默认已被 `.gitignore` 忽略，**严禁提交至远端仓库，也不得设为正式主工程的构建或运行时强制依赖**：

1. **`reference/`（本地参考视频目录）**
   - 存放用户自行下载的参考视频（`.mp4` 等）及实拍参考资料。
   - **禁止自动从外部网站重新下载参考视频**，换设备后应由用户自行提供或恢复本地备份。
   - 严禁直接复用参考视频中的任何画面、文字水印、原始音轨或音效。

2. **`reference-projects/`（本地参考工程资料库）**
   - 仅用于研究结构设计、几何锁定、视频修帧、程序化动画与配乐编排思路；除非明确按对应开源许可摘取并完整保留版权与许可文本，否则不得直接整包复制作为产出。
   - 已登记与锁定的参考工程版本（采集日期：`2026-12-09`）：

| 参考工程 | GitHub 地址 | 本地目录 | 锁定完整 Commit SHA | 分支 | 本地备份 Bundle | 主要许可 |
|---|---|---|---|---|---|---|
| `horizon-montage-generic` | `https://github.com/y-wi/horizon-montage-generic.git` | `reference-projects/horizon-montage-generic` | `8b644a2bdfc210077442a367e963331542b86969` | `main` | `reference-projects/horizon-montage-generic.bundle` | MIT |
| `china` | `https://github.com/zahT3/china.git` | `reference-projects/china` | `8051bd96e34cbc9b0f625d3605fd921e8055bba5` | `main` | `reference-projects/china.bundle` | 代码 MIT；成片/缩略图 CC BY-NC 4.0；文档 CC BY 4.0 |

### 换设备恢复参考工程流程

1. 先检查 `reference-projects/` 是否已存在对应仓库或 `.bundle` 本地备份；若存在完整仓库，先核对 `git -C <dir> status` 与 `rev-parse HEAD`，严禁覆盖已有文件。
2. 若本地存在 `.bundle` 备份，优先验证并从 Bundle 恢复：
   ```powershell
   git -C reference-projects bundle verify horizon-montage-generic.bundle
   git clone reference-projects/horizon-montage-generic.bundle reference-projects/horizon-montage-generic
   git -C reference-projects/horizon-montage-generic checkout 8b644a2bdfc210077442a367e963331542b86969

   git -C reference-projects bundle verify china.bundle
   git clone reference-projects/china.bundle reference-projects/china
   git -C reference-projects/china checkout 8051bd96e34cbc9b0f625d3605fd921e8055bba5
   ```
3. 若无本地备份且远端可访问，使用非 shallow 完整克隆并检出锁定版本。
4. 若因网络或鉴权原因无法获取参考工程，必须在报告中如实记录不可用状态，主工程 `film/` 必须仍可独立正常运行。

## 5. 影片制作硬约束

- **时间轴锁定**：正式成片固定为 **36 镜、24.000 秒、30 FPS、720 帧**（0 基半开区间 `[0, 720)`，包含序章 `S01`、34 个主体镜头 `S02–S35` 与片尾 `S36`）。
- **混合媒介原则**：先验收 36 张摄影级静态母版。后续动态阶段可复用通过核验的历史动态或按批以 Google Flow 制作克制动作。Remotion、FFmpeg、Python 承担本地处理、配准、合成和实帧质检。
- **圆弧几何基准**：画幅 `1920×1080`，基准抛物线 `y(x) = 507.6 + 151.2 × ((x - 960) / 960)²`（`X = 50% W`、`Y = 47% H`、`Sagitta = 14% H`），构图以 [arc-guide.png](film/reference/arc-guide.png) 为准，严禁擅自改写基准线。
- **相机与剪辑语言**：连续全局相机变换（`1.000× → 1.028×`）跨越硬切，禁止每镜独立随机缩放或叠化/闪白转场。单镜可见圆弧 `MAE ≤ 10 px`，单点 `≤ 24 px`，相邻切帧平均差 `≤ 12 px`。

## 6. Git 规范

- 正式工作分支为 `main`，使用正常前向提交与推送，严禁 force push（除非用户另有明确书面授权）。
- 提交标题使用一句清晰的 Conventional Commits（如 `feat: ...`、`fix: ...`、`docs: ...`、`chore: ...`），严禁在提交信息中出现 `phase`、`stage`、`Px`、`T1` 等阶段代号。
- 严禁执行 `git reset --hard`、`git clean -fd` 等破坏性清理命令；严禁提交密钥、环境变量、代理配置、浏览器会话/Cookie、`/reference/`、`/reference-projects/`、`/reports/`、`/film/out/`、`/film/public/videos_raw/`、`/film/public/videos_derived/`、`/film/public/assets_normalized/`、`/film/public/shots_candidates/`、`/film/public/shots_registered/` 或渲染产物。

## 7. 报告与文档规范

- 详细分镜卡片、批次提示词、测量 JSON/CSV、接触表、预演分析及每轮最终报告均保存在本地 `reports/`，默认不入库。
- 长期架构、正式分镜总表、状态台账与可复现配置维护在 `docs/` 与根目录文档。

## 8. 授权与许可证

- 本项目原创代码与配置文件适用根目录 [LICENSE](LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。
- 仓库内包含的上游模板代码、胶片颗粒、开源字体（SIL OFL 1.1）、AI 生成图像、合成音频及本地研究资料分别受各自原始许可与条款约束；根目录 MIT **不自动覆盖或重授权**任何第三方资产。
- 公开仓库必须始终完整保留法律与开源协议要求的版权声明与许可证文件（见 [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md) 与 [film/LICENSE](film/LICENSE)）；现阶段不得删改法定归属信息，暂不增加自愿致谢章节。
