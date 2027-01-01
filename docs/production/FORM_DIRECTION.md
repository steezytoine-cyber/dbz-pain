# Fighter and form review

Use the logical form in var(40). Vegeta shares a body bank between two gold forms. The art bank alone cannot indicate the right sound.

| Form | Body and voice direction | Aura and sound in this build |
| --- | --- | --- |
| Base | Gohan warns, Vegeta challenges | Quiet at rest even with full Ki |
| SSJ | Gohan answers more confidently, Vegeta boasts | Gold breath, no automatic lightning |
| SSJ2 | Gohan stays still and speaks less, Vegeta needles his rival | Intermittent snap on visible arcs, quicker charge crackle |
| God | Vegeta stays composed and reads the opponent | Red updraft with low irregular pulses |
| Blue | Vegeta makes precise threats | Narrow bright current and sharper surge |
| Ultra Ego | Vegeta welcomes punishment | Violet destruction arcs, heavier pulses as damage stacks rise |

The [Cell Games profile](https://en.dragon-ball-official.com/news/01_1166.html) describes SSJ2 lightning. The [Blue overview](https://en.dragon-ball-official.com/news/01_970.html) distinguishes Blue's own aura from the added Kaioken layer. See also [Vegeta's rivalry and animation references](https://en.dragon-ball-official.com/news/01_971.html) and [the Granolah arc recap](https://en.dragon-ball-official.com/news/01_1272.html). Cadence, God heat, Blue pitch and Ultra Ego's sound are original interpretations. Treat electricity on a particular attack separately from a continuous form aura.

## Adding a fighter

1. Identify the timeline and edition. Log source chapters or timestamps separately for neutral posture, movement, charging, taking damage, signature attacks, transformation and finisher. Record deliberate silence and exceptions. Distinguish anime sound from original scoring for manga material.
2. Check base and every transformation independently. Record pose bank, portrait, light color, arc rhythm, speech frequency, power changes, and whether the music stays, switches or returns. Verify the build-up precedes the release.
3. Register aliases in rivals.py and dbz_banter.lua. Record challenges, named opponents, replies, idle lines, punishes and low-life reactions. Keep names out of mirror matches. Set line lengths in ticks and test interruption, pause, tag and round reset.
4. Test both sides in a quiet match, then with pressure and the soundtrack. Review the HUD, hair edges, pose changes, aura onset and release, callouts, clash and stage damage. Archive evidence and distinguish observed behavior from design decisions before signoff.

## Form-specific ultimate review

The [official Cell Games account](https://en.dragon-ball-official.com/news/01_1166.html) places Goku's encouragement and Gohan's final one-handed Kamehameha after his SSJ2 awakening. Reserve the spirit, father dialogue, one-arm release and joint victory shot for that form. The earlier slots follow fighting game precedent from the move lists for [base Teen Gohan](https://sparkingzerometa.com/characters/gohan-teen/profile) and [SSJ Teen Gohan](https://sparkingzerometa.com/characters/gohan-teen-super-saiyan/profile). Super Kamehameha and Raging Masenko are design choices for this roster. Our Masenko is a sustained beam that can enter a clash.

Register each logical form from `power_scale.PROFILES` in `ultimate_forms.ROUTES`. The build rejects missing assignments. For every new fighter, document the story source, any game precedent, and which choices are original. Verify moves separately from presentation. Test both spawn variants, CPU choices, held R1 at low and full Ki, transforms, both screen sides, hit, miss and clash victory. Check that the pose, assist, banner, call, projectile and victory shot all belong to the current form. Never infer an ultimate restriction from a character's first appearance alone.

Rebuild Gohan's solo wheel and banners with `python3 -B tools/build_ikemen.py --solo-arts`. Use `python3 -B tools/verify_attacks.py` to check all installed fighter variants.

An approved Father-Son reply goes in `assets/aftermath/teen_gohan_father.wav` as a dry mono 24 kHz PCM16 clip of at most 1.71 seconds with the current lead. The finisher bake places its end three ticks before the beam fires. A missing take keeps the existing solo call. Keep auditions outside the game until approved.

## Lethal cinematics

The SSJ2 Father-Son finisher uses the supplied December 31 recording. Goku's cue at 44.45 seconds ends three ticks before release. The 324-tick extension uses an isolated Gohan cry and the game's effects, so it never switches the soundtrack. The camera cuts from the hand to the opponent, back to the walk at 63.54 seconds, and then to a final reaction and the damaged arena. The source edit returns to Cell before 70 seconds. Only reviewed attacker and energy cels are in the archive.

Use `tools/last_blow.py` as the reference for future finishers. Check logical form, confirmed projectile damage or a victorious ultimate clash, and zero remaining life. Keep ordinary impact for surviving opponents. Defenders provide their own action 2992 plus the current form bank offset with the same length as the attacker and light layers. Never ship a fixed opponent. Without compatible reaction art, use normal impact. Recheck the timeline and split the receiver action for sequences of different lengths. Test both orientations, alternate spawns, missed attacks, nonlethal hits, KO, round reset and mirroring before signing off a new matchup.

To refresh reviewed footage, use `python3 -B tools/build_ikemen.py --walk-down SOURCE.mov` with the original 1180 × 670 recording. The approved audio stems are in assets/aftermath. Keep new auditions separate.
