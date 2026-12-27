// Orbit view only. Key events mark changes in direction. Frame time determines travel.
export function keyboardPan(enabled, move) {
  const held = new Set();
  let frame, last;
  function stop() {
    held.clear();
    cancelAnimationFrame(frame);
    frame = undefined;
  }
  function active() {
    const focus = document.activeElement;
    return enabled() && !document.hidden &&
      !document.querySelector("dialog[open]") && !focus?.shadowRoot?.querySelector("dialog[open]") &&
      !focus?.matches("input, textarea, select") && !focus?.isContentEditable;
  }
  function advance(now) {
    // Discard large time jumps after a stalled frame.
    const dt = Math.min(0.08, Math.max(0, now - last) / 1000);
    last = Math.max(last, now);
    const forward = +held.has("w") - held.has("s");
    const right = +held.has("d") - held.has("a");
    const up = +held.has("q") - held.has("e");
    const length = Math.hypot(forward, right, up);
    if (length && dt) move(forward / length, right / length, up / length, dt);
  }
  function tick(now) {
    if (!active()) return stop();
    advance(now);
    frame = requestAnimationFrame(tick);
  }
  window.addEventListener("keydown", e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return stop();
    const k = e.key.toLowerCase();
    if (!["w","a","s","d","q","e"].includes(k) || !active()) return;
    e.preventDefault();
    if (e.repeat || held.has(k)) return;
    const now = performance.now();
    if (held.size) advance(now);
    else {
      last = now;
      frame = requestAnimationFrame(tick);
    }
    held.add(k);
  });
  window.addEventListener("keyup", e => {
    const k = e.key.toLowerCase();
    if (!held.has(k)) return;
    if (!active()) return stop();
    advance(performance.now()); // Include taps shorter than a single frame.
    held.delete(k);
    if (!held.size) stop();
  });
  window.addEventListener("blur", stop);
  window.addEventListener("pagehide", stop);
  document.addEventListener("visibilitychange", stop);
  return stop;
}
