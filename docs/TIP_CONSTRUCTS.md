# Tip-of-spec Atto source: construct traceability

Status: **TARGET SOURCE, NOT_EXECUTED.** Written on 2026-12-25 against
[atto-spec](https://github.com/atto-lang/atto-spec) `main` @ `79303cef` and
[atto-platform-conformance](https://github.com/atto-lang/atto-platform-conformance)
`main` @ `98f24aa6e`.

Every `.atto` file in this repository now uses the newest ratified **and**
TARGET constructs, including ones no backend accepts yet. The goal is to give
the `atto-source.*` compilers a real, coherent program to converge on. Nothing
here is a claim of compiler support or guest execution.

## Layout

| File | Role |
| --- | --- |
| `src/graph_domain.atto` | Newtypes, value-class `Edge`, versioned `Adjacency` with invariants, barrier snapshots, live-edge reachability |
| `src/oracle.atto` | Independent batch oracle (dedupe by revision, last op per edge wins) and typed `Divergence` |
| `src/operators.atto` | `EdgeLog -> ShardRouter -> VertexShard[N] -> Checkpointer` actor graph with in-band barriers |
| `src/adapters.atto` | Barrier-inserting generator source, exact park accounting, checkpoint sink |
| `src/main.atto` | Demo: pure lane and actor lane, both compared with the oracle at every checkpoint |
| `tests/scenarios/streaming_graph_fixture.atto` | Executable fixture (must run, exit 0) |
| `formal/invariants.atto` | I1 to I5 as seeded properties over adversarial delivery |
| `bench/workload.atto` | Pinned 1000-update workload, checkpoint every 100 |
| `docs/evidence.atto` | Planned / implemented / executed ledger |

## Bugs fixed in this pass

- **The fixture could never pass.** It threw `non-monotonic revision` on the
  duplicate replay it included on purpose. A replay carries its original
  revision and must be skipped. It also asserted 3 live edges when the final
  graph has 4 (it forgot the re-inserted `1->3`).
- **Reachability ignored deletes.** `BatchOracle.reach_within` walked raw log
  inserts, so a deleted edge still counted as reachable. Reachability now runs
  over the live snapshot only.
- **Type error:** `Array<Array<int>> targets = new Array<Array<Array<int>>>()`.
- **Unterminated loops:** `while do readch ...` in the pipeline and sink never
  exited, because a closed channel had no exit arm. The sink now ends on
  channel close, cancellation or a stall timeout.
- **Wrong park count:** the source sent first and then asked `is_full()`, which
  counted a park whenever a send just filled the last slot. It now probes with
  `try_send` (`Accepted | Full(T) | Closed(T)`) before the suspending send.
- **Actor rules:** direct actor-state access, a synchronous `pub fnc` on an
  actor, two same-arity `receive` overloads distinguished only by payload
  tuple, and fields used without `self` all violated
  `decisions/2026-12-22-actor-hop-fences.md`. They are replaced by sealed
  `handle_state`, typed request/reply and one `receive` per actor over a union
  type.
- **Checkpoint revision:** the merged revision is now an in-band barrier.
  Taking the minimum shard watermark would have been wrong, because an idle
  shard's watermark lags the stream.
- **The bench compared only the final state.** The README requires every
  checkpoint; it now compares every 100 updates.
- **Non-exhaustive match:** `docs/evidence.atto` matched only two of six
  statuses.

## Owner rules applied (2026-12-26)

These three rules come from the language owner. They are enforced with
`tools/lint_atto_owner_rules.py` (in the session workspace) and take precedence
over older spec examples that differ:

1. **Explicit returns.** A value-producing `{ ... }` block (a match arm block, a
   lambda body such as a `handle_state` callback, a `maybe ... else` arm) ends
   with `^ value`. Implicit results are allowed only in
   `if x then y else z fi` and in `::` callable bodies.
2. **`using ... as @name`.** A `using` scope binds a const alias with `@`, or a
   const-mut alias with `mut @` when the scope mutates the resource (writes,
   commits, accepts, sets span attributes).
3. **Ownership sigils at call sites only.** `take!`, `share!` and `copy!`
   appear on arguments, never in parameter, field or return types. Signatures
   use `mut` and `rebind`. `borrow!` is not written; borrowing is implicit,
   and a writable loan is `mut x`.

## Constructs used, and where they are specified

| Construct | Spec source | Used in |
| --- | --- | --- |
| `import x from std.y;`, `+src/...` project sources | `language/static-imports-v2.md` | all |
| `define newtype ... where ... end` | `language/opaque-newtypes-bounds-const-generics-v1.md` | graph_domain |
| `define value class` with `eq` equality | `language/value-classes-v1.md` | graph_domain |
| Constructor overloading by arity, `self(...)` chaining | `spec/27-aot-overloads-nested-and-binary-patterns.md` §1 | graph_domain, adapters |
| `mtd (self: T)` receivers, `::` bodies, `^` return | `language/callable-body-styles-v1.md`, `language/return-shorthand-and-sequences-v1.md` | graph_domain, adapters |
| `requires` / `ensures` / class `invariant` | `language/design-by-contract-v1.md` | graph_domain, oracle, adapters |
| Return-first headers `fnc T <- name` | `language/return-first-and-begin-callables-v1.md` | oracle |
| `define layout ... representation SoA` | `language/define-layout-v1.md` | graph_domain |
| Map/Set literals and mutation, `get_or_insert` | `language/inline-collection-literals-v1.md`, `language/map-mutation-api-v1.md` | graph_domain, operators |
| Persistent immutable sets for snapshots | `language/persistent-immutable-collections-v1.md` | graph_domain, oracle |
| Head/tail list patterns `[v \| rest]`, `[]` | `spec/27-aot-overloads-nested-and-binary-patterns.md` §2 | graph_domain |
| Typed `match<T>` arms, tuple subjects, `when` guards | `language/typed-match-switch-arms-v1.md` | all |
| Record patterns `{status: X, receipt: None}` | `spec/27-aot-overloads-nested-and-binary-patterns.md` §2 | evidence |
| `\|>` stages | `language/pipeline-control-subject-patterns-v1.md` | oracle |
| Lazy iterators with bounded `collect(max_items=)`, `group_by`, `fold` | `language/iterator-stream-lazy-v1.md` | oracle, graph_domain |
| `fnc *gen`, `yield`, `yield*` | `language/iterator-stream-lazy-v1.md` | adapters, formal, bench |
| `define actor ... receives A \| B emits C`, `emit(...)` | `language/declared-actor-pipe-signatures-v1.md` | operators |
| `a pipe b`, fan-in pipes, `actor pipe channel`, `channel pipe actor` | `language/actor-pipe-port-contracts-v1.md`, `language/mixed-endpoint-pipe-v1.md` | operators, main |
| `define serial actor` (one live receive across suspension) | `spec/05-actors-and-state.md` | operators |
| Sealed `handle_state(critical-read \| critical-write ...)` | `decisions/2026-12-22-actor-hop-fences.md` | operators |
| `init {}` + `take_init()` + `spawn ... with { init resources }` | `language/actor-spawn-options-v1.md` | operators |
| Typed request/reply `actors.UnaryRequest<R>` | `language/actor-job-envelope-v1.md` | operators, main |
| `define supervisor`, `spawn_actor(..., restart: #permanent)`, `escalate` | `spec/13-supervisor-hierarchies.md` | operators |
| Typed pub/sub topics, `try_publish(share! x)` | `language/actor-pubsub-v1.md` | operators |
| `terminate!` | `language/actor-lifecycle-bang-v1.md` | operators, main |
| Immediate probes `try_send` -> `Accepted` / `Full(T)` / `Closed(T)` | `spec/27-channel-immediate-probes.md` | adapters |
| `<<` / `>>` channel and stdout I/O | `language/io-direction-shorthand-v1.md` | adapters, main |
| Select arm policies `once` / `case`, timer arms | `language/select-arm-policies-v1.md`, `language/timers-and-sleep-v1.md` | adapters |
| Counted select `select<T>(n) over`, `select_stream`, `for await const x of` | `language/counted-select-v1.md` | adapters, operators |
| `task<T> { }`, `TaskFuture`, `do nb task` | `language/typed-task-payload-sync-v1.md`, `language/task-future-control-v1.md` | main, operators |
| `mut` writable loans (no `borrow!` sigil) that never cross an actor hop | `spec/04-ownership-and-memory.md`, `decisions/2026-12-22-suspension.md` | adapters, main |
| `using telemetry.span(...)`, `with timeout(...)` | `spec/27-telemetry-source-identity-and-tracing.md`, `language/scoped-resource-timeout-v1.md` | operators, main, bench |
| `trap!`, `defer`, `unless`, `guard` | `language/trap-result-v1.md`, `decisions/2026-12-22-drop-cleanup-ordering.md`, `spec/ifnot-unless.md`, `spec/29-guard.md` | main, tests |
| `with { }` copy-update | `language/with-copy-update-v1.md` | tests |
| `#[test]`, `import assert from std.assert;` | `language/unified-annotations-attributes-v1.md`, `language/standard-assert-module-v1.md` | tests, formal |
| Compile-time `define const` obligations | `language/compile-time-constants-v1.md` | formal |
| Checked integer arithmetic (no silent wrap) | `decisions/2026-12-22-arithmetic.md` | formal, bench |

## Not used, on purpose

- `overload` (not a keyword), `_blocking` helpers (rejected by
  `decisions/2026-12-22-suspension.md`), and integer literal suffixes or
  `0x` / `0b` literals (not in the portable lexer).
- Applying a `define layout` to a collection binding: the declaration exists,
  but the opt-in spelling is not specified yet, so the bench does not invent one.

## Assumption the pipeline relies on

Barriers are correct only if each mailbox keeps **per-sender FIFO order**, so
that `Barrier(r)` reaches a shard behind every update at or below `r` that the
router sent it. Any backend that runs `src/operators.atto` must guarantee this,
or the Checkpointer will report a divergence that isn't real.
