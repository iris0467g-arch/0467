/* extras.js — 工作台页面补充说明（由人维护；只放展示用文字，不放数据/凭证）
 * 页面通过 <script src="/extras.js"> 加载为 window.RESEARCH_EXTRAS
 */
window.RESEARCH_EXTRAS = {
  project: {
    name: "伪语音检测与指定说话人核验 · 科研工作台",
    updated: "2026-12-25",
    one_liner: "管理 D:\\Research 的源码、实验登记、报告、图件、文献卡与本地工作台；只读、可交接、可复核。",
    repo: "https://github.com/iris0467g-arch/0467",
    baseline_note: "主指标为 EER（%），越低越好；当前全部结果为单种子（seed 42）ASVspoof 2019 LA dev 预实验。"
  },
  tree: [
    {
      id: "t1", title: "研究内容一 · AI 生成语音检测", state: "进行中",
      note: "RawNet2 / ASVspoof 2019 LA dev；eval 集保留不调参。",
      children: [
        { id: "t1-1", title: "RawNet2 基线复现（完整六类）", state: "已归档",
          runs: ["full_20261218_190432_494285", "full_20261218_192605_171039", "check_20261218_184907_327829", "check_20261218_190141_439787", "check_20261218_190404_304416"],
          note: "首轮 1 epoch dev EER 12.64%；5 轮基线第 5 轮 dev EER 2.08%。check 为短程试跑。" },
        { id: "t1-2", title: "留出 A06 与等量六类对照", state: "已归档",
          runs: ["holdout_A06_20261218_213743_969255", "holdout_A06_check_20261218_205838_325992", "control_6_20261219_142706_542896", "control_6_check_20261219_142543_429788"],
          note: "留出 A06：A06 EER 39.40%；等量六类：A06 EER 9.42%；训练总量不足以解释差异。" },
        { id: "t1-3", title: "单组留出 A01–A05（探索性）", state: "已归档",
          runs: ["holdout_A01_20261221_150422_792177", "holdout_A02_20261221_161727_480035", "holdout_A03_20261220_223359_368325", "holdout_A04_20261221_171240_954620", "holdout_A05_20261220_233327_425248", "holdout_A03_check_20261220_162543_413251", "holdout_A05_check_20261220_162556_945432"],
          note: "A03/A05 小样本检查不计作正式实验；单组留出未做独立结论。" },
        { id: "t1-4", title: "交叉留出评分加权（B/C 配方）", state: "已归档",
          runs: ["aux_pair_20261220_162636_362506", "aux_pair_check_20261219_201945_802132", "weighted_BC_20261220_170448_957158", "weighted_BC_check_20261220_170307_694591", "weighted_selection_20261220_222927_324112"],
          note: "固定第 5 轮：A 39.40% / B 45.61% / C 44.54%；选轮后 C 低 1.96 个百分点但分说话人仅少漏 6 条、多误拒 57 条 → 未通过预设标准，暂停扩训。" },
        { id: "t1-5", title: "特征空间 / 层间 / 探针 / 融合分析", state: "已归档",
          runs: ["feature_ac_20261221_183049_719698", "layers_ac_20261221_183653_395895", "probe_d0_20261221_184636_133624", "fusion_d01_d02_20261221_195126_208196", "fusion_d03_20261221_200229_350405", "fusion_d04_20261221_200545_661293"],
          note: "分析型 run（无统一 EER 主指标），结果见各自目录 CSV 与 audio_deepfake_docs 记录。" },
        { id: "t1-6", title: "多样本种子复验（42/43/44）", state: "待启动", runs: [],
          note: "现有结论仅 seed 42；需 3 seeds 报 mean±std 后才可写确认性结论。" },
        { id: "t1-7", title: "跨库验证（AT-ADD）", state: "待启动", runs: [],
          note: "E:\\ResearchData\\AT-ADD 仅完成清单核对，尚未训练/评估。" }
      ]
    },
    {
      id: "t2", title: "研究内容二 · 指定说话人身份核验", state: "进行中",
      note: "ECAPA-TDNN + 注册向量均值模板 + 真实性联合判决（asv05，本机目录，未导入 registry）。",
      children: [
        { id: "t2-1", title: "ECAPA-TDNN 特征提取与身份核验", state: "已归档", runs: [],
          note: "仅身份：1,484 本人试验误拒 28；5,768 其他真人误接 107；22,296 伪造误接 9,305（41.73%）。" },
        { id: "t2-2", title: "联合判决与双约束预实验", state: "已归档", runs: [],
          note: "收紧其他真人误接 ≤107 后伪造误接回落；未分出「最差组优化 vs 平均优化」差异；设置阈值与报告同一批数据，属事后可行性分析。" },
        { id: "t2-3", title: "按声明身份留出阈值验证", state: "待启动", runs: [],
          note: "下一步：按声明身份分组、轮流留出一人确定阈值再评价。" }
      ]
    },
    {
      id: "t3", title: "论文与知识库", state: "进行中",
      note: "开题材料、文献卡、图表与报告。",
      children: [
        { id: "t3-1", title: "开题报告与答辩材料", state: "已归档", runs: [], note: "本机 audio_deepfake_docs/周一开题；公开仓库不含含姓名稿。" },
        { id: "t3-2", title: "文献卡与参数卡（agent-kb）", state: "进行中", runs: [], note: "已建 3 张 LIT 卡 + 数据集卡/指标卡/模型卡；其余 35 篇待补。" },
        { id: "t3-3", title: "图表库 / 报告 / 论文初稿", state: "待启动", runs: [], note: "图表须由 plot_profiles.py 从真实 CSV/JSON 生成并带 provenance。" }
      ]
    }
  ],
  todos: [
    { text: "指定说话人核验：按声明身份留出阈值验证", owner: "实验 Agent", priority: "高", status: "待启动" },
    { text: "检测任务补 3 seeds（42/43/44）并报 mean±std", owner: "实验 Agent", priority: "高", status: "待启动" },
    { text: "补齐 agent-kb 文献卡（剩余 35 篇）", owner: "文献 Agent", priority: "中", status: "进行中" },
    { text: "新实验统一走 workflow.py init → capture → validate", owner: "实验 Agent", priority: "中", status: "进行中" },
    { text: "AT-ADD 跨库可行性：先做数据审计与数据集卡", owner: "数据/评估 Agent", priority: "低", status: "待启动" },
    { text: "把 eval_metrics.py 口径落成 metrics.json + split_audit", owner: "数据/评估 Agent", priority: "中", status: "待启动" }
  ],
  page_notes: {
    runs: "点击任意 run 查看详情；勾选 2–6 个 run 可进入对比（只允许同一 split 对齐）。",
    compare: "只有 split_protocol 与 split_hash 完全一致的 run 才能直接对比；不同 split 会显示红色警告。",
    gallery: "图表来自各 run 的 figures/（由 plot_profiles.py 生成并带 provenance.json）；报告为本机轻量报告库。",
    kb: "文献编号 LIT-<第一作者姓><年份>-<短主题>；由 agent-kb/check_kb.py 校验。",
    links: "只列出白名单内的本机路径，仅供本机打开；不提供任意路径访问。"
  }
};