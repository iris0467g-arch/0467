# DECISIONS — 决策日志（追加式）

> 格式：日期｜决策｜理由｜影响文件｜决策人。只记会影响口径、目录、流程、发布的决定，不记日常琐事。
> 推翻旧决策时新增一条并写「取代 D-xxx」，不改旧条目。

| 编号 | 日期 | 决策 | 理由 | 影响文件 |
|---|---|---|---|---|
| D-001 | 2026-12-25 | 以 `D:\Research` 本身作为 Git 仓库根，不另建 `AudioDetection-Workbench` 子目录 | 用户要求「管理 D:\Research 文件夹并同步推送」；既有目录原位不动，避免搬动 24 GB 资料与路径失效 | `.gitignore`、`README.md`、`docs/REPO_LAYOUT.md` |
| D-002 | 2026-12-25 | 公开仓库只收轻量资产；数据/权重/逐条分数/虚拟环境/缓存全部 `.gitignore` | 仓库是 public；单个 `.pth` 约 100 MB，`.rar` 5 GB；GitHub 不适合存数据 | `.gitignore`、`docs/REPO_LAYOUT.md` §3 |
| D-003 | 2026-12-25 | 含姓名/学号的开题报告、论文稿、答辩 PPT（`开题相关文档/`、`硕士开题报告/`、`课题报告/`、`语音科研十二课（图解版）/`、`audio_deepfake_docs/`）不进公开仓库，只在本机 `links.json` 打开 | 公开仓库会暴露个人身份与未发表内容 | `.gitignore`、`dashboard-local/links.json` |
| D-004 | 2026-12-25 | 旧 `baseline_runs/` 只读；新实验一律 `experiments/v1/<study>/<run-id>/`；legacy run 机械导入为 manifest，不改写指标含义 | 保护原始现场；满足「旧版本不覆盖、新实验独立编号」；legacy 列名不统一，只搬运末行 | `cases/research/import_legacy.py`、`experiments/v1/rawnet2_la/**`、`docs/RUNS.md` |
| D-005 | 2026-12-25 | legacy run 的 `code_commit`、`split_hash` 保持 `null`，`checkpoint_sha256` 只对主对照 4 个 run 计算 | 2026-12-25 前无 Git、无名单哈希记录；不编造；全量哈希 30 GB 权重耗时无收益 | `experiments/v1/rawnet2_la/*/manifest.json` |
| D-006 | 2026-12-25 | 工作台用 Python 标准库 + 原生 HTML/JS，无 CDN、无第三方依赖；端口 `18762`；只监听 `127.0.0.1`、只读 | 离线可用、零安装、安全边界清晰；避开 18761 | `dashboard-local/**` |
| D-007 | 2026-12-25 | 绘图不依赖 matplotlib：`plot_profiles.py` 用标准库 SVG + 可选 PIL 输出 PNG/PDF | 系统 Python 3.14 未装 matplotlib；保持零依赖可跑 | `cases/research/plot_profiles.py` |
| D-008 | 2026-12-25 | Git 用 PortableGit 2.56.1 安装在用户目录 `C:\Users\Iris\AppData\Local\Programs\PortableGit`（winget 下载被墙，改 npmmirror 镜像） | 本机原先没有 Git；winget 连 GitHub 失败；用户目录安装无需管理员权限 | 用户 PATH；`docs/WORKBENCH_ACCEPTANCE.md` §环境 |
| D-009 | 2026-12-25 | 提交身份用 `Iris <iris0467g-arch@users.noreply.github.com>` | 不暴露私人邮箱；与 GitHub 账号一致 | `~/.gitconfig` |
| D-010 | 2026-12-25 | 稳定版本号 `v0.1.0` 只代表工作台初始版，不代表实验结论冻结 | 实验仅有 seed 42 预实验，未达稳定标签标准 | `docs/VERSION_HISTORY.md` |

---

<!-- 新决策追加在此行下方 -->