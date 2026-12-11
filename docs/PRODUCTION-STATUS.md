# 生产状态

## 六章摄影分镜重建

2026-12-11，正式顺序更新为山水化州、南药之乡、舌尖化州、非遗烟火、古城文脉、今日化州。帧数依次为 144、72、144、114、102、144，合计 720。S 编号与历史素材保留，N 编号标记当前播放位。分镜见 [FORMAL-STORYBOARD.md](FORMAL-STORYBOARD.md)。

当前工作版已有 36 张独立 1080p 底图，历史对照已退出工作播序。东方红村金月湖与笪桥黄瓜干已替换原题材。经一轮资料核对，王家拳、村BA、罗安堡、化州站与鉴江一号也已接入原播放位。工作暂用图、单镜达标和导演锁定分别登记。

按实际首中末帧和 35 处实际边界复验，素材覆盖及无占位门禁通过。摄影、实体几何、相邻切点、地域形制及铭文的全片门禁仍开放。工作图和输入指纹见 [静态母版登记](../film/data/static-visual-master.json)，逐镜和切点证据在本地 `reports/static-visual-master/`。完整静态审片未编码，`IMAGE_LOCK = PENDING_VERIFICATION`。新增 Google Flow 调用与积分均为 0。

原 8 张合格底图和 C12–C17 的全部基准证据已复验一致。C02 晨曦切石龙山的实际首尾帧平均差 5.24 px，C08 化橘红采摘切传统炮制的实际首尾帧平均差 3.77 px，两处顶点与弓高均通过。C11 化橘红茶切清汤牛杂的原工作图弓高差 29.28 px，仍需关闭。晨曦、石龙山、化橘红采摘、化橘红传统炮制和化州学宫石栏构件采用新底图。化州年例沿用现有整箱版本，乡村宴席形制已核验，商业标识发行许可保持 `PENDING_VERIFICATION`。

单镜综合通过 14/36，实际硬切通过 8/35，五处跨章硬切仍开放。新图五张达到单镜综合要求并纳入 Git，另五张用于本地工作版。完整恢复还依赖 23 镜的本地图或派生输入。逐镜状态、实物来源和恢复指纹见本地验收报告及台账。

## 历史记录 · 上一轮静态母版验收

2026-12-11，按导演意见将原来分散的五个美食镜头排成连续段落，山水、南药、古建非遗与现代城市也各自成段。正式构建与独立静态审阅使用同一重排时间轴。稳定镜头 ID、原始媒介映射、每镜时长、片头片尾及 720 帧总长保留。

本地已建立 36 镜静态审阅图和配准台账，当前状态 `IMAGE_LOCK = PENDING_VERIFICATION`。本轮仅运行单帧渲染，完整静态审片、动态生产、音乐和发行均尚未启用。

2026-12-11 复验结果：36/36 镜有真实 1920×1080 母版，零占位；单镜真实圆弧 `14` 通过 / `19` 待复核 / `3` 失败（`S02`、`S13`、`S19`）；35 处静态切点 `1` 通过 / `23` 失败 / `11` 待复核；构图 `10` 通过 / `26` 待复核；文化 `8` 通过 / `28` 待核验；铭文 `9` 通过 / `23` 待复核 / `4` 失败（`S03`、`S13`、`S30`、`S34`）。七项门禁仍为 `2/7`，`render` 被拒绝，`HUAZHOU-STATIC-VISUAL-MASTER.mp4` 未生成。详细逐镜数据见 `reports/static-visual-master/static-shot-qa.json` 与 `static-cut-qa.json`，总报告见 `reports/FULL-STORYBOARD-IMAGE-PRODUCTION-AND-STATIC-VISUAL-LOCK-FINAL-REPORT.md`。

本轮用 Trae 内置浏览器的 Gemini 图像页实际生成 2 张 `S26` 年例灯阵候选（Nano Banana 3，`2720×1530` JPEG）。两张候选的灯笼顶缘弓高分别为 `102.5 px` 与 `189.7 px`，均未达到 `151.2 px` 基准，未进入正式母版。完整提示词、SHA-256、实测数据与网页端无法上传参考图的限制记录在 `reports/static-visual-master/S26-NANOBANANA-RECORD.md`。Google Flow 调用 `0` 次、积分 `0`。

工程回归：`npm --prefix film run typecheck` 通过；交叉镜头 13 项、混合媒介 7/7、静态母版 5 项测试通过。


在本地候选与历史动态素材齐备时，从仓库根目录执行以下步骤。

```powershell
python film/scripts/static_visual_master.py prepare
python film/scripts/static_visual_master.py make-stills
python film/scripts/static_visual_master.py make-boundary-titles
python film/scripts/static_visual_master.py audit
```

单镜修改可给两个 still 子命令传入 `--shot Sxx`，再按该镜首尾及相邻切点复核。肉眼切点判定与两帧 SHA-256 绑定，源变化后自动回到待复核。

`render` 子命令要求七项静态门禁同时通过。完整视频编码并实际解码复验全部切点后，方可登记 `PENDING_DIRECTOR_APPROVAL`。导演看过审片文件并明确确认后，才可锁定图片母版。Google Flow 仍需批次实时报价和独立授权。

## V7 视觉预演与圆弧复验

2026-12-10，Codex 接管工程与素材生产。当前仓库确有 `CrossShotHorizonQA` 可执行实现，配准自动分支统一采用源像素曲率除以目标曲率。预演 S02 使用已核验的 30 FPS MCI 文件，保留 24 FPS 原片及独立指纹。S29 如实登记为静帧。程序化资产版本号与源码 SHA-256 分开存储。

V7 自主制作并接入 S07 连续果园坡肩、S26 年例灯阵局部编辑，保留 S27 河茂铁路钢轮意象及三段动态饮食动作。三个 MP4 为本地纯净版、诊断版和无字版，沿用锁定的 36 镜和 720 帧。逐帧复核定位 35/35 真实硬切。实体几何目前 1 处通过、3 处超标、31 处待复核，几何通过的 C27 仍待正常速度美术验收。地标与民俗形制继续独立核对，成片发行验收开放。

从仓库根目录复验：

```powershell
python film/scripts/asset_registry.py --check
npm --prefix film run test:cross-shot
```

V7 的 `physical-horizons.json` 和切点编号绑定 `16cea642f006db3f22dd4e44e79481d566853dfc` 的时间轴与真实输出指纹。V7 复验使用该提交的时间轴。重排后的切点使用独立静态台账。

## V6 专项交接核对

2026-12-10 从 V5 源提交 `b0404de7da06e3556e6209c26de5b191315108c1` 重新解码原片，复现全部 35 处硬切。V5 的切帧审阅记录为 19 处明显失配及 16 处待核验。原专项报告已丢失，当前检出未恢复 `CrossShotHorizonQA` 及原先的 V6 工程候选。后续测量继续以真实主边缘和正常速度审片为验收依据。

S27 的旧图为归属未证的多孔桥。新试片采用 ChatGPT Image 生成的铁路车轮轮缘微距来表达河茂铁路题材，保留为本地审片候选。C27 轮缘接木刻主色带明显改善，C26 年例灯火接轮缘仍失配。S27 候选的 10 帧铭文均在弧上，最小测得净距 44.69 px。全片 35 处实体圆弧验收及其余地域核验仍开放。详细记录见本地 `reports/V6-VISUAL-PRODUCTION-AND-MATCH-CUT-CLOSURE-FINAL-REPORT.md`。

本轮静帧与动作首帧采用 ChatGPT Image。若最终复核判定现有动态素材需重制，Google Flow 按新批次核准候选数、重试上限与实际积分报价。

**当前状态（2026-12-10 方案 A 城市形象正片 · 第 3 阶段 7 镜动态视频生产与混合媒介 V5 交付）：经用户明确授权（基础 `70` 点 / 上限 `110` 点），已通过内置浏览器 `Google Flow → Veo 3.1 - Lite` 完成 `S08, S09, S13, S16, S19, S34, S35` 共 7 条动态镜头生产与质检；其中 `S19` 因初次生成偏离原构图（`f0_mae = 90.86`）触发 1 次定向重制并通过复测（`f0_mae = 3.94`），累计实际消耗 `80` 积分（账户实时余额 `930` 点）。全片现已拥有 `11` 镜 `30 FPS MCI` 真实动态视频 + `4` 镜确定性程序化场景 + `21` 镜高清底图（`36/36` 无占位），通过 `20/20` 项 `1080p` `ArcInscription` 安全检验并完成 `HUAZHOU-DIRECTOR-ANIMATIC-V5.mp4`（`1920×1080` / `720` 帧 / `24.000s`）渲染与片内动态逐镜核验。正式终版成片（`HorizonFilm`）仍未宣布完成，尚待地标文化真伪核验关闭、原创配乐/拟音编排与最终混音发行。**

## 1. 环境与工程回归基线

- **可移植工程状态**：全仓脚本坚持 `Path(__file__).resolve()` 相对路径；`python film/scripts/build_timeline.py` 精确输出 `36` 镜 / `720` 帧 / `24.000s`（`@ 30 FPS`）。
- **静态检查与回归测试**：
  - `npm --prefix film run typecheck`（`tsc --noEmit`）通过（exit `0`）。
  - `npm --prefix film run test:mixed-media` 通过 **`7/7`** 可控合成测试（`TemporalHorizonLock` + `MotionStabilityAnalyzer`）。
- **第 3 阶段自动化质检工具链**：[qualify_plan_a_stage3.py](../film/scripts/qualify_plan_a_stage3.py) 对全部 `24.0 FPS` 原片及 `30.0 FPS MCI` 派生视频自动完成 `ffprobe`、首帧匹配误差（`f0_mae`）、`Lab` 圆弧漂移统计、`MotionStabilityAnalyzer` 及 `12` 帧动作历程接触表导出。

## 2. 第 3 阶段动态生产与 `Animatic V5` 实测结果

- **Flow 生成与积分台账（`Veo 3.1 - Lite` · `16:9` · `720p 原始尺寸` · `x1`）**：
  - 清理 Flow 在线回收站 7 张旧上传图：`0` 积分。
  - 第 1 批（`S13, S16, S19_v1`）：`30` 积分；第 2 批（`S08, S09, S34, S35`）：`40` 积分；`S19_v2` 定向重制：`10` 积分。总计 **`80`** 积分，当前账户余额 **`930`** 点。
  - 详尽生成记录、提示词与全部 SHA-256 保存在本地 [STAGE3-FLOW-PRODUCTION-REPORT.md](../reports/plan-a/STAGE3-FLOW-PRODUCTION-REPORT.md)。
- **精选动作峰值区间与质量门槛**：
  - `S08`（`PA_S08_MOTION`）：`[24, 72)` 瀑布持续倾泻；`f0_mae = 8.08`、`dup = 0`、`medianBgFlow = 0.0017`。
  - `S09`（`PA_S09_MOTION`）：`[64, 120)` 古法七爪炭焙微烟；`stab30 = PASS`、`Lab MAE = 1.69px`、`dy = 3.69px`。
  - `S13`（`PA_S13_MOTION`）：`[50, 90)` 金黄香油倾泻淋鸡；`f0_mae = 3.57`、盘沿 `Lab dy = 2.58px`。
  - `S16`（`PA_S16_MOTION`）：`[64, 108)` 手艺手掰酥皮椰丝（严格裁除 `f ≥ 149` 抬起失稳段）；`f0_mae = 4.37`、`dup = 0`。
  - `S19`（`PA_S19_MOTION`）：`[50, 95)` v2 左侧执勺椰奶注汤（淘汰 `f0_mae = 90.86` 的 v1）；`f0_mae = 3.94`、`dup = 0`。
  - `S34`（`PA_S34_MOTION`）：`[96, 126)` 文光塔夜景江波微光；`f0_mae = 3.72`、`dup = 0`、`medianBgFlow = 0.0036`。
  - `S35`（`PA_S35_MOTION`）：`[114, 214)`（100 帧充足覆盖 `76` 帧 F 组揭晓）破云晨晖云海流动；`f0_mae = 2.42`、`Lab dy = 6.09px`。
- **`1080p` `ArcInscription` 与 `HUAZHOU-DIRECTOR-ANIMATIC-V5.mp4` 验证**：
  - `verify_arc_inscriptions_1080p.py`：**`20/20 PASS`**（`pixelsBelowArc = 0`、`minClearancePx = 39.34 px – 386.49 px`），[arc_inscription_qa_sheet.jpg](../reports/plan-a/arc_inscription_qa_sheet.jpg) 目视确认清晰。
  - V5 成片路径：`film/out/HUAZHOU-DIRECTOR-ANIMATIC-V5.mp4`（`h264`，`1920×1080`，`30/1 FPS`，`720` 帧，`24.000000s`，`30,932,400` 字节，`SHA-256: 06fd49bdff798c0d5b00b4366c990687458b34d151cba3edaedfce221b65712f`）。
  - 从 V5 直接解码 7 镜首中末三帧实测帧差全部为真实运动（`start→end MAD = 2.18 – 11.89`），已通过 [director_animatic_v5_contact_sheet.jpg](../reports/plan-a/director_animatic_v5_contact_sheet.jpg) 与 [stage3_7videos_infilm_motion_sheet.jpg](../reports/plan-a/stage3_7videos_infilm_motion_sheet.jpg) 目视审片。

## 3. 待推进事项（阶段 4 收官）

1. **地标与非遗实景核验关闭**：针对目前标为 `PENDING_VERIFICATION` 的户外地标、建筑与非遗道具（如化州学宫大成门/泮池、鼓楼、文光塔、南山寺、鉴江大桥、宝山塔等）核对可信实地照片或文化馆档案。
2. **原创音乐、切点节奏与拟音合成**：制作匹配 24.000 秒 / 36 镜加速曲线的原创鼓点配乐与轻量拟音（浇油、酥皮轻响、勺注汤水、瀑布溪流、龙舟鼓），同步 48-620 蒙太奇及 620-720 落版音画。
3. **最终发行质检 (`HorizonFilm`)**：全部文化真实性与音画同步门禁关闭后，执行最终无损音画合成与发行验收。
