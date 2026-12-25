# PITFALLS — 音频检测常见坑（结合本项目踩过的）

> 每条都写「坑 → 本项目里的表现 → 怎么防」。新 Agent 开工前扫一遍。

## 1. 采样率与输入长度
- **坑**：ASVspoof 2019 LA 是 16 kHz、单通道、每个文件统一长度；重采样/多通道/批量补齐方式不一致会改变频谱，模型学到的可能是长度/静音填充。
- **本项目**：RawNet2 输入固定 `64600` 采样点（约 4.04 s），配置在 `run.json.samples` 与 `model_config_RawNet2.yaml`。
- **防**：manifest 必填 `sample_rate` 与 `duration`；任何重采样写进 `notes` 与 `augmentation`。

## 2. 划分泄漏（最严重）
- **坑**：同一录音、同一说话人、同一场景/设备/文本被切到不同 split；ASVspoof 协议按说话人分 train/dev，但**同一条录音**的不同片段、数据增广后的副本仍可能跨 split。
- **本项目**：dev 2,548 真 + 六类伪造各 3,716；身份核验试验是 1,484 本人 / 5,768 其他真人 / 22,296 伪造，**同一段录音可能同时出现在不同试验里**（双约束预实验已指出「按声明身份留出 ≠ 所有说话人完全隔离」）。
- **防**：新 run 的 `metrics.json.split_audit` 写 recording/speaker/scene 的交集检查结果；`validate_audio.py` 发现交集非空直接 FAIL。

## 3. 用 test / eval 调阈值、选模型或早停
- **坑**：dev 反复挑轮次、挑阈值、挑种子，会让 dev 也变成「训练集」；eval 集一旦看过就不能再当独立测试。
- **本项目**：ASVspoof eval 71,237 条**保留未用**；现有 A06 结果全部来自 dev，且 A06 是「看过基线后选定的难例」，只能写探索。
- **防**：`threshold` 必须写来源（`dev` / `validation` / 校准侧）；`threshold_source` 含 `test`/`eval` 判 FAIL；报告里区分「探索性」与「确认性」。

## 4. 只看合并指标，不看分组
- **坑**：合并 EER 会掩盖某个伪造方法的崩塌。留出组总体 EER 11.62%，但 A06 单独 39.40%；完整组总体 2.08%，A06 3.06% 也不低。
- **防**：必须报 per-class EER 与每类漏检；`validate_audio.py` 对缺 `per_class` 给 WARN。

## 5. 把 EER 和「固定误拒漏检率」混用
- **坑**：分组 EER 是「该组 vs 全部真人」重新求等错误点；固定误拒漏检率是「在真人的第 50 个分数处取统一阈值」。两者数值不可互换、阈值不可通用。
- **本项目**：`首轮实验记录.md` 表里列的是统一阈值 0.3354 的漏检数，和该组单独 EER 不同；`RawNet2三组对照实验` 的固定误拒分析用 k=50/2,548。
- **防**：报告中每个数字旁写口径；`metrics.json` 键名带口径后缀（如 `A06_EER_percent`、`A06_miss_at_50FA_percent`）。

## 6. 单 seed 当结论
- **坑**：RawNet2 第 4→5 轮等量组波动大（A04 EER 1.21%→9.18%），单 seed 排序不可靠。
- **防**：至少 3 seeds 报 mean±std；不报「最好 seed」；`validate_audio.py` 对 `seed_count < 3` 给 WARN。

## 7. 数据增广用错地方
- **坑**：RawBoost 等增广只用于训练集；若对验证/测试做增广或把增广副本放进 dev，指标虚高。
- **防**：manifest 的 `augmentation` 写清只作用于 train；`split_audit` 检查增广 id 不进入 dev/test。

## 8. 归一化 / 特征统计泄漏
- **坑**：用全量数据（含 dev/test）计算均值方差做归一化，或预训练前端在测试集上微调。
- **防**：归一化统计只在 train 上算并写入 `config`；`pretrained_weights` 记录来源与是否冻结。

## 9. 阈值/选轮与报告共用同一批数据
- **坑**：选阈值、选轮次、报告结果都用同一批 dev，结果偏乐观。
- **本项目**：双约束预实验「设置阈值和报告结果使用同一批数据」——文档已自认为事后可行性分析；分说话人评估用于缓解。
- **防**：能分校准侧/报告侧就分；不能分时在 `notes` 与报告里显式声明。

## 10. 环境与版本不可复现
- **坑**：`run.json` 只写 `torch`/`cuda`，没写 commit、没写随机种子来源、没写数据 hash；换机器跑不出同结果。
- **本项目**：legacy run 的 `code_commit`/`split_hash` 为 `null`（2026-12-25 前无 Git）。
- **防**：新 run 用 `workflow.py capture` 自动回读 config、Git commit、seed、产物 SHA；固定 seed 写入 manifest。

## 11. 随机性来源
- **坑**：只设 `torch.manual_seed`，没设 `numpy`/`random`/DataLoader worker seed；CUDA 非确定性算子导致两次结果不同。
- **防**：在 run 的 `config` 里记录 seed 设置函数；需要严格复现时开 `torch.use_deterministic_algorithms`（性能换可复现）。

## 12. 原始资料被误改
- **坑**：直接在 `baseline_runs/<run-id>/` 上覆盖训练输出、改名、删失败 run。
- **防**：旧目录只读；新实验 `workflow.py init` 独占新建；失败 run 保留现场；`backup.py --manifest` 定期留 SHA-256 清单。

## 13. 指标口径不一致的旧表
- **坑**：27 个 legacy run 的 `metrics.csv` 列名各不相同（`dev_EER_percent` / `known_EER_percent` / `A06_EER_percent`…），直接对比会错位。
- **防**：以各 run `manifest.json.metrics` 的键为准；`import_legacy.py` 只机械搬运末行，不改写含义；对比时按同名键对齐。

## 14. 身份核验任务特有
- **坑**：只报 EER，不分开「本人误拒 / 其他真人误接 / 伪造误接」；同一段录音跨试验复用；阈值校准与测试共享说话人。
- **本项目**：仅身份 41.73% 伪造误接；联合判决收紧后其他真人误接仍增加；双约束又让伪造误接回升。
- **防**：三类错误分开计数；按声明身份留出；`agent-kb/params/metric_eer.md` 第 4 节有口径说明。

## 15. 图表/报告与数据不一致
- **坑**：手填数字、坐标轴单位错（% vs 小数）、误差棒缺失、图注没写 seed 数。
- **防**：图只由 `plot_profiles.py` 从 CSV/JSON 生成，带 `provenance.json`；交付前对照 `metrics.json` 逐个数字核对。

## 16. 把初步结果写成结论
- **坑**：「RawNet2 在 A06 上 EER 39.4%」写成「RawNet2 无法泛化到未见方法」。
- **防**：单 seed、单目标、看过基线后选的难例 → 只写「预实验 / 现象 / 待验证」；开题与论文里区分「文献值 / 本次实验 / 推断」。