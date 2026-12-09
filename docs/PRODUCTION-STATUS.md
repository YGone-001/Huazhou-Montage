# 生产状态

**当前状态（2026-12-09 正式分镜与混媒启动）：已完成新设备迁移恢复、新版 `P07.png` 真实复验（`pilot-v4`）、`P06` 跳花棚非遗档案调研、`P03_motion.mp4` 24→30 FPS 对照实验、正式 36 镜头分镜与 720 帧时间轴锁定、`HorizonFilm` 混合媒介最小化接入，以及第一版 36 镜导演预演 `HUAZHOU-DIRECTOR-ANIMATIC.mp4` 与 Batch-01 生产任务单交付。正式 24 秒全片仍待分批素材生产及文化/合规闭环，严禁将预演视为正式成片。**

## 1. 新设备恢复与环境基线

- **工作目录**：可移植相对路径运行（已清除旧设备 `F:\AI_Project\...` 残留 `.pyc` 缓存；源码与正式配置零硬编码路径）。
- **操作系统与核心工具**：Windows 11 专业版（`10.0.26300`）、Node.js `v20.20.2`、npm `10.8.2`、Remotion `4.0.484`、TypeScript `6.0.3`、Python `3.12.10`（NumPy `2.5.4`、Pillow `12.3.0`、OpenCV `5.1.0`、SciPy `1.18.1`、Matplotlib `3.11.2`）、FFmpeg / FFprobe `9.0.2-full_build`、Chrome `C:\Program Files\Google\Chrome\Application\chrome.exe`。
- **混合媒介回归验证**：`npm run test:mixed-media` 通过 `7/7` 项可控合成测试；`HybridMediaPilot` 双次独立渲染回归复验 `reproducibilityMadPx = 0.2811 px`、4 镜 `MAE = 2.85–4.49 px`、3 处硬切 `2.24–3.86 px`。
- **圆弧几何基线**：锁定 `1920×1080` 顶点 `(960, 507.6)`（47.0% H）、两侧下沉 `151.2 px`（14.0% H），[arc-guide.png](../film/reference/arc-guide.png) 未作修改。

## 2. 七镜头最终复验结果（第四版，`pilot-v4`）

用户更新 `P07.png` 后（`1,691,971` 字节、`JPEG-in-.png`、SHA-256 `0cb26fdf55fa24b7fb185f6330fc77ae0708ad99576d44f1c82a00afcea4eb1e`），已验证旧测点自动失效并重新采样真实红布桌沿，完成 126 帧（4.200 秒、30 FPS、1920×1080）解码 QA 与目视复核：

| 镜头 | 实测弧 MAE / 最大误差 | 天空亮度 | 几何 | 视觉 | 文化 / 发布状态 | 关键核查说明 |
|---|---:|---:|---|---|---|---|
| P01 化橘红 | 2.9 px / 7.4 px | 0.142 | **PASS** | **PASS** | **PASS** | 映射至正式 `S04`，保留复用。 |
| P02 化州拖罗饼 | 5.7 px / 16.9 px | 0.145 | **PASS** | **PASS** | **PASS** | 映射至正式 `S10`，椰丝与芝麻馅清晰。 |
| P03 化州牛杂 | 3.6 px / 6.9 px | 0.085 | **PASS** | **PASS** | **PASS** | 静帧通过；正式 `S12` 复用已验收 `P03_MOTION` 动态素材。 |
| P04 化州香油鸡 | 4.4 px / 10.3 px | 0.188 | **PASS** | **PASS** | **PASS** | 映射至正式 `S15`，保留复用。 |
| P05 化州糖水 | 3.5 px / 9.4 px | 0.439 | **PASS** | **PASS** | **PASS** | 映射至正式 `S17`，保留复用。 |
| P06 跳花棚 | 4.5 px / 21.1 px | 0.155 | **PASS** | **PASS** | **`PENDING_VERIFICATION`** | 已核查国家级非遗档案（2011 `Ⅲ-100`，化州市文化馆保护，36 个樟木彩绘面具/十八科）；因工作区尚缺角色级实物照片比对且木质展台为原创摄影布景，保留 `CULTURAL_AUTHENTICITY_PENDING` 候选入片。 |
| P07 化州年例 | 3.6 px / 7.9 px | 0.073 | **PASS** | **PASS** | **`PENDING_VERIFICATION`** | **依最新创意规则复验**：单个“王老古”红纸箱完整位于圆弧下方中下区域，不遮挡圆桌后沿与核心菜品；几何与视觉通过，AI 生成属性与商业标识合规待公开发布前复核。 |

**相邻硬切连续性（`pilot-v4`，6 处均值全部 `≤ 12 px`）**：`P01→P02` `4.1 px`、`P02→P03` `4.8 px`、`P03→P04` `1.7 px`、`P04→P05` `5.9 px`、`P05→P06` `6.3 px`、`P06→P07` `4.0 px`（其中 `P06→P07` 局部最大差 `28.0 px` 实测位于左右最外端桌沿弧度微差，中心 80% 区域高度对齐、目视无跳变）。

## 3. P03 动态素材 24→30 FPS 对照实验结论

针对 `P03_motion.mp4`（`1280×720`、`24 fps`）前 `2.000s` 在 `[6, 30)` 30 FPS 窗口开展实测对照（未改动原始文件）：

- **方案 A（`fps=30:round=near`）**：耗时 `0.411 s`，存在 `5` 个准停顿步、`stepMadCv = 0.5322`，`MotionStabilityAnalyzer` 判为 `UNSTABLE_OR_DUPLICATED`（`periodic_duplicate_cadence`, `lag = 5.0`）。
- **方案 B（FFmpeg `minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none`）**：耗时 `9.042 s`，消除全部停顿步（`nearHold = 0`、`stepMadCv = 0.1765`），`MotionStabilityAnalyzer` 判为 **`PASS`**，`TemporalHorizonLock` `meanRawMaePx = 2.62 px`、弓高波动 `0.45 px`，3× 局部放大对照确认锅沿、牛肚与剪刀无重影或扭曲。正式成片推荐采用 **方案 B（MCI 30 FPS 派生切片 `[6, 24)`）**。

## 4. 正式 36 镜头分镜与第一版导演预演

- **时间轴与分镜**：[shotlist.json](../film/data/shotlist.json) 与 [timeline.json](../film/data/timeline.json) 已精确锁定 **36 镜 / 720 帧 / 24.000 秒**（`S01` 48f + A 8×30f + B 8×18f + C 8×12f + D 6×8f + E 4×6f + `S36` 120f），混合媒介配比为 **22 静帧 + 6 动态 + 6 程序化 + 2 序列帧**。
- **正式合成最小化接入**：[HorizonFilm.tsx](../film/src/HorizonFilm.tsx)、[camera.ts](../film/src/camera.ts)、[Shot.tsx](../film/src/Shot.tsx) 与 [ProceduralHorizon.tsx](../film/src/ProceduralHorizon.tsx) 已支持 `still` / `video` / `procedural` / `sequence` 及连续全局缩放 `1.000× → 1.028×`。
- **第一版导演预演**：已通过 `director-animatic.tsx` 渲染输出 `film/out/HUAZHOU-DIRECTOR-ANIMATIC.mp4`（`1280×720`、`30 FPS`、精确 `720 帧`、`2,821,278` 字节、SHA-256 `013df2825a6ea3d799154a3d906e34919c3f18238d16d59aa915261e86925e08`），真实嵌入 `P01–P07`、`P03_MOTION`、`PROC_JIANJIANG` 与程序化开/结尾及草稿序列，其余 23 镜清晰标注 `PLACEHOLDER`。

## 5. 下一阶段与未关闭事项

1. **Batch-01 首批 8 镜参考采集与制作**：按 `reports/formal-storyboard/asset-production-batch-01.md` 执行 `S02, S03, S09, S18, S19, S20, S21, S34`（自然两江、历史地标、合江龙舟、城市夜景）。
2. **P06 跳花棚角色实物核验**（或备选真实民俗现场重构）。
3. **P07 商业标识发布合规复核**（公开发布前执行）。
4. **Google Flow 新设备重新登录与积分授权**：上轮记录余额 `1,040` 仅作历史参考，新设备须重新登录后核实实际余额并逐镜授权。
