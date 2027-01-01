"""Ultra Ego. Screen-space acting only, no target bind or free damage."""
import struct
import combat_audio

HOLD = 720
HIT = 18
CUT = 54
STRIKE = 2994
RECEIVE = 2995


def strikers(action, frame, banks, vegeta):
    # The active opponent supplies their own form, palette and damage remap.
    for offset, bank in banks:
        action(STRIKE+offset)
        for pose, x, y, t in [
            (48,-452,378,6), (49,-415,376,4), (50,-332,355,4), (51,-226,337,4),
            (40,-168,328,3), (40,-161,331,6), (40,-144,330,6),
            (40,-130,337,6), (41,-164,355,6), (44,-235,369,9)
        ]:
            frame(bank,pose,t,2.45,x,y + (45 if vegeta and pose == 40 else 0))
    if not vegeta:
        return
    # Pre-change wounded base form is fixed because the live bank is already Ego.
    action(RECEIVE)
    for pose, x, y, t in [
        (0,190,375,9), (0,191,372,6), (0,190,375,3),
        (1,204,378,3), (2,213,374,6), (2,230,378,6),
        (2,243,387,6), (1,250,396,6), (3,255,385,9)
    ]:
        frame(2987,pose,t,2.45,65-x,y)


# Chosen solo shots from the supplied Jan 1 recording, in source order.
TIMES = [12.9,14.2,21.85,23.35,25.15,26.61,27.22,28.18,32.88,34.12,40.95,46.92,48.22,49.15,50.3,51.23,64.5,64.8,65.25,65.85,66.36,66.74,67.25,70.9,72.4,74.8,133.9,135.5,139.28,142.95,148.82,152.1,153.48,154.1,155.85,162.98,164.18,171.38,172.24,173.15]
# Source seconds to simulation ticks. Repeat the open mouth and electrical arcs
# without storing duplicate artwork. No Granolah or reaction shots are admitted.
CUTS = [
    (54,12.9),(69,14.2),(82,21.85),(103,23.35),(127,25.15),
    (156,26.61),(183,27.22),(206,28.18),(226,32.88),(245,34.12),
    (257,32.88),(271,34.12),(282,32.88),(294,34.12),
    (300,40.95),(321,46.92),(338,48.22),(348,49.15),(357,50.3),
    (365,51.23),(372,49.15),(380,64.5),(390,64.8),(396,65.25),
    (405,65.85),(409,65.25),(414,65.85),(420,66.36),(426,66.74),
    (432,67.25),(441,70.9),(453,72.4),(463,74.8),
    (474,133.9),(485,135.5),(494,139.28),(504,142.95),
    (530,148.82),(538,152.1),(547,153.48),(557,154.1),(569,155.85),
    (587,162.98),(608,164.18),(629,162.98),(643,171.38),
    (655,172.24),(666,173.15),(682,172.24),(696,173.15),(706,164.18),
]
RASTER = 2


def panels(action,frame):
    action(2795)
    for i in range(CUT//3):
        frame(2700,58 if i==HIT//3 else i%12,3)
    for (start,src), (end,_) in zip(CUTS,CUTS[1:]+[(HOLD,None)]):
        duration = end-start
        for t in range(0,duration,3):
            # Settle on the wounded face, push in on the laugh and frame the ear.
            zoom = 2.69
            if start < 82:
                zoom += .32*(82-start-t)/28
            elif start < 156:
                zoom += .23*(start+t-82)/74
            elif start < 300:
                zoom += .17*(start+t-156)/144
            elif start == 504:
                zoom += .17*t/duration
            elif start >= 587:
                zoom += .16*(start+t-587)/133
            # Keep source lettering outside the camera. The original art and
            # attribution in COMBAT_SPEC remain intact. Favor the ear in profile.
            zoom += .55
            left = round(240*zoom-640)
            pan = max(125, left-64)
            frame(2986,3+TIMES.index(src),min(3,duration-t),zoom,pan)
    action(2785)
    frame(2702,1,HIT)
    for i in range(8):
        frame(2802,10+i,2,.43+.064*i,138,70,"AS205D256")
    frame(2702,1,CUT-HIT-16)
    frame(2986,RASTER,HOLD-CUT,.9)


def cast():
    layers = []
    for i,anim in enumerate((RECEIVE,STRIKE)):
        redirect = "redirectid = enemynear, id" if i else ""
        bank = " + (enemynear, var(41))" if i else ""
        layers.append(f"""
[State 3500, Body blow {i}]
type = Explod
triggerall = time = 14 && var(40) = 5 && numenemy
trigger1 = 1
{redirect}
anim = {anim}{bank}
id = {8766+i}
postype = left
pos = 640,360
facing = {1 if i else -1}
sprpriority = {34+i}
supermovetime = {CUT+10}
removetime = -2
ontop = 0
ownpal = 1
""")
    return "".join(layers)


def sound(root):
    cue = (root/"assets/aftermath/vegeta_ego.wav").read_bytes()
    for slug in ("vegeta","vegeta_ssj"):
        path = root/"ikemen/chars"/slug/(slug+".snd")
        data = path.read_bytes()
        dst = bytearray(data[:struct.unpack_from("<I",data,20)[0]])
        changed = 0
        for (g,j),wav in combat_audio.samples(data):
            if (g,j) == (9520,39):
                wav = cue
                changed += 1
            dst.extend(struct.pack("<4I",len(dst)+16+len(wav),len(wav),g,j))
            dst.extend(wav)
        if changed != 1:
            raise ValueError("Expected one Ultra Ego voice slot")
        if dst != data:
            path.write_bytes(dst)


def encode(rgb):
    """Lossless RGB PNG with unfiltered scanlines for dithered artwork."""
    import zlib
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    if len(rgb) != 270*(480*3+1):
        raise ValueError("Incomplete Ultra Ego cel")
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR",struct.pack(">2I5B",480,270,8,2,0,0,0))
            + chunk(b"IDAT",zlib.compress(rgb,6)) + chunk(b"IEND",b""))


def preserve(root):
    raw = (root/"ikemen/chars/vegeta/vegeta.sff").read_bytes()
    off,n,_,_,data = struct.unpack_from("<5I",raw,36)
    out = {}
    for i in range(n):
        at = off+i*28
        g,j,w,h = struct.unpack_from("<4H",raw,at)
        if g == 2986 and j >= RASTER:
            if (w,h) != ((1440,810) if j == RASTER else (480,270)):
                raise ValueError("Unexpected cut size, rebuild with --ego-film")
            pos,length = struct.unpack_from("<II",raw,at+16)
            out[j] = raw[data+pos+4:data+pos+length]
    if sorted(out) != list(range(RASTER,len(TIMES)+3)):
        raise ValueError("Restore the checked-in bank or rebuild with --ego-film")
    return out


def sprites(folder, art):
    for i, data in art.items():
        path = folder/f"ego-{i}.png"
        path.write_bytes(data)
        yield dict(grp=2986,idx=i,path=path,ax=720 if i==RASTER else 240,ay=405 if i==RASTER else 135)
