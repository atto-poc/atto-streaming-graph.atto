#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD)" = "$DEMO_REVISION"
git rev-parse HEAD HEAD^{tree}
fetch_exact() {
  local repo="$1" revision="$2" tree="$3" directory="$4"
  git init -q "$directory"
  git -C "$directory" remote add origin "https://github.com/atto-lang/$repo.git"
  git -C "$directory" fetch -q --depth=1 origin "$revision"
  git -C "$directory" checkout -q --detach FETCH_HEAD
  test "$(git -C "$directory" rev-parse HEAD)" = "$revision"
  test "$(git -C "$directory" rev-parse HEAD^{tree})" = "$tree"
}
compiler_root="$RUNNER_TEMP/compiler"
fetch_exact "$COMPILER_REPOSITORY" "$COMPILER_REVISION" "$COMPILER_TREE" "$compiler_root"
runtime_root="$compiler_root"
if [[ "$BACKEND" == cranelift ]]; then
  runtime_root="$RUNNER_TEMP/runtime"
  fetch_exact atto-source.llvm c9838b18eaa3b9d3a3cf2313fe47bf8eb69c80a1 1586b455f6b630fae4b89060d08c6b08fe78fe28 "$runtime_root"
fi
source="$GITHUB_WORKSPACE/src/main.atto"
output="$RUNNER_TEMP/graph"
mkdir -p "$output"
case "$BACKEND" in
  cranelift)
    (cd "$compiler_root" && cargo build --locked --bin orescranelift)
    compiler="$compiler_root/target/debug/orescranelift"
    "$compiler" check-nominal-source-v1 "$source"
    "$compiler" emit-hosted-nominal-object-v1 "$source" > "$output/guest.o"
    bash "$runtime_root/scripts/build-native-source-cli.sh" "$output/guest.o" "$output/native"
    cat "$output/native/build-receipt.json"
    binary="$output/native/native-cli"
    ;;
  llvm)
    (cd "$compiler_root" && cargo build --locked --manifest-path nominal-compiler/Cargo.toml --bin atto-llvm)
    export ATTO_LLVM_COMPILER_ROOT="$compiler_root"
    export ATTO_LLVM_SOURCE_RUNTIME="$runtime_root"
    export ATTO_LLVM_NOMINAL_COMPILER="$compiler_root/nominal-compiler/target/debug/atto-llvm"
    export ATTO_LLVM_NOMINAL_CACHE="$output/cache"
    binary="$(python3 -B "$compiler_root/scripts/replay-native-nominal-source.py" --platform=cli --build-only "$source")"
    cat "$(dirname "$(dirname "$binary")")/build-receipt.json"
    ;;
  net)
    sudo apt-get update
    sudo apt-get install -y --no-install-recommends libsqlite3-dev
    python3 -B "$compiler_root/verification/build-native-source.py" linux-x64 "$source" --root "$GITHUB_WORKSPACE" --out "$output/native"
    cat "$output/native/build-receipt.json"
    binary="$output/native/AttoGuest"
    ;;
esac
test -x "$binary"
sha256sum "$binary"
for carriers in 1 4; do
  python3 -B tests/guest_probe.py --carriers "$carriers" -- "$binary"
done
