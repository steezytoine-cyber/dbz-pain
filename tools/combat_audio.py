"""Bind the fighter sound banks to live contacts and authored animation cues."""
import re
import struct
import tempfile
from pathlib import Path

# Group 9520 contains mono 24 kHz effects. Entries 0..4 are increasing contact
# weights, 5..7 are guards. Group 9521 contains the fighter's eight vocal takes.
SHOTS = {1105, 1106, 1115, 1117}
RELEASE = {
    740: 13, 768: 13, 102: 15, 107: 15, 605: 16, 750: 16, 754: 16,
    746: 18, 748: 18, 730: 19, 731: 19, 749: 15,
    1105: 27, 1106: 27, 1115: 28, 1117: 28, 3060: 33, 3068: 32,
    770: 4, 3105: 36,
}


def cue(state, label, condition, index, channel, *, voice=False, volume=100):
    return f"""
[State {state}, {label}]
type = PlaySnd
trigger1 = {condition}
value = {9521 if voice else 9520}, {index}
channel = {channel}
volumescale = {volume}
"""


def replace_sounds(state, body, vegeta):
    beams = {1116, 1118} if vegeta else {1015, 1018}
    projectiles = beams | {3055, 3056, 3060, 3068}

    def contact(match):
        kind, weight = match.groups()
        weight = int(weight)
        if kind == "guardsound":
            index = 9 if state in projectiles | SHOTS else (5 if state in (200,205,230,400,430,600,630) else 6)
            if state in (3060,3065,3068,410,218,1200):
                index = 7
        elif state in (765,745):
            index = 17
        elif state in projectiles:
            index = 8
        elif state in SHOTS:
            index = 41
        else:
            index = weight
        return f"{kind} = S9520, {index}"

    body = re.sub(r"(?m)^(hitsound|guardsound)\s*=\s*[56],\s*(\d+)", contact, body)
    release = RELEASE.get(state)
    if state in beams:
        release = 29 if vegeta else 30
    if state in (3055,3056):
        release = "ifelse(var(40) = 5, 32, 34)" if vegeta else 31
    if state == 1015 and vegeta:
        release = 16
    if state == 3065 and vegeta:
        release = 16

    def sound(match):
        block = match[0]
        if "type = PlaySnd" not in block:
            return block
        index, channel = release, 6
        if state == 731:
            block = block.replace("time = 1 || (time > 1 && time % 28 = 0)", "time = 1")
        if "ClothTearSnd" in block:
            index, channel = 42, 7
        elif state in (760,761):
            # Both players enter these states. Emit one shock front per collision.
            block = block.replace("trigger1 =", "triggerall = teamside = 1\ntrigger1 =", 1)
            index = "ifelse(var(40) >= 2 && (enemynear, var(40)) >= 2, 12, ifelse(statetype = A || pos y < -10 || var(40) >= 2 || (enemynear, var(40)) >= 2, 11, 10))"
        elif state == 3500:
            index = "ifelse(var(40) = 5, 39, ifelse(var(40) = 1, 37, ifelse(var(40) = 2, 38, 44 + var(40))))"
            channel = 12
        elif state == 3100 and "ClashRoar" in block:
            block = block.replace("trigger1 =", "triggerall = teamside = 1\ntrigger1 =", 1)
            index, channel = 35, 11
        elif state == 3100 and "HumanMashSnd" in block:
            index, channel = 8, 7
        elif state == 810 and "value = 0, 3" in block:
            index = 5
        elif state == 3066 and "value = 0, 4" in block:
            index = 36
        elif state == 1016 and "value = F5" in block:
            index = 4 if "F5, 4" in block else 1
        elif "value = 5," in block:
            index = int(block.split("value = 5,")[1].splitlines()[0])
        if index is None:
            return block
        return re.sub(r"(?m)^value = (?:0, *\d+|F?5, *\d+) *$",
                      f"value = 9520, {index}\nchannel = {channel}", block)

    return re.sub(r"(?ms)^\[State [^\n]+\]\n.*?(?=^\[State |\Z)", sound, body)


def callout(state, label, condition, index):
    # Repeated specials still fire immediately. Only the spoken line rests.
    trigger = condition + " && var(32) = 0"
    return cue(state, label, trigger, index, 3, voice=True) + f"""
[State {state}, Space out calls]
type = VarSet
trigger1 = {trigger}
v = 32
value = 138
"""


def start_cues(state, vegeta):
    if state in (100,105):
        return cue(state, "Air displacement", "time = 0", 15, 6)
    if state == 740:
        return cue(state, "Reappear behind opponent", "time = 4", 14, 7)
    if state in (730,731):
        return (cue(state, "Charge pulse", "time % 45 = 12", 20, 9)
                + cue(state, "Charge arcs", "time % 42 = 2 && var(40) = 2", "22 + floor(time / 42) % 2", 8)
                + cue(state, "God heat", "time % 54 = 2 && var(40) = 3", 45, 8)
                + cue(state, "Blue pressure", "time % 48 = 2 && var(40) = 4", 46, 8)
                + cue(state, "Destruction arcs", "time % 42 = 2 && var(40) = 5", 26, 8, volume="90 + 4 * var(42)")
                + cue(state, "Sustained exertion", "time = 24 && power < powermax", 6, 10, voice=True, volume=62))
    if state in (1015,1018) and not vegeta:
        return callout(state, "Masenko call", "time = 0", 5)
    if state in (3055,3056) and vegeta:
        return callout(state, "Destruction call", "time = 1 && var(40) = 5", 5)
    if state in (210,218,610,1200):
        # SSJ2 Gohan stays quiet on the opener. Let the heavy ender speak.
        gate = "time = 1 && var(19) = 0"
        if state == 210 and not vegeta:
            gate += " && var(40) != 2"
        return cue(state, "Heavy effort", gate, 1 if state in (218,610) else 0, 3, voice=True)
    if not vegeta and state in (1030,3065):
        return callout(state, "Cold challenge", "time = 1 && var(40) = 2", 3 if state == 1030 else 4)
    return ""


def atmosphere(vegeta):
    # Pair the electrical attack with an actual lightning cel. The idle SSJ2
    # pose for Gohan flashes every 47 ticks. Moving arcs use a 3-flash cycle.
    arc = "gametime % 54 = 0" if vegeta else "ifelse(stateno = 0, gametime % 47 = 0, gametime % 54 = 0)"
    active = "roundstate = 2 && alive && movetype != H && stateno != 3500 && (stateno != [3050,3110]) && (stateno != [730,731])"
    sounds = cue(-2, "Gold aura breath", active + " && var(40) = 1 && gametime % 94 = 0", 21, 8)
    sounds += cue(-2, "SSJ2 arc", active + " && var(40) = 2 && " + arc,
                  "22 + floor(gametime / 7) % 2", 8, volume="76 + (gametime % 29)")
    if vegeta:
        sounds += cue(-2, "God convection", active + " && var(40) = 3 && gametime % 84 = 0", 24, 8)
        sounds += cue(-2, "Blue current", active + " && var(40) = 4 && gametime % 72 = 0", 25, 8)
        sounds += cue(-2, "Destruction pulse", active + " && var(40) = 5 && gametime % 60 = 0",
                      "ifelse(gametime % 120 = 0, 26, 44)", 8, volume="78 + 4 * var(42)")
    return sounds + """
[State -2, Speech yields to damage, charging, attacks and cinematics]
type = StopSnd
trigger1 = roundstate != 2 || movetype = H || stateno = 3500 || (stateno = [730,731])
trigger2 = (stateno = [1000,3499]) || (time = 0 && (stateno = 210 || stateno = 218 || stateno = 610))
trigger3 = numenemy && ((enemynear, stateno = 3500) || (enemynear, stateno = [3050,3110]))
channel = 13
ignorehitpause = 1

[State -2, Cut the charge on release or interruption]
type = StopSnd
trigger1 = stateno != 730 && stateno != 731
channel = 9

[State -2, Release the power up voice]
type = StopSnd
trigger1 = stateno != 730 && stateno != 731
channel = 10

[State -2, Clear ambient channel before cinema]
type = StopSnd
trigger1 = roundstate != 2 || stateno = 3500 || (stateno = [3050,3110])
channel = 8

[State -2, Special voice timer]
type = VarSet
trigger1 = 1
v = 32
value = ifelse(roundstate = 2, max(0, var(32)-1), 0)

[State -2, Recovery voice timer]
type = VarSet
trigger1 = 1
v = 19
value = ifelse(roundstate = 2, max(0, var(19)-1), 0)

[State -2, Shattered guard]
type = PlaySnd
triggerall = time = 0 && (prevstateno = [120,155] || prevstateno = 720)
trigger1 = movetype = H && !gethitvar(guarded) && (enemynear, var(52) > 0)
value = 9520, 40
channel = 7
ignorehitpause = 1
persistent = 0
"""


def reactions(vegeta):
    trigger = "roundstate = 2 && alive && movetype = H && time = 0 && !gethitvar(guarded) && gethitvar(damage) > 0"
    trigger += " && var(19) = 0 && (enemynear, stateno != [3060,3106])"
    if vegeta:
        trigger += " && var(40) != 5"
    sounds = cue(-2, "Clean hit breath", trigger, 2, 3, voice=True)
    sounds += f"""
[State -2, One reaction per flurry]
type = VarSet
trigger1 = {trigger}
v = 19
value = 57
"""
    if vegeta:
        trigger = "var(59) = 24 && ctrl && roundstate = 2 && alive && var(19) = 0"
        sounds += cue(-2, "Enjoy the punishment", trigger,
                      "ifelse(var(42) >= 4 && var(42) < 8, 4, ifelse(var(42) >= 2 && gametime % 2 = 0, 7, 3))", 3, voice=True)
        sounds += f"""
[State -2, Give the taunt space]
type = VarSet
trigger1 = {trigger}
v = 19
value = 226
"""
    return sounds


def bind(states, vegeta):
    parts = re.split(r"(?m)(^\[Statedef -?\d+\]\n)", states)
    for i in range(1, len(parts), 2):
        state = int(parts[i].split()[1][:-1])
        body = replace_sounds(state, parts[i+1], vegeta)
        if state == -2:
            marker = "[State -2, First free movement after a real hit]"
            assert marker in body
            body = body.replace(marker, reactions(vegeta) + "\n" + marker, 1)
            extra = atmosphere(vegeta)
        else:
            extra = start_cues(state, vegeta)
        if extra:
            first = body.index("[State ")
            body = body[:first] + extra + "\n" + body[first:]
        parts[i+1] = body
    return "".join(parts)


def samples(data):
    count, offset = struct.unpack_from("<II", data, 16)
    for _ in range(count):
        nxt, size, group, index = struct.unpack_from("<4I", data, offset)
        sample = data[offset + 16:offset + 16 + size]
        if len(sample) != size or not sample.startswith(b"RIFF"):
            raise ValueError(f"Bad SND sample {group},{index}")
        yield (group, index), sample
        offset = nxt


def meter_bank(game):
    """Build the local screenpack override from the installed announcer bank."""
    original = (game / "data/fight.snd").read_bytes()
    fighter = (game / "chars/vegeta/vegeta.snd").read_bytes()
    pulse = next(wav for key, wav in samples(fighter) if key == (9520, 43))
    offset, = struct.unpack_from("<I", original, 20)
    bank = bytearray(original[:offset])
    for (group, index), wav in samples(original):
        if (group, index) == (21, 0):
            wav = pulse
        bank.extend(struct.pack("<4I", len(bank) + 16 + len(wav), len(wav), group, index))
        bank.extend(wav)
    target = game / "data/dbzpain/fight.snd"
    if not target.exists() or target.read_bytes() != bank:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
            f.write(bank)
        Path(f.name).replace(target)
