#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
target=wasm32-unknown-unknown
if [[ $(wasm-bindgen --version) != 'wasm-bindgen 0.2.131' ]]; then
    echo 'Install wasm-bindgen-cli 0.2.131 to match Cargo.lock' >&2
    exit 1
fi
profile=${PROFILE:-wasm-release}
case "$profile" in
    release|wasm-release) ;;
    *) echo "PROFILE must be release or wasm-release" >&2; exit 2 ;;
esac
cargo build --locked --target "$target" --profile "$profile" "$@"
wasm-bindgen --target web --remove-name-section --out-dir pkg "${CARGO_TARGET_DIR:-target}/$target/$profile/relieve.wasm"
if [[ -n "${WASM_OPT:-}" ]]; then
    # Keep the input intact if Binaryen fails. Measure compressed sizes before adopting a pass.
    "$WASM_OPT" -Oz pkg/relieve_bg.wasm -o pkg/optimized.wasm
    mv pkg/optimized.wasm pkg/relieve_bg.wasm
fi
python3 size.py
