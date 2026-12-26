#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
target=wasm32-unknown-unknown
if [[ $(wasm-bindgen --version) != 'wasm-bindgen 0.2.131' ]]; then
    echo 'Install wasm-bindgen-cli 0.2.131 to match Cargo.lock' >&2
    exit 1
fi
cargo build --locked --target "$target" --release
wasm-bindgen --target web --remove-name-section --out-dir pkg "${CARGO_TARGET_DIR:-target}/$target/release/relieve.wasm"
python3 size.py
