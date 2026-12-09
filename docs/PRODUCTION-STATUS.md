# 生产状态

**当前状态（2026-12-09 VID-001 + DEV-002 实拍与混媒真片验收通过）：已完成新版 `P02`、`P06`、`P07` 源图复验与七镜头试片第三版实测、35 项文化选题库归档、`P03_START.png` 导出，以及通过 Antigravity 官方 Browser Agent 在 Google Flow 生成真实动态素材 `P03_motion.mp4` 并完成全量 `TemporalHorizonLock`、`MotionStabilityAnalyzer` 与 `HUAZHOU-HYBRID-MEDIA-PILOT.mp4`（96 帧 / 3.2 秒）真实混合媒介试片渲染验收。当前 P06 文化真实性维持待核验、P07 视觉/文化仍未通过，24 秒 / 36 镜头正式成片尚未开始批量制作。**

## 1. 基线环境与正式目标

- **设备与环境**：Windows 10/11 x64（`10.0.19045.0`）、Node.js `v24.14.1`、npm `11.11.0`、Remotion `4.0.484`（内置 `<OffthreadVideo>`）、Python `3.12.10`（OpenCV `5.0.0`、NumPy `2.5.3`、Pillow `12.3.0`、SciPy `1.18.1`）、FFmpeg / FFprobe `9.0.2`。
- **正式影片目标**：《化州 · 一城万象》（`HUAZHOU — A WORLD WITHIN`），`1920×1080`、30 FPS、720 帧、24.000 秒、**共 36 个镜头**（1 序章 + 34 文化主体槽位 + 1 片尾），允许混合使用静帧、微动效、程序化动画、确定性 3D 与经授权视频。当前 [film.config.json](../film/data/film.config.json) 与 [shotlist.json](../film/data/shotlist.json) 保持 `planned` 规划态，35 项创意选题库保存于 [HUAZHOU-CULTURAL-CATALOG.md](HUAZHOU-CULTURAL-CATALOG.md)。
- **圆弧几何基线**：已决策保留顶点 `(960, 507.6)`（47.0% H）、两侧下沉 `151.2 px`（14.0% H），[arc-guide.png](../film/reference/arc-guide.png) 未作修改。

## 2. 新版七镜头试片真实复验结果（第三版，`pilot-v3`）

用户更新了 `P02.png`、`P06.png`、`P07.png` 后，已先验证旧指纹自动失效，再以真实物理边界测点重新完成配准与 126 帧（4.200 秒、30 FPS、1920×1080、每镜 18 帧、全局缩放 `1.000×–1.028×`）真片渲染与解码 QA，**几何、视觉、文化真实性三项分别判定**：

| 镜头 | 实测弧平均误差 / 最大误差 | 天空亮度 | 几何结论 | 视觉结论 | 文化真实性结论 | 关键核查说明 |
|---|---:|---:|---|---|---|---|
| P01 化橘红 | 2.8 px / 7.4 px | 0.142 | **PASS** | **PASS** | **PASS** | 绒毛与竹篮后沿清晰，保留复用。 |
| P02 化州拖罗饼 | 5.8 px / 12.9 px | 0.146 | **PASS** | **PASS** | **PASS** | Nano Banana 已成功改为可见椰丝细丝与芝麻馅料，切面完整保留在画内。 |
| P03 化州牛杂 | 3.5 px / 6.9 px | 0.085 | **PASS** | **PASS** | **PASS** | 清汤、牛肚、牛筋、白萝卜、剪刀与竹签清晰稳定；已导出 `P03_START.png` 供动态生成。 |
| P04 化州香油鸡 | 4.5 px / 10.3 px | 0.188 | **PASS** | **PASS** | **PASS** | 斩件形态、金黄鸡皮与沙姜香油质感合理，白瓷盘沿连续。 |
| P05 化州糖水 | 3.7 px / 10.9 px | 0.439 | **PASS** | **PASS** | **PASS** | 已按正式决策接受当前红枣莲子百合类糖水版本。 |
| P06 跳花棚 | 4.2 px / 21.1 px | 0.155 | **PASS** | **PASS** | **PENDING_VERIFICATION** | 新版以圆形木质展台后沿承接共享圆弧，4 具面具全位于台沿以下，无遮挡截断；展台属于原创展示布景而非传统道具，且当前工作区尚无化州跳花棚角色级实物参考图，故文化真实性维持待核验。 |
| P07 化州年例 | 3.4 px / 7.8 px | 0.074 | **PASS** | **FAIL** | **FAIL** | 周边突出碗筷已清除，红布圆桌后沿已洁净且几何连续；但**桌面正中仍保留带有明显错字“王老古”的红色商业饮料纸箱**，必须清除该商业包装方可通过。 |

**解码帧连续性实测**：帧内最大平均像素差 `0.0015`，切点最小平均像素差 `0.1439`；6 处相邻硬切均值全部 `≤ 12 px`：`P01→P02` `3.9 px`、`P02→P03` `5.0 px`、`P03→P04` `1.7 px`、`P04→P05` `6.0 px`、`P05→P06` `6.1 px`、`P06→P07` `4.0 px`。

## 3. 混合媒介工程能力与真实 Flow 混合试片验收

- **已完成工程模块**：
  - `AssetRegistry`（[assetRegistry.ts](../film/src/assetRegistry.ts)、[asset_registry.py](../film/scripts/asset_registry.py)、[asset-registry.json](../film/data/asset-registry.json)）：支持 `still` / `video` / `procedural` / `sequence` 四类素材，完成真格式识别（PNG vs `JPEG-in-.png`）、SHA-256 绑定与 9 条资产校验；对 `JPEG-in-.png` 在派生目录 `film/public/assets_normalized/` 无损转存，原始文件保持零修改。
  - `MixedMediaRenderer`（[Shot.tsx](../film/src/Shot.tsx)、[ProceduralHorizon.tsx](../film/src/ProceduralHorizon.tsx)、[hybrid-pilot.tsx](../film/src/hybrid-pilot.tsx)）：在保持 `SevenIconsPilot` 与 `HorizonFilm` 零回归的前提下，支持确定性 `<OffthreadVideo>` 裁切播放与时间轴驱动共享圆弧 SVG 场景 `PROC_JIANJIANG`（`鉴江墨韵`），并通过 `tsc --noEmit` 类型检查。
  - `TemporalHorizonLock`（[temporal_horizon_lock.py](../film/scripts/temporal_horizon_lock.py)）与 `MotionStabilityAnalyzer`（[motion_stability_analyzer.py](../film/scripts/motion_stability_analyzer.py)）：通过 7/7 项可控合成测试（[test_mixed_media.py](../film/scripts/test_mixed_media.py)，独立标明 `SYNTHETIC_CONTROLLABLE_TEST`）并已直接用于真实 Flow 视频验收。
- **真实 Google Flow 动态素材验收（VID-001）**：
  - 已通过 Antigravity 官方 Browser Agent（`Veo 3.1 - Lite`、16:9、`720p`、8 秒、1 候选、实际消耗 `10 个点数` / 余额 `1,040`，无付费超分）从 [P03_START.png](../film/out/flow-inputs/P03_START.png) 生成并归档本地原画质文件 `film/public/videos_raw/P03_motion.mp4`（3,806,764 字节、`1280×720` H.264、`24 fps`、190 帧、SHA-256 `a069f8b2ee90c74dc3c28129705bf2daeff57831d85544ec3ee9bfc98601c00f`，带 AAC 音轨但在片中静音）。
  - 全部 190 帧真实量化结果：`TemporalHorizonLock` 测得 `meanRawMaePx = 2.58 px`、`apexYRangePx = 1.03 px`、`sagittaRangePx = 3.47 px`、`usableFrameCount = 190/190`；`MotionStabilityAnalyzer` 判定 **`PASS`**（`duplicateFrameCount = 0`、`periodicCadenceJudder = false`、`medianBgFlow = 0.0071`、`medianRoiFlowP95 = 0.986`、`lockedCameraLocalMotionPreserved = true`）。视觉上仅中后段（约 2.1s 后）锅沿上方有轻微透明水汽，已主动截取极净前段 `[6, 30)`（30 fps 合成帧）入片。
- **真实混合媒介试片验收（`film/out/HUAZHOU-HYBRID-MEDIA-PILOT.mp4`）**：
  - 实测规格：`1920×1080` H.264、30 FPS、96 帧（3.200 秒）、SHA-256 `7954a643e25f4d2b45af8b691cd9edfe7cf829b78cdb5dfa71ca226992ba2ab5`，无黑帧（最小帧亮度 `27.33`），两次独立渲染平均绝对差 `0.6449 px`。
  - 四镜各自中帧全部覆盖 `37/37` 样本点且 `MAE ≤ 5 px`：`P01_STILL (f12)` `2.79 px`、`P03_MOTION (f36)` `3.50 px`、`P04_STILL (f60)` `4.46 px`、`PROC_JIANJIANG (f84)` `4.11 px`。
  - 三处硬切（`[24, 48, 72]`）均值全部 `≤ 4 px`：`P01→P03_MOTION (23/24)` `3.73 px`、`P03_MOTION→P04 (47/48)` `2.22 px`、`P04→PROC_JIANJIANG (71/72)` `3.78 px`；动态镜跨度 `f24→f47` 内弧变化仅 `0.54 px`，汤面微沸保留（帧间均差 `1.746`，同时实测到 24→30 fps 抽取每 5 步约 `0.5` 级轻度保留步，正式片中建议视情况插帧或同帧率适配）。

## 4. 未关闭事项与下一轮工作

1. **清除 `P07` 桌中“王老古”红色商业纸箱**（保留已清理外沿与洁净圆桌构图）。
2. **补充 `P06` 跳花棚面具实物参考图**，核验面具形制后再确认文化真实性。
3. **36 镜头正式分镜与混合媒介配比设计**（待确认后启动其余正式镜头制作与原声配乐，见本地最终报告 H 节）。

## 5. 本地验证证据索引

| 证据内容 | 本地路径（不入库） |
|---|---|
| 本轮混合媒介与真实 Flow 验收报告 | `reports/MIXED-MEDIA-PRODUCTION-QUALIFICATION-FINAL-REPORT.md` |
| Flow 生成台账、时序锁、稳定性及密集对照图 | `reports/flow-vid001/` |
| 真实混合媒介试片 QA 与切帧接触表 | `reports/hybrid-pilot/`、`film/out/HUAZHOU-HYBRID-MEDIA-PILOT.mp4` |
| 第三版七镜头试片接触表与切帧 QA | `reports/pilot-v3/`、`film/out/pilot-registration-sheet.jpg`、`film/out/pilot-cut-boundary-sheet.jpg` |
| 可控合成测试实际输出 JSON | `reports/mixed-media-tests/synthetic-test-results.json` |
| 四部参考短片分析报告（含新增第四部） | `reports/reference-analysis/` |
