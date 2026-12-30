"""Check both AIR timelines and print the cut boundaries at 60 Hz."""
import argparse
import re
from pathlib import Path

def check(path, form, expected):
    sections = re.split(r"(?im)^\[begin action\s+(\d+)\]\s*$", path.read_text())
    for number in (2790+form,2780+form):
        found = [body for key,body in zip(sections[1::2], sections[2::2]) if int(key)==number]
        if len(found)!=1:
            raise ValueError(f"Expected exactly one action {number}")
        ticks=0
        changes=[]
        last=None
        for row in found[0].splitlines():
            row=row.partition(';')[0].strip()
            if not row:
                continue
            if row.lower()=='loopstart':
                raise ValueError(f"Endless action {number}")
            if not re.match(r'^-?\d+\s*,',row):
                continue
            g,j,_,_,duration=map(int,row.split(',')[:5])
            if duration<=0:
                raise ValueError(f"Non-finite hold in action {number}")
            if last!=g:
                changes.append((ticks,g,j))
            last=g
            ticks+=duration
        if ticks!=expected:
            raise ValueError(f"Action {number} lasts {ticks}, expected {expected}")
        print(number, ticks, f"{ticks/60:.2f}s", changes)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("air",type=Path)
    parser.add_argument("form",type=int)
    parser.add_argument("ticks",type=int)
    args=parser.parse_args()
    check(args.air,args.form,args.ticks)
