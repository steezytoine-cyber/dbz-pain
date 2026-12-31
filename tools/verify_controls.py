"""Muted IKEMEN integration test. Inputs are scripted, no controller needed."""
import json
import subprocess
import tempfile
from pathlib import Path

from playtest import prepare

PROBE = """
local real = commandGetState
local play = charSndPlay
local calls, clock = {}, 0
function charSndPlay(p,g,n,...)
    if g == 9522 then calls[p] = n end
    play(p,g,n,...)
end
function commandGetState(c,b)
    if c==main.t_cmd[1] and b=='m' and (clock==190 or clock==205) then return true end
    return real(c,b)
end
local key = getKey
function getKey(...)
    if clock==225 then return 't' end
    return key(...)
end
hook.add('loop','lab.pad',function()
    clock=clock+1
    player(1)
    local f=assert(io.open('controls.log','a'))
    f:write(clock,' ',gametime(),' ',stateno(),' ',var(40),' ',calls[1] or -1,' ',calls[2] or -1,'\\n')
    f:close()
    if clock==560 then os.exit() end
end)
"""


def verify(game):
    command = prepare(game, 1)
    conf = game / 'save/config.json'
    data = json.loads(conf.read_text())
    data['VolumeMaster'] = 0
    conf.write_text(json.dumps(data))
    with (game / 'external/mods/dbz_controls.lua').open('a') as f:
        f.write(PROBE)
    cns = game / 'chars/vegeta/vegeta.cns'
    marker = '\n[Statedef -2]\n'
    actions = ''
    for ticks, keys in [('170','s'), ('[410,453]','U'), ('485','cd')]:
        actions += f'\n[State -2, lab]\ntype = AssertInput\ntrigger1 = gametime = {ticks}\n'
        for i, key in enumerate(keys):
            actions += f'flag{i+1 if i else ""} = {key}\n'
    cns.write_text(cns.read_text().replace(marker, marker+actions))
    subprocess.run(command, cwd=game, timeout=150, check=True)
    rows = [list(map(int, line.split())) for line in (game/'controls.log').read_text().splitlines()]
    assert len(rows) == 560
    assert rows[193][1] == rows[201][1] < rows[210][1], 'Options pause/resume'
    assert any(r[2] == 795 for r in rows), 'Manual challenge'
    assert min(rows[-1][4:]) >= 0, 'Rival reply'
    assert all(r[3] == 0 for r in rows if r[1] < 485), 'Create transformed'
    assert any(r[2] == 755 for r in rows), 'Hold up to fly'
    assert any(r[2] == 3500 for r in rows), 'Charge + L1'
    print('PASS pause/resume, challenge, reply, Create isolation, flight, transformation')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='pain-controls-') as tmp:
        verify(Path(tmp) / 'ikemen')
