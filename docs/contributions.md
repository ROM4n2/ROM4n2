# Open-Source Contributions Inventory

- **Snapshot**: `2026-12-08T06:16:12Z`
- **Sources**: GitHub (`ROM4n2`) · GitLab (`beianderen` @ `gitlab.com`) · PyPI (`3` packages)
- **Refresh**: `python scripts/collect_contributions.py` · **Check**: `python scripts/collect_contributions.py --check`

## Summary

- **Merged upstream PRs/MRs**: 6
- **In-review (open) upstream PRs/MRs**: 14
- **Accepted / resolved upstream issues**: 3
- **Substantive external code reviews**: 3
- **Historical upstream commits (offline repo, preserved in fork)**: 26
- **Active original repositories**: 20 (3 published on PyPI)

## Upstream Contributions — Merged PRs & MRs

| Platform / Repo | ID | Lang (Stars) | Merged | Diff | Summary |
| --- | --- | --- | --- | --- | --- |
| github · [r0x0r/pywebview](https://github.com/r0x0r/pywebview) | [#1934](https://github.com/r0x0r/pywebview/pull/1934) | Python (6196) | 2026-12-07 | +26/-11 (3f) | [Core] Fail immediately on main-thread Window calls before start() |
| github · [modernc-org/sqlite](https://github.com/modernc-org/sqlite) | [#20](https://github.com/modernc-org/sqlite/pull/20) | Go (143) | 2026-12-07 | +32/-0 (3f) | vec/patches.go, AUTHORS, CONTRIBUTORS: document float32 BLOB encoding and JOIN k constraint *(mirror: `cznic/sqlite`)* |
| gitlab · [cznic/libc](https://gitlab.com/cznic/libc) | [!46](https://gitlab.com/cznic/libc/-/merge_requests/46) | Go (24) | 2026-12-07 | +271/-10 (3f) | linux/amd64: avoid legacy SYS_lstat/SYS_stat in _fstatat_kstat (Android seccomp) |
| github · [Krittof/gemini-web-bridge-cli](https://github.com/Krittof/gemini-web-bridge-cli) | [#7](https://github.com/Krittof/gemini-web-bridge-cli/pull/7) | Python (93) | 2026-12-02 | +32/-3 (2f) | fix: derive CORS allow_origins from configured port |
| github · [Hisn00w/ASu-skills](https://github.com/Hisn00w/ASu-skills) | [#185](https://github.com/Hisn00w/ASu-skills/pull/185) | HTML (6850) | 2026-10-28 | +18/-14 (2f) | fix: 修正打印样式被元素规则覆盖导致证件照占位框印进 PDF |
| github · [justjavac/free-programming-books-zh_CN](https://github.com/justjavac/free-programming-books-zh_CN) | [#894](https://github.com/justjavac/free-programming-books-zh_CN/pull/894) | - (119780) | 2026-07-28 | +1/-1 (1f) | docs: 为失效链接添加 :worried: 标记 |

## Upstream Contributions — Accepted Issues & Code Reviews

### Accepted / Resolved Issues

- [cznic/libc#68](https://gitlab.com/cznic/libc/-/work_items/68): linux/amd64: _fstatat_kstat still uses legacy SYS_lstat / SYS_stat (Android x86_64 seccomp SIGSYS) *(resolved alongside merged upstream MR)*
- [Krittof/gemini-web-bridge-cli#6](https://github.com/Krittof/gemini-web-bridge-cli/issues/6): [P1] Cancelling a turn before stream cleanup is assigned can submit a stale prompt and skip terminal events -> `Krittof/gemini-web-bridge-cli@b46d566d`
- [golang/go#83044](https://github.com/golang/go/issues/83044): x/mobile: cmd/gomobile: default -androidapi=16 is rejected by NDK r29, so bind fails out of the box -> `golang/mobile@1141fba1` ([CL](https://go.dev/cl/865744))

### Substantive Code Reviews

- [google/adk-go#1919](https://github.com/google/adk-go/pull/1919) (merged): fix(session): define List order as last update time ascending — review states: `COMMENTED`
- [google/adk-go#1903](https://github.com/google/adk-go/pull/1903) (merged): fix(llminternal): send live tool responses through the sender goroutine — review states: `APPROVED, CHANGES_REQUESTED`
- [google/adk-go#1899](https://github.com/google/adk-go/pull/1899) (merged): fix(runner): only auto-create a session when Get reports session.ErrNotFound — review states: `COMMENTED`

## Upstream Contributions — Historical (Upstream Unavailable)

- **qingjian-team/qingjian** (Rust) — status: `HTTP 404 (upstream offline)`; **26 merged commits** (2026-10-12 .. 2026-10-30) preserved in [ROM4n2/qingjian](https://github.com/ROM4n2/qingjian). Dual-language Pinyin IME (Rust); upstream repository currently unavailable (404), 26 merged commits preserved in fork ROM4n2/qingjian.

## Upstream Contributions — In Review (Open)

| Repo | ID | Lang (Stars) | Opened | Diff | Title |
| --- | --- | --- | --- | --- | --- |
| labazhou2024/chatlog-keeper | [#32](https://github.com/labazhou2024/chatlog-keeper/pull/32) | Python (122) | 2026-12-08 | +398/-11 | fix(wechat): bounded fallback scan for relocated xwechat_files |
| Haojae/scipilot-figure-skill | [#5](https://github.com/Haojae/scipilot-figure-skill/pull/5) | Python (3000) | 2026-12-08 | +246/-14 | feat(qa): detect underlying twinx() legends, opaque annotation occlusion, and PDF CropBox text clipping |
| sweetcornna/mathodology | [#76](https://github.com/sweetcornna/mathodology/pull/76) | TypeScript (353) | 2026-12-08 | +235/-6 | fix(evidence-search): fallback to direct connection on loopback proxy SSLEOFError |
| sweetcornna/mathodology | [#75](https://github.com/sweetcornna/mathodology/pull/75) | TypeScript (353) | 2026-12-08 | +359/-8 | feat(evidence-search): add Typst citation audit and --strict-inconclusive mode |
| r0x0r/pywebview | [#1936](https://github.com/r0x0r/pywebview/pull/1936) | Python (6196) | 2026-12-08 | +510/-30 | [All] Log warning when downloads are blocked by ALLOW_DOWNLOADS |
| sxdl/MCM-Typst-template | [#7](https://github.com/sxdl/MCM-Typst-template/pull/7) | Typst (9) | 2026-12-07 | +15/-18 | refactor: adopt native first-line-indent and alias three-line-table typo |
| sxdl/MCM-Typst-template | [#6](https://github.com/sxdl/MCM-Typst-template/pull/6) | Typst (9) | 2026-12-07 | +3/-1 | fix: isolate header spacing and scope un-outlined heading centering to level 1 |
| google/adk-go | [#1990](https://github.com/google/adk-go/pull/1990) | Go (9059) | 2026-10-28 | +501/-20 | fix(llminternal): keep live tool responses across a reconnect |
| google/adk-go | [#1978](https://github.com/google/adk-go/pull/1978) | Go (9059) | 2026-10-27 | +492/-11 | feat(launcher): add value-configured Runnable for web and console |
| google/adk-go | [#1823](https://github.com/google/adk-go/pull/1823) | Go (9059) | 2026-10-13 | +113/-8 | fix(session/database): respect GORM NamingStrategy.TablePrefix for table names |
| buchidonggua/dg-ai-notes | [#14](https://github.com/buchidonggua/dg-ai-notes/pull/14) | MDX (3834) | 2026-09-05 | +55/-0 | docs: README 补充项目结构说明 |
| buchidonggua/dg-ai-notes | [#13](https://github.com/buchidonggua/dg-ai-notes/pull/13) | MDX (3834) | 2026-09-05 | +112/-222 | refactor: SKILL.md 从参考手册重构为行为约束函数 (278→96行) |
| buchidonggua/dg-ai-notes | [#12](https://github.com/buchidonggua/dg-ai-notes/pull/12) | MDX (3834) | 2026-09-05 | +1/-1 | fix: L07 SSE 服务端客户端断开检测改用 res.on(close) |
| buchidonggua/dg-ai-notes | [#11](https://github.com/buchidonggua/dg-ai-notes/pull/11) | MDX (3834) | 2026-09-05 | +172/-0 | docs: 补充 dg-piagent skill 缺失的 CHANGELOG.md 和 skill-maintenance.md |

## Own Open-Source Projects

### Core Systems & Infrastructure

| Repository | Lang | Release / PyPI | Activity | Description |
| --- | --- | --- | --- | --- |
| [ROM4n2/agent-runtime](https://github.com/ROM4n2/agent-runtime) | Go | - | 231 commits · 10 PRs | High-concurrency Go Agent runtime: SQLite WAL transactional task queue, ReAct engine with MCP stdio server/client, native SSE streaming, FTS5+vec0 hybrid retrieval, OpenTelemetry metrics/tracing, and AST architecture fitness gates. |
| [ROM4n2/harbor](https://github.com/ROM4n2/harbor) | TypeScript | - | 95 commits · 15 PRs | Multi-subdomain personal platform & private studio: Go/Gin + PostgreSQL/Redis, React 19 + Vite MPA, Nginx L4 SNI edge, Docker/k8s & read-only MCP. |
| [ROM4n2/defensive-skills](https://github.com/ROM4n2/defensive-skills) | Python | v4.0.0 | 9 commits · 9 PRs | Production-grade Engineering Harness & Conformance Gates for AI Coding Agents |
| [ROM4n2/defensive-cli](https://github.com/ROM4n2/defensive-cli) | Python | v4.0.0 | 26 commits | Deterministic engineering governance, contract ledger, anti-leak, and fail-closed Git hook runtime for AI coding agents (DFS v4.0) |

### Standalone Libraries & Engineering Gates

| Repository | Lang | Release / PyPI | Activity | Description |
| --- | --- | --- | --- | --- |
| [ROM4n2/sqlite-hybrid-rag](https://github.com/ROM4n2/sqlite-hybrid-rag) | Go | v0.1.0 | 1 commits | Zero-CGo embedded hybrid RAG for Go: SQLite FTS5 trigram + sqlite-vec vec0 + RRF |
| [ROM4n2/mock-drift](https://github.com/ROM4n2/mock-drift) | Python | [PyPI 0.2.0](https://pypi.org/project/mock-drift/) | 4 commits | Zero-dependency AST gate catching stale monkeypatch.setattr, unittest.mock.patch, and mocker.patch targets against production modules. |
| [ROM4n2/py-tier-guard](https://github.com/ROM4n2/py-tier-guard) | Python | [PyPI 0.1.0](https://pypi.org/project/py-tier-guard/) | 3 commits | Zero-dependency AST transitive import-closure auditor and budget-enforced tiered test runner for Python |
| [ROM4n2/de-topo-syntax](https://github.com/ROM4n2/de-topo-syntax) | Python | [PyPI 0.1.0](https://pypi.org/project/de-topo-syntax/) | 1 commits | German topological field analysis (Vorfeld/Mittelfeld/Nachfeld), recursive clause AST, and conservative noun case resolution on top of spaCy. |

### Applications

| Repository | Lang | Release / PyPI | Activity | Description |
| --- | --- | --- | --- | --- |
| [ROM4n2/DeLector](https://github.com/ROM4n2/DeLector) | Python | v5.24.2 | 2100 commits · 365 PRs | 德语欧标（A1–C1）沉浸精读 + 歌德/德福备考工作台 · 本地优先、离线可用 \| German Reader & Exam Prep Workbench: local spaCy NLP, FSRS scheduling, native desktop / portable / Android |
| [ROM4n2/lover-instance](https://github.com/ROM4n2/lover-instance) | Go | v0.7.3 | 227 commits | 本地优先（Local-First）的双人微信聊天记录深度关系复盘与可视化平台 · 恋爱高光里程碑 · 专属成就勋章 · 3:4 朋友圈高清海报生成 · 100% 隐私零云端 |
| [ROM4n2/know-her](https://github.com/ROM4n2/know-her) | Python | - | 181 commits · 1 PRs | 每日性健康科普与愉悦探索分享站 · 循证分级、自主知情、零404死链硬门禁 |

### Legacy / Phasing Out

> Being phased out as native multimodal models supersede the text-only vision proxy use case.

| Repository | Lang | Release / PyPI | Activity | Description |
| --- | --- | --- | --- | --- |
| [ROM4n2/blind-llm-eyes](https://github.com/ROM4n2/blind-llm-eyes) | Go | v1.0.0 | 128 commits · 1 PRs | Give text-only LLMs eyes — a Go reverse proxy that turns Anthropic Messages image blocks into text via a vision model, so Claude Code can run on text-only models like DeepSeek. |

### Other Active Repositories

| Repository | Lang | Release / PyPI | Activity | Description |
| --- | --- | --- | --- | --- |
| [ROM4n2/gemma4-paper-public](https://github.com/ROM4n2/gemma4-paper-public) | HTML | - | 0 commits | - |
| [ROM4n2/SparkReader](https://github.com/ROM4n2/SparkReader) | Python | - | 87 commits | 马列毛阅读器A local desktop AI assistant for reading and analyzing Marxist-Leninist-Maoist classics. Runs entirely offline with a local LLM (Ollama + Qwen2.5 7B) |
| [ROM4n2/scriptorium-vault](https://github.com/ROM4n2/scriptorium-vault) | Python | - | 9 commits | Domain-neutral LLM-native knowledge vault template: three-gate commits, transactional note flow, claim ledger, auto dashboards, cross-agent memory protocol. Bring your own domain. |
| [ROM4n2/K12-KGraph-Tool](https://github.com/ROM4n2/K12-KGraph-Tool) | HTML | - | 8 commits | Offline front-end K12 knowledge-graph visualization and practice tool (Cytoscape.js, no backend). |
| [ROM4n2/ListenCode](https://github.com/ROM4n2/ListenCode) | TypeScript | - | 66 commits | VS Code 扩展：聚合多平台音乐搜索、歌单管理（Listen1 移植版，开发中） |
| [ROM4n2/CRAtlas](https://github.com/ROM4n2/CRAtlas) | TypeScript | - | 90 commits | Static web app visualizing factional evolution during the Cultural Revolution (formerly CRMap). |
| [ROM4n2/ai-ppt-workflow](https://github.com/ROM4n2/ai-ppt-workflow) | - | - | 2 commits | Retrospective and workflow checklist for AI-agent-assisted PPT/slide generation. |
| [ROM4n2/WooStudy](https://github.com/ROM4n2/WooStudy) | Vue | - | 18 commits | 高中物理 AI 助学平台 High School Physics AI Learning Assistance Platform |
