# Relieve • Bevy browser experiment

[Try the live experiment](https://n9199.github.io/OpenRM/experiments/bevy/). Drag with one finger to orbit. Pinch to zoom and move two fingers together to pan. Tap a building to see its height and follow its link to the main viewer. Panorama resets the camera. Mapocho, Gran Torre and Planta match the main viewer’s presets. Browsers without WebGL 2 show a rotating 2D map and skip the WASM download. See [the design assessment](../../docs/bevy.md). It uses the same OSM data and policy as Relieve. The generated WebAssembly, JavaScript bindings and Cargo target directory stay out of git.

## Use the pinned renderer

The [release workflow](../../.github/workflows/renderer.yml) packages a tested pair independently. Pages promotes the version selected by [renderer.lock](renderer.lock). With GitHub CLI available, run the following in a fresh checkout from the repository root. This leaves locally built artifacts alone if the destination already contains files.

```sh
(
  set -e
  cd experiments/bevy
  gh release download "$(head -1 renderer.lock)" -R N9199/OpenRM -p relieve.js -p relieve_bg.wasm -D pkg
  (cd pkg && tail -n +2 ../renderer.lock | sha256sum -c -)
)
```

See the [integrated pilot guide](../../docs/pilot.md) for the data package and walking controls.

## Build from source

Run these commands at the repository root using rustup, Bash, Python 3 and a current Chromium or Firefox with WebGL 2. Tested with Rust 1.101.0. The matching wasm-bindgen CLI version matters. Prebuilt [release binaries](https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.131) can replace the install command.

```sh
rustup target add wasm32-unknown-unknown
cargo install wasm-bindgen-cli --version 0.2.131 --locked
bash experiments/bevy/build.sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the experiment](http://127.0.0.1:8000/experiments/bevy/) and drag to orbit. Right-drag or Shift-drag to pan, scroll to zoom and use WASD to move in 14 m steps. Serve the whole checkout so relative imports resolve. Use a release build. Debug WebAssembly can require several gigabytes of working memory while generating bindings.

## Run the checks

After building, execute from the repository root. Set CHROMIUM to use a local Chromium executable instead of the Playwright installation.

```sh
uv run --with playwright==1.62.0 python -m playwright install chromium
uv run --with playwright==1.62.0 --with pillow==13.0.0 python experiments/bevy/smoke.py
TEST_FALLBACK=1 uv run --with playwright==1.62.0 --with pillow==13.0.0 python experiments/bevy/smoke.py
python3 experiments/bevy/size.py
```

The smoke test serves the checkout on loopback, verifies the record count, checks for a nonempty rendered city in the centre of the frame and checks rendered changes on a 390 × 844 touch viewport for orbit, pinch, pan, presets, wheel and keyboard. It also taps a building and checks its link. It uses software WebGL. The size script reports raw and gzip bytes per startup resource. These figures exclude HTTP overhead and assume a cold cache.

The optional **Check Bevy experiment** Actions workflow runs on manual dispatch only. It contains no deployment step or Pages write permission. The separate Pages workflow builds this experiment from source and stages it under experiments/bevy/ alongside the main viewer.

## Reproduce the size comparison

Run these at the repository root. Each build replaces the local pkg files. Run the smoke test after each build to compare the two camera views on the same machine. The printed hashes are specific to your browser and renderer.

```sh
# Earlier settings, s and the default_app feature group
PROFILE=release bash experiments/bevy/build.sh --features full-app

# Bevy's WebAssembly size profile with the earlier feature group
bash experiments/bevy/build.sh --features full-app

# Compare an optional Binaryen pass after generating the bindings
WASM_OPT=wasm-opt bash experiments/bevy/build.sh

# Restore the normal experimental build
bash experiments/bevy/build.sh
```

The default experiment uses z, fat LTO and one codegen unit. These settings increase link cost. The smaller feature set keeps the asynchronous executor and assets and drops the explicit request for Bevy's default_app group. Use full-app to restore its logging plugin, states and automatic type registration when needed. Some dependencies still use logging internally. This switch does not enable all of Bevy's default features.

Binaryen is optional. The comparison used version 134.a with -Oz, preserving the input module's target features. Enabling every proposed WebAssembly feature produced a file our Node runtime could not validate. See the [measurements](../../docs/bevy.md) before choosing a post-processing pass.
