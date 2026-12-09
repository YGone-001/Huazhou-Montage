# 生产状态

**当前状态（2026-12-10 电影级视觉语言定基与 Batch-01 首批生产验收）：已完成新版电影级视觉规范落地（`docs/VISUAL-DIRECTION.md`）、复杂背景圆弧配准（`complex_horizon_detector.py`）、1080p 弧上文字安全校验（`TypographySafetyQA` 6/6 PASS，`pixelsBelowArc = 0` 且净间距 `39.36–78.64 px ≥ 32 px`）、`P01/P02/P07` 背景氛围精修（`0` 积分）、Batch-01 `6/8` 静帧 + `3` 条 Google Flow `Veo 3.1 - Lite` 动态视频（消耗 `30/60` 授权点数，余额 `1,010`）、8 镜全实景新版视觉试片（Review + Rhythm 双版）及纯净/诊断双轨导演预演 V2。正式全片仍待 `S19/S20` 重构、剩余 17 镜生产及文化/商业合规闭环。**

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

## 4. 正式 36 镜头、Batch-01 生产与新版预演 V2（2026-12-10）

- **时间轴与资产接入**：[shotlist.json](../film/data/shotlist.json) 与 [timeline.json](../film/data/timeline.json) 精确锁定 **36 镜 / 720 帧 / 24.000 秒**；[asset-registry.json](../film/data/asset-registry.json) 已扩展校验至 **21 条资产**，正式时间轴真实接入 **13 个实拍/AI摄影/Flow视频槽位 + 6 个程序化场景 = 19 镜**。
- **`P01 / P02 / P07` 背景氛围精修（Flow `Nano Banana 3`，`0` 点数，保留原图 `P01.png`–`P07.png`）**：
  - `P01_V2_ENV` (`MAE=0.95 px, max=2.70 px`)、 `P02_V2_ENV` (`MAE=0.71 px, max=2.03 px`)、`P07_V2_ENV` (`MAE=0.96 px, max=2.73 px`，严格保留弧下单个“王老古”纸箱及年例菜式) 全部通过几何与目视对比采纳。
- **Batch-01 官方浏览器生产结果（消耗 Flow 视频积分 `30/60` 授权上限，实测余额 `1,040 -> 1,010`）**：
  - **静帧合格 6/8（`0` 点数，`complex_horizon_detector.py`）**：`S02` (`MAE=6.14 px`)、`S03` (`MAE=0.00 px`)、`S09` (`MAE=0.00 px`)、`S18_v2` (`MAE=0.00 px`，零裁顶)、`S21` (`MAE=0.00 px`)、`S34_v3` (`MAE=7.77 px`)。
  - **暂缓 2/8**：`S19_v3`（鼓楼，顶裁 `-107.6 px`，仿真 `MAE=21.74 px`）与 `S20_v3`（文光塔，顶裁 `-310.2 px`，仿真 `MAE=18.29 px`）如实留存候选目录 `shots_candidates/` 标为 `PARTIAL`。
  - **Flow `Veo 3.1 - Lite` 动态视频（各 `10` 点，720p@24fps -> 30fps MCI）**：`S02_MOTION`（`[0,30)` Lab `MAE 8.41→9.81 px`，自然流水）、`S09_MOTION`（`[0,30)` 栏杆稳固、微幅航流）、`S21_MOTION`（`[0,30)` 同步龙舟划桨与水花，全段均值 `8.39 px`），均未发生重影或畸变。
- **文字安全区（`TypographySafetyQA`）**：[Headline.tsx](../film/src/Headline.tsx) 间距 `0.058 × H`，经 [verify_typography_1080p.py](../film/scripts/verify_typography_1080p.py) 对 B/C/D/E 组（`f296–f591`）及 `S36` 片尾（`f645`）实测，全部 **6/6 PASS**（`pixelsBelowArc = 0`、含柔影净间距 `39.36–78.64 px ≥ 32 px`）。
- **本轮渲染交付（保留历史 `HUAZHOU-DIRECTOR-ANIMATIC.mp4` 未改：`2,821,278` B，`013df282...25e08`）**：
  - `film/out/HUAZHOU-VISUAL-DIRECTION-PILOT.mp4`（Review 版：1920×1080 / 30 FPS / 342f / 11.400s / `21,492,098` B / `a8a9eeb957cc772d598cc2dd371966d72be43dd97bcda0913a8f99555c7a8644`）
  - `film/out/HUAZHOU-VISUAL-DIRECTION-PILOT-RHYTHM.mp4`（Rhythm 版：1920×1080 / 30 FPS / 140f / 4.667s / `8,787,675` B / `152413c5aa5de969b89b28363f2e5cd96df5abba7c740f70ba15767be748139c`）
  - `film/out/HUAZHOU-DIRECTOR-ANIMATIC-V2.mp4`（纯净观看版：1280×720 / 30 FPS / 720f / 24.000s / `7,875,202` B / `331f3e27cd527156ff49b8ad12c2d5efbf5541aa1ec8250819dba18be05951b4`）
  - `film/out/HUAZHOU-DIRECTOR-ANIMATIC-V2-DIAGNOSTIC.mp4`（顶栏诊断版：1280×720 / 30 FPS / 720f / 24.000s / `6,422,082` B / `f4c49d9b00ae34d5a78e5864c9243596265806e37a0531746958517e7eeecfe4`）

## 5. 下一阶段与未关闭事项

1. **地标及民俗文化真实性核验**：为 `S02, S03, S09, S18, S19, S20, S21, S34` 及 `P06`（跳花棚）补充实地参考照片逐项比对（当前维持 `PENDING_VERIFICATION`）。
2. **`P07` 商业标识发布合规复核**：公开发布前针对“王老古”纸箱履行合规审查。
3. **Batch-02/03 剩余镜头与音频/序列开发**：补齐 `S19/S20` 宽幅重构及剩余 17 镜实拍/程序化/序列帧素材，并完成原创配乐切点同步与终版 1080p 渲染发行质检。
