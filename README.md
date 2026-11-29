<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/story-dark.svg">
  <img src="assets/story-light.svg" alt="ROM4n2: goroutines in, receipts out. A continuous trace: concurrency runtime demo, 4,709 tests across four flagship repositories with the race detector clean on both Go runtimes, benchmarks of 50 percent faster image processing and 70 percent faster time to first display, and an interest flame graph. Currently open to remote Go backend and agent infrastructure roles.">
</picture>

</div>

### About

- **Style**: Test-first and receipt-backed. A claim lands with a race-detector run, an A/B benchmark, or an ADR. Guard clauses over nesting, local-first over cloud dependency.
- **Interests**: cancellation semantics and goroutine lifetimes, agent-harness guardrails (AST gates, mutation testing, MCP), local-first storage and hybrid retrieval.
- **Now**: shipping DeLector 5.x, three PRs under review in [google/adk-go](https://github.com/google/adk-go), open to remote Go backend and agent-infrastructure roles.

```go
package identity

import "context"

// Engineer is the delivery contract: deterministic concurrency runtimes,
// agent-harness guardrails, and verifiable receipts behind every claim.
type Engineer interface {
    Supervise(ctx context.Context, tasks <-chan Task) (<-chan Receipt, error)
    Deliver(ctx context.Context, scope Scope) (Artifact, error)
}

// Dispatch: cooperative preemption, worker pool, AIMD, WithCancelCause.
// Availability: remote engineering roles (Go backend / Agent harness) primary;
// limited fixed-scope project work in parallel. Sources + test receipts.
```

---

### Flagship Projects & Open Source Contributions

| Project | Role | Architecture & Stack | Verifiable Engineering Highlights |
| --- | --- | --- | --- |
| [agent-runtime](https://github.com/ROM4n2/agent-runtime) | Author | Go 1.24+ · Worker Pool · SQLite WAL | Async Agent harness; CAS queue & push scheduler; token-level SSE; upstream retry & token metering; 21 ADRs; 545 tests (race clean) |
| [blind-llm-eyes](https://github.com/ROM4n2/blind-llm-eyes) | Author | Go 1.24+ · net/http · singleflight · AIMD | Streaming vision proxy (22,109 LOC); errgroup parallel image processing 39.7 s -> 19.8 s (-50%, bench receipt); singleflight dedup; sharded LRU + SQLite cache; 559 tests (race clean, 0 skips) |
| [DeLector](https://github.com/ROM4n2/DeLector) | Author | Python 3.11 · Go 1.24+ · FastAPI | German CEFR A1-C1 reader & exam workbench (v5.24.2); offline-first spaCy NLP + FSRS; Go companion agent & supervisor daemon; cross-platform in-app update w/ SHA-256 gate (ADR-0034, 37 ADRs); Python off first-screen path (TTFD 3410.5 -> 1034 ms, A/B receipt, ADR-0032/0033); 361 merged PRs; 3,272 pytest + 218 Go tests |
| [defensive-skills](https://github.com/ROM4n2/defensive-skills) | Author | Python · AST Gate · Mutation Testing · MCP | AI coding-agent harness & conformance gates; 28-skill tree (27 sub-skills + router), 3-tier disclosure & budget gates; AST authorization gates; 115 tests |
| [google/adk-go](https://github.com/google/adk-go) | Contributor | Go · GORM · Agent toolkit | 3 PRs under review (none merged yet): [#1823](https://github.com/google/adk-go/pull/1823) GORM TablePrefix isolation · [#1978](https://github.com/google/adk-go/pull/1978) value-configured launcher Runnable · [#1990](https://github.com/google/adk-go/pull/1990) live tool responses across reconnect |
| [Qingjian](https://github.com/qingjian-team/qingjian) | Contributor | Rust · IME Engine & CLI | 26 merged upstream PRs: [#720](https://github.com/qingjian-team/qingjian/pull/720) date parser · [#794](https://github.com/qingjian-team/qingjian/pull/794) custom phrases · [#825](https://github.com/qingjian-team/qingjian/pull/825) dual/full pinyin mixed typing |

---

### Availability & Collaboration

- **Primary - Remote Engineering Roles**: `Go Backend` / `Agent Infrastructure & Harness` · internship, long-term part-time, or full-time remote · 4-5 days/week · 3-6+ months.
- **Parallel - Fixed-Scope Project Work**: Go concurrency audits, MCP / CLI tooling, race-clean receipts. Single-item scope, written acceptance criteria, platform escrow or milestone payment.
- **Technical Pitch**: Hand me a goroutine leak, a cascading cancellation race, or an AST gate leaking edge cases; root cause plus passing deterministic receipts.

---

### Tech Stack & Core Competencies

- **Primary Languages**: `Go (1.24+)` · `C/C++` · `Python (3.11+)`
- **OSS Collaboration**: `Rust` (upstream PR delivery; not a service offering)
- **Systems & Concurrency**: CSP / Goroutines / Channels · `context.WithCancelCause` · Worker Pool & Two-Phase Shutdown · `singleflight` (N->1 dedup) · AIMD Congestion Control · Linux POSIX · Docker · Low-Latency SSE Streaming
- **Agent Harness & Guardrails**: ReAct Loop · AST Conformance Gates · Adversarial Mutation Testing · Model Context Protocol (MCP) · FTS5+vec0 RRF Hybrid Retrieval
- **Data & Persistence**: SQLite (WAL, Two-Tier sharded locks, CAS transactional queue) · Redis · MySQL · Local-First Storage
- **Engineering Gates**: Strict TDD · Adversarial Mutation Testing · Monolith Decoupling · Zero-Leak Resource Lifetimes

---

### Engineering Principles & Invariants

1. **Zero-Hallucination (Physical Evidence Over Claims)**: Statements, benchmarks, and bug fixes require automated execution receipts and verifiable test outputs before landing.
2. **Anti-Sycophancy & Guard Clauses Flattening**: Maximum two indentation levels; branch boundaries enforced early without nested logic drift.
3. **Local-First & Zero Leaks**: Deterministic RAII/context lifetimes; fully functional offline without unvetted cloud dependencies.

---

### Reproduce a receipt

```bash
# Deterministic Evidence Probe: clone & run race detector on flagship runtime
git clone --depth 1 https://github.com/ROM4n2/agent-runtime.git && cd agent-runtime && go test -race -count=1 ./...
```

---

### Contact & Identity

- **Email**: [beianderen@gmail.com](mailto:beianderen@gmail.com)
- **GitHub Profile**: [https://github.com/ROM4n2](https://github.com/ROM4n2)
- **Public Keys**: SSH keys available at [https://github.com/ROM4n2.keys](https://github.com/ROM4n2.keys)
- **Collaboration**: Open to remote engineering roles in Go concurrency runtime design, autonomous agent harnesses, and systems infrastructure; limited fixed-scope project work alongside.

<details>
<summary>中文简介</summary>

- **风格**: 测试先行、以回执为证。每个结论都附带 race detector 运行结果、A/B 基准或 ADR。偏好守卫语句而非深层嵌套,偏好本地优先而非云依赖。
- **兴趣**: 取消语义与 goroutine 生命周期、Agent harness 护栏(AST 门禁、变异测试、MCP)、本地优先存储与混合检索。
- **现状**: 持续迭代 DeLector 5.x,在 google/adk-go 有 3 个 PR 在审,欢迎远程 Go 后端与 Agent 基础设施岗位。

</details>
