# Native graph source parity (2026-12-30)

Pinned application and independent test revision
`e2d84c6f203a12fde164cd81569bc3f99f95927e`, tree
`debacc7e517a730ffb4433b535eb157eefba8434`. All subsequent evidence and CI
changes preserve the application bytes.

| Backend | Compiler commit | Runtime |
|---|---|---|
| LLVM | `f9fb340650eaef5031004d6e9a1599fd2ed3c4de` | same |
| Cranelift | `c1472e167155148e1513a85f6d82dccc0c9c490a` | LLVM `c9838b18eaa3b9d3a3cf2313fe47bf8eb69c80a1` |
| .NET NativeAOT | `a3f17e8062050947395c574ec4247b4f66ebaae2` | same |

Each local macOS ARM64 native execution at one and four carriers passed
all 29 independent checkpoint rows, 1,006 fresh updates across the two
fixtures, and both pipeline ledgers. The long workload delivered 1,113
updates, of which 1,000 were fresh. Final live edges 627, changed
operations 711 (each changes one source vertex). Full-probe count varies
with scheduling and is required to be positive for the long workload.
Every channel is drained at completion. Independent channel owner recovery
conformance passed locally on all three backends. The exact final .NET
guest also passed 24 active graph SIGTERM interruption trials.

## Comparative performance

18/18 real native trials (three per backend/carrier), exact checkpoints
verified on every trial. Rate counts both pure and sharded lane fresh
updates (2,012 total/trial); elapsed time includes process startup,
deterministic fixture generation, oracle checks and retirement.
Same local machine with concurrent background work.

| Backend | 1 carrier updates/s | 4 carriers updates/s | Median RSS MiB (1/4) |
|---|---:|---:|---:|
| LLVM | 4159 | 4313 | 5.59 / 5.61 |
| Cranelift | 3640 | 3670 | 5.64 / 5.61 |
| .NET NativeAOT | 13260 | 9059 | 19.66 / 19.75 |

.NET leads throughput in this workload; the LLVM and Cranelift guests
use less peak memory. The shared benchmark script is
`tools/demo-parity/benchmark-graph.py` in atto-platform-conformance.
