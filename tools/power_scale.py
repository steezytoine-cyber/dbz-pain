"""Gameplay ranks across eras. These are tuning values, not published power levels."""
import re

# Index by actual transformation, never by shared animation bank.
PROFILES = {
    "teen_gohan": (("Cell Games", 10), ("SSJ", 20), ("SSJ2", 32)),
    "vegeta": (("Base", 10), ("SSJ", 20), ("SSJ2", 30),
               ("God", 45), ("Blue", 55), ("Ultra Ego", 65)),
}
BRACE_GAP = 12


def strength(slug, max_form):
    forms = PROFILES[slug]
    assert len(forms) == max_form + 1
    value = "0"
    for index, (_, rank) in reversed(list(enumerate(forms))):
        value = f"ifelse(var(40) = {index}, {rank}, {value})"
    return value


def ultimate_guards(states):
    # IKEMEN guardflag is static. Compile two mutually exclusive versions
    # of the same contact, sampling both forms on the release tick.
    def variants(match):
        state = match[1]
        block = match[0]
        assert "\nguardflag =\n" in block
        gap = "((enemynear, fvar(12)) - fvar(12))"
        superior = f"(fvar(12) > 0 && {gap} >= {BRACE_GAP})"
        damage = {"3060": (20, 17, 14), "3065": (120, 100, 84), "3068": (122, 105, 88)}[state]
        close, clear, vast = damage
        chip = f"ifelse({gap} >= 30, {vast}, ifelse({gap} >= 20, {clear}, {close}))"
        normal = block.replace("trigger1 =", f"triggerall = !{superior}\ntrigger1 =", 1)
        brace = block.replace("trigger1 =", f"triggerall = {superior}\ntrigger1 =", 1)
        brace = re.sub(r"(?m)^(damage = [0-9]+), 0$", rf"\1, {chip}", brace)
        brace = brace.replace("\nguardflag =\n", """
guardflag = H
guard.kill = 1
guard.pausetime = 0, 9
guard.hittime = 28
guard.ctrltime = 28
guard.slidetime = 22
guard.velocity = -21
""")
        return normal + "\n; Stronger standing guard still takes damage.\n" + brace

    return re.sub(r"(?m)^\[State (3060|3065|3068), [^\n]+\]\ntype = (?:Projectile|HitDef)\n[^\n]*(?:\n[^\n]+)*", variants, states)
