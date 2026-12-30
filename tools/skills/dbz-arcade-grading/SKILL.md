---
name: dbz-arcade-grading
description: Match DBZ Pain transformations, ultimate cut-ins, finishers and future fight cinematics to the game's vintage arcade palette, ink and pixel texture. Use for new cinematic assets or a scene that looks pasted in, overly smooth, too clean, washed out or inconsistent. Excludes unrelated video edits and combat balancing.
---

# Grade cinematics in the game’s own palette

Judge each scene between its neighboring gameplay frames. Inspect a live fighter, the approved Father-Son charge, a close-up in the same form, the new insert and its first live frame. Use the project’s current color treatment as the baseline. Keep input, timing, HUD and sound independent of the color pass.

## Build from the cleanest source

1. Identify footage, supplied art, transparent effects, text, and already graded sprites. Preserve the original. For a user recording, inspect the full frame and several cuts. Select a consistent 16:9 crop excluding interface chrome, maintain safe headroom on both sides and keep filenames and screen controls out of the game. Decode only requested tracks. Do not bake music with visual cels.
2. In DBZ Pain call `arcadeGrade` in `tools/arcade_grade.swift` through `tools/awakenings.py::compile_cinema`. Existing callers are `finisher_fx.swift` for ultimate and form art, `awakening.swift` for the supplied video and `royal_panels.swift` for print panels. Use a single pass on opaque art. Grade new composite print pages once after composition. Keep text, transparency, sparks and post-grade additive layers separate. Preserve ungraded input for revisions.
3. The working lattice is 480 × 270. Quantize to 16 levels per channel with fixed ordered dithering. Use near-black indigo ink, warm paper specks, controlled midtone dots, and irregular dry-brush edges away from the eyes. The generator triples texels and darkens the last scan row. Retain 1440 × 810 opaque cells with anchors (720,405) and the appropriate camera scale. Do not smooth or apply a second screen after baking. If registration changes, compare neighboring still frames for crawling grain.
4. Preserve readable eyes, thin eyebrows where present, the intended bare brow, and the shape of the hairline. Check the exact crop on the bird, red snap, grin, palm and iris. Keep the wind behind the face. A white release must return to readable gold, violet or blue. Avoid washed-out doubles from stacked light effects. For manga hold a legible page before the first colored frame. Place dialogue away from both faces and never reverse type when flipping direction.
5. Bake only affected assets. In this project `--awakening PATH` rebuilds the creator-supplied Gohan video frames, `--royal-panels` rebuilds Vegeta’s print panels and `--combat-only` updates timing. The broader `--finishers` also rewrites stages and sounds. Inspect its scope first. Preserve protected assets and unrelated saves. Check the actual SFF byte count before committing to Git, especially Vegeta’s base bank near the 100 MiB file limit.

## Verify in motion

- From this skill run `swift scripts/check_grade.swift path/to/baked.png` on full-size opaque cells before camera scaling. It detects missing texel replication, broken scan rows and empty images. It cannot judge likeness. For an unchanged source, compare its compiled panel to the previous known-good bank. Re-open the generated SFF and inspect the stored cell as well.
- Run the repo’s `tools/verify_attacks.py` and `tools/verify_phase1.py`. Confirm artwork, overlay and pause durations align. Inspect beginning, middle, apex, last held frame, and first controllable frame in native IKEMEN. Check both sides, fully damaged form, no hair bleed, no reversed text, no bright edge seams and no leftover layers. Verify one move after return. Re-capture black frames before diagnosing a bad bake.
- Prefer before and after captures from the same game state. Separate the artist’s choices from measurements and state which scenes were actually reviewed. Never claim every shot passed from a single still.
