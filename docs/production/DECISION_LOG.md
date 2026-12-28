# DBZ Pain — Engineering & Production Decision Log

| Date | Decision | Rationale |
| :--- | :--- | :--- |
| 2026-12-19 | Standardized on native **IKEMEN GO v0.99.0** (`x86_64` macOS) | Matches authentic M.U.G.E.N / Hyper DBZ architecture, native `RemapSprite`, 1280×720 localcoord, native PS5 DualSense support, and smooth offline testing. |
| 2026-12-19 | Switched GitHub remote to `steezytoine-cyber/DBZ-Pain` | Creator's legacy `steezocodes` account was unrecoverable; new private repository caches Classic PAT in macOS Keychain for reliable checkpoint pushes. |
| 2026-12-27 | Zeroed `air.gethit.groundlevel` & `down.bounce.groundlevel` to `0` (`c085c47`) | Eliminated inherited `kfm720` `100px` underground knockdown offset that caused floor clipping and `State 5050` freeze. |
| 2026-12-28 | Adopted **Master Production Directive V2.0** (Phase 0 + Phase 1 first) | Establishes strict Creative Direction & Protected Scouter Health Meter lock, persistent `docs/production/` intelligence, and clean Phase 1 input/Ki/cleanup standardization before Phase 2 fighter differentiation. |
| 2026-12-28 | Purged all 24 stock `kfm720` motion-input `[State -1]` blocks from fighter `.cmd` files | Leftover KFM quarter-circle/FF motions fired ghost moves and silently deducted `-330` / `-1000` Ki during analog stick play; removing them eliminates phantom deductions and unintended normal fallthroughs. |
| 2026-12-28 | Added `var(23) = 1` in `[Statedef -2]` on any `hold_z + face` press & separated Air `R1+○` (`1118`, `-500` Ki) from `Tap R1` (`1117`, `-250` Ki) and removed `command = "a"` from Air `3056` | Strictly enforces the locked Ki economy (`R1+□=500`, `R1+△=1000`, `R1+○=500`, `R1+×=2000`) and prevents insufficient-Ki `R1+Face` attempts from leaking into normal attacks or `Tap R1`. |
| 2026-12-28 | Added `var(34)` release latch on `State 3500` + tracked cinematic Explod IDs (`3510–3512`) + progressive combo damage dampener | Prevents held-button double-transformation deductions, guarantees cinematic cleanup on interrupt/KO/round-end, and prevents infinite combo damage spikes. |
| 2026-12-28 | Deferred Phase 2 fighter move splits (`Super Dragon Flight`, `Big Bang / Galaxy Breaker`, distinct Ultimates) | Strictly adheres to Section 25 execution gate — stop after Phase 0 + Phase 1 stabilization for creator review before major fighter redesigns. |
