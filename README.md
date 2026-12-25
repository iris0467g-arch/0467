# 伪语音检测与指定说话人核验 · 科研工作台

个人科研项目（西安理工大学 · 印刷包装与数字媒体学院 · 研究生课题）的本地资料管理与多 Agent 协作仓库：
围绕 **AI 生成语音检测** 与 **指定说话人身份核验** 两项任务，把代码、实验登记、报告、图件、文献卡和本地工作台放在同一套目录规范里。

- 远端仓库：<https://github.com/iris0467g-arch/0467>（默认分支 `main`）
- 本地根目录：`D:\Research`（本文件即仓库根 README）
- 当前状态入口：[docs/CURRENT_STATUS.md](docs/CURRENT_STATUS.md)
- 目录地图：[docs/REPO_LAYOUT.md](docs/REPO_LAYOUT.md)
- 新 Agent 接手：[AGENTS.md](AGENTS.md) → [docs/CURRENT_STATUS.md](docs/CURRENT_STATUS.md) → [docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md) → [docs/DECISIONS.md](docs/DECISIONS.md)

> 本仓库 **只收轻量资产**：源码、文档、manifest / registry 索引、报告、图件、检查脚本。
> 数据集、模型权重、原始分数 CSV、虚拟环境、含姓名/学号的论文稿一律只留本机（规则见 `.gitignore`，说明见 `docs/REPO_LAYOUT.md`）。

## 目录入口

| 路径 | 放什么 | 进 Git |
|---|---|---|
| `docs/` | 状态页、版本历史、目录地图、运行手册、踩坑、交接、决策、盘点、验收 | 是 |
| `AGENTS.md` | 多 Agent 协作协议与红线 | 是 |
| `cases/research/` | 实验登记/校验/绘图/备份 CLI 与 manifest 模板 | 是 |
| `experiments/v1/<study>/<run-id>/` | 每个 run 的轻量登记（manifest / metrics / capture） | 是 |
| `registry/` | 工作台读取的轻量索引（由脚本生成） | 是 |
| `agent-kb/` | 数据集卡、指标卡、模型卡、文献卡（LIT 编号）、研究笔记 | 是 |
| `dashboard-local/` | 零依赖本地工作台（Python 标准库 + 静态前端） | 是 |
| `伪造音频检测/` | 音频检测实验脚本（根目录 `*.py`）与 `reports/` 轻量报告 | 部分 |
| `speaker_verification/asv05/` | 说话人核验顶层脚本（`*.py`） | 部分 |
| `rawnet2-antispoofing-main/` | RawNet2 官方代码与配置 | 部分 |
| `audio_deepfake_docs/`、`开题相关文档/`、`硕士开题报告/`、`课题报告/`、`语音科研十二课（图解版）/` | 研究笔记与论文稿（含个人身份信息） | 否（本机） |
| `伪造音频检测/baseline_runs/`、`speaker_verification/asv05/official/` 等 | 权重、逐条分数、训练输出、官方仓库 | 否（本机） |
| `helmet_detector*`、`audio_deepfake_detection`（junction） | 另一课题 / 目录联接 | 否（本机） |

完整说明见 [docs/REPO_LAYOUT.md](docs/REPO_LAYOUT.md)。

## 如何跑一个实验（登记 → 训练 → 捕获 → 校验）

```powershell
# 1) 新建 run 目录（拒绝复用已存在的 run-id）
python cases/research/workflow.py init rawnet2_la holdout_A01_seed7 --title "留出 A01 / seed 7"

# 2) 训练（脚本按原有方式运行，产物写进该 run 目录）

# 3) 只读查看 run 目录摘要
python cases/research/workflow.py inspect experiments/v1/rawnet2_la/holdout_A01_seed7

# 4) 冻结实际配置、指标、产物 SHA-256，并写 capture.json
python cases/research/workflow.py capture experiments/v1/rawnet2_la/holdout_A01_seed7 --state 已完成

# 5) 数值验收（PASS / WARN / FAIL 与原因）
python cases/research/workflow.py validate experiments/v1/rawnet2_la/holdout_A01_seed7
python cases/research/validate_audio.py experiments/v1/rawnet2_la/holdout_A01_seed7

# 6) 刷新工作台索引
python cases/research/workflow.py sync
```

字段与验收口径见 [docs/RUNS.md](docs/RUNS.md)、[docs/PITFALLS.md](docs/PITFALLS.md)。

## 如何启动本地工作台

```powershell
# Windows：双击 dashboard-local\start.cmd，或：
python -I -B dashboard-local\server.py --check   # 只做完整性检查
python -I -B dashboard-local\server.py           # 启动，默认 http://127.0.0.1:18762
python -I -B dashboard-local\check.py            # 静态检查 + 坏数据容错检查
```

浏览器打开 `http://127.0.0.1:18762`。工作台只读、只监听回环地址、零第三方依赖、无 CDN。
验收记录：[docs/WORKBENCH_ACCEPTANCE.md](docs/WORKBENCH_ACCEPTANCE.md)。

## 研究基线（速览）

| 项目 | 值 |
|---|---|
| 任务一 | AI 生成语音检测（ASVspoof 2019 LA，16 kHz，单通道） |
| 模型 | RawNet2（随机初始化，`models/model_config_RawNet2.yaml`） |
| 主指标 | 等错误率 EER（%），分 A01–A06 组与合并 EER；辅助看固定误拒下的漏检率 |
| 数据 | train 25,380 / dev 24,844（真 2,548 + 六类伪造各 3,716）/ eval 71,237（保留不调参） |
| 已有关键结果 | 完整基线第 5 轮 dev EER 2.08%；留出 A06 的 A06 EER 39.40%；等量六类 A06 EER 9.42% |
| 任务二 | 指定说话人核验（ECAPA-TDNN + 注册模板 + 与真实性联合判决） |

细节与证据路径见 [docs/CURRENT_STATUS.md](docs/CURRENT_STATUS.md) 与 [docs/INVENTORY.md](docs/INVENTORY.md)。