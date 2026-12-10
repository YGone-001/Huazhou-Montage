# 生产状态

**当前状态（2026-12-10 方案 A 城市形象正片重构 · 阶段 2 全 36 镜素材与预演 V4 交付）：在 `0` Google Flow 积分消耗下（账户实时余额保持 `1,010` 点），已完成 `S07–S35` 共 20 张缺失静帧与地标底图的 `Nano Banana 3` 免费生成、配准入库，并将用户指定的 `3` 张饮食动作首帧（`S13` 香油鸡、`S16` 拖罗饼、`S19` 糖水）正式接入时间轴。全片 `36/36` 镜已全部由实景图片、已有动态视频或确定性程序化场景驱动（`0` 占位符），通过 `20/20` 项 `1080p` `ArcInscription` 排版安全检查，并完成 1080p `HUAZHOU-DIRECTOR-ANIMATIC-V4.mp4` 实机渲染与 36 镜目视审片。正式 24 秒成片 `HorizonFilm` 尚未最终成片，现等待用户授权阶段 3 `Veo 3.1 - Lite` 动态视频生产积分（7 镜基础 `70` 点 / 上限 `110` 点）。**

## 1. 环境与工程回归基线

- **可移植工程状态**：全仓脚本坚持 `Path(__file__).resolve()` 相对路径；`python film/scripts/build_timeline.py` 精确输出 `36` 镜 / `720` 帧 / `24.000s`（`@ 30 FPS`）。
- **新增配置与脚手架能力**：
  - [ArcInscription.tsx](../film/src/ArcInscription.tsx) 与 [data.ts](../film/src/data.ts)：支持逐镜 `inscriptionLiftPx` 动态垂向避让高塔尖/屋檐/手部动作主体。
  - [register_plan_a_stage2.py](../film/scripts/register_plan_a_stage2.py)：执行阶段 2 20 镜物理圆弧拟合与严格四边 cover 裁切配准，自动导出阶段 3 Flow 首帧。
  - [verify_arc_inscriptions_1080p.py](../film/scripts/verify_arc_inscriptions_1080p.py)：改用单次 `@remotion/bundler` + `@remotion/renderer` 批量渲染校验 `20` 帧（~`78–94s`）。
- **圆弧几何基线**：严格锁定 `1920×1080` 顶点 `(960, 507.6)`（`47.0% H`）、弓高 `151.2 px`（`14.0% H`）、连续全局缩放 `1.000× → 1.028×`。

## 2. 阶段 2 实测结果与预演 V4 交付

- **`20/20` 项 `1080p` `ArcInscription` 安全区实测（[verify_arc_inscriptions_1080p.py](../film/scripts/verify_arc_inscriptions_1080p.py)）**：
  - 覆盖 `S01, S02, S05, S06, S10, S12, S13, S14, S16, S17, S18, S19, S22, S24, S26, S30, S31, S34, S35, S36` 共 **`20`** 个代表帧：`allPass = true`、`pixelsBelowArc = 0`，`minClearancePx = 39.34 px – 386.65 px`（全部 `≥ 32.0 px`）。
  - 通过提高 `S10 (150)`、`S13 (145)`、`S14 (345)`、`S16 (45)`、`S17 (155)`、`S19 (175)`、`S24 (100)`、`S26 (125)`、`S30 (270)`、`S34 (295)` 垂向避让与微调 `S13` 为 `light` 对比度，[arc_inscription_qa_sheet.jpg](../reports/plan-a/arc_inscription_qa_sheet.jpg) 目视确认塔尖、飞檐与手部无文字压线。
- **阶段 2 配准接触表复核**：
  - [stage2_20shots_registration_sheet.jpg](../reports/plan-a/stage2_20shots_registration_sheet.jpg) 目视核实全 20 张 `PA_S*` 配准输出无边缘拉伸（zero edge replication）、无塔尖或建筑飞檐裁切。
- **导演预演 V4 实机渲染（30 FPS / 720 帧 / 24.000 秒）**：
  - 输出：`film/out/HUAZHOU-DIRECTOR-ANIMATIC-V4.mp4`
  - FFprobe 实测：`h264`，`1920×1080`，`30/1 FPS`，精确 `720` 帧，`24.000000s`，`30,356,462` 字节，`SHA-256: 4fbe4508a16ea9a4caf23cf2bd9e988736ce9103d1ec82811cc667d61e8ef98f`。
  - 全 36 镜中点接触表 [director_animatic_v4_contact_sheet.jpg](../reports/plan-a/director_animatic_v4_contact_sheet.jpg) 目视确认 36 镜完整覆盖、全片无占位标签与调试弧线。

## 3. 36 镜实时资产盘点（阶段 2 合拢）

- **全片 `36/36` 槽位均已接入真实或程序化画面**：
  - 既有动态视频复用（`4` 镜）：`S01`（`S09_MOTION`）、`S02`（`P03_MOTION`）、`S04`（`S02_MOTION`）、`S22`（`S21_MOTION`）。
  - 本轮接入饮食动作首帧（`3` 镜）：`S13`（`PA_S13_ACTION` ← `S15_v2_action.jpg`）、`S16`（`PA_S16_ACTION` ← `S10_v7_action.jpg`）、`S19`（`PA_S19_ACTION` ← `S17_v4_action.jpg`）。
  - 阶段 2 新生产高留白静帧与底图（`20` 镜）：`PA_S07`–`PA_S35`（`2720×1530` JPEG，`0` 积分）。
  - 既有静帧复用（`5` 镜位）：`S03`、`S05`（`P01_V2_ENV`）、`S12`（`S18`）、`S33`（`S34`）、`S36`（`S34` + `ArcSweepOverlay`）。
  - 确定性程序化场景（`4` 镜）：`S06`、`S18`、`S28`、`S31`。
- **历史保留与独立归档**：`P01.png`–`P07.png`、`P02_v2_env.jpg`、`S25_v5_living_banquet.jpg` 及历史预演/试片均完整保留；`P06`（跳花棚，缺少文物级面具实证）与 `P07`（年例桌景，合规定格待核）未纳入方案 A 正片。

## 4. 待推进事项（阶段 3）

1. **Google Flow `Veo 3.1 - Lite` 动态视频生产（待授权）**：
   - 待产 `7` 镜首帧已全部导出至 `film/out/flow-inputs/`：用户指定饮食动作 3 镜（`S15_v2_START.png` → `S13`、`S10_v7_START.png` → `S16`、`S17_v4_START.png` → `S19`）+ 城市水景/烟火/夜景/云海 4 镜（`PA_S08_START.png`、`PA_S09_START.png`、`PA_S34_START.png`、`PA_S35_START.png`）。
   - 预估积分：`7 × 10 = 70` 点基础消耗（含最多 4 次重试上限 `110` 点，当前账户可用 `1,010` 点）。
2. **动态入片与最终音画合成**：对 7 条 Flow 动态镜头执行 `TemporalHorizonLock` + `MotionStabilityAnalyzer` + `24→30 FPS MCI` 转换，随后完成地标实地真伪核对（关闭 `PENDING_VERIFICATION`）、原创配乐/拟音与最终 1080p `HorizonFilm` 成片渲染。
