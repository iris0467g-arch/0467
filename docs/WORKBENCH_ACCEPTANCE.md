# WORKBENCH_ACCEPTANCE — 工作台 v0.1.0 验收记录

> 验收时间：2026-12-25 ｜ 验收人：架构/工具 Agent ｜ 对应版本：`v0.1.0`（见 `docs/VERSION_HISTORY.md`）
> 原则：每条结论都必须有实际执行过的命令/观察；未做的验证明确写"未验证"。

## 1. 环境

| 项 | 值 |
|---|---|
| 系统 | Windows（本机） |
| Python | 3.14.7（系统解释器，仅装有 Pillow；工作台与全部检查脚本只用标准库） |
| Git | 2.56.1.windows.2（PortableGit，解压到 `C:\Users\Iris\AppData\Local\Programs\PortableGit`，`cmd` 已加入用户 PATH） |
| Git 身份 | `user.name=Iris`，`user.email=iris0467g-arch@users.noreply.github.com`（`init.defaultBranch=main`，`core.quotepath=false`） |
| 网络 | 境外 HTTPS 经本机 Clash Verge（mihomo，混合端口 127.0.0.1:7897，TUN）；代理核心退出时 GitHub TLS 握手失败，重启客户端后恢复 |
| 远端 | `origin` = https://github.com/iris0467g-arch/0467.git（分支 `main`；远端初始提交 `4b75b8e` 仅含 6 字节 README） |
| 备注 | 以上为本机环境记录；换机器只需 Python 3.10+ 与任意 Git，无需第三方包 |

## 2. 自动检查结果（2026-12-25 实跑）

| # | 命令 | 结果 | 关键输出 |
|---|---|---|---|
| 1 | `python -I -B dashboard-local/server.py --check` | **PASS**（exit 0） | `pass=24, fail=0`；`summary(): runs=27 trend=16 figures=8 reports=4`；`list_kb(): literature=3 params=4 notes=1`；12 条本地链接全部存在；端口 18762 可用 |
| 2 | `python -I -B dashboard-local/check.py` | **PASS**（exit 0） | `pass=54, fail=0`：静态文件 8 项；links 白名单 13 项；27 个 manifest 无 FAIL 且 registry 一致、图件与 provenance 无缺失；坏数据 10 项；HTTP 安全 19 项（含 6 种路径穿越 404、POST/PUT/DELETE/PATCH 405） |
| 3 | `python -I -B agent-kb/check_kb.py` | **PASS**（exit 0） | `pass=46, fail=0`；文献卡 3 张（来源文件 38 条，余 35 条待补，WARN）；参数卡 4；笔记 1；无空目录、无占位符、Related runs 均存在 |
| 4 | `python -I -B cases/research/workflow.py validate experiments/v1/rawnet2_la/holdout_A06_20261218_213743_969255` | **WARN**（exit 2，预期） | `PASS=8 WARN=3 FAIL=0`：`required_fields / run_id_mismatch / status / metrics_values / main_metric / threshold_source / per_class / capture_metrics_mismatch` 全 PASS；WARN 为 `split_audit`（legacy 未提供）、`seed_count=1`、`code_commit` 空 |
| 5 | `python -I -B cases/research/validate_audio.py experiments/v1/rawnet2_la/fusion_d01_d02_20261221_195126_208196` | **WARN**（exit 2，预期） | 分析型 run：`PASS=4 WARN=6 FAIL=0` |
| 6 | `python -I -B cases/research/workflow.py list` | 正常 | `共 27 个 run`（study `rawnet2_la`） |
| 7 | `python -I -B cases/research/workflow.py sync` | 正常 | 27 runs，figures 8（registry 与 experiments 一致，见 #1/#2） |

修复记录（验收过程中发现并当场修掉）：
- `research.py` `links()` 多一个 `}` 导致 SyntaxError → 已修。
- `workflow.py` 在 `python -I` 下找不到同目录 `validate_audio` → 顶部把脚本目录加入 `sys.path`，重跑 #4 PASS。
- `validate_audio.py` 在 PowerShell 管道下中文输出乱码 → `main()` 开头 `sys.stdout.reconfigure(encoding="utf-8")`。
- `research.list_kb()` 把 `literature/_TEMPLATE` 当文献卡（显示 4 张）→ 跳过 `_` 开头目录，现为 3 张。

## 3. 浏览器实测（Chrome，经 Browser Use）

打开 `http://127.0.0.1:18762` 逐页检查，`console_messages()` 全程为空（无 JS 报错）：

| 页面 | 观察 |
|---|---|
| `#/home` | 标题、hero、6 个统计卡（27 runs / 27 已完成 / 8 图件 / 4 报告 / 10 docs / 3 文献卡）；关键对照柱图：完整六类 A06 3.06%、留出 A06 39.40%、等量六类 9.42%；最近 runs 表 8 行；待办 6 条 |
| `#/run/holdout_A06_20261218_213743_969255` | 头部元信息 + 单 seed 黄色警示；指标表、配置表；逐轮 EER SVG（1 个 `svg.chart`）；2 张图件 `epoch_eer.png`、`per_class_eer.png` 实际加载（`naturalWidth=960, naturalHeight=560`）；capture 快照表；备注 |
| `#/compare?ids=full_192605,holdout_A06,control_6` | 3 列对比表 + `导出 CSV` 按钮；因三组 `split_protocol` 文本不同显示红色"不同 split 警告"（保守策略：口径不完全一致不给排名） |
| `#/gallery` | 图件库 8 项（4 png 可预览 + 4 pdf 列路径）；报告库 4 项（png 缩略预览，docx/pdf 列出路径） |
| `#/kb` | 文献卡 3 张（LIT-Tak2021-RawNet2 / LIT-Jung2022-AASIST / LIT-Jung2025-SpoofCeleb），参数卡 4 张，笔记 1 篇 |
| `#/links` | 12 条本地链接全部"存在"，按组展示，含"本机打开"（file:// URI）与"复制路径" |

补充：另用 Node v22 + 最小 DOM 桩对 `app.js` 做 14 条路由的离线烟测（`#/home`、`#/tree`、`#/runs`、3 个 run 详情、不存在的 run、2 组 compare、`#/gallery`、`#/kb`、`#/links`、`#/docs`、未知路由），除 2 个故意构造的"不存在 run / 未知页面"返回友好错误块外全部正常渲染，无异常抛出；`node --check` 对 `app.js`、`extras.js` 语法检查通过。

## 4. 数据与隐私审计（提交前）

- `git status --porcelain -uall` 待提交：**192 个文件，合计 2.31 MB**。
- 扩展名分布：`.py` 71（432.9 KB）、`.json` 53（68.1 KB）、`.md` 26（102.9 KB）、`.csv` 17（10.9 KB）、`.png` 6（412.6 KB）、`.pdf` 5（788.1 KB）、`.js` 2、`.docx` 1（490.7 KB）、`.yaml` 1、`.html/.css/.cmd/.sh` 各 1 等。
- 最大文件：`伪造音频检测/reports/study1_20261221/RawNet2_report.pdf`（669 KB）、同名 `.docx`（502 KB）、`pages.png`（267 KB）——均在 1 MB 以内。
- 可疑扩展名扫描（`.pth/.pt/.ckpt/.onnx/.wav/.flac/.zip/.rar/.7z/.tar/.gz/.parquet/.npy/.npz`）：**0 个**。
- `git check-ignore -v` 确认已忽略：`audio_deepfake_docs/`、`开题相关文档/`、`硕士开题报告/`、`课题报告/`、`helmet_detector_yolox_v2/`、`伪造音频检测/baseline_runs`。
- 个人信息扫描（对 192 个候选文件文本、docx XML、PDF 解压流）：未出现个人姓名、导师姓名、学号数字、电话/邮箱；命中"学号"字样的 8 个文件均为规则说明句（如"含姓名/学号的论文稿一律只留本机"），无实际身份信息。
- 报告 `RawNet2_report.docx/pdf` 同批次扫描未命中身份信息；如后续改动报告内容，须重新扫描。

## 5. 未验证 / 边界

- `eval`（71,237 条）保持未使用；没有跨库（AT-ADD）、没有 3 seeds、没有独立测试集结论。
- 工作台只在本机 Chrome 与 Node DOM 桩上验证，未在其他浏览器/移动端测试（设计目标为桌面本机）。
- `start.cmd` 的"双击"体验未代替用户实际双击；其内部命令等价于 `python -I -B server.py --check` + `python -I -B server.py --open`，两条均实跑通过。
- 浏览器中未测试：勾选复选框 → 对比按钮的鼠标交互路径（DOM 桩覆盖表格渲染；`/api/compare` 端点经 `check.py` 与浏览器直达 URL 验证）。
- 备份工具 `backup.py` 未在验收中执行 bundle；建议推送到 GitHub 本身即远端备份，另行本地 bundle 见 `docs/RESEARCH_WORKFLOW.md`。

## 6. Git 记录

- 首个提交：`main` 分支，提交信息 `chore: init research workbench v0.1.0`（哈希见 `git log -1`）。
- 推送：`git push -u origin main`；`origin/main` 由 `4b75b8e` 更新到该提交。
- 标签：`v0.1.0`（附注标签）。
- 回滚：`git reset --hard 4b75b8e` 可回到远端初始状态（不会动 `D:\Research` 中未纳入 Git 的本机资料）。