"""Exercise menu backtracking, returning to title, and two-value GLFW key reports."""
import json
import subprocess
import tempfile
from pathlib import Path

from playtest import prepare

PROBE = r"""
local count=0
local function log(...)
    local f = assert(io.open('selection.log','a'))
    for _, v in ipairs({...}) do f:write(tostring(v),' ') end
    f:write('\n')
    f:close()
end
local original = commandGetState
local keys={[50]='a',[75]='b',[95]='a',[115]='$F',[130]='a',[155]='b',[178]='a',[215]='b',[235]='b',[260]='b'}
function commandGetState(cmd, button)
 if cmd==main.t_cmd[1] or (cmd==main.t_cmd[2] and main.t_pIn[2]==1) then
  return button==keys[count]
 end
 return original(cmd,button)
end
local called=0
local actual=setKeyConfig
function setKeyConfig(pn,j,b)
 called=called+1
 log('map',count,b[1],b[2],b[3],b[4],b[5],b[14])
 actual(pn,j,b)
end
function getJoystickName() return 'Sony DualSense' end
function getJoystickPresent() return true end
function getJoystickKey() return count>=22 and count<=27 and '16' or '',1 end
hook.add('start.f_selectScreen','testing',function()
 count=count+1
 if count==65 or count==88 or count==169 then screenshot() end
 if count%10==0 then log(count,#start.p[1].t_selected,#start.p[2].t_selected,main.txt_mainSelect.text) end
 if count==420 then os.exit() end
end)
local real=refresh
local after=0
function refresh()
 if count>=260 then
   after=after+1
   if after==95 then screenshot() end
   if after==110 then log('done',called);os.exit() end
 end
 real()
end
"""


def verify(game):
    command = prepare(game, 17)
    conf = game / 'save/config.json'
    data = json.loads(conf.read_text())
    data['VolumeMaster'] = 0
    conf.write_text(json.dumps(data))
    with (game / 'external/mods/dbz_controls.lua').open('a') as f:
        f.write(PROBE)
    (game / "Ikemen.log").write_text("")
    subprocess.run(command, cwd=game, timeout=120, check=True)
    trace = (game/'selection.log').read_text()
    for event in ('map 22 15 17 18 16 1 9', 'map 28 -3 -4 -1 -2 1 9',
                  '60 1 0 PICK CPU FIGHTER', '80 0 0 PICK YOUR FIGHTER',
                  '150 1 1 CHOOSE STAGE', '170 1 0 PICK CPU FIGHTER',
                  '200 1 1 CHOOSE STAGE', '240 0 0 PICK YOUR FIGHTER', 'done 2'):
        assert event in trace, (event, trace)
    assert not (game/'Ikemen.log').exists() or not (game/'Ikemen.log').read_text().strip()
    print('PASS D-pad routing, Cross, Circle, CPU labels and title return')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='pain-select-') as tmp:
        verify(Path(tmp) / 'ikemen')
