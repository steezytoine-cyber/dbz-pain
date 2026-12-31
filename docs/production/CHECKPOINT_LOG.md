# DBZ Pain — GitHub Checkpoint & Recovery Log

Configured Remote: `origin` → `https://github.com/steezytoine-cyber/DBZ-Pain.git` (redirect canonical: `steezytoine-cyber/dbz-pain`, Private)  
Primary Branch: `main`

---

## Verified Checkpoint History

| Checkpoint | Commit Hash | Summary | Sync Status |
| :--- | :---: | :--- | :--- |
| **M1–M2.1** | `11bb4af` | Native IKEMEN GO v0.99.0 Intel macOS build, DualSense Left Stick, dual-function L1/R1, Counter Breaker `Clsn1` fix | Pushed to `origin/main` |
| **M3 / M3.2** | `6cea739` | Scouter Health Meter & Ki Visor, 8-Way Flight, Super Dash, Beam Struggles, Clashes, 11-char Chrome Logo | Pushed to `origin/main` |
| **M4 / M4.1** | `aa35268` | Canon Transformation Ladders, hand-drawn SSJ2 Gohan (`assets/gohan-ss2.png`), flowing additive auras, 400-hit Pain Rush | Pushed to `origin/main` |
| **M4.2** | `da89c5c` | `RemapSprite` form lock across all 11 guard states, 256 alpha-clipped progressive battle-damage sprites, freestyle MvC chains + `Hold △` Dig-In | Pushed to `origin/main` |
| **M4.3 / M4.3b** | `c085c47` | Budokai eye cut-ins, white-out transforms, cosmic speedlines, mid-air specials/beams, floor-stuck knockdown fix (`air.gethit.groundlevel = 0`) | Pushed to `origin/main` |
| **Phase 0 Audit** | `ea243ef` | Phase 0 full repo/engine audit, protected Scouter HUD SHA-256 baseline, 11-document `docs/production/` suite | Pushed to `origin/main` |
| **Phase 1 Combat** | `b3ec1ba` | Pure DBZ CMD (0 KFM ghosts), 5-frame buffer, strict `hold_z` isolation, locked Ki economy, `var(34)` transform latch, `var(35)` chain separation, overlay cleanup (`3510/3511/3512`), combo scaling, `tools/verify_phase1.py` | Pushed to `origin/main` |
| **Phase 1.1 Hotfix** | `0b7897e` | Stripped unused KFM blocking states (`1300–1351`) referencing purged `blocking` command + added `AT-11` cross-check + live IKEMEN GO smoke test | Pushed to `origin/main` |
| **Phase 2 Split** | `41fb097` | Complete Teen Gohan vs. Vegeta identity split (`Masenko`, `Super Kamehameha`, melee anti-air `Super Dragon Flight` vs. `Spirit Breaking Cannon` rushdown, `Galick Gun`, `Big Bang Attack` sphere, distance-triggered dual-DNA Ults), updated R1 palette cards, 15/15 automated + live Lv.8 max-power AI match tests | Pushed to `origin/main` |
| **Phase 2.5 Auth** | `46258e0` | Authentic custom pixel-art poses (`gohan_masenko_poses`, `gohan_ss_masenko_poses`, `vegeta_special_poses`, `vegeta_ss_special_poses`), golden Masenko / cyan Kamehameha / electric-blue Big Bang mushroom-dome VFX, Vegeta Big Bang (`R1+△` 1000 Ki) & Galick Gun (`R1+○` 500 Ki) swap, Mid-Air Ki Charge (`731`) + Mid-Air Transform (`3500`) | Pushed to `origin/main` |
| **Phase 2.6–2.6c** | `552e1fb` | 4-Star Dragon Ball Radial Special Wheel (`△/○/×/□`), Tap-R1 off, 250-Ki chainable Instant Transmission, L1 Tap-Then-Hold (`745`/`749`), Xenoverse `Square+Cross` Grapple (`19→20→21` + 5f kara-cancel + punishable whiff), persistent multi-round battle damage (`IntPersistIndex = 50`, `var(50)`) | Pushed to `origin/main` |
| **Phase 3 Director** | `fec5231` | Reusable Cinematic Combat Director (`var(39)`, `Zoom` camera, `3510..3515` zero-leak cleanup) + dedicated Teen Gohan **Father-Son Kamehameha** (Celestial Goku Spirit, double-helix beam, banner `2090`) & Vegeta **Final Flash** (wide-arms `pose 18` twin palm orbs, storm lightning, golden planet-buster beam, banner `2091`) + **Pain Rush** (hit-confirmed 4-angle Z-Vanish blitz, violet-gold climax beam + sky-dome, banner `2092`); 17/17 automated + live max-power AI tests PASS | Pushed to `origin/main` |

---

## Phase 1/2 combat return

M4.3 is available at `1ba4575` and local branch `recovery/m4.3`. This pass starts from `f63b6cb` to retain the approved wheel, controllers and Scouter. Restored reaction hurtboxes, split chase and pressure timing, and synchronized the Cannon hits. All 17 static checks and seven native scripted scenarios passed. Physical DualSense feel and frame rate still need evaluation.

## Phase 1/2 timed links, counters and arena depth

The previous checkpoint is `5977536`. The longer Gohan pursuit and Vegeta pressure routes each require a delayed Square on contact. L2 during hitstun can reverse an incoming normal on the ground or in the air. See `COMBAT_SPEC.md` for the route inputs and limits.

Added original pixel impacts, blue guard sparks, speed streaks and two dust planes. Both stages now scroll in perspective and follow high hits earlier to leave room for the HUD. This is a 2D stage with simulated depth. The existing character art, move wheel, controls and Scouter remain intact. A second effects bake produced identical archives.

## Phase 1/2 hit reactions and airflow

Built on `0046a06`. The reaction rig adds twelve poses to each existing form and damage variant, including the standalone SSJ slots. The engine now advances from impact into compression, lift, tuck, fall and recovery. The original facial expression is still present. Air trails respond to movement, takeoff and confirmed contacts.

The match suite now checks the defender's animation changes during Gohan's extended string and Vegeta's Cannon. The original form artwork, wheel and HUD are unchanged. Physical controller feel, sustained frame rate and final voice direction still need review.

## Phase 1/2 facial reactions and transformed launches

Built on `81e9f27`. Gohan and Vegeta now brace, clench, open their mouths and refocus with the movement of the body. The 42 form and damage combinations across the four fighter slots each use 16 reaction poses. Vegeta's forehead stays clear of the hair tint during recoil and grapples. His base Scouter art is preserved.

A transformed defender could repeat the first launch pose because the engine rejected the offset action number. The fighter scripts now let the native hit actions advance and remap only the art during those states. A new SSJ2 versus Blue route compares the launch and bounce with the base match.

A second reaction build produced byte-identical archives. Compare the move wheel, controls and HUD with the previous checkpoint when testing in person. Physical controller feel, sustained performance and voice direction still need review.

## Phase 1/2 offensive animation and impact choreography

Built on `9f3415e`. Added 34 attack keys for each of 42 existing appearances, plus four directional trails. The source sprites and HUD are unchanged. Gohan leads his chase with the knee and switches shoulders on a delayed link. Vegeta alternates high and low pressure, then drives his knee forward to begin Cannon.

The timing study used clip 15 at 44.85–45.77, 59.81–61.18 and 90.60–91.82, plus clip 13 at 37.51–38.61. These informed the compression before launch, retraction between strikes and change of height. No footage was inserted into the game.

Added a disposable Mac playtest launcher for both sides of the matchup. Controller feel, sustained frame rate and audio still need hands-on review.

## Phase 1/2 movement and live Scouter portraits

Built on `5f2e69c`. Added 16 movement poses per appearance, distinct run and brake timing, a vulnerable backstep landing, one directional air dash per jump, and smoother flight steering. Selected contacts ease the view toward the exchange. Choose Movement practice in the Mac launcher for a longer approach.

The portrait follows each transformation through native fighter sprite remaps. The Scouter layout, screenpack, move wheel and controller mapping stay intact. Added eight native checks covering dash pressure, guard, retreat, aerial movement, flight and simultaneous transformations. Physical controller response still needs hands-on review.

## Phase 1/2 playtest corrections

Built on `3b62b20`. Removed the inherited wood effects from the introduction. Their old action numbers had become fighter poses. Replaced the third light kick with a punch, added the timed second kick, extended missed heavy recovery and raised both life totals from 1000 to 1100. Long-range practice exposes the full beam path and both ultimates. No controller bindings, HUD assets or fighter archives changed.

## Cinematic timing pass

Gohan and Vegeta now use different preparation and recovery poses for their transformations, Masenko, Galick Gun and beam finishers. The camera pulls back before release. Shorter eye inserts and lower glow separate the fighter from the charge. Pain Rush tracks the exchange with screen-relative offsets. The victim follows Vegeta’s attack clock to prevent hit pause from advancing damage before the blast.

## Grounded directional heavies and corner coverage

Gohan and Vegeta each have seven new directional attacks alongside their existing Down launcher and neutral Triangle chain. The attack rig adds twelve poses per appearance. Life increases from 1100 to 1295 across the four fighter definitions. The two stage projections keep the backdrop visible at both camera limits without changing player bounds, zoom limits or arena length.

## Cinematic charges, rival exchanges and stage breaks

Previous checkpoint `339cbbf`. The solo camera cuts before release. A second, hit-confirmed scene changes the stage for the round. Both fighter orders have spoken beam exchanges, a timed response window and neutral ties. Use `vegeta-finish` or `gohan-finish` for the live matchup. See [ultimate direction](COMBAT_SPEC.md#ultimate-direction-and-arena-damage) for art and input conventions.

## Form cinematics and Ultra Ego

All seven transformations have a dedicated reveal, solo charge and struggle winner. Vegeta also has form-specific Pain Rush inserts. The Ultra Ego costume, face, portrait, damaged poses and retaliation logic use the same form selector. The playtest launcher includes two final-form trials. For art changes run `tools/build_ikemen.py` with `--reactions`, `--attacks`, `--portraits` and `--finishers` in separate invocations in that order. Run both verification scripts before opening IKEMEN.

## Ultra Ego performance

The two playable Vegeta definitions now include the unguarded stance, lowered-hand sprint, contact and return keys, and the interruptible recovery grin. The two direct Ultra Ego tester entries use a temporary save. The neutral and movement keys are baked into groups 400, 1400 and 1900. Changes to Gohan and other Vegeta forms are outside this checkpoint.

## Ultimate defense and form strength

Live guard, teleport, rush, missed read and beam battle trials. SSJ2 Gohan’s beam at 850 units dealt 85 through a standing Ultra Ego guard and 255 with knockdown against SSJ2 Vegeta. The form table is editable in `tools/power_scale.py`. The Scouter, controller layout and wheel are unchanged.

## Ultra Ego destruction techniques

Vegeta’s fifth form now has Hakai, Double Galick Cannon, a point-blank destruction finisher and a ranged sphere. Forward plus R1 and Cross preserves Final Flash. Verified in IKEMEN against SSJ2 Gohan. The sphere broke guard for 393 damage, a timed L1 avoided it, and the 13-hit palm finish dealt 371 damage. Both the charge and the terrain change have separate triggers. The projectile and sphere share a violet core with an animated disintegration effect.

The creator approved Ultra Ego Vegeta at `3c16cf8` after the reverse matchup and beam struggle drill. The drill temporarily made Vegeta answer Gohan’s beam automatically. Regular matches use the standard CPU response window.

## Teen Gohan at the Cell Games

Retained base Gohan's rhythm, tightened Super Saiyan's guard and gave SSJ2 a quiet stance, explosive pursuit and one-handed ultimate release. In native IKEMEN tests, the same eight-hit launcher route against SSJ2 Vegeta dealt 310, 345 and 379 damage respectively. Additional trials covered the transformation into Masenko, dash pressure, Super Dragon Flight and the Father-Son Kamehameha against Ultra Ego. The launcher now offers both SSJ2 practice and a CPU fight.

## SSJ2 Gohan specials and finishers

Forward + R1 + Square launches into a manual Up chase. Forward + R1 + Cross starts a pair of punches. Keep the stick neutral for Masenko and the Father-Son Kamehameha. The ground super has a 14-tick release in SSJ2. The move wheel reflects the extra inputs.

In a native IKEMEN match against Ultra Ego Vegeta, standing guard braced the opener for 102 damage. The next, unguarded attempt dealt 88 then 221 damage. The second hit triggered the pressure-wave shot and arena damage. A subsequent neutral ultimate used the Father-Son sequence. The attacks use the current sound bank. No new dialogue was recorded.

## SSJ2 awakening

Verified the 220-tick awakening in IKEMEN. With SSJ Gohan starting in state 3500 at lab frame 64, control returned at 322 and Masenko connected three times after the reveal. The capture showed the bird, red line, final stare and SSJ2 portrait. The visual source is the creator’s recording. No music was embedded.

## Shared arcade grade and Vegeta reveals

Routed the Gohan awakening, ultimate art and Vegeta’s print panels through one ink pass. The original Father-Son charge regenerated byte for byte. Native input trials confirmed control returned after the three reveals and a subsequent attack could start. Checked Ultra Ego text from both sides and kept it clear of the face. The two project skills include validators for the hold and print pattern. The music handoff remains a design for the audio phase.

## Transformation music

Added two stage rotations and a single-stream score hook. Vegeta opens with heavy guitar and follows with industrial percussion. The first gold flash triggers Pride. Gohan’s red snap triggers the cleaned excerpt of the supplied awakening recording. Ultra Ego keeps the current stream. In the native automated match, Gohan took over from Vegeta on the correct tick and his music also played through a separate Ultra Ego reveal. Both runs advanced to Iron when the cue ended. See `tools/verify_score.py` and the music section of `COMBAT_SPEC.md`.

## Combat effects and voices

Added form-aware pulses, charge and transformation voices, close-range clash rings, impacts, blocks, movement, projectiles, and beam effects. Gohan’s idle SSJ2 sparks follow the 47-tick visual. Ultra Ego reacts on recovery from a clean hit. Physical clash states emit one shared cue. Var 19 spaces recovery reactions and var 32 spaces special calls. Neither controls an attack.

Native tests reached the paired 761 clash, a blocked jab, a clean heavy, Ultra Ego recovery, Hakai, Galick Gun, SSJ2 awakening, charge, vanish and repeated Masenko. Listening to the game output caught the stock level chime covering calls. A second recording verified the quieter meter pulse.

## Recovery Procedure
To restore any verified checkpoint non-destructively (never force-push or rewrite history):
```bash
git status
git log --oneline -n 10
# Inspect a past checkpoint safely without losing current work:
git checkout -b inspect-<hash> <hash>
# Or revert a specific commit cleanly on main:
git revert <commit-hash>
```

## Controller and rival dialogue

VS CPU selection, stick plus hat, manual team tag, touchpad taunt, visible pause, contextual replies and separate aura rules. See [controls](INPUT_LOCK.md) and [form direction](FORM_DIRECTION.md). Use verify_controls.py and verify_score.py for native smoke tests on Mac. Confirm physical button feel and OS capture shortcuts by hand.
