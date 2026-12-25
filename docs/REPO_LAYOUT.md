# REPO_LAYOUT — 目录地图

> 根目录：`D:\Research`（Git 仓库根，远端 `iris0467g-arch/0467`，分支 `main`）。
> 原则：**原始资料原位只读；新资产进规范目录；进 Git 的只有轻量资产。**

## 1. 目录树（Git 视角）

```
D:\Research\
├─ README.md                     项目入口（进 Git）
├─ AGENTS.md                     多 Agent 协作协议与红线（进 Git）
├─ .gitignore / .gitattributes   忽略规则与换行（进 Git）
├─ docs/                         文档八件套 + 盘点 + 验收（进 Git）
│  ├─ CURRENT_STATUS.md          唯一状态页
│  ├─ VERSION_HISTORY.md         版本变更
│  ├─ REPO_LAYOUT.md             本文件
│  ├─ RUNS.md                    一次实验从登记到归档
│  ├─ RESEARCH_WORKFLOW.md       日常工作手册 + 各角色短提示词
│  ├─ PITFALLS.md                音频检测常见坑
│  ├─ AGENT_HANDOFF.md           交接日志（追加式）
│  ├─ DECISIONS.md               决策日志
│  ├─ INVENTORY.md               只读盘点结果（P0）
│  └─ WORKBENCH_ACCEPTANCE.md    工作台验收记录
├─ cases/research/               实验工作流 CLI（进 Git）
│  ├─ manifest.template.json     manifest 模板
│  ├─ workflow.py                init / inspect / capture / validate / sync
│  ├─ validate_audio.py          音频实验数值与协议验收
│  ├─ plot_profiles.py           从 run 的 CSV/JSON 画图 + provenance
│  ├─ import_legacy.py           只读导入既有 baseline_runs
│  ├─ git_status.py              仓库状态核对
│  └─ backup.py                  备份与 SHA-256 清单
├─ experiments/v1/               新实验登记（进 Git，只含轻量文件）
│  └─ rawnet2_la/<run-id>/
│     ├─ manifest.json           实验登记（必填字段见 docs/RUNS.md）
│     ├─ metrics.json            指标汇总（由 capture 生成/冻结）
│     └─ capture.json            捕获快照（config / commit / SHA / 指标）
├─ registry/                     工作台轻量索引（进 Git，脚本生成，不手改）
│  └─ runs/<run-id>.json
├─ agent-kb/                     知识库（进 Git）
│  ├─ check_kb.py                编号/缺字段/坏链接/空目录检查
│  ├─ params/                    数据集卡、指标卡、模型卡
│  ├─ literature/LIT-xxx/        文献卡（README.md / paper.md / params.md）
│  └─ notes/00_研究首页.md       主题索引、问题、待验证假设
├─ dashboard-local/              本地工作台（进 Git）
│  ├─ server.py                  零依赖只读 HTTP 服务（127.0.0.1:18762）
│  ├─ research.py                数据层：扫描 experiments/ + registry/
│  ├─ check.py                   静态/数据/坏样本检查
│  ├─ links.json                 本机链接白名单（只读）
│  ├─ extras.js                  页面补充说明（任务树、待办）
│  ├─ start.cmd / start.sh       双击/命令行启动器
│  └─ static/                    index.html / app.js / style.css（无 CDN）
│
├─ 伪造音频检测/                  【既有·本机】音频检测实验主体（只读）
│  ├─ *.py                       27 个实验/评估/绘图脚本（进 Git）
│  ├─ reports/study1_20261221/   RawNet2 阶段报告（进 Git，含 docx/pdf/png）
│  ├─ baseline_runs/             27 个历史 run 原始现场：权重、逐条分数、日志（不进 Git）
│  ├─ asv05/、pilot_selection/、实验准备/、图解素材/、*.png、*.csv、*.docx|pdf（不进 Git）
│  └─ __pycache__、.idea（不进 Git）
├─ audio_deepfake_detection      指向 伪造音频检测 的目录联接（不进 Git，勿删）
├─ speaker_verification/         【既有·本机】说话人核验（asv05 顶层 *.py 进 Git，其余不进）
│  └─ asv05/、baseline_runs/     权重、npz、官方仓库 official/（不进 Git）
├─ rawnet2-antispoofing-main/    【既有·本机】RawNet2 官方代码（*.py/yaml/README/LICENSE 进 Git；models/、logs/、*.pt *.txt 不进）
├─ audio_deepfake_docs/          【既有·本机】研究笔记、导航、开题正文、制作材料（不进 Git）
├─ 开题相关文档/ 硕士开题报告/ 课题报告/ 语音科研十二课（图解版）/  （含姓名/学号：不进 Git）
├─ helmet_detector*/             【既有·本机】安全帽检测（另一课题）：代码+数据+权重，整目录不进 Git
├─ PyCharm_Cache/ VS_Cache/ VS_Projects/ Projects/  工具缓存（不进 Git）
└─ verify_env.py                 环境检查小脚本（不进 Git）
```

## 2. 目录职责

| 目录 | 放什么 | 不放什么 |
|---|---|---|
| `docs/` | 规范、状态、决策、交接、盘点、验收 | 实验原始数据、个人论文稿 |
| `cases/research/` | 可复现的 CLI 工具与模板；所有脚本只用 Python 标准库（`plot_profiles.py` 可选 PIL） | 一次性临时脚本（放 `cases/research/tmp/`，已被忽略） |
| `experiments/v1/<study>/<run-id>/` | `manifest.json`、`metrics.json`、`capture.json`、图、小型 CSV（KB 级） | 权重、npz、逐条大分数 CSV、日志原件（留本机） |
| `registry/runs/` | 每个 run 的轻量索引（由 `workflow.py sync` 生成） | 手改内容 |
| `agent-kb/` | 文献卡、数据集卡、指标卡、模型卡、研究笔记 | 大段原文复制、未核对的 DOI |
| `dashboard-local/` | 只读工作台源码与白名单配置 | 任何写操作、外部 CDN、账号凭证 |
| 既有研究目录 | 原始实验现场（只读） | 新实验（新实验一律进 `experiments/v1/`） |

## 3. 进 Git / 不进 Git

### 进 Git
- `docs/`、`cases/research/`、`experiments/v1/`（只含 JSON/小 CSV/图）、`registry/`、`agent-kb/`、`dashboard-local/`、`README.md`、`AGENTS.md`、`.gitignore`、`.gitattributes`。
- 源码：`伪造音频检测/*.py`、`伪造音频检测/reports/**`、`speaker_verification/asv05/*.py`、`rawnet2-antispoofing-main/{*.py,*.yaml,README.md,LICENSE,requirements.txt}`。
- 报告与图件：`伪造音频检测/reports/study1_20261221/`（docx/pdf/png 共约 1.5 MB）。

### 不进 Git（`.gitignore` 强制）
| 类别 | 例子 | 原因 |
|---|---|---|
| 数据集 | `D:\RawNetData\LA`、`E:\ResearchData\AT-ADD`、`helmet_detector*/data` | 体积大、许可限制 |
| 权重 / 数组 | `*.pth *.pt *.ckpt *.onnx *.npz *.npy`、`asv05/part*.npz`、`rawnet2-antispoofing-main/models/`、`rawnet2_mini_checkpoint.pt` | 单个约 100 MB，超出仓库用途 |
| 原始分数 / 大日志 | `baseline_runs/**/dev_*.csv`、`*_scores.csv`、`log.txt`、`eval_CM_scores.txt`、`*.rar`（5 GB） | 体积大，可由 run 目录本机复现 |
| 虚拟环境 / 缓存 | `.venv/`、`__pycache__/`、`.idea/`、`node_modules/`、`PyCharm_Cache/`、`VS_Cache/` | 环境产物 |
| 个人身份材料 | `开题相关文档/`、`硕士开题报告/`、`课题报告/`、`语音科研十二课（图解版）/`、`audio_deepfake_docs/` | 公开仓库，含姓名/学号/未发表稿 |
| 另一课题 | `helmet_detector*/` | 领域不同、含数据与视频 |
| 目录联接 | `audio_deepfake_detection/` | junction，Git 不跟踪 |

> 判断口诀：**换一台电脑 clone 下来还能看懂、还能跑检查脚本的，进 Git；几十 MB 以上或涉及个人身份的，留本机。**

## 4. 本机路径约定（脚本与文档统一用词）

- 资料根：`D:\Research`
- 音频检测主目录：`D:\Research\伪造音频检测`（旧文档里的 `audio_deepfake_detection` 是它的 junction，等价）
- 研究笔记：`D:\Research\audio_deepfake_docs`（只读，只在 `dashboard-local/links.json` 本机链接里出现）
- 数据集：`D:\RawNetData\LA`（ASVspoof 2019 LA）、`E:\ResearchData\AT-ADD`（外部数据，暂未使用）
- Python：系统 `python`（3.14）；实验训练用 conda `rawnet2` 环境（Python 3.10，PyTorch 2.7.1+cu128，CUDA）
- 工作台：`http://127.0.0.1:18762`（不占用 18761）