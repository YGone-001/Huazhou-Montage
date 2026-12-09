# 生产状态

**当前状态（2026-12-09 Mixed-Media Production Qualification）：已完成新版 `P02`、`P06`、`P07` 源图复验与七镜头试片第三版实测、35 项文化选题库归档、`P03_START.png` 首帧导出与验证，以及 `AssetRegistry`、`MixedMediaRenderer`、`TemporalHorizonLock`、`MotionStabilityAnalyzer` 工程建设与 7 项可控合成测试；Google Flow 官方 Browser Agent 检查停驻于未登录认证态（`PENDING_INPUT`），真实 `P03_motion.mp4` 尚未入库，混合媒介试片与 24 秒 / 36 镜头正式成片均未完成。**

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

## 3. 混合媒介工程能力与 Google Flow 状态

- **已完成工程模块**：
  - `AssetRegistry`（[assetRegistry.ts](../film/src/assetRegistry.ts)、[asset_registry.py](../film/scripts/asset_registry.py)、[asset-registry.json](../film/data/asset-registry.json)）：支持 `still` / `video` / `procedural` / `sequence` 四类素材，完成真格式识别（PNG vs `JPEG-in-.png`）、SHA-256 绑定与 9 条资产校验；对 `JPEG-in-.png` 在派生目录 `film/public/assets_normalized/` 无损转存，原始文件保持零修改。
  - `MixedMediaRenderer`（[Shot.tsx](../film/src/Shot.tsx)、[ProceduralHorizon.tsx](../film/src/ProceduralHorizon.tsx)、[hybrid-pilot.tsx](../film/src/hybrid-pilot.tsx)）：在保持 `SevenIconsPilot` 与 `HorizonFilm` 零回归的前提下，支持确定性 `<OffthreadVideo>` 裁切播放与时间轴驱动共享圆弧 SVG 场景 `PROC_JIANJIANG`（`鉴江墨韵`），并通过 `tsc --noEmit` 类型检查。
  - `TemporalHorizonLock`（[temporal_horizon_lock.py](../film/scripts/temporal_horizon_lock.py)）与 `MotionStabilityAnalyzer`（[motion_stability_analyzer.py](../film/scripts/motion_stability_analyzer.py)）：实现逐帧弧追踪、Savitzky-Golay 平滑、仅平移+等比缩放安全稳像、阻塞/形变区间剔除、重复帧/冻结/周期性采样卡顿检测及局部微动免疫。
  - **可控合成测试**：[test_mixed_media.py](../film/scripts/test_mixed_media.py) 7/7 项全部通过（覆盖无漂移微动、已知平移、已知缩放、局部遮挡、重复冻结、周期异常采样、SHA-256 失效验证），**仅作为合成技术验证证据，不替代真实视频验收**。
- **P03 首帧与 Google Flow 状态（VID-001）**：
  - 已导出 [P03_START.png](../film/out/flow-inputs/P03_START.png)（1920×1080 PNG，SHA-256 `292297425e537df46c64a6e2c6c4c170536cba5448552f0b8949de8b7c7d8cab`，实测弧 `MAE = 3.485 px`、`Max = 8.368 px`）。
  - 通过 Antigravity 官方 Browser Agent 访问 `https://flow.google.com/` 验证了可用性，但当前内置浏览器会话未登录 Google 账号（跳转 `accounts.google.com` 时依规自动停驻）。因此真实 Flow 动态视频 `film/public/videos_raw/P03_motion.mp4` 与混合媒介成片 `film/out/HUAZHOU-HYBRID-MEDIA-PILOT.mp4` 当前处于 `PENDING_INPUT` 状态。

## 4. 未关闭事项与下一轮工作

1. **清除 `P07` 桌中“王老古”红色商业纸箱**（保留已清理外沿与洁净圆桌构图）。
2. **补充 `P06` 跳花棚面具实物参考图**，核验面具形制后再确认文化真实性。
3. **完成 `P03_motion.mp4` 实拍/AI 动态素材获取与混合媒介真片验收**：用户在内置浏览器登录 Google Flow 授权生成（或手动提供 `film/public/videos_raw/P03_motion.mp4`）后，执行 `TemporalHorizonLock` + `MotionStabilityAnalyzer` 与 `npm --prefix film run hybrid:render` 真实 96 帧渲染验收。
4. **36 镜头正式分镜与混合媒介配比设计**（见本地最终报告 H 节）。

## 5. 本地验证证据索引

| 证据内容 | 本地路径（不入库） |
|---|---|
| 本轮混合媒介与复验最终报告 | `reports/MIXED-MEDIA-PRODUCTION-QUALIFICATION-FINAL-REPORT.md` |
| P03 首帧验证数据、叠图与备用仓库审计 | `reports/flow-vid001/` |
| 第三版七镜头试片接触表与切帧 QA | `reports/pilot-v3/`、`film/out/pilot-registration-sheet.jpg`、`film/out/pilot-cut-boundary-sheet.jpg` |
| 可控合成测试实际输出 JSON | `reports/mixed-media-tests/synthetic-test-results.json` |
| 四部参考短片分析报告（含新增第四部） | `reports/reference-analysis/` |
