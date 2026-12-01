<div align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="assets/story-light.svg">
    <img src="assets/story-dark.svg" alt="ROM4n2: goroutines in, receipts out. A continuous trace: concurrency runtime demo, 4,713 tests across four flagship repositories with the race detector clean on both Go runtimes, benchmarks of 50 percent faster image processing and 70 percent faster time to first display, and an interest flame graph. Currently open to remote Go backend and agent infrastructure roles.">
  </picture>
</div>

### Repositories & Receipts

| Project                                                                                        | Focus                                                                                                                              | Links                                                                                                                                                                                                                                                                                    |
| ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [agent-runtime](https://github.com/ROM4n2/agent-runtime)                                       | Go 1.24+ agent harness: CAS queue, token-level SSE, upstream retry & metering                                                      | 28 ADRs · race-clean                                                                                                                                                                                                                                                                     |
| [blind-llm-eyes](https://github.com/ROM4n2/blind-llm-eyes)                                     | Go 1.24+ streaming vision proxy: `singleflight`, AIMD, `errgroup` pipeline                                                         | -50% latency · race-clean                                                                                                                                                                                                                                                                |
| [DeLector](https://github.com/ROM4n2/DeLector)                                                 | Offline German CEFR A1-C1 reader: Go + Python 3.11, spaCy, FSRS                                                                    | -70% TTFD · active 5.x                                                                                                                                                                                                                                                                   |
| [defensive-skills](https://www.google.com/search?q=https://github.com/ROM4n2/defensive-skills) | Agent-harness conformance gates: AST checks, mutation testing, MCP                                                                 | 28-skill tree · 3-tier disclosure                                                                                                                                                                                                                                                        |
| Upstream                                                                                       | [google/adk-go](https://github.com/google/adk-go) (Go / GORM) · [Qingjian](https://github.com/qingjian-team/qingjian) (Rust / IME) | [adk-go PRs](https://www.google.com/search?q=https://github.com/google/adk-go/pulls%3Fq%3Dis%253Apr%2Bauthor%253AROM4n2) · [26 merged Qingjian PRs](https://www.google.com/search?q=https://github.com/qingjian-team/qingjian/pulls%3Fq%3Dis%253Apr%2Bis%253Amerged%2Bauthor%253AROM4n2) |

### Reproduce

```bash
git clone --depth 1 https://github.com/ROM4n2/agent-runtime.git && cd agent-runtime && go test -race -count=1 ./...
```

### Contact & Availability

- **Open to**: remote Go backend / agent infrastructure roles (internship, part-time, or full-time, 3-6+ months) and fixed-scope concurrency audits or MCP / CLI tooling.
- **Reach**: [beianderen@gmail.com](mailto:beianderen@gmail.com) · [SSH keys](https://www.google.com/search?q=https://github.com/ROM4n2.keys)

<details>
<summary>Full Stack</summary>

Go 1.24+ · C/C++ · Python 3.11+ · Rust (upstream PRs) · `context.WithCancelCause` · worker pool · `singleflight` · AIMD · SQLite WAL · CAS queue · Redis · MySQL · SSE · FTS5+vec0 RRF

</details>
