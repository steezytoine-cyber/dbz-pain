"""Time the portrait, overlay and pause from the same form-specific score."""
from pathlib import Path
import subprocess
import tempfile

# Seconds in the supplied recording and durations in 60 Hz simulation ticks.
# Preserve the bird across the eye and the profile. Hold for the red fracture.
DOVE = ([(7.38,12)] + [(7.86+i*0.16,3) for i in range(18)] +
        [(11.4,4),(11.68,4),(12.14,4),(13.04,4),(15.78,4),(16.65,4),(20.3,5),(22.1,5)])
SNAP = [(24.7,16),(28.1,4),(28.46,5),(29.08,4),(29.57,4),(30.04,3),(30.42,3)]
RELEASE = [(34.1,5),(34.76,3),(35.08,3),(35.38,3),(35.7,4),(36.1,4),
           (36.58,3),(37.01,3),(37.56,3),(38.16,3),(39.02,3),(40.3,3),(40.95,2)]
STARE = [(71.23,6),(72.18,6),(73.37,6),(74.63,6),(76.3,6),(78.9,9)]
GOHAN = DOVE + SNAP + RELEASE + STARE
TICKS = sum(t for _,t in GOHAN)


def bake(source, root, replace):
    with tempfile.TemporaryDirectory(prefix="pain-awaken-") as tmp:
        folder = Path(tmp)
        program = folder/"dove"
        subprocess.run(["swiftc","-O","-module-cache-path",str(folder/"modules"),
                        str(root/"tools/awakening.swift"),"-o",str(program)],check=True)
        subprocess.run([str(program),str(source),tmp,*[str(t) for t,_ in GOHAN]],check=True)
        sprites = [dict(grp=2985,idx=i,path=folder/f"awakening-{i}.png",ax=240,ay=135)
                   for i in range(len(GOHAN))]
        for name in ("teen_gohan","teen_gohan_ssj"):
            replace(root/"ikemen/chars"/name/(name+".sff"),sprites)


def hold(vegeta):
    return "60" if vegeta else f"ifelse(var(40) = 2,{TICKS},60)"


def custom(action, frame, vegeta, form):
    if vegeta or form != 2:
        return False
    action(2792)
    for i, (_,ticks) in enumerate(GOHAN):
        frame(2985,i,ticks)
    action(2782)
    frame(2702,1,TICKS-30)
    for i in range(10):
        frame(2703,20+i,3)
    return True
