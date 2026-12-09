# Huazhou-Montage 智能体长期协作与制作规范

## 1. 项目定位

《化州 · 一城万象》（`HUAZHOU — A WORLD WITHIN`）是一部面向广东省茂名市化州市的原创城市形象宣传短片，独立制作，最终目标为 **24.000 秒、1920×1080、30 FPS、720 帧、36 个镜头**的高质量成片。

核心原则：**最终真实渲染画面与实际观看效果，优先于代码规模、技术复杂度和自动化比例。** 编译通过、产出 MP4 或单脚本数值通过仅属于技术检查，不能替代目视审片与地域文化真实性验收。

## 2. 开发与制作规范

- **开始前核对上下文**：阅读本文件、[README](README.md)、[生产状态](docs/PRODUCTION-STATUS.md)、[素材与授权清单](docs/ASSET-INVENTORY.md) 及本地 `reports/` 中最新报告，确认当前分支、工作树、HEAD 与本轮交付边界。
- **原始素材保护**：`film/public/shots_raw/` 中由用户提供的原始素材按固定镜头 ID 保存，严禁篡改、覆盖、重命名或删除用户源文件；配准裁剪与天空延展产物写入 `film/public/pilot_shots/` 或 `film/public/shots/`。
- **指纹绑定与强制复验**：人工轮廓测点与 `registration_overrides` 必须绑定原始文件 SHA-256。一旦替换或更新任何源图，旧测点与旧验收结论自动作废，必须重新执行配准、渲染与视觉审片。
- **可复核证据**：所有几何误差、切帧连续性、亮度与音频曲线均须来自真实解码帧与脚本实测输出，严禁伪造测点、调低阈值或将“渲染成功”等同于“美术验收通过”。
- **化州地域真实性**：正式选题以用户提供的 35 项化州代表性文化元素为主库，优先呈现化橘红、化州拖罗饼、化州牛杂、化州香油鸡、化州糖水、跳花棚与化州年例，以及鉴江、罗江、化州学宫、鼓楼、文光塔等本地地标。真实地点与非遗项目须以可信实物或实地参考核对，严禁拿外地建筑、外地菜式、普通傩面具或臆造商标冒充化州风物。
- **费用与数据边界**：未经用户明确授权，严禁调用任何收费图像、视频或音频生成 API；严禁将本地 `reference/` 视频或未公开素材上传至外部服务。
- **Google Flow 协同生产规范**：
  - 需通过浏览器操作 Google Flow 生产或测试动态素材时，**优先使用 Antigravity 官方内置 Browser Agent**（不得绕过登录、MFA、CAPTCHA 或平台权限限制，未经用户批准不得安装第三方插件或 Cookie 桥接 MCP 服务）。
  - 涉及消耗生成积分、付费超分辨率或后续批量动态素材生成前，必须先展示实际模型、分辨率、时长、候选数与积分消耗并取得用户明确授权。
  - 所有外部生成任务必须在本地 `reports/` 保留真实记录：模型名称、完整提示词、输入素材 SHA-256、实际积分消耗、原始输出文件路径、解码校验及验收状态。
  - 严禁访问其他账户数据；严禁将浏览器会话信息、Cookie、Profile 数据或任何认证凭据写入或提交至 Git；Flow 原始下载视频（`film/public/videos_raw/`）及动态派生帧默认保存在本地，不随代码入库。

## 3. 本地研究资料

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
3. 若无本地备份且远端可访问，使用非 shallow 完整克隆并检出锁定版本：
   ```powershell
   git clone https://github.com/y-wi/horizon-montage-generic.git reference-projects/horizon-montage-generic
   git -C reference-projects/horizon-montage-generic checkout 8b644a2bdfc210077442a367e963331542b86969

   git clone https://github.com/zahT3/china.git reference-projects/china
   git -C reference-projects/china checkout 8051bd96e34cbc9b0f625d3605fd921e8055bba5
   ```
4. 若因网络或鉴权原因无法获取参考工程，必须在报告中如实记录不可用状态，主工程 `film/` 必须仍可独立正常运行。

## 4. 影片制作约束

- **时间轴锁定**：正式成片固定为 **36 镜、24.000 秒、30 FPS、720 帧**（0 基帧 `[0, 720)`，含序章、主体文化镜头与片尾）。
- **混合媒介原则**：36 镜允许结合静帧摄影级素材、克制微动效、程序化动画（Canvas / SVG / Shader / Three.js）、确定性 3D 渲染与经授权视频；禁止为了展示技术而增添多余动效。
- **圆弧几何基准**：画幅 1920×1080，当前基准抛物线 `y(x) = 507.6 + 151.2 × ((x - 960) / 960)²`（顶点 47% H、两侧下沉 14% H），构图以 [arc-guide.png](film/reference/arc-guide.png) 为准。任何全局几何调整（如评估 50.5% 弧顶或其他弓高）均须先在隔离目录完成对比实测并获明确决策，禁止擅自改写基准线后宣称优化成功。
- **相机与剪辑语言**：连续全局相机变换跨越硬切，禁止每镜独立随机缩放或叠化/闪白转场。单镜可见圆弧平均误差参考阈值 ≤10 px，单点 ≤24 px，相邻切帧平均差 ≤12 px。

## 5. Git 规范

- 正式工作分支为 `main`。
- 提交标题使用一句清晰的 Conventional Commits（如 `feat: ...`、`fix: ...`、`docs: ...`、`chore: ...`），严禁在提交信息中出现 `phase`、`stage`、`Px`、`T1` 等阶段代号（`P06`、`P07` 等真实镜头 ID 可按需使用）。
- 本轮已由用户明确授权重建唯一根提交并同步远端；**本轮之后恢复正常前向提交，默认严禁 force push**。
- 严禁执行 `git reset --hard`、`git clean -fd` 等破坏性清理命令；禁止提交密钥、环境变量、代理配置、参考视频、`reference-projects/`、`reports/` 或渲染产物。

## 6. 报告与文档规范

- 详细参考分析、逐镜测量 JSON/CSV、接触表、实验对比图、临时计划及每轮最终报告（如 `reports/INDEPENDENT-PRODUCTION-REBASELINE-FINAL-REPORT.md`）均保存在本地 `reports/`，默认不入库。
- 长期架构、状态台账与可复现规范维护在 `docs/` 与根目录文档（`README.md`、`AGENTS.md`、`CREATIVE-BRIEF.md`、`THIRD-PARTY-LICENSES.md`）。
- 每次任务收尾前须检查本文件是否需要同步更新，确保约束与工程现状一致。

## 7. 授权与许可证

- 本项目原创代码与配置文件适用根目录 [LICENSE](LICENSE)（MIT License，`Copyright (c) 2026 YGone-001`）。
- 仓库内包含的上游模板代码、胶片颗粒、开源字体（SIL OFL 1.1）、AI 生成图像、合成音频及本地研究资料分别受各自原始许可与条款约束；根目录 MIT **不自动覆盖或重授权**任何第三方资产。
- 公开仓库必须始终完整保留法律与开源协议要求的版权声明与许可证文件（见 [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md) 与 [film/LICENSE](film/LICENSE)）；外部致谢可在公开发布时继续完善，但现阶段不得删改法定归属信息。
