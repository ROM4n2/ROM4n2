<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/story-dark.svg">
  <img src="assets/story-light.svg" alt="ROM4n2: goroutines in, receipts out. A continuous trace: concurrency runtime demo, 4,709 tests across four flagship repositories with the race detector clean on both Go runtimes, benchmarks of 50 percent faster image processing and 70 percent faster time to first display, and an interest flame graph. Currently open to remote Go backend and agent infrastructure roles.">
</picture>

</div>

### About

Go backend and agent-infrastructure engineer. Every claim lands with a receipt: a race-detector run, an A/B benchmark, or an ADR.

- **Focus**: cancellation semantics and goroutine lifetimes, agent-harness guardrails (AST gates, mutation testing, MCP), local-first storage and hybrid retrieval.
- **Now**: shipping DeLector 5.x, three PRs under review in [google/adk-go](https://github.com/google/adk-go), open to remote Go backend and agent-infrastructure roles.

---

### Selected Work

| Project | Stack | Receipt |
| --- | --- | --- |
| [agent-runtime](https://github.com/ROM4n2/agent-runtime) | Go 1.24+ · worker pool · SQLite WAL | Agent harness: CAS queue, token-level SSE, upstream retry + token metering; 21 ADRs, 545 tests race-clean |
| [blind-llm-eyes](https://github.com/ROM4n2/blind-llm-eyes) | Go 1.24+ · singleflight · AIMD | Streaming vision proxy; errgroup image pipeline 39.7 s -> 19.8 s (-50%); 559 tests race-clean |
| [DeLector](https://github.com/ROM4n2/DeLector) | Python 3.11 · Go 1.24+ · FastAPI | German CEFR A1-C1 reader, offline spaCy + FSRS; Python off first-screen path (TTFD 3410.5 -> 1034 ms); 3,272 pytest + 218 Go tests |
| [defensive-skills](https://github.com/ROM4n2/defensive-skills) | Python · AST gates · MCP | Agent-harness conformance gates; 27-skill tree, 3-tier disclosure, 115 tests |
| Upstream: [google/adk-go](https://github.com/google/adk-go) · [Qingjian](https://github.com/qingjian-team/qingjian) | Go · GORM / Rust · IME | 3 adk-go PRs under review (TablePrefix isolation, value-configured launcher, live tool responses); 26 merged Qingjian PRs |

---

### Availability & Contact

- **Primary**: remote engineering role, Go backend or agent infrastructure & harness · internship, part-time, or full-time · 3-6+ months.
- **Parallel**: fixed-scope project work, concurrency audits and MCP / CLI tooling · written acceptance criteria, milestone payment.
- **Reach**: [beianderen@gmail.com](mailto:beianderen@gmail.com) · [github.com/ROM4n2](https://github.com/ROM4n2) · SSH keys at [github.com/ROM4n2.keys](https://github.com/ROM4n2.keys)

---

### Core Stack

- **Languages**: Go 1.24+ · C/C++ · Python 3.11+ · Rust (upstream PRs only)
- **Concurrency & systems**: goroutines / channels · `context.WithCancelCause` · worker pool & two-phase shutdown · `singleflight` · AIMD · SQLite WAL & CAS queue · Redis · MySQL · SSE
- **Agent & retrieval**: ReAct loop · AST conformance gates · adversarial mutation testing · MCP · FTS5+vec0 RRF hybrid retrieval
- **Method**: strict TDD, receipts over claims, guard clauses over nesting, local-first with zero leaks.

---

### Reproduce a receipt

```bash
git clone --depth 1 https://github.com/ROM4n2/agent-runtime.git && cd agent-runtime && go test -race -count=1 ./...
```

<details>
<summary>中文简介</summary>

Go 后端与 Agent 基础设施工程师，测试先行、以回执为证：每个结论都附带 race detector 运行结果、A/B 基准或 ADR。关注取消语义与 goroutine 生命周期、Agent harness 护栏（AST 门禁、变异测试、MCP）、本地优先存储与混合检索。现持续迭代 DeLector 5.x，在 google/adk-go 有 3 个 PR 在审。

</details>
