# RUNS — 一次音频实验从登记到归档的完整步骤

> 适用于 `experiments/v1/<study>/<run-id>/`。旧 `伪造音频检测/baseline_runs/` 只读，不再新增。
> 工具：`cases/research/workflow.py`、`cases/research/validate_audio.py`、`cases/research/plot_profiles.py`。

## 0. 命名与目录

```
experiments/v1/<study>/<run-id>/
├─ manifest.json      # 登记（唯一事实来源，字段见下）
├─ config.json        # 实际配置快照（可选；有则 capture 冻结）
├─ metrics.json       # 指标汇总（capture 从 metrics.csv / 日志提取或冻结）
├─ capture.json       # 捕获快照（config / commit / seed / SHA / 日志行数）
├─ metrics.csv        # 逐轮指标（训练脚本产出，可选）
├─ log.txt            # 训练日志（可选，KB 级；大日志留本机并只在 manifest 写路径）
└─ figures/           # 图 + provenance.json（由 plot_profiles.py 生成）
```

- `study`：`rawnet2_la`（真假检测·ASVspoof 2019 LA）、`sasv_la`（指定说话人核验）、`atadd_cross`（跨库，预留）。
- `run-id`：`YYYYMMDD_HHMMSS_<短标签>`，例如 `20261226_093000_holdoutA01_seed43`。**永不复用、永不覆盖旧 run。**

## 1. manifest 字段（全部必填，未知写 `null` 并在 notes 说明）

| 字段 | 说明 | 示例 |
|---|---|---|
| `run_id` | 与目录名一致 | `holdout_A06_20261218_213743_969255` |
| `study` | 研究单元 | `rawnet2_la` |
| `task` | 任务 | `audio_deepfake_detection` / `speaker_verification` |
| `hypothesis` | 本次要回答的问题（一句话） | `训练不含 A06 时，A06 的 EER 是多少` |
| `parent_run` | 父 run（复用权重/名单时） | `null` 或 run-id |
| `dataset_name` / `dataset_version` | 数据集与版本 | `ASVspoof2019_LA` / `v1` |
| `split_protocol` | 划分协议文件/说明 | `ASVspoof2019 LA cm_protocols；train 25380 / dev 24844` |
| `split_hash` | 训练/开发名单的 SHA-256（对排序后的 id 列表求哈希） | `null`（legacy 未记录） |
| `model` | 模型名 | `RawNet2` |
| `pretrained_weights` | 预训练权重（随机初始化写 `none (random init)`） | `none (random init)` |
| `seed` | 随机种子 | `42` |
| `sample_rate` | 采样率 Hz | `16000` |
| `duration` | 输入长度（采样点或秒，写明单位） | `64600 samples (4.04 s)` |
| `augmentation` | 数据增广 | `null`（未记录）/ `none` / `RawBoost` |
| `batch_size` / `epochs` / `optimizer` / `lr` / `loss` | 训练超参 | `4` / `5` / `Adam` / `0.0001` / `BCE(class_weights=[1,9])` |
| `threshold` | 判决阈值及来源 | `0.680388（dev bonafide+A01–A05）` |
| `hardware` | 硬件/框架 | `cuda, torch 2.7.1+cu128` |
| `code_commit` | 代码 commit（Git 短 SHA；legacy 写 `null`） | `a1b2c3d` |
| `config_sha256` | `run.json` / `config.json` 的 SHA-256 | 64 位十六进制 |
| `checkpoint_sha256` | 最终 checkpoint 的 SHA-256（无则 `null`） | 64 位十六进制 |
| `metrics` | 指标对象（主指标放前面；含 `seed` 数与 `mean±std` 位置） | `{"dev_EER_percent": 2.0806, ...}` |
| `status` | `待启动` / `进行中` / `已完成` / `已停止` / `失败` | `已完成` |
| `notes` | 备注（legacy、偏差、失败原因、阈值口径） | `legacy import ...` |

模板：`cases/research/manifest.template.json`。

## 2. 操作步骤（新实验）

```powershell
# ① 登记（独占创建 run 目录；已存在则拒绝）
python cases/research/workflow.py init rawnet2_la 20261226_093000_holdoutA01_seed43 --title "留出 A01 / seed 43"

# ② 用编辑器补全 manifest.json（hypothesis / split_protocol / 数据版本等），再开训

# ③ 只读检查目录内容（config、日志尾部、metrics、checkpoint 列表）
python cases/research/workflow.py inspect experiments/v1/rawnet2_la/20261226_093000_holdoutA01_seed43

# ④ 训练结束后冻结现场：回读 config/commit/seed/metrics，计算产物 SHA-256，写 capture.json
python cases/research/workflow.py capture experiments/v1/rawnet2_la/20261226_093000_holdoutA01_seed43 --state 已完成

# ⑤ 验收
python cases/research/workflow.py validate experiments/v1/rawnet2_la/20261226_093000_holdoutA01_seed43
python cases/research/validate_audio.py experiments/v1/rawnet2_la/20261226_093000_holdoutA01_seed43

# ⑥ 刷新工作台索引
python cases/research/workflow.py sync
```

失败也照常 ④：`--state 失败`，保留现场，在 `notes` 写清偏差；不要删目录。

## 3. 验收规则（validate_audio.py）

| 检查 | 级别 | 规则 |
|---|---|---|
| 必填字段 | FAIL | manifest 28 个字段齐全；`run_id` 与目录名一致；`status` 合法 |
| 指标类型/有限值 | FAIL | `metrics` 为对象；数值为 int/float、非 NaN/Inf；EER 在 0–100 之间 |
| 主指标 | FAIL | 至少含 `dev_EER_percent`（或 study 约定的主指标） |
| test 泄漏 | FAIL/WARN | `metrics` 含 `split_audit` 时：train/val/test 的 recording/speaker/scene id 交集必须为空；缺 `split_audit` 给 WARN（legacy） |
| 阈值来源 | FAIL | `threshold_source` 若含 `test`/`eval` 判 FAIL；必须为 `validation` / `dev` |
| 多 seed | WARN | `seed_count` 或 `seeds` 字段少于 3 → WARN（单 seed 只能写「预实验」） |
| per-class | WARN | 缺 `per_class` 指标 → WARN |
| capture 一致 | FAIL | 有 `capture.json` 时，`capture.json.metrics_sha256` 必须与 `metrics.json` 当前 SHA-256 一致（防止捕获后被手改） |
| 退出码 | — | 0=全 PASS；2=有 WARN；3=有 FAIL |

> 说明：`validate_audio.py` 的「泄漏检查」读的是 `metrics.json.split_audit`（由数据审计脚本写入 id 列表的哈希或交集计数）；没有该字段时只 WARN，不伪造结论。

## 4. 指标口径（EER 与辅助口径）

- **EER（等错误率）**：在全部真实分数与全部伪造分数上扫描阈值，错误接受率 = 错误拒绝率处的值。分组 EER 用「全部真人 vs 该组伪造」重新求等错误点，**不是**把组内阈值套到统一阈值上的漏检率。
- **合并 EER**：把若干伪造组分数并起来与全部真人重新求等错误点（不是各组 EER 平均）。
- **固定误拒漏检率**：对真人分数排序取第 k 个作阈值（如 k=50/2,548，约 1.96% 误拒），统计伪造组超过阈值的比例。
- **阈值来源**：只在 dev/validation（或声明的校准侧）选择；eval 集只报告一次。
- 报告格式：`mean±std`（≥3 seeds）；单 seed 在报告里明确写「单种子预实验」。
- 更多定义见 `agent-kb/params/metric_eer.md`。

## 5. 图形与 provenance（plot_profiles.py）

```powershell
python cases/research/plot_profiles.py experiments/v1/rawnet2_la/<run-id>
```

- 读 run 目录里的 `metrics.csv`（逐轮 EER 等）或 `per_class_*.csv` / `threshold_scan.csv`；
- 输出 `figures/<name>.png`、`figures/<name>.pdf`、`figures/provenance.json`（数据来源 run-id、CSV 路径与 SHA-256、脚本 SHA-256、生成时间）；
- 无匹配输入时跳过并提示，不编造图。

## 6. 归档与提交

1. `workflow.py sync` 刷新 `registry/runs/<run-id>.json`。
2. 只提交 `experiments/v1/<study>/<run-id>/` 下的轻量文件与 `registry/` 变更（不要 `git add -A`）。
3. 提交信息：`exp(audio): 登记 <run-id>（<一句话结果>）`。
4. 在 `docs/CURRENT_STATUS.md`「当前基线/下一步」同步关键数字，写清证据路径。
5. 稳定版本（验收全过、数字可复现）由协调者打附注标签 `vX.Y.Z`；试验性 run 不打标签。

## 7. legacy 导入（2026-12-25 做了一次）

```powershell
python cases/research/import_legacy.py            # 只读扫描 伪造音频检测/baseline_runs，写入 experiments/v1/rawnet2_la/
python cases/research/workflow.py sync
```

- 规则：`run.json` 实际配置 → manifest；`metrics.csv` 末行 → `metrics`；`.pth` 只记录文件名与大小，**不计算也不提交** SHA（除主对照 4 个 run 外）。
- 导入的 manifest 带 `"notes": "legacy import ..."` 且 `code_commit=null`、`split_hash=null`。
- 旧目录不改、不删；导入只是新增登记。