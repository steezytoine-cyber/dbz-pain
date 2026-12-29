"""Opponent-specific exchanges. Each pair has one ordered script, independent of P1."""
from pathlib import Path
import subprocess

ROSTER = {
    "teen_gohan": ("Teen Gohan", "SSJ Teen Gohan"),
    "vegeta": ("Vegeta", "SSJ Vegeta"),
}
# Speaker, caption, recording stem. Register both turns together.
DUELS = [
    (("vegeta", "Is that all, Gohan?!", "vegeta_clash"),
     ("teen_gohan", "I'm just getting started!", "teen_gohan_clash")),
]


def turns(slug):
    seen = set()
    for pair in DUELS:
        for turn, (speaker, line, recording) in enumerate(pair):
            if speaker != slug:
                continue
            opponent = pair[1-turn][0]
            assert opponent not in seen and opponent != speaker and opponent in ROSTER
            seen.add(opponent)
            yield 2720 + len(seen), opponent, turn, line, recording


def actions(lines, slug):
    for index, *_ in turns(slug):
        lines.append(f"\n[Begin Action {index}]\n2720,{index-2720}, 0,0, -1")


def bake(folder, slug, sprite, art, sprites, sounds):
    for index, _, _, line, recording in turns(slug):
        path = folder / f"{slug}-{index}.png"
        subprocess.run([str(folder/"card"), str(path), ROSTER[slug][0].upper(), line,
                        "purple" if slug == "vegeta" else "gold"],check=True)
        sprites.append(sprite(2720,index-2720,path,400,45))
        sounds[index-2720+2] = (art/(recording+".wav")).read_bytes()


def banter(slug):
    controllers, matches = [], []
    for index, opponent, turn, _, _ in turns(slug):
        match = " || ".join(f'(enemynear, name = "{name}")' for name in ROSTER[opponent])
        matches.append(match)
        cue = f"trigger1 = time = {1+78*turn} && ({match})"
        controllers.append(f"""
[State 3100, Address {opponent}]
type = PlaySnd
{cue}
value = 9510, {index-2720+2}
channel = 15

[State 3100, Caption {opponent}]
type = Explod
{cue}
anim = {index}
ID = 3102
postype = left
pos = 640, 618
bindtime = -1
removetime = 75
sprpriority = 12
ontop = 1
ownpal = 1
""")
    # Mirrors and unregistered pairings use the speaker's own generic line.
    fallback = " || ".join(matches) or "0"
    return "".join(controllers) + f"""
[State 3100, Unfamiliar opponent]
type = Explod
trigger1 = time = ifelse(teamside = 1, 1, 79) && !({fallback})
anim = ifelse(teamside = 1, 2220, 2221)
ID = 3102
postype = left
pos = 320, 527
bindtime = -1
removetime = 75
ontop = 1
ownpal = 1
"""
