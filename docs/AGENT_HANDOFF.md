# AGENT_HANDOFF — 多 Agent 交接日志（追加式，不改旧条目）

> 每个任务结束必须在此**末尾**追加一段。模板如下，直接复制。
> 只写事实：做了什么 / 证据路径 / 下一步 / 阻塞。不写总结性套话。

## 模板

```markdown
### <YYYY-MM-DD HH:MM>｜<role>｜<task-id>｜<一句话标题>
- **分支 / 提交**：`agent/<role>/<task-id>`，commit `<短 SHA>`（未提交写 `未提交`）
- **做了什么**：2–4 条，动词开头
- **改动文件**：`path1`、`path2`
- **证据路径**：run 目录 / manifest / metrics / 图 / 文档行号
- **验证命令与结果**：`python ...` → PASS/WARN/FAIL（贴关键行）
- **未完成 / 下一步**：…
- **阻塞 / 风险**：无 或 具体说明（谁需要做什么）
```

---

### 2026-12-25 18:00｜arch｜init-workbench-v0.1.0｜搭建 D:\Research 科研工作台初始版并推送 GitHub
- **分支 / 提交**：`main`，commit 见 `git log -1`（本条目随该提交入库）
- **做了什么**：
  - 只读盘点 `D:\Research` 全部子目录（分类、大小、文件数），产出 `docs/INVENTORY.md`；
  - 在 `D:\Research` 初始化 Git，关联 `https://github.com/iris0467g-arch/0467`，写 `.gitignore`（数据/权重/分数/隐私稿件不入库）；
  - 新增 `AGENTS.md`、`README.md`、`docs/` 十份文档；
  - 新增 `cases/research/` 工作流（init/inspect/capture/validate/sync）、`validate_audio.py`、`plot_profiles.py`、`backup.py`、`git_status.py`、`import_legacy.py`；
  - 把 `伪造音频检测/baseline_runs/` 的 27 个 legacy run 只读导入 `experiments/v1/rawnet2_la/` 并生成 `registry/runs/`；
  - 新增 `dashboard-local/`（`server.py` / `research.py` / `check.py` / 静态前端 / `start.cmd` / `links.json` / `extras.js`）；
  - 新增 `agent-kb/`（数据集卡、指标卡、模型卡 ×2、文献卡 ×3、研究首页、`check_kb.py`）。
- **改动文件**：`README.md`、`AGENTS.md`、`.gitignore`、`.gitattributes`、`docs/**`、`cases/research/**`、`experiments/v1/rawnet2_la/**`、`registry/runs/**`、`dashboard-local/**`、`agent-kb/**`
- **证据路径**：`docs/INVENTORY.md`、`docs/WORKBENCH_ACCEPTANCE.md`、`registry/runs/*.json`
- **验证命令与结果**：见 `docs/WORKBENCH_ACCEPTANCE.md`（`server.py --check` PASS、`check.py` PASS、`check_kb.py` PASS、`workflow.py validate` PASS）
- **未完成 / 下一步**：
  1. 指定说话人核验：按声明身份留出阈值验证；
  2. 检测任务：补 3 seeds 与独立验证；
  3. 文献卡补齐剩余 35 篇；
  4. 新实验统一走 `workflow.py init`。
- **阻塞 / 风险**：GitHub 访问依赖本机 Clash Verge（TUN）；代理核心退出会导致 push 失败。公开仓库已排除含姓名/学号的论文稿。

---

<!-- 新条目追加在此行下方 -->