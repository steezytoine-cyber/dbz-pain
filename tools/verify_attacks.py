"""Check installed attack cels, timing and current remaps without opening IKEMEN."""
from pathlib import Path
import re
import struct

CHARS = Path(__file__).resolve().parents[1] / "ikemen/chars"
# First active tick (zero based), number of active ticks, total duration.
TIMING = {
    200: (3,5,16), 205: (2,5,15), 208: (3,6,18), 210: (5,7,23),
    218: (7,9,28), 225: (3,4,16), 230: (4,6,15), 240: (6,8,22),
    600: (3,6,15), 601: (3,6,15), 610: (5,4,17), 630: (4,7,17),
    631: (4,7,17), 640: (5,9,22), 1000: (9,8,28)
}


def verify(slug):
    path = CHARS / slug / slug
    vegeta = slug.startswith("vegeta")
    raw = path.with_suffix(".sff").read_bytes()
    start, count = struct.unpack_from("<II", raw, 36)
    sprites = set()
    portraits = set()
    data = struct.unpack_from("<I", raw, 52)[0]
    for i in range(count):
        g, j, w, h, x, y = struct.unpack_from("<HHHHhh", raw, start + i*28)
        if g < 2000 and 38 <= j <= 87:
            assert (w,h,x,y) == (400,400,168,310), (slug,g,j)
        if g == 9000 and j >= 2:
            assert (w,h,x,y) == (100,100,0,0)
            pos, size = struct.unpack_from("<II", raw, start + i*28 + 16)
            portraits.add(raw[data+pos+4:data+pos+size])
        assert (g,j) not in sprites
        sprites.add((g,j))
    banks = sorted(g for g,j in sprites if g < 500 and j == 5)
    assert len(banks) == (5 if vegeta else 3) - slug.endswith("_ssj")
    cns = path.with_suffix(".cns").read_text()
    forms = 5 if vegeta else 2
    assert len(portraits) == forms and all((9000, form+1) in sprites for form in range(1, forms+1))
    assert "source = 9000, 0" in cns and "dest = 9000, 1 + var(40)" in cns
    for group in banks:
        for tier in (0,1000,1500):
            for j in range(38,88):
                assert (group+tier,j) in sprites, (slug,group,tier,j)
                if tier:
                    assert f"{group},{j} = {group+tier},{j}\n" in cns
    actions = {}
    for block in path.with_suffix(".air").read_text().split("[Begin Action ")[1:]:
        index = int(block.split("]")[0])
        assert index not in actions, (slug,index)
        tick, active, keys, box = 0, [], [], False
        for line in block.splitlines()[1:]:
            if line.strip().startswith("Clsn1["):
                box = True
            if not re.match(r"^\d+,",line):
                continue
            g,j,_,_,duration = map(int,line.split(",")[:5])
            if index % 10000 in (20,21,100,101,102,105,106,107,130,131,132,755,*TIMING, 215, 410, 605, 1026) or 2357 <= index <= 2360:
                assert (g,j) in sprites, (slug,index,g,j)
            keys.append((tick,j))
            if box:
                active.extend(range(tick,tick+duration))
                box = False
            tick += duration
        actions[index] = (tick,active,keys)
    expected = dict(TIMING)
    expected[215] = (4,4,22) if vegeta else (3,6,19)
    expected[410] = (5,6,21) if vegeta else (4,4,20)
    for bank in range(len(banks)):
        base = bank*10000
        for action, (first,length,total) in expected.items():
            ticks,active,keys = actions[base+action]
            assert ticks == total and active == list(range(first,first+length)), (slug,bank,action,ticks,active)
            if action in (600,601,610,630,631):
                assert all(j >= 38 for _,j in keys), (slug,bank,action)
        if vegeta:
            keys = dict(actions[base+1026][2])
            assert [keys[t] for t in range(3,32,4)] == [65,64,61,39,42,71,66,16]
    print(slug, len(banks)*3, "art banks and", len(expected)*len(banks), "attack timelines passed")


if __name__ == "__main__":
    for fighter in ("teen_gohan","teen_gohan_ssj","vegeta","vegeta_ssj"):
        verify(fighter)
