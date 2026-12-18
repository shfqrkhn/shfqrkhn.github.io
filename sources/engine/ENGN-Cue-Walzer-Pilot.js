/**
 * Walzer WASM completion-cue pilot (NOT inlined in builds yet).
 *
 * Contract for a future @@WALZER@@ marker:
 *   playWalzerCue({ muted, reducedMotion }) -> boolean  // true if Walzer played
 *
 * muted: document.documentElement.getAttribute('data-look') === 'ink'
 * reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches
 *
 * CSP: pilot app page needs wasm-unsafe-eval (or hash/nonce policy that allows the WASM bootstrap).
 * Fallback: call existing Web Audio beep() when Walzer unavailable or gated.
 */
export function playWalzerCue(_opts) {
  return false;
}