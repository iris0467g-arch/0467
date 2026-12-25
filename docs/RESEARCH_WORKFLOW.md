# RESEARCH_WORKFLOW — 日常使用手册

> 每天开工 5 分钟照做；新会话只发第 4 节的短提示词，不要重贴整套规则。

## 1. 每天开始

1. 看 `docs/CURRENT_STATUS.md` 第 1–3 节：当前基线是什么、有没有在跑、下一步是什么。
2. 看 `docs/AGENT_HANDOFF.md` 最后 1–3 条：上一个 Agent 做到哪、留了什么坑。
3. `git status` 看有没有未提交改动；有别人的改动不要动。
4. 打开工作台看全局：`dashboard-local\start.cmd` → <http://127.0.0.1:18762>。

## 2. 状态页怎么维护

- `docs/CURRENT_STATUS.md` 是**唯一状态页**，只由协调者写。
- 只写四件事：**当前基线 / 正在跑 / 下一步 / 已知问题**；历史进 `docs/VERSION_HISTORY.md`。
- 所有数字必须带证据路径（run 目录或文档）；口径变了要更新「指标口径」而不是改旧数字。

## 3. 工作台怎么用

| 页面 | 看什么 | 数据来源 |
|---|---|---|
| 首页 | 状态摘要、最近 runs、主指标趋势、待办 | `registry/runs/`、`dashboard-local/extras.js` |
| 研究节点树 | 任务 → 阶段 → run 的状态（已归档/进行中/待启动） | `extras.js` 的任务树 + registry |
| 实验列表 | run-id、任务、数据集、模型、主指标、状态、seed 数 | `registry/runs/` |
| 运行详情 | 配置、数据划分、指标表、逐轮曲线、provenance、产物 SHA | `experiments/v1/.../manifest.json`、`metrics.json`、`capture.json`、`metrics.csv` |
| 运行对比 | 只允许同一 `split_protocol`/`split_hash` 的 run 对齐；不同 split 红色警告 | 同上 |
| 图表/报告库 | 图件预览、报告入口 | `experiments/**/figures`、`registry/figures.json` |
| 文献/笔记 | LIT 编号、标题、DOI、关联 run | `agent-kb/literature/*/README.md` |
| 本地链接 | 白名单文件/文件夹，只在本机打开 | `dashboard-local/links.json` |

刷新：训练/登记后跑 `python cases/research/workflow.py sync`，网页刷新即可看到新 run。

工作台是**只读**的：不提供写入、不执行命令、不下载任意文件。改数据请改文件后重新 `sync`。

## 4. 日常短提示词（每个新会话只发这一段）

### 4.1 新 Agent / 新会话接手
```
先读 AGENTS.md、docs/CURRENT_STATUS.md、docs/AGENT_HANDOFF.md 和 docs/DECISIONS.md，再读你负责的 run manifest 与最近报告。先只读核对：当前分支、最近提交、未提交文件、父 run、数据 split、指标口径。确认后只做我指定的一个任务；结束后把交接写到 docs/AGENT_HANDOFF.md，并报告改动文件、验证命令、阻塞。
```

### 4.2 协调者 Agent
```
你是协调者。只读检查各 Agent 的分支/交接记录，更新 docs/CURRENT_STATUS.md 与 docs/DECISIONS.md；不直接改实验代码或原始数据。检查每个待合并分支：是否只改了自己拥有的文件、是否带 run-id 与证据、是否通过 validate/check。冲突时先停下说明，不覆盖别人改动。
```

### 4.3 实验 Agent
```
你是实验 Agent，只负责本次 run。开始前读 AGENTS.md、docs/RUNS.md、数据集卡与同任务最近 run；核对 GPU/CPU、依赖、数据 split hash。用 workflow.py init 新建独立 run-id，不改旧 run；训练后 capture、validate，把 metrics.json、日志、checkpoint SHA、错误分析写入 run 目录。只报真实数字；失败也保留现场并写原因。不要碰 test 调参。
```

### 4.4 文献 Agent
```
你是文献 Agent。按 LIT 编号建立文献卡与参数卡，只写原文能核实的字段；未报告写「未报告」，DOI/作者/期刊必须核对。把与本项目 run 相关的对照点写入 agent-kb/params/，不要复制大段原文。输出：新增/修改的文献编号、证据页码、待确认项。
```

### 4.5 审稿 Agent
```
你是独立审稿 Agent，不修改代码和数据。按以下清单审查本次 run 或报告：数据泄漏、test 调参、seed 数、指标口径、基线公平性、消融是否单变量、图表是否与数据一致、结论是否超出证据、复现命令是否可执行。输出「问题分级（阻断/重要/建议）+ 证据位置 + 最小修复建议」，不要泛泛而谈。
```

### 4.6 图表/报告 Agent
```
你是图表/报告 Agent。所有图必须从 run 的真实 CSV/JSON 生成，禁止手填数字；输出 PNG+PDF+脚本+provenance.json。报告按 docs/RUNS.md 的模板写，数字旁标注来源 run-id，区分「文献值/本次实验/推断」。完成后自己核对：图中数值与 metrics.json 是否一致、单位是否正确、误差棒/seed 是否标注。
```

## 5. 文献库使用

- 编号：`LIT-<第一作者姓><年份>-<短主题>`，例 `LIT-Tak2021-RawNet2`。
- 目录：`agent-kb/literature/<编号>/`，至少 `README.md`（元信息 + 与本项目关系）、`params.md`（参数卡）、可选 `paper.md`（笔记/译本，不复制大段受版权保护原文）。
- 写完运行 `python agent-kb/check_kb.py`。

## 6. 备份

- 每天/每次长跑前：`python cases/research/backup.py --check` 看关键目录是否在位；`python cases/research/backup.py --manifest` 生成 SHA-256 清单到 `exports/backup_manifest_<日期>.txt`（本地，不进 Git）。
- 每周：`python cases/research/backup.py --bundle` 用 `git bundle` 备份全历史到 `D:\Research_Backups\`（不进仓库）。
- 数据原件、checkpoint、完整日志**不依赖 Git**：单独拷贝到移动硬盘/网盘，清单随备份保存。

## 7. 发布节奏

- 每天：commit 到自己的 `agent/<role>/<task-id>` 分支。
- 每个任务结束：协调者审核 → 合并 `main` → `git push origin main`。
- 只有验收全过的稳定节点才打标签（`vX.Y.Z`），并在 `docs/VERSION_HISTORY.md` 写验收依据。