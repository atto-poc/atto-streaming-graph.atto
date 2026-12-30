#!/usr/bin/env python3
"""Execute the real compiled guest and independently validate checkpoints."""
import argparse
import json
import os
import subprocess
import time


def fixture():
    return [
        (1, 1, 2, True), (2, 1, 3, True), (3, 2, 3, True),
        (1, 1, 2, True), (4, 3, 3, True), (5, 1, 3, False),
        (6, 1, 3, True),
    ]


def workload():
    state = 20261223
    fresh = []
    deliveries = []

    def below(bound):
        nonlocal state
        state = (state * 1103515245 + 12345) % 2147483647
        return state % bound

    while len(fresh) < 1000:
        if fresh and below(10) == 0:
            deliveries.append(fresh[below(len(fresh))])
            continue
        update = (len(fresh) + 1, below(50), below(50), below(4) != 0)
        fresh.append(update)
        deliveries.append(update)
    return deliveries


def checkpoints(deliveries, every, lane):
    live = set()
    watermark = affected = 0
    rows = []
    for revision, src, dst, insert in deliveries:
        if revision <= watermark:
            continue
        assert revision == watermark + 1
        watermark = revision
        edge = (src, dst)
        if insert and edge not in live:
            live.add(edge)
            affected += 1
        elif not insert and edge in live:
            live.remove(edge)
            affected += 1
        if revision % every == 0:
            rows.append((lane, revision, len(live), affected))
    return rows


def verify(output):
    rows = []
    for line in output.splitlines():
        lane, revision, retained, affected = line.split()
        rows.append((lane, int(revision), int(retained), int(affected)))
    expected = []
    ledgers = []
    for log, pure_every, actor_every in [(fixture(), 1, 2), (workload(), 100, 100)]:
        expected.extend(checkpoints(log, pure_every, "pure"))
        expected.extend(checkpoints(log, actor_every, "actor"))
        fresh = max(row[0] for row in log)
        barriers = fresh // actor_every
        bound = len(log) + barriers + 1 + fresh + barriers + 1 + fresh + 4 * (barriers + 1)
        ledgers.append((len(log), fresh, bound))
    actual = [row for row in rows if row[0] != "ledger"]
    assert actual == expected, (actual, expected)
    ledger_rows = [row for row in rows if row[0] == "ledger"]
    assert len(ledger_rows) == len(ledgers)
    for (_, deliveries, fresh, blocked), (want_deliveries, want_fresh, bound) in zip(ledger_rows, ledgers):
        assert (deliveries, fresh) == (want_deliveries, want_fresh)
        assert 0 <= blocked <= bound
    assert ledger_rows[-1][3] > 0, "seeded pipeline did not exercise backpressure"
    return {"checkpoints": len(actual), "ledgers": ledger_rows, "fresh_updates": 1006}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--carriers", type=int, choices=[1, 4], required=True)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("supply the compiled guest command after --")
    env = dict(os.environ, ATTO_ROOT_CARRIERS=str(args.carriers))
    started = time.monotonic()
    result = subprocess.run(command, env=env, text=True, capture_output=True, timeout=args.timeout)
    if result.returncode != 0:
        raise RuntimeError((result.returncode, result.stdout, result.stderr))
    evidence = verify(result.stdout)
    evidence.update(elapsed_seconds=time.monotonic() - started, carriers=args.carriers, command=command)
    print(json.dumps(evidence))


if __name__ == "__main__":
    main()
