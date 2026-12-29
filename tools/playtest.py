"""Quick matches with the installed IKEMEN build and a disposable save."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ENGINE = Path(__file__).resolve().parents[1] / "ikemen"
BINARY = "Ikemen_GO_MacOS"
FIGHTERS = ("teen_gohan", "vegeta")
STAGES = ("rocky_wasteland", "sunset_overpass")
PRACTICE = ("Gohan   ·   Air combo practice", "Vegeta   ·   Pressure practice")
CHOICES = PRACTICE + ("Gohan   ·   Fight CPU Vegeta", "Vegeta   ·   Fight CPU Gohan")
CHOICES += ("Gohan   ·   Movement practice", "Vegeta   ·   Movement practice")
ROUTES = (
    ("□  □  ↓△  ↑  □  ×  ·  □  ×  △", "A  A  ↓S  ↑  A  Z  ·  A  Z  S"),
    ("□  □  △  △  ·  □  □  △  △  R1+□", "A  A  S  S  ·  A  A  S  S  D+A"),
)


def choose(last):
    menu = """
on run argv
    set optionsList to items 2 thru 7 of argv
    set pick to choose from list optionsList with title "DBZ PAIN   /   Playtest" with prompt "Choose Player 1. Combo practice starts close. Movement practice gives you room to dash. P2 can join either practice." default items {item 1 of argv} OK button name "Play" cancel button name "Done"
    if pick is false then return ""
    return item 1 of pick
end run
"""
    result = subprocess.run(["/usr/bin/osascript", "-e", menu, CHOICES[last], *CHOICES],
                            check=True, text=True, capture_output=True)
    choice = result.stdout.strip()
    return CHOICES.index(choice) if choice else None


def prepare(game, mode):
    fighter = mode % 2
    practice = mode not in (2, 3)
    # Reload a fresh checkout for each round of testing, including live edits.
    shutil.copytree(ENGINE, game, ignore=shutil.ignore_patterns("replays", "*.log", "ikemen*.png"))
    (game / "save/replays").mkdir(exist_ok=True)
    stage = Path("stages") / (STAGES[fighter] + ".def")
    if practice:
        gap = 320 if mode >= 4 else (120, 110)[fighter]
        text = (game / stage).read_text()
        for n, x in enumerate((-gap, gap), 1):
            text, count = re.subn(rf"(?m)^p{n}startx = .*", f"p{n}startx = {x}", text)
            if count != 1:
                raise ValueError(f"Missing player {n} position on {stage}")
        (game / stage).write_text(text)
    return ["./"+BINARY, "-p1", FIGHTERS[fighter], "-p2", FIGHTERS[1-fighter],
            "-s", str(stage), "-p1.power", "1500", "-p2.power", "1500",
            "-p2.ai", "0" if practice else "4", "-rounds", "2",
            "-time", "999" if practice else "99", "-AppleMagnifiedMode", "YES"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = ("gohan", "vegeta", "gohan-cpu", "vegeta-cpu", "gohan-move", "vegeta-move")
    parser.add_argument("mode", nargs="?", choices=modes)
    args = parser.parse_args()
    if not (ENGINE / BINARY).is_file():
        parser.error(f"Missing local engine at {ENGINE / BINARY}")
    direct = args.mode is not None
    mode = modes.index(args.mode) if direct else choose(0)
    while mode is not None:
        pad, keys = ROUTES[mode % 2]
        print(f"\n{CHOICES[mode]}\nDualSense    {pad}\nKeyboard     {keys}")
        if mode >= 4:
            print("Double-tap forward and hold, then press light or guard. Double-tap back to evade.")
            print("Jump and double-tap forward or back for one air dash before landing.")
        else:
            print("At the dot, wait for contact and tap the next light as the pause ends.")
        print("Create or Return transforms at 1000 Ki. Hold R2 or C to charge.")
        print("L2 or W guards. Esc exits the match.\n", flush=True)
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
