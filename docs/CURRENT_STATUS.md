# CURRENT_STATUS — 唯一状态页

> 最后更新：2026-12-25 ｜ 维护者：协调者 ｜ 只写「当前基线 / 正在跑 / 下一步 / 已知问题」，历史写进 `docs/VERSION_HISTORY.md`。
> 证据路径均相对 `D:\Research`。

## 1. 当前基线

| 项 | 内容 | 证据 |
|---|---|---|
| 任务一 | AI 生成语音检测（真假二分类） | — |
| 数据集 | ASVspoof 2019 LA，16 kHz 单通道；train 25,380 / dev 24,844（真 2,548 + A01–A06 各 3,716）/ eval 71,237（保留，不调参） | `audio_deepfake_docs/数据清单.md`；`agent-kb/params/asvspoof2019_la.md` |
| 模型 | RawNet2（随机初始化；`model.py` + `model_config_RawNet2.yaml`） | `rawnet2-antispoofing-main/`、`伪造音频检测/baseline_rawnet2.py` |
| 训练配置 | seed 42；Adam，lr=1e-4，wd=1e-4；batch 4；输入 64,600 采样点；类别权重 [1, 9]；5 epochs；CUDA（torch 2.7.1+cu128） | 各 run `run.json` |
| 主指标 | 分组 EER（%）与合并 EER；辅助：固定误拒 50/2,548 条真人时的 A06 漏检率 | `docs/RUNS.md`、`agent-kb/params/metric_eer.md` |
| 基线① 完整六类 | 第 5 轮 dev EER **2.08%**；A01–A05 合并 1.42%；A06 3.06% | `experiments/v1/rawnet2_la/full_20261218_192605_171039/` |
| 基线② 留出 A06 | 第 5 轮：A01–A05 合并 **1.96%**；A06 **39.40%**；总体 11.62% | `experiments/v1/rawnet2_la/holdout_A06_20261218_213743_969255/` |
| 基线③ 等量六类 | 第 5 轮：A01–A05 合并 **6.72%**；A06 **9.42%**；总体 7.18% | `experiments/v1/rawnet2_la/control_6_20261219_142706_542896/` |
| 历史首轮 | 1 epoch 全训练集，dev EER 12.6382%（单轮试跑，不作独立复验） | `experiments/v1/rawnet2_la/full_20261218_190432_494285/` |
| 任务二 | 指定说话人身份核验：ECAPA-TDNN + 全部注册向量均值模板 + 真实性联合判决 | `audio_deepfake_docs/05-指定说话人身份核验导航.md`、`agent-kb/params/model_ecapa_tdnn.md` |
| 任务二现状 | 仅身份：1,484 本人试验误拒 28；5,768 其他真人误接 107；22,296 伪造误接 9,305（41.73%）。双约束预实验：收紧其他真人误接≤107 后伪造误接回落，相对原联合方案均有回升；未分出「最差组优化 vs 平均优化」差异 | `audio_deepfake_docs/联合核验-双约束预实验.md` |

### 已暂停的方向

- **交叉留出评分加权（B/C 加权配方）**：留出 A06 固定第 5 轮下，A（原始留出）A06 EER 39.40%，B（已见评分加权）45.61%，C（未见评分加权）44.54%；选轮后 C 相对 A 低 1.96 个百分点，但分说话人仅少漏 6 条、多误拒 57 条真人，未通过预设标准。**暂停扩训**，保留为研究问题。
  证据：`experiments/v1/rawnet2_la/weighted_BC_20261220_170448_957158/`、`audio_deepfake_docs/rawnet2_experiment_summary_20261220.md`。

## 2. 正在跑的实验

- 无正在运行的训练任务（截至 2026-12-25）。
- 历史运行目录共 27 个（`伪造音频检测/baseline_runs/`），已只读登记为 `experiments/v1/rawnet2_la/<run-id>/manifest.json`，索引见 `registry/runs/`。

## 3. 下一步（按优先级）

1. **指定说话人核验**：按声明身份分组、轮流留出一人确定阈值再评价（当前双约束结果是事后可行性分析，设置阈值与报告用同一批数据）。见 `audio_deepfake_docs/联合核验-双约束预实验.md`。
2. **多 seed 复验**：现有核心对照只有 seed 42 单个种子；若恢复检测研究，先补 42/43/44 三个种子并报告 mean±std，再做结论。
3. **补独立验证**：目前全部结论来自 ASVspoof 2019 LA **dev**；eval 集保留未用；AT-ADD（`E:\ResearchData\AT-ADD`）仅完成清单核对，未用于跨库实验。
4. **统一评估脚本**：把现有 `eval_metrics.py` 的 EER / 固定误拒口径落成 `cases/research/validate_audio.py` 可校验的 `metrics.json`；新 run 一律走 `workflow.py init → capture → validate`。
5. **文献卡补齐**：已建 LIT-Tak2021-RawNet2、LIT-Jung2022-AASIST、LIT-Jung2025-SpoofCeleb 三张卡；其余 35 篇按 `agent-kb/notes/00_研究首页.md` 的缺口清单推进。

## 4. 已知问题 / 风险

| 级别 | 问题 | 说明 / 缓解 |
|---|---|---|
| 高 | 单 seed、单目标（A06） | 现有 A06 结论只能写「预实验」，不能写成泛化结论 |
| 高 | 阈值/选轮与报告共用 dev | 存在选择偏差；分说话人协议已部分缓解，仍需按声明身份留出验证 |
| 中 | 原始 run 无 `split_hash`、`code_commit` | 2026-12-25 前的 legacy run 未纳入版本管理；`manifest.json` 中记为 `null` 并在 `notes` 说明，新 run 必须填 |
| 中 | 评估口径不统一 | 旧 `metrics.csv` 列名随 run 而变（`dev_EER_percent` / `known_EER_percent` / `A06_EER_percent`），以各 manifest 的 `metrics` 字段为准 |
| 中 | `audio_deepfake_detection` 是指向 `伪造音频检测` 的 junction | 仅本机；Git 不跟踪，脚本与文档统一用 `伪造音频检测/` 或 `experiments/` |
| 低 | 公开仓库隐私 | 含姓名/学号的开题报告、论文稿、课程 PPT 已被 `.gitignore` 排除，只在 `dashboard-local/links.json` 本机打开 |
| 低 | 网络 | GitHub 需系统代理（Clash Verge，`127.0.0.1:7897` TUN）；代理核心退出时 `git push` 会 TLS 握手失败 |

## 5. 关键文件速查

- 规则：`AGENTS.md`
- 目录地图：`docs/REPO_LAYOUT.md`
- 实验流程：`docs/RUNS.md`
- 踩坑：`docs/PITFALLS.md`
- 交接：`docs/AGENT_HANDOFF.md`
- 决策：`docs/DECISIONS.md`
- 盘点：`docs/INVENTORY.md`
- 工作台验收：`docs/WORKBENCH_ACCEPTANCE.md`