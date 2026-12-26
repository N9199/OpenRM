# Relieve • Bevy browser experiment

This is a local rendering test, isolated from the published viewer. See [the design assessment](../../docs/bevy.md). It uses the same OSM data and policy as Relieve. The generated WebAssembly, JavaScript bindings and Cargo target directory stay out of git.

## Try it

Run these commands at the repository root using rustup, Bash, Python 3 and a current Chromium or Firefox with WebGL 2. Tested with Rust 1.101.0. The matching wasm-bindgen CLI version matters. Prebuilt [release binaries](https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.131) can replace the install command.

```sh
rustup target add wasm32-unknown-unknown
cargo install wasm-bindgen-cli --version 0.2.131 --locked
bash experiments/bevy/build.sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the experiment](http://127.0.0.1:8000/experiments/bevy/) and rotate with the slider. Serve the whole checkout so relative imports resolve. Use a release build. Debug WebAssembly can require several gigabytes of working memory while generating bindings.

## Run the checks

After building, execute from the repository root. Set CHROMIUM to use a local Chromium executable instead of the Playwright installation.

```sh
uv run --with playwright==1.62.0 python -m playwright install chromium
uv run --with playwright==1.62.0 --with pillow==13.0.0 python experiments/bevy/smoke.py
python3 experiments/bevy/size.py
```

The smoke test serves the checkout on loopback, verifies the record count, checks for a nonempty rendered city in the centre of the frame and compares pixels after rotating. It uses software WebGL. The size script reports raw and gzip bytes per startup resource. These figures exclude HTTP overhead and assume a cold cache.

The optional **Check Bevy experiment** Actions workflow runs on manual dispatch only. It contains no deployment step or Pages write permission. The separate Pages workflow stages only the existing static application.
