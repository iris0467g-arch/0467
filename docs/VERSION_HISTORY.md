# VERSION_HISTORY — 版本变更记录

> 语义化版本 `vMAJOR.MINOR.PATCH`。稳定版才在 Git 打附注标签；未验收的长跑/试验不打标签。
> 每条写清：版本代表什么、新增/变更、验收依据、对应提交或标签。

## v0.1.0 — 2026-12-25 工作台初始版（仓库骨架 + 本地工作台）

**代表什么**：把 `D:\Research` 从「散落的研究资料」变成可交接、可复核、可推送的科研工作台；不改变任何实验结论。

**新增**
- 仓库根：`README.md`、`AGENTS.md`、`.gitignore`、`.gitattributes`，关联远端 `iris0467g-arch/0467`（`main`）。
- `docs/`：`CURRENT_STATUS.md`、`VERSION_HISTORY.md`、`REPO_LAYOUT.md`、`RUNS.md`、`RESEARCH_WORKFLOW.md`、`PITFALLS.md`、`AGENT_HANDOFF.md`、`DECISIONS.md`、`INVENTORY.md`、`WORKBENCH_ACCEPTANCE.md`。
- `cases/research/`：`manifest.template.json`、`workflow.py`（init / inspect / capture / validate / sync）、`validate_audio.py`、`plot_profiles.py`、`git_status.py`、`backup.py`、`import_legacy.py`。
- `experiments/v1/rawnet2_la/`：27 个既有 `baseline_runs` run 的只读登记（manifest / metrics / capture）。
- `registry/runs/`：工作台使用的轻量索引（`workflow.py sync` 生成）。
- `agent-kb/`：数据集卡、指标卡、模型卡、3 张文献卡（LIT）、研究首页、`check_kb.py`。
- `dashboard-local/`：`server.py`（只读回环）、`research.py`、`check.py`、`links.json`、`extras.js`、`start.cmd`、`start.sh`、`static/`（无 CDN 前端）。

**变更**
- `README.md` 由 GitHub 初始占位（`# 0467`）替换为完整项目入口。
- 2026-12-18 至 12-23 的历史实验（RawNet2 基线、各留出组、加权 B/C、联合核验）原样保留在 `伪造音频检测/`、`speaker_verification/`、`audio_deepfake_docs/`，不移动、不改名。

**不进仓库**
- 数据集、权重、逐条分数 CSV、虚拟环境、缓存、含个人身份信息的论文稿（见 `docs/REPO_LAYOUT.md` 第 3 节）。

**验收依据**
- `python -I -B dashboard-local/server.py --check` PASS
- `python -I -B dashboard-local/check.py` PASS（含坏 manifest 容错）
- `python agent-kb/check_kb.py` PASS
- `python cases/research/workflow.py validate <run>` 对示例 run PASS
- 记录见 `docs/WORKBENCH_ACCEPTANCE.md`。

## v0 — 2026-12-18 ~ 2026-12-23 前工作台时期（历史，未打标签）

**代表什么**：研究本身的前期探索，全部在 `伪造音频检测/`、`speaker_verification/`、`audio_deepfake_docs/` 中完成，未纳入 Git。

| 日期 | 里程碑 | 关键结果 |
|---|---|---|
| 2026-12-18 | RawNet2 首轮 1 epoch 试跑 | dev EER 12.6382%（历史对照，不作结论） |
| 2026-12-18 | 完整六类 5 轮基线；留出 A06 5 轮基线 | 完整 dev EER 2.08%；留出组 A06 EER 39.40% |
| 2026-12-19 | 等量六类对照 | A01–A05 6.72%，A06 9.42% |
| 2026-12-19 ~ 21 | 辅助评分、加权 B/C、选轮敏感性、分说话人评估 | 未稳定超过原始留出基线，暂停扩训 |
| 2026-12-21 | 指定说话人核验：联合判决、双约束预实验 | 手工收紧其他真人误接后伪造误接回升；属事后分析 |

**注意**：v0 时期未做 Git 版本管理，`code_commit`、`config_sha256` 等字段在导入时为 `null` 或由导入脚本补算（`config_sha256` 为 `run.json` 的 SHA-256），并在 `manifest.json` 的 `notes` 中标注 `legacy`。