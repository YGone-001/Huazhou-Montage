# 生产状态

**当前状态（2026-12-10 方案 A 城市形象正片重构 · 阶段 1 工程交付）：依据新参考片 `reference/mmexport1796873387826.mp4`（《衡阳》）与《赣州》的深度分析，已完成《化州 · 一城万象》从“偏重美食探店/吃席”向“千年橘州城市形象大片（方案 A）”的战略重定位。阶段 1 在 `0` Google Flow 积分消耗下（账户余额维持 `1,010`）完成了新版 36 镜 / 720 帧时间轴、居中弧形双语铭文引擎（`ArcInscription` 11/11 全 1080p 安全通过）、5 个确定性程序化场景及 `DirectorAnimaticV3`（1080p 纯净与诊断双轨）实机渲染。当前 16 镜真实/程序化画面已就位，尚待阶段 2 补齐 20 镜免费静帧与地标实地核验、阶段 3 少而精动态视频点睛与配乐合成。**

## 1. 环境与工程回归基线

- **可移植工程状态**：全仓脚本坚持 `Path(__file__).resolve()` 相对路径；`python film/scripts/build_timeline.py` 精确输出 `36` 镜 / `720` 帧 / `24.000s`（`@ 30 FPS`）。
- **静态检查与回归测试**：
  - `npm --prefix film run typecheck`（`tsc --noEmit`）通过（exit `0`）。
  - `npm --prefix film run test:mixed-media` 通过 **`7/7`** 可控合成测试（`TemporalHorizonLock` + `MotionStabilityAnalyzer`）。
- **圆弧几何基线**：严格锁定 `1920×1080` 顶点 `(960, 507.6)`（`47.0% H`）、弓高 `151.2 px`（`14.0% H`）、连续全局缩放 `1.000× → 1.028×`。

## 2. 参考片重新定位证据与方案 A 阶段 1 交付

- **新参考片分析证据**：[mmexport1796873387826/REPOSITIONING-ANALYSIS.md](../reports/reference-analysis/mmexport1796873387826/REPOSITIONING-ANALYSIS.md)（实测 `1920×1080`、`30 FPS`、`604 帧`、`20.133s`、`39 镜 / 38 次硬切`、`cut_density = 1.887/s`、中位 `0.333s`、鼓点中位同步差 `58.4 ms`、饮食类占比仅 `12.8%`）。
- **方案 A 阶段 1 新增工程能力**：
  - [ArcInscription.tsx](../film/src/ArcInscription.tsx)：基于平行二次贝塞尔 `<textPath>` 实现“紧贴圆弧上方居中弯曲双语铭文”与片尾 `ArcSweepOverlay` 共享圆弧扫光特效。
  - [ProceduralHorizon.tsx](../film/src/ProceduralHorizon.tsx)：扩展 5 组确定性程序化高美感场景——`xuegong_blueprint`（`S06` 学宫棂星蓝图）、`baimei_ink`（`S18` 白梅水墨）、`lingnan_woodblock`（`S28` 岭南套色木刻）、`citrus_gold_flow`（`S31` 炽金流纹）、`dawn_reveal`（`S35` 破云晨晖预演）。
  - [PlanAStage.tsx](../film/src/PlanAStage.tsx)：统一驱动 `HorizonFilm` 与 `DirectorAnimaticV3`，无任何代码重复。
- **`1080p` 弧形铭文安全校验（[verify_arc_inscriptions_1080p.py](../film/scripts/verify_arc_inscriptions_1080p.py)）**：
  - 对全片四种铭文角色与明暗背景代表帧（`S01, S02, S05, S06, S12, S13, S18, S22, S31, S35, S36`）实测：**`11/11 PASS`**，全部实现 **`pixelsBelowArc = 0`**，最小垂直安全间距实测 **`39.34 px – 59.48 px`**（全部 `≥ 32.0 px`），视觉接触表 [arc_inscription_qa_sheet.jpg](../reports/plan-a/arc_inscription_qa_sheet.jpg) 目视确认清晰无切字。
- **方案 A 导演预演 V3 渲染证据（30 FPS / 720 帧 / 24.000 秒）**：
  - 纯净观看版：`film/out/HUAZHOU-DIRECTOR-ANIMATIC-V3.mp4`（`1920×1080`，`16,275,597` 字节，`SHA-256: c05378726f7b879dd22b02aaf0d3160f283c8d169fdab403cfb2cb1477128371`）
  - 外置顶栏诊断版：`film/out/HUAZHOU-DIRECTOR-ANIMATIC-V3-DIAGNOSTIC.mp4`（`1920×1140`，`14,518,489` 字节，`SHA-256: 7237ece8b0bb9991fc829570be6613a311935d17fecdd504dee3e1068583bf92`）
  - 实片提取 36 镜接触表已通过人工目视审片（`reports/plan-a/director_animatic_v3_contact_sheet.jpg`）。

## 3. 已归档与复用资产统计

- **阶段 1 已真实/程序化接入（`16/36` 镜）**：
  - 直接复用既有实景与静帧/动态（`11` 个资产映射为 `12` 个槽位）：`S01`（`S09_MOTION`）、`S02`（`P03_MOTION`）、`S03`（`S03`）、`S04`（`S02_MOTION`）、`S05`（`P01_V2_ENV`）、`S12`（`S18`）、`S13`（`P04`）、`S16`（`P02_V2_ENV`）、`S19`（`P05`）、`S22`（`S21_MOTION`）、`S33`（`S34`）以及 `S36` 片尾（`S34` + `ArcSweepOverlay`）。
  - 本轮新增确定性程序化场景（`5` 镜）：`S06`、`S18`、`S28`、`S31`、`S35`（`PROC_DAWN_REVEAL` 预演）。
- **归档至《化州烟火专题》的候选文件（未删除、未占用本片点额度）**：
  - 生活化厨房/街市动作首帧 `S10_v7_action.jpg`、`S15_v2_action.jpg`、`S17_v4_action.jpg`、`S25_v5_living_banquet.jpg` 及其 `1080p` 导出均保留于 `film/public/shots_candidates/` 与 `film/out/flow-inputs/`，用于后续另立《化州烟火专题》影片项目时直接调用。
  - `P06`（跳花棚，缺少文物级面具比对）与 `P07`（桌面餐席）本轮均不强行纳入方案 A 正片。

## 4. 待推进事项（阶段 2 → 阶段 3）

1. **阶段 2（`0` 点数，`Nano Banana 3` 分两批补齐 `20` 镜静帧与底图）**：重点检索化州实地参考图后，按高留白标准生成热带农业公园、龙湾瀑布、炭焙七爪橘红、宝山塔、橘红茶、化州鼓楼（宽幅重拍）、化橘红博览馆、南山寺、柑村红砖拱、黑底簸箕炊、木偶戏金冠、鉴江大桥、禾楼金鼓、年例红灯阵、化州站、南药科技、文光塔（宽幅白昼与夜景）及罗江洲头。
2. **既有地标真实性复验**：补充 `S03/S04/S12/S22/S33` 的实地写真核对，关闭 `PENDING_VERIFICATION`。
3. **阶段 3（视频与声音终结）**：待 36 镜底图全员验收后，一次性申请 `50–80` 点数（当前余额 `1,010` 点）生成关键动态镜头并制作切点同步原创配乐与终版 `HorizonFilm` 1080p 渲染。
