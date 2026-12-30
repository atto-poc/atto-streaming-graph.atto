# atto-streaming-graph.atto

Experimental AttoLang proof of concept. The actual source graph in
`src/main.atto` executes locally on LLVM, Cranelift and .NET NativeAOT.

## Tip-of-spec source (2026-12-25, TARGET SOURCE)

The earlier design modules and benchmark target [atto-spec](https://github.com/atto-lang/atto-spec) (`79303cef`), including TARGET constructs no compiler accepts yet. **NOT_EXECUTED.** The demo runs a pure single-owner fold and a sharded actor pipeline (`EdgeLog -> ShardRouter -> VertexShard[N] -> Checkpointer`, with in-band checkpoint barriers and exact backpressure accounting). The current executable `src/main.atto` uses the same topology with four
vertex shards and modern typed local channels. Both lanes compare the
incremental graph with an independent batch oracle at **every** checkpoint. [docs/TIP_CONSTRUCTS.md](docs/TIP_CONSTRUCTS.md) maps each construct to its spec chapter and lists the bugs fixed in this pass. One example: the old fixture threw on its own duplicate replay, so it could never pass.

## Executed native integration

The modern entry point owns a sparse adjacency set and a separately
computed last-operation batch oracle. The pure lane and four-shard actor
lane verify exact edges, degrees, and bounded reachability. EdgeLog retains
the fresh revision prefix; a checkpoint barrier reaches each shard in FIFO
order. The producer waits for acknowledgement before admitting the next
window. Full channel probes recover the original owner, and each retry
transfers it once. All queues are bounded; the root joins seven tasks,
checks all queues drained and retires all actors.

The actual source runs the seven-delivery replay fixture and 1,000 seeded fresh
updates (1,113 deliveries including replays). All three active AOT compilers
passed 29 independent checkpoint rows at one and four root carriers.
See [native parity and performance](docs/NATIVE_PARITY.md).

<!-- atto-poc-roadmap-v1 -->
## Borrowing from two owners

[Checkpoint visibility](src/checkpoint_view.atto) reads the previous snapshot while a shard
lags, then the pending snapshot once both shards reach the barrier. The two arguments and
result share `lt=snapshot`. Only the edge count leaves the read. The guest exits with `17`,
the change in visible edge count.

Run this standalone example with a compiler that supports the
[named lifetime syntax](https://github.com/atto-lang/atto-spec/blob/6c0d0d0c635c2bd10efd3206b806289c95d13928/spec/27-inferred-lifetimes.md).
The `lt!` binder is part of the signature. Ordinary calls infer their loans.

## Implementation roadmap

Proposed work, not verified functionality. Preserve existing evidence and holds.

**First executable demo:** Update a small graph and compare reachability with batch computation.

### Architecture
- edge log
- adjacency index
- incremental operator
- snapshot oracle

Use typed operations, explicit state ownership, bounded queues and replaceable I/O adapters.

### Milestones
1. Define state, operations, errors, package entry point and deterministic reference fixture.
2. Implement the components above and compare the demo against the reference.
3. Add applicable concurrency, cancellation, backpressure, resource bounds and negative tests.
4. Add applicable persistence and networking; exercise interruption, duplication and recovery.
5. Check domain invariants through property tests and bounded model checking or SMT where appropriate; record assumptions and counterexamples.
6. Qualify real guest execution and benchmark throughput, p50/p95/p99 latency, peak memory and allocations on pinned workloads.

### Acceptance
- Incremental graph result equals reference for same revision.
- Distinguish planned, implemented, executed, host-only, unsupported and NOT_EXECUTED; zero-step CI is not evidence.
- Test applicable Java, Rust, LLVM, Forge, Cranelift, .NET, WASM and JS independently. AOT/zero guest GC are targets where supported; pin source/compiler SHAs and runner receipts.
- Keep reproducible fixtures and report compiler/runtime/library gaps upstream.

Layout: `src/` domain/adapters, `tests/` fixtures, `formal/` models, `bench/` workloads, `docs/` evidence. See [spec](https://github.com/atto-lang/atto-spec) and [POC conformance](https://github.com/atto-poc/atto-poc-conformance).
<!-- /atto-poc-roadmap-v1 -->

<!-- atto-poc-implementation-v2 -->
## Detailed implementation design (proposed)

**Components:** Edge log, vertex shard actors, versioned adjacency store, incremental operator. Use explicit owners and bounded typed messages.

### Algorithm and implementation order
Start with directed edge insert/delete and degree counts; propagate changes to affected vertices; checkpoint graph revision, then implement bounded reachability recalculation.

### Executable acceptance workload
Apply 1000 seeded updates and compare every checkpoint with full batch graph computation; test duplicates, self-loops and deleted vertices.

### Formal obligations
Incremental result equals batch graph at same revision; monotonic revisions and bounded queues. Record model scope, assumptions and counterexamples; model-only evidence is not guest evidence.

### Performance experiment
Updates/sec, affected vertices/update, retained graph memory. Pin workload and source/compiler SHAs; record actual runner, allocation and peak memory.

### Delivery gates
1. Deterministic Atto fixture and independent oracle with negative cases.
2. Real guest integration, bounded-resource and interruption tests.
3. Formal checks and applicable backend parity; AOT and zero-guest-GC require measured evidence. Zero-step CI is NOT_EXECUTED.
<!-- /atto-poc-implementation-v2 -->
