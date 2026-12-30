"""Time the portrait, overlay and pause from the same form-specific score."""
from pathlib import Path
import subprocess
import tempfile


def compile_cinema(tools, folder, source, program):
    # Use the same grade in every compilation path. Swift top-level code
    # (including await in the video importer) lives in main.swift.
    main = folder/"main.swift"
    main.write_text((tools/source).read_text())
    subprocess.run(["swiftc","-O","-module-cache-path",str(folder/"modules"),
                    str(main),str(tools/"arcade_grade.swift"),"-o",str(program)],check=True)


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
        compile_cinema(root/"tools",folder,"awakening.swift",program)
        subprocess.run([str(program),str(source),tmp,*[str(t) for t,_ in GOHAN]],check=True)
        sprites = [dict(grp=2985,idx=i,path=folder/f"awakening-{i}.png",ax=720,ay=405)
                   for i in range(len(GOHAN))]
        for name in ("teen_gohan","teen_gohan_ssj"):
            replace(root/"ikemen/chars"/name/(name+".sff"),sprites)


def hold(vegeta):
    if vegeta:
        return "ifelse(var(40) = 1,120,ifelse(var(40) = 5,198,60))"
    return f"ifelse(var(40) = 2,{TICKS},60)"


def custom(action, frame, vegeta, form):
    if vegeta and form == 1:
        action(2791)
        for i in range(10):
            frame(2986,0,3,0.92+0.019*i,-i*3,2*i)
        frame(2700,58,3)
        for i in range(9):
            frame(2986,1,3,1.09-0.02*i,0,0)
        frame(2700,59,3)
        for i in range(13):
            t = i/12
            frame(2702,11,3,0.79+0.59*(1-t)**3,0,round(174*(1-t)**3))
        for i in range(6):
            frame(2702,10,3,0.82+0.024*i,-13*i,7*i)
        action(2781)
        frame(2702,1,60)
        for i in range(20):
            frame(2703,10+i%10,3)
        return True
    if vegeta and form == 5:
        action(2795)
        for i in range(9):
            frame(2986,2,3,0.91+0.025*i,-11*i,4*i)
        frame(2700,58,3)
        for i in range(10):
            frame(2986,4,3,1.22-i*0.035,0,round(112*(1-i/9)))
        frame(2986,5,66,0.90)
        for i in range(6):
            frame(2986,3,3,1.02+0.04*i,-12*i,3*i)
        frame(2700,59,3)
        for i in range(11):
            t = i/10
            frame(2702,51,3,0.80+0.32*(1-t)**2,0,round(106*(1-t)**2))
        for i in range(6):
            frame(2962,0,3,0.92+i*0.032,-9*i,0)
        action(2785)
        frame(2702,1,66)
        frame(2986,6,60,2.0,-16,232)
        frame(2702,1,18)
        for i in range(18):
            frame(2703,50+i%10,3)
        return True
    if vegeta or form != 2:
        return False
    action(2792)
    for i, (_,ticks) in enumerate(GOHAN):
        frame(2985,i,ticks,0.90)
    action(2782)
    frame(2702,1,TICKS-30)
    for i in range(10):
        frame(2703,20+i,3)
    return True


def royal_sprites(folder):
    for i in range(7):
        yield dict(grp=2986,idx=i,path=folder/f"royal-{i}.png",ax=320 if i==6 else 720,ay=180 if i==6 else 405)


def bake_royal(root, replace):
    import struct
    # Work from the already inked project cels. Keep the original banks intact.
    with tempfile.TemporaryDirectory(prefix="pain-ink-") as tmp:
        folder = Path(tmp)
        chars = root/"ikemen/chars"
        raw = (chars/"vegeta/vegeta.sff").read_bytes()
        off,n,_,_,data = struct.unpack_from("<5I",raw,36)
        use = {(2702,11):"first",(2702,10):"eye",(2702,40):"before",
               (2962,0):"grin",(2702,51):"rise"}
        for i in range(n):
            at = off+i*28
            key = struct.unpack_from("<HH",raw,at)
            if key in use:
                pos,length = struct.unpack_from("<II",raw,at+16)
                (folder/(use[key]+".png")).write_bytes(raw[data+pos+4:data+pos+length])
        compile_cinema(root/"tools",folder,"royal_panels.swift",folder/"ink")
        subprocess.run([str(folder/"ink"),tmp],check=True)
        for slug in ("vegeta","vegeta_ssj"):
            target = chars/slug/(slug+".sff")
            # Check the final size before replacing a working bank.
            trial = folder/target.name
            trial.write_bytes(target.read_bytes())
            replace(trial,list(royal_sprites(folder)))
            if trial.stat().st_size >= 100*1024**2:
                raise ValueError("Check archive size before adding the manga panels")
            target.write_bytes(trial.read_bytes())

def preserve_recording(root):
    """Retain the approved video-only cels across a full rebuild without the MOV."""
    import struct
    path = root/"ikemen/chars/teen_gohan/teen_gohan.sff"
    raw = path.read_bytes()
    off,n,_,_,data = struct.unpack_from("<5I",raw,36)
    frames = {}
    for i in range(n):
        at = off + i*28
        g,j,w,h = struct.unpack_from("<4H",raw,at)
        if g == 2985 and (w,h) == (1440,810):
            pos,size = struct.unpack_from("<II",raw,at+16)
            frames[j] = raw[data+pos+4:data+pos+size]
    if set(frames) != set(range(len(GOHAN))):
        raise ValueError("Restore the checked-in Gohan bank or run --awakening with the supplied recording before rebuilding")
    return frames


def restore_recording(root, replace, frames):
    with tempfile.TemporaryDirectory(prefix="pain-reveal-") as tmp:
        sprites = []
        for index, png in frames.items():
            file = Path(tmp)/f"{index}.png"
            file.write_bytes(png)
            sprites.append(dict(grp=2985,idx=index,path=file,ax=720,ay=405))
        for name in ("teen_gohan","teen_gohan_ssj"):
            replace(root/"ikemen/chars"/name/(name+".sff"),sprites)
