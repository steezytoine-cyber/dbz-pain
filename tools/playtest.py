"""Quick matches with the installed IKEMEN build and a disposable save."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import combat_audio

ENGINE = Path(__file__).resolve().parents[1] / "ikemen"
BINARY = "Ikemen_GO_MacOS"
FIGHTERS = ("teen_gohan", "vegeta")
STAGES = ("rocky_wasteland", "sunset_overpass")
PRACTICE = ("Gohan   ·   Air combo practice", "Vegeta   ·   Pressure practice")
CHOICES = PRACTICE + ("Gohan   ·   Fight CPU Vegeta", "Vegeta   ·   Fight CPU Gohan")
CHOICES += ("Gohan   ·   Movement practice", "Vegeta   ·   Movement practice")
CHOICES += ("Gohan   ·   Beam practice", "Vegeta   ·   Beam practice")
CHOICES += ("Gohan   ·   Finishers vs CPU Vegeta", "Vegeta   ·   Finishers vs CPU Gohan")
CHOICES += ("Gohan   ·   Transform to SSJ2 vs CPU Ultra Ego", "Vegeta   ·   Transform to Ultra Ego vs CPU Gohan")
CHOICES += ("Ultra Ego Vegeta   ·   Movement practice", "Ultra Ego Vegeta   ·   Fight CPU SSJ2 Gohan")
CHOICES += ("SSJ2 Gohan   ·   Cell Games practice", "SSJ2 Gohan   ·   Fight CPU Ultra Ego Vegeta")
CHOICES += ("Vegeta   ·   First Super Saiyan reveal vs CPU Gohan",)
CHOICES += ("Select your fighter and CPU   ·   VS CPU",)
ROUTES = (
    ("□  □  ↓△  ↑  □  ×  ·  □  ×  △", "A  A  ↓S  ↑  A  Z  ·  A  Z  S"),
    ("□  □  △  △  ·  □  □  △  △  R1+□", "A  A  S  S  ·  A  A  S  S  D+A"),
)


def choose(last):
    menu = """
on run argv
    set optionsList to items 2 thru -1 of argv
    set pick to choose from list optionsList with title "DBZ PAIN   /   Playtest" with prompt "Choose Player 1. Combo practice starts close. Movement practice gives you room to dash. Beam practice and finisher fights start at long range with 3000 Ki." default items {item 1 of argv} OK button name "Play" cancel button name "Done"
    if pick is false then return ""
    return item 1 of pick
end run
"""
    result = subprocess.run(["/usr/bin/osascript", "-e", menu, CHOICES[last], *CHOICES],
                            check=True, text=True, capture_output=True)
    choice = result.stdout.strip()
    return CHOICES.index(choice) if choice else None


def start_form(game, name, form, bank):
    path = game / "chars" / name / (name + ".cns")
    code = path.read_text()
    for key, value in (("Form", form), ("Bank", bank)):
        code, count = re.subn(rf"(InitStart{key}\][^[]*?value = )0\b",
                              lambda match: match[1] + str(value), code)
        if count != 1:
            raise ValueError(f"Missing start {key} in {name}")
    path.write_text(code)


def load_score(game):
    # Command-line matches start before IKEMEN discovers external/mods.
    # Load the same hook on the disposable copy, leaving the real save intact.
    path = game / "save/config.json"
    config = json.loads(path.read_text())
    for module in ("dbz_score", "dbz_controls", "dbz_banter"):
        config["CommonLua"].insert(0, f"require('external.mods.{module}')")
    path.write_text(json.dumps(config, indent=2))


def prepare(game, mode):
    fighter = 1 if mode == 16 else 0 if mode >= 14 else 1 if mode >= 12 else mode % 2
    practice = mode in (0, 1, 4, 5, 6, 7, 12, 14)
    # Reload a fresh checkout for each round of testing, including live edits.
    shutil.copytree(ENGINE, game, ignore=shutil.ignore_patterns("replays", "*.log", "ikemen*.png"))
    load_score(game)
    combat_audio.meter_bank(game)
    (game / "save/replays").mkdir(exist_ok=True)
    if mode == 17:
        return ["./"+BINARY, "-dbzselect", "1", "-AppleMagnifiedMode", "YES"]
    stage = Path("stages") / (STAGES[fighter] + ".def")
    if practice or mode >= 8:
        gap = (120, 110, None, None, 320, 320, 565, 565, 425, 425, 425, 425, 240, 220, 120, 260, 400)[mode]
        text = (game / stage).read_text()
        for n, x in enumerate((-gap, gap), 1):
            text, count = re.subn(rf"(?m)^p{n}startx = .*", f"p{n}startx = {x}", text)
            if count != 1:
                raise ValueError(f"Missing player {n} position on {stage}")
        (game / stage).write_text(text)
    # Only the disposable match starts transformed. Let the Gohan trial
    # double as a way to face Ultra Ego's retaliation logic.
    if mode == 10:
        start_form(game, "teen_gohan", 1, 10000)
        start_form(game, "vegeta", 5, 40000)
    elif mode == 11:
        start_form(game, "vegeta", 4, 30000)
    elif 12 <= mode <= 15:
        start_form(game, "vegeta", 5, 40000)
        start_form(game, "teen_gohan", 2, 20000)
    ki = "3000" if mode >= 6 else "1500"
    return ["./"+BINARY, "-p1", FIGHTERS[fighter], "-p2", FIGHTERS[1-fighter],
            "-s", str(stage), "-p1.power", ki, "-p2.power", "2000" if mode >= 8 else ki,
            "-p2.ai", "0" if practice else "4", "-rounds", "2",
            "-time", "999" if practice else "99", "-AppleMagnifiedMode", "YES"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = ("gohan", "vegeta", "gohan-cpu", "vegeta-cpu", "gohan-move", "vegeta-move", "gohan-range", "vegeta-range",
             "gohan-finish", "vegeta-finish", "gohan-form", "vegeta-form", "ego-practice", "ego-cpu", "cell-practice", "cell-cpu", "prince-form", "select")
    parser.add_argument("mode", nargs="?", choices=modes)
    args = parser.parse_args()
    if not (ENGINE / BINARY).is_file():
        parser.error(f"Missing local engine at {ENGINE / BINARY}")
    direct = args.mode is not None
    mode = modes.index(args.mode) if direct else choose(17)
    while mode is not None:
        pad, keys = ROUTES[mode % 2]
        if mode == 17:
            pad, keys = "D-pad or stick, Cross to select", "Arrows, Z to select"
        elif mode == 16:
            pad, keys = ROUTES[1]
            print("Press R2 + L1 or C + Q for Vegeta's first Super Saiyan transformation.")
        elif mode >= 14:
            pad, keys = ROUTES[0]
            print("SSJ2 starts with a body shot and a high cross. Follow with Down + Triangle, then Up.")
            print("R1+Square Masenko    R1+Circle Super Dragon Flight    R1+Triangle Flash Kamehameha")
            print("Grounded: forward + R1+Square for Flash Kick, then Up on hit to chase.")
            print("Forward + R1+Cross for two blows. Neutral R1+Cross always fires Father-Son.")
        elif mode >= 12:
            pad = "R1+○  Double Galick Cannon     R1+△  Hakai     R1+×  Destruction"
            keys = "D+X    D+S    D+Z"
            print("Already in Ultra Ego. Double-tap forward for the shoulder rush.")
            print("After a hit, stay neutral to see the grin or interrupt it with a counter.")
        elif mode >= 6:
            if mode % 2:
                pad, keys = "R1+○  Galick Gun     R1+△  Big Bang     R1+×  Final Flash", "D+X    D+S    D+Z"
            else:
                pad, keys = "R1+□  Masenko     R1+△  Kamehameha     R1+×  Ultimate", "D+A    D+S    D+Z"
                print("R1+Cross by form — Base Super Kamehameha, SSJ Raging Masenko, SSJ2 Father-Son.")
        print(f"\n{CHOICES[mode]}\nDualSense    {pad}\nKeyboard     {keys}")
        if mode == 17:
            print("Pick P1, CPU, then stage. Create tags in team fights.")
        elif mode >= 8:
            print("R1+× (D+Z) starts your ultimate for 2000 Ki. A clean hit breaks the stage.")
            print("Answer a beam with a beam within 12 ticks. Tap face buttons to win the clash.")
            print("Tap L1 (Q) just before impact to teleport behind the attacker for 250 Ki.")
            if mode in (10, 11):
                print("Press R2 + L1 or C + Q at the start to see the final transformation.")
            if mode in (14, 15):
                print("R1+Cross fires the one-handed Father-Son Kamehameha.")
                print("Ultra Ego can brace the beam. Watch for a punish after he commits.")
            elif mode in (11, 12, 13):
                print("Ultra Ego uses the sphere at range and the Hakai rush up close.")
                print("Hold forward with R1+× (D+Z) for Final Flash at any distance.")
                print("A clear power lead lets you brace an ultimate with L2, but it still hurts.")
            elif mode == 9:
                print("Stay back for Final Flash or close in for Pain Rush.")
        elif mode >= 6:
            print("3000 Ki. Try a beam from here, then close in and try the same input.")
        elif mode >= 4:
            print("Double-tap forward and hold, then press light or guard. Double-tap back to evade.")
            print("Jump and double-tap forward or back for one air dash before landing.")
        else:
            print("At the dot, wait for contact and tap the next light as the pause ends.")
        if mode < 12:
            print("R2 + L1 or C + Q transforms at 1000 Ki.")
        print("Hold R2 or C to charge.")
        print("L2 or W guards. Options or Esc pauses. Touchpad or T taunts.\n", flush=True)
        with tempfile.TemporaryDirectory(prefix="pain-playtest-") as temp:
            game = Path(temp) / "ikemen"
            command = prepare(game, mode)
            # Only report errors from this session.
            (game / "Ikemen.log").write_text("")
            result = subprocess.run(command, cwd=game)
            log = game / "Ikemen.log"
            if log.exists() and log.stat().st_size:
                print(log.read_text(errors="replace")[-1800:])
            if result.returncode:
                raise SystemExit(result.returncode)
        mode = None if direct else choose(mode)


if __name__ == "__main__":
    main()
