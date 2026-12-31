# DBZ Pain — Asset Register & Provenance

| Asset Path | Type | Provenance / Source | Status & Protection |
| :--- | :--- | :--- | :--- |
| `ikemen/Ikemen_GO_MacOS` | Engine Binary (`v0.99.0` x86_64) | Official IKEMEN GO release (MIT License, see `ikemen/License.txt`) | Active runtime |
| `ikemen/data/dbzpain/fight.sff` & `fight.def` | Custom DBZ Scouter HUD | Project-authored original assets (`gen_scouter_hud.m`) | **PROTECTED** (SHA-256 locked) |
| `ikemen/data/dbzpain/system.sff` & `system.def` | DBZ Pain Screenpack & Logo | Project-authored (`assets/logo.png` + `rocky_wasteland`) | **PROTECTED** (SHA-256 locked) |
| `assets/logo.png` | 11-Character Chrome `DBZ PAIN` Logo | Project-authored custom artwork | **PROTECTED** |
| `assets/gohan-ss2.png` | SSJ2 Teen Gohan 4×4 Sprite Sheet | Project-authored custom sprite sheet | **PROTECTED** |
| `ikemen/chars/teen_gohan/teen_gohan.sff` | Compiled Fighter SFF v2 (798 sprites) | Project-authored sprites + battle damage + FX + Budokai eye cut-ins | Active |
| `ikemen/chars/teen_gohan_ssj/teen_gohan_ssj.sff` | Compiled Fighter SFF v2 (585 sprites) | Project-authored SSJ/SSJ2 sprites + battle damage + FX | Active |
| `ikemen/chars/vegeta/vegeta.sff` | Compiled Fighter SFF v2 (1239 sprites) | Project-authored Base/SSJ/SSG/SSB/UE sprites + battle damage + FX | Active |
| `ikemen/chars/vegeta_ssj/vegeta_ssj.sff` | Compiled Fighter SFF v2 (1023 sprites) | Project-authored SSJ/SSG/SSB/UE sprites + battle damage + FX | Active |
| `ikemen/chars/*/teen_gohan.snd`, `vegeta.snd` | Sound archives | Stock effects plus original nonverbal Sound recordings in group 9500, mono PCM at 24 kHz. Gohan uses 0 for his attack. Vegeta uses 0 for his strike and 1 for his burst. | Combat sound groups and dialogue are listed below. |
| `tools/form_palette.swift` | Vegeta indices 0–21 | Pose-specific hair boundaries for God, Blue, Ultra Ego and the three base grapple frames. Reuses each damage tier’s gold drawing. | Active |
| `tools/reaction_rig.swift` | Fighter indices 22–37 | Sixteen poses with eight expressions per appearance, including damaged variants and standalone transformed fighters. | Active |
| `tools/attack_rig.swift` | Fighter indices 38–99 | 46 attack and 16 movement keys per appearance. Uses the original punches, kicks, flight and takeoff artwork in the supplied fighter archives. | Active |
| `tools/hud_portraits.swift` | 9000,2–3 for Gohan and 9000,2–6 for Vegeta | 100×100 form portraits derived from each fighter’s own neutral frames, with SSJ2 electrical accents. | Active |
| `tools/arcade_fx.swift` | Pixel effects in all four fighter banks and two arenas | Project-generated light and heavy impacts, guards, acceleration streaks, updrafts, pressure fronts and strike arcs (2350–2360) and dust (stage 1,0) | Active |
| `ikemen/stages/rocky_wasteland.sff/.def` | Primary Combat Arena (2.1 MB) | Project-authored canyon backdrop | Active (Primary test stage) |
| `ikemen/stages/sunset_overpass.sff/.def` | Secondary Arena (4.3 MB) | Project-authored overpass backdrop | Active |
| `references/ScreenRecording_12-16-2026 12..15.MP4` | User-supplied reference recordings | Reference study ONLY — **never imported or shipped** | Study reference only |

## Ultimate cut-ins and arena aftermath

- `assets/forms/{slug}-{form}.png` holds seven original four-panel sheets created with Imagegen using the supplied fighter references. The panels, in reading order, show a face, a transformation, an ultimate charge and a release or rush. Vegeta 5 follows the supplied Ultra Ego reference. His portrait and costume texture also come from this sheet.
- `tools/form_palette.swift` protects the face and uses separate eye, ear, chest and thigh coordinates for each of Vegeta’s 22 poses. Rebuild the reaction and attack banks after a costume change. The cut-in renderer makes inked 480 × 270 cels from individual panels and animates the energy layers separately.

- `assets/aftermath/*.png` contains authored stills generated with Imagegen using this project's fighter and environment references. The charge and struggle shots have separate Gohan compositions. These are the base-form illustrations.
- `tools/finisher_fx.swift` applies the shared arcade palette and screen texture. It also draws the original energy, planet, debris and ember sequences. `tools/banter.swift` renders unmirrored dialogue plates.
- `assets/aftermath/*.wav` contains five edited Sound voice performances. These are new readings of original lines. These finisher voices use no reference recordings. `tools/finishers.py` builds the impact and charge effects and packages the voices in group 9510.

## Match music

The game reads stereo 44.1 kHz MP3s from `ikemen/data/dbzpain/music/`. Keep the full-resolution sessions and isolated voice stems outside the game.

- Abyss and Iron are original Sound instrumentals for Vegeta’s stage rotation. Canyon is the original Rocky Wasteland opener. Pride is an original first Super Saiyan theme.
- Fracture is an 18.4-second edit of the creator-supplied December 30 awakening recording. The snap at 28.075–28.56 seconds overlaps the section at 47.22–65.27 seconds by 100 ms. Local six-stem Demucs separation removes the vocal stem. Four short edits reduce reactions in the effects stem. The mix cuts low mids and lifts the upper register. It ends before the narrator. Keep this reference edit in the private build and review clearance before any public release.

## Fighter sound banks

Each fighter and its Super Saiyan variant carry group 9520 (45 effects and layered cues) and 9521 (eight original vocal takes). The voice sessions continue the established Sound finisher performances. Sound provided the raw contact, electricity and beam material. The mix uses edited transients, synthesized pressure waves, pitch sweeps, and short echoes. The in-game masters are mono 24 kHz PCM in the checked-in SNDs.

`tools/combat_audio.py` binds the cues during `--combat-only`. Both the builder and playtester derive the local meter sound bank from the installed announcer file and replace level chime 21,0 with 9520,43. The original source bank remains available for rebuilds.

## Rival speech and aura extensions

Group 9522 has 15 original English Sound performances per fighter in both starting archives. The new takes continue the existing generated voices. Entry 2 names the opponent. Entries 9520/24–25 and 45–48 cover God and Blue idle, charge and reveal. The effects use filtered air, transients and the existing original reveal vocal. No show recordings were added.
