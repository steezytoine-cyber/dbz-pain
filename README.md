# DBZ Pain

Double-click **Play DBZ Pain.command** on the Mac or open index.html in Chrome. Keep index.html, art.js, fight.js and the assets folder together. No network or installation is needed to play. If Chrome has an older copy open, reload it.

Connect the DualSense with a data cable, focus the game, then press a direction. The header reports when Chrome exposes the gamepad. Use left or right to choose and Cross or Enter to start. Triangle at character select or P starts practice with full meter and a passive opponent who survives at 1 HP. Press Esc or Share for selection, R for a restart or Cross after KO. M toggles sound.

| Action | DualSense | Keyboard |
|---|---|---|
| Move, jump, crouch | D-pad or left stick | Arrows |
| Dash | Double tap horizontal | Double tap horizontal |
| Three-hit chain | Tap Square three times | J |
| Heavy / launch | Triangle / down + Triangle | I / down + I |
| Evade | Direction + Cross | Direction + K |
| Guard | Hold L1 | Hold U |
| Special | Circle | L |
| Transform | R1 at full meter | O |
| Gohan reversal | L1 + R1 during an incoming attack | U + O |

## Matchup

**Teen Gohan** starts in his Cell Games base form. His two upgrades stop at Super Saiyan 2. The first lengthens perfect guard and the second speeds up movement and evasion. Tap Circle to feint. Guard just before impact, then press Circle during PERFECT. Follow the counter with Square, Triangle or Cross, or leave the controls neutral to return to guard for 12 frames. You can move or attack immediately during that guard, or hold L1 to keep blocking. The reversal spends the same full meter as a transformation.

**Vegeta** starts in Saiyan Saga armor. Tap Circle to shoot or hold and release to charge. Each R1 costs one full meter. The windup can be interrupted. The reveal clears shots and resets both fighters at a distance. Hold guard through the end.

| Form | Change |
|---|---|
| Super Saiyan | Double tap to dash after landing a heavy |
| Super Vegeta | Heavier damage, slower walk |
| Super Saiyan 2 | Faster charge |
| Super Saiyan God | Higher jump and faster movement |
| Super Saiyan Blue | Shorter charge again |
| Blue Evolved | Faster projectile |
| Ultra Ego | Damage rises as health falls |

Meter grows over time, on impact and when blocking. Heavy landings damage a tile twice before it stays broken. Footing stays level.

## Form advantage

Equal forms deal the same damage. A heavy deals 14 HP at equal strength. Against Ultra Ego, base Gohan deals 11 and takes 17. Super Saiyan 2 narrows that to 13 and 15. The game applies a single adjustment from −18% to +22% before rounding to whole HP. Ultra Ego’s low-health bonus fits inside this limit. Transformations restore no HP. Blocks and perfect guards still prevent damage.

## Development

The forms array in fight.js stores version-specific paths and zero-based starting slots. Both current starters use zero. Match logic runs at 60 steps per second. art.js draws the stage and poses. Run `node balance.cjs` for deterministic strike comparisons and CPU matches with different input delays. Run node test.cjs with Playwright available and Chrome installed to exercise the browser and simulated standard gamepad.

## Movement checkpoint · Antigravity / Codex handoff

Use the existing private steezocodes/breakfall main branch. Check git status before switching tools. Pull with git pull --ff-only from a clean checkout. Read AGENTS.md and push tested changes before switching back. Leave unrelated local changes alone.

- Walk with arrows, D-pad or left stick. Double tap left or right within 15 simulation ticks to dash. Forward covers more ground. After five ticks you can brake with the opposite direction, guard, jump or attack.
- Jump with Up. Steer horizontally or release to slow your drift.
- Land a grounded heavy (I / Triangle) or launcher (Down + heavy). Tap Up when PURSUE appears for one automatic flying kick. The input works during hitstop and for 8 ticks after a heavy or 13 after a launcher. Blocks and airborne hits do not grant pursuit.
- On defense, hold K / Cross during the approaching kick to evade. Choose a direction or let the game move you away. Practice mode gives you a passive target.

Run node balance.cjs directly. With Playwright and Chrome available run node movement.cjs, node smoke.cjs and node test.cjs sequentially. The last test refreshes screenshots. Set DBZ_PAIN_URL (or BREAKFALL_URL) to the running local game URL for the movement test, otherwise it opens index.html. Next playtest the pursuit cue and dash braking with a physical DualSense. Check for unintended double taps near the stick threshold before changing balance.
