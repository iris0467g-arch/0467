# AGENTS.md — 多 Agent 协作协议（本仓库唯一权威规则）

> 任何 Agent（人或 AI）在本仓库执行任务前，必须先读完本文件、`docs/CURRENT_STATUS.md`、`docs/AGENT_HANDOFF.md` 末尾 3 条、`docs/DECISIONS.md` 末尾 3 条。
> 规则冲突时：**本文件 > docs/RUNS.md > 具体任务说明**。不确定就停下来问协调者，不要猜测。

## 1. 项目一句话

在 `D:\Research` 管理「AI 生成语音检测（ASVspoof 2019 LA / RawNet2）」与「指定说话人身份核验（ECAPA-TDNN）」两项研究的代码、实验登记、报告、图件、文献卡与本地工作台，并把轻量资产同步到 GitHub（`origin/main`）。

## 2. 角色与文件所有权（单写者原则）

| 角色 | 负责 | 独占写权限（同一时间只有该角色能写） |
|---|---|---|
| 协调者 Coordinator | 调度、合并、状态页、决策日志、版本号、标签 | `docs/CURRENT_STATUS.md`、`docs/DECISIONS.md`、`docs/VERSION_HISTORY.md`、`AGENTS.md`、`docs/AGENT_HANDOFF.md`（审核） |
| 数据 / 评估 Agent | 数据审计、划分协议、泄漏检查、评估口径 | `agent-kb/params/dataset_*.md`、`agent-kb/params/metric_*.md`、`experiments/**/split_*` |
| 实验 Agent | 跑训练/评估、登记 run、capture、写 metrics | `experiments/v1/<study>/<run-id>/`（自己创建的 run）、对应 `registry/` 条目由脚本生成 |
| 文献 Agent | 文献卡、参数卡、研究首页 | `agent-kb/literature/**`、`agent-kb/notes/**`、`agent-kb/params/model_*.md` |
| 图表 / 报告 Agent | 图、报告、provenance | `experiments/**/figures/**`、`reports/**`（新报告）、`docs/REPORT_*.md` |
| 审稿 Agent | 独立挑错，不改代码与数据 | `docs/REVIEW_<日期>_<主题>.md` |
| 架构 / 工具 Agent | 工作台、脚本、CI 式检查 | `cases/research/**`、`dashboard-local/**`、`docs/WORKBENCH_ACCEPTANCE.md`、`docs/RUNS.md`、`docs/PITFALLS.md`、`docs/REPO_LAYOUT.md` |

- **同一文件同一时间只允许一个 Agent 写**；写前先读最新版本（`git diff` / 文件 mtime）。
- 跨所有权修改：先在自己的分支写好补丁或说明，交给对应角色或协调者，不直接改别人拥有的文件。
- 协调者是**唯一**可以合并到 `main`、改 `CURRENT_STATUS.md`、打标签的人。

## 3. 分支、提交与合并

- 分支命名：`agent/<role>/<task-id>`，例：`agent/exp/holdout-a01-seed7`、`agent/lit/lit-tak2021-rawnet2`。
- 提交信息前缀：
  - `feat(audio):` 新功能/新脚本
  - `fix(audio):` 修 bug（不改实验结论）
  - `docs:` 文档 / 状态页 / 知识库
  - `exp:` 实验登记、manifest、metrics、capture
  - `chore:` 忽略规则、工具链
- 一次提交只做一件事；只暂存明确文件（禁止无脑 `git add -A` 把本机隐私文件带进来）。
- 合并前协调者必查：`git diff --cached --stat`、`git diff --cached --check`、只改了自己拥有的文件、带 run-id 与证据、`workflow.py validate` 与 `dashboard-local/check.py` 通过。
- 发现别人未提交的改动或冲突：**停下，报告协调者**，不覆盖、不 `stash`、不 `reset --hard`。

## 4. 接手与交接（每个任务必须闭环）

1. 接手：读 `AGENTS.md` → `docs/CURRENT_STATUS.md` → `docs/AGENT_HANDOFF.md` → `docs/DECISIONS.md` → 自己负责的 run manifest 与最近报告。
2. 只读核对：当前分支、最近 5 条提交、未提交文件、父 run、数据 split、指标口径。
3. 只做指定的一个任务。结束后必须：
   - 在 `docs/AGENT_HANDOFF.md` 追加一段（模板：`docs/AGENT_HANDOFF.md` 顶部）；
   - 在 `docs/DECISIONS.md` 记录影响口径/目录/流程的决策；
   - 向协调者报告：**改动文件清单 + 验证命令与输出 + 未完成项 / 阻塞**。
4. 证据：任何结论必须能追到 `run-id`、`manifest.json`、`metrics.json/csv`、图件或日志；没有证据写「待验证」，不写「大概」「应该」。

## 5. 实验记录规范（摘要，完整版见 docs/RUNS.md）

- 目录：`experiments/v1/<study>/<run-id>/`，`run-id` 形如 `20261225_101500_<短标签>`，永不复用、永不覆盖旧 run。
- 必填 manifest 字段：`run_id, study, task, hypothesis, parent_run, dataset_name, dataset_version, split_protocol, split_hash, model, pretrained_weights, seed, sample_rate, duration, augmentation, batch_size, epochs, optimizer, lr, loss, threshold, hardware, code_commit, config_sha256, checkpoint_sha256, metrics, status, notes`。
- 状态只用：`待启动 | 进行中 | 已完成 | 已停止 | 失败`。
- 失败 run 保留现场，不删日志、不删目录；状态写 `失败` 并在 `notes` 写偏差与原因。
- 每次 capture 后运行 `python cases/research/workflow.py sync` 刷新 `registry/`。
- 旧版 `伪造音频检测/baseline_runs/<run-id>/` 是历史现场，**只读**；新实验不改旧目录。

## 6. 验收门槛（完成定义）

- 代码类：`python -I -B dashboard-local/server.py --check`、`python -I -B dashboard-local/check.py`、`python agent-kb/check_kb.py` 全部 PASS。
- 实验类：`workflow.py validate <run-dir>` 为 PASS（WARN 需在 handoff 说明原因）；`validate_audio.py` 退出码 0。
- 报告/图表类：数字可追到 `run-id` + `metrics` 文件 + 脚本；图有 PNG + 脚本 + `provenance.json`。
- 提交类：`git status` 干净或只含预期改动；无数据/权重/隐私文件入库。

## 7. 红线（任何情况下不得违反）

1. **原始数据只读**：不覆盖、不删除、不移动 `D:\RawNetData`、`E:\ResearchData` 与 `baseline_runs/` 里的原始文件；需要清洗时另存派生目录并写脚本。
2. **不进 Git**：数据集、checkpoint/权重、大日志、逐条分数 CSV、凭证、个人路径、含姓名/学号的论文稿。
3. **不用 test/eval 调阈值、选模型或早停**；阈值只在 validation/dev 上选，eval 集保留。
4. **不把同一录音 / 同一说话人 / 同一场景切到不同 split**；必须做泄漏检查并写进数据集卡。
5. **不编造**指标、文献、DOI、作者、版本号；没读到写「未报告」，没证据写「待验证」。
6. **不删失败 run**；失败现场是排错依据。
7. **同一文件同一时间只允许一个 Agent 写**；冲突停下报告。
8. **工作台只读**：只监听 `127.0.0.1`，只服务白名单内静态文件与只读 JSON API，网页不能执行命令、不能读任意路径、不能出网。
9. **图表与报告数字必须能追到** `run-id`、metrics 文件与脚本（provenance）。
10. **未通过验收的版本不打稳定标签**；论文中不把初步结果写成最终结论；单 seed / 单目标的结果只能写「预实验」。

## 8. 常见任务入口（短提示词见 docs/RESEARCH_WORKFLOW.md 第 4 节）

- 新实验：`docs/RUNS.md` → `cases/research/workflow.py init ...`
- 数据审计：`agent-kb/params/asvspoof2019_la.md` → 补 `split_hash` 与泄漏检查
- 文献：`agent-kb/literature/LIT-XXXX/`（模板见 `agent-kb/notes/00_研究首页.md`）
- 工作台改动：`dashboard-local/`，改完跑 `check.py` 与 `server.py --check`，更新 `docs/WORKBENCH_ACCEPTANCE.md`
- 发布：跑齐第 6 节全部检查 → 协调者合并 `main` → `git push origin main` → 更新状态页与版本历史