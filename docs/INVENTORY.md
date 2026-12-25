# INVENTORY — `D:\Research` 只读盘点与迁移方案

> 盘点日期：2026-12-25 ｜ 方式：只读递归统计（PowerShell `Get-ChildItem -Recurse`），**未移动、未改名、未删除任何原有文件**。
> 大小按逻辑大小估算，单位 MB（1 MB = 1024² B），取 1 位小数；文件数含隐藏文件，不含被忽略的 `.git`。

## 1. 目录总览（顶层）

| 顶层条目 | 类型 | 大小 | 文件数 | 归属 | 处置 |
|---|---|---:|---:|---|---|
| `伪造音频检测/` | 目录 | 7,016.5 MB | 546 | 课题一 + 课题二（asv05） | 保留原位；根目录 `*.py` 与 `reports/` 进 Git（见 §2） |
| `audio_deepfake_detection/` | **junction → `伪造音频检测`** | 7,016.5 MB | 546 | 课题一 + 课题二 | 不重复统计；Git 忽略（`.gitignore` 已忽略 `audio_deepfake_detection`） |
| `audio_deepfake_docs/` | 目录 | 55.8 MB | 384 | 研究笔记、开题稿、文献入口 | 本机保留；**含个人身份信息，不入公开仓库** |
| `speaker_verification/` | 目录 | 4,543.8 MB | 1,060 | 课题二（asv05、官方代码） | `asv05/*.py` 顶层脚本进 Git；`asv05/official/`、数据、得分本机保留 |
| `rawnet2-antispoofing-main/` | 目录 | 590.3 MB | 44 | 课题一（RawNet2 官方代码/配置） | 代码与配置进 Git；权重/缓存忽略 |
| `helmet_detector/` | 目录 | 1,001.3 MB | — | 另一课题（安全帽检测） | 整目录忽略，本机保留 |
| `helmet_detector_backup_20261020/` | 目录 | 1,188.0 MB | — | 另一课题备份 | 整目录忽略 |
| `helmet_detector_yolox_v2/` | 目录 | 8,867.9 MB | 40,492 | 另一课题（YOLOX 二次开发） | 整目录忽略；内含 `.venv` 5,912 MB、`train_outputs` 2,470 MB、`data` 235 MB、嵌套 `.git`（`third_party/YOLOX/.git`） |
| `helmet_detector_yolox_v2.rar` | 压缩包 | 5,163,509,683 B（≈4,924.3 MB） | 1 | 另一课题备份 | 忽略 |
| `开题相关文档/` | 目录 | 14.0 MB | 9 | 开题材料（含姓名/学号） | **隐私，忽略** |
| `硕士开题报告/` | 目录 | 140.7 MB | 216 | 论文稿/图表（含姓名/学号） | **隐私，忽略** |
| `课题报告/` | 目录 | 1.3 MB | 41 | 课程报告/PPT（含姓名/学号） | **隐私，忽略** |
| `语音科研十二课（图解版）/` | 目录 | 3.1 MB | 3 | 课程资料 | 忽略（本机保留） |
| `Projects/` | 目录 | 11.0 MB | — | 杂项工程 | 忽略（未纳入本工作台） |
| `PyCharm_Cache/` | 目录 | 841.0 MB | — | IDE 缓存 | 忽略 |
| `VS_Cache/` | 目录 | 缓存（未单独统计） | — | IDE 缓存 | 忽略 |
| `VS_Projects/` | 目录（空） | 0 | 0 | — | 忽略 |
| `verify_env.py` | 文件 | 小 | 1 | 环境自检脚本 | 可忽略（不进公开仓库） |

小计：`D:\Research` 顶层物理占用约 25 GB 量级；**进入 Git 的轻量资产约 67 个文件、< 10 MB**（`git ls-files` 统计为准，见 `docs/WORKBENCH_ACCEPTANCE.md`）。

## 2. `伪造音频检测/` 明细（仓库 `伪造音频检测/` 的部分跟踪）

| 子项 | 大小 / 数量 | 是否进 Git | 说明 |
|---|---|---|---|
| `baseline_runs/` | 6,907.3 MB / 395 文件 / 27 个 run 目录 | 否（仅索引） | 原始训练现场：权重 `.pth`、逐条分数 CSV、日志。已只读登记到 `experiments/v1/rawnet2_la/`（manifest / metrics / capture） |
| `asv05/` | 4,551.7 MB | 仅顶层 `*.py` | 说话人核验：得分、注册数据、`official/`（含嵌套 `.git`）、`constraint_pilot/` 结果 CSV 本机保留 |
| `pilot_selection/` | 2.6 MB | 否 | 选轮/权重诊断 CSV（`cm_results.csv`、`weight_diagnostic.csv` 等） |
| `practice_20261218_182700/` | 97.0 MB | 否 | 练习/试跑产物 |
| `reports/` | `study1_20261221/` 等 | **是（轻量报告库）** | `build.py`、`RawNet2_report.docx/pdf`、`pages.png`、`detail.png`、`sources.csv`；工作台「图表 / 报告」页只读预览 |
| `check_20261218_180904/` | — | 否 | 早期检查目录 |
| `实验准备/`、`图解素材/` | — | 否 | 素材 |
| `.idea/`、`__pycache__/` | — | 否 | IDE / 字节码缓存 |
| 顶层 `*.py` | 27 个 | **是** | `baseline_rawnet2.py`、`eval_metrics.py`、`train_weighted_bc.py`、`fusion_d0x.py` 等实验脚本 |
| 顶层 `*.png` | 24 个 | 视大小/用途（默认忽略非报告图） | 图件 |
| `dev_new.csv` | 1.6 MB | 否 | 开发集清单/中间文件 |

嵌套 `.git`（`helmet_detector_yolox_v2/third_party/YOLOX/.git`、`speaker_verification/asv05/official/.git`）：均被忽略，不会被当成子模块提交。

## 3. 五类风险与处置

| # | 风险 | 现状 | 处置 |
|---|---|---|---|
| 1 | **数据泄漏**（隐私数据入公开仓库） | 开题稿、报告、论文稿含姓名/学号；`.idea`、`__pycache__`、audit 文本含路径 | `.gitignore` 整体忽略 `开题相关文档/`、`硕士开题报告/`、`课题报告/`、`语音科研十二课（图解版）/`、`audio_deepfake_docs/`、`helmet_detector*`；提交前 `git ls-files` 复核，`check.py` 不含真实路径扫描；`links.json` 仅本机可开 |
| 2 | **标签/数据噪声** | 计数核对 ≠ 逐条解码；`dev_new.csv` 与协议文件并存；AT-ADD 仅核了文件名集合 | 训练只读 `cm_protocols`；`split_audit` 字段记录重叠；新数据先写数据集卡（`agent-kb/params/`）；AT-ADD 仅清单核对、标注"未使用" |
| 3 | **评估口径混乱** | 旧 `metrics.csv` 列名随 run 变化（`dev_EER_percent`/`known_EER_percent`/`A06_EER_percent`）；统一阈值漏检率与分组 EER 混用；dev 被反复选轮 | `manifest.metrics` 统一为 `*_EER_percent`；`validate_audio.py` 强制 0–100、`threshold_source` 禁 test/eval、`seed_count<3` WARN、`per_class` 检查；口径卡 `agent-kb/params/metrics_eer.md`；`docs/CURRENT_STATUS.md` 声明单 seed/单目标边界 |
| 4 | **环境不可复现** | 原实验跑在 conda `rawnet2`（torch 2.7.1+cu128，Python 3.10+）；本机系统 Python 3.14.7 仅装 Pillow；本机原先无 Git；GitHub 依赖代理 | 不把环境装进仓库；`capture.json` 记录 config/metrics/checkpoint 的 SHA-256；`docs/PITFALLS.md` 记录代理/编码/哈希坑；Git 用 PortableGit 2.56.1 + noreply 邮箱；`agent-kb/params/model_rawnet2.md` 写清配置 |
| 5 | **原始资料被误改** | 27 个 legacy run 与 4 个主 run 已冻结；导入脚本只读 | `import_legacy.py` 只读复制到 `experiments/`；`capture.json` 冻结 `metrics_sha256`（改 `metrics.json` 校验即 FAIL，见 `check.py` §4e）；不移动/不改名 `伪造音频检测/`、`speaker_verification/`、`audio_deepfake_docs/`；`docs/AGENT_HANDOFF.md` 要求单写者 |

## 4. 建议目录树（已落地，与原目录并存）

```
D:\Research\                      ← Git 仓库根（main ↔ origin/main）
├─ README.md  AGENTS.md  .gitignore  .gitattributes
├─ docs/                          10 份：CURRENT_STATUS / VERSION_HISTORY / REPO_LAYOUT / RUNS /
│                                  RESEARCH_WORKFLOW / PITFALLS / AGENT_HANDOFF / DECISIONS /
│                                  INVENTORY / WORKBENCH_ACCEPTANCE
├─ cases/research/                工作流 CLI：manifest.template.json、workflow.py、validate_audio.py、
│                                  plot_profiles.py、import_legacy.py、git_status.py、backup.py
├─ experiments/v1/rawnet2_la/     27 个 run 的轻量登记（manifest / metrics / capture / figures 2 个主 run）
├─ registry/                      index.json、figures.json、runs/*.json（workflow.py sync 生成）
├─ agent-kb/                      params/（4 张）、literature/（3 张 LIT + _TEMPLATE）、notes/、check_kb.py
├─ dashboard-local/               server.py、research.py、check.py、links.json、extras.js、
│                                  start.cmd、start.sh、static/{index.html, app.js, style.css}
├─ 伪造音频检测/                  ← 原有目录，原位保留（根 *.py、reports/ 进 Git）
├─ speaker_verification/          ← 原有目录，原位保留（asv05/*.py 进 Git）
├─ rawnet2-antispoofing-main/     ← 原有目录，原位保留（代码/配置进 Git）
└─ 其余（helmet_*、audio_deepfake_docs、开题稿…） ← 原位保留，Git 忽略
```

原则：**原有目录一律不搬**，新结构全部是新增目录；对旧资料的唯一动作是"只读复制/登记"到 `experiments/`。

## 5. 多 Agent 方案（对应 `AGENTS.md`）

| 角色 | 负责范围 | 唯一写者目录 |
|---|---|---|
| 协调者 | 状态页、决策、任务拆分 | `docs/CURRENT_STATUS.md`、`docs/DECISIONS.md` |
| 数据/评估 Agent | 数据清单、划分哈希、指标口径 | `agent-kb/params/asvspoof2019_la.md`、`metrics_eer.md` |
| 实验 Agent | 跑实验、冻结 capture | `experiments/v1/<study>/<run-id>/` |
| 文献 Agent | 文献卡、研究首页缺口 | `agent-kb/literature/**`、`agent-kb/notes/**` |
| 架构/工具 Agent | 工作台、脚本、验收 | `cases/research/**`、`dashboard-local/**`、`docs/WORKBENCH_ACCEPTANCE.md` |
| 审阅/复现 Agent | 只读校验、挑错 | 无写权（问题记入 `docs/PITFALLS.md` 或交接） |

协作规范：接手先读 `AGENTS.md` → `docs/CURRENT_STATUS.md` → `docs/AGENT_HANDOFF.md`；同一文件同一时间只有一个 Agent 写；收工在 `docs/AGENT_HANDOFF.md` 末尾追加。

## 6. 工作台方案（`dashboard-local/`）

- 形态：Python 标准库 `ThreadingHTTPServer`，仅 `127.0.0.1:18762`，只读 GET，拒绝 POST/PUT/DELETE/PATCH（405）。
- 数据：`registry/runs/*.json`（缺失时兜底扫 `experiments/v1`）+ `experiments/` 下 manifest/metrics/csv/figures + `agent-kb/` + `伪造音频检测/reports/`。
- 前端：`static/index.html` + `style.css` + `app.js`（原生 JS，SVG 自绘图表，无 CDN）；`extras.js` 放节点树/待办/页面说明。
- 安全：静态与图件路径白名单 + `..`/symlink 拒绝；本地链接由 `links.json` 明确列白名单（`D:\Research`、`D:\RawNetData`、`E:\ResearchData`）。
- 启动：双击 `start.cmd`（先 `server.py --check`，失败 pause 显示原因）；验收：`python dashboard-local/check.py` + 截图见 `docs/WORKBENCH_ACCEPTANCE.md`。

## 7. 对应提示词包 P0–P8

| 阶段 | 要求 | 落地 |
|---|---|---|
| P0 | 只读盘点、迁移方案 | 本文件 §1–§4 |
| P1 | Git 仓库、忽略规则 | `git init`、`.gitignore`、`.gitattributes`、`docs/DECISIONS.md` |
| P2 | 文档八件套 + 状态页 | `docs/` 10 份 + `README.md` + `AGENTS.md` |
| P3 | 多 Agent 协议与红线 | `AGENTS.md`（六角色单写者、十条红线） |
| P4 | 实验登记与校验（manifest 28 字段） | `cases/research/workflow.py`、`validate_audio.py`、`manifest.template.json` |
| P5 | legacy 导入与图件 | `import_legacy.py`（27 runs）、`plot_profiles.py`（2 个主 run 出图，带 provenance） |
| P6 | 文献库与知识库 | `agent-kb/`（3 LIT + 4 参数卡 + 研究首页 + `check_kb.py`） |
| P7 | 本地只读工作台 | `dashboard-local/`（见 §6） |
| P8 | 发布前检查与推送 | `docs/WORKBENCH_ACCEPTANCE.md` 全部命令 PASS 后 commit + push 到 `origin/main` |