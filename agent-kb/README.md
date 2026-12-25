# agent-kb · 科研知识库（文献卡 / 参数卡 / 研究笔记）

本目录是 `D:\Research` 的"可查、可引用、可校验"知识层，供人（和后续接手的 Agent）在不翻聊天记录的前提下回答三类问题：

| 目录 | 回答什么问题 | 典型文件 |
|---|---|---|
| `literature/` | 某篇论文说了什么？结论能否作为依据？对应本仓库哪个 run？ | `literature/LIT-Tak2021-RawNet2/README.md` |
| `params/` | 数据集怎么切？指标怎么算？模型结构/超参是什么？ | `params/metric_eer.md` |
| `notes/` | 当前研究全貌、结论边界、缺口是什么？ | `notes/00_研究首页.md` |

## 命名规则

- 文献卡目录：`LIT-<第一作者姓><年份>-<短主题>`，例：`LIT-Tak2021-RawNet2`。
  一位作者同年多篇时用 `a/b` 后缀（`LIT-Jung2022a-AASIST`），但目前三张卡不冲突，不加后缀。
- 参数卡：`params/<小写蛇形>.md`，文件名即被其他文档引用时的键，改名须全局搜索替换。
- 每张文献卡必须有：`README.md`（元数据 + 一句话结论 + 与本课题的关系 + 证据边界）、`params.md`（可复用参数/方法要点）。

## 文献卡 README.md 字段（必须用以下键，工作台靠它解析）

```markdown
# LIT-... · 短标题

- **Title**：英文原题（照抄来源文件，不改写）
- **Authors**：第一作者等（照抄来源文件）
- **Year**：2021
- **Venue**：会议/期刊 + 卷期页码
- **DOI**：已核对才写；没核对写 `未核对（待核）`
- **arXiv**：已核对才写；没有写 `未报告`
- **URL**：来源文件里的原链接（照抄）
- **Status**：核心基线 / 已读 / 待读-方法对照 / 待读-数据集
- **Related runs**：逗号分隔的 run_id；没有写 `无`
- **Source**：`audio_deepfake_docs/周一开题/正文与文献入口.md` 文献[n]
```

规则：

1. **不编造** DOI、arXiv 编号、页码、指标数字。来源文件没给的写 `未核对（待核）` / `未报告`，并放入"待核对"清单。
2. 结论只写来源文件与本地实验**真实支持**的内容；"作者声称"与本仓库复现结果分开写。
3. `Related runs` 必须是 `registry/index.json` 里存在的 `run_id`；`check_kb.py` 会校验。
4. 公开仓库内不得出现姓名、学号、导师姓名与个人通讯方式；来源文档中的作者名可以保留（属于公开文献信息）。

## 新增一张文献卡（3 步）

1. 打开 `audio_deepfake_docs/周一开题/正文与文献入口.md`，找到对应 `**[n]**` 条目，照抄题名、作者、年份、venue、链接。
2. 复制 `literature/_TEMPLATE/` 为 `literature/LIT-<姓><年>-<短主题>/`，填好 README.md 与 params.md。
3. 运行校验，0 FAIL 才可提交：

```powershell
python agent-kb/check_kb.py
```

## 参数卡怎么写

- 第一行是 `# 标题`，下一行写"状态：已核对 / 待核对 + 来源"。
- 写清：定义、口径、本仓库实际用法（路径、字段名、数值）、常见坑。
- 数值必须能追溯到本仓库文件或已读论文；凭记忆的数字不写。

## 当前清单（2026-12-25）

- 文献卡：3 张（`LIT-Tak2021-RawNet2`、`LIT-Jung2022-AASIST`、`LIT-Jung2025-SpoofCeleb`）；来源文件共 38 条，余 35 条待补，见 `notes/00_研究首页.md`。
- 参数卡：4 张（`asvspoof2019_la.md`、`metrics_eer.md`、`model_rawnet2.md`、`model_ecapa_tdnn.md`）。
- 笔记：`notes/00_研究首页.md`。
- 校验脚本：`check_kb.py`（退出码 0 = 无 FAIL，3 = 有 FAIL）。

## 目录约定

```
agent-kb/
├─ README.md                 本文件
├─ check_kb.py               校验：编号、必填字段、URL 格式、Related runs 存在性、空目录
├─ literature/
│  ├─ _TEMPLATE/             新文献卡模板（下划线开头，不计入统计）
│  └─ LIT-...../README.md + params.md
├─ params/                   数据集 / 指标 / 模型 参数卡
└─ notes/                    研究笔记
```