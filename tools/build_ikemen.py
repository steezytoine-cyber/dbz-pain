#!/usr/bin/env python3
"""Compile DBZ Pain PNG32 assets into native IKEMEN GO v0.99.0 SFF v2.010, AIR, DEF, CNS, and Screenpack files."""
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple
import finishers
import rivals
import power_scale
import destruction
import cell_games
import awakenings
import combat_audio
import ultimate_forms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IKEMEN = os.path.join(ROOT, "ikemen")
SLICES = "/tmp/ikemen_slices"


def png_size(path):
    with open(path, "rb") as f:
        hdr = f.read(24)
    return struct.unpack(">II", hdr[16:24])


def write_sff_v2(out_path, sprites):
    """
    sprites: list of dicts {grp, idx, path, ax, ay}
    Writes SFF v2.010 with raw PNG32 (fmt=12, cd=32) stored in ldata.
    """
    num_pal = 1
    num_spr = len(sprites)
    pal_off = 512
    spr_off = pal_off + num_pal * 16
    ldata_off = spr_off + num_spr * 28

    # Dummy 256-color RGBA palette in ldata (1024 bytes)
    ldata = bytearray(1024)
    pal_node = struct.pack("<HHHHII", 1, 1, 256, 0, 0, 1024)

    spr_nodes = bytearray()
    for s in sprites:
        raw_png = open(s["path"], "rb").read()
        w, h = png_size(s["path"])
        doff = len(ldata)
        chunk = struct.pack("<I", w * h * 4) + raw_png
        ldata.extend(chunk)
        # Align to 4 bytes
        while len(ldata) % 4:
            ldata.append(0)
        dlen = len(chunk)
        spr_nodes.extend(
            struct.pack(
                "<HHHHhhHBBIIHH",
                s["grp"],
                s["idx"],
                w,
                h,
                int(s["ax"]),
                int(s["ay"]),
                0,   # link
                12,  # fmt = PNG32
                32,  # color depth
                doff,
                dlen,
                0,   # pal index
                0,   # flags = 0 (ldata)
            )
        )

    tdata_off = ldata_off + len(ldata)
    tdata_len = 0

    header = bytearray(512)
    header[0:12] = b"ElecbyteSpr\x00"
    header[12:16] = struct.pack("<4B", 0, 1, 0, 2)  # v2.010
    header[24:28] = struct.pack("<4B", 0, 0, 0, 2)
    header[36:68] = struct.pack(
        "<8I",
        spr_off,
        num_spr,
        pal_off,
        num_pal,
        ldata_off,
        len(ldata),
        tdata_off,
        tdata_len,
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header)
        f.write(pal_node)
        f.write(spr_nodes)
        f.write(ldata)
    print(f"Wrote SFF v2 {out_path} ({num_spr} sprites, {os.path.getsize(out_path)//1024} KB)")


def patch_system_sff(src_sff, dst_sff, extra_sprites):
    """Clone stock mugen1/system.sff and append DBZ Pain PNG32 sprites (e.g. 999,0 logo & 999,1 title bg)."""
    raw = open(src_sff, "rb").read()
    spr_off, num_spr, pal_off, num_pal, ldata_off, ldata_len, tdata_off, tdata_len = struct.unpack("<8I", raw[36:68])
    pal_bytes = raw[pal_off : pal_off + num_pal * 16]
    spr_bytes = bytearray(raw[spr_off : spr_off + num_spr * 28])
    ldata = bytearray(raw[ldata_off : ldata_off + ldata_len])
    tdata = raw[tdata_off : tdata_off + tdata_len]

    while len(ldata) % 4:
        ldata.append(0)

    for s in extra_sprites:
        raw_png = open(s["path"], "rb").read()
        w, h = png_size(s["path"])
        doff = len(ldata)
        chunk = struct.pack("<I", w * h * 4) + raw_png
        ldata.extend(chunk)
        while len(ldata) % 4:
            ldata.append(0)
        spr_bytes.extend(
            struct.pack(
                "<HHHHhhHBBIIHH",
                s["grp"],
                s["idx"],
                w,
                h,
                int(s["ax"]),
                int(s["ay"]),
                0,
                12,
                32,
                doff,
                len(chunk),
                0,
                0,
            )
        )

    new_num_spr = num_spr + len(extra_sprites)
    new_pal_off = 512
    new_spr_off = new_pal_off + len(pal_bytes)
    new_ldata_off = new_spr_off + len(spr_bytes)
    new_tdata_off = new_ldata_off + len(ldata)

    header = bytearray(raw[:512])
    header[36:68] = struct.pack(
        "<8I",
        new_spr_off,
        new_num_spr,
        new_pal_off,
        num_pal,
        new_ldata_off,
        len(ldata),
        new_tdata_off,
        len(tdata),
    )
    os.makedirs(os.path.dirname(dst_sff), exist_ok=True)
    with open(dst_sff, "wb") as f:
        f.write(header)
        f.write(pal_bytes)
        f.write(spr_bytes)
        f.write(ldata)
        f.write(tdata)
    print(f"Patched system SFF -> {dst_sff} ({new_num_spr} sprites)")


def replace_sff_sprites(sff_path, replacements):
    """Upsert (replace existing OR append new) (grp, idx) PNG32 sprites inside an existing SFF v2 file without touching any other sprites."""
    raw = open(sff_path, "rb").read()
    spr_off, num_spr, pal_off, num_pal, ldata_off, ldata_len, tdata_off, tdata_len = struct.unpack("<8I", raw[36:68])
    pal_bytes = raw[pal_off : pal_off + num_pal * 16]
    spr_bytes = bytearray(raw[spr_off : spr_off + num_spr * 28])
    ldata = bytearray(raw[ldata_off : ldata_off + ldata_len])
    tdata = raw[tdata_off : tdata_off + tdata_len]

    rep_map = {(r["grp"], r["idx"]): r for r in replacements}
    handled = set()
    while len(ldata) % 4:
        ldata.append(0)

    def append_png_to_ldata(r):
        raw_png = open(r["path"], "rb").read()
        w, h = png_size(r["path"])
        doff = len(ldata)
        chunk = struct.pack("<I", w * h * 4) + raw_png
        ldata.extend(chunk)
        while len(ldata) % 4:
            ldata.append(0)
        return w, h, doff, len(chunk)

    for i in range(num_spr):
        off = i * 28
        grp, idx = struct.unpack_from("<HH", spr_bytes, off)
        if (grp, idx) in rep_map:
            r = rep_map[(grp, idx)]
            # Re-baking identical frames must not grow the SFF on every run.
            ax, ay, link, fmt, depth, pos, size, pal, flags = struct.unpack_from("<hhHBBIIHH", spr_bytes, off + 8)
            if (fmt, depth, flags) == (12, 32, 0) and (ax, ay) == (r.get("ax", 0), r.get("ay", 0)):
                with open(r["path"], "rb") as source:
                    if ldata[pos + 4:pos + size] == source.read():
                        handled.add((grp, idx))
                        continue
            w, h, doff, clen = append_png_to_ldata(r)
            struct.pack_into(
                "<HHHHhhHBBIIHH",
                spr_bytes, off, grp, idx, w, h,
                int(r.get("ax", 0)), int(r.get("ay", 0)),
                0, 12, 32, doff, clen, 0, 0,
            )
            handled.add((grp, idx))

    added = 0
    for r in replacements:
        key = (r["grp"], r["idx"])
        if key not in handled:
            w, h, doff, clen = append_png_to_ldata(r)
            spr_bytes.extend(
                struct.pack(
                    "<HHHHhhHBBIIHH",
                    r["grp"], r["idx"], w, h,
                    int(r.get("ax", 0)), int(r.get("ay", 0)),
                    0, 12, 32, doff, clen, 0, 0,
                )
            )
            added += 1

    new_num_spr = num_spr + added
    # These packed archives use a single 1 KiB palette followed by PNG data.
    # Reclaim superseded poses so iteration does not grow every archive.
    if (num_pal == 1 and struct.unpack_from("<II", pal_bytes, 8) == (0, 1024)
            and all(struct.unpack_from("<BB", spr_bytes, i+14) == (12, 32)
                    and struct.unpack_from("<H", spr_bytes, i+26)[0] == 0
                    and struct.unpack_from("<I", spr_bytes, i+20)[0] > 4
                    for i in range(0, len(spr_bytes), 28))):
        packed = ldata[:1024]
        # Byte-identical PNGs may share a data offset without linking pose IDs.
        # Every sprite still owns its own dimensions, pivot and remap.
        positions = {}
        for i in range(0, len(spr_bytes), 28):
            pos, size = struct.unpack_from("<II", spr_bytes, i+16)
            assert pos >= 1024 and pos + size <= len(ldata)
            chunk = bytes(ldata[pos:pos+size])
            struct.pack_into("<I", spr_bytes, i+16, positions.get(chunk,len(packed)))
            if chunk in positions:
                continue
            positions[chunk] = len(packed)
            packed.extend(chunk)
            packed.extend(bytes(-len(packed) % 4))
        ldata = packed
    new_pal_off = 512
    new_spr_off = new_pal_off + len(pal_bytes)
    new_ldata_off = new_spr_off + len(spr_bytes)
    new_tdata_off = new_ldata_off + len(ldata)
    header = bytearray(raw[:512])
    header[36:68] = struct.pack(
        "<8I",
        new_spr_off, new_num_spr, new_pal_off, num_pal,
        new_ldata_off, len(ldata), new_tdata_off, len(tdata),
    )
    with open(sff_path, "wb") as f:
        f.write(header)
        f.write(pal_bytes)
        f.write(spr_bytes)
        f.write(ldata)
        f.write(tdata)
    print(f"Upserted {len(replacements)} sprites ({len(handled)} replaced, {added} added) in {sff_path} (total={new_num_spr})")


def render_r1_palette_pngs(pre, out_dir, ego=False, ssj2=False, form=0):
    """Render 4-Star Dragon Ball Radial Special Wheel (480x248: Triangle=Top, Circle=Right, Cross=Bottom, Square=Left)."""
    import subprocess
    os.makedirs(out_dir, exist_ok=True)
    is_vegeta = (pre == "vegeta")
    accent = (0.76, 0.46, 1.0) if is_vegeta else (0.98, 0.80, 0.22)
    hl = (0.65, 0.36, 0.94) if is_vegeta else (0.98, 0.82, 0.28)
    # Order matches slots 2101(sq=Left), 2102(tri=Top), 2103(cir=Right), 2104(x=Bottom)
    slots = (
        [
            ("sq",  "left",   "SPIRIT BREAKING", "CANNON",   "500"),
            ("tri", "top",    "BIG BANG ATTACK", "",         "1000"),
            ("cir", "right",  "GALICK GUN",      "",         "500"),
            ("x",   "bottom", "FINAL FLASH / PAIN RUSH", "", "ULT 2000"),
        ]
        if is_vegeta
        else [
            ("sq",  "left",   "MASENKO",         "",         "500"),
            ("tri", "top",    "KAMEHAMEHA",     "",         "1000"),
            ("cir", "right",  "SUPER DRAGON",    "FLIGHT",   "500"),
            ("x",   "bottom", ultimate_forms.GOHAN[form], "",   "ULT 2000"),
        ]
    )
    if ssj2:
        slots = cell_games.WHEEL
    if ego:
        slots[1:] = [("tri","top","HAKAI","","1000"),
                     ("cir","right","DOUBLE GALICK","CANNON","500"),
                     ("x","bottom","DESTRUCTION / +F FLASH","","ULT 2000")]
    swift_slots = ", ".join(f'("{k}", "{pos}", "{l1}", "{l2}", "{cost}")' for k, pos, l1, l2, cost in slots)
    swift_src = f'''
import AppKit
import Foundation

let W = 480
let H = 248
let CX: CGFloat = 240
let CY: CGFloat = 124
let outDir = "{out_dir}"
let pre = "{pre}"
let acc = NSColor(calibratedRed: {accent[0]}, green: {accent[1]}, blue: {accent[2]}, alpha: 1.0)
let hl  = NSColor(calibratedRed: {hl[0]}, green: {hl[1]}, blue: {hl[2]}, alpha: 1.0)
let slots: [(String, String, String, String, String)] = [{swift_slots}]

func makeBitmap() -> NSBitmapImageRep {{
    return NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .calibratedRGB, bytesPerRow: 0, bitsPerPixel: 0
    )!
}}

func drawStar(_ cx: CGFloat, _ cy: CGFloat, _ rOuter: CGFloat, _ rInner: CGFloat) {{
    let p = NSBezierPath()
    for i in 0..<10 {{
        let a = Double(i) * (Double.pi / 5.0) + Double.pi / 2.0
        let r = (i % 2 == 0) ? rOuter : rInner
        let pt = NSPoint(x: cx + CGFloat(cos(a)) * r, y: cy + CGFloat(sin(a)) * r)
        if i == 0 {{ p.move(to: pt) }} else {{ p.line(to: pt) }}
    }}
    p.close()
    NSColor(calibratedRed: 0.84, green: 0.12, blue: 0.08, alpha: 0.96).setFill()
    p.fill()
    NSColor(calibratedRed: 1.0, green: 0.48, blue: 0.20, alpha: 0.65).setStroke()
    p.lineWidth = 0.8
    p.stroke()
}}

func drawDragonBallCenter() {{
    // Outer soft aura glow
    let auraR: CGFloat = 62
    let ag = NSGradient(colorsAndLocations:
        (acc.withAlphaComponent(0.32), 0.0),
        (acc.withAlphaComponent(0.14), 0.65),
        (acc.withAlphaComponent(0.0), 1.0)
    )!
    ag.draw(in: NSBezierPath(ovalIn: NSRect(x: CX - auraR, y: CY - auraR, width: auraR * 2, height: auraR * 2)), relativeCenterPosition: .zero)

    // Orbital wheel ring connecting the 4 diamond nodes
    let ringR: CGFloat = 53
    let ring = NSBezierPath(ovalIn: NSRect(x: CX - ringR, y: CY - ringR, width: ringR * 2, height: ringR * 2))
    ring.lineWidth = 2.5
    acc.withAlphaComponent(0.68).setStroke()
    ring.stroke()

    // Translucent crystal amber 4-Star Dragon Ball
    let R: CGFloat = 44
    let orb = NSBezierPath(ovalIn: NSRect(x: CX - R, y: CY - R, width: R * 2, height: R * 2))
    let bg = NSGradient(colorsAndLocations:
        (NSColor(calibratedRed: 1.0, green: 0.92, blue: 0.42, alpha: 0.94), 0.0),
        (NSColor(calibratedRed: 0.99, green: 0.66, blue: 0.10, alpha: 0.94), 0.56),
        (NSColor(calibratedRed: 0.82, green: 0.34, blue: 0.03, alpha: 0.96), 0.92),
        (NSColor(calibratedRed: 0.55, green: 0.18, blue: 0.02, alpha: 0.98), 1.0)
    )!
    bg.draw(in: orb, relativeCenterPosition: NSPoint(x: -0.22, y: 0.25))

    // Rim bevel
    NSColor(calibratedRed: 1.0, green: 0.88, blue: 0.45, alpha: 0.95).setStroke()
    orb.lineWidth = 2.0
    orb.stroke()

    // 4 Crimson Stars (authentic 4-Star Dragon Ball!)
    drawStar(CX - 14, CY + 12, 8.2, 3.6)
    drawStar(CX + 14, CY + 12, 8.2, 3.6)
    drawStar(CX - 13, CY - 13, 8.2, 3.6)
    drawStar(CX + 13, CY - 13, 8.2, 3.6)

    // Upper-left glass crescent highlight
    let gloss = NSBezierPath(ovalIn: NSRect(x: CX - 29, y: CY + 12, width: 26, height: 15))
    NSColor(calibratedWhite: 1.0, alpha: 0.36).setFill()
    gloss.fill()

    // Crisp "R1" badge pill at top-center of Dragon Ball rim
    let bRect = NSRect(x: CX - 15, y: CY - 9, width: 30, height: 17)
    let bPath = NSBezierPath(roundedRect: bRect, xRadius: 8, yRadius: 8)
    NSColor(calibratedWhite: 0.08, alpha: 0.86).setFill()
    bPath.fill()
    acc.withAlphaComponent(0.92).setStroke()
    bPath.lineWidth = 1.4
    bPath.stroke()
    let f = NSFont.boldSystemFont(ofSize: 10.5)
    let attrs: [NSAttributedString.Key: Any] = [.font: f, .foregroundColor: NSColor.white]
    let str = NSAttributedString(string: "R1", attributes: attrs)
    let sz = str.size()
    str.draw(at: NSPoint(x: CX - sz.width / 2, y: CY - sz.height / 2 + 0.5))
}}

func drawPSIcon(_ kind: String, _ cx: CGFloat, _ cy: CGFloat, _ lit: Bool) {{
    let r: CGFloat = 11.5
    let bg = lit ? NSColor(calibratedWhite: 0.07, alpha: 0.98) : NSColor(calibratedWhite: 0.13, alpha: 0.88)
    bg.setFill()
    NSBezierPath(ovalIn: NSRect(x: cx - r, y: cy - r, width: r * 2, height: r * 2)).fill()
    if lit {{
        acc.withAlphaComponent(0.75).setStroke()
        let ring = NSBezierPath(ovalIn: NSRect(x: cx - r, y: cy - r, width: r * 2, height: r * 2))
        ring.lineWidth = 1.5
        ring.stroke()
    }}
    let p = NSBezierPath()
    p.lineWidth = 2.1
    if kind == "sq" {{
        (lit ? NSColor(calibratedRed: 0.95, green: 0.54, blue: 0.88, alpha: 1) : NSColor(calibratedRed: 0.60, green: 0.40, blue: 0.57, alpha: 0.85)).setStroke()
        p.appendRect(NSRect(x: cx - 5, y: cy - 5, width: 10, height: 10))
    }} else if kind == "tri" {{
        (lit ? NSColor(calibratedRed: 0.28, green: 0.94, blue: 0.72, alpha: 1) : NSColor(calibratedRed: 0.28, green: 0.56, blue: 0.47, alpha: 0.85)).setStroke()
        p.move(to: NSPoint(x: cx, y: cy + 6))
        p.line(to: NSPoint(x: cx - 6, y: cy - 5))
        p.line(to: NSPoint(x: cx + 6, y: cy - 5))
        p.close()
    }} else if kind == "cir" {{
        (lit ? NSColor(calibratedRed: 0.98, green: 0.36, blue: 0.38, alpha: 1) : NSColor(calibratedRed: 0.58, green: 0.30, blue: 0.32, alpha: 0.85)).setStroke()
        p.appendOval(in: NSRect(x: cx - 5.5, y: cy - 5.5, width: 11, height: 11))
    }} else {{
        (lit ? NSColor(calibratedRed: 0.38, green: 0.68, blue: 1.0, alpha: 1) : NSColor(calibratedRed: 0.33, green: 0.45, blue: 0.62, alpha: 0.85)).setStroke()
        p.move(to: NSPoint(x: cx - 5, y: cy - 5)); p.line(to: NSPoint(x: cx + 5, y: cy + 5))
        p.move(to: NSPoint(x: cx + 5, y: cy - 5)); p.line(to: NSPoint(x: cx - 5, y: cy + 5))
    }}
    p.stroke()
}}

func drawNode(_ kind: String, _ pos: String, _ l1: String, _ l2: String, _ cost: String, _ lit: Bool) {{
    let rect: NSRect
    if pos == "top" {{
        rect = NSRect(x: CX - 134, y: CGFloat(H) - 46, width: 268, height: 38)
    }} else if pos == "bottom" {{
        rect = NSRect(x: CX - 150, y: 8, width: 300, height: 38)
    }} else if pos == "left" {{
        rect = NSRect(x: 4, y: CY - 26, width: 178, height: 52)
    }} else {{
        rect = NSRect(x: CGFloat(W) - 182, y: CY - 26, width: 178, height: 52)
    }}

    // Connector spoke from Dragon Ball rim to node
    let spoke = NSBezierPath()
    spoke.lineWidth = lit ? 2.8 : 1.8
    (lit ? acc.withAlphaComponent(0.95) : acc.withAlphaComponent(0.35)).setStroke()
    if pos == "top" {{
        spoke.move(to: NSPoint(x: CX, y: CY + 53)); spoke.line(to: NSPoint(x: CX, y: rect.minY))
    }} else if pos == "bottom" {{
        spoke.move(to: NSPoint(x: CX, y: CY - 53)); spoke.line(to: NSPoint(x: CX, y: rect.maxY))
    }} else if pos == "left" {{
        spoke.move(to: NSPoint(x: CX - 53, y: CY)); spoke.line(to: NSPoint(x: rect.maxX, y: CY))
    }} else {{
        spoke.move(to: NSPoint(x: CX + 53, y: CY)); spoke.line(to: NSPoint(x: rect.minX, y: CY))
    }}
    spoke.stroke()

    let pill = NSBezierPath(roundedRect: rect, xRadius: 11, yRadius: 11)
    if lit {{
        let g = NSGradient(colorsAndLocations:
            (hl.withAlphaComponent(0.46), 0.0),
            (NSColor(calibratedRed: 0.12, green: 0.12, blue: 0.16, alpha: 0.90), 1.0)
        )!
        g.draw(in: pill, angle: 90)
        acc.withAlphaComponent(0.96).setStroke()
        pill.lineWidth = 2.0
        pill.stroke()
    }} else {{
        NSColor(calibratedRed: 0.10, green: 0.10, blue: 0.14, alpha: 0.82).setFill()
        pill.fill()
        NSColor(calibratedWhite: 0.45, alpha: 0.38).setStroke()
        pill.lineWidth = 1.2
        pill.stroke()
    }}

    let txtCol = lit ? NSColor.white : NSColor(calibratedWhite: 0.56, alpha: 0.84)
    let costCol = lit ? acc : NSColor(calibratedWhite: 0.52, alpha: 0.78)
    let fName = NSFont.boldSystemFont(ofSize: (pos == "left" || pos == "right") ? 11.5 : 12.5)
    let fCost = NSFont.boldSystemFont(ofSize: 10.5)

    drawPSIcon(kind, rect.minX + 18, rect.midY, lit)

    if pos == "top" || pos == "bottom" {{
        let nameStr = NSAttributedString(string: l1, attributes: [.font: fName, .foregroundColor: txtCol])
        let costStr = NSAttributedString(string: cost, attributes: [.font: fCost, .foregroundColor: costCol])
        nameStr.draw(at: NSPoint(x: rect.minX + 36, y: rect.midY - nameStr.size().height / 2 + 0.5))
        costStr.draw(at: NSPoint(x: rect.maxX - costStr.size().width - 10, y: rect.midY - costStr.size().height / 2 + 0.5))
    }} else {{
        if l2.isEmpty {{
            let nameStr = NSAttributedString(string: l1, attributes: [.font: fName, .foregroundColor: txtCol])
            let costStr = NSAttributedString(string: cost + " KI", attributes: [.font: fCost, .foregroundColor: costCol])
            nameStr.draw(at: NSPoint(x: rect.minX + 36, y: rect.midY + 1))
            costStr.draw(at: NSPoint(x: rect.minX + 36, y: rect.midY - 15))
        }} else {{
            let s1 = NSAttributedString(string: l1, attributes: [.font: fName, .foregroundColor: txtCol])
            let s2 = NSAttributedString(string: l2 + "  " + cost, attributes: [.font: fCost, .foregroundColor: costCol])
            s1.draw(at: NSPoint(x: rect.minX + 36, y: rect.midY + 2))
            s2.draw(at: NSPoint(x: rect.minX + 36, y: rect.midY - 14))
        }}
    }}
}}

func savePNG(_ rep: NSBitmapImageRep, _ name: String) {{
    let data = rep.representation(using: .png, properties: [:])!
    try! data.write(to: URL(fileURLWithPath: outDir + "/" + name))
}}

// 2100 Base Dragon Ball Radial Wheel (all 4 nodes dim)
let base = makeBitmap()
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: base)
drawDragonBallCenter()
for (kind, pos, l1, l2, cost) in slots {{
    drawNode(kind, pos, l1, l2, cost, false)
}}
NSGraphicsContext.restoreGraphicsState()
savePNG(base, "\\(pre)_pal_base.png")

// 2101..2104 Individual Lit Directional Nodes when Ki threshold met!
for i in 0..<slots.count {{
    let rep = makeBitmap()
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let (kind, pos, l1, l2, cost) = slots[i]
    drawNode(kind, pos, l1, l2, cost, true)
    NSGraphicsContext.restoreGraphicsState()
    savePNG(rep, "\\(pre)_pal_\\(i).png")
}}
'''
    swift_path = os.path.join(out_dir, f"render_{pre}.swift")
    with open(swift_path, "w") as f:
        f.write(swift_src)
    os.makedirs("/tmp/swift_cache", exist_ok=True)
    subprocess.run(["/usr/bin/swift", "-module-cache-path", "/tmp/swift_cache", swift_path], check=True)
    paths = {2100: os.path.join(out_dir, f"{pre}_pal_base.png")}
    for idx in range(4):
        paths[2101 + idx] = os.path.join(out_dir, f"{pre}_pal_{idx}.png")
    return paths


ARCADE_TIMINGS = {
    2350: (1, 1, 1, 1, 2),  # light
    2351: (1, 2, 1, 2, 2),  # heavy
    2352: (1, 2, 1, 2, 2),  # guard
    2353: (2, 2, 2),        # acceleration
    2354: (1, 1, 2, 2, 2, 2),  # wind wake
    2355: (1, 2, 2, 2, 2, 2),  # lift
    2356: (1, 1, 1, 2, 2, 2),  # pressure front
    2357: (1, 1, 2, 1),  # rising fist
    2358: (1, 1, 2, 1),  # kick arc
    2359: (1, 1, 2, 1),  # spike
    2360: (1, 1, 1, 1),  # straight
}


REACTION_POSES = range(22, 38)
ATTACK_POSES = range(38, 100)
CELL_POSES = range(100, 119)
EGO_POSES = range(100, 120)
EGO_BANKS = (400, 1400, 1900)


def bake_attacks(*, gohan_only=False):
    """Add offense to all available banks, keeping original sprites immutable."""
    with tempfile.TemporaryDirectory(prefix="pain-attacks-") as tmp:
        directory = Path(tmp)
        program = directory / "attack"
        subprocess.run(["swiftc", "-O", "-module-cache-path", str(directory / "modules"),
                        os.path.join(ROOT, "tools", "attack_rig.swift"), "-o", str(program)], check=True)
        for slug in ("teen_gohan", "teen_gohan_ssj", "vegeta", "vegeta_ssj"):
            if gohan_only and slug.startswith("vegeta"):
                continue
            archive = Path(IKEMEN) / "chars" / slug / (slug + ".sff")
            raw = archive.read_bytes()
            offset, count, _, _, data = struct.unpack_from("<5I", raw, 36)
            folders = {}
            for n in range(count):
                g, j, _, _, _, _, _, fmt, bits, pos, length, _, flags = struct.unpack_from(
                    "<HHHHhhHBBIIHH", raw, offset + 28*n)
                if g >= 2000 or j not in (0, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 15, 17):
                    continue
                assert (fmt, bits, flags) == (12, 32, 0)
                folder = folders.setdefault(g, directory / slug / f"{slug}_{g}")
                folder.mkdir(parents=True, exist_ok=True)
                (folder / f"{j}.png").write_bytes(raw[data+pos+4:data+pos+length])
            subprocess.run([str(program), str(directory / slug)], check=True)
            replacements = [dict(grp=g, idx=i, path=folder / f"{i}.png", ax=168, ay=310)
                            for g, folder in folders.items() for i in ATTACK_POSES]
            if slug.startswith("vegeta"):
                replacements.extend(dict(grp=g, idx=i, path=folders[g] / f"{i}.png", ax=168, ay=310)
                                    for g in EGO_BANKS for i in EGO_POSES)
            else:
                replacements.extend(dict(grp=g, idx=i, path=folders[g] / f"{i}.png", ax=168, ay=310)
                                    for g in (200,1200,1700) for i in CELL_POSES)
            replace_sff_sprites(archive, replacements)


def bake_portraits():
    """Reserve 9000,0/1 for the original small/large faces. Forms start at 2."""
    with tempfile.TemporaryDirectory(prefix="pain-faces-") as tmp:
        folder = Path(tmp)
        program = folder / "portrait"
        subprocess.run(["swiftc", "-module-cache-path", str(folder / "modules"),
                        os.path.join(ROOT, "tools", "hud_portraits.swift"), "-o", str(program)], check=True)
        for fighter, groups in [("teen_gohan", (100, 200)), ("vegeta", (100, 100, 200, 300, 400))]:
            for slug in (fighter, fighter + "_ssj"):
                archive = Path(IKEMEN) / "chars" / slug / (slug + ".sff")
                raw = archive.read_bytes()
                offset, count, _, _, data = struct.unpack_from("<5I", raw, 36)
                poses = {}
                for n in range(count):
                    g, j, _, _, _, _, _, fmt, bits, pos, length, _, flags = struct.unpack_from(
                        "<HHHHhhHBBIIHH", raw, offset + 28*n)
                    if g in groups and j == 0:
                        assert (fmt, bits, flags) == (12, 32, 0)
                        poses[g] = raw[data+pos+4:data+pos+length]
                replacements = []
                for form, group in enumerate(groups, 1):
                    source = folder / "stance.png"
                    source.write_bytes(poses[group])
                    face = folder / f"face{form}.png"
                    subprocess.run([program, source, face, fighter, str(form), Path(ROOT)/"assets/forms/vegeta-5.png"], check=True)
                    replacements.append(dict(grp=9000, idx=form+1, path=face))
                replace_sff_sprites(archive, replacements)


def bake_form_palettes():
    """Derive every tint from a clean, matching SSJ pose before rigging."""
    with tempfile.TemporaryDirectory(prefix="pain-palettes-") as tmp:
        directory = Path(tmp)
        program = directory / "palette"
        subprocess.run(["swiftc", "-O", "-module-cache-path", str(directory / "modules"),
                        os.path.join(ROOT, "tools", "form_palette.swift"), "-o", str(program)], check=True)
        for slug in ("vegeta", "vegeta_ssj"):
            archive = Path(IKEMEN) / "chars" / slug / (slug + ".sff")
            raw = archive.read_bytes()
            off, count, _, _, data = struct.unpack_from("<5I", raw, 36)
            nodes = {}
            for n in range(count):
                g, j, w, h, x, y, _, fmt, bits, pos, size, _, flags = struct.unpack_from(
                    "<HHHHhhHBBIIHH", raw, off + n*28)
                if j < 22 and g < 2000:
                    assert (fmt, bits, flags) == (12, 32, 0)
                    nodes[g, j] = (w, h, x, y, pos, size)
            folder = directory / slug
            folder.mkdir()
            replacements = []
            for (g, j), (w, h, x, y, _, _) in nodes.items():
                form = g % 500
                # The three base grapple frames share gold geometry. The base
                # Scouter drawings are independent and are never recolored.
                if form == 100 or (form == 0 and j < 19):
                    continue
                sw, sh, _, _, pos, size = nodes[g - form + 100, j]
                assert (w, h) == (sw, sh), (slug, g, j)
                src = folder / f"{g}-{form}-{j}.png"
                src.write_bytes(raw[data+pos+4:data+pos+size])
                replacements.append(dict(grp=g, idx=j, path=src.with_suffix(".cel"), ax=x, ay=y))
            subprocess.run([str(program), str(folder), str(Path(ROOT)/"assets/forms/vegeta-5.png")], check=True)
            replace_sff_sprites(archive, replacements)



def bake_reactions():
    """Use each existing form and damage tier as a texture for the same joint keys."""
    bake_form_palettes()
    with tempfile.TemporaryDirectory(prefix="pain-rig-") as tmp:
        directory = Path(tmp)
        rig = directory / "rig"
        subprocess.run(["swiftc", "-O", "-module-cache-path", str(directory / "modules"),
                        os.path.join(ROOT, "tools", "reaction_rig.swift"), "-o", str(rig)], check=True)
        banks = {}
        for slug in ("teen_gohan", "vegeta", "teen_gohan_ssj", "vegeta_ssj"):
            archive = Path(IKEMEN) / "chars" / slug / (slug + ".sff")
            raw = archive.read_bytes()
            off, count, _, _, data = struct.unpack_from("<5I", raw, 36)
            banks[archive] = []
            for n in range(count):
                g, j, w, h, x, y, _, fmt, bits, pos, size, _, flags = struct.unpack_from(
                    "<HHHHhhHBBIIHH", raw, off + n*28)
                if j != 9 or g >= 2000:
                    continue
                assert (fmt, bits, flags) == (12, 32, 0)
                stem = f"{slug}_{g}"
                (directory / (stem + ".png")).write_bytes(raw[data+pos+4:data+pos+size])
                banks[archive].append((g, stem, x))
        subprocess.run([str(rig), tmp], check=True)
        for archive, sources in banks.items():
            sprites = []
            for group, stem, x in sources:
                for index in REACTION_POSES:
                    frame, = directory.glob(f"{stem}-{index}-*.png")
                    axis = int(frame.stem.split("-")[-1])
                    sprites.append(dict(grp=group, idx=index, path=frame, ax=x+84, ay=axis))
            replace_sff_sprites(archive, sprites)


def bake_arcade_fx():
    """Install just the combat effects and moving stage layers in existing banks."""
    with tempfile.TemporaryDirectory(prefix="pain-fx-") as directory:
        subprocess.run(["/usr/bin/swift", "-module-cache-path", os.path.join(directory, "modules"),
                        os.path.join(ROOT, "tools", "arcade_fx.swift"), directory], check=True)
        sprites = []
        for group, ticks in ARCADE_TIMINGS.items():
            for index in range(len(ticks)):
                path = os.path.join(directory, f"{group}-{index}.png")
                w, h = png_size(path)
                sprites.append(dict(grp=group, idx=index, path=path, ax=w // 2, ay=h // 2))
        for slug in ("teen_gohan", "teen_gohan_ssj", "vegeta", "vegeta_ssj"):
            replace_sff_sprites(os.path.join(IKEMEN, "chars", slug, slug + ".sff"), sprites)
        dust = dict(grp=1, idx=0, path=os.path.join(directory, "motes.png"))
        for stage in ("rocky_wasteland", "sunset_overpass"):
            replace_sff_sprites(os.path.join(IKEMEN, "stages", stage + ".sff"), [dust])


def build_stages():
    stages = [
        ("rocky_wasteland", "Rocky Wasteland", os.path.join(SLICES, "wasteland_stage.png")),
        ("sunset_overpass", "Sunset Overpass", os.path.join(SLICES, "harbor_stage.png")),
    ]
    for slug, display, img_path in stages:
        w, h = png_size(img_path)
        sff_path = os.path.join(IKEMEN, "stages", f"{slug}.sff")
        # Axis: centered horizontally, anchored near bottom horizon so zoffset=620 lands cleanly on the flat plateau
        write_sff_v2(
            sff_path,
            [
                {"grp": 0, "idx": 0, "path": img_path, "ax": w // 2, "ay": int(h * 0.78)},
            ],
        )
        def_content = f"""; DBZ Pain Stage - {display}
[Info]
name = "{display}"
displayname = "{display}"
versiondate = 12,19,2026
mugenversion = 1.1
author = "DBZ Pain"

[Camera]
startx = 0
starty = 0
boundleft = -400
boundright = 400
boundhigh = -360
boundlow = 0
verticalfollow = .94
floortension = 78
tension = 180
overdrawhigh = 120
overdrawlow = 120
cuthigh = 0
cutlow = 0
zoomin = 1.0
zoomout = 0.78

[PlayerInfo]
p1startx = -260
p1starty = 0
p1facing = 1
p2startx = 260
p2starty = 0
p2facing = -1
p3startx = -380
p3starty = 0
p3facing = 1
p4startx = 380
p4starty = 0
p4facing = -1
leftbound  = -4000
rightbound =  4000

[Bound]
screenleft = 60
screenright = 60

[StageInfo]
zoffset = 620
autoturn = 1
resetBG = 1
localcoord = 1280, 720
xscale = 1
yscale = 1

[Shadow]
intensity = 110
color = 12, 8, 14
yscale = .32
fade.range = 0,0

[Reflection]
intensity = 0

[Music]
bgmusic =
bgvolume = 100

[BGdef]
spr = {slug}.sff
debugbg = 0

[BG Canyon Backdrop]
type = parallax
spriteno = 0, 0
start = 0, 620
; Keep both ends of the projected floor inside the backdrop at full pan.
delta = 0.65, 0.85
xscale = 1, 1.16
yscalestart = 100
mask = 0

[BG Distant Dust]
type = normal
spriteno = 1, 0
start = 0, 0
delta = 0.48, 0.60
velocity = -0.36, -0.12
tile = 1, 1
mask = 1
trans = addalpha
alpha = 64, 256

[BG Near Dust]
type = normal
spriteno = 1, 0
start = 370, 160
delta = 1.22, 1.08
velocity = -1.15, -0.34
tile = 1, 1
mask = 1
trans = addalpha
alpha = 105, 256
"""
        def_path = os.path.join(IKEMEN, "stages", f"{slug}.def")
        with open(def_path, "w") as f:
            f.write(finishers.stage(def_content))
        print(f"Wrote Stage DEF {def_path}")



# Per-shot geometry in local pixels. The first frame starts inside the head.
# The tail stays on the release point while the palms are extended, then
# catches up to the projectile. These are visual frames, never extra HitDefs.
def energy_actions(lines):
    # Palette offsets in group 2800..2802. A one-tick Explod is recreated
    # as the clash moves, so use its state clock to choose a distinct cel.
    for palette in range(6):
        for i in range(8):
            key = palette*10+i
            lines.append(f"\n[Begin Action {2800+key}]\n2800,{key}, 0,0, 1")
            lines.append(f"\n[Begin Action {2900+key}]\n2802,{key}, 0,0, 1")
    for i in range(8):
        lines.append(f"\n[Begin Action {2860+i}]\n2803,{i}, 0,0, 1")


def beam_trails(lines, vegeta):
    def trail(action, palette, width, thickness, vx, vy, lead, hold, arc=0):
        lines.append(f"\n[Begin Action {action}]")
        # The AIR rotation convention is counterclockwise, with stage Y down.
        angle = -math.degrees(math.atan2(vy, vx))
        caps = [f"\n[Begin Action {action+10}]"]
        for tick in range(1, hold + 15):
            index = palette*10 + ((tick-1)//2)%8
            sprite, cap = f"2800,{index}", f"2802,{index}"
            fade = max(0, (tick - hold) / 15)
            front = tick + lead / vx
            back = front * fade
            length = (front - back) * math.hypot(vx, vy)
            height = thickness * (1 - fade**2) * (1 + .032 * math.sin(tick * 1.8))
            offset = arc * math.sin(math.pi * min(1,tick/hold))
            lines.append(f"{sprite}, {round(back*vx)},{round(back*vy+offset)}, 1, , ,"
                         f"{length / width:.5f},{height:.4f},{angle:.4f}")

            # Let the glowing base shrink onto the head at the end of release.
            radius = height * (.79 if width == 960 else .56)
            caps.append(f"{cap}, {round(back*vx)},{round(back*vy)}, 1, , ,"
                        f"{radius*.72:.4f},{radius:.4f},{angle:.4f}")
        lines.extend(caps)

    if vegeta:
        trail(2600, 2, 640, .86, 35, 0, 12, 19)
        trail(2601, 2, 640, .79, 33, 16, 0, 10)
        trail(2602, 2, 640, .79, 33, 4, 0, 10)
        for start, arc in ((2620,-30),(2640,30)):
            trail(start, 2, 640, .53, 35, 0, 12, 19, arc)
            trail(start+1, 2, 640, .49, 33, 16, 0, 10, arc)
            trail(start+2, 2, 640, .49, 33, 4, 0, 10, arc)
        trail(2606, 4, 960, 1.29, 42, 0, 24, 36)
    else:
        trail(2600, 0, 640, .82, 37, 0, 16, 21)
        trail(2601, 0, 640, .76, 33, 14, 0, 10)
        trail(2602, 0, 640, .76, 33, 4, 0, 10)
        trail(2603, 1, 640, 1.02, 37, 0, 12, 28)
        trail(2604, 1, 640, .96, 36, 12, 0, 23)
        trail(2605, 1, 640, .96, 36, 0, 0, 23)
        trail(2606, 3, 960, 1.20, 40, 0, 20, 34)
        trail(2607, 0, 640, 1.67, 40, 0, 20, 34)
        trail(2608, 1, 640, 1.54, 40, 0, 20, 34)


# Facing-relative directions. Down keeps the existing 410 -> 605 launcher.
HEAVY_STATES = {"DF": 213, "DB": 214, "UF": 217, "UB": 219, "F": 211, "B": 212, "U": 216}


class Heavy(NamedTuple):
    name: str
    load: list
    contact: list
    release: list
    box: str
    step: tuple  # first velocity, second velocity (local X), release drift
    damage: int
    guard: str
    push: str
    arc: int
    height: int


def directional_heavies(vegeta):
    # These are grounded command normals. Small hops are keyed into the pose
    # track, so committing to a hop never restores an air dash or flight.
    if vegeta:
        return {
            "F": Heavy("Driving side kick", [(73,3),(49,3)], [(61,2),(62,4)],
                       [(61,2),(63,3),(44,4),(85,5),(0,5)], "15, -267, 249, -135",
                       (23,16,3), 74, "MA", "-14", 2358, -206),
            "B": Heavy("Pullback check", [(78,3),(38,2)], [(94,2),(64,3)],
                       [(41,3),(82,3),(85,3),(0,6)], "15, -310, 219, -171",
                       (-15,7,-3), 56, "MA", "-6", 2360, -255),
            "DF": Heavy("Low driving punch", [(73,3),(74,4)], [(65,2),(93,4)],
                        [(66,2),(67,4),(44,4),(85,3),(0,5)], "18, -205, 225, -70",
                        (14,21,4), 65, "L", "-5", 2360, -149),
            "DB": Heavy("Boot sweep", [(77,4),(44,4)], [(63,1),(88,2),(89,3)],
                        [(88,3),(63,3),(44,5),(85,3),(0,6)], "10, -157, 215, -32",
                        (-8,4,-2), 71, "L", "-9, -6", 2358, -90),
            "U": Heavy("Vertical heel", [(44,3),(62,3)], [(90,2),(91,4)],
                       [(90,2),(62,3),(63,3),(44,4),(0,6)], "12, -396, 189, -183",
                       (4,1,0), 72, "HA", "-7, -15", 2357, -314),
            "UF": Heavy("Leaping overhand", [(73,3),(49,3,0,-23),(57,5,0,-50)],
                        [(98,3,0,-33),(93,3)], [(67,3),(73,4),(44,5),(85,4),(0,5)],
                        "5, -297, 222, -104", (12,18,4), 83, "HA", "-12, -5", 2359, -211),
            "UB": Heavy("Retreating uppercut", [(78,2),(44,3)], [(95,2),(96,3,0,-27)],
                        [(47,2,0,-20),(80,3,0,-8),(77,4),(82,4),(0,4)], "0, -402, 170, -153",
                        (-6,4,-11), 60, "MA", "-10, -11", 2357, -290),
        }
    return {
        "F": Heavy("Step-through straight", [(38,3),(74,4)], [(64,2),(92,3)],
                   [(66,2),(41,3),(67,3),(85,4),(0,5)], "15, -287, 234, -156",
                   (11,22,6), 69, "MA", "-6", 2360, -218),
        "B": Heavy("Slip and return", [(77,4),(38,3)], [(95,2),(71,2),(45,2)],
                   [(44,4),(78,4),(85,3),(0,5)], "5, -314, 183, -148",
                   (-14,19,-4), 65, "MA", "-8", 2357, -250),
        "DF": Heavy("Shin kick", [(73,2),(44,4)], [(88,2),(89,3)],
                    [(88,2),(63,3),(77,3),(85,3),(0,5)], "10, -158, 213, -32",
                    (10,14,3), 58, "L", "-6", 2358, -103),
        "DB": Heavy("Duck and dig", [(77,3),(44,2)], [(65,2),(93,3)],
                    [(41,3),(44,4),(77,3),(0,5)], "12, -214, 221, -79",
                    (-10,8,-2), 61, "MA", "-4", 2360, -157),
        "U": Heavy("Rising intercept", [(73,2),(44,3)], [(71,1),(46,2,0,-23),(47,3,0,-48)],
                   [(96,3,0,-37),(49,3,0,-13),(44,4),(85,3),(0,6)], "3, -438, 161, -167",
                   (4,6,1), 67, "MA", "-5, -18", 2357, -321),
        "UF": Heavy("Flying knee", [(73,3),(75,3,0,-15),(49,3,0,-41)],
                    [(68,2,0,-63),(97,4,0,-53)], [(49,2,0,-32),(87,3,0,-9),(73,4),(85,4),(0,5)],
                    "0, -311, 173, -131", (10,20,6), 76, "HA", "-9, -9", 2359, -208),
        "UB": Heavy("Fadeaway heel", [(80,3,0,-13),(49,3,0,-32)], [(99,3,0,-36),(55,3,0,-19)],
                    [(54,2,0,-9),(63,3),(77,4),(78,3),(0,5)], "5, -356, 228, -148",
                    (-5,-3,-14), 62, "HA", "-13", 2358, -260),
    }


def heavy_commands():
    # No $ wildcard or long direction buffer. A released diagonal must not
    # steal neutral Triangle, and Down must remain distinct from both lows.
    definitions, routes = [], []
    for direction, number in HEAVY_STATES.items():
        definitions.append(f"""
[Command]
name = "heavy_{direction}"
command = /{direction}
time = 1
buffer.time = 1
""")
        routes.append(f"""
[State -1, Heavy {direction}]
type = ChangeState
value = {number}
triggerall = command != "hold_z" && command = "y" && command = "heavy_{direction}"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact
""")
    return "".join(definitions), "".join(routes)


def heavy_states(vegeta):
    states = []
    for direction, h in directional_heavies(vegeta).items():
        n = HEAVY_STATES[direction]
        crouch = direction in ("DF", "DB")
        kind = "C" if crouch else "S"
        active = 1 + len(h.load)
        impact = sum(t for _, t, *_ in h.load)
        end = impact + sum(t for _, t, *_ in h.contact)
        fall = int("," in h.push)
        states.append(f"""
[Statedef {n}]
; {direction} - {h.name}
type = {kind}
movetype = A
physics = N
juggle = 3
velset = 0, 0
ctrl = 0
anim = {n} + var(41)
poweradd = 52

[State {n}, Shift weight and drive until contact]
type = VelSet
trigger1 = time < {impact}
x = ifelse(time < {h.load[0][1]}, {h.step[0]}, {h.step[1]})

[State {n}, Settle]
type = VelSet
trigger1 = time = {impact}
x = {h.step[2]}

[State {n}, Plant]
type = VelSet
trigger1 = time = {end}
x = 0

[State {n}, Swing]
type = PlaySnd
trigger1 = time = {impact-2}
value = 0, 2

[State {n}, Strike arc]
type = Explod
trigger1 = time = {impact-1}
anim = {h.arc}
id = {h.arc}
postype = p1
pos = 99, {h.height}
bindtime = 2
sprpriority = -1
removetime = -2
removeongethit = 1
ownpal = 1

[State {n}, Strike]
type = HitDef
trigger1 = animelem = {active}
attr = {kind}, NA
damage = {h.damage}, 4
animtype = Heavy
guardflag = {h.guard}
hitflag = MAF
pausetime = {9 if h.damage >= 70 else 7}, 10
guard.pausetime = 4, 4
guard.hittime = 10
guard.ctrltime = 10
guard.velocity = -13
sparkno = S2351
guard.sparkno = S2352
sparkxy = -10, {h.height}
hitsound = 5, 2
guardsound = 6, 0
ground.type = {"Low" if crouch else "High"}
ground.slidetime = 18
ground.hittime = 16
ground.velocity = {h.push}
air.velocity = {h.push if fall else "-8, -10"}
fall = {fall}
fall.recover = 0

[State {n}, Contact]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 9
ampl = -7
freq = 105
ignorehitpause = 1

[State {n}, Recover]
type = ChangeState
trigger1 = animtime = 0
trigger2 = movehit && time >= {end+10}
value = 0
ctrl = 1
""")
    return "".join(states)


def build_air(is_ssj=False, form_banks=None, is_vegeta=False):
    """Build complete MUGEN/IKEMEN GO .air mapping all standard + attack + hit states across Base + all Canon Transformation banks!"""
    if form_banks is None:
        form_banks = [(0, 100 if is_ssj else 0)]

    def hurt_std():
        return "Clsn2Default: 1\n Clsn2[0] = -60, -340, 60, 0"

    def hurt_crouch():
        return "Clsn2Default: 1\n Clsn2[0] = -64, -245, 64, 0"

    def hurt_air():
        return "Clsn2Default: 1\n Clsn2[0] = -60, -300, 60, -20"

    lines = ["; DBZ Pain Animation Table (1280x720 localcoord — Multi-Form Canon Transformation Banks)"]

    def emit_pose_bank(off, g):
        ego = is_vegeta and g == 400
        mastered = not is_vegeta and g == 100
        awakened = not is_vegeta and g == 200
        # Limit pose substitutions to this form. Keep anticipation, active
        # windows and recovery lengths independent of sprite selection.
        movement = {
            5: [(115,4),(100,4)], 12: [(109,4)],
            20: [(110,3),(111,4),(112,3),(113,4),(109,3)],
            21: [(115,3),(113,4),(114,3),(111,4),(100,4)],
            40: [(110,1),(73,3)], 47: [(73,2),(110,1),(109,2)],
            100: [(110,1),(116,1)], 101: [(77,2),(110,2),(109,2),(100,-1)],
            105: [(115,1),(79,3),(80,3),(118,-1)], 106: [(77,2),(115,2),(100,-1)],
            102: [(118,1),(116,2),(117,3),(75,3),(118,-1)],
            107: [(119,1),(79,3),(80,3),(118,-1)],
            754: [(106,3),(118,5),(119,5)],
            755: [(118,7),(119,6),(118,7),(119,6)],
            756: [(116,2),(117,4),(75,4),(117,4)],
            757: [(119,3),(80,5),(118,4)],
            768: [(115,1),(79,2),(117,2),(76,3),(73,3),(110,4),(100,6)],
            195: [(106,4),(107,8),(108,7),(109,5),(110,6),(100,4)],
            3500: [(77,4),(82,6),(18,4),(14,9),(107,4),(108,4),(109,4),(100,3)],
            3066: [(38,3),(39,1),(40,2),(41,2),(44,2),(43,2),(42,2),(67,2),(116,2)]
        } if ego else {}
        if mastered:
            movement = {
                0: [(0,8),(72,4),(1,8),(0,6),(85,4),(1,6)],
                20: [(72,2),(83,4),(0,3),(84,4),(1,4)],
                21: [(85,3),(84,4),(0,3),(83,4),(1,4)],
                100: [(0,1),(72,1)], 101: [(78,2),(72,2),(1,2),(0,-1)],
                105: [(82,1),(79,3),(80,3),(86,-1)],
                755: [(49,6),(86,7),(10,6),(86,7)],
                605: [(46,1),(49,1),(48,2),(51,2),(49,-1)],
                1116: [(44,3),(45,6),(46,6),(47,6),(49,8),(10,-1)],
                3060: [(82,14),(16,24),(17,4,6,0),(17,8),(16,3),(17,19),(67,7),(85,6),(0,3)],
            }
        if awakened:
            # Keep the first three elements in Masenko, the launcher and
            # the ultimate aligned with each move's existing release event.
            movement = {
                0: [(100,24),(101,8),(102,10),(103,9),(100,15),(109,7)],
                5: [(115,4),(100,4)], 12: [(114,2),(100,2)],
                20: [(104,3),(107,5),(109,2),(108,5),(100,2)],
                21: [(106,3),(108,5),(100,3),(107,4),(115,3)],
                40: [(104,1),(73,3)], 47: [(73,2),(114,2),(104,1)],
                100: [(104,1),(105,1)], 101: [(114,2),(105,2),(104,2),(100,-1)],
                102: [(110,1),(112,2),(113,3),(75,3),(111,-1)],
                105: [(106,1),(79,3),(80,3),(110,-1)],
                106: [(114,2),(104,2),(100,-1)],
                180: [(114,5),(109,7),(100,-1)], 181: [(115,6),(100,-1)],
                190: [(106,8),(109,10),(100,18)], 195: [(106,9),(115,9),(100,16)],
                605: [(47,1),(112,1),(113,2),(48,2),(110,-1)],
                754: [(104,3),(110,5),(111,5)], 755: [(110,13),(111,13)],
                756: [(112,2),(113,4),(75,3),(112,3)], 757: [(106,3),(80,5),(111,4)],
                765: [(106,3),(82,4),(104,5)], 766: [(106,1),(105,1),(112,2),(104,3)],
                768: [(106,1),(115,2),(113,2),(112,3),(114,3),(104,4),(100,6)],
                800: [(105,4),(118,7),(118,14),(104,10)],
                810: [(118,8),(68,12),(116,14),(100,6)],
                1015: [(15,12),(118,3,5,0),(118,18),(104,4),(100,3)],
                1019: [(15,8),(118,3,5,0),(118,9),(110,4)],
                1116: [(105,3),(45,6),(46,6),(47,6),(111,8),(110,-1)],
                3050: [(106,9),(44,5),(118,4),(118,24),(104,5),(100,5)],
                3060: [(100,14),(117,24),(116,4,5,0),(117,6),(116,24),(117,4),(114,5),(104,4),(100,3)],
                3100: [(116,6),(117,6)], 3101: [(116,2),(117,2),(116,2,1,-2)],
                3500: [(82,4),(44,6),(3,4),(14,3,0,-4),(14,7),(114,4),(104,5),(100,5)],
            }

        def act(num, frames, clsn2=None, loop=False, clsn1_on=None):
            frames = movement.get(num,frames)
            lines.append(f"\n[Begin Action {off + num}]")
            if clsn2:
                lines.append(clsn2)
            if loop:
                lines.append("Loopstart")
            for i, (idx, ticks, *extra) in enumerate(frames):
                if clsn1_on and i in clsn1_on:
                    box = clsn1_on[i]
                    lines.append("Clsn1: 1")
                    lines.append(f" Clsn1[0] = {box}")
                ox, oy = (extra[0], extra[1]) if len(extra) >= 2 else (0, 0)
                if awakened and num < 5000 and idx in (0,1):
                    idx = 100 if idx == 0 else 109
                if ego and num < 5000 and idx in (0,1):
                    idx = 100 if idx == 0 else 109
                lines.append(f"{g},{idx}, {ox},{oy}, {ticks}")

        # Core movement & idle (subtle 1-2px Saiyan Ki kinetic flutter on Stand & Charge!)
        if ego:
            act(0, [(100,7),(101,5),(102,5),(103,7),(104,5),(105,5)], hurt_std(), loop=True)
            # An interruptible visual beat, never a new action lock.
            act(3, [(106,2),(107,3),(108,3),(109,3),(110,5),(105,3)], hurt_std())
        else:
            act(0, [(0, 9, 0, 0), (1, 9, 0, -2), (0, 9, 0, -1), (1, 9, 0, 0)], hurt_std(), loop=True)
        act(5, [(1, 4), (0, 4)], hurt_std())                          # Stand Turn
        act(6, [(3, 6)], hurt_crouch())                               # Crouch Turn
        act(10, [(3, 4)], hurt_crouch())                              # Stand -> Crouch
        act(11, [(3, 10)], hurt_crouch(), loop=True)                  # Crouching
        act(12, [(1, 4)], hurt_std())                                 # Crouch -> Stand
        act(20, [(72,3),(83,4),(1,3),(84,4),(2,3)], hurt_std(), loop=True)
        act(21, [(85,3),(84,4),(1,3),(83,4),(0,4)], hurt_std(), loop=True)
        act(40, [(72,1),(73,3)], hurt_crouch())
        act(41, [(49,4),(86,5),(10,-1)], hurt_air())
        act(42, [(48,4),(49,5),(86,-1)], hurt_air())
        act(43, [(79,4),(80,5),(86,-1)], hurt_air())
        act(44, [(86,3),(87,-1)], hurt_air())
        act(45, [(49,3),(87,-1)], hurt_air())
        act(46, [(80,3),(79,-1)], hurt_air())
        act(47, [(73,2),(3,1),(72,2)], hurt_crouch())
        # Only the stride repeats. Do not snap back into the launch squat.
        act(100, [(72,1),(73,1)], hurt_std())
        lines.append("Loopstart")
        stride = [(74,3),(75,2),(74,2),(76,2)] if is_vegeta else [(74,2),(75,4),(76,2)]
        if ego:
            stride = [(117,3),(75,2),(117,2),(116,2)]
        elif awakened:
            stride = [(113,3),(75,2),(112,3)]
        elif mastered:
            stride = [(75,3),(74,2),(76,3)]
        for index, duration in stride:
            lines.append(f"{g},{index}, 0,{-6 if index == 76 else 0}, {duration}")
        act(101, [(77,2),(78,2),(85,2),(0,-1)], hurt_std())
        act(105, [(78,1),(79,3),(80,3),(81,-1)], hurt_air())
        act(106, [(77,2),(85,2),(0,-1)], hurt_crouch())

        # Guard entry, pressure and release keep their six-tick duration.
        for a, keys, hurt in [
            (120, [82,8,8], hurt_std), (121,[73,3,3],hurt_crouch), (122,[81,79,81],hurt_air),
            (130, [8,82,8], hurt_std), (131,[3,3,3],hurt_crouch), (132,[81,79,81],hurt_air),
            (140, [82,72,0], hurt_std), (141,[3,77,3],hurt_crouch), (142,[81,86,87],hurt_air),
            (150, [78,8,82], hurt_std), (151,[77,3,73],hurt_crouch), (152,[79,81,86],hurt_air),
        ]:
            act(a, [(index,2) for index in keys], hurt())

        # Lose / Win / Intro / Taunt
        act(170, [(26, 4), (35, 4), (25, 4), (3, -1)])
        act(180, [(14, 16), (1, -1)])
        act(181, [(14, 18), (0, -1)])
        act(190, [(14, 24), (0, 12)])
        act(195, [(14, 26), (0, 8)], hurt_std())

        # The first contact element still starts on the original HitDef tick.
        # Splitting its hold across several keys must preserve every active box.
        def strike(number, load, contact, release, box, hurt=hurt_std):
            if ego:
                # Show the low hand before a rising jab, and keep the
                # shoulder committed after a missed heavy.
                load = {
                    200: [(110,2),(109,1)], 205: [(67,2)], 208: [(115,1),(38,2)],
                    210: [(115,2),(38,3)], 218: [(110,3),(44,1),(48,3)],
                    225: [(116,2),(67,1)], 230: [(109,1),(44,3)],
                    240: [(115,3),(44,3)], 600: [(118,1),(50,2)],
                }.get(number,load)
                release = {
                    200: [(41,3),(110,2),(100,3)], 205: [(67,3),(109,2),(100,3)],
                    210: [(67,5),(110,5),(109,4),(100,4)],
                    230: [(68,2),(109,3)], 240: [(68,3),(109,5)]
                }.get(number,release)
            if mastered:
                load = {200:[(72,3)],205:[(38,2)],210:[(85,2),(38,3)],
                        230:[(72,4)],410:[(73,4)],600:[(49,3)]}.get(number,load)
                release = {200:[(41,3),(72,2),(0,3)],205:[(41,3),(72,2),(1,3)],
                           410:[(47,3),(49,3),(73,3),(1,3)]}.get(number,release)
            if awakened:
                # Keep whiff recovery. The two close punches reach contact
                # one tick earlier and return to a low hand on release.
                load = {200:[(104,2)],205:[(105,1)],208:[(104,2),(105,1)],
                        210:[(100,2),(105,3)],215:[(104,3)],218:[(106,3),(105,1),(48,3)],
                        225:[(112,2),(105,1)],230:[(105,4)],240:[(104,6)],
                        410:[(105,4)],600:[(110,3)],601:[(112,3)],630:[(111,4)]}.get(number,load)
                contact = {200:[(40,3),(39,2)],205:[(43,3),(42,2)],
                           210:[(65,3),(39,2),(40,2)],410:[(45,1),(46,3)],
                           230:[(62,2),(61,2),(63,2)]}.get(number,contact)
                release = {200:[(41,3),(104,3),(100,3)],205:[(41,2),(105,3),(100,4)],
                           210:[(41,4),(114,5),(109,4),(100,5)],230:[(114,2),(100,3)],
                           410:[(47,2),(49,4),(114,3),(100,3)],
                           600:[(70,2),(110,4)],601:[(70,2),(111,4)]}.get(number,release)
            active = {i:box for i in range(len(load),len(load)+len(contact))}
            act(number, load + contact + release, hurt(), clsn1_on=active)

        v = is_vegeta
        jab = "20, -290, 210, -170"
        cross = "20, -295, 235, -155"
        heavy = "25, -295, 245, -155"
        kick = "20, -260, 225, -120"
        lift = "10, -340, 196, -105"
        strike(200, [(38,3)], [(39,2),(40,3)], [(41,3),(67,2),(0,3)], jab)
        strike(205, [(67,2)], [(42,2),(43,3)], [(41,2),(38,2),(0,4)], cross)
        if v:
            strike(210, [(77,2),(38,3)], [(64,3),(6,2),(66,2)], [(67,4),(78,5),(85,4),(0,5)], heavy)
            strike(215, [(44,4)], [(61,2),(62,2)], [(63,2),(68,3),(67,2),(0,7)],
                   "20, -295, 210, -135")
            strike(410, [(44,5)], [(71,2),(45,2),(46,2)], [(49,4),(3,3),(1,3)], lift)
        else:
            strike(210, [(77,2),(44,3)], [(65,2),(40,2),(39,3)], [(41,4),(77,5),(85,4),(0,5)], heavy)
            strike(215, [(15,3)], [(66,3),(43,3)], [(67,3),(38,2),(0,5)],
                   "20, -295, 210, -135")
            strike(410, [(44,4)], [(45,2),(46,2)], [(47,2),(49,4),(3,3),(1,3)], lift)
        strike(229, [(63,3)], [(62 if v else 61,2),(61 if v else 62,3),(63,2)],
               [(77,3),(85,3),(1,3)], "20, -292, 244, -128")
        strike(230, [(44,4)], [(61,2),(62,2),(63,2)], [(3,2),(1,3)], kick)
        strike(240, [(38,6)], [(62,3),(61,3),(63,2)], [(44,3),(1,5)], "20, -290, 250, -135")
        strike(225, [(48,2),(67,1)], [(66,2),(42,2)], [(41,2),(38,2),(1,5)], "10, -290, 210, -110")
        strike(218, [(44,4),(48,3)], [(66,3),(43,3),(42,3)], [(41,3),(67,3),(0,6)], "15, -310, 275, -125")
        act(400, [(3, 3), (5, 5), (3, 4)], hurt_crouch(), clsn1_on={1: "20, -210, 200, -100"})
        act(430, [(3, 4), (7, 6), (3, 5)], hurt_crouch(), clsn1_on={1: "20, -160, 215, -10"})
        act(440, [(3, 6), (7, 8), (3, 8)], hurt_crouch(), clsn1_on={1: "20, -160, 240, -10"})

        # Delayed recatches use the other shoulder and change the kick angle.
        for number in (600, 601):
            hand = 53 if number == 601 else 51
            strike(number, [(50 if number == 600 else 68,3)], [(hand,3),(52,3)],
                   [(70,2),(49,4)], "20, -250, 210, -110", hurt_air)
        for number in (630,631):
            foot = 69 if number == 631 else 54
            strike(number, [(68,4)], [(foot,3),(55,2),(56,2)], [(68,3),(49,3)],
                   "20, -240, 225, -80", hurt_air)
        strike(610, [(69 if v else 57,5)], [(58,2),(59,2)], [(59,3),(60,3),(49,2)],
               "10, -240, 220, -50", hurt_air)
        strike(640, [(49,5)], [(54,3),(55,3),(56,3)], [(68,4),(49,4)],
               "20, -250, 240, -70", hurt_air)

        # Throw / DBZ Grapple (800 unmistakable hands-reaching-out grab [19] + punishable whiff -> 810 Xenoverse character finish [19->20->21] -> 820 victim!)
        act(800, [(4, 4), (19, 7), (19, 14), (4, 10)], hurt_std(), clsn1_on={1: "-10, -295, 138, -20"})
        act(810, [(19, 8), (20, 12), (21, 14), (0, 6)])
        act(820, [(22, 4), (35, 6), (25, 5), (24, 7), (27, 4), (28, 4), (30, 4)])

        # Specials (1000-1210)
        for a in [1000, 1010, 1020, 1025, 1027]:
            if a == 1000 and is_vegeta:
                strike(a, [(38,4),(48,5)], [(68,4),(49,4)], [(67,6),(0,5)], "20, -295, 255, -140")
                continue
            act(a, [(4, 4), (11, 5), (6, 8), (5, 6), (0, 5)], hurt_std(), clsn1_on={2: "20, -295, 255, -140"})
        for a in [1050, 1051, 1052, 1055, 1056, 1060, 1061, 1070, 1071]:
            act(a, [(3, 4), (12, 8), (10, 7), (7, 7), (1, 6)], hurt_std(), clsn1_on={1: "15, -340, 210, -120", 3: "20, -280, 245, -120"})
        for a in [1100, 1110, 1120]:
            act(a, [(4, 5), (13, 10), (13, 8), (0, 6)], hurt_std(), clsn1_on={1: "30, -270, 260, -140"})
        for a in [1200, 1210]:
            act(a, [(15, 7), (15, 9), (6, 6), (0, 6)], hurt_std(), clsn1_on={1: "20, -300, 245, -90"})

        # Supers & Transformation Pose (3000, 3050, 3500)
        act(3000, [(14, 10), (11, 4), (5, 4), (6, 5), (7, 6), (12, 7), (15, 10), (0, 8)], hurt_std(),
            clsn1_on={2: "20,-290,230,-140", 3: "20,-295,250,-140", 4: "20,-285,255,-120", 5: "15,-340,220,-120", 6: "20,-300,255,-90"})
        act(3050, [(14, 12), (4, 6), (13, 18), (13, 12), (0, 8)], hurt_std())
        # Frame 14 is the form switch. Both forms enter element four on that tick.
        if is_vegeta:
            act(3500, [(77,4),(82,6),(18,4), (14,9),(14,4,0,-2),(82,4),(85,4),(0,3)])
        else:
            act(3500, [(82,4),(44,6),(3,4), (14,3,0,-4),(14,7),(44,4),(38,5),(0,5)])

        # Custom DBZ Pain Poses
        act(730, [(14, 4, 0, 0), (14, 4, 0, -3), (14, 4, 1, -1), (14, 4, -1, -2)], hurt_std(), loop=True)
        act(740, [(73,1),(75,2),(79,1),(76,2),(82,2),(72,4)], hurt_std())
        lines.append(f"\n[Begin Action {off + 745}]")
        lines.append("Clsn1Default: 1\n Clsn1[0] = -105, -360, 155, 10")
        lines.append("Clsn2Default: 1\n Clsn2[0] = -60, -340, 60, 0")
        lines.append("Loopstart")
        lines.append(f"{g},8, 0,0, 5")
        lines.append(f"{g},14, 0,0, 5")
        act(765, [(8, 3), (4, 4), (1, 5)], hurt_std(),
            clsn1_on={0: "-65, -330, 135, -5"})
        act(766, [(78,1),(82,1),(74,2),(67,3)], hurt_std())
        act(767, [(23, 3), (24, 4), (34, 4), (1, 5)], hurt_std())
        act(746, [(14, 4), (6, 6)])
        lines.append(f"\n[Begin Action {off + 748}]")
        lines.append("Clsn1Default: 1\n Clsn1[0] = -220, -340, 220, 20")
        lines.append(f"{g},14, 0,0, 6\n{g},14, 0,0, 10\n{g},0, 0,0, 6")
        chase = ([(44,1),(48,3),(50,4),(49,-1)] if is_vegeta else
                 [(47,1),(49,1),(48,2),(50,2),(49,-1)])
        act(605, chase, hurt_air())
        act(760, [(22, 3), (23, 4), (35, 3), (25, 4), (26, 6), (3, 6)])
        act(761, [(6, 5), (8, 5), (6, 5), (8, 5), (0, 6)])
        act(3100, [(13, 6), (13, 6)], hurt_std(), loop=True)
        act(3101, [(13,2),(13,2,-3,1),(13,2,1,-2)], hurt_std(), loop=True)
        act(768, [(78,1),(79,2),(75,2),(76,3),(73,3),(77,4),(85,6)], hurt_std())
        strike(208, [(38,3)], [(64 if v else 65,2),(43 if v else 40,2),(66 if v else 39,2)], [(41,2),(67,2),(0,5)], "20, -295, 250, -140")
        for direction, move in directional_heavies(v).items():
            strike(HEAVY_STATES[direction], move.load, move.contact, move.release, move.box,
                   hurt_crouch if direction in ("DF", "DB") else hurt_std)
        act(102, [(49,1),(74,2),(75,3),(76,3),(49,-1)], hurt_air())
        act(107, [(81,1),(79,3),(80,3),(86,-1)], hurt_air())
        lines.append(f"\n[Begin Action {off + 750}]")
        lines.append("Clsn1Default: 1\n Clsn1[0] = -40, -290, 175, -60")
        lines.append("Clsn2Default: 1\n Clsn2[0] = -55, -290, 55, -20")
        lines.append("Loopstart")
        lines.append(f"{g},{117 if ego else 11}, 0,0, 4")
        act(754, [(14, 3), (10, 5), (11, 5)], hurt_air())
        act(755, [(86,7),(49,6),(86,7),(10,6)], hurt_air(), loop=True)
        act(756, [(49,2),(74,4),(75,4),(74,4)], hurt_air(), loop=True)
        act(757, [(81,3),(80,5),(79,4)], hurt_air(), loop=True)
        act(1106, [(4, 3), (13, 8), (10, 6)], hurt_air())
        # Phase 2.5 Authentic Signature Animations:
        #   - 1015 (Gohan Masenko): Forehead stacked-palm charge (pose 16) -> high double-palm forward thrust (pose 17)!
        #   - 1019 (Gohan Air Masenko): Mid-air forehead charge (16) -> high double-palm thrust (17)!
        #   - 1116 (Gohan Super Dragon Flight): Rising melee anti-air uppercut (pose 12)!
        #   - 3051 (Vegeta Big Bang Attack): Iconic one-arm straight-out open-palm stance (pose 16)!
        #   - 1119 (Vegeta Galick Gun): Iconic crouched Saiyan Saga side-coil charge (pose 17) -> twin-palm violet thrust (pose 13)!
        #   - 3061 (Vegeta Final Flash wide-arms charge): Pose 18 -> thrust 13 (ready for Phase 3)!
        act(1015, [(16,12),(17,3,4,0),(17,18),(67,4),(0,3)], hurt_std())
        act(1019, [(16,8),(17,3,4,0),(17,9),(10,4)], hurt_air())
        act(3051, [(16, 26), (16, 16), (0, 6)], hurt_std())
        act(3052, [(16, 22), (16, 14), (10, 4)], hurt_air())
        act(1119, [(17,11),(13,4,6,0),(13,15),(77,4),(0,3)], hurt_std())
        act(1121, [(17,8),(13,3,5,0),(13,9),(10,4)], hurt_air())
        # Phase 3 Cinematic Ultimate Poses:
        #   - 3060 (Gohan Father-Son Kamehameha): Power-up Spirit Call (14) -> Side-Coil Core (4) -> Full-Power Thrust (13)
        #   - 3061 (Vegeta Final Flash): 44f Iconic Wide-Arms Outstretched Charge (18) -> Clap & Planet-Buster Release (13)
        act(3060, [(14,16),(4,22),(13,4,6,0),(13,34),(67,5),(85,4),(0,3)], hurt_std())
        act(3061, [(18,44),(13,4,8,0),(13,36),(77,5),(85,4),(0,3)], hurt_std())
        act(1116, [(3, 3), (12, 6), (12, 6), (12, 6), (10, 8), (10, -1)], hurt_air(),
            clsn1_on={1: "-20, -370, 195, -55", 2: "-20, -370, 195, -55", 3: "-20, -365, 190, -55"})
        # The grounded Cannon runs on its own timeline. The aerial rush uses 1016.
        if is_vegeta:
            # Seven contacts on ticks 3, 7, ... 27. Chamber the palm on 29.
            act(1026, [
                (44,3), (65,2),(40,1),(67,1), (64,2),(6,1),(44,1),
                (61,2),(63,1),(38,1), (39,2),(40,1),(67,1),
                (42,2),(43,1),(44,1), (71,2),(45,1),(67,1),
                (66,2),(38,2),(16,5),(1,3)
            ])
        lines.append(f"\n[Begin Action {off + 1016}]")
        lines.append("Clsn1Default: 1\n Clsn1[0] = -40, -310, 240, -60")
        lines.append(f"{g},5, 0,0, 3\n{g},6, 0,0, 3\n{g},7, 0,0, 3\n{g},5, 0,0, 3\n{g},6, 0,0, 3\n{g},12, 0,0, 4\n{g},7, 0,0, 5\n{g},0, 0,0, 5")
        if awakened:
            cell_games.poses(act,hurt_std())
        else:
            lines.append(f"\n[Begin Action {off + 3065}]")
            lines.append("Clsn1Default: 1\n Clsn1[0] = -30, -310, 220, -40")
            lines.append("Loopstart")
            lines.append(f"{g},{117 if ego else 11}, 0,0, 4")
        if ego:
            act(3068, [(109,7),(18,5),(15,33),(16,7),(13,5,9,0),(16,28),(67,7),(109,9)], hurt_std())
            act(3069, [(16,5),(13,4,8,0),(16,18),(109,12)], hurt_std())
        if not awakened:
            act(3066, [(5, 2), (6, 2), (7, 2), (12, 2), (15, 2)], loop=True)

        # Standard Hit Reactions & Knockdowns (5000..5300)
        finite_hits = {
            5000: [(22, 2), (23, 2), (22, 4)],
            5001: [(22, 2), (23, 3), (26, 3), (22, 2)],
            5002: [(23, 2), (27, 3), (23, 3), (22, 2)],
            5010: [(24, 3), (26, 4), (22, 3)],
            5011: [(24, 3), (25, 4), (26, 4), (22, 4)],
            5012: [(24, 2), (25, 3), (24, 3), (26, 3)],
            5020: [(3, 4), (3, 3, -6, 0), (3, 3)],
            5021: [(3, 4), (3, 3, -8, 0), (3, 3)],
            5022: [(3, 4), (3, 3, -12, 0), (3, 3)],
            5030: [(27, 2), (28, 3)],
            5035: [(28, 3), (30, 4), (29, 4)],
            5040: [(29, 3), (10, 4), (1, 3), (0, 2)],
            5050: [(33, 2), (30, 4), (31, 4)], 5051: [(28, 3), (30, 3)],
            5060: [(31, 3), (32, -1)], 5090: [(28, 3), (30, 4)],
            5100: [(32, 3)], 5101: [(31, 3), (32, 3)], 5110: [(32, 1)],
            5120: [(32, 2), (33, 2), (3, 3), (1, 3), (0, 2)],
            5150: [(32, 1)], 5170: [(31, 2), (32, 1)],
            # Shake restarts the current action every tick in common1.cns.zss.
            # Each alternate first element is a separate key through impact.
            5130: [(23, 2), (22, 3), (34, 3)],
            5131: [(25, 2), (35, 3), (26, 3)],
            5132: [(27, 2), (28, 3)],
            5133: [(28, 2), (30, 3)],
            5134: [(29, 2), (36, 1), (30, 2)],
            5135: [(26, 2), (35, 2), (34, 4)],
            5136: [(36, 2), (30, 2), (31, 3), (37, 4), (32, -1)],
            5210: [(10, 4), (1, 4), (0, 4)], 5300: [(26, 6), (35, 5), (25, 6), (24, 5), (26, 6), (34, 4)],
        }
        hold_hits = {
            5005: [(34, 4), (1, -1)], 5006: [(26, 4), (34, -1)], 5007: [(24, 5), (34, -1)],
            5015: [(26, 2), (34, -1)], 5016: [(24, 4), (34, -1)], 5017: [(25, 2), (35, 3), (34, -1)],
            5025: [(3, 2), (3, -1)], 5026: [(3, 4), (3, -1)], 5027: [(3, 4), (3, -1)],
            5061: [(31, 5), (32, -1)], 5070: [(28, 3), (30, 2), (31, -1)], 5080: [(36, 4), (30, -1)],
            5160: [(37, 3), (33, 4), (31, 4), (37, 3), (32, -1)], 5200: [(3, 4), (1, 4), (0, -1)],
        }
        # A launched fighter must remain hittable through the shake, rise and fall.
        # Leave the dedicated knockdown, get-up and KO frames alone.
        def reaction_box(action):
            if 5000 <= action < 5020:
                return hurt_std()
            if 5020 <= action < 5030:
                return hurt_crouch()
            if action in (5130, 5131, 5135):
                return hurt_std()
            if 5030 <= action <= 5070 or action in (5090, 5132, 5133, 5134, 5136):
                return hurt_air()

        for a, fr in sorted(finite_hits.items()):
            act(a, fr, reaction_box(a), loop=(a == 5300))
        for a, fr in sorted(hold_hits.items()):
            act(a, fr, reaction_box(a))

    for off, grp in form_banks:
        emit_pose_bank(off, grp)

    # Energy Projectile & Charge Aura FX Animations (group 2000 / 2010 / 2030 + M4 Bio-Lightning 2040 & God/Hakai Auras 2041..2043)
    lines.append("\n[Begin Action 2000]")
    lines.append("Clsn1Default: 1\n Clsn1[0] = -45, -32, 48, 32")
    lines.append("Loopstart\n2000,0, 0,0, 4")

    lines.append("\n[Begin Action 2010]")
    lines.append("Clsn1Default: 1\n Clsn1[0] = -88, -56, 92, 56")
    lines.append("Loopstart\n2010,0, 0,0, 4")

    lines.append("\n[Begin Action 2030]\nLoopstart\n2030,0, 0,0, 3\n2030,1, 0,0, 3\n2030,2, 0,0, 3")
    lines.append("\n[Begin Action 2040]\nLoopstart\n2040,0, 0,0, 2\n2040,1, 0,0, 2\n2040,2, 0,0, 2\n2040,3, 0,0, 2\n2040,4, 0,0, 2\n2040,5, 0,0, 2")
    lines.append("\n[Begin Action 2044]\nLoopstart\n2044,0, 0,0, 2\n2044,1, 0,0, 2\n2044,2, 0,0, 2\n2044,3, 0,0, 2\n2044,4, 0,0, 2\n2044,5, 0,0, 2")
    for aid, grp in [(2041, 2041), (2042, 2042), (2043, 2043)]:
        lines.append(f"\n[Begin Action {aid}]\nLoopstart\n{grp},0, 0,0, 3\n{grp},1, 0,0, 3\n{grp},2, 0,0, 3")

    # Hold-R1 Flush Gradient Special Palette HUD Animations (2100 base + 2101..2104 aura-lit slots)
    for aid, grp in [(2100, 2100), (2101, 2101), (2102, 2102), (2103, 2103), (2104, 2104)]:
        lines.append(f"\n[Begin Action {aid}]\n{grp},0, 0,0, -1")

    for aid in range(2100,2105):
        lines.append(f"\n[Begin Action {aid+20}]\n{aid},1, 0,0, -1")

    if not is_vegeta:
        for aid in range(2100,2105):
            index = 2 if aid in (2100,2104) else 0
            lines.append(f"\n[Begin Action {aid+10}]\n{aid},{index}, 0,0, -1")
        for i in range(2):
            lines.append(f"\n[Begin Action {2093+i}]\n2086,{i+1}, 0,0, -1")
    # M3 Beam Struggle, Dialogue Cut-Ins, Scouter PL Badges & Ground Destruction FX
    def energy_loop(number,group,palette=0,box=None):
        lines.append(f"\n[Begin Action {number}]")
        if box:
            lines.append(f"Clsn1Default: 1\n Clsn1[0] = {box}")
        lines.append("Loopstart")
        for i in range(8):
            lines.append(f"{group},{palette*10+i}, 0,0, 2")

    energy_actions(lines)
    energy_loop(2200,2800,2 if is_vegeta else 0)
    energy_loop(2205,2803)
    beam_trails(lines, is_vegeta)
    # Phase 2.5 Authentic Signature VFX Animations:
    #   2060: Golden Forehead Masenko Charge Spark Orb | 2061: Jagged Golden Masenko Beam Head | 2062: Golden Masenko Shaft
    #   2063: Electric Cyan-Blue Kamehameha Beam Head  | 2064: Cyan-Blue Kamehameha Shaft
    #   2070: Spinning Electric-Blue Big Bang Sphere (projectile w/ Clsn1) | 2075: Big Bang Palm Charge Orb (no hitbox)
    #   2071: Cataclysmic Big Bang Sky-Pillar Mushroom-Dome Explosion (4 expanding frames!)
    #   2072: Royal Violet-Magenta Galick Gun Beam Head
    energy_loop(2060,2802,0)
    energy_loop(2061,2801,0, "-95, -58, 95, 58")
    energy_loop(2062,2800,0)
    energy_loop(2063,2801,1, "-95, -62, 98, 62")
    energy_loop(2064,2800,1)
    energy_loop(2070,2802,3, "-92, -92, 92, 92")
    energy_loop(2075,2802,3)
    lines.append("\n[Begin Action 2071]\n2071,0, 0,0, 4\n2071,1, 0,0, 5\n2071,2, 0,0, 6\n2071,3, 0,0, 7")
    energy_loop(2072,2801,2, "-92, -58, 95, 58")
    # Phase 3 Cinematic Combat Director VFX & Ultimate Cut-In Banners:
    #   2080: Widescreen 2.39:1 Anime Cinema Letterbox | 2081: Celestial Super Saiyan Spirit of Goku
    #   2082/2083: Colossal Father-Son Kamehameha Beam Head (Clsn1) & Full-Screen Double-Helix Shaft
    #   2084: Final Flash Twin-Palm Golden Plasma Orbs | 2085/2086: Colossal Final Flash Beam Head (Clsn1) & Golden Shaft
    #   2087/2088: Vegeta Pain Rush Climax Violet-Gold Cataclysm Beam Shaft & Burst Head
    #   2090/2091/2092: Chrome-Arcade Ultimate Cut-In Banners (FSK / Final Flash / Pain Rush)
    #   2095: Strobing Storm Sky Lightning Bolts
    lines.append("\n[Begin Action 2080]\n2080,0, 0,0, -1")
    lines.append("\n[Begin Action 2081]\nLoopstart\n2081,0, 0,0, 5\n2081,1, 0,0, 5")
    if not is_vegeta:
        energy_loop(2096,2801,0, "-145, -108, 145, 108")
        energy_loop(2097,2801,1, "-145, -108, 145, 108")
    energy_loop(2082,2801,3, "-145, -108, 145, 108")
    energy_loop(2083,2800,3)
    energy_loop(2084,2802,4)
    energy_loop(2085,2801,4, "-152, -116, 152, 116")
    energy_loop(2086,2800,4)
    energy_loop(2087,2800,5)
    energy_loop(2088,2801,5)
    lines.append("\n[Begin Action 2090]\n2086,0, 0,0, -1")
    lines.append("\n[Begin Action 2091]\n2087,0, 0,0, -1")
    lines.append("\n[Begin Action 2092]\n2088,0, 0,0, -1")
    lines.append("\n[Begin Action 2095]\nLoopstart\n2089,0, 0,0, 3\n-1,0, 0,0, 5")
    # Legacy alias animations 2206/2207 preserved for compatibility
    lines.append("\n[Begin Action 2206]")
    lines.append("Clsn1Default: 1\n Clsn1[0] = -82, -82, 82, 82")
    lines.append("Loopstart\n2205,0, 0,0, 3\n2205,1, 0,0, 3")
    lines.append("\n[Begin Action 2207]\nLoopstart\n2205,0, 0,0, 2\n2205,1, 0,0, 2")
    for step in range(9):
        lines.append(f"\n[Begin Action {2210 + step}]\n{2210 + step},0, 0,0, -1")
    lines.append("\n[Begin Action 2220]\n2220,0, 0,0, -1")
    lines.append("\n[Begin Action 2221]\n2221,0, 0,0, -1")
    for tier in range(4):
        lines.append(f"\n[Begin Action {2250 + tier}]\n{2250 + tier},0, 0,0, -1")
    lines.append("\n[Begin Action 2300]\n2300,0, 0,0, -1")
    lines.append("\n[Begin Action 2301]\n2301,0, 0,0, -1")
    lines.append("\n[Begin Action 2302]\nLoopstart\n2302,0, 0,0, 4\n2303,0, 0,0, 4\n2304,0, 0,0, 4")
    lines.append("\n[Begin Action 2310]\n2310,0, 0,0, 10")
    for group, ticks in ARCADE_TIMINGS.items():
        lines.append(f"\n[Begin Action {group}]")
        for index, duration in enumerate(ticks):
            lines.append(f"{group},{index}, 0,0, {duration}")

    # M4.3 Video #13/#14 Cinematic FX: Fiery Ki Explosion (2320), Boot Dust (2325), Ground Ripple (2330), Cosmic Speedlines (2340), Budokai Eye Close-Ups (2410..2414)
    lines.append("\n[Begin Action 2320]\n2320,0, 0,0, 3\n2320,1, 0,0, 4\n2320,2, 0,0, 4")
    lines.append("\n[Begin Action 2325]\n2325,0, 0,0, 4\n2325,1, 0,0, 4\n2325,2, 0,0, 4")
    lines.append("\n[Begin Action 2330]\n2330,0, 0,0, 4\n2330,1, 0,0, 4\n2330,2, 0,0, 5")
    lines.append("\n[Begin Action 2340]\nLoopstart\n2340,0, 0,0, 2\n2340,1, 0,0, 2")

    # M4 Intro & Canon Transformation Cutscene Dialogue Cards (2400..2405) + Budokai Eye Cut-Ins (2410..2414)
    for did in range(2400, 2406):
        lines.append(f"\n[Begin Action {did}]\n{did},0, 0,0, -1")
    finishers.actions(lines, is_vegeta, form_banks)
    for eid in range(2410, 2415):
        lines.append(f"\n[Begin Action {eid}]\n{eid},0, 0,0, -1")

    return "\n".join(lines) + "\n"


def fx_sprites_for(slug):
    pre = slug_prefix(slug)
    beam_file = "beam_shaft_gold.png" if pre == "gohan" else "beam_shaft_violet.png"
    spr = [
        {"grp": 2000, "idx": 0, "path": os.path.join(SLICES, f"{pre}_ki_small.png"), "ax": 90, "ay": 38},
        {"grp": 2010, "idx": 0, "path": os.path.join(SLICES, f"{pre}_ki_big.png"), "ax": 180, "ay": 70},
        {"grp": 2030, "idx": 0, "path": os.path.join(SLICES, f"{pre}_aura_0.png"), "ax": 150, "ay": 390},
        {"grp": 2030, "idx": 1, "path": os.path.join(SLICES, f"{pre}_aura_1.png"), "ax": 150, "ay": 390},
        {"grp": 2030, "idx": 2, "path": os.path.join(SLICES, f"{pre}_aura_2.png"), "ax": 150, "ay": 390},
        {"grp": 2100, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_base.png"), "ax": 0, "ay": 0},
        {"grp": 2101, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_0.png"), "ax": 0, "ay": 0},
        {"grp": 2102, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_1.png"), "ax": 0, "ay": 0},
        {"grp": 2103, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_2.png"), "ax": 0, "ay": 0},
        {"grp": 2104, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_3.png"), "ax": 0, "ay": 0},
        # M3 Beam Struggle, Dialogue Cut-Ins, Scouter PL Badges & Ground Destruction FX
        {"grp": 2200, "idx": 0, "path": os.path.join(SLICES, beam_file), "ax": 0, "ay": 55},
        {"grp": 2205, "idx": 0, "path": os.path.join(SLICES, "beam_clash_orb_0.png"), "ax": 140, "ay": 140},
        {"grp": 2205, "idx": 1, "path": os.path.join(SLICES, "beam_clash_orb_1.png"), "ax": 140, "ay": 140},
        {"grp": 2220, "idx": 0, "path": os.path.join(SLICES, f"{pre}_clash_dlg_0.png"), "ax": 0, "ay": 0},
        {"grp": 2221, "idx": 0, "path": os.path.join(SLICES, f"{pre}_clash_dlg_1.png"), "ax": 0, "ay": 0},
        {"grp": 2300, "idx": 0, "path": os.path.join(SLICES, "fx_crater_sm.png"), "ax": 125, "ay": 37},
        {"grp": 2301, "idx": 0, "path": os.path.join(SLICES, "fx_crater_lg.png"), "ax": 215, "ay": 57},
        {"grp": 2302, "idx": 0, "path": os.path.join(SLICES, "fx_rock_0.png"), "ax": 26, "ay": 24},
        {"grp": 2303, "idx": 0, "path": os.path.join(SLICES, "fx_rock_1.png"), "ax": 26, "ay": 24},
        {"grp": 2304, "idx": 0, "path": os.path.join(SLICES, "fx_rock_2.png"), "ax": 26, "ay": 24},
        {"grp": 2310, "idx": 0, "path": os.path.join(SLICES, "fx_clash_spark.png"), "ax": 130, "ay": 130},
    ]
    for step in range(9):
        spr.append({"grp": 2210 + step, "idx": 0, "path": os.path.join(SLICES, f"clash_meter_{step}.png"), "ax": 0, "ay": 0})
    for tier in range(4):
        spr.append({"grp": 2250 + tier, "idx": 0, "path": os.path.join(SLICES, f"scouter_pl_{tier}.png"), "ax": 0, "ay": 0})
    # M4/M4.3 Bio-Lightning (2040), Ultra Ego Hakai Arcs (2044), Tight Flame Auras (2041..2043), Ki Explosions (2320), Dust (2325), Ripples (2330), Speedlines (2340), Eye Cut-Ins (2410..2414)
    for f in range(6):
        spr.append({"grp": 2040, "idx": f, "path": os.path.join(SLICES, f"fx_lightning_{f}.png"), "ax": 140, "ay": 380})
        spr.append({"grp": 2044, "idx": f, "path": os.path.join(SLICES, f"fx_hakai_{f}.png"), "ax": 140, "ay": 380})
    for f in range(3):
        spr.append({"grp": 2041, "idx": f, "path": os.path.join(SLICES, f"aura_ssg_{f}.png"), "ax": 150, "ay": 390})
        spr.append({"grp": 2042, "idx": f, "path": os.path.join(SLICES, f"aura_ssb_{f}.png"), "ax": 150, "ay": 390})
        spr.append({"grp": 2043, "idx": f, "path": os.path.join(SLICES, f"aura_ue_{f}.png"), "ax": 150, "ay": 390})
        spr.append({"grp": 2320, "idx": f, "path": os.path.join(SLICES, f"fx_explosion_{f}.png"), "ax": 110, "ay": 110})
        spr.append({"grp": 2325, "idx": f, "path": os.path.join(SLICES, f"fx_dust_{f}.png"), "ax": 65, "ay": 66})
        spr.append({"grp": 2330, "idx": f, "path": os.path.join(SLICES, f"fx_ripple_{f}.png"), "ax": 210, "ay": 48})
    for f in range(2):
        spr.append({"grp": 2340, "idx": f, "path": os.path.join(SLICES, f"fx_speedlines_{f}.png"), "ax": 0, "ay": 0})
    spr.append({"grp": 2400, "idx": 0, "path": os.path.join(SLICES, f"{pre}_intro.png"), "ax": 0, "ay": 0})
    if pre == "gohan":
        for i, fn in [(2401, "gohan_tf_1.png"), (2402, "gohan_tf_2.png"), (2403, "gohan_tf_2.png"), (2404, "gohan_tf_2.png"), (2405, "gohan_tf_2.png")]:
            spr.append({"grp": i, "idx": 0, "path": os.path.join(SLICES, fn), "ax": 0, "ay": 0})
        for i, fn in [(2410, "gohan_eye_0.png"), (2411, "gohan_eye_1.png"), (2412, "gohan_eye_1.png"), (2413, "gohan_eye_1.png"), (2414, "gohan_eye_1.png")]:
            spr.append({"grp": i, "idx": 0, "path": os.path.join(SLICES, fn), "ax": 210, "ay": 82})
    else:
        for i in range(1, 6):
            spr.append({"grp": 2400 + i, "idx": 0, "path": os.path.join(SLICES, f"vegeta_tf_{i}.png"), "ax": 0, "ay": 0})
        for i in range(5):
            spr.append({"grp": 2410 + i, "idx": 0, "path": os.path.join(SLICES, f"vegeta_eye_{i}.png"), "ax": 210, "ay": 82})
    return spr


DBZ_CMD_HEADER = """
[Remap]
x = x
y = y
z = z
a = a
b = b
c = c
s = s

[Defaults]
; Five ticks by default. Shorter face-button windows prevent reusing a tap after hitstop.
command.time = 15
command.buffer.time = 5

;-| Core Movement & Buttons |-----------------------------------------------
[Command]
name = "FF"
command = F, F
time = 10
buffer.time = 1

[Command]
name = "BB"
command = B, B
time = 10
buffer.time = 1

[Command]
name = "recovery"
command = x+y
time = 1

[Command]
name = "down_a"
command = /$D,a
time = 1

[Command]
name = "down_b"
command = /$D,b
time = 1

[Command]
name = "a"
command = a
time = 1
buffer.time = 2

[Command]
name = "b"
command = b
time = 1

[Command]
name = "c"
command = c
time = 1

[Command]
name = "x"
command = x
time = 1
buffer.time = 2

[Command]
name = "y"
command = y
time = 1
buffer.time = 2

[Command]
name = "z"
command = z
time = 1

[Command]
name = "start"
command = s
time = 1

[Command]
name = "holdfwd"
command = /$F
time = 1

[Command]
name = "holdback"
command = /$B
time = 1

[Command]
name = "holdup"
command = /$U
time = 1

[Command]
name = "holddown"
command = /$D
time = 1

; --- DBZ Pain Budokai / Xenoverse / Hyper DBZ Zero-Duplicate DualSense Commands ---
[Command]
name = "hold_c"
command = /c
time = 1

[Command]
name = "hold_w"
command = /w
time = 1
buffer.time = 1

[Command]
name = "hold_z"
command = /z
time = 1

[Command]
name = "d"
command = d
time = 1

[Command]
name = "hold_d"
command = /d
time = 1

[Command]
name = "hold_x"
command = /x
time = 1
buffer.time = 1

[Command]
name = "hold_a"
command = /a
time = 1
buffer.time = 1

[Command]
name = "dbz_grapple"
command = a+x
time = 8

[Command]
name = "dbz_chord_by"
command = b+y
time = 4

[Command]
name = "dbz_superdash"
command = x+y
time = 4

[Command]
name = "dbz_airdash_f"
command = F, F
time = 12
buffer.time = 1

[Command]
name = "dbz_airdash_b"
command = B, B
time = 12
buffer.time = 1

[Command]
name = "dbz_up_tap"
command = U
time = 1

[Command]
name = "hold_y"
command = /y
time = 1
buffer.time = 1
"""

DBZ_CMD_STATES = """
; --- DBZ Pain Zero-Duplicate Priority Actions ---
; A fresh L1 during an ultimate commits to a read, even from held guard.
; The attacker's clock stops in the cinematic. A bad read cannot queue
; a delayed ordinary teleport when L1 is released.
[State -1, Read the incoming ultimate]
type = ChangeState
value = ifelse((enemynear, var(52) = [1,6]) && power >= 250, 740, 769)
triggerall = roundstate = 2 && alive && numenemy && command = "fresh_d"
triggerall = (enemynear, var(52) > 0) && !var(54)
trigger1 = ctrl || stateno = 720 || stateno = 755 || stateno = 100
trigger2 = stateno = [120,132]

[State -1, Manual challenge]
type = ChangeState
value = 795
triggerall = roundstate = 2 && ctrl && statetype = S && stateno = 0
trigger1 = map(pain_taunt) = 1

; MID-MATCH CANON TRANSFORMATION (Works on Ground, Mid-Air, Flight, Guard, OR directly out of Hold-R2 Ki Charge — var(34) prevents double-trigger!)
[State -1, DBZ Canon Transformation]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 3500
triggerall = roundstate = 2 && power >= 1000
triggerall = var(40) < var(43) && var(34) = 0
triggerall = (ctrl || stateno = 730 || stateno = 731 || stateno = 720 || stateno = 755)
trigger1 = command = "hold_c" && command = "hold_d"

; EFFORTLESS DOUBLE-JUMP -> FREE 8-WAY DBZ FLIGHT (Tap Up in mid-air to float & fly anywhere around the stage!)
[State -1, DBZ Effortless Mid-Air Flight]
type = ChangeState
value = 755
trigger1 = roundstate = 2 && statetype = A && ctrl && pos y < -45 && stateno != 755
trigger1 = command = "dbz_up_tap" || (command = "holdup" && time >= 10)
trigger1 = stateno != 605 || time >= 8

; Guard plus a fresh L1 press slips through the incoming attack.
[State -1, Slip]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 768
triggerall = roundstate = 2 && alive && !var(54) && command != "hold_z"
triggerall = command = "hold_w" && command = "fresh_d"
trigger1 = ctrl || stateno = 720 || stateno = 755

; TAP-THEN-HOLD L1 (d) AT CLOSE RANGE (<= 165px): Timed Counter Breaker Stance -> Stuns opponent wide open!
; Requires genuine Hold (>= 6 ticks on second press) so rapid double-taps chain Instant Transmission cleanly!
; Pure long hold does NOTHING; continuing to hold after triggering does NOTHING (var(21)=1 latch)!
[State -1, DBZ Tap-Then-Hold L1 Close Counter Breaker]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 745
triggerall = command = "hold_d" && var(38) = 1 && !var(21) && var(20) >= 6
triggerall = p2bodydist x <= 165
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [120, 155])

; TAP-THEN-HOLD L1 (d) AT MID/FAR RANGE (> 165px): Authentic DBZ Small Ki Blast Deflection Slap!
; Pure long hold does NOTHING; continuing to hold after triggering does NOTHING (var(21)=1 latch)!
[State -1, DBZ Tap-Then-Hold L1 Mid/Far Ki Blast Deflect]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 749
triggerall = command = "hold_d" && var(38) = 1 && !var(21) && var(20) >= 6
triggerall = p2bodydist x > 165
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [120, 155])

; SINGLE / RAPID TAP L1 (d): Effortless Instant Transmission / Z-Vanish Counter (250 Ki — chainable Ground, Air, Flight, Dash, Guard & Normals!)
[State -1, DBZ Tap-L1 Instant Transmission Counter]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 740
triggerall = var(24) = 1
triggerall = power >= 250
trigger1 = ctrl
trigger2 = stateno = 720 || stateno = 755 || stateno = 100
trigger3 = (stateno = [120, 155])
trigger4 = (stateno = [200, 240]) && movecontact
trigger5 = (stateno = [400, 440]) && movecontact
trigger6 = (stateno = [600, 640]) && movecontact
trigger7 = stateno = 740 && time >= 6

; Fresh L2 in hitstun can catch the next normal. Ordinary held guard stays separate.
[State -1, Turn the next strike]
type = ChangeState
value = 765
triggerall = roundstate = 2 && alive && var(15) = 1 && var(16) = 0
triggerall = stateno = [5000, 5050]
triggerall = movetype = H && p2movetype = A && p2dist x = [0, 320]
triggerall = enemynear, time = [1, 6]
triggerall = !(enemynear, movecontact)
trigger1 = (enemynear, stateno = [200, 230]) && statetype != A
trigger2 = (enemynear, stateno = 410) && statetype != A
trigger3 = ((enemynear, stateno = 600) || (enemynear, stateno = 610) || (enemynear, stateno = 630)) && statetype = A && pos y < -40

[State -1, Retreat from neutral guard]
type = ChangeState
value = 105
trigger1 = stateno = 720 && !inguarddist && command = "BB"

; L2 (w): Dedicated Normal Blocking (Stand & Crouch)
[State -1, DBZ L2 Active Block on Incoming Attack]
type = ChangeState
value = 120
triggerall = command = "hold_w"
triggerall = inguarddist
trigger1 = ctrl
trigger2 = stateno = 720
trigger3 = (stateno = 102 || stateno = 107) && time >= 3
trigger4 = stateno = 105 && time >= 5

[State -1, DBZ L2 Dedicated Guard Stance]
type = ChangeState
value = 720
triggerall = command = "hold_w"
triggerall = !inguarddist
trigger1 = statetype != A && ctrl

; === HOLD R1 (hold_z) DRAGON BALL RADIAL SPECIAL WHEEL ARTS (LOCKED KI ECONOMY: R1+□=500, R1+△=1000, R1+○=500, R1+×=2000!) ===
; NOTE: Tapping R1 alone intentionally triggers NOTHING (Circle already handles quick Ki Blasts!).
__CHAR_R1_SPECIALS__

; Square + Cross (x+a, not holding R1): Dedicated Authentic DBZ Grapple / Throw!
; Triggers at ANY distance (including 5-frame kara-cancel out of Square/Cross normal startup so staggered human thumb presses NEVER drop!).
; Enemy out of close-grab reach -> fighter visibly reaches out empty-handed & recovers open to punish!
[State -1, DBZ Grapple Throw (Square+Cross)]
type = ChangeState
value = 800
triggerall = command != "hold_z" && statetype != A
trigger1 = command = "dbz_grapple" && (ctrl || stateno = 100)
trigger2 = (stateno = 200 || stateno = 400) && time <= 5 && !movecontact && (command = "dbz_grapple" || (command = "hold_x" && command = "a"))
trigger3 = (stateno = 230 || stateno = 430) && var(35) <= 1 && anim != 229 + var(41) && time <= 5 && !movecontact && (command = "dbz_grapple" || (command = "hold_a" && command = "x"))

; Circle + Triangle (b+y, not holding R1): Overhead Breaker
[State -1, DBZ Chord Circle+Triangle Breaker]
type = ChangeState
value = 1200
triggerall = command != "hold_z" && command = "dbz_chord_by"
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact

; Circle (b, not holding R1): Single Dedicated Soft Ki Blast
[State -1, DBZ Soft Ki Blast (Circle)]
type = ChangeState
value = 1105
triggerall = command != "hold_z" && command = "b"
triggerall = numprojid(2000) < 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; Hold R2 (c): Budokai Ki Charge (Ground)
[State -1, DBZ Hold-R2 Ki Charge]
type = ChangeState
value = 730
triggerall = command = "hold_c"
triggerall = statetype = S && ctrl
trigger1 = power < powermax

; Hold R2 (c) in Mid-Air or 8-Way Flight: Authentic Anime Mid-Air Hover Ki Charge!
[State -1, DBZ Hold-R2 Mid-Air Hover Ki Charge]
type = ChangeState
value = 731
triggerall = command = "hold_c" && power < powermax
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755

; === M3.2 DBZ MOBILITY: SKY-DASH -> 8-WAY FLIGHT (Up+Square+Triangle), HOMING SUPER DASH (Square+Triangle), AIR DASH! ===
; Up + Square + Triangle (x+y): SKY-DASH INTO FREE 8-WAY DBZ FLIGHT MODE!
[State -1, DBZ Sky-Dash into Flight]
type = ChangeState
value = 754
triggerall = command != "hold_z" && command = "dbz_superdash" && command = "holdup"
trigger1 = ctrl
trigger2 = stateno = 755

; Square + Triangle (x+y, not holding Up): HOMING Z-SUPER DASH (Ground, Air, Flight, or Cancel after Launcher/Heavies!)
[State -1, DBZ Homing Z-Super Dash]
type = ChangeState
value = 750
triggerall = command != "hold_z" && command = "dbz_superdash" && command != "holdup"
trigger1 = ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [200, 240]) && movecontact
trigger4 = stateno = 410 && movehit
__CHAR_SUPERDASH_EXTRA__

; Mid-Air Forward & Back Air Dash (Double-Tap F,F / B,B in mid-air!)
[State -1, DBZ Air Dash Forward]
type = ChangeState
value = 102
triggerall = !var(10) && statetype = A && command = "dbz_airdash_f"
trigger1 = ctrl && pos y < -45
trigger2 = stateno = 755

[State -1, DBZ Air Dash Back]
type = ChangeState
value = 107
triggerall = !var(10) && statetype = A && command = "dbz_airdash_b"
trigger1 = ctrl && pos y < -45
trigger2 = stateno = 755

; Aerial Soft Ki Blast (Circle in mid-air or Flight!)
[State -1, DBZ Air Soft Ki Blast]
type = ChangeState
value = 1106
triggerall = command != "hold_z" && command = "b" && numprojid(2000) < 2
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact

; === M4.2 FREESTYLE BIDIRECTIONAL MvC / FIGHTERZ STICKY COMBO TREE & HOLD-TRIANGLE DIG-IN! ===
; Supports L->L->H, L->H->L, H->L, H->H->L, K->L->H, AND Square->Square->Hold Triangle Bone-Crunching Dig-In (218)!
[State -1, DBZ Air Rave Super-Jump Chase after Launcher]
type = ChangeState
value = 605
triggerall = stateno = 410 && movehit && command != "hold_z"
trigger1 = command = "holdup" || command = "y" || command = "x"
trigger2 = var(18) > 0

; A confirmed Square during the launch carries into the first airborne light.
[State -1, Chase punch]
type = ChangeState
value = 600
triggerall = command != "hold_z" && stateno = 605 && time >= 3
trigger1 = var(18) = 2

; A late Square re-enters once per grounded string. A buffered mash takes the usual route.
[State -1, Timed step through]
type = ChangeState
value = 225
triggerall = command != "hold_z" && command = "x" && command != "holddown"
triggerall = !var(14) && movehit = [2, 5] && p2movetype = H && p2statetype != A
trigger1 = stateno = 208 || stateno = 215

[State -1, Timed step follow-up]
type = ChangeState
value = 210
triggerall = command != "hold_z" && stateno = 225 && movehit
trigger1 = command = "y" && command != "holddown"

; HOLD TRIANGLE (hold_y >= 5 ticks on hit/block): Heavy Bone-Crunching Sticky Dig-In Finisher (State 218!)
[State -1, DBZ Hold-Triangle Heavy Sticky Dig-In]
type = ChangeState
value = 218
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "hold_y" && command != "holddown"
triggerall = var(33) >= 5 && stateno != 218
triggerall = command != "x" && command != "a"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 230) && movecontact

; On a clean hit, grounded directional strikes can convert into the launcher.
[State -1, Confirm directional heavy]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
triggerall = command != "heavy_DF" && command != "heavy_DB"
trigger1 = stateno = [211,214] && movehit && p2statetype != A
trigger2 = stateno = 219 && movehit && p2statetype != A

; Down + Triangle Launcher (410) cancelable out of EVERY ground normal including Heavy 2 (215) & Hold-Triangle Dig-In (218)!
[State -1, DBZ Sticky Chain -> Down+Triangle Launcher]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230) && movehit

; Heavy -> Heavy 2 (Triangle -> Triangle: Crushing Elbow Gut-Buster 215!)
[State -1, DBZ Heavy->Heavy Chain]
type = ChangeState
value = 215
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = stateno = 210 && movecontact

; Light / Kick / Dig-In -> Heavy (210)
[State -1, DBZ Sticky Chain -> Heavy]
type = ChangeState
value = 210
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 230) && movecontact

; Bidirectional Heavy -> Light (210->205) & Kick -> Light (230->205) & Light 1 -> Light 2 (200->205)!
[State -1, DBZ Freestyle Light 2 (L->L, H->L, K->L!)]
type = ChangeState
value = 205
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "x" && command != "holddown"
trigger1 = (stateno = 200 || stateno = 225) && movecontact
trigger2 = (stateno = 210 || stateno = 230) && movecontact

; Bidirectional Heavy-Heavy -> Light (215->208) & Dig-In -> Light (218->208) & Light 2 -> Light 3 (205->208)!
[State -1, DBZ Freestyle Light 3 (L->L->L, H->H->L, Dig-In->L!)]
type = ChangeState
value = 208
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "x" && command != "holddown"
trigger1 = stateno = 205 && movecontact
trigger2 = (stateno = 215 || stateno = 218) && movecontact

; Cross alone can double up once. A late second kick earns the same
; one-time re-entry as a timed Square. A missed or guarded kick never resets.
[State -1, Follow kick]
type = ChangeState
value = 230
triggerall = command != "hold_z" && command = "a" && command != "holddown"
triggerall = stateno = 230 && anim = 230 + var(41) && movehit
trigger1 = var(35) < 6 || var(14) = 2

; Freestyle Kick Mixup (Any Light or Heavy -> Kick 230!)
[State -1, DBZ Sticky Chain -> Kick]
type = ChangeState
value = 230
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "a" && command != "holddown"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225) && movecontact

; Flight Attacks (Square / Cross / Triangle straight out of 8-Way DBZ Flight!)
[State -1, DBZ Flight Light]
type = ChangeState
value = 600
trigger1 = stateno = 755 && command != "hold_z" && command = "x"

[State -1, DBZ Flight Kick]
type = ChangeState
value = 630
trigger1 = stateno = 755 && command != "hold_z" && command = "a"

[State -1, DBZ Flight Spike]
type = ChangeState
value = 610
trigger1 = stateno = 755 && command != "hold_z" && command = "y"

; One timed re-entry on the kick before the spike.
[State -1, Timed air link]
type = ChangeState
value = 600
triggerall = command != "hold_z" && command = "x" && !var(13)
trigger1 = stateno = 630 && movehit = [2, 5] && p2statetype = A && p2movetype = H

; Air Rave Chains: j.Square(600) -> j.Cross(630) -> j.Triangle Ground-Slam Spike(610)!
[State -1, DBZ Air Rave j.Square->j.Kick]
type = ChangeState
value = 630
triggerall = statetype = A && command != "hold_z" && command = "a"
trigger1 = stateno = 600 && movecontact

[State -1, DBZ Air Rave j.Light/Kick->j.Heavy Spike]
type = ChangeState
value = 610
triggerall = statetype = A && command != "hold_z" && command = "y"
trigger1 = (stateno = 600 || stateno = 630) && movecontact

; === PHASE 1 CLEAN DBZ MOVEMENT & R1-GUARDED NORMALS (ZERO KFM GHOST MOVES / ZERO WHIFF CANCELS!) ===
[State -1, DBZ Run Fwd]
type = ChangeState
value = 100
triggerall = command = "FF" && command != "hold_w" && stateno != 100
trigger1 = statetype = S && ctrl
trigger2 = stateno = 720 && !inguarddist

[State -1, DBZ Backdash Hop]
type = ChangeState
value = 105
triggerall = command = "BB" && stateno != 105
trigger1 = statetype = S && ctrl
trigger2 = stateno = 720 && !inguarddist

[State -1, DBZ Stand Light Attack]
type = ChangeState
value = 200
triggerall = command != "hold_z" && command = "x" && command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, DBZ Stand Heavy Attack]
type = ChangeState
value = 210
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, DBZ Stand Kick]
type = ChangeState
value = 230
triggerall = command != "hold_z" && command = "a" && command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, DBZ Crouch Light Attack]
type = ChangeState
value = 400
triggerall = command != "hold_z" && command = "x" && command = "holddown"
trigger1 = statetype = C && ctrl

[State -1, DBZ Crouch Launcher]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 400 || stateno = 430) && movecontact
trigger3 = (stateno = 100 || stateno = 101) && ctrl

[State -1, DBZ Crouch Kick]
type = ChangeState
value = 430
triggerall = command != "hold_z" && command = "a" && command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = stateno = 400 && movecontact

[State -1, DBZ Jump Light Attack]
type = ChangeState
value = 600
triggerall = command != "hold_z" && command = "x"
trigger1 = statetype = A && ctrl

[State -1, DBZ Jump Heavy Spike]
type = ChangeState
value = 610
triggerall = command != "hold_z" && command = "y"
trigger1 = statetype = A && ctrl

[State -1, DBZ Jump Kick]
type = ChangeState
value = 630
triggerall = command != "hold_z" && command = "a"
trigger1 = statetype = A && ctrl
"""

DBZ_CNS_STATES = """
; Use only the fighter's intro pose and existing dialogue banner.
[Statedef 191]
type = S
physics = N
ctrl = 0
anim = 190
velset = 0,0

[State 191, Wait for intro]
type = ChangeAnim
trigger1 = roundstate = 0
value = 190

[State 191, Hold]
type = AssertSpecial
trigger1 = 1
flag = Intro

[State 191, Ready]
type = ChangeState
trigger1 = animtime = 0
value = 0

;===========================================================================
; UNIVERSAL DBZ PAIN CORE LOCOMOTION (Form-Persistent Stand 0, Crouch 11, Walk 20,
; Hyper DBZ Dash 100 + Dust Skid-Brake 101, Invuln Backstep 105, Guard 130/131/720!)
; Ensures SSJ / SSJ2 / SSG / SSB / ULTRA EGO hair & sprites 100% STICK across EVERY state!
;===========================================================================
[Statedef 0]
type = S
physics = S
sprpriority = 0

[State 0, FormStandAnim]
type = ChangeAnim
trigger1 = anim != (0 + var(41)) && anim != (5 + var(41))__EGO_HOLD__
trigger2 = anim = (5 + var(41)) && animtime = 0
__STAND_ACTION__

[State 0, StopY]
type = VelSet
trigger1 = time = 0
y = 0

[State 0, StopX]
type = VelSet
trigger1 = abs(vel x) < 2
trigger2 = time = 4
x = 0

[State 0, Dead]
type = ChangeState
trigger1 = !alive
value = 5050

[Statedef 11]
type = C
physics = C
sprpriority = 0

[State 11, FormCrouchAnim]
type = ChangeAnim
trigger1 = anim != (11 + var(41)) && anim != (6 + var(41))
trigger2 = anim = (6 + var(41)) && animtime = 0
value = 11 + var(41)

[Statedef 20]
type = S
physics = S
sprpriority = 0

[State 20, VelFwd]
type = VelSet
trigger1 = command = "holdfwd"
x = const(velocity.walk.fwd.x)

[State 20, VelBack]
type = VelSet
trigger1 = command = "holdback"
x = const(velocity.walk.back.x)

[State 20, AnimFwd]
type = ChangeAnim
triggerall = vel x > 0
trigger1 = anim != (20 + var(41)) && anim != (5 + var(41))
trigger2 = anim = (5 + var(41)) && animtime = 0
value = 20 + var(41)

[State 20, AnimBack]
type = ChangeAnim
triggerall = vel x < 0
trigger1 = anim != (21 + var(41)) && anim != (5 + var(41))
trigger2 = anim = (5 + var(41)) && animtime = 0
value = 21 + var(41)

;--- HYPER DBZ HIGH-SPEED GROUND DASH (State 100) + DUST SKID-BRAKE (State 101!) ---
[Statedef 100]
type = S
physics = N
ctrl = 1
sprpriority = 1

[State 100, DashAnim]
type = ChangeAnim
trigger1 = anim != (100 + var(41))
value = 100 + var(41)

[State 100, Push off and settle]
type = VelSet
trigger1 = 1
x = const(velocity.run.fwd.x) * __RUN_CURVE__

[State 100, Approach check]
type = VelSet
trigger1 = p2bodydist x < 65 && p2statetype != A
x = max(2, min(vel x, (p2bodydist x - 7) * 0.55))

[State 100, AfterImage]
type = AfterImage
trigger1 = time = 1
time = 6
length = 3
palbright = 16, 16, 26
trans = add

[State 100, DashBurstDust]
type = Explod
trigger1 = time = 1 || time = 7
anim = 2325
pos = -28, 0
postype = p1
vel = -4, 0
removetime = 12
sprpriority = 3
ownpal = 1

[State 100, Assert]
type = AssertSpecial
trigger1 = 1
flag = NoWalk
flag2 = NoAutoTurn

[State 100, SkidBrake]
type = ChangeState
trigger1 = command != "holdfwd" && time >= 3
value = 101
ctrl = 1

[Statedef 101]
type = S
movetype = I
physics = N
ctrl = 1
anim = 101 + var(41)
sprpriority = 0

[State 101, Settle before stepping]
type = AssertSpecial
trigger1 = 1
flag = NoWalk

[State 101, SkidFriction]
type = VelMul
trigger1 = 1
x = ifelse(command = "holdback", 0.30, __BRAKE__)

[State 101, SkidDustPuff]
type = Explod
trigger1 = time = 1
anim = 2325
pos = 24, 0
postype = p1
vel = 3, 0
removetime = 12
sprpriority = 3
ownpal = 1

[State 101, End]
type = ChangeState
trigger1 = time >= 2 && abs(vel x) < 2.2
trigger2 = time >= 6
value = 0
ctrl = 1

; Protect the departure only. The opponent can catch the landing.
[Statedef 105]
type = A
movetype = I
physics = N
ctrl = 0
sprpriority = 1
anim = 105 + var(41)

[State 105, Slip]
type = NotHitBy
trigger1 = time < 4
value = SCA, NA, SA
time = 1

[State 105, Vel]
type = VelSet
trigger1 = time = 0
x = __BACK_X__
y = __BACK_Y__

[State 105, Fall]
type = VelAdd
trigger1 = time > 0
y = const(movement.yaccel)

[State 105, Tail]
type = VelMul
trigger1 = time >= 3
x = 0.79

[State 105, Ghost]
type = AfterImage
trigger1 = time = 0
time = 5
length = 3
trans = add

[State 105, Land]
type = ChangeState
trigger1 = time > 0 && pos y + vel y >= 0 && vel y > 0
value = 106

[Statedef 106]
type = S
movetype = I
physics = N
velset = 0,0
ctrl = 0
anim = 106 + var(41)

[State 106, Plant]
type = PosSet
trigger1 = time = 0
y = 0

[State 106, Recover]
type = CtrlSet
trigger1 = time = 1
value = 1

[State 106, End]
type = ChangeState
trigger1 = time >= 4
value = 0
ctrl = 1

;--- Override ALL Guard States (120, 130, 131, 132, 140, 150..155) with Form-Persistent anim + Rock-Solid Hold-L2 ---
[Statedef 120]
type = U
physics = U

[State 120, HiToLo]
type = StateTypeSet
trigger1 = statetype = S && command = "holddown"
statetype = C
physics = C

[State 120, LoToHi]
type = StateTypeSet
trigger1 = statetype = C && command != "holddown"
statetype = S
physics = S

[State 120, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 120 + (statetype = C) + (statetype = A)*2 + var(41)

[State 120, PhysS]
type = StateTypeSet
trigger1 = time = 0 && statetype = S
physics = S

[State 120, PhysC]
type = StateTypeSet
trigger1 = time = 0 && statetype = C
physics = C

[State 120, PhysA]
type = StateTypeSet
trigger1 = time = 0 && statetype = A
physics = A

[State 120, ToGuarding]
type = ChangeState
trigger1 = animtime = 0
value = 130 + (statetype = C) + (statetype = A)*2

[State 120, StopGuard]
type = ChangeState
trigger1 = (command != "holdback" && command != "hold_w") || !inguarddist
value = 140

[Statedef 130]
type = S
physics = S

[State 130, Anim]
type = ChangeAnim
trigger1 = anim != (130 + var(41))
value = 130 + var(41)

[State 130, HiToLo]
type = ChangeState
trigger1 = command = "holddown"
value = 131

[State 130, StopGuard]
type = ChangeState
trigger1 = (command != "holdback" && command != "hold_w") || !inguarddist
value = 140

[Statedef 131]
type = C
physics = C

[State 131, Anim]
type = ChangeAnim
trigger1 = anim != (131 + var(41))
value = 131 + var(41)

[State 131, LoToHi]
type = ChangeState
trigger1 = command != "holddown"
value = 130

[State 131, StopGuard]
type = ChangeState
trigger1 = (command != "holdback" && command != "hold_w") || !inguarddist
value = 140

[Statedef 132]
type = A
physics = N

[State 132, Anim]
type = ChangeAnim
trigger1 = anim != (132 + var(41))
value = 132 + var(41)

[State 132, Grav]
type = VelAdd
trigger1 = 1
y = const(movement.yaccel)

[State 132, Land]
type = ChangeState
trigger1 = pos y >= 0 && vel y > 0
value = ifelse((command = "holdback" || command = "hold_w") && inguarddist, 130, 52)

[State 132, StopGuard]
type = ChangeState
trigger1 = (command != "holdback" && command != "hold_w") || !inguarddist
value = 140

[Statedef 140]
type = U
physics = U
ctrl = 1

[State 140, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 140 + (statetype = C) + (statetype = A)*2 + var(41)

[State 140, PhysS]
type = StateTypeSet
trigger1 = time = 0 && statetype = S
physics = S

[State 140, PhysC]
type = StateTypeSet
trigger1 = time = 0 && statetype = C
physics = C

[State 140, PhysA]
type = StateTypeSet
trigger1 = time = 0 && statetype = A
physics = A

[State 140, End]
type = ChangeState
trigger1 = animtime = 0
value = ifelse(statetype = A, 50, ifelse(statetype = C, 11, 0))
ctrl = 1

;--- Stand Guard Hit (Shaking 150 & Knockback 151 — Form-Locked!) ---
[Statedef 150]
type = S
movetype = H
physics = N
velset = 0,0

[State 150, Brace under ultimate]
type = EnvShake
trigger1 = time = 0 && (enemynear, var(52) > 0)
time = 16
freq = 92
ampl = -6
persistent = 0

[State 150, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 150 + var(41)

[State 150, HiToLo]
type = StateTypeSet
trigger1 = statetype = S && command = "holddown"
statetype = C
physics = C

[State 150, LoToHi]
type = StateTypeSet
trigger1 = statetype = C && command != "holddown"
statetype = S
physics = S

[State 150, ShakeOver]
type = ChangeState
trigger1 = hitshakeover
value = 151 + 2*(command = "holddown")

[Statedef 151]
type = S
movetype = H
physics = S

[State 151, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 150 + var(41)

[State 151, HitVel]
type = HitVelSet
trigger1 = time = 0
x = 1

[State 151, StopSlide]
type = VelSet
trigger1 = time = gethitvar(slidetime)
trigger2 = hitover
x = 0

[State 151, Ctrl]
type = CtrlSet
trigger1 = time = gethitvar(ctrltime)
value = 1

[State 151, HiToLo]
type = StateTypeSet
trigger1 = statetype = S && command = "holddown"
statetype = C
physics = C

[State 151, End]
type = ChangeState
trigger1 = hitover
value = 130
ctrl = 1

;--- Crouch Guard Hit (Shaking 152 & Knockback 153 — Form-Locked!) ---
[Statedef 152]
type = C
movetype = H
physics = N
velset = 0,0

[State 152, Anim]
type = ChangeAnim
trigger1 = 1
value = 151 + var(41)

[State 152, HiToLo]
type = StateTypeSet
trigger1 = statetype = S && command = "holddown"
statetype = C
physics = C

[State 152, LoToHi]
type = StateTypeSet
trigger1 = statetype = C && command != "holddown"
statetype = S
physics = S

[State 152, ShakeOver]
type = ChangeState
trigger1 = hitshakeover
value = 151 + 2*(command = "holddown")

[Statedef 153]
type = C
movetype = H
physics = C

[State 153, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 151 + var(41)

[State 153, HitVel]
type = HitVelSet
trigger1 = time = 0
x = 1

[State 153, StopSlide]
type = VelSet
trigger1 = time = gethitvar(slidetime)
trigger2 = hitover
x = 0

[State 153, Ctrl]
type = CtrlSet
trigger1 = time = gethitvar(ctrltime)
value = 1

[State 153, LoToHi]
type = StateTypeSet
trigger1 = statetype = C && command != "holddown"
statetype = S
physics = S

[State 153, End]
type = ChangeState
trigger1 = hitover
value = 131
ctrl = 1

;--- Air Guard Hit (Shaking 154 & Knockback 155 — Form-Locked!) ---
[Statedef 154]
type = A
movetype = H
physics = N
velset = 0,0

[State 154, Anim]
type = ChangeAnim
trigger1 = 1
value = 152 + var(41)

[State 154, ShakeOver]
type = ChangeState
trigger1 = hitshakeover
value = 155

[Statedef 155]
type = A
movetype = H
physics = N

[State 155, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 152 + var(41)

[State 155, HitVel]
type = HitVelSet
trigger1 = time = 0
x = 1
y = 1

[State 155, Ctrl]
type = CtrlSet
trigger1 = time = gethitvar(ctrltime)
value = 1

[State 155, Grav]
type = VelAdd
trigger1 = 1
y = const(movement.yaccel)

[State 155, Land]
type = ChangeState
trigger1 = pos y >= 0 && vel y > 0
value = ifelse((command = "holdback" || command = "hold_w") && inguarddist, 130, 52)

;--- Hold L2 Dedicated Guard Stance (blocks instantly via State 120 when attack approaches) ---
[Statedef 720]
type = S
movetype = I
physics = S
velset = 0,0
ctrl = 0

[State 720, CrouchType]
type = StateTypeSet
trigger1 = command = "holddown"
statetype = C
physics = C

[State 720, StandType]
type = StateTypeSet
trigger1 = command != "holddown"
statetype = S
physics = S

[State 720, AnimStand]
type = ChangeAnim
trigger1 = command != "holddown" && anim != (130 + var(41))
value = 130 + var(41)

[State 720, AnimCrouch]
type = ChangeAnim
trigger1 = command = "holddown" && anim != (131 + var(41))
value = 131 + var(41)

[State 720, BlockIncoming]
type = ChangeState
trigger1 = inguarddist
value = 120

[State 720, Release]
type = ChangeState
trigger1 = command != "hold_w"
value = ifelse(command = "holddown", 11, 0)
ctrl = 1

;--- L1 Instant Transmission / Z-Vanish Counter (State 740 — 250 Ki, Works Ground/Air/Flight & Chains Smoothly!) ---
[Statedef 740]
type = S
movetype = I
physics = N
anim = 740
velset = 0,0
ctrl = 0
poweradd = -250

[State 740, Consume read]
type = VarSet
trigger1 = time = 0
v = 21
value = 1

[State 740, One read per attack]
type = VarSet
trigger1 = time = 0 && (enemynear, var(52) > 0)
v = 54
value = 44

[State 740, Pass through]
type = PlayerPush
trigger1 = time < 6
value = 0

[State 740, AirTypeIfAir]
type = StateTypeSet
trigger1 = time = 0 && pos y < -10
statetype = A

[State 740, Invincible]
type = NotHitBy
trigger1 = time < 10
value = SCA

[State 740, VanishFreeze]
type = Pause
trigger1 = time = 1
time = 3
movetime = 1

[State 740, Flash]
type = Explod
trigger1 = time = 1 || time = 4
anim = 2030
pos = 0, 0
postype = p1
removetime = 8
scale = 1.0, 1.0
sprpriority = 4
trans = add
ownpal = 1

[State 740, Snd]
type = PlaySnd
trigger1 = time = 1
value = 0, 1

[State 740, AfterImage]
type = AfterImage
trigger1 = time = 1
time = 14
length = 6
palbright = 40,40,80
palcontrast = 180,180,255
trans = add

[State 740, TeleportBehindX]
type = PosAdd
trigger1 = time = 3
x = p2dist x + 135

[State 740, TeleportTrackY]
type = PosAdd
trigger1 = time = 3 && p2dist y < -35
y = p2dist y + 10

[State 740, FloorClamp]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 740, FaceOpponent]
type = Turn
trigger1 = time = 4 && p2dist x < 0

[State 740, End]
type = ChangeState
trigger1 = time >= 8
value = ifelse(pos y < -25, 755, 0)
ctrl = 1

; Early read. Stay tangible for the entire recovery.
[Statedef 769]
type = U
movetype = I
physics = N
velset = 0,0
anim = 768 + var(41)
ctrl = 0

[State 769, Consume L1]
type = VarSet
trigger1 = time = 0
v = 21
value = 1

[State 769, No second attempt]
type = VarSet
trigger1 = time = 0
v = 54
value = 55

[State 769, End]
type = ChangeState
trigger1 = time >= 15
value = ifelse(pos y < -25, 755, 0)
ctrl = 1

; Normal slip. No invulnerability against ultimate attacks.
[Statedef 768]
type = U
movetype = I
physics = N
velset = 0,0
anim = 768 + var(41)
ctrl = 0

[State 768, Consume L1]
type = VarSet
trigger1 = time = 0
v = 21
value = 1

[State 768, Lockout]
type = VarSet
trigger1 = time = 0
v = 54
value = 44

[State 768, Commit]
type = NotHitBy
trigger1 = time < 8
value = SCA, NA, SA, NP, SP, NT, ST
time = 1

; Let wide projectile tails clear the player after the strike window closes.
[State 768, Clear projectile tail]
type = NotHitBy
trigger1 = time = [8,11]
value = , NP, SP
time = 1

[State 768, Pass through]
type = PlayerPush
trigger1 = time < 8
value = 0

[State 768, Burst]
type = VelSet
trigger1 = time = 0
x = 42

[State 768, Wake]
type = AfterImage
trigger1 = time = 0
time = 9
length = 5
palbright = 38,45,80
trans = add

[State 768, Snap]
type = PlaySnd
trigger1 = time = 0
value = 0,1

[State 768, Plant]
type = VelSet
trigger1 = time = 8
x = 0

[State 768, Face]
type = Turn
trigger1 = time = 8 && p2dist x < 0

[State 768, Exposed recovery]
type = ChangeState
trigger1 = animtime = 0
value = ifelse(statetype = A, 50, 0)
ctrl = 1

[Statedef 765]
type = U
movetype = A
physics = N
anim = 765 + var(41)
velset = 0, 0
ctrl = 0

[State 765, Lock out repeated attempts]
type = VarSet
trigger1 = time = 0
v = 16
value = 40

[State 765, Redirect normal]
type = ReversalDef
trigger1 = time = [0, 2]
reversal.attr = SCA, NA
pausetime = 0, 0
sparkno = S2352
sparkxy = 0, -205
hitsound = 6, 0
p1stateno = 766
p2stateno = 767

[State 765, Recover]
type = ChangeState
trigger1 = time >= 11
value = ifelse(statetype = A, 50, 0)
ctrl = 1

[Statedef 766]
type = U
movetype = I
physics = N
anim = 766 + var(41)
velset = 0, 0
ctrl = 0

[State 766, Speed streak]
type = Explod
trigger1 = time = 0
anim = 2353
postype = p1
pos = -100, -174
sprpriority = -1
removetime = 6
removeongethit = 1
ownpal = 1

[State 766, Close for a punish]
type = VelSet
trigger1 = time < 5
x = max(0, min(__PUNISH_STEP__, (p2dist x - 130) * 0.3))

[State 766, Frame confirmed contact]
type = VarSet
trigger1 = time = 0
v = 11
value = 12
persistent = 0
ignorehitpause = 1

[State 766, Flash]
type = PalFX
trigger1 = time = 0
time = 5
add = 55, 170, 220

[State 766, Take the turn]
type = ChangeState
trigger1 = time >= 5
value = ifelse(statetype = A, 50, 0)
ctrl = 1

[Statedef 767]
type = U
movetype = H
physics = N
velset = -4, 0
ctrl = 0

[State 767, Recoil]
type = ChangeAnim
trigger1 = time = 0
value = 767 + var(41)

[State 767, Arrest drift]
type = VelMul
trigger1 = 1
x = 0.82

[State 767, Regain balance]
type = SelfState
trigger1 = time >= 15
value = ifelse(statetype = A, 50, 0)
ctrl = 1

;--- HOLD L1: Counter Breaker Stance (State 745 -> catches melee/throw via ReversalDef + deflects blasts!) ---
[Statedef 745]
type = S
movetype = A
physics = S
anim = 745
velset = 0,0
ctrl = 0

[State 745, MarkBreakerUsed]
type = VarSet
trigger1 = time = 0
v = 21
value = 1
ignorehitpause = 1

[State 745, ClearTapHoldArm]
type = VarSet
trigger1 = time = 0
v = 38
value = 0
ignorehitpause = 1

[State 745, ClearTapHoldWindow]
type = VarSet
trigger1 = time = 0
v = 36
value = 0
ignorehitpause = 1

[State 745, ParryChime]
type = PlaySnd
trigger1 = time = 0
value = 0, 1

[State 745, ParryGlow]
type = PalFX
trigger1 = time = 0 || time = 12 || time = 24
time = 12
add = 75, 55, 130
sinadd = 55, 55, 90, 12

[State 745, AuraRing]
type = Explod
trigger1 = time = 0 || time = 14
anim = 2030
pos = 0, 0
postype = p1
bindtime = -1
removetime = 14
scale = 0.95, 0.95
sprpriority = 3
ownpal = 1
removeongethit = 1

[State 745, CounterBreakerReversal]
type = ReversalDef
trigger1 = time = [0, 24]
reversal.attr = SCA, NA, SA, NT, ST
pausetime = 16, 22
sparkno = 3
sparkxy = 25, -210
hitsound = 5, 4
p1stateno = 746
p2stateno = 747

[State 745, ReleaseOrTimeout]
type = ChangeState
trigger1 = time >= 26
trigger2 = time >= 12 && command != "hold_d"
value = 0
ctrl = 1

;--- Tap-Then-Hold L1 at Mid/Far Range: DBZ SMALL KI BLAST DEFLECTION SLAP (0 Ki — swats incoming Ki Blasts away!) ---
[Statedef 749]
type = S
movetype = I
physics = S
anim = 746
velset = 0, 0
ctrl = 0

; Latch var(21)=1 & clear var(38) immediately so staying on L1 does NOTHING after this deflection!
[State 749, MarkL1Used]
type = VarSet
trigger1 = time = 0
v = 21
value = 1
ignorehitpause = 1

[State 749, ClearTapHoldArm]
type = VarSet
trigger1 = time = 0
v = 38
value = 0
ignorehitpause = 1

[State 749, ClearTapHoldWindow]
type = VarSet
trigger1 = time = 0
v = 36
value = 0
ignorehitpause = 1

[State 749, DeflectSnd]
type = PlaySnd
trigger1 = time = 1
value = 0, 2

[State 749, DeflectGlow]
type = PalFX
trigger1 = time = 0
time = 12
add = 40, 85, 130

[State 749, DeflectSwatSpark]
type = Explod
trigger1 = time = 2
anim = 2310
pos = 78, -205
postype = p1
removetime = 8
scale = 0.68, 0.68
sprpriority = 5
trans = add
ownpal = 1

; Deflects incoming Normal/Special Ki Blasts (NP, SP) cleanly into 746 Shockwave + Ki Bonus!
[State 749, SmallKiBlastDeflect]
type = HitOverride
trigger1 = time = [0, 20]
attr = SCA, NP, SP
stateno = 746
time = 1

[State 749, EndDeflect]
type = ChangeState
trigger1 = time >= 22
value = 0
ctrl = 1

;===========================================================================
; PHASE 2.6c AUTHENTIC XENOVERSE DBZ GRAPPLE / THROW SYSTEM (Square + Cross -> 800 / 810 / 820)
;   - Universal State 800: Clear hands-reaching-out grapple lunge [pose 19] at ANY distance;
;     close-grab active window (frames 4..10) + punishable 24-frame whiff recovery if enemy is out of range!
;   - Teen Gohan (810):    Xenoverse Collar Clinch -> Gut Knee Strike [pose 20] -> Explosive Two-Handed Hurl [pose 21]!
;   - Vegeta (810):        Xenoverse Saiyan Prince One-Handed Collar Chokehold Lift [pose 20] -> Point-Blank Gut Blast [pose 21]!
;===========================================================================
[Statedef 800]
type = S
movetype = A
physics = S
juggle = 0
velset = 7.5, 0
ctrl = 0
anim = 800

[State 800, GrabWhooshSnd]
type = PlaySnd
trigger1 = time = 3
value = 0, 1

[State 800, GrabStepBrake]
type = VelSet
trigger1 = time = 5
x = 0

[State 800, GrappleAttempt]
type = HitDef
trigger1 = Time = 0
attr = S, NT
hitflag = M-
priority = 2, Miss
sparkno = -1
sprpriority = 1
p1facing = ifelse(command = "holdback", -1, 1)
p2facing = 1
p1stateno = 810
p2stateno = 820
fall = 1

[State 800, EndWhiff]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

;--- DBZ Xenoverse Grapple Execution (P1 — Gohan Clinch Knee -> Hurl / Vegeta Collar Lift -> Point-Blank Gut Blast!) ---
[Statedef 810]
type = S
movetype = A
physics = N
anim = 810
velset = 0, 0
poweradd = 80

[State 810, Invuln]
type = NotHitBy
trigger1 = 1
value = SCA

[State 810, GrabLatchSnd]
type = PlaySnd
trigger1 = time = 0
value = 0, 3

; Phase 1 (time 0..7): Hands visibly latched onto opponent's collar/shoulders [pose 19]
[State 810, ClinchBind1]
type = TargetBind
trigger1 = time = [0, 7]
pos = 82, -10

; Phase 2 (time 8..19): Gohan close-range rising Knee Strike [pose 20] / Vegeta Collar Chokehold Lift [pose 20]
[State 810, SignatureSetupBind2]
type = TargetBind
trigger1 = time = [8, 19]
pos = ifelse(var(43) = 5, 92, 76), ifelse(var(43) = 5, -56, -24)

; Gohan Xenoverse Knee Strike hit feedback at time = 10
[State 810, GohanKneeHitSnd]
type = PlaySnd
trigger1 = var(43) != 5 && time = 10
value = 5, 2

[State 810, GohanKneeShake]
type = EnvShake
trigger1 = var(43) != 5 && time = 10
time = 8
ampl = -7
freq = 90

[State 810, GohanKneeDmg]
type = TargetLifeAdd
trigger1 = var(43) != 5 && time = 10
value = -40
kill = 0

; Vegeta Chokehold Ki-Charge Spark in free hand at time = 10
[State 810, VegetaChargeSpark]
type = Explod
trigger1 = var(43) = 5 && time = 10
anim = 2070
pos = -42, -145
postype = p1
removetime = 10
scale = 0.34, 0.34
sprpriority = 5
trans = add
ownpal = 1

; Phase 3 (time 20..22): Release/Detonation contact bind [pose 21]
[State 810, ReleaseBind3]
type = TargetBind
trigger1 = time = [20, 22]
pos = ifelse(var(43) = 5, 108, 112), ifelse(var(43) = 5, -36, -54)

[State 810, FinishImpactSnd]
type = PlaySnd
trigger1 = time = 21
value = 5, 4

[State 810, FinishImpactShake]
type = EnvShake
trigger1 = time = 21
time = 18
ampl = -12
freq = 98

; Vegeta Xenoverse Point-Blank Open-Palm Gut Blast Explosion!
[State 810, VegetaGutBlastExplod]
type = Explod
trigger1 = var(43) = 5 && time = 21
anim = 2320
pos = 112, -195
postype = p1
removetime = 15
scale = 1.50, 1.50
sprpriority = 6
trans = add
ownpal = 1

[State 810, VegetaBlastFlash]
type = PalFX
trigger1 = var(43) = 5 && time = 21
time = 8
add = 95, 25, 130

; Gohan Xenoverse Explosive Two-Handed Hurl Shockwave & Dust Burst!
[State 810, GohanHurlBurst]
type = Explod
trigger1 = var(43) != 5 && time = 21
anim = 2320
pos = 104, -185
postype = p1
removetime = 10
scale = 0.85, 0.85
sprpriority = 5
trans = add
ownpal = 1

[State 810, GohanHurlRocks]
type = Explod
trigger1 = var(43) != 5 && time = 21
anim = 2302
pos = 95, -10
postype = p1
vel = 8, -10
accel = 0, 0.72
removetime = 24
sprpriority = 4
ownpal = 1

[State 810, GrappleFinishDamage]
type = TargetLifeAdd
trigger1 = time = 21
value = ifelse(var(43) = 5, -125, -80)

[State 810, EndThrow]
type = ChangeState
trigger1 = time >= 40
value = 0
ctrl = 1

;--- DBZ Grapple Victim State (P2 — Clean Floor-Safe Xenoverse Launch!) ---
[Statedef 820]
type = A
movetype = H
physics = N
velset = 0, 0

[State 820, Anim]
type = ChangeAnim2
trigger1 = time = 0
value = 820

[State 820, LaunchAway]
type = VelSet
trigger1 = time = 23
x = -15.5
y = -11.5

[State 820, ExitToFall]
type = SelfState
trigger1 = time >= 24
value = 5050

;--- Counter Breaker Success Burst (Player 1 recovers fast in 10 frames!) ---
[Statedef 746]
type = S
movetype = I
physics = S
anim = 746
velset = 0,0
ctrl = 0
poweradd = 120

[State 746, Invuln]
type = NotHitBy
trigger1 = time < 10
value = SCA, NA, SA, NP, SP, NT, ST

[State 746, SuperFlash]
type = Pause
trigger1 = time = 0
time = 10
movetime = 4

[State 746, BurstSnd]
type = PlaySnd
trigger1 = time = 0
value = 0, 4

[State 746, Shake]
type = EnvShake
trigger1 = time = 0
time = 16
ampl = -9
freq = 90

[State 746, BurstGlow]
type = PalFX
trigger1 = time = 0
time = 10
add = 140, 120, 60

[State 746, Shockwave]
type = Explod
trigger1 = time = 0
anim = 2030
pos = 0, 0
postype = p1
removetime = 12
scale = 1.45, 1.45
sprpriority = 4
ownpal = 1

[State 746, ReadyToCombo]
type = ChangeState
trigger1 = time >= 10
value = 0
ctrl = 1

;--- Counter Breaker Victim State (Opponent stunned wide open for 70 frames -> multi-combo window!) ---
[Statedef 747]
type = S
movetype = H
physics = N
velset = -3.5, 0
ctrl = 0

[State 747, DizzyAnim]
type = ChangeAnim
trigger1 = time = 0
value = ifelse(SelfAnimExist(5300), 5300, 5000)

[State 747, AirDrop]
type = VelAdd
trigger1 = pos y < 0
y = 0.85

[State 747, LandFloor]
type = PosSet
trigger1 = pos y >= 0
y = 0

[State 747, StopY]
type = VelSet
trigger1 = pos y >= 0
y = 0

[State 747, Friction]
type = VelMul
trigger1 = time >= 6
x = 0.84

[State 747, StunPulse]
type = PalFX
trigger1 = time % 14 = 0
time = 7
add = 110, 90, 20

[State 747, Recover]
type = SelfState
trigger1 = time >= 70
value = 0
ctrl = 1

;--- Hold R2 to Charge Ki (Budokai / Hyper DBZ style) ---
[Statedef 730]
type = S
movetype = I
physics = S
anim = 730
velset = 0,0
ctrl = 0

[State 730, PlaySnd]
type = PlaySnd
trigger1 = time = 1
value = 0, 3

[State 730, Aura Explod]
type = Explod
trigger1 = time = 1 || (time > 1 && time % 9 = 0)
anim = ifelse(var(43) = 5 && var(40) = 3, 2041, ifelse(var(43) = 5 && var(40) = 4, 2042, ifelse(var(43) = 5 && var(40) = 5, 2043, 2030)))
ID = 7300
pos = 0, 8
postype = p1
bindtime = -1
removetime = 10
scale = 1.18, 1.18
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

[State 730, ChargeGroundRipple]
type = Explod
trigger1 = time = 1 || (time > 1 && time % 11 = 0)
anim = 2330
pos = 0, 4
postype = p1
bindtime = 1
removetime = 13
scale = 1.05, 1.05
sprpriority = -2
trans = add
ownpal = 1
removeongethit = 1

[State 730, BudokaiEyeFlashCharge]
type = Explod
trigger1 = time = 14
anim = 2410 + ifelse(var(40) >= 5, 4, ifelse(var(40) = 4, 3, ifelse(var(40) = 3, 2, ifelse(var(40) >= 1, 1, 0))))
ID = 3510
pos = 0, -215
postype = p1
bindtime = -1
removetime = 22
scale = 0.78, 0.78
ontop = 1
ownpal = 1
removeongethit = 1

[State 730, PowerAdd]
type = PowerAdd
trigger1 = time >= 2
value = 16

[State 730, Shake]
type = EnvShake
trigger1 = time % 12 = 1
time = 10
ampl = -3
freq = 75

[State 730, End]
type = ChangeState
trigger1 = command != "hold_c"
trigger2 = power >= powermax
value = 0
ctrl = 1

;--- Mid-Air / Flight Hover Ki Charge (State 731 — Hold R2 in Mid-Air or Flight to power up authentically in the sky!) ---
[Statedef 731]
type = A
movetype = I
physics = N
anim = 730
velset = 0, 0
ctrl = 0

[State 731, AddPower]
type = PowerAdd
trigger1 = 1
value = 16

[State 731, ChargeSnd]
type = PlaySnd
trigger1 = time = 1 || (time > 1 && time % 28 = 0)
value = 0, 4

[State 731, HoverDrift]
type = VelSet
trigger1 = 1
x = 0
y = ifelse((time % 20) < 10, -0.35, 0.35)

[State 731, FloorClamp]
type = PosSet
trigger1 = pos y > -8
y = -8

[State 731, AuraGlow]
type = PalFX
trigger1 = time % 10 = 0
time = 8
add = 45, 55, 85

[State 731, BudokaiEyeFlashCharge]
type = Explod
trigger1 = time = 14
anim = 2410 + ifelse(var(40) >= 5, 4, ifelse(var(40) = 4, 3, ifelse(var(40) = 3, 2, ifelse(var(40) >= 1, 1, 0))))
ID = 3510
pos = 0, -215
postype = p1
bindtime = -1
removetime = 20
scale = 0.84, 0.84
ontop = 1
ownpal = 1
removeongethit = 1

[State 731, AirChargeAura]
type = Explod
trigger1 = time = 1 || time % 10 = 0
anim = ifelse(var(43) = 5 && var(40) = 3, 2041, ifelse(var(43) = 5 && var(40) = 4, 2042, ifelse(var(43) = 5 && var(40) = 5, 2043, 2030)))
pos = 0, 10
postype = p1
bindtime = -1
removetime = 11
scale = 1.20, 1.20
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

[State 731, AirChargeLightning]
type = Explod
trigger1 = (var(40) = 2 || var(40) = 5) && (time % 14 = 2)
anim = ifelse(var(40) = 5, 2044, 2040)
pos = 0, 0
postype = p1
bindtime = -1
removetime = 12
scale = 1.12, 1.12
sprpriority = 3
trans = add
ownpal = 1
removeongethit = 1

[State 731, StopHoverCharge]
type = ChangeState
trigger1 = command != "hold_c"
trigger2 = power >= powermax
value = ifelse(pos y < -25, 755, 50)
ctrl = 1

;--- Ki Blast (Circle / b) ---
[Statedef 1105]
type = S
movetype = A
physics = S
anim = 1100
velset = 0,0
ctrl = 0
poweradd = 25

[State 1105, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 2

[State 1105, Projectile]
type = Projectile
trigger1 = animelem = 2
ProjID = 2000
projanim = 2000
projhitanim = -1
projremanim = -1
projscale = 1.0, 1.0
projremove = 1
projremovetime = 55
velocity = 24, 0
offset = 145, -205
attr = S, SP
damage = 48, 8
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 2
sparkxy = 0, 0
hitsound = 5, 2
guardsound = 6, 0
ground.type = High
ground.slidetime = 14
ground.hittime = 16
ground.velocity = -10
air.velocity = -8, -6

[State 1105, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- TAP R1: Hard Ki Blast (250+ Power — fast 2-hit knockback energy blast) ---
[Statedef 1115]
type = S
movetype = A
physics = S
anim = 1110
velset = 0,0
ctrl = 0
poweradd = -250

[State 1115, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1115, Shake]
type = EnvShake
trigger1 = animelem = 2
time = 10
ampl = -5

[State 1115, Projectile]
type = Projectile
trigger1 = animelem = 2
ProjID = 2010
projanim = 2010
projhitanim = -1
projremanim = -1
projscale = 1.05, 1.05
projremove = 1
projremovetime = 65
projhits = 2
projmisstime = 4
velocity = 28, 0
offset = 155, -205
attr = S, SP
damage = 64, 12
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 12
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 22
ground.velocity = -18, -7
air.velocity = -16, -8
fall = 1
fall.recover = 0

[State 1115, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- R1 + Circle / R1 + Triangle (Character-Specific Phase 2 States injected below) ---
__CHAR_PHASE2_STATES__

;===========================================================================
; M4.3 VIDEO #13 MID-AIR TAP-R1 KI BARRAGE (Shared 250 Ki Air Hard Ki Blast)
;===========================================================================
[Statedef 1117]
type = A
movetype = A
physics = N
anim = 1106
velset = -2.0, -1.8
ctrl = 0
poweradd = -250

[State 1117, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1117, Snd]
type = PlaySnd
trigger1 = time = 3 || time = 9 || time = 15
value = 0, 2

[State 1117, BarrageBlast1]
type = Projectile
trigger1 = time = 3
ProjID = 2015
projanim = 2000
projhitanim = 2320
projremanim = 2320
projscale = 1.15, 1.15
projremove = 1
projremovetime = 55
velocity = 22, 13
offset = 120, -175
attr = A, SP
damage = 34, 6
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 2
hitsound = 5, 3
guardsound = 6, 0
ground.type = High
ground.slidetime = 16
ground.hittime = 20
ground.velocity = -6, -7
air.velocity = -6, -8

[State 1117, BarrageBlast2]
type = Projectile
trigger1 = time = 9
ProjID = 2016
projanim = 2000
projhitanim = 2320
projremanim = 2320
projscale = 1.20, 1.20
projremove = 1
projremovetime = 55
velocity = 24, 9
offset = 135, -185
attr = A, SP
damage = 34, 6
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 2
hitsound = 5, 3
guardsound = 6, 0
ground.type = High
ground.slidetime = 16
ground.hittime = 20
ground.velocity = -7, -8
air.velocity = -7, -9

[State 1117, BarrageBlast3]
type = Projectile
trigger1 = time = 15
ProjID = 2017
projanim = 2010
projhitanim = 2320
projremanim = 2320
projscale = 0.85, 0.85
projremove = 1
projremovetime = 60
velocity = 26, 11
offset = 130, -180
attr = A, SP
damage = 44, 8
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 12
sparkno = 3
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 22
ground.velocity = -12, -10
air.velocity = -12, -10
fall = 1
fall.recover = 0

[State 1117, AirExplosionFX]
type = Explod
trigger1 = time = 16
anim = 2320
pos = 145, -175
postype = p1
removetime = 11
scale = 0.78, 0.78
sprpriority = 5
trans = add
ownpal = 1

[State 1117, EndToFlightOrFall]
type = ChangeState
trigger1 = time >= 24
value = ifelse(pos y < -35, 755, 50)
ctrl = 1

; --- PHASE 3: CHARACTER-OWNED CINEMATIC ULTIMATES LIVE IN FIGHTER-SPECIFIC BLOCKS BELOW (Zero shared generic 3060/3065 placeholders!) ---

;===========================================================================
; M4.2 STICKY FREESTYLE MvC / FIGHTERZ NORMALS (200/205/208/230/210/215 + HOLD-TRIANGLE DIG-IN 218!)
;   - Magnetic forward step-in + tight low pushback + layered haptic hitstop/shake/flash
;   - Zero whiff gaps across L->L->H, L->H->L, H->L, H->H->L, K->L->H & Square->Square->Hold Triangle!
;===========================================================================
[Statedef 205]
type = S
movetype = A
physics = S
juggle = 1
velset = 0, 0
ctrl = 0
anim = 205 + var(41)
poweradd = 34

[State 205, MagnetStep]
type = VelSet
trigger1 = time = 0
x = ifelse(p2bodydist x > 22, __STEP_205__, 3.0)

[State 205, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 1

[State 205, HapticShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 6
ampl = -3
freq = 100
ignorehitpause = 1

[State 205, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = S, NA
damage = 36, 0
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 5, 6
guard.pausetime = 4, 4
guard.hittime = 8
guard.ctrltime = 8
guard.velocity = -10
sparkno = S2350
guard.sparkno = S2352
sparkxy = -10, -205
hitsound = 5, 1
guardsound = 6, 0
ground.type = Low
ground.slidetime = 16
ground.hittime = 12
ground.velocity = -2.8
air.velocity = -3.8, -11.5
forcenofall = 1

[State 205, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

[Statedef 208]
type = S
movetype = A
physics = S
juggle = 2
velset = 0, 0
ctrl = 0
anim = 208 + var(41)
poweradd = 44

[State 208, MagnetStep]
type = VelSet
trigger1 = time = 0
x = ifelse(p2bodydist x > 14, 12.0, 5.5)

[State 208, AfterImage]
type = AfterImage
trigger1 = time = 1
time = 12
length = 5
trans = add

[State 208, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 2

[State 208, Shake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 8
ampl = -5
freq = 105
ignorehitpause = 1

[State 208, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = S, NA
damage = 48, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 7, 9
guard.pausetime = 4, 4
guard.hittime = 9
guard.ctrltime = 9
guard.velocity = -12
sparkno = S2350
guard.sparkno = S2352
sparkxy = -10, -210
hitsound = 5, 2
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 14
ground.velocity = -3.8
air.velocity = -4.8, -12.5
forcenofall = 1

[State 208, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Mid-Air Forward Air Dash (Double-Tap Forward in Air!) ---
[Statedef 102]
type = A
movetype = I
physics = N
anim = 102 + var(41)
velset = __AIR_DASH__, -2.0
ctrl = 0

[State 102, Snd]
type = PlaySnd
trigger1 = time = 0
value = 0, 1

[State 102, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 7
length = 3
palbright = 40, 40, 75
trans = add

[State 102, AirCtrl]
type = CtrlSet
trigger1 = time >= 3
value = 1

[State 102, Spend aerial step]
type = VarSet
trigger1 = time = 0
v = 10
value = 1

[State 102, Ease out]
type = VelMul
trigger1 = time >= 4
x = 0.79

[State 102, Weight returns]
type = VelAdd
trigger1 = time >= 4
y = 0.74

[State 102, EndToHoverOrFall]
type = ChangeState
trigger1 = time >= 10
value = 50
ctrl = 1

;--- Mid-Air Back Air Dash (Double-Tap Back in Air!) ---
[Statedef 107]
type = A
movetype = I
physics = N
anim = 107 + var(41)
velset = -23.0, -1.6
ctrl = 0

[State 107, Snd]
type = PlaySnd
trigger1 = time = 0
value = 0, 1

[State 107, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 7
length = 3
trans = add

[State 107, AirCtrl]
type = CtrlSet
trigger1 = time >= 3
value = 1

[State 107, Spend aerial step]
type = VarSet
trigger1 = time = 0
v = 10
value = 1

[State 107, Ease out]
type = VelMul
trigger1 = time >= 4
x = 0.79

[State 107, Weight returns]
type = VelAdd
trigger1 = time >= 4
y = 0.74

[State 107, End]
type = ChangeState
trigger1 = time >= 9
value = 50
ctrl = 1

;--- HOMING Z-SUPER DASH (Square + Triangle: Blasts straight toward opponent on ground OR high in sky!) ---
[Statedef 750]
type = A
movetype = A
physics = N
anim = 750
velset = 0, 0
ctrl = 0
poweradd = 25

[State 750, Snd]
type = PlaySnd
trigger1 = time = 0
value = 0, 3

[State 750, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 24
length = 8
palbright = 65, 65, 95
trans = add

[State 750, DashAura]
type = Explod
trigger1 = time = 0 || time = 10
anim = ifelse(var(43) = 5 && var(40) = 3, 2041, ifelse(var(43) = 5 && var(40) = 4, 2042, ifelse(var(43) = 5 && var(40) = 5, 2043, 2030)))
pos = 0, 10
postype = p1
bindtime = -1
removetime = 11
scale = 1.05, 1.05
sprpriority = -1
trans = add
ownpal = 1

[State 750, HomingVelocity]
type = VelSet
trigger1 = time = [1, 22]
x = ifelse(p2dist x >= -20, 24.5, -24.5)
y = ifelse(p2dist y < -35, -13.5, ifelse(p2dist y > 40, 12.5, ifelse(pos y > -20, -2.5, 0)))

[State 750, FloorGuard]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 750, SuperDashHit]
type = HitDef
trigger1 = time = [1, 22] && !movecontact
attr = A, SA
damage = 42, 4
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 10, 14
sparkno = 2
sparkxy = -10, -180
hitsound = 5, 2
guardsound = 6, 0
ground.type = High
ground.slidetime = 16
ground.hittime = 22
ground.velocity = -4.0, -10.5
air.velocity = -3.5, -11.5
fall = 0

[State 750, FollowUpOnHit]
type = ChangeState
trigger1 = movecontact
value = ifelse(pos y < -25, 755, 0)
ctrl = 1

[State 750, EndDash]
type = ChangeState
trigger1 = time >= 24
value = ifelse(pos y < -25, 755, 0)
ctrl = 1

;--- SKY-DASH ASCENT (Up + Square + Triangle: Blasts high into the sky & enters 8-Way DBZ Flight!) ---
[Statedef 754]
type = A
movetype = I
physics = N
anim = 754
velset = 4.0, -21.0
ctrl = 0

[State 754, LaunchCrater]
type = Explod
trigger1 = time = 0 && pos y >= -15
anim = 2300
pos = 0, 0
postype = p1
removetime = 160
sprpriority = -3
ownpal = 1

[State 754, LaunchRocks]
type = Explod
trigger1 = time = 0 && pos y >= -15
anim = 2302
pos = -20, -6
postype = p1
vel = -6, -10
accel = 0, 0.72
removetime = 28
sprpriority = 4
ownpal = 1

[State 754, Snd]
type = PlaySnd
trigger1 = time = 0
value = 0, 3

[State 754, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 16
length = 6
palbright = 45, 55, 95
trans = add

[State 754, EnterFlight]
type = ChangeState
trigger1 = time >= 12 || pos y <= -380
value = 755
ctrl = 1

;--- FREE 8-WAY DBZ FLIGHT / HOVER MODE (State 755 — Fast, smooth, weightless sky control!) ---
[Statedef 755]
type = A
movetype = I
physics = N
velset = 0, 0
ctrl = 1

[State 755, FlightAnim]
type = ChangeAnim
trigger1 = anim != var(41) + ifelse(vel x > 6, 756, ifelse(vel x < -6, 757, 755))
value = var(41) + ifelse(vel x > 6, 756, ifelse(vel x < -6, 757, 755))

[State 755, AutoFace]
type = Turn
trigger1 = p2dist x < -25

[State 755, FlightAura]
type = Explod
trigger1 = time = 0 || (time > 0 && time % 15 = 0)
anim = ifelse(var(43) = 5 && var(40) = 3, 2041, ifelse(var(43) = 5 && var(40) = 4, 2042, ifelse(var(43) = 5 && var(40) = 5, 2043, 2030)))
pos = 0, 18
postype = p1
bindtime = -1
removetime = 16
scale = 0.88, 0.88
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

[State 755, MoveX]
type = VelSet
trigger1 = 1
x = vel x * 0.52 + ifelse(command = "holdfwd", 8.4, ifelse(command = "holdback", -7.44, 0))

[State 755, MoveY]
type = VelSet
trigger1 = 1
y = vel y * 0.48 + ifelse(command = "holdup" && pos y > -435, -7.54, ifelse(command = "holddown", 8.06, 0))

[State 755, CeilingClamp]
type = PosSet
trigger1 = pos y < -435
y = -435

[State 755, TouchdownLand]
type = PosSet
trigger1 = pos y >= 0
y = 0

[State 755, LandToStand]
type = ChangeState
trigger1 = pos y >= 0
value = 0
ctrl = 1

[State 755, DropOutWithL2]
type = ChangeState
trigger1 = time >= 10 && command = "hold_w"
value = 50
ctrl = 1

; Challenge uses the current pose bank. No armor or freeze during a taunt.
[Statedef 795]
type = S
movetype = I
physics = S
ctrl = 0
anim = 195 + var(41)
velset = 0,0

[State 795, Recover]
type = ChangeState
trigger1 = animtime = 0 || time >= 34
value = 0
ctrl = 1

;--- Aerial Soft Ki Blast (Circle in Mid-Air or Flight!) ---
[Statedef 1106]
type = A
movetype = A
physics = N
anim = 1106
velset = -2.0, -1.0
ctrl = 0
poweradd = 22

[State 1106, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 2

[State 1106, AirProjectile]
type = Projectile
trigger1 = animelem = 2
ProjID = 2000
projanim = 2000
projhitanim = -1
projremanim = -1
projscale = 1.0, 1.0
projremove = 1
projremovetime = 55
velocity = 24, ifelse(p2dist y > 60, 7, 0)
offset = 125, -185
attr = A, SP
damage = 42, 6
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 2
hitsound = 5, 2
guardsound = 6, 0
ground.type = High
ground.slidetime = 14
ground.hittime = 16
ground.velocity = -9
air.velocity = -7, -6

[State 1106, EndBackToFlight]
type = ChangeState
trigger1 = animtime = 0
value = ifelse(pos y < -25, 755, 0)
ctrl = 1

;===========================================================================
; M3 STICKY / ADAPTIVE WARRIOR NORMALS (MvC2 x FighterZ x Sparking Zero Feel!)
;   Tight pushback, generous hit-confirm hitstun, heavy dig-in hitstop + micro-shake,
;   true vertical Launcher (410), Super-Jump Air Chase (605), and Ground-Slam Air Spike (610)!
;===========================================================================
[Statedef 200]
type = S
movetype = A
physics = S
juggle = 1
velset = 0, 0
ctrl = 0
anim = 200 + var(41)
poweradd = 28

[State 200, MagnetStep]
type = VelSet
trigger1 = time = 0
x = ifelse(p2bodydist x > 22, __STEP_200__, 3.0)

[State 200, Carry dash into the plant]
type = VelAdd
trigger1 = time = 0 && (prevstateno = 100 || prevstateno = 101) && p2bodydist x > 40
x = min(var(9) * __CARRY__, (p2bodydist x - 40) * 0.18)

[State 200, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 0

[State 200, HapticShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 5
ampl = -3
freq = 100
ignorehitpause = 1

[State 200, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = S, NA
damage = 30, 0
animtype = Light
guardflag = MA
hitflag = MAF
pausetime = 4, 5
guard.pausetime = 4, 4
guard.hittime = 7
guard.ctrltime = 7
guard.velocity = -9
sparkno = S2350
guard.sparkno = S2352
sparkxy = -10, -220
hitsound = 5, 0
guardsound = 6, 0
ground.type = High
ground.slidetime = 14
ground.hittime = 12
ground.velocity = -2.4
air.velocity = -3.8, -10.5
forcenofall = 1

[State 200, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

[Statedef 230]
type = S
movetype = A
physics = S
juggle = 2
velset = 0, 0
ctrl = 0
anim = ifelse(prevstateno = 230, 229, 230) + var(41)
poweradd = 36

[State 230, Reopen on a precisely timed second kick]
type = VarSet
trigger1 = time = 0 && var(14) = 2
v = 35
value = 0

[State 230, Spend link]
type = VarSet
trigger1 = time = 0 && var(14) = 2
v = 14
value = 1

[State 230, MagnetStep]
type = VelSet
trigger1 = time = 0
x = ifelse(p2bodydist x > 14, 10.5, 4.5)

[State 230, Carry dash into the plant]
type = VelAdd
trigger1 = time = 0 && (prevstateno = 100 || prevstateno = 101) && p2bodydist x > 40
x = min(var(9) * __CARRY__, (p2bodydist x - 40) * 0.18)

[State 230, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 1

[State 230, HapticShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 7
ampl = -5
freq = 105
ignorehitpause = 1

[State 230, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = S, NA
damage = 44, 0
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 6, 7
guard.pausetime = 4, 4
guard.hittime = 8
guard.ctrltime = 8
guard.velocity = -10
sparkno = S2350
guard.sparkno = S2352
sparkxy = -10, -195
hitsound = 5, 1
guardsound = 6, 0
ground.type = Low
ground.slidetime = 16
ground.hittime = 12
ground.velocity = -3.4
air.velocity = -4.5, -11.5
forcenofall = 1

[State 230, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

[Statedef 210]
type = S
movetype = A
physics = S
juggle = 3
velset = 0, 0
ctrl = 0
anim = 210 + var(41)
poweradd = 58

[State 210, MagnetStep]
type = VelSet
trigger1 = time = 0
x = ifelse(p2bodydist x > 22, __STEP_210__, 3.0)

[State 210, Carry dash into the plant]
type = VelAdd
trigger1 = time = 0 && (prevstateno = 100 || prevstateno = 101) && p2bodydist x > 40
x = min(var(9) * __CARRY__, (p2bodydist x - 40) * 0.18)

[State 210, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 2

[State 210, HeavyShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 11
ampl = -8
freq = 105
ignorehitpause = 1

[State 210, HitDef]
type = HitDef
trigger1 = animelem = 3
attr = S, NA
damage = 68, 4
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 8, 10
guard.pausetime = 4, 4
guard.hittime = 10
guard.ctrltime = 10
guard.velocity = -13
sparkno = S2351
guard.sparkno = S2352
sparkxy = -10, -210
hitsound = 5, 2
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 16
ground.velocity = -4.2
air.velocity = -5.5, -13.0
forcenofall = 1

[State 210, Recover faster on contact]
type = ChangeState
trigger1 = movecontact && time >= 22
value = 0
ctrl = 1

[State 210, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- M4.2 HEAVY 2 (Triangle -> Triangle: Crushing Elbow Gut-Buster — cancels into Light / Kick / Dig-In / Launcher!) ---
[Statedef 215]
type = S
movetype = A
physics = S
juggle = 3
velset = 0, 0
ctrl = 0
anim = 215 + var(41)
poweradd = 62

[State 215, MagnetStep]
type = VelSet
trigger1 = time = 0
x = ifelse(p2bodydist x > 22, __STEP_215__, 3.0)

[State 215, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 14
length = 6
palbright = 40, 30, 20
trans = add

[State 215, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 2

[State 215, Pressure exertion]
type = PlaySnd
trigger1 = animelem = 2
value = 9500, 0
channel = 3
volumescale = 72

[State 215, HapticShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 13
ampl = -9
freq = 110
ignorehitpause = 1

[State 215, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = S, NA
damage = 74, 5
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 10, 12
guard.pausetime = 4, 4
guard.hittime = 9
guard.ctrltime = 9
guard.velocity = -18
sparkno = S2351
guard.sparkno = S2352
sparkxy = -10, -200
hitsound = 5, 3
guardsound = 6, 0
ground.type = Low
ground.slidetime = 22
ground.hittime = 16
ground.velocity = -3.8
air.velocity = -5.0, -13.5
forcenofall = 1

[State 215, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- M4.2 HOLD-TRIANGLE HEAVY STICKY DIG-IN (Square->Square->Hold Triangle: Bone-Crunching Stomach Dig-In!) ---
[Statedef 218]
type = S
movetype = A
physics = S
juggle = 3
velset = 0, 0
ctrl = 0
anim = 218 + var(41)
poweradd = 78

[State 218, MagnetLunge]
type = VelSet
trigger1 = time = 0 || time = 4
x = ifelse(p2bodydist x > 12, 14.5, 6.0)

[State 218, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 18
length = 7
palbright = 70, 45, 20
trans = add

[State 218, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 218, HapticMegaCrunch]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 16
ampl = -11
freq = 115
ignorehitpause = 1

[State 218, DigInHitDef]
type = HitDef
trigger1 = animelem = 3
attr = S, NA
damage = 88, 8
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 12, 14
guard.pausetime = 4, 4
guard.hittime = 10
guard.ctrltime = 10
guard.velocity = -20
sparkno = S2351
guard.sparkno = S2352
sparkxy = -10, -205
hitsound = 5, 4
guardsound = 6, 0
ground.type = Low
ground.slidetime = 24
ground.hittime = 18
ground.velocity = -1.4
air.velocity = -2.5, -14.0
palfx.time = 10
palfx.add = 120, 80, 40
forcenofall = 1

[State 218, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

; Timed step-through uses a short forward burst and a fresh cancel budget.
[Statedef 225]
type = S
movetype = A
physics = S
anim = 225 + var(41)
ctrl = 0
velset = 0, 0
juggle = 2

[State 225, Spend link]
type = VarSet
trigger1 = time = 0
v = 14
value = 1

[State 225, Speed streak]
type = Explod
trigger1 = time = 0
anim = 2353
postype = p1
pos = -100, -174
sprpriority = -1
removetime = 6
removeongethit = 1
ownpal = 1

[State 225, Reopen chain]
type = VarSet
trigger1 = time = 0
v = 35
value = 0

[State 225, Drive]
type = VelSet
trigger1 = time < 3
x = min(22, max(0, (p2dist x - 128) * 0.4))

[State 225, Brake]
type = VelSet
trigger1 = time = 3
x = 0

[State 225, Contact]
type = HitDef
trigger1 = animelem = 3
attr = S, NA
damage = 40, 0
animtype = Medium
guardflag = MA
hitflag = MA
pausetime = 6, 8
guard.pausetime = 4, 4
guard.hittime = 6
guard.velocity = -15
sparkno = S2350
guard.sparkno = S2352
sparkxy = -10, -205
hitsound = 5, 1
guardsound = 6, 0
ground.type = High
ground.slidetime = 10
ground.hittime = 12
ground.velocity = -3
air.velocity = -4, -10

[State 225, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Down + Triangle: TRUE MvC / FIGHTERZ LAUNCHER (launches high for Air Rave Chase!) ---
[Statedef 410]
type = C
movetype = A
physics = C
juggle = 2
velset = 5.5, 0
ctrl = 0
anim = 410 + var(41)
poweradd = 62

[State 410, Carry dash into the plant]
type = VelAdd
trigger1 = time = 0 && (prevstateno = 100 || prevstateno = 101) && p2bodydist x > 40
x = min(var(9) * __CARRY__, (p2bodydist x - 40) * 0.18)

[State 410, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 2

[State 410, Launch exertion]
type = PlaySnd
trigger1 = animelem = 2
value = 9500, 0
channel = 3
volumescale = 80

[State 410, Frame confirmed contact]
type = VarSet
trigger1 = movehit = 1
v = 11
value = 12
persistent = 0
ignorehitpause = 1

[State 410, LaunchShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 12
ampl = -7
freq = 95
ignorehitpause = 1

[State 410, LaunchCrater]
type = Explod
trigger1 = movehit = 1
persistent = 0
anim = 2300
pos = 65, 0
postype = p1
removetime = 24
sprpriority = -3
ownpal = 1
ignorehitpause = 1

[State 410, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = C, NA
damage = 72, 4
animtype = Up
guardflag = MA
hitflag = MAF
pausetime = 10, 11
guard.pausetime = 4, 4
guard.hittime = 9
guard.ctrltime = 9
guard.velocity = -16
sparkno = S2351
guard.sparkno = S2352
sparkxy = -10, -260
hitsound = 5, 3
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 22
ground.velocity = -3.2, __LAUNCH_Y__
yaccel = 1.65
air.velocity = -3.2, -21.5
fall = 1
fall.recover = 0

[State 410, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- M3 AIR RAVE SUPER-JUMP Z-CHASE (State 605 after Launcher 410!) ---
[Statedef 605]
type = A
movetype = I
physics = A
anim = 605 + var(41)
velset = 0, 0

[State 605, Close the gap on takeoff]
type = VelSet
trigger1 = time = 0
x = max(0, min(19, (p2dist x - 115) * 0.14))
y = __CHASE_Y__
ctrl = 0

[State 605, Snd]
type = PlaySnd
trigger1 = time = 0
value = 0, 1

[State 605, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 9
length = 4
palbright = 35, 35, 65
trans = add

[State 605, AirCtrl]
type = CtrlSet
trigger1 = time >= 3
value = 1

[Statedef 600]
type = A
movetype = A
physics = A
juggle = 1
ctrl = 0
anim = 600 + var(41) + (prevstateno = 630)
poweradd = 26

[State 600, Speed streak]
type = Explod
trigger1 = time = 0 && prevstateno = 630
anim = 2353
postype = p1
pos = -100, -174
sprpriority = -1
removetime = 6
removeongethit = 1
ownpal = 1

[State 600, Spend air link]
type = VarSet
trigger1 = time = 0 && prevstateno = 630
v = 13
value = 1

[State 600, Carry aerial momentum]
type = VelSet
trigger1 = time = 0 && (prevstateno = 605 || prevstateno = 630)
x = max(0, min(8, (p2dist x - 115) * 0.12))
y = __AIR_LIFT__

[State 600, Shoulder follows air step]
type = VelSet
trigger1 = time = 0 && (prevstateno = 102 || prevstateno = 107 || prevstateno = 755)
x = max(-7, min(13, vel x * 0.62))
y = min(vel y, -3)

[State 600, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 0

[State 600, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = A, NA
damage = 32, 0
animtype = Light
guardflag = HA
hitflag = MAF
pausetime = 4, 5
guard.pausetime = 4, 4
guard.hittime = 7
guard.ctrltime = 7
guard.velocity = -8
sparkno = S2350
guard.sparkno = S2352
sparkxy = -15, -220
hitsound = 5, 0
guardsound = 6, 0
ground.type = High
ground.slidetime = 12
ground.hittime = 16
ground.velocity = -6
air.velocity = -3.5, -11.5
air.hittime = 18
yaccel = 1.65
air.fall = 1
fall.recover = 0

[State 600, End]
type = ChangeState
trigger1 = animtime = 0
value = 50
ctrl = 1

[Statedef 630]
type = A
movetype = A
physics = A
juggle = 1
ctrl = 0
anim = 630 + var(41) + (var(13) != 0)
poweradd = 36

[State 630, Carry aerial momentum]
type = VelSet
trigger1 = time = 0 && (prevstateno = 605 || prevstateno = 600)
x = max(0, min(8, (p2dist x - 115) * 0.12))
y = __AIR_LIFT__

[State 630, Shoulder follows air step]
type = VelSet
trigger1 = time = 0 && (prevstateno = 102 || prevstateno = 107 || prevstateno = 755)
x = max(-7, min(13, vel x * 0.62))
y = min(vel y, -3)

[State 630, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 1

[State 630, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = A, NA
damage = 48, 0
animtype = Medium
guardflag = HA
hitflag = MAF
pausetime = 6, 7
guard.pausetime = 4, 4
guard.hittime = 8
guard.ctrltime = 8
guard.velocity = -10
sparkno = S2350
guard.sparkno = S2352
sparkxy = -46, __KICK_HEIGHT__
hitsound = 5, 1
guardsound = 6, 0
ground.type = High
ground.slidetime = 14
ground.hittime = 18
ground.velocity = -7.5
air.velocity = -3.5, -11.5
air.hittime = 18
yaccel = 1.65
air.fall = 1
fall.recover = 0

[State 630, End]
type = ChangeState
trigger1 = animtime = 0
value = 50
ctrl = 1

;--- Air Heavy Spike (j.Triangle: Slams opponent straight down into a Canyon Floor Crater!) ---
[Statedef 610]
type = A
movetype = A
physics = A
juggle = 2
ctrl = 0
anim = 610 + var(41)
poweradd = 58

[State 610, Shoulder follows air step]
type = VelSet
trigger1 = time = 0 && (prevstateno = 102 || prevstateno = 107 || prevstateno = 755)
x = max(-7, min(13, vel x * 0.62))
y = min(vel y, -3)

[State 610, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 2

[State 610, Frame confirmed contact]
type = VarSet
trigger1 = movehit = 1
v = 11
value = 12
persistent = 0
ignorehitpause = 1

[State 610, SpikeShake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 13
ampl = -8
freq = 95
ignorehitpause = 1

[State 610, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = A, NA
damage = 78, 4
animtype = Heavy
guardflag = HA
hitflag = MAF
pausetime = 10, 12
guard.pausetime = 4, 4
guard.hittime = 9
guard.ctrltime = 9
guard.velocity = -15
sparkno = S2351
guard.sparkno = S2352
sparkxy = -39, -142
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 22
ground.velocity = -12, 0
air.velocity = -6.5, 22.0
fall = 1
fall.recover = 0
p2stateno = 772

[State 610, End]
type = ChangeState
trigger1 = animtime = 0
value = 50
ctrl = 1

;--- Circle + Triangle Overhead Breaker (State 1200: Causes WALL BOUNCE 770 for extended combos!) ---
[Statedef 1200]
type = S
movetype = A
physics = S
juggle = 2
velset = 8.5, 0
ctrl = 0
anim = 1200
poweradd = 65

[State 1200, Snd]
type = PlaySnd
trigger1 = animelem = 1
value = 0, 3

[State 1200, Shake]
type = EnvShake
trigger1 = movehit = 1
persistent = 0
time = 12
ampl = -7
freq = 90
ignorehitpause = 1

[State 1200, HitDef]
type = HitDef
trigger1 = animelem = 2
attr = S, SA
damage = 84, 8
animtype = Heavy
guardflag = HA
hitflag = MAF
pausetime = 15, 18
sparkno = 3
sparkxy = -10, -210
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 24
ground.velocity = -24, -6
air.velocity = -24, -6
fall = 1
fall.recover = 0
p2stateno = 770

[State 1200, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- M4.1 WALL BOUNCE STATE (770: Slams into corner wall & rebounds high back toward you for combo extension!) ---
[Statedef 770]
type = A
movetype = H
physics = N
velset = -24, -6
ctrl = 0

[State 770, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 5050

[State 770, Grav]
type = VelAdd
trigger1 = time > 2
y = 0.9

[State 770, WallImpactBounce]
type = VelSet
trigger1 = time >= 3 && backedgebodydist <= 18
x = 9.5
y = -19.5

[State 770, WallShake]
type = EnvShake
trigger1 = time >= 3 && backedgebodydist <= 18
time = 14
ampl = -9
freq = 95

[State 770, WallSound]
type = PlaySnd
trigger1 = time >= 3 && backedgebodydist <= 18
value = 5, 4

[State 770, FloorGuard]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 770, ToFallAfterBounce]
type = SelfState
trigger1 = (time >= 4 && backedgebodydist <= 18 && vel x > 0) || time >= 28 || (vel y > 0 && pos y >= 0)
value = 5050

;--- M4.3 GROUND BOUNCE STATE (772: ZERO floor-clip! Slams airborne target into floor -> crater -> upward rebound; grounded target rebounds IMMEDIATELY!) ---
[Statedef 772]
type = A
movetype = H
physics = N
velset = -6.5, 0
ctrl = 0

[State 772, Anim]
type = ChangeAnim
trigger1 = time = 0
value = 5136

[State 772, AirSlamDownOnlyIfAirborne]
type = VelSet
trigger1 = time = 0 && pos y < -24
x = -6.5
y = 20.0

[State 772, ImmediateBounceIfGrounded]
type = VelSet
trigger1 = time = 0 && pos y >= -24
x = -3.0
y = -20.5

[State 772, FloorSnap]
type = PosSet
trigger1 = pos y >= 0
y = 0

[State 772, FloorBouncePop]
type = VelSet
trigger1 = pos y >= 0 && vel y > 0
x = -2.8
y = -20.5

[State 772, FloorCrater]
type = Explod
trigger1 = (time = 0 && pos y >= -24) || (pos y >= 0 && vel y > 0)
anim = 2300
pos = 0, 0
postype = p1
removetime = 180
sprpriority = -3
ownpal = 1

[State 772, FloorShake]
type = EnvShake
trigger1 = (time = 0 && pos y >= -24) || (pos y >= 0 && vel y > 0)
time = 14
ampl = -9
freq = 95

[State 772, ToFallAfterBounce]
type = SelfState
trigger1 = (time >= 2 && vel y < 0) || time >= 22
value = 5050

;===========================================================================
; M3 1-BAR Z-BURST COMBO BREAKER (State 748: Break out of combos for 1000 Power!)
;===========================================================================
[Statedef 748]
type = S
movetype = A
physics = N
anim = 748
velset = 0, 0
ctrl = 0
poweradd = -1000

[State 748, FloorSnap]
type = PosSet
trigger1 = time = 0 && pos y > 0
y = 0

[State 748, Invuln]
type = NotHitBy
trigger1 = time < 18
value = SCA, NA, SA, NP, SP, NT, ST

[State 748, SuperFlash]
type = SuperPause
trigger1 = time = 0
time = 12
movetime = 4
darken = 1

[State 748, Snd]
type = PlaySnd
trigger1 = time = 0
value = 0, 4

[State 748, Shake]
type = EnvShake
trigger1 = time = 0
time = 18
ampl = -11
freq = 95

[State 748, BurstStar]
type = Explod
trigger1 = time = 0
anim = 2310
pos = 0, -180
postype = p1
removetime = 10
scale = 1.45, 1.45
sprpriority = 5
ownpal = 1

[State 748, BurstAura]
type = Explod
trigger1 = time = 0
anim = 2030
pos = 0, 0
postype = p1
removetime = 14
scale = 1.55, 1.55
sprpriority = 4
ownpal = 1

[State 748, BurstCrater]
type = Explod
trigger1 = time = 0 && pos y >= -15
anim = 2300
pos = 0, 0
postype = p1
removetime = 180
sprpriority = -3
ownpal = 1

[State 748, BurstRocks]
type = Explod
trigger1 = time = 1
anim = 2302
pos = -40, -10
postype = p1
vel = -7, -11
accel = 0, 0.75
removetime = 32
sprpriority = 4
ownpal = 1

[State 748, BurstRocksR]
type = Explod
trigger1 = time = 1
anim = 2302
pos = 40, -10
postype = p1
vel = 7, -12
accel = 0, 0.75
removetime = 32
sprpriority = 4
ownpal = 1

[State 748, ShockwaveHit]
type = HitDef
trigger1 = time = 2
attr = S, SA
damage = 25, 0
animtype = Heavy
guardflag =
hitflag = MAF
pausetime = 8, 12
sparkno = 3
sparkxy = 0, -190
hitsound = 5, 4
ground.type = High
ground.velocity = -22, -10
air.velocity = -22, -10
fall = 1
fall.recover = 0

[State 748, FallAir]
type = StateTypeSet
trigger1 = pos y < 0
statetype = A
physics = A

[State 748, End]
type = ChangeState
trigger1 = time >= 20
value = ifelse(pos y < 0, 50, 0)
ctrl = 1

;===========================================================================
; M3 PHYSICAL HEAVY CLASHES: Outcome A (760 Mutual Face-Smash Flyback)
;                            Outcome B (761 Ground-Skidding Crumbling Stand-Off!)
;===========================================================================
[Statedef 760]
type = A
movetype = I
physics = N
anim = 760
velset = -15.5, -5.5
ctrl = 0

[State 760, SetCD]
type = VarSet
trigger1 = time = 0
v = 26
value = 115

[State 760, Invuln]
type = NotHitBy
trigger1 = time < 24
value = SCA

[State 760, ImpactFreeze]
type = Pause
trigger1 = time = 0 && teamside = 1
time = 13
movetime = 0

[State 760, ClashSnd]
type = PlaySnd
trigger1 = time = 0
value = 5, 4

[State 760, ClashShake]
type = EnvShake
trigger1 = time = 0
time = 16
ampl = -10
freq = 95

[State 760, ClashStarburst]
type = Explod
trigger1 = time = 0 && teamside = 1
anim = 2310
pos = 65, -205
postype = p1
removetime = 11
scale = 1.35, 1.35
sprpriority = 5
ownpal = 1

[State 760, PalFlash]
type = PalFX
trigger1 = time = 0
time = 8
add = 120, 95, 55

[State 760, Gravity]
type = VelAdd
trigger1 = pos y < 0 || vel y < 0
y = 0.88

[State 760, SkidLand]
type = PosSet
trigger1 = time > 4 && pos y >= 0
y = 0

[State 760, LandCrater]
type = Explod
trigger1 = time > 4 && pos y >= 0 && vel y > 0
anim = 2300
pos = 0, 0
postype = p1
removetime = 150
sprpriority = -3
ownpal = 1

[State 760, LandVel]
type = VelSet
trigger1 = time > 4 && pos y >= 0
y = 0

[State 760, Friction]
type = VelMul
trigger1 = time > 4 && pos y >= 0
x = 0.82

[State 760, End]
type = ChangeState
trigger1 = (time >= 26 && pos y >= -4) || time >= 55
value = 0
ctrl = 1

;--- Outcome B: Ground-Skidding Power Stand-Off Clash (feet dig & crumble canyon dirt!) ---
[Statedef 761]
type = S
movetype = I
physics = N
anim = 761
velset = -12.0, 0
ctrl = 0

[State 761, FloorSnap]
type = PosSet
trigger1 = time = 0
y = 0

[State 761, SetCD]
type = VarSet
trigger1 = time = 0
v = 26
value = 115

[State 761, Invuln]
type = NotHitBy
trigger1 = time < 26
value = SCA

[State 761, ImpactFreeze]
type = Pause
trigger1 = time = 0 && teamside = 1
time = 10
movetime = 0

[State 761, ClashSnd]
type = PlaySnd
trigger1 = time = 0
value = 5, 4

[State 761, Rumble]
type = EnvShake
trigger1 = time = 0 || time = 10
time = 12
ampl = -7
freq = 90

[State 761, ClashStarburst]
type = Explod
trigger1 = (time = 0 || time = 8) && teamside = 1
anim = 2310
pos = 55, -210
postype = p1
removetime = 9
scale = 1.2, 1.2
sprpriority = 5
ownpal = 1

[State 761, CrumbleCrater]
type = Explod
trigger1 = time = 2 || time = 12
anim = 2300
pos = 0, 0
postype = p1
removetime = 170
scale = 0.78, 0.78
sprpriority = -3
ownpal = 1

[State 761, BootRocks]
type = Explod
trigger1 = time = 2 || time = 7 || time = 13
anim = 2302
pos = 18, -6
postype = p1
vel = 5.5, -9.5
accel = 0, 0.72
removetime = 28
sprpriority = 4
ownpal = 1

[State 761, SkidFriction]
type = VelMul
trigger1 = time >= 3
x = 0.87

[State 761, End]
type = ChangeState
trigger1 = time >= 26
value = 0
ctrl = 1

;===========================================================================
; M3 CINEMATIC BUTTON-MASH BEAM STRUGGLE CLASH (States 3100, 3105 Winner, 3106 Loser!)
;   - Opponent-specific voices and sequential captions (tools/rivals.py)
;   - Live 9-stage MASH [ ] /\\ O X tug-of-war meter (2210..2218)
;   - Shifting dual energy beams (2200) & central plasma clash sphere (2205)!
;===========================================================================
[Statedef 3100]
type = S
movetype = I
physics = N
anim = 3101 + var(41)
velset = 0, 0
ctrl = 0

[State 3100, InitVars]
type = VarSet
trigger1 = time = 0
v = 27
value = 0

[State 3100, InitMeterCache]
type = VarSet
trigger1 = time = 0
v = 28
value = -1

[State 3100, End both startup eye cut-ins on entering the shared camera]
type = RemoveExplod
trigger1 = time = 0
ID = 3510

[State 3100, Remember the stakes]
type = VarSet
trigger1 = time = 0
v = 53
value = prevstateno = 3060

[State 3100, Palette of the move that entered the struggle]
type = VarSet
trigger1 = time = 0
v = 56
value = __STRUGGLE_COLOR__

[State 3100, SetCooldown]
type = VarSet
trigger1 = time = 0
v = 29
value = 260

[State 3100, SnapGround]
type = PosSet
trigger1 = time = 0
y = 0

[State 3100, FaceEnemy]
type = Turn
trigger1 = time = 0 && p2dist x < 0

[State 3100, SpaceOutForBeams]
type = VelSet
trigger1 = time < 12 && p2bodydist x < 340
x = -15

[State 3100, StopSpace]
type = VelSet
trigger1 = time >= 12 || p2bodydist x >= 340
x = 0

[State 3100, Invuln]
type = NotHitBy
trigger1 = 1
value = SCA

[State 3100, StormSky]
type = BGPalFX
trigger1 = time % 10 = 0
time = 12
mul = 135, 130, 165

[State 3100, Rumble]
type = EnvShake
trigger1 = time % 12 = 0
time = 12
ampl = -6
freq = 85

[State 3100, ClashRoar]
type = PlaySnd
trigger1 = time = 1 || time = 45 || time = 90
value = 0, 4

; --- HUMAN BUTTON MASHING (Square / Triangle / Circle / Cross!) ---
[State 3100, HumanMash]
type = VarAdd
trigger1 = !AILevel && time = [4,153]
trigger1 = command = "fresh_x" || command = "fresh_y" || command = "fresh_a" || command = "fresh_b"
v = 27
value = 1

[State 3100, HumanMashFlash]
type = PalFX
trigger1 = !AILevel && time = [4,153]
trigger1 = command = "fresh_x" || command = "fresh_y" || command = "fresh_a" || command = "fresh_b"
time = 4
add = 90, 80, 45

[State 3100, HumanMashSnd]
type = PlaySnd
trigger1 = !AILevel && time = [4,153]
trigger1 = command = "fresh_x" || command = "fresh_y" || command = "fresh_a" || command = "fresh_b"
value = 0, 2

; --- CPU RIVAL MASHING (Balanced thrilling tug-of-war!) ---
[State 3100, CpuMash]
type = VarAdd
trigger1 = AILevel > 0 && time = [6,153] && (time % 9 = 0)
v = 27
value = 1

__MATCHUP__

[State 3100, CosmicSpeedlinesBackdrop]
type = Explod
trigger1 = teamside = 1 && time = 1 && !NumExplod(3115)
anim = 2340
ID = 3115
postype = left
pos = 0, 0
bindtime = -1
removetime = -1
sprpriority = -4
ownpal = 1

[State 3100, GroundPressureRipple]
type = Explod
trigger1 = time % 14 = 1
anim = 2330
pos = 0, 4
postype = p1
removetime = 13
scale = 1.30, 1.30
sprpriority = -2
trans = add
ownpal = 1

; --- BLAZING BEAM SHAFT FROM EACH FIGHTER'S HANDS ---
[State 3100, Contact point relative to each fighter]
type = VarSet
trigger1 = 1
fv = 5
value = p2dist x * 0.5 + max(-min(220, max(0, p2dist x * 0.5 - 132)), min(min(220, max(0, p2dist x * 0.5 - 132)), (var(27) - (enemynear, var(27))) * 26))

; Texture width follows the palette. Solo ultimates use the 640px cels.
[State 3100, BeamShaft]
type = Explod
trigger1 = time >= 1
anim = 2800 + var(56) + (time / 2) % 8
ID = 3101
postype = p1
pos = 115, -205
removetime = 1
scale = max(0.02, (fvar(5) - 115) / ifelse(var(56) >= 30, 960.0, 640.0)) * min(1.0, time / 5.0), ifelse(var(56) >= 30, 0.92, 1.09)
sprpriority = 4
ownpal = 1

[State 3100, Palm discharge]
type = Explod
trigger1 = time >= 1
anim = 2900 + var(56) + (time / 2) % 8
ID = 3103
postype = p1
pos = 119, -205
removetime = 1
scale = 0.44,0.67
sprpriority = 5
ownpal = 1

[State 3100, SpawnShiftingOrb]
type = Explod
trigger1 = teamside = 1 && time >= 5
anim = 2860 + (time / 2) % 8
ID = 3105
postype = p1
pos = fvar(5), -205
removetime = 1
scale = 1.05, 1.05
sprpriority = 5
ownpal = 1

; --- LIVE 9-STAGE MASH METER HUD AT TOP-CENTER (teamside 1 owns display so never doubles!) ---
[State 3100, UpdateMeterStage]
type = RemoveExplod
trigger1 = teamside = 1 && time >= 1 && NumExplod(3110)
trigger1 = var(28) != ifelse((4 + (var(27) - (enemynear, var(27))) / 2) < 0, 0, ifelse((4 + (var(27) - (enemynear, var(27))) / 2) > 8, 8, 4 + (var(27) - (enemynear, var(27))) / 2))
ID = 3110

[State 3100, SpawnMeterHUD]
type = Explod
trigger1 = teamside = 1 && time >= 1 && !NumExplod(3110)
anim = 2210 + ifelse((4 + (var(27) - (enemynear, var(27))) / 2) < 0, 0, ifelse((4 + (var(27) - (enemynear, var(27))) / 2) > 8, 8, 4 + (var(27) - (enemynear, var(27))) / 2))
ID = 3110
postype = left
pos = 360, 118
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1

[State 3100, CacheMeterStage]
type = VarSet
trigger1 = teamside = 1 && time >= 1
v = 28
value = ifelse((4 + (var(27) - (enemynear, var(27))) / 2) < 0, 0, ifelse((4 + (var(27) - (enemynear, var(27))) / 2) > 8, 8, 4 + (var(27) - (enemynear, var(27))) / 2))

; Freeze both scores for the verdict.
; Wait for both scores to freeze. Observe the other verdict on the
; one-tick entry offset so rush priority cannot award two wins.
[State 3100, WinClash]
type = ChangeState
trigger1 = time >= 156 && var(27) > (enemynear, var(27))
trigger2 = (enemynear, stateno = 3106)
value = 3105

[State 3100, LoseClash]
type = ChangeState
trigger1 = time >= 156 && var(27) < (enemynear, var(27))
trigger2 = (enemynear, stateno = 3105)
value = 3106

[State 3100, Dead heat]
type = ChangeState
trigger1 = time >= 156
trigger2 = (enemynear, stateno = 3107)
value = 3107

[Statedef 3107]
type = S
physics = S
movetype = I
anim = 106 + var(41)
velset = -18,0
ctrl = 0

[State 3107, Disperse]
type = EnvShake
trigger1 = time = 0
time = 9
ampl = -6
freq = 100

[State 3107, Reset]
type = ChangeState
trigger1 = time >= 16
value = 0
ctrl = 1

;--- BEAM STRUGGLE WINNER (Overpowering colossal finish + Mega Crater!) ---
[Statedef 3105]
type = S
movetype = A
physics = S
anim = 3101 + var(41)
velset = 0, 0
ctrl = 0
poweradd = 250

[State 3105, Invuln]
type = NotHitBy
trigger1 = time < 30
value = SCA

[State 3105, Flash]
type = SuperPause
trigger1 = time = 0
time = 16
movetime = 4
darken = 1

[State 3105, Roar]
type = PlaySnd
trigger1 = time = 0
value = 0, 4

[State 3105, MegaShake]
type = EnvShake
trigger1 = time = 0
time = 34
ampl = -15
freq = 95

[State 3105, FullScreenWhiteOutBlast]
type = BGPalFX
trigger1 = time = 0
time = 18
add = 255, 255, 255
sinadd = -255, -255, -255, 72

[State 3105, SakugaSilhouette]
type = PalFX
trigger1 = time = 0
time = 8
color = 0
mul = 25, 25, 25

[State 3105, ColossalBeam]
type = Explod
trigger1 = time < 28
anim = 2800 + var(56) + (time / 2) % 8
pos = 115, -205
postype = p1
removetime = 1
scale = max(0.10, (fvar(5) - 115 + (time+1)*110) / ifelse(var(56) >= 30, 960.0, 640.0)), ifelse(var(56) >= 30, 1.32, 1.85) * min(1.0, (28-time) / 7.0)
supermovetime = 999
sprpriority = 5
ownpal = 1

[State 3105, MegaCrater]
type = Explod
trigger1 = time = 2
anim = 2301
pos = 0, 0
postype = p2
removetime = 260
sprpriority = -3
ownpal = 1

[State 3105, End]
type = ChangeState
trigger1 = time >= 32
value = 0
ctrl = 1

;--- BEAM STRUGGLE LOSER (Engulfed & blasted across canyon!) ---
[Statedef 3106]
type = A
movetype = H
physics = N
anim = 5050
velset = -21, -11
ctrl = 0

[State 3106, TakeBeamDamage]
type = LifeAdd
trigger1 = time = 2
value = -210
kill = 1

[State 3106, EngulfFlash]
type = PalFX
trigger1 = time = 0
time = 24
add = 180, 140, 120

[State 3106, ExplosionStar]
type = Explod
trigger1 = time = 2
anim = 2310
pos = 0, -180
postype = p1
removetime = 14
scale = 1.85, 1.85
sprpriority = 5
ownpal = 1

[State 3106, BlastRocks1]
type = Explod
trigger1 = time = 3
anim = 2302
pos = 0, -120
postype = p1
vel = -9, -12
accel = 0, 0.72
removetime = 36
sprpriority = 4
ownpal = 1

[State 3106, BlastRocks2]
type = Explod
trigger1 = time = 3
anim = 2302
pos = 0, -120
postype = p1
vel = 8, -14
accel = 0, 0.72
removetime = 36
sprpriority = 4
ownpal = 1

[State 3106, ExitToFall]
type = SelfState
trigger1 = time >= 12
value = 5050

;===========================================================================
; M4 MID-MATCH CANON TRANSFORMATION CUTSCENE (State 3500: Gohan Base->SSJ->SSJ2;
;   Vegeta Base->SSJ->SSJ2->SSG->SSB->ULTRA EGO [Manga]!)
;   var(40)=Current Form, var(41)=Anim Bank Offset (0/10000/20000/30000/40000),
;   var(42)=Ultra Ego Damage-to-Power Rage Stacks, var(43)=Max Form (2 Gohan / 5 Vegeta)
;===========================================================================
[Statedef 3500]
type = S
movetype = I
physics = N
anim = 3500
velset = 0, 0
ctrl = 0
poweradd = -1000

[State 3500, SetAirTypeIfHovering]
type = StateTypeSet
trigger1 = time = 0 && pos y < -10
statetype = A

[State 3500, Invuln]
type = NotHitBy
trigger1 = 1
value = SCA, NA, SA, NP, SP, NT, ST

[State 3500, LatchTransformHold]
type = VarSet
trigger1 = time = 0
v = 34
value = 1
ignorehitpause = 1

[State 3500, SuperFreeze]
type = SuperPause
trigger1 = time = 1
time = 13
movetime = 13
darken = 1
anim = 100
pos = 0, -210

; The eye insert clears before the change. Frame a rising burst for
; Gohan and a slower shoulder spread for Vegeta. Let both bodies read.
[State 3500, Settle into the reveal]
type = Zoom
trigger1 = time = [2, 26] && !var(39)
scale = 1.0 + ifelse(var(43) = 2, 0.17, 0.115) * sin((time-1) * 0.12083)
pos = max(-90,min(90,(screenpos x - 640) * 0.26)) * sin((time-1) * 0.12083), -8
lag = 0.28
stagebound = 1
camerabound = 1

[State 3500, Draw in]
type = PalFX
trigger1 = time = 11
time = 3
mul = 48, 40, 60

[State 3500, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 2
anim = 2410 + ifelse(var(40) >= 4, 4, ifelse(var(40) = 3, 3, ifelse(var(40) = 2, 2, 1)))
ID = 3510
pos = 0, -225
postype = p1
bindtime = -1
removetime = 9
scale = 0.94, 0.94
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3500, TransformGroundRipple]
type = Explod
triggerall = pos y >= -2
trigger1 = time = 2 || time = 14
anim = 2330
pos = 0, 4
postype = p1
removetime = 13
scale = 1.45, 1.45
sprpriority = -2
trans = add
ownpal = 1
supermovetime = 999

[State 3500, AdvanceForm]
type = VarAdd
trigger1 = time = 14
v = 40
value = 1

[State 3500, UpdateBankOffset]
type = VarSet
trigger1 = time = 14
v = 41
value = ifelse(var(43) = 2, ifelse(var(40) = 1, 10000, 20000), ifelse(var(40) <= 2, 10000, ifelse(var(40) = 3, 20000, ifelse(var(40) = 4, 30000, 40000))))

[State 3500, SwapLivePoseNow]
type = ChangeAnim
trigger1 = time = 14 && SelfAnimExist(3500 + var(41))
value = 3500 + var(41)
elem = 4

; Video #14 (24s mark!) Full-Screen Blinding White-Out Transformation Blast!
[State 3500, Hold the reveal after the live form has advanced]
type = SuperPause
trigger1 = time = 14
time = __FORM_HOLD__
movetime = 0
darken = 0
anim = -1
p2defmul = 1
endcmdbuftime = 2

[State 3500, Resume the remainder of the original protected startup]
type = SuperPause
trigger1 = time = 15
time = 10
movetime = 10
darken = 0
anim = -1
p2defmul = 1

[State 3500, Clear my tag]
type = RemoveExplod
trigger1 = time = 14
id = 2250

[State 3500, Clear opponent tag]
type = RemoveExplod
trigger1 = time = 14 && numenemy
redirectid = enemynear, id
id = 2250

[State 3500, Form reveal]
type = Explod
trigger1 = time = 14
anim = 2790 + var(40)
id = 8720
postype = left
pos = 640,360
facing = __FORM_FACING__
sprpriority = 33
supermovetime = __FORM_MOVETIME__
removetime = -2
ontop = __FORM_TOP__
ownpal = 1

[State 3500, Rising pressure]
type = Explod
trigger1 = time = 14
anim = 2780 + var(40)
id = 8721
postype = left
pos = 640,360
facing = __FORM_FACING__
sprpriority = __FORM_PRIORITY__
supermovetime = __FORM_MOVETIME__
removetime = -2
ontop = __FORM_TOP__
ownpal = 1

__EGO_CAST__[State 3500, FullScreenWhiteOut]
type = BGPalFX
trigger1 = time = 14
time = 8
add = 255, 255, 255
sinadd = -255, -255, -255, 72

[State 3500, FighterFlashWhite]
type = PalFX
trigger1 = time = 14
time = 5
add = 220, 220, 220
sinadd = -220, -220, -220, 48

[State 3500, RoarSnd]
type = PlaySnd
trigger1 = time = 14
value = 0, 4

[State 3500, Quake]
type = EnvShake
trigger1 = time = 14
time = ifelse(var(43) = 2, 11, 16)
ampl = ifelse(var(43) = 2, -9, -6)
freq = 95

[State 3500, TransformCrater]
type = Explod
triggerall = pos y >= -2
trigger1 = time = 14
anim = 2300
pos = 0, 0
postype = p1
removetime = 220
sprpriority = -3
ownpal = 1

[State 3500, Air lifts away from the new stance]
type = Explod
triggerall = pos y >= -2
trigger1 = time = 15 || time = 24
anim = 2355
pos = 0,-166
postype = p1
vel = 0,-5
scale = ifelse(time = 15,1.15,0.83),1.0
removetime = -2
sprpriority = -2
ownpal = 1

[State 3500, FormAuraPillar]
type = Explod
trigger1 = time = 14
anim = ifelse(var(43) = 5 && var(40) = 3, 2041, ifelse(var(43) = 5 && var(40) = 4, 2042, ifelse(var(43) = 5 && var(40) = 5, 2043, 2030)))
pos = 0, 8
postype = p1
bindtime = -1
removetime = 30
scale = 1.55, 1.55
sprpriority = -1
trans = add
ownpal = 1

[State 3500, BioLightningBurst]
type = Explod
trigger1 = time = 14 && (var(40) = 2 || var(40) = 5)
anim = ifelse(var(40) = 5, 2044, 2040)
pos = 0, 0
postype = p1
bindtime = -1
removetime = 28
scale = 1.25, 1.25
sprpriority = 4
trans = add
ownpal = 1

[State 3500, TransformDialogueCard]
type = Explod
trigger1 = time = 15
anim = ifelse(var(40) >= 5, 2405, 2400 + var(40))
ID = 3512
postype = left
pos = ifelse(teamside = 1, 16, 610), 475
scale = 1.08, 1.08
bindtime = -1
removetime = 115
ontop = 1
ownpal = 1
supermovetime = 999

[State 3500, End]
type = ChangeState
trigger1 = time >= 38
value = ifelse(pos y < -25, 755, 0)
ctrl = 1

;===========================================================================
; ALWAYS-ACTIVE [Statedef -2]:
;   - Universal Mid-Match Canon Form Persistence, Additive Flame Auras & Bio-Lightning
;   - Dual-Function L1/R1 Tap-vs-Hold Timers + Flush Special Palette HUD
;   - 1-Bar Z-Burst Combo Breaker, Physical Clashes, Button-Mash Beam Struggles
;   - Live DBZ Scouter Power-Level Readout + Systemic Ground Craters & Debris
;===========================================================================
[Statedef -2]

[State -2, Release beam 1015 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(7015) && (!numprojid(1015) || roundstate != 2 || stateno = 3100)
id = 7015
ignorehitpause = 1

[State -2, Release beam 1018 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(7018) && (!numprojid(1018) || roundstate != 2 || stateno = 3100)
id = 7018
ignorehitpause = 1

[State -2, Release beam 1116 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(7116) && (!numprojid(1116) || roundstate != 2 || stateno = 3100)
id = 7116
ignorehitpause = 1

[State -2, Release beam 1118 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(7118) && (!numprojid(1118) || roundstate != 2 || stateno = 3100)
id = 7118
ignorehitpause = 1

[State -2, Release beam 3055 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(9055) && (!numprojid(3055) || roundstate != 2 || stateno = 3100)
id = 9055
ignorehitpause = 1

[State -2, Release beam 3056 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(9056) && (!numprojid(3056) || roundstate != 2 || stateno = 3100)
id = 9056
ignorehitpause = 1

[State -2, Release beam 3060 when its last hit resolves]
type = RemoveExplod
trigger1 = numexplod(9060) && (!numprojid(3060) || roundstate != 2 || stateno = 3100)
id = 9060
ignorehitpause = 1

[State -2, Cache forward speed before attack velocity resets]
type = VarSet
trigger1 = stateno = 100 || stateno = 101
v = 9
value = max(0, floor(vel x))

[State -2, Reset air step on landing]
type = VarSet
trigger1 = statetype != A || roundstate != 2
v = 10
value = 0

; The timer runs through hit pause so a freeze never leaves the camera stuck.
; No zoom on block, miss, long-distance scramble or a competing cinematic.
[State -2, Release framing]
type = VarSet
trigger1 = roundstate != 2 || movetype = H || var(39) || abs(p2dist x) > 440 || abs(p2dist y) > 290
v = 11
value = 0
ignorehitpause = 1

[State -2, Midpoint push and pull]
type = Zoom
trigger1 = var(11) > 0
scale = 1.0 + ifelse(stateno = 610 || stateno = 1016, 0.095, 0.068) * sin(var(11) * 0.24166)
; Zoom takes offsets from the current camera. Ease out the pan with the lens.
pos = max(-38, min(38, (screenpos x + facing * p2dist x * 0.5 - 640) * 0.14)) * sin(var(11) * 0.24166), max(-30, min(0, (pos y + p2dist y * 0.5) * 0.10)) * sin(var(11) * 0.24166)
lag = 0.24
stagebound = 1
camerabound = 1
ignorehitpause = 1

[State -2, Finish framing]
type = VarAdd
trigger1 = var(11) > 0
v = 11
value = -1
ignorehitpause = 1

; Advance joint keys during common hit shake. Do not override hit physics,
; stun, invulnerability, or the recovery decisions in the engine.
[State -2, Ground recoil]
type = ChangeAnim
triggerall = stateno = 5000 && statetype != A
trigger1 = time = 2 || time = 5 || time = 8
value = ifelse(time = 5, 5135, ifelse(gethitvar(groundtype) = 1, 5130, 5131))
ignorehitpause = 1

[State -2, Lift and tuck]
type = ChangeAnim
triggerall = (stateno = 5000 || stateno = 5020) && statetype = A
trigger1 = time = 1 || time = 3 || time = 6
value = ifelse(stateno = 5000, ifelse(time < 3, 5132, 5133), ifelse((gethitvar(hitcount) + time / 2) % 2 = 0, 5134, 5133))
ignorehitpause = 1

[State -2, Strike arc 2357]
type = Explod
triggerall = stateno = 410
trigger1 = animelemtime(2) = -1 && !numexplod(2357)
anim = 2357
id = 2357
postype = p1
pos = 92, -245
scale = 1.0, 1.0
bindtime = 2
sprpriority = -1
removetime = -2
removeongethit = 1
ownpal = 1
ignorehitpause = 1

[State -2, Strike arc 2358]
type = Explod
triggerall = stateno = 630 || stateno = 230
trigger1 = animelemtime(2) = -1 && !numexplod(2358)
anim = 2358
id = 2358
postype = p1
pos = 104, -202
scale = 0.8, 0.8
bindtime = 2
sprpriority = -1
removetime = -2
removeongethit = 1
ownpal = 1
ignorehitpause = 1

[State -2, Strike arc 2359]
type = Explod
triggerall = stateno = 610
trigger1 = animelemtime(2) = -1 && !numexplod(2359)
anim = 2359
id = 2359
postype = p1
pos = 104, -178
scale = 0.9, 0.9
bindtime = 2
sprpriority = -1
removetime = -2
removeongethit = 1
ownpal = 1
ignorehitpause = 1

[State -2, Strike arc 2360]
type = Explod
triggerall = !numexplod(2360)
trigger1 = (stateno = 600 || stateno = 205 || stateno = 208) && animelemtime(2) = -1
trigger2 = stateno = 210 && animelemtime(3) = -1
anim = 2360
id = 2360
postype = p1
pos = 88, -222
scale = 0.68, 0.68
bindtime = 2
sprpriority = -1
removetime = -2
removeongethit = 1
ownpal = 1
ignorehitpause = 1

[State -2, Air displaced by confirmed strikes]
type = Explod
triggerall = movetype = A && movehit = 1 && !numexplod(2356)
trigger1 = stateno = [210, 219] || stateno = 410
trigger2 = stateno = 610 || stateno = 630 || stateno = 225
anim = 2356
id = 2356
postype = p2
pos = 0, -195
scale = ifelse(stateno = 630, 0.71, 1), ifelse(stateno = 630, 0.71, 1)
sprpriority = -2
removetime = 9
ownpal = 1

[State -2, Wake behind rapid movement]
type = Explod
triggerall = !numexplod(2354)
trigger1 = (stateno = 100 || stateno = 102 || stateno = 107 || stateno = 105) && time = 1
trigger2 = stateno = 755 && abs(vel x) > 9
trigger3 = (stateno = 766 || stateno = 225) && time = 1
trigger4 = stateno = 600 && prevstateno = 630 && time = 1
anim = 2354
id = 2354
postype = p1
pos = 0, -165
facing = ifelse(vel x < 0, -1, 1)
vel = ifelse(vel x < 0, 3, -3), 0
sprpriority = -2
removetime = 10
ownpal = 1

[State -2, Updraft at takeoff]
type = Explod
triggerall = !numexplod(2355)
trigger1 = stateno = 605 && time = 1
trigger2 = stateno = 40 && time = 1
anim = 2355
id = 2355
postype = p1
pos = 0, -166
vel = 0, -5
sprpriority = -2
removetime = 11
ownpal = 1

; --- M4 INITIALIZE MAX FORM LADDER (Gohan: 2 [SSJ->SSJ2], Vegeta: 5 [SSJ->SSJ2->SSG->SSB->ULTRA EGO]) ---
[State -2, InitMaxForm]
type = VarSet
trigger1 = var(43) = 0
v = 43
value = __MAX_FORM__
ignorehitpause = 1

[State -2, InitStartForm]
type = VarSet
trigger1 = var(44) = 0
v = 40
value = __START_FORM__
ignorehitpause = 1

[State -2, InitStartBank]
type = VarSet
trigger1 = var(44) = 0
v = 41
value = __START_BANK__
ignorehitpause = 1

[State -2, MarkFormInit]
type = VarSet
trigger1 = var(44) = 0
v = 44
value = 1
ignorehitpause = 1

; --- M4.3B GLOBAL FLOOR SAFETY GUARD (excludes 5000..5210 knockdown/landing states so 5050->5100->5120 ALWAYS recovers cleanly at y=0!) ---
[State -2, GlobalFloorSafetyClamp]
type = PosSet
trigger1 = pos y > 0 && (stateno != [5000, 5210])
y = 0
ignorehitpause = 1

; --- PHASE 1: HOLD-TRIANGLE TIMER (var(33)), TRANSFORM RELEASE LATCH (var(34)), & CHAIN COUNTER (var(35), zero conflict with Scouter var(30)!) ---
[State -2, IncHoldY]
type = VarAdd
trigger1 = command = "hold_y"
v = 33
value = 1
ignorehitpause = 1

[State -2, ResetHoldY]
type = VarSet
trigger1 = command != "hold_y" && var(33) > 0
v = 33
value = 0
ignorehitpause = 1

[State -2, ClearTransformLatchOnRelease]
type = VarSet
trigger1 = var(34) > 0 && stateno != 3500
trigger1 = command != "hold_c" || command != "hold_d"
v = 34
value = 0
ignorehitpause = 1

; Remember a pursuit tap through launch hitstop. Clear it on any interruption.
[State -2, BufferPursuit]
type = VarSet
triggerall = stateno = 410 && movehit && command != "hold_z"
trigger1 = command = "holdup" || command = "y" || command = "x"
v = 18
value = ifelse(command = "x" || var(18) = 2, 2, 1)
ignorehitpause = 1

[State -2, ClearPursuit]
type = VarSet
trigger1 = (stateno != 410 && stateno != 605__KICK_HOLD__) || command = "hold_z" || roundstate != 2
v = 18
value = 0
ignorehitpause = 1

[State -2, Restore air link on landing]
type = VarSet
trigger1 = statetype != A || movetype = H
v = 13
value = 0

[State -2, Restore ground link after string]
type = VarSet
trigger1 = stateno != [200, 230]
v = 14
value = 0

[State -2, Fresh guard]
type = VarSet
trigger1 = 1
v = 15
value = ifelse(command = "hold_w", min(2, var(15) + 1), 0)
ignorehitpause = 1

[State -2, Deflection cooldown]
type = VarAdd
trigger1 = var(16) > 0
v = 16
value = -1

[State -2, Earn second kick link]
type = VarSet
triggerall = stateno = 230 && anim = 230 + var(41) && !var(14)
triggerall = command != "hold_z" && command = "a" && command != "holddown"
trigger1 = movehit = [2,5] && p2movetype = H && p2statetype != A
v = 14
value = 2

[State -2, CountGroundContact]
type = VarAdd
trigger1 = stateno = [200, 230] && time = 1
v = 35
value = 1

[State -2, ResetChainSwitch]
type = VarSet
trigger1 = stateno != [200, 230] && var(35) > 0
v = 35
value = 0
ignorehitpause = 1

; --- PHASE 3: CINEMATIC COMBAT DIRECTOR OWNERSHIP & GUARANTEED ZERO-LEAK CLEANUP ---
; Automatically clears var(39) and ALL tracked cinematic Explods (3510..3515) on interrupt, whiff, block, KO, or round reset!
[State -2, ReleaseDirectorOwnership]
type = VarSet
trigger1 = var(39) != 0
trigger1 = roundstate != 2 || movetype = H || (stateno != 3060 && stateno != 3068 && stateno != 3065 && stateno != 3066)
v = 39
value = 0
ignorehitpause = 1

[State -2, CleanCinematicEye]
type = RemoveExplod
trigger1 = NumExplod(3510)
trigger1 = roundstate != 2 || movetype = H || (stateno != 730 && stateno != 731 && stateno != 3055 && stateno != 3056 && stateno != 3060 && stateno != 3068 && stateno != 3065 && stateno != 3100 && stateno != 3500)
ID = 3510
ignorehitpause = 1

[State -2, CleanCinematicSpeedlines]
type = RemoveExplod
trigger1 = NumExplod(3511)
trigger1 = roundstate != 2 || movetype = H || (stateno != 3055 && stateno != 3056 && stateno != 3060 && stateno != 3068 && stateno != 3065 && stateno != 3066)
ID = 3511
ignorehitpause = 1

[State -2, CleanCinematicBanner]
type = RemoveExplod
trigger1 = NumExplod(3512)
trigger1 = roundstate != 2 || movetype = H || (stateno != 3060 && stateno != 3068 && stateno != 3065 && stateno != 3066 && stateno != 3500)
ID = 3512
ignorehitpause = 1

[State -2, CleanCinematicLetterbox]
type = RemoveExplod
trigger1 = NumExplod(3513)
trigger1 = roundstate != 2 || movetype = H || (stateno != 3060 && stateno != 3068 && stateno != 3065 && stateno != 3066)
ID = 3513
ignorehitpause = 1

[State -2, CleanCinematicSpiritOrbs]
type = RemoveExplod
trigger1 = NumExplod(3514)
trigger1 = roundstate != 2 || movetype = H || (stateno != 3060 && stateno != 3066)
ID = 3514
ignorehitpause = 1

[State -2, CleanCinematicClimax]
type = RemoveExplod
trigger1 = NumExplod(3515)
trigger1 = roundstate != 2 || movetype = H || (stateno != 3060 && stateno != 3066)
ID = 3515
ignorehitpause = 1

; --- M4.2 LIVE PROGRESSIVE BATTLE DAMAGE TIER (var(46): 0=Fresh, 1=<=65% Scuffed/Torn, 2=<=35% Shredded/Bloodied!) ---
[State -2, CalcDamageTier]
type = VarSet
trigger1 = 1
v = 46
value = ifelse(var(50) >= 2 || life <= (lifemax * 35 / 100), 2, ifelse(var(50) >= 1 || life <= (lifemax * 65 / 100), 1, 0))
ignorehitpause = 1

; Persist cumulative body/suit battle damage across Rounds 1 -> 2 -> 3 (IntPersistIndex = 50 — DBZ "Fight Until the Death" DNA!)
[State -2, PersistMatchDamageTier]
type = VarSet
trigger1 = roundstate = 2 && var(46) > var(50)
v = 50
value = var(46)
ignorehitpause = 1

; Authentic DBZ Round 2+ "True Warrior" Rise — torn/shattered fighter shakes off dust and stands back up!
[State -2, Round2PlusWarriorRiseDust]
type = Explod
trigger1 = roundno > 1 && roundstate = 1 && time = 10 && var(50) >= 1
anim = 2325
pos = 0, 0
postype = p1
removetime = 14
scale = 1.25, 1.25
sprpriority = 3
ownpal = 1
ignorehitpause = 1

[State -2, Round2PlusWarriorGritPulse]
type = PalFX
trigger1 = roundno > 1 && roundstate = 1 && time = 10 && var(50) >= 2
time = 10
add = 36, -10, -10
ignorehitpause = 1

[State -2, CalcRemapKey]
type = VarSet
trigger1 = 1
v = 47
value = var(41) + var(46)
ignorehitpause = 1

; Mid-fight cloth-rip / armor-shatter visual burst when crossing 65% or 35% HP!
[State -2, ClothTearSnd]
type = PlaySnd
trigger1 = roundstate = 2 && var(46) > var(48)
value = 5, 2
ignorehitpause = 1

[State -2, ClothTearShake]
type = EnvShake
trigger1 = roundstate = 2 && var(46) > var(48)
time = 10
ampl = -7
freq = 100
ignorehitpause = 1

[State -2, ClothTearDebrisL]
type = Explod
trigger1 = roundstate = 2 && var(46) > var(48)
anim = 2302
pos = -18, -195
postype = p1
vel = -7, -9
accel = 0, 0.72
removetime = 24
scale = 0.32, 0.32
sprpriority = -2
ownpal = 1
ignorehitpause = 1

[State -2, ClothTearDebrisR]
type = Explod
trigger1 = roundstate = 2 && var(46) > var(48)
anim = 2302
pos = 18, -185
postype = p1
vel = 7, -10
accel = 0, 0.72
removetime = 24
scale = 0.32, 0.32
sprpriority = -2
ownpal = 1
ignorehitpause = 1

[State -2, SyncDamageBurstTracker]
type = VarSet
trigger1 = var(46) != var(48)
v = 48
value = var(46)
ignorehitpause = 1

; --- M4.2 RENDERER-LEVEL FORM + BATTLE-DAMAGE SPRITE REMAP LOCK (100% IMPOSSIBLE TO FLASH BASE HAIR OR LOSE TEARS!) ---
[State -2, Remap_0_d1]
type = RemapSprite
trigger1 = var(47) = 1 && var(45) != 1
preset = "form0_d1"
reset = 1
ignorehitpause = 1

[State -2, Remap_0_d2]
type = RemapSprite
trigger1 = var(47) = 2 && var(45) != 2
preset = "form0_d2"
reset = 1
ignorehitpause = 1

[State -2, Remap_100_d0]
type = RemapSprite
trigger1 = var(47) = 10000 && var(45) != 10000
preset = "form100_d0"
reset = 1
ignorehitpause = 1

[State -2, Remap_100_d1]
type = RemapSprite
trigger1 = var(47) = 10001 && var(45) != 10001
preset = "form100_d1"
reset = 1
ignorehitpause = 1

[State -2, Remap_100_d2]
type = RemapSprite
trigger1 = var(47) = 10002 && var(45) != 10002
preset = "form100_d2"
reset = 1
ignorehitpause = 1

[State -2, Remap_200_d0]
type = RemapSprite
trigger1 = var(47) = 20000 && var(45) != 20000
preset = "form200_d0"
reset = 1
ignorehitpause = 1

[State -2, Remap_200_d1]
type = RemapSprite
trigger1 = var(47) = 20001 && var(45) != 20001
preset = "form200_d1"
reset = 1
ignorehitpause = 1

[State -2, Remap_200_d2]
type = RemapSprite
trigger1 = var(47) = 20002 && var(45) != 20002
preset = "form200_d2"
reset = 1
ignorehitpause = 1

[State -2, Remap_300_d0]
type = RemapSprite
trigger1 = var(43) = 5 && var(47) = 30000 && var(45) != 30000
preset = "form300_d0"
reset = 1
ignorehitpause = 1

[State -2, Remap_300_d1]
type = RemapSprite
trigger1 = var(43) = 5 && var(47) = 30001 && var(45) != 30001
preset = "form300_d1"
reset = 1
ignorehitpause = 1

[State -2, Remap_300_d2]
type = RemapSprite
trigger1 = var(43) = 5 && var(47) = 30002 && var(45) != 30002
preset = "form300_d2"
reset = 1
ignorehitpause = 1

[State -2, Remap_400_d0]
type = RemapSprite
trigger1 = var(43) = 5 && var(47) = 40000 && var(45) != 40000
preset = "form400_d0"
reset = 1
ignorehitpause = 1

[State -2, Remap_400_d1]
type = RemapSprite
trigger1 = var(43) = 5 && var(47) = 40001 && var(45) != 40001
preset = "form400_d1"
reset = 1
ignorehitpause = 1

[State -2, Remap_400_d2]
type = RemapSprite
trigger1 = var(43) = 5 && var(47) = 40002 && var(45) != 40002
preset = "form400_d2"
reset = 1
ignorehitpause = 1

; Form 1 and 2 can share a body bank. Refresh the face on either a
; form change or a damage remap, which clears the previous sprite map.
[State -2, Scouter portrait]
type = RemapSprite
triggerall = !ishelper && var(40) > 0
trigger1 = var(40) != var(12) || var(47) != var(45)
source = 9000, 0
dest = 9000, 1 + var(40)
reset = 0
ignorehitpause = 1

[State -2, Remember portrait]
type = VarSet
trigger1 = var(40) != var(12)
v = 12
value = var(40)
ignorehitpause = 1

[State -2, SyncRemapTracker]
type = VarSet
trigger1 = var(47) > 0 && var(45) != var(47)
v = 45
value = var(47)
ignorehitpause = 1

; Jump apex checks use actions 41-46. RemapSprite supplies transformed art.
; common1 tracks hit progress by action number. RemapSprite supplies the
; transformed art while 5000-5199 stay in the range the engine recognizes.
[State -2, LiveTransformAnimSwap]
type = ChangeAnim
trigger1 = var(41) > 0 && anim < 6000 && (anim != [41, 46]) && (anim != [2000, 2500]) && (anim != [5000, 5199]) && SelfAnimExist(anim + var(41))
value = anim + var(41)
elem = animelemno(0)
ignorehitpause = 1

; --- M4 FORM POWER SCALING + ULTRA EGO MANGA DAMAGE-TO-POWER PASSIVE! ---
; Snapshot life once per simulation tick. Guard chip, hit pause and
; transitions between hurt states cannot repeat a damage reward.
[State -2, Ultra Ego took a clean hit]
type = VarSet
trigger1 = 1
v = 58
value = ifelse(roundstate = 2 && var(40) = 5 && alive && movetype = H && (stateno != [120,155]), max(0, var(57)-life), 0)
ignorehitpause = 1

[State -2, Remember life]
type = VarSet
trigger1 = 1
v = 57
value = life
ignorehitpause = 1

[State -2, UltraEgoDamageToPower]
type = PowerAdd
trigger1 = var(58) > 0
value = min(95, var(58)*2)
ignorehitpause = 1

[State -2, UltraEgoStackRage]
type = VarAdd
trigger1 = var(58) > 0 && var(42) < 8
v = 42
value = 1
ignorehitpause = 1

[State -2, Prime retaliation]
type = VarSet
trigger1 = var(58) > 0
v = 59
value = 24
ignorehitpause = 1

[State -2, First free movement after a real hit]
type = Explod
trigger1 = var(59) = 24 && ctrl && roundstate = 2 && alive
anim = 2044
postype = p1
pos = 0,0
bindtime = -1
removetime = 13
scale = 1.30,1.12
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

[State -2, Count only free frames]
type = VarAdd
trigger1 = var(59) > 0 && ctrl
v = 59
value = -1

[State -2, Forget the last exchange]
type = VarSet
trigger1 = roundstate != 2 || var(40) != 5 || movetype = A
v = 59
value = 0

[State -2, CPU Ultra Ego retaliation]
type = ChangeState
triggerall = AILevel > 0 && var(40) = 5 && var(59) > 0 && ctrl && roundstate = 2 && alive
triggerall = statetype = S && p2bodydist x = [0,135] && abs(p2dist y) < 104
trigger1 = random < 50 + 24*AILevel
value = ifelse(p2bodydist x < 74, 200, 210)

; --- PHASE 1: PROGRESSIVE COMBO DAMAGE SCALING + CANON FORM & ULTRA EGO MULTIPLIER ---
[State -2, FormAttackScale]
type = AttackMulSet
trigger1 = 1
value = (1.0 + (var(40) * 0.11) + (var(42) * 0.04)) * ifelse((enemynear, gethitvar(hitcount)) >= 14, 0.35, 1.0 - ((enemynear, gethitvar(hitcount)) * 0.045))
ignorehitpause = 1

; --- M4.2 UNIVERSAL CHARGED-KI & CANON FORM ADDITIVE FLAME AURAS (BEHIND FIGHTER!) + SSJ2 BIO-LIGHTNING ---
__SSJ2_IGNITION__[State -2, HighKiAndSSJFlameAura]
type = Explod
__STILL_AURA__trigger1 = roundstate = 2 && (var(40) = 1 || var(40) = 2) && (gametime % 14 = 0)
anim = 2030
pos = 0, 12
postype = p1
bindtime = -1
removetime = 15
scale = ifelse(var(40) >= 2, 1.08, 0.94), ifelse(var(40) >= 2, 1.08, 0.94)
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

[State -2, SSJ2ContinuousLightning]
type = Explod
trigger1 = roundstate = 2 && ((var(43) = 2 && var(40) = 2) || (var(43) = 5 && var(40) = 2)) && (gametime % __ARC_INTERVAL__ = 0)
anim = 2040
pos = 0, 0
postype = p1
bindtime = -1
removetime = 12
scale = 1.08, 1.08
sprpriority = 3
trans = add
ownpal = 1
removeongethit = 1

[State -2, GodBlueUltraEgoAura]
type = Explod
trigger1 = roundstate = 2 && var(43) = 5 && var(40) >= 3 && (gametime % 12 = 0)
anim = ifelse(var(40) = 3, 2041, ifelse(var(40) = 4, 2042, 2043))
pos = 0, 12
postype = p1
bindtime = -1
removetime = 14
scale = 0.96 + var(42)*0.025, 0.98 + var(42)*0.018
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

; Video #13 Ultra Ego Tight Violet-Silver Hakai Lightning Tendrils wrapping Vegeta's body!
[State -2, UltraEgoHakaiArcs]
type = Explod
trigger1 = roundstate = 2 && var(43) = 5 && var(40) = 5 && (gametime % 15 = 0)
anim = 2044
pos = 0, 0
postype = p1
bindtime = -1
removetime = 12
scale = 1.0, 1.0
sprpriority = 3
trans = add
ownpal = 1
removeongethit = 1

; --- M4 PRE-FIGHT CHARACTER INTRO DIALOGUE BANNER ---
[State -2, ShowIntroBanter]
type = Explod
trigger1 = roundstate = 1 && time = 10 && !NumExplod(2499)
anim = 2400
ID = 2499
postype = left
pos = ifelse(teamside = 1, 16, 610), 475
scale = 1.08, 1.08
bindtime = -1
removetime = 95
ontop = 1
ownpal = 1

[State -2, HideIntroOnFight]
type = RemoveExplod
trigger1 = roundstate = 2 && NumExplod(2499)
ID = 2499
ignorehitpause = 1

; --- Cooldowns (var(26)=Physical Clash, var(29)=Beam Struggle) ---
[State -2, Evade cooldown]
type = VarAdd
trigger1 = var(54) > 0
v = 54
value = -1

[State -2, DecClashCD]
type = VarAdd
trigger1 = var(26) > 0
v = 26
value = -1

[State -2, DecBeamCD]
type = VarAdd
trigger1 = var(29) > 0
v = 29
value = -1

; --- Cleanup Beam Struggle Explods whenever NOT in State 3100 ---
[State -2, CleanBeamShaft]
type = RemoveExplod
trigger1 = stateno != 3100 && NumExplod(3101)
ID = 3101
ignorehitpause = 1

[State -2, CleanBeamDlg]
type = RemoveExplod
trigger1 = stateno != 3100 && NumExplod(3102)
ID = 3102
ignorehitpause = 1

[State -2, CleanBeamOrb]
type = RemoveExplod
trigger1 = stateno != 3100 && NumExplod(3105)
ID = 3105
ignorehitpause = 1

[State -2, CleanBeamMeter]
type = RemoveExplod
trigger1 = stateno != 3100 && NumExplod(3110)
ID = 3110
ignorehitpause = 1

[State -2, CleanBeamSpeedlines]
type = RemoveExplod
trigger1 = stateno != 3100 && NumExplod(3115)
ID = 3115
ignorehitpause = 1

; --- 1-BAR Z-BURST COMBO BREAKER (Tap L1 while getting comboed with 1000+ Power — pure passive hold does nothing!) ---
[State -2, DBZ Z-Burst Combo Breaker]
type = ChangeState
value = 748
trigger1 = !AILevel && roundstate = 2
trigger1 = command = "d" && power >= 1000 && !(enemynear, var(52))
trigger1 = movetype = H && (stateno = [5000, 5070])
trigger1 = gethitvar(hitcount) >= 2 || stateno = 5050

; --- PHYSICAL HEAVY CLASH TRIGGER (Simultaneous attacks in close range — synced symmetrically for BOTH fighters!) ---
[State -2, DBZ Clash Sync With Opponent]
type = ChangeState
value = ifelse((enemynear, stateno = 760), 760, 761)
trigger1 = roundstate = 2 && (stateno != [760, 761]) && (stateno != [3100, 3106])
trigger1 = (enemynear, stateno = 760 || enemynear, stateno = 761) && (enemynear, time <= 2)

[State -2, DBZ Clash Set Cooldown]
type = VarSet
trigger1 = roundstate = 2 && var(26) = 0
trigger1 = movetype = A && p2movetype = A
trigger1 = p2bodydist x <= 145 && abs(p2dist y) <= 95
trigger1 = (stateno != [745, 769]) && (enemynear, stateno != [745, 769])
trigger1 = (stateno != [3050, 3110]) && (enemynear, stateno != [3050, 3110])
v = 26
value = 115

[State -2, DBZ Physical Clash Trigger]
type = ChangeState
value = ifelse(gametime % 2 = 0, 760, 761)
trigger1 = roundstate = 2 && var(26) = 115
trigger1 = movetype = A && p2movetype = A
trigger1 = p2bodydist x <= 145 && abs(p2dist y) <= 95
trigger1 = (stateno != [745, 769]) && (enemynear, stateno != [745, 769])
trigger1 = (stateno != [3050, 3110]) && (enemynear, stateno != [3050, 3110])

[State -2, Current matchup strength]
type = VarSet
trigger1 = !ishelper
fv = 12
value = __FORM_STRENGTH__
ignorehitpause = 1

; 52 is zero outside an ultimate. Inside it, publish live ticks to contact
; plus one. Recalculate distance during flight so moving changes the read.
[State -2, Clear threat]
type = VarSet
trigger1 = 1
v = 52
value = 0
ignorehitpause = 1

[State -2, Beam arrival]
type = VarSet
trigger1 = stateno = 3060 && time <= __RELEASE__ + 46
v = 52
value = max(1, __RELEASE__ + max(0, floor((abs(p2dist x)-__REACH__)/__SPEED__.0)) - time + 1)
ignorehitpause = 1

[State -2, Sphere arrival]
type = VarSet
trigger1 = stateno = 3068 && (time <= 52 || numprojid(3068))
v = 52
value = max(1, 53 + max(0, floor((abs(p2dist x)-435)/34.0)) - time)
ignorehitpause = 1

[State -2, Rush arrival]
type = VarSet
trigger1 = stateno = 3065 && time <= 37
v = 52
value = max(1, 21 - time + max(0, floor((abs(p2dist x)-__RUSH_RANGE__)/38.0)) + 1)
ignorehitpause = 1

[State -2, Guard shatters]
type = Explod
triggerall = time = 0 && (prevstateno = [120,155] || prevstateno = 720)
trigger1 = movetype = H && !gethitvar(guarded) && (enemynear, var(52) > 0)
anim = 2352
pos = 24,-190
postype = p1
scale = 1.8,1.6
sprpriority = 7
ownpal = 1
ignorehitpause = 1
persistent = 0

; Ultimates have twelve live ticks before the dramatic hold.
[State -2, Advertise regular beam startup]
type = VarSet
trigger1 = 1
v = 55
value = (__BEAM_CLASH_SELF__) && time = [0,8]

[State -2, CPU accepts ultimate]
type = ChangeState
triggerall = AILevel > 0 && roundstate = 2 && ctrl && statetype != A && power >= 2000
trigger1 = (enemynear, stateno = 3060)
trigger1 = (enemynear, time = [2, 10]) && random < 20 + AILevel * 5
value = 3060

[State -2, CPU Beam Clash Response]
type = ChangeState
value = __CPU_CLASH_FALLBACK__
trigger1 = AILevel > 0 && roundstate = 2 && ctrl && statetype != A && var(29) = 0
trigger1 = power >= 500 && (enemynear, var(55)) && (enemynear, time = [2, 8])
trigger1 = random < 80

[State -2, TriggerBeamStruggle]
type = ChangeState
value = 3100
triggerall = roundstate = 2 && alive && numenemy && (enemynear, alive)
triggerall = stateno != [3100,3107]
trigger1 = stateno = 3060 && time = [1,13]
trigger1 = (enemynear, stateno = 3060) && (enemynear, time <= 13)
trigger2 = (enemynear, stateno = 3100) && (enemynear, time <= 3)
trigger2 = (stateno = 3060 && time <= 13 && (enemynear, var(53))) || ((__BEAM_CLASH_SELF__) && !(enemynear, var(53)) && time <= 8)
trigger3 = var(29) = 0 && (__BEAM_CLASH_SELF__) && time = [1,8]
trigger3 = (enemynear, var(55) = 1)
trigger3 = (enemynear, time <= 8) && (enemynear, var(29) = 0)

; --- SYSTEMIC GROUND CRATERS & FLYING ROCKS ON HEAVY KNOCKDOWN SLAM (State 5100!) ---
[State -2, SlamGroundCrater]
type = Explod
trigger1 = stateno = 5100 && time = 1
anim = 2300
pos = 0, 0
postype = p1
removetime = 200
sprpriority = -3
ownpal = 1

[State -2, SlamRocksL]
type = Explod
trigger1 = stateno = 5100 && time = 1
anim = 2302
pos = -25, -8
postype = p1
vel = -6, -10
accel = 0, 0.72
removetime = 30
sprpriority = 4
ownpal = 1

[State -2, SlamRocksR]
type = Explod
trigger1 = stateno = 5100 && time = 1
anim = 2302
pos = 25, -8
postype = p1
vel = 6.5, -11
accel = 0, 0.72
removetime = 30
sprpriority = 4
ownpal = 1

; --- LIVE DBZ SCOUTER POWER-LEVEL TIER READOUT (PL: 4,200 -> 9,001+ -> 48,000! -> OVERLOAD!!) ---
[State -2, RemoveOldScouterPL]
type = RemoveExplod
trigger1 = roundstate = 2 && NumExplod(2250)
trigger1 = var(30) != ifelse(power >= 2500, 3, ifelse(power >= 1500, 2, ifelse(power >= 800, 1, 0)))
ID = 2250
ignorehitpause = 1

[State -2, HideScouterPL]
type = RemoveExplod
trigger1 = (roundstate != 2 || numexplod(8711) || numexplod(8720) || numexplod(8790) || numexplod(8791)) && NumExplod(2250)
ID = 2250
ignorehitpause = 1

[State -2, ShowScouterPL]
type = Explod
trigger1 = roundstate = 2 && !NumExplod(2250) && !numexplod(8711) && !numexplod(8720) && !numexplod(8790) && !numexplod(8791)
trigger1 = !numenemy || (!(enemynear, numexplod(8711)) && !(enemynear, numexplod(8720)))
anim = 2250 + ifelse(power >= 2500, 3, ifelse(power >= 1500, 2, ifelse(power >= 800, 1, 0)))
ID = 2250
postype = left
pos = ifelse(teamside = 1, 152, 950), 124
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, CacheScouterPL]
type = VarSet
trigger1 = roundstate = 2
v = 30
value = ifelse(power >= 2500, 3, ifelse(power >= 1500, 2, ifelse(power >= 800, 1, 0)))
ignorehitpause = 1

; --- PROGRESSIVE BATTLE-WORN DAMAGE GRIT (Visible bruised pulse / combat intensity when HP < 40%) ---
[State -2, BattleWornGrit]
type = PalFX
trigger1 = roundstate = 2 && life > 0 && life < (lifemax * 0.40) && (gametime % 24 = 0) && stateno != [745, 748]
time = 5
add = 28, -12, -12
ignorehitpause = 1

; --- PHASE 2.6 EXACT L1 (d) STATE MACHINE:
;   * Pure Hold L1 -> DOES NOTHING!
;   * Single Quick Tap L1 -> Instant Transmission / Vanish (State 740, 1000 Ki) after 7f Tap-Then-Hold check!
;   * Tap-Then-Hold L1 -> Cancels Vanish (0 Ki!) -> Close Range (<=165px) Counter Breaker (745) | Mid/Far (>165px) Ki Deflect (749)!
;   * Staying on L1 after triggering 745/749 -> var(21)=1 latch stays set until L1 released -> DOES NOTHING! ---
[State -2, Clear L1 Vanish Pulse]
type = VarSet
trigger1 = 1
v = 24
value = 0
ignorehitpause = 1

; Fire single-tap Vanish pulse ONLY if countdown var(37) reaches 1 without a second L1 press!
[State -2, FireConfirmedSingleTapVanish]
type = VarSet
trigger1 = var(37) = 1 && command != "hold_d"
v = 24
value = 1
ignorehitpause = 1

[State -2, DecVanishConfirmTimer]
type = VarAdd
trigger1 = var(37) > 0
v = 37
value = -1
ignorehitpause = 1

[State -2, DecTapHoldWindow]
type = VarAdd
trigger1 = var(36) > 0 && command != "hold_d"
v = 36
value = -1
ignorehitpause = 1

; On fresh press of L1 while Tap-Then-Hold window var(36) > 0: CANCEL Vanish & ARM Tap-Then-Hold (var(38) = 1)!
[State -2, ArmTapThenHoldOnSecondPress]
type = VarSet
trigger1 = command = "hold_d" && var(20) = 0 && var(36) > 0
v = 38
value = 1
ignorehitpause = 1

[State -2, CancelVanishOnSecondPress]
type = VarSet
trigger1 = command = "hold_d" && var(37) > 0
v = 37
value = 0
ignorehitpause = 1

; On clean quick tap release (1..14 ticks, unused): EVEN IF var(38)=1 (rapid double-tap!), fire Vanish cleanly!
; Only HOLDING the second press (>= 6 ticks while var(38)=1) enters Counter Break (745) or Ki Deflect (749)!
[State -2, OpenTapHoldWindowOnRelease]
type = VarSet
trigger1 = command != "hold_d" && var(20) = [1, 14] && var(21) = 0
v = 36
value = 18
ignorehitpause = 1

[State -2, ArmSingleTapVanishOnRelease]
type = VarSet
trigger1 = command != "hold_d" && var(20) = [1, 14] && var(21) = 0
v = 37
value = 4
ignorehitpause = 1

[State -2, ClearTapHoldArmOnRelease]
type = VarSet
trigger1 = command != "hold_d"
v = 38
value = 0
ignorehitpause = 1

[State -2, Reset L1 Hold]
type = VarSet
trigger1 = command != "hold_d"
v = 20
value = 0
ignorehitpause = 1

[State -2, Reset L1 Used]
type = VarSet
trigger1 = command != "hold_d"
v = 21
value = 0
ignorehitpause = 1

[State -2, Inc L1 Hold]
type = VarAdd
trigger1 = command = "hold_d"
v = 20
value = 1
ignorehitpause = 1

; --- R1 (z) Hold-Only Special Wheel Tracker (Tapping R1 intentionally triggers NOTHING!) ---
[State -2, Clear R1 Release]
type = VarSet
trigger1 = 1
v = 25
value = 0

[State -2, Reset R1 Hold]
type = VarSet
trigger1 = command != "hold_z"
v = 22
value = 0

[State -2, Reset R1 Used]
type = VarSet
trigger1 = command != "hold_z"
v = 23
value = 0

[State -2, Inc R1 Hold]
type = VarAdd
trigger1 = command = "hold_z"
v = 22
value = 1

[State -2, LatchR1OnAnyFacePress]
type = VarSet
trigger1 = command = "hold_z" && (command = "x" || command = "y" || command = "a" || command = "b")
v = 23
value = 1
ignorehitpause = 1

; --- Hold R1 (>= 5 ticks): 4-STAR DRAGON BALL RADIAL SPECIAL WHEEL (Top=△, Right=○, Bottom=×, Left=□) ---
[State -2, Show R1 Palette Base]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 5 && roundstate = 2 && !NumExplod(2100)
anim = 2100 + __WHEEL__
ID = 2100
postype = left
pos = ifelse(teamside = 1, 16, 784), 450
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 0 Square Left (500+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 5 && roundstate = 2 && power >= 500 && !NumExplod(2101)
anim = 2101 + __WHEEL__
ID = 2101
postype = left
pos = ifelse(teamside = 1, 16, 784), 450
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 1 Triangle Top (1000+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 5 && roundstate = 2 && power >= 1000 && !NumExplod(2102)
anim = 2102 + __WHEEL__
ID = 2102
postype = left
pos = ifelse(teamside = 1, 16, 784), 450
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 2 Circle Right (500+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 5 && roundstate = 2 && power >= 500 && !NumExplod(2103)
anim = 2103 + __WHEEL__
ID = 2103
postype = left
pos = ifelse(teamside = 1, 16, 784), 450
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 3 Cross Bottom ULTIMATE (2000+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 5 && roundstate = 2 && power >= 2000 && !NumExplod(2104)
anim = 2104 + __WHEEL__
ID = 2104
postype = left
pos = ifelse(teamside = 1, 16, 784), 450
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Hide Base]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2) && NumExplod(2100)
ID = 2100
ignorehitpause = 1

[State -2, Hide Slot 0]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 500) && NumExplod(2101)
ID = 2101
ignorehitpause = 1

[State -2, Hide Slot 1]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 1000) && NumExplod(2102)
ID = 2102
ignorehitpause = 1

[State -2, Hide Slot 2]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 500) && NumExplod(2103)
ID = 2103
ignorehitpause = 1

[State -2, Hide Slot 3]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 2000) && NumExplod(2104)
ID = 2104
ignorehitpause = 1
"""


def strip_statedefs(cns_text, nums):
    """Remove stock Statedef blocks that DBZ Pain overrides cleanly (zero duplicate Statedefs)."""
    pattern = re.compile(
        r"(?ms)^\[Statedef\s+(?:" + "|".join(str(n) for n in nums) + r")\b[^\]]*\].*?(?=^\[Statedef\s|\Z)"
    )
    return pattern.sub("", cns_text)


def build_fighter(slug, display_name, manifest_base, manifest_ss, xscale, yscale, attack_power, speed_mult):
    char_dir = os.path.join(IKEMEN, "chars", slug)
    os.makedirs(char_dir, exist_ok=True)
    pre = slug_prefix(slug)
    is_vegeta = (pre == "vegeta")
    max_form = 5 if is_vegeta else 2

    def load_extra_form_sprites(is_ss_alt=False):
        extra = []
        ss2_manifest = None if is_vegeta else json.load(open(os.path.join(SLICES, "gohan_ss2_manifest.json")))

        # Extra canonical form clean banks (200/300/400)
        if is_vegeta:
            for grp, tag in [(200, "vegeta_ssg"), (300, "vegeta_ssb"), (400, "vegeta_ue")]:
                for item in manifest_ss:
                    extra.append({
                        "grp": grp, "idx": item["idx"],
                        "path": os.path.join(SLICES, f"{tag}_{item['idx']:02d}.png"),
                        "ax": item["ax"], "ay": item["ay"],
                    })
        else:
            for item in ss2_manifest:
                extra.append({
                    "grp": 200, "idx": item["idx"],
                    "path": item["path"],
                    "ax": item["ax"], "ay": item["ay"],
                })

        # M4.2 Live Progressive Battle-Damage Banks:
        #   Tier 1 (<=65% HP): grp 1000 + formGrp (1000, 1100, 1200, 1300, 1400)
        #   Tier 2 (<=35% HP): grp 1500 + formGrp (1500, 1600, 1700, 1800, 1900)
        dmg_forms = []
        if not is_ss_alt:
            dmg_forms.append((0, pre, manifest_base))
        dmg_forms.append((100, f"{pre}_ss", manifest_ss))
        if is_vegeta:
            dmg_forms.extend([
                (200, "vegeta_ssg", manifest_ss),
                (300, "vegeta_ssb", manifest_ss),
                (400, "vegeta_ue", manifest_ss),
            ])
        else:
            dmg_forms.append((200, "gohan_ss2", ss2_manifest))

        for base_grp, tag, mf in dmg_forms:
            for tier, grp_off in [(1, 1000), (2, 1500)]:
                for item in mf:
                    extra.append({
                        "grp": grp_off + base_grp, "idx": item["idx"],
                        "path": os.path.join(SLICES, f"{tag}_d{tier}_{item['idx']:02d}.png"),
                        "ax": item["ax"], "ay": item["ay"],
                    })
        return extra

    # Build SFF v2 containing Base (grp 0), SSJ (grp 100), SSJ2 / SSG / SSB / Ultra Ego banks, Progressive Damage Banks (1000..1900), Portraits (9000), and all FX!
    sprites = [
        {"grp": 9000, "idx": 0, "path": os.path.join(SLICES, f"{pre}_port0.png"), "ax": 0, "ay": 0},
        {"grp": 9000, "idx": 1, "path": os.path.join(SLICES, f"{pre}_port1.png"), "ax": 0, "ay": 0},
    ]
    for item in manifest_base:
        sprites.append({"grp": 0, "idx": item["idx"], "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
    for item in manifest_ss:
        sprites.append({"grp": 100, "idx": item["idx"], "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
    sprites.extend(load_extra_form_sprites(False))
    sprites.extend(fx_sprites_for(slug))

    write_sff_v2(os.path.join(char_dir, f"{slug}.sff"), sprites)

    # Copy battle-tested kfm720 audio & command/state skeleton, customized for DBZ Pain
    kfm_dir = os.path.join(IKEMEN, "chars", "kfm720")
    # Fighter banks include recorded exertions in group 9500.
    if not os.path.isfile(os.path.join(char_dir, f"{slug}.snd")):
        raise FileNotFoundError(f"Restore {slug}.snd from Git before building")

    # Write multi-form AIR containing Base + all Canon Transformation banks!
    base_banks = [(0, 0), (10000, 100), (20000, 200), (30000, 300), (40000, 400)] if is_vegeta else [(0, 0), (10000, 100), (20000, 200)]
    with open(os.path.join(char_dir, f"{slug}.air"), "w") as f:
        f.write(build_air(form_banks=base_banks, is_vegeta=is_vegeta))

    # Customize CMD (Phase 2 character-specific DBZ Pain CMD — zero KFM ghosts, 5-frame buffer, strict hold_z isolation!)
    cmd = render_fighter_cmd(is_vegeta)
    with open(os.path.join(char_dir, f"{slug}.cmd"), "w") as f:
        f.write(cmd)

    # Customize CNS: replace KFM's sluggish moon-jump physics with crisp, blazing HYPER DBZ / CPS-3 physics!
    cns_raw = open(os.path.join(kfm_dir, "kfm720.cns"), "r").read()
    cns_raw = strip_statedefs(cns_raw, [0, 11, 20, 100, 105, 120, 130, 131, 132, 140, 150, 151, 152, 153, 154, 155, 191, 200, 210, 230, 410, 600, 610, 630, 800, 810, 820, 1200, 1300, 1310, 1320, 1330, 1340, 1350, 1351])
    cns_raw = re.sub(r"(?m)^IntPersistIndex\s*=\s*\d+", "IntPersistIndex = 50", cns_raw, count=1)

    def build_remap_presets(is_ss_alt):
        form_groups = [100, 200, 300, 400] if is_vegeta else [100, 200]
        src_groups = form_groups if is_ss_alt else ([0] + form_groups)
        pose_indices = list(range(19 if is_vegeta else 18)) + list(REACTION_POSES) + list(ATTACK_POSES)
        blocks = ["\n; --- IKEMEN GO Renderer-Level Form + Progressive Battle-Damage Sprite Remap Presets ---"]
        # Base damaged tiers (fallback to SSJ damaged banks on _ssj slot so every preset name resolves cleanly)
        for tier, grp_off in [(1, 1000), (2, 1500)]:
            dst = grp_off + (100 if is_ss_alt else 0)
            blocks.append(f"\n[RemapPreset form0_d{tier}]")
            for sg in src_groups:
                for i in pose_indices:
                    blocks.append(f"{sg},{i} = {dst},{i}")
        # All form slots (100..400) x Damage Tiers (d0=Fresh, d1=<=65% Torn/Scuffed, d2=<=35% Shredded/Bloodied)
        for fg in [100, 200, 300, 400]:
            actual_fg = fg if (is_vegeta or fg <= 200) else 200
            for tier, grp_off in [(0, 0), (1, 1000), (2, 1500)]:
                dst = grp_off + actual_fg
                blocks.append(f"\n[RemapPreset form{fg}_d{tier}]")
                if not is_vegeta and fg == 200:
                    for i in CELL_POSES:
                        blocks.append(f"200,{i} = {dst},{i}")
                if is_vegeta and fg == 400:
                    for i in EGO_POSES:
                        blocks.append(f"400,{i} = {dst},{i}")
                for sg in src_groups:
                    for i in pose_indices:
                        blocks.append(f"{sg},{i} = {dst},{i}")
        return "\n".join(blocks) + "\n"
    cns_raw = re.sub(r"(?m)^life\s*=\s*\d+", "life = 1295", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^attack\s*=\s*\d+", f"attack = {attack_power}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^xscale\s*=\s*[0-9.]+", f"xscale = {xscale}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^yscale\s*=\s*[0-9.]+", f"yscale = {yscale}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^walk\.fwd\s*=\s*[0-9.]+", f"walk.fwd = {round(13.4 * speed_mult, 1)}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^walk\.back\s*=\s*-[0-9.]+", f"walk.back = -{round(11.4 * speed_mult, 1)}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^run\.fwd\s*=\s*[0-9.]+,\s*0", f"run.fwd = {round(26.5 * speed_mult, 1)}, 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^jump\.neu\s*=\s*0,-[0-9.]+", "jump.neu = 0,-29.0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^jump\.back\s*=\s*-[0-9.]+,-[0-9.]+", "jump.back = -11.6,-29.0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^jump\.fwd\s*=\s*[0-9.]+,-[0-9.]+", "jump.fwd = 12.8,-29.0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^yaccel\s*=\s*[0-9.]+", "yaccel = 2.05", cns_raw, count=1)
    # Fix kfm720's underground groundlevel offsets (100/40/60/48 -> 0) so fighters NEVER sink below the stage floor or freeze in State 5050!
    cns_raw = re.sub(r"(?m)^air\.gethit\.groundlevel\s*=\s*\d+", "air.gethit.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^air\.gethit\.groundrecover\.groundlevel\s*=\s*\d+", "air.gethit.groundrecover.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^air\.gethit\.trip\.groundlevel\s*=\s*\d+", "air.gethit.trip.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^down\.bounce\.groundlevel\s*=\s*\d+", "down.bounce.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^down\.bounce\.offset\s*=\s*0,\s*\d+", "down.bounce.offset = 0, 0", cns_raw, count=1)
    # Replace KFM victory quotes with authentic DBZ Pain Gohan / Vegeta quotes!
    if is_vegeta:
        dbz_quotes = '[Quotes]\nvictory1 = "Know your place! You never stood a chance against the Prince of all Saiyans."\nvictory2 = "Pathetic! Even Kakarot put up more of a fight than that."\nvictory3 = "My Saiyan pride is absolute. Train a thousand years and you still won\'t touch me."\nvictory4 = "Hakai... my battle spirit only burns hotter the harder you strike!"\n'
    else:
        dbz_quotes = '[Quotes]\nvictory1 = "I don\'t like fighting... but I\'ll never let anyone hurt the people I love."\nvictory2 = "Dad, Piccolo—thank you for believing in my hidden power."\nvictory3 = "Once I snap, there\'s no holding back anymore!"\nvictory4 = "Let\'s train again sometime—you pushed me to a whole new level!"\n'
    cns_raw = re.sub(r"(?ms)^\[Quotes\].*?(?=^\[ja\.Quotes\]|\Z)", dbz_quotes + "\n", cns_raw, count=1)
    cns_base = cns_raw.replace("[Quotes]", build_remap_presets(False) + "\n[Quotes]", 1) + "\n" + render_fighter_cns(is_vegeta, max_form, 0, 0)
    with open(os.path.join(char_dir, f"{slug}.cns"), "w") as f:
        f.write(cns_base)

    # Write Fighter DEF
    def_txt = f"""; DBZ Pain Fighter - {display_name}
[Info]
name = "{display_name}"
displayname = "{display_name}"
versiondate = 12,19,2026
mugenversion = 1.1
author = "DBZ Pain"
pal.defaults = 1
localcoord = 1280,720

[Files]
cmd     = {slug}.cmd
cns     = {slug}.cns
st      = {slug}.cns
stcommon = common1.cns
sprite  = {slug}.sff
anim    = {slug}.air
sound   = {slug}.snd

[Palette Keymap]
x = 1
y = 1
z = 1
a = 1
b = 1
c = 1
"""
    with open(os.path.join(char_dir, f"{slug}.def"), "w") as f:
        f.write(def_txt)

    # Also create Super Saiyan playable alternate slot (starts at SSJ & can STILL climb to SSJ2 / SSG / SSB / Ultra Ego!)
    ss_slug = f"{slug}_ssj"
    ss_dir = os.path.join(IKEMEN, "chars", ss_slug)
    os.makedirs(ss_dir, exist_ok=True)
    shutil.copy2(os.path.join(char_dir, f"{slug}.snd"), os.path.join(ss_dir, f"{ss_slug}.snd"))
    shutil.copy2(os.path.join(char_dir, f"{slug}.cmd"), os.path.join(ss_dir, f"{ss_slug}.cmd"))
    ss_sprites = [
        {"grp": 9000, "idx": 0, "path": os.path.join(SLICES, f"{pre}_ss_port0.png"), "ax": 0, "ay": 0},
        {"grp": 9000, "idx": 1, "path": os.path.join(SLICES, f"{pre}_ss_port1.png"), "ax": 0, "ay": 0},
    ]
    for item in manifest_ss:
        ss_sprites.append({"grp": 100, "idx": item["idx"], "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
    ss_sprites.extend(load_extra_form_sprites(True))
    ss_sprites.extend(fx_sprites_for(slug))
    write_sff_v2(os.path.join(ss_dir, f"{ss_slug}.sff"), ss_sprites)
    ss_banks = [(0, 100), (10000, 100), (20000, 200), (30000, 300), (40000, 400)] if is_vegeta else [(0, 100), (10000, 100), (20000, 200)]
    with open(os.path.join(ss_dir, f"{ss_slug}.air"), "w") as f:
        f.write(build_air(form_banks=ss_banks, is_vegeta=is_vegeta))
    ss_cns = re.sub(r"(?m)^attack\s*=\s*\d+", f"attack = {int(attack_power * 1.12)}", cns_raw, count=1).replace("[Quotes]", build_remap_presets(True) + "\n[Quotes]", 1) + "\n" + \
             render_fighter_cns(is_vegeta, max_form, 1, 10000)
    with open(os.path.join(ss_dir, f"{ss_slug}.cns"), "w") as f:
        f.write(ss_cns)
    ss_def = def_txt.replace(f'name = "{display_name}"', f'name = "SSJ {display_name}"') \
                    .replace(f'displayname = "{display_name}"', f'displayname = "SSJ {display_name}"') \
                    .replace(f"{slug}.", f"{ss_slug}.")
    with open(os.path.join(ss_dir, f"{ss_slug}.def"), "w") as f:
        f.write(ss_def)
    print(f"Built IKEMEN GO fighter {slug} + {ss_slug} (M4 Multi-Form Canon Transformation Ladder: {max_form} forms!)")


def slug_prefix(slug):
    return "gohan" if "gohan" in slug else "vegeta"


def build_screenpack():
    src_dir = os.path.join(IKEMEN, "data", "mugen1")
    dst_dir = os.path.join(IKEMEN, "data", "dbzpain")
    os.makedirs(dst_dir, exist_ok=True)

    # Patch fight.sff with AUTHENTIC DBZ SCOUTER-SHAPED HEALTH BAR (900/901) & WHITE-TRIM KI VISOR (910/911)!
    patch_system_sff(
        os.path.join(src_dir, "fight.sff"),
        os.path.join(dst_dir, "fight.sff"),
        [
            {"grp": 900, "idx": 0, "path": os.path.join(SLICES, "hud_life_frame.png"), "ax": 464, "ay": 0},
            {"grp": 901, "idx": 0, "path": os.path.join(SLICES, "hud_life_fill.png"), "ax": 390, "ay": 0},
            {"grp": 910, "idx": 0, "path": os.path.join(SLICES, "hud_scouter_frame.png"), "ax": 260, "ay": 0},
            {"grp": 911, "idx": 0, "path": os.path.join(SLICES, "hud_scouter_fill.png"), "ax": 234, "ay": 0},
        ],
    )

    fight_def = open(os.path.join(src_dir, "fight.def"), "r", encoding="utf-8-sig").read()
    # Position & align authentic DBZ Scouter-shaped Lifebar (white Saiyan earpiece on outside, emerald lens visor filling cleanly!)
    fight_def = fight_def.replace("p1.pos    = 590,40", "p1.pos    = 590,30", 1)
    fight_def = fight_def.replace("p2.pos    = 690,40", "p2.pos    = 690,30", 1)
    fight_def = fight_def.replace("p1.bg0.anim = 10", ";p1.bg0.anim = 10", 1)
    fight_def = fight_def.replace("p2.bg0.anim = 10", ";p2.bg0.anim = 10", 1)
    fight_def = fight_def.replace("p1.bg1.spr = 11,0", "p1.bg1.spr = 900,0")
    fight_def = fight_def.replace("p2.bg1.spr = 11,0", "p2.bg1.spr = 900,0")
    fight_def = fight_def.replace("p1.front.spr = 13,0", "p1.front.spr = 901,0")
    fight_def = fight_def.replace("p2.front.spr = 13,0", "p2.front.spr = 901,0")
    fight_def = fight_def.replace("p1.front.offset = -6,6", "p1.front.offset = -10,15", 1)
    fight_def = fight_def.replace("p2.front.offset = 6,6", "p2.front.offset = 10,15", 1)
    fight_def = fight_def.replace("p1.shift.spr = 13,0", "p1.shift.spr = 901,0")
    fight_def = fight_def.replace("p2.shift.spr = 13,0", "p2.shift.spr = 901,0")
    fight_def = fight_def.replace("p1.shift.offset = -6,6", "p1.shift.offset = -10,15", 1)
    fight_def = fight_def.replace("p2.shift.offset = 6,6", "p2.shift.offset = 10,15", 1)
    fight_def = fight_def.replace("p1.mid.offset = -6,6", "p1.mid.offset = -10,15", 1)
    fight_def = fight_def.replace("p2.mid.offset = 6,6", "p2.mid.offset = 10,15", 1)
    fight_def = fight_def.replace("p1.range.x  = -6,-433", "p1.range.x  = -10,-400", 1)
    fight_def = fight_def.replace("p2.range.x = 6,433", "p2.range.x = 10,400", 1)
    # Position & align matching white-trim Scouter Ki Powerbar right underneath (y=90)
    fight_def = fight_def.replace("p1.pos    = 590,70", "p1.pos    = 590,90")
    fight_def = fight_def.replace("p2.pos    = 690,70", "p2.pos    = 690,90")
    fight_def = fight_def.replace("p1.bg0.anim = 40", ";p1.bg0.anim = 40")
    fight_def = fight_def.replace("p2.bg0.anim = 40", ";p2.bg0.anim = 40")
    fight_def = fight_def.replace("p1.bg1.spr = 41,0", "p1.bg1.spr = 910,0")
    fight_def = fight_def.replace("p2.bg1.spr = 41,0", "p2.bg1.spr = 910,0")
    fight_def = fight_def.replace("p1.front.anim = 43", "p1.front.spr = 911,0")
    fight_def = fight_def.replace("p2.front.anim = 43", "p2.front.spr = 911,0")
    fight_def = fight_def.replace("p1.front.offset = -6,4", "p1.front.offset = -8,6")
    fight_def = fight_def.replace("p2.front.offset = 6,4", "p2.front.offset = 8,6")
    fight_def = fight_def.replace("p1.range.x = -6,-245", "p1.range.x = -8,-242")
    fight_def = fight_def.replace("p2.range.x  = 6,245", "p2.range.x  = 8,242")
    fight_def = fight_def.replace("p1.counter.font = 4,0, 0, 242,242,255", "p1.counter.font = 4,0, 0, 80,255,130")
    fight_def = fight_def.replace("p2.counter.font = 4,0, 0, 242,242,255", "p2.counter.font = 4,0, 0, 80,255,130")
    with open(os.path.join(dst_dir, "fight.def"), "w", encoding="utf-8") as f:
        f.write(fight_def)
    print(f"Wrote Authentic DBZ Scouter-Shaped Health Bar & Ki Visor HUD -> {dst_dir}/fight.def & fight.sff")

    patch_system_sff(
        os.path.join(src_dir, "system.sff"),
        os.path.join(dst_dir, "system.sff"),
        [
            {"grp": 999, "idx": 0, "path": os.path.join(SLICES, "title_logo.png"), "ax": 340, "ay": 176},
            {"grp": 999, "idx": 1, "path": os.path.join(SLICES, "title_bg.png"), "ax": 0, "ay": 0},
        ],
    )

    sys_def = open(os.path.join(src_dir, "system.def"), "r", encoding="utf-8-sig").read()
    sys_def = sys_def.replace('name = "MUGEN1"', 'name = "DBZ PAIN"')
    sys_def = sys_def.replace("author = \"Elecbyte\"", 'author = "DBZ Pain"')
    # Replace TitleBGdef section with our gritty Rocky Wasteland + forged Chrome DBZ PAIN MSL logo!
    # Note: In MUGEN/IKEMEN GO TitleBG, X=0 is horizontal center of the 1280px screen!
    title_block = """[TitleBGdef]
bgclearcolor = 8,7,10

[TitleBG Wasteland Backdrop]
type  = normal
spriteno = 999, 1
layerno = 0
start = -640, 0
mask = 0

[TitleBG Dark Dim]
type  = normal
spriteno = 100, 0
layerno = 0
start = -640, 0
tile = 1, 1
trans = sub
alpha = 180, 256

[TitleBG Chrome DBZ PAIN Logo]
type  = normal
spriteno = 999, 0
layerno = 0
start = 0, 215
mask = 1
"""
    sys_def = re.sub(
        r"\[TitleBGdef\].*?(?=\n;[-]+\n\[Infobox\]|\n\[Infobox\])",
        title_block + "\n",
        sys_def,
        flags=re.S,
    )
    # Disable auto-launching AI Demo Mode on Title Screen so the game never moves on its own!
    sys_def = re.sub(
        r"(\[Demo Mode\]\s*\n)enabled\s*=\s*\d+",
        r"\1enabled = 0",
        sys_def,
        count=1,
    )
    # Move title menu cleanly centered under our forged chrome logo
    sys_def = re.sub(r"(?m)^menu\.pos\s*=\s*\d+,\s*\d+", "menu.pos = 640, 448", sys_def, count=1)
    # Tighten Character Select grid to clean 1x4 DBZ Pain roster row (zero empty boxes, wrapping enabled!)
    sys_def = re.sub(r"(?m)^rows\s*=\s*\d+", "rows = 1", sys_def, count=1)
    sys_def = re.sub(r"(?m)^columns\s*=\s*\d+", "columns = 4", sys_def, count=1)
    sys_def = re.sub(r"(?m)^wrapping\s*=\s*\d+", "wrapping = 1", sys_def, count=1)
    sys_def = re.sub(r"(?m)^pos\s*=\s*479,\s*128", "pos = 420, 175", sys_def, count=1)
    sys_def = re.sub(r"(?m)^showemptyboxes\s*=\s*\d+", "showemptyboxes = 0", sys_def, count=1)
    sys_def = re.sub(r"(?m)^moveoveremptyboxes\s*=\s*\d+", "moveoveremptyboxes = 0", sys_def, count=1)
    with open(os.path.join(dst_dir, "system.def"), "w", encoding="utf-8") as f:
        f.write(sys_def)
    print(f"Wrote DBZ Pain Screenpack -> {dst_dir}/system.def")


def update_select_and_config():
    # Update select.def with our DBZ Pain roster and stages!
    sel_path = os.path.join(IKEMEN, "data", "select.def")
    sel = open(sel_path, "r", encoding="utf-8-sig").read()
    sel = sel.replace(
        "kfmZ, stages/kfm.def\nkfm720, stages/kfm.def, order=0",
        "teen_gohan, stages/rocky_wasteland.def\nvegeta, stages/rocky_wasteland.def\nteen_gohan_ssj, stages/rocky_wasteland.def\nvegeta_ssj, stages/sunset_overpass.def",
    )
    sel = sel.replace(
        "stages/stage1.def\nstages/kfm.def\nstages/stage0.def\nstages/stage0-720.def",
        "stages/rocky_wasteland.def\nstages/sunset_overpass.def",
    )
    with open(sel_path, "w", encoding="utf-8") as f:
        f.write(sel)
    print("Updated ikemen/data/select.def with DBZ Pain roster & stages")

    # Preserve existing complete 96-key save/config.json (updating only DBZ Pain settings)
    save_dir = os.path.join(IKEMEN, "save")
    os.makedirs(save_dir, exist_ok=True)
    cfg_path = os.path.join(save_dir, "config.json")
    cfg = json.load(open(cfg_path, "r", encoding="utf-8")) if os.path.exists(cfg_path) else {}
    cfg.update({
        "Motif": "data/dbzpain/system.def",
        "GameWidth": 1280,
        "GameHeight": 720,
        "WindowTitle": "DBZ PAIN",
        "Fullscreen": False,
        "MSAA": False,
        "ZoomActive": True,
        "ExternalShaders": [],
        "ControllerStickSensitivity": 0.35,
    })
    # PS5 DualSense macOS GLFW Budokai / Hyper DBZ / Xenoverse mapping:
    # Left Analog Stick axes (leftx=a0, lefty=a1): UP=-3 (a1 < -0.35), DOWN=-4 (a1 > +0.35), LEFT=-1 (a0 < -0.35), RIGHT=-2 (a0 > +0.35)
    # (Note: D-Pad hat buttons are 15=Up, 17=Down, 18=Left, 16=Right; IKEMEN GO v0.99.0 binds 1 directional source per slot.)
    # A=Cross(1) Kick, B=Circle(2) Soft Ki Blast, C=R2(7) Hold to Charge Ki,
    # X=Square(0) Light Chain, Y=Triangle(3) Heavy/Launch, Z=R1(5) Tap=Hard Ki Blast / Hold=Special Palette,
    # START=Create(8), D=L1(4) Tap=1-Bar Instant Transmission / Hold=Counter Breaker, W=L2(6) Block, MENU=Options(9) Pause!
    if "JoystickConfig" in cfg and len(cfg["JoystickConfig"]) > 0:
        cfg["JoystickConfig"][0]["Buttons"] = [
            "-3", "-4", "-1", "-2",
            "1", "2", "7",
            "0", "3", "5",
            "8", "4", "6", "9"
        ]
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    print(f"Updated {cfg_path} ({len(cfg)} keys preserved, DualSense Budokai mapping applied)")


GOHAN_CMD_R1_SPECIALS = """
; TEEN GOHAN — PHASE 2 APPROVED KIT (CD-07/09):
;   R1+Square (500): Masenko | R1+Triangle (1000): Kamehameha | R1+Circle (500): Super Dragon Flight (Melee Anti-Air) | R1+Cross (2000): Super Kamehameha / Raging Masenko / SSJ2 Father-Son

; MID-AIR R1 + Triangle (y) at 1000+ Power: Aerial Super Kamehameha (cancelable from Air Normals, Air Masenko, & Super Dragon Flight!)
[State -1, Gohan Mid-Air Super Kamehameha]
type = ChangeState
value = 3056
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 1018 && time >= 10
trigger5 = (stateno = 1116 || stateno = 1118) && movehit
trigger6 = stateno = 750 && movecontact

; MID-AIR R1 + Square (x) at 500+ Power: Aerial Masenko (fast downward-angled golden burst beam)
[State -1, Gohan Mid-Air Masenko]
type = ChangeState
value = 1018
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 750 && movecontact

; MID-AIR R1 + Circle (b) at 500+ Power: Aerial Super Dragon Flight (rising melee juggle uppercut)
[State -1, Gohan Mid-Air Super Dragon Flight]
type = ChangeState
value = 1118
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 750 && movecontact

; NOTE: Tapping R1 in mid-air intentionally triggers NOTHING (Circle handles Air Soft Ki Blast!).

; R1 + Cross (a) at 2000+ Power: Super Kamehameha / Raging Masenko / SSJ2 Father-Son
[State -1, Gohan R1+Cross form ultimate]
type = ChangeState
value = 3060
triggerall = !(enemynear, var(52)) || ((enemynear, stateno = 3060) && (enemynear, time <= 12))
triggerall = command = "hold_z" && command = "a"
triggerall = power >= 2000
trigger1 = statetype != A && (ctrl || stateno = 720 || stateno = [120,132])
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1015 && time >= 12

; R1 + Triangle (y) at 1000+ Power: SUPER KAMEHAMEHA (Super-cancelable from Normals, Chord Specials, & Masenko!)
[State -1, Gohan R1+Triangle Super Kamehameha]
type = ChangeState
value = 3055
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1015 && time >= 12

; R1 + Square (x) at 500+ Power: MASENKO (Fast golden forehead burst beam!)
[State -1, Gohan R1+Square Masenko]
type = ChangeState
value = 1015
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact

; R1 + Circle (b) at 500+ Power: SUPER DRAGON FLIGHT (Invulnerable-startup Melee Rising Anti-Air Launcher!)
[State -1, Gohan R1+Circle Super Dragon Flight]
type = ChangeState
value = 1116
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [200, 240]) && movecontact
trigger4 = (stateno = [400, 440]) && movecontact
trigger5 = (stateno = 1000 || stateno = 1200) && movecontact

; Super Dragon Flight Hit -> Seamless Flight Cancel (Tap Up after rising anti-air connects!)
[State -1, Gohan Super Dragon Flight -> Flight Cancel]
type = ChangeState
value = 755
trigger1 = (stateno = 1116 || stateno = 1118) && movehit && time >= 12
trigger1 = command = "dbz_up_tap" || (command = "holdup" && time >= 10)
"""

VEGETA_CMD_R1_SPECIALS = """
; VEGETA — PHASE 2.5 APPROVED KIT (CD-08/09 — BIG BANG & GALICK GUN SWAPPED!):
;   R1+Square (500): Spirit Breaking Cannon (Rush Combo) | R1+Triangle (1000): BIG BANG ATTACK (Super Sphere + Cataclysmic Dome)
;   R1+Circle (500): GALICK GUN (Side-Coil Violet Beam)  | R1+Cross (2000): Close (<=320px) Pain Rush | Mid/Long (>320px) Final Flash

; MID-AIR R1 + Triangle (y) at 1000+ Power: AERIAL BIG BANG ATTACK (One-Arm Palm Super Sphere + Massive Sky-Dome Detonation!)
[State -1, Vegeta Mid-Air Big Bang Attack]
type = ChangeState
value = 3056
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000 && numprojid(3056) < 1
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 1018 && time >= 12
trigger5 = stateno = 1118 && time >= 10
trigger6 = stateno = 750 && movecontact

; MID-AIR R1 + Square (x) at 500+ Power: Aerial Spirit Breaking Rush (homing dive-rush -> cancelable into Air Big Bang!)
[State -1, Vegeta Mid-Air Spirit Breaking Rush]
type = ChangeState
value = 1018
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 750 && movecontact

; MID-AIR R1 + Circle (b) at 500+ Power: Saiyan Saga Downward Aerial Galick Gun!
[State -1, Vegeta Mid-Air Galick Gun]
type = ChangeState
value = 1118
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 750 && movecontact

; NOTE: Tapping R1 in mid-air intentionally triggers NOTHING (Circle handles Air Soft Ki Blast!).

; R1 + Cross (a) at 2000+ Power — CLOSE RANGE (<= 320px): PAIN RUSH (CD-09 Dual-DNA Close-Range Alternate!)
[State -1, Vegeta R1+Cross Close-Range Pain Rush]
type = ChangeState
value = 3065
triggerall = !(enemynear, var(52))
triggerall = command = "hold_z" && command = "a"
triggerall = var(40) != 5 || command != "holdfwd"
triggerall = power >= 2000 && p2bodydist x <= 320 && !(enemynear, stateno = 3060)
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16

; Ultra Ego. Neutral at distance, forward reserves Final Flash.
[State -1, Sphere of Destruction]
type = ChangeState
value = 3068
triggerall = command = "hold_z" && command = "a" && command != "holdfwd"
triggerall = power >= 2000 && var(40) = 5 && p2bodydist x > 320
triggerall = !(enemynear, var(52)) && !(enemynear, stateno = 3060)
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16

; R1 + Cross (a) at 2000+ Power — MID/LONG RANGE (> 320px): FINAL FLASH!
[State -1, Vegeta R1+Cross Final Flash]
type = ChangeState
value = 3060
triggerall = !(enemynear, var(52)) || ((enemynear, stateno = 3060) && (enemynear, time <= 12))
triggerall = command = "hold_z" && command = "a"
triggerall = power >= 2000 && (p2bodydist x > 320 || (enemynear, stateno = 3060) || (var(40) = 5 && command = "holdfwd"))
trigger1 = statetype != A && (ctrl || stateno = 720 || stateno = [120,132])
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16

; R1 + Triangle (y) at 1000+ Power: BIG BANG ATTACK (One-Arm Palm Super Sphere + Massive Screen Shake + Mushroom-Dome Detonation!)
[State -1, Vegeta R1+Triangle Big Bang Attack]
type = ChangeState
value = 3055
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000 && numprojid(3055) < 1
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16
trigger6 = stateno = 1116 && time >= 14

; R1 + Square (x) at 500+ Power: SPIRIT BREAKING CANNON (Relentless Saiyan Rush-Down Combo + Point-Blank Gut Blast!)
[State -1, Vegeta R1+Square Spirit Breaking Cannon]
type = ChangeState
value = 1015
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; R1 + Circle (b) at 500+ Power: GALICK GUN (Iconic Saiyan Saga Side-Coil Royal Violet Beam!)
[State -1, Vegeta R1+Circle Galick Gun]
type = ChangeState
value = 1116
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
"""

GOHAN_PHASE2_STATES = """
;===========================================================================
; TEEN GOHAN — PHASE 2 UNIQUE MOVE KIT (CD-07 APPROVED)
;   - 1015 / 1018 (R1+Square, 500 Ki):  MASENKO (Fast Explosive Golden Forehead Beam)
;   - 3055 / 3056 (R1+Triangle, 1000):  SUPER KAMEHAMEHA (Blazing Multi-Hit Cyan-Gold Beam)
;   - 1116 / 1118 (R1+Circle, 500 Ki):  SUPER DRAGON FLIGHT (Invulnerable-Startup Melee Rising Anti-Air Launcher!)
;===========================================================================

;--- Teen Gohan R1 + Square: MASENKO (500 Ki — Authentic Forehead Stacked-Palm Charge -> High Golden Burst Beam!) ---
[Statedef 1015]
type = S
movetype = A
physics = S
anim = 1015
velset = 0, 0
ctrl = 0
poweradd = -500

[State 1015, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

; Authentic Golden Forehead Charge Spark right in front of Gohan's stacked brow palms!
[State 1015, ForeheadChargeOrb]
type = Explod
trigger1 = time = 1
anim = 2060
pos = 16, -280
postype = p1
bindtime = -1
removetime = 11
scale = 0.56, 0.56
sprpriority = 5
trans = add
ownpal = 1
removeongethit = 1

[State 1015, GoldenForeheadFlash]
type = PalFX
trigger1 = time = 1
time = 11
add = 125, 92, -25
sinadd = 40, 28, 0, 6

[State 1015, GroundRipple]
type = Explod
trigger1 = animelem = 2
anim = 2330
pos = 18, 4
postype = p1
removetime = 12
scale = 1.12, 1.12
sprpriority = -2
trans = add
ownpal = 1

[State 1015, MasenkoSnd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1015, MasenkoShake]
type = EnvShake
trigger1 = animelem = 2
time = 14
ampl = -8
freq = 95

; High shoulder/head-level GOLDEN-AMBER Masenko beam shaft (distinct from waist cyan Kamehameha!)
@beam(1015, 2, 110, -230, 2600)

[State 1015, MasenkoBeamProj]
type = Projectile
trigger1 = animelem = 2
ProjID = 1015
projanim = 2061
projhitanim = 2320
projremanim = 2320
projscale = 1.32, 1.22
projremove = 1
projremovetime = 62
projhits = 3
projmisstime = 3
velocity = 37, 0
offset = 168, -230
attr = S, SP
damage = 42, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 22
ground.velocity = -18, -7.5
air.velocity = -17, -8.5
fall = 1
fall.recover = 0

[State 1015, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Teen Gohan Mid-Air R1 + Square: AERIAL MASENKO (500 Ki — Forehead Stacked-Palm -> Downward Golden Burst!) ---
[Statedef 1018]
type = A
movetype = A
physics = N
anim = 1019
velset = -3.2, -2.2
ctrl = 0
poweradd = -500

[State 1018, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1018, ForeheadChargeOrb]
type = Explod
trigger1 = time = 1
anim = 2060
pos = 16, -270
postype = p1
bindtime = -1
removetime = 7
scale = 0.50, 0.50
sprpriority = 5
trans = add
ownpal = 1
removeongethit = 1

[State 1018, GoldenFlash]
type = PalFX
trigger1 = time = 1
time = 8
add = 125, 92, -25

[State 1018, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1018, Shake]
type = EnvShake
trigger1 = animelem = 2
time = 12
ampl = -7

@beam(1018, 2, 125, -230, ifelse(p2dist y > 35, 2601, 2602))

[State 1018, AirMasenkoProj]
type = Projectile
trigger1 = animelem = 2
ProjID = 1018
projanim = 2061
projhitanim = 2320
projremanim = 2320
projscale = 1.25, 1.15
projremove = 1
projremovetime = 60
projhits = 3
projmisstime = 3
velocity = 33, ifelse(p2dist y > 35, 14, 4)
offset = 152, -218
attr = A, SP
damage = 38, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 20
ground.velocity = -16, -8
air.velocity = -15, -8
fall = 1
fall.recover = 0

[State 1018, End]
type = ChangeState
trigger1 = time >= 22
value = ifelse(pos y < -35, 755, 50)
ctrl = 1

;--- Teen Gohan R1 + Circle: SUPER DRAGON FLIGHT (500 Ki — TRUE MELEE RISING ANTI-AIR LAUNCHER!) ---
[Statedef 1116]
type = A
movetype = A
physics = N
anim = 1116
velset = 0, 0
ctrl = 0
poweradd = -500

[State 1116, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

; True Anti-Air DP Invulnerability on startup frames (0..8)
[State 1116, AntiAirInvuln]
type = NotHitBy
trigger1 = time = [0, 8]
value = SCA, NA, SA, NP, SP, NT, ST

[State 1116, GoldenAfterImage]
type = AfterImage
trigger1 = time = 2
time = 24
length = 9
palbright = 95, 75, 15
trans = add

[State 1116, DragonBurstFlash]
type = PalFX
trigger1 = time = 3
time = 10
add = 110, 82, 10

[State 1116, TakeoffRipple]
type = Explod
trigger1 = time = 3
anim = 2330
pos = 0, 4
postype = p1
removetime = 12
scale = 1.15, 1.15
sprpriority = -2
trans = add
ownpal = 1

[State 1116, TakeoffDust]
type = Explod
trigger1 = time = 3
anim = 2325
pos = -20, 0
postype = p1
removetime = 12
scale = 1.2, 1.2
sprpriority = 3
ownpal = 1

[State 1116, RisingLaunchVel]
type = VelSet
trigger1 = time = 3
x = ifelse(var(40) = 2, 14.5, 10.5)
y = -21.5

[State 1116, GravityArc]
type = VelAdd
trigger1 = time >= 4
y = 0.96

[State 1116, SlowHoriz]
type = VelMul
trigger1 = time >= 12
x = 0.93

[State 1116, Snd]
type = PlaySnd
trigger1 = time = 3
value = 0, 4

[State 1116, RisingHit1]
type = HitDef
trigger1 = time = 4
attr = A, SA
damage = 38, 2
animtype = Up
guardflag = MA
hitflag = MAF
pausetime = 7, 12
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = -10, -210
hitsound = 5, 3
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 22
ground.velocity = -4.2, -16.5
air.velocity = -4.0, -14.5
fall = 1
fall.recover = 0

[State 1116, RisingHit2]
type = HitDef
trigger1 = time = 10
attr = A, SA
damage = 38, 2
animtype = Up
guardflag = MA
hitflag = MAF
pausetime = 7, 12
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = -10, -240
hitsound = 5, 3
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 22
ground.velocity = -4.2, -17.5
air.velocity = -4.0, -15.5
fall = 1
fall.recover = 0

[State 1116, RisingLauncherFinisher]
type = HitDef
trigger1 = time = 16
attr = A, SA
damage = 48, 2
animtype = Up
guardflag = MA
hitflag = MAF
pausetime = 10, 16
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = -10, -260
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 22
ground.hittime = 26
ground.velocity = -4.5, -19.5
air.velocity = -4.2, -16.5
fall = 1
fall.recover = 0

[State 1116, HitSparks]
type = Explod
trigger1 = movehit && (time = 5 || time = 11 || time = 17)
anim = 2310
pos = 85, -230
postype = p1
removetime = 7
scale = 0.88, 0.88
sprpriority = 5
trans = add
ownpal = 1

[State 1116, FloorClamp]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 1116, CleanLanding]
type = ChangeState
trigger1 = time >= 14 && pos y >= 0 && vel y > 0
value = 52
ctrl = 1

[State 1116, AirRecoveryFallback]
type = ChangeState
trigger1 = time >= 36
value = ifelse(pos y < -25, 50, 52)
ctrl = 1

;--- Teen Gohan Mid-Air R1 + Circle: AERIAL SUPER DRAGON FLIGHT (500 Ki — Rising Sky Juggle Uppercut!) ---
[Statedef 1118]
type = A
movetype = A
physics = N
anim = 1116
velset = 9.2, -15.5
ctrl = 0
poweradd = -500

[State 1118, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1118, GoldenAfterImage]
type = AfterImage
trigger1 = time = 0
time = 22
length = 8
palbright = 95, 75, 15
trans = add

[State 1118, GravityArc]
type = VelAdd
trigger1 = time >= 2
y = 0.90

[State 1118, SlowHoriz]
type = VelMul
trigger1 = time >= 10
x = 0.92

[State 1118, Snd]
type = PlaySnd
trigger1 = time = 1
value = 0, 4

[State 1118, AirRisingHits]
type = HitDef
trigger1 = time = 2 || time = 8 || time = 14
attr = A, SA
damage = 38, 2
animtype = Up
guardflag = MA
hitflag = MAF
pausetime = 8, 14
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = -10, -230
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 22
ground.velocity = -4.2, -17.5
air.velocity = -4.0, -15.5
fall = 1
fall.recover = 0

[State 1118, Sparks]
type = Explod
trigger1 = movehit && (time = 3 || time = 9 || time = 15)
anim = 2310
pos = 85, -220
postype = p1
removetime = 7
scale = 0.85, 0.85
sprpriority = 5
trans = add
ownpal = 1

[State 1118, FloorClamp]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 1118, CleanLanding]
type = ChangeState
trigger1 = time >= 10 && pos y >= 0 && vel y > 0
value = 52
ctrl = 1

[State 1118, EndAir]
type = ChangeState
trigger1 = time >= 26
value = ifelse(pos y < -30, 755, 50)
ctrl = 1

;--- Teen Gohan R1 + Triangle: SUPER KAMEHAMEHA (1000 Ki — Signature Multi-Hit Energy Beam!) ---
[Statedef 3055]
type = S
movetype = A
physics = S
anim = 3050 + var(41)
velset = 0, 0
ctrl = 0
poweradd = -1000

[State 3055, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3055, SuperPause]
type = SuperPause
trigger1 = time = 2
time = 24
movetime = 10
darken = 1
p2defmul = 1
anim = 100
pos = 0, -210

[State 3055, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 2
anim = 2410 + var(40)
ID = 3510
pos = 0, -220
postype = p1
bindtime = -1
removetime = 26
scale = 0.88, 0.88
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3055, PitchBlackBackdrop]
type = BGPalFX
trigger1 = time = 2
time = 26
mul = 0, 0, 0

[State 3055, CosmicSpeedlines]
type = Explod
trigger1 = time = 2
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 34
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3055, GroundRipple]
type = Explod
trigger1 = time = 2 || animelem = 3
anim = 2330
pos = 0, 4
postype = p1
removetime = 13
scale = 1.30, 1.30
sprpriority = -2
trans = add
ownpal = 1
supermovetime = 999

[State 3055, Aura]
type = Explod
trigger1 = time = 2
anim = 2030
pos = 0, 8
postype = p1
bindtime = -1
removetime = 26
scale = 1.32, 1.32
sprpriority = -1
trans = add
ownpal = 1
supermovetime = 999

[State 3055, SSJ2 snap charge]
type = Explod
trigger1 = var(40) = 2 && time = [2,13]
anim = 2930+(time/2)%8
pos = -60,-180
scale = 0.12+time*0.028,0.12+time*0.028
removetime = 1
sprpriority = 4
ownpal = 1
removeongethit = 1

[State 3055, SSJ2 discharge]
type = Explod
trigger1 = var(40) = 2 && animelem = 3
anim = 2040
pos = 50,0
scale = 1.4,1.2
removetime = 10
ownpal = 1
sprpriority = 4
removeongethit = 1

[State 3055, KamehamehaGlow]
type = PalFX
trigger1 = animelem = 3
time = 14
add = 30, 95, 130

[State 3055, Snd]
type = PlaySnd
trigger1 = animelem = 3
value = 0, 4

[State 3055, Shake]
type = EnvShake
trigger1 = animelem = 3
time = 24
ampl = -10
freq = 95

@beam(3055, 3, 116, -205, 2603)

[State 3055, SuperKamehamehaProj]
type = Projectile
trigger1 = animelem = 3
ProjID = 3055
projpriority = ifelse(var(40) = 2, 6, 1)
projanim = 2063
projhitanim = 2320
projremanim = 2320
projscale = 1.62, 1.42
projremove = 1
projremovetime = 72
projhits = 6
projmisstime = 3
velocity = 37, 0
offset = 175, -205
attr = S, HP
damage = 48, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 22
ground.hittime = 24
ground.velocity = -23, -10
air.velocity = -21, -10
fall = 1
fall.recover = 0

[State 3055, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Teen Gohan Mid-Air R1 + Triangle: AERIAL SUPER KAMEHAMEHA (1000 Ki!) ---
[Statedef 3056]
type = A
movetype = A
physics = N
anim = 3050
velset = 0, 0
ctrl = 0
poweradd = -1000

[State 3056, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3056, SuperPause]
type = SuperPause
trigger1 = time = 1
time = 24
movetime = 10
darken = 1
anim = 100
pos = 0, -210

[State 3056, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 1
anim = 2410 + var(40)
ID = 3510
pos = 0, -220
postype = p1
bindtime = -1
removetime = 26
scale = 0.88, 0.88
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3056, PitchBlackBackdrop]
type = BGPalFX
trigger1 = time = 1
time = 26
mul = 0, 0, 0

[State 3056, CosmicSpeedlines]
type = Explod
trigger1 = time = 1
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 34
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3056, Aura]
type = Explod
trigger1 = time = 1
anim = 2030
pos = 0, 8
postype = p1
bindtime = -1
removetime = 26
scale = 1.28, 1.28
sprpriority = -1
trans = add
ownpal = 1
supermovetime = 999

[State 3056, KamehamehaGlow]
type = PalFX
trigger1 = animelem = 3
time = 14
add = 30, 95, 130

[State 3056, Snd]
type = PlaySnd
trigger1 = animelem = 3
value = 0, 4

[State 3056, Shake]
type = EnvShake
trigger1 = animelem = 3
time = 22
ampl = -10
freq = 95

@beam(3056, 3, 140, -210, ifelse(p2dist y > 40, 2604, 2605))

[State 3056, AirKamehamehaProj]
type = Projectile
trigger1 = animelem = 3
ProjID = 3056
projanim = 2063
projhitanim = 2320
projremanim = 2320
projscale = 1.56, 1.38
projremove = 1
projremovetime = 70
projhits = 6
projmisstime = 3
velocity = 36, ifelse(p2dist y > 40, 12, 0)
offset = 170, -200
attr = A, HP
damage = 46, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 22
ground.hittime = 24
ground.velocity = -22, -10
air.velocity = -22, -10
fall = 1
fall.recover = 0

[State 3056, End]
type = ChangeState
trigger1 = animtime = 0
value = ifelse(pos y < -30, 755, 50)
ctrl = 1

;===========================================================================
; PHASE 3 — TEEN GOHAN CINEMATIC ULTIMATE: FATHER-SON KAMEHAMEHA!! (R1+Cross, 2000 Ki)
;   Orchestrated by the Cinematic Combat Director (var(39)=1, Zoom camera, IDs 3510..3515):
;   Act I:  Cell Games Storm Sky + Goku Celestial Spirit Projection (2081) + Eye Cut-In + Banner (2090)
;   Act II: 6f Sakuga B&W Impact Frame + Colossal Double-Helix Father-Son Kamehameha (2082/2083)
;   Act III: Clean Director release (var(39)=0, ctrl=1)
;===========================================================================
[Statedef 3060]
type = S
movetype = A
physics = S
anim = 3060 + var(41)
velset = 0, 0
ctrl = 0
poweradd = -2000

[State 3060, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3060, ClaimDirectorOwnership]
type = VarSet
trigger1 = time = 0
v = 39
value = 1
ignorehitpause = 1

[State 3060, IgnitionInvuln]
type = NotHitBy
trigger1 = time < 36
value = SCA, NA, SA, NP, SP, NT, ST

__WINDUP_3060__

[State 3060, DirectorCameraZoom]
type = Zoom
trigger1 = time = [2, 38]
scale = 1.0 + 0.20 * sin((time - 2) * 0.087266)
lag = 0.26
pos = max(-92, min(92, (screenpos x - 640) * 0.32)) * sin((time - 2) * 0.087266), -8 * sin((time - 2) * 0.087266)
stagebound = 1
camerabound = 1
supermovetime = 999
pausemovetime = 999

[State 3060, DirectorLetterbox]
type = Explod
trigger1 = time = 2
anim = 2080
ID = 3513
postype = left
pos = 0, 0
bindtime = -1
removetime = 84
sprpriority = -2
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 2
anim = 2410 + var(40)
ID = 3510
pos = 0, -230
postype = p1
bindtime = -1
removetime = 10
scale = 0.96, 0.96
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, Solo banner]
type = Explod
trigger1 = time = 15 && var(40) < 2
anim = 2093 + var(40)
ID = 3512
postype = left
pos = ifelse(teamside = 1,20,520),618
bindtime = -1
removetime = 76
ontop = 1
ownpal = 1
removeongethit = 1

[State 3060, FatherSonBanner]
type = Explod
triggerall = var(40) = 2
trigger1 = time = 15
anim = 2090
ID = 3512
postype = left
pos = ifelse(teamside = 1, 20, 520), 618
bindtime = -1
removetime = 76
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, CellGamesStormSky]
type = BGPalFX
trigger1 = time = 2
time = 44
mul = 8, 16, 38

[State 3060, CosmicSpeedlines]
type = Explod
trigger1 = time = 2
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 72
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, StormSkyLightning]
type = Explod
trigger1 = time = 4
anim = 2095
ID = 3515
postype = left
pos = 0, 0
bindtime = -1
removetime = 34
sprpriority = -3
trans = add
ownpal = 1
removeongethit = 1
supermovetime = 0

; Iconic Celestial Spirit of Goku towering behind Teen Gohan guiding the Kamehameha!
[State 3060, GokuCelestialSpirit]
type = Explod
triggerall = var(40) = 2
trigger1 = time = 8
anim = 2081
ID = 3514
pos = -90, -32
postype = p1
bindtime = -1
removetime = 68
scale = 1.04, 1.04
sprpriority = -1
trans = addalpha
alpha = 175, 256
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, Forehead charge]
type = Explod
trigger1 = var(40) = 1 && time = [15,37]
anim = 2900 + (time/2)%8
ID = 3514
postype = p1
pos = 29,-347
bindtime = 1
removetime = 1
scale = 0.35+(time-15)*0.019,0.35+(time-15)*0.019
sprpriority = 5
ownpal = 1
removeongethit = 1

[State 3060, SideCoilCoreOrb]
type = Explod
trigger1 = var(40) = 0 && time = [16,37]
anim = 2910 + (time/2)%8
ID = 3514
pos = -55, -265
postype = p1
bindtime = 1
removetime = 1
scale = 0.30+(time-16)*0.018,0.30+(time-16)*0.018
sprpriority = 5
trans = addalpha
alpha = 208, 256
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3060, Charge in the extended right palm]
type = Explod
trigger1 = var(40) = 2 && time = [15,37]
anim = 2930 + (time/2)%8
ID = 3514
postype = p1
pos = 103,-216
scale = 0.24+(time-15)*0.018,0.24+(time-15)*0.018
sprpriority = 5
removetime = 1
ownpal = 1
removeongethit = 1

[State 3060, ChargeAuraSurge]
type = Explod
trigger1 = time = 2 || time = 14 || time = 26
anim = 2030
pos = 0, 8
postype = p1
bindtime = -1
removetime = 12
scale = 1.62, 1.62
sprpriority = -1
trans = addalpha
alpha = 105, 256
ownpal = 1
supermovetime = 999

[State 3060, SSJ2SpiritLightning]
type = Explod
triggerall = var(40) = 2
trigger1 = time = 6 || time = 20 || time = 34
anim = 2040
pos = 0, -10
postype = p1
bindtime = -1
removetime = 11
scale = 1.24, 1.24
sprpriority = -1
trans = addalpha
alpha = 186, 256
ownpal = 1
supermovetime = 999

[State 3060, ChargeTremor]
type = EnvShake
trigger1 = time = 6
time = 30
ampl = -7
freq = 92

[State 3060, GroundRipple]
type = Explod
trigger1 = time = 4 || animelem = 3
anim = 2330
pos = 0, 4
postype = p1
removetime = 16
scale = 1.65, 1.65
sprpriority = -2
trans = add
ownpal = 1
supermovetime = 999

[State 3060, RisingBouldersL]
type = Explod
trigger1 = time = 10 || time = 24
anim = 2302
pos = -65, -8
postype = p1
vel = -4, -9
accel = 0, 0.45
removetime = 28
sprpriority = 4
ownpal = 1
supermovetime = 999

[State 3060, RisingBouldersR]
type = Explod
trigger1 = time = 14 || time = 28
anim = 2302
pos = 65, -8
postype = p1
vel = 5, -10
accel = 0, 0.45
removetime = 28
sprpriority = 4
ownpal = 1
supermovetime = 999

; === ACT II: FULL-POWER FATHER-SON KAMEHAMEHA RELEASE (animelem = 3) ===
[State 3060, SakugaImpactBW]
type = BGPalFX
trigger1 = animelem = 3
time = 6
color = 0
invertall = 1

[State 3060, SakugaSilhouette]
type = PalFX
trigger1 = animelem = 3
time = 6
color = 0
mul = 25, 25, 25

[State 3060, ReleaseSkyGlow]
type = BGPalFX
trigger1 = animelemtime(3) = 6
time = 30
mul = 45, 95, 185

[State 3060, TrenchCrater]
type = Explod
trigger1 = animelem = 3
anim = 2301
pos = 135, 0
postype = p1
removetime = 240
sprpriority = -3
ownpal = 1

[State 3060, ReleaseRoarSnd]
type = PlaySnd
trigger1 = animelem = 3
value = 0, 4

[State 3060, CataclysmicReleaseShake]
type = EnvShake
trigger1 = animelem = 3
time = 38
ampl = -17
freq = 105

@beam(3060, 3, 118, -206, ifelse(var(40) = 2,2606,2608-var(40)))

[State 3060, FatherSonBeamProj]
type = Projectile
trigger1 = animelem = 3
ProjID = 3060
projpriority = 100
projanim = ifelse(var(40) = 2,2082,2097-var(40))
projhitanim = 2071
projremanim = 2320
projscale = 1.48, 1.36
projremove = 1
projremovetime = 84
projhits = 10
projmisstime = 3
velocity = 40, 0
offset = 195, ifelse(var(40) = 1,-230,-206)
attr = S, HP
damage = 42, 0
animtype = Heavy
guardflag =
hitflag = MAF
pausetime = 0, 11
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 26
ground.hittime = 28
ground.velocity = -28, -13.5
air.velocity = -26, -13.5
fall = 1
fall.recover = 0

[State 3060, ReleaseDirectorFlag]
type = VarSet
trigger1 = animtime = 0
v = 39
value = 0
ignorehitpause = 1

[State 3060, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1
"""

VEGETA_PHASE2_STATES = """
;===========================================================================
; VEGETA — PHASE 2 UNIQUE MOVE KIT (CD-08 APPROVED)
;   - 1015/1016/1017 & 1018 (R1+Square, 500 Ki): SPIRIT BREAKING CANNON (Relentless Saiyan Rushdown + Point-Blank Gut Blast!)
;   - 3055 / 3056 (R1+Triangle, 1000 Ki):        GALICK GUN (Crushing Royal Violet Beam / Saiyan Saga Sky Beam)
;   - 1116 / 1118 (R1+Circle, 500 Ki):           BIG BANG ATTACK (Palm-Charged Oversized Explosive Plasma Sphere!)
;===========================================================================

;--- Vegeta R1 + Square: SPIRIT BREAKING CANNON — Blazing Rush-Down Opener (500 Ki!) ---
[Statedef 1015]
type = S
movetype = A
physics = S
anim = 1000
velset = 27, 0
ctrl = 0
poweradd = -500

[State 1015, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1015, Brake at striking distance]
type = VelSet
trigger1 = p2dist x <= 145 || movecontact
x = 0

[State 1015, SaiyanRushAfterImage]
type = AfterImage
trigger1 = time = 1
time = 20
length = 8
palbright = 75, 25, 115
trans = add

[State 1015, RushDust]
type = Explod
trigger1 = time = 2
anim = 2325
pos = -25, 0
postype = p1
removetime = 12
scale = 1.25, 1.25
sprpriority = 3
ownpal = 1

[State 1015, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1015, GutKneeOpener]
type = HitDef
trigger1 = animelem = 3
attr = S, SA
damage = 32, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
; Both sides enter custom states immediately. Their first pose holds the impact.
pausetime = 0, 0
guard.pausetime = 7, 7
guard.hittime = 9
guard.ctrltime = 9
guard.velocity = -18
sparkno = 3
sparkxy = -10, -205
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 24
ground.velocity = -4, 0
p1stateno = 1016
p2stateno = 1017

[State 1015, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Spirit Breaking Cannon — Relentless Saiyan Beatdown + Point-Blank Gut Detonation (P1) ---
[Statedef 1016]
type = S
movetype = A
physics = N
anim = 1026 + var(41)
velset = 0, 0
ctrl = 0

[State 1016, Invuln]
type = NotHitBy
trigger1 = 1
value = SCA

[State 1016, RushComboHits]
type = HitAdd
trigger1 = time = [3, 27] && (time % 4 = 3)
value = 1

[State 1016, CannonDetonationHit]
type = HitAdd
trigger1 = time = 31
value = 1

[State 1016, RushSnd]
type = PlaySnd
trigger1 = time = [3, 27] && (time % 4 = 3)
value = F5, 1

[State 1016, Finishing exertion]
type = PlaySnd
trigger1 = time = 26
value = 9500, 1
channel = 3
volumescale = 85

[State 1016, CannonBlastSnd]
type = PlaySnd
trigger1 = time = 31
value = F5, 4

[State 1016, RushSparks]
type = Explod
trigger1 = time = [3, 27] && (time % 4 = 3)
anim = 2350
pos = 110, ifelse(time % 8 = 3, -177, -245)
postype = p1
removetime = 4
scale = 0.64, 0.64
sprpriority = 5
ownpal = 1

[State 1016, PointBlankGutCannonExplosion]
type = Explod
trigger1 = time = 31
anim = 2320
pos = 115, -195
postype = p1
removetime = 14
scale = 1.45, 1.45
sprpriority = 6
trans = add
ownpal = 1

[State 1016, GutBlastRipple]
type = Explod
trigger1 = time = 31
anim = 2330
pos = 85, 4
postype = p1
removetime = 12
scale = 1.25, 1.25
sprpriority = -2
trans = add
ownpal = 1

[State 1016, VioletCannonFlash]
type = PalFX
trigger1 = time = 31
time = 8
add = 95, 25, 130

[State 1016, RushShake]
type = EnvShake
trigger1 = time = 3 || time = 15 || time = 27
time = 7
ampl = -6
freq = 90

[State 1016, Frame confirmed contact]
type = VarSet
trigger1 = time = 30
v = 11
value = 12
persistent = 0
ignorehitpause = 1

[State 1016, CannonDetonationShake]
type = EnvShake
trigger1 = time = 31
time = 16
ampl = -12
freq = 95

[State 1016, RushPressStep]
type = PosAdd
trigger1 = time = 10 || time = 20
x = 12

[State 1016, End]
type = ChangeState
trigger1 = time >= 38
value = 0
ctrl = 1

;--- Spirit Breaking Cannon — Victim State (P2 — Locked Beatdown -> Point-Blank Gut Blast Launch!) ---
[Statedef 1017]
type = S
movetype = H
physics = N
velset = 0, 0
ctrl = 0

[State 1017, HitAnim]
type = ChangeAnim
trigger1 = time = 0 || (time = [3, 31] && (time % 4 = 3))
value = ifelse(time = 31, 5132, ifelse(time % 8 = 3, 5012, 5002))

[State 1017, BeatdownDmg]
type = LifeAdd
trigger1 = time = [3, 27] && (time % 4 = 3)
value = -12
kill = 0

[State 1017, PointBlankCannonDmg]
type = LifeAdd
trigger1 = time = 31
value = -46
kill = 1

[State 1017, GutBlastLaunch]
type = VelSet
trigger1 = time = 31
x = -11.5
y = -17.5

[State 1017, ExitFall]
type = SelfState
trigger1 = time >= 34
value = 5050

;--- Vegeta Mid-Air R1 + Square: AERIAL SPIRIT BREAKING RUSH (500 Ki — Aggressive Homing Dive-Rush!) ---
[Statedef 1018]
type = A
movetype = A
physics = N
anim = 750
velset = 0, 0
ctrl = 0
poweradd = -500

[State 1018, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1018, AfterImage]
type = AfterImage
trigger1 = time = 0
time = 26
length = 8
palbright = 75, 25, 115
trans = add

[State 1018, HomingRushVel]
type = VelSet
trigger1 = time = [1, 14]
x = ifelse(p2dist x >= -15, 27.5, -27.5)
y = ifelse(p2dist y < -25, -11.5, ifelse(p2dist y > 25 && pos y < -20, 11.5, 0))

[State 1018, FloorClamp]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 1018, FlurryAnimOnContact]
type = ChangeAnim
trigger1 = movecontact && anim != (1016 + var(41))
value = 1016 + var(41)

[State 1018, RapidAirHits]
type = HitDef
trigger1 = time = 2 || time = 6 || time = 10 || time = 14
attr = A, SA
damage = 24, 1
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 6, 14
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = -10, -185
hitsound = 5, 3
guardsound = 6, 0
ground.type = High
ground.slidetime = 18
ground.hittime = 24
ground.velocity = -4.5, -10.5
air.velocity = -4.0, -7.5
fall = 0

[State 1018, AirCannonFinisher]
type = HitDef
trigger1 = time = 18
attr = A, SA
damage = 40, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 10, 16
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = -10, -185
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 24
ground.velocity = -14.0, -12.0
air.velocity = -14.0, -11.0
fall = 1
fall.recover = 0

[State 1018, AirBlastExplod]
type = Explod
trigger1 = movecontact && time = 19
anim = 2320
pos = 100, -185
postype = p1
removetime = 12
scale = 1.25, 1.25
sprpriority = 6
trans = add
ownpal = 1

[State 1018, Sparks]
type = Explod
trigger1 = movecontact && (time = 3 || time = 7 || time = 11 || time = 15)
anim = 2310
pos = 95, -185
postype = p1
removetime = 6
scale = 0.80, 0.80
sprpriority = 5
trans = add
ownpal = 1

[State 1018, End]
type = ChangeState
trigger1 = time >= 24
value = ifelse(pos y < -30, 755, 50)
ctrl = 1

;--- Vegeta R1 + Circle: GALICK GUN (500 Ki — Authentic Saiyan Saga Side-Coil Charge -> Royal Violet Beam!) ---
[Statedef 1116]
type = S
movetype = A
physics = S
anim = 1119
velset = 0, 0
ctrl = 0
poweradd = -500

[State 1116, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1116, RoyalVioletChargeSurge]
type = PalFX
trigger1 = time = 1
time = 12
add = 85, -25, 130
sinadd = 35, 0, 45, 6

[State 1116, GroundRipple]
type = Explod
trigger1 = animelem = 2
anim = 2330
pos = 22, 4
postype = p1
removetime = 12
scale = 1.15, 1.15
sprpriority = -2
trans = add
ownpal = 1

[State 1116, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 4

[State 1116, Shake]
type = EnvShake
trigger1 = animelem = 2
time = 14
ampl = -8
freq = 90

@beam(1116, 2, 110, -208, 2600)

[State 1116, GalickGunProj]
type = Projectile
trigger1 = animelem = 2
ProjID = 1116
projanim = 2072
projhitanim = 2320
projremanim = 2320
projscale = 1.42, 1.28
projremove = 1
projremovetime = 66
projhits = 4
projmisstime = 3
velocity = 35, 0
offset = 165, -208
attr = S, SP
damage = 42, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 22
ground.hittime = 24
ground.velocity = -20, -9.5
air.velocity = -18, -9.5
fall = 1
fall.recover = 0

[State 1116, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Vegeta Mid-Air R1 + Circle: SAIYAN SAGA DOWNWARD AERIAL GALICK GUN (500 Ki!) ---
[Statedef 1118]
type = A
movetype = A
physics = N
anim = 1121
velset = -3.0, -2.5
ctrl = 0
poweradd = -500

[State 1118, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1118, RoyalVioletSurge]
type = PalFX
trigger1 = time = 1
time = 10
add = 85, -25, 130

[State 1118, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 4

[State 1118, Shake]
type = EnvShake
trigger1 = animelem = 2
time = 12
ampl = -7

@beam(1118, 2, 125, -205, ifelse(p2dist y > 25, 2601, 2602))

[State 1118, AirGalickGunProj]
type = Projectile
trigger1 = animelem = 2
ProjID = 1118
projanim = 2072
projhitanim = 2320
projremanim = 2320
projscale = 1.35, 1.22
projremove = 1
projremovetime = 64
projhits = 4
projmisstime = 3
velocity = 33, ifelse(p2dist y > 25, 16, 4)
offset = 152, -192
attr = A, SP
damage = 38, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 22
ground.velocity = -18, -9
air.velocity = -18, -9
fall = 1
fall.recover = 0

[State 1118, End]
type = ChangeState
trigger1 = time >= 22
value = ifelse(pos y < -35, 755, 50)
ctrl = 1

;--- Vegeta R1 + Triangle: BIG BANG ATTACK (1000 Ki — SUPER TIER! One-Arm Open-Palm Stance + Massive Screen Shake + Cataclysmic Mushroom-Dome Explosion!) ---
[Statedef 3055]
type = S
movetype = A
physics = S
anim = 3051
velset = 0, 0
ctrl = 0
poweradd = -1000

[State 3055, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3055, SuperPause]
type = SuperPause
trigger1 = time = 2
time = 26
movetime = 14
darken = 1
p2defmul = 1
anim = 100
pos = 135, -240

[State 3055, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 2
anim = 2410 + ifelse(var(40) >= 5, 4, ifelse(var(40) = 4, 3, ifelse(var(40) = 3, 2, ifelse(var(40) >= 1, 1, 0))))
ID = 3510
pos = 0, -225
postype = p1
bindtime = -1
removetime = 28
scale = 0.90, 0.90
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3055, PitchBlackBackdrop]
type = BGPalFX
trigger1 = time = 2
time = 28
mul = 0, 0, 0

[State 3055, CosmicSpeedlines]
type = Explod
trigger1 = time = 2
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 38
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 999

; Crackling electric-blue Big Bang plasma sphere condensing right at Vegeta's outstretched open palm!
[State 3055, Hakai PalmCondenseOrb]
type = Explod
triggerall = var(40) = 5
trigger1 = time = 2
anim = 2960
pos = 142, -238
postype = p1
bindtime = -1
removetime = 24
scale = 0.92, 0.92
sprpriority = 5
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3055, PalmCondenseOrb]
type = Explod
triggerall = var(40) != 5
trigger1 = time = 2
anim = 2075
pos = 142, -238
postype = p1
bindtime = -1
removetime = 24
scale = 0.92, 0.92
sprpriority = 5
trans = add
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3055, GroundRipple]
type = Explod
trigger1 = time = 2 || time = 26
anim = 2330
pos = 0, 4
postype = p1
removetime = 14
scale = 1.48, 1.48
sprpriority = -2
trans = add
ownpal = 1
supermovetime = 999

[State 3055, Aura]
type = Explod
trigger1 = time = 2
anim = ifelse(var(40) = 3, 2041, ifelse(var(40) = 4, 2042, ifelse(var(40) = 5, 2043, 2030)))
pos = 0, 8
postype = p1
bindtime = -1
removetime = 28
scale = 1.38, 1.38
sprpriority = -1
trans = add
ownpal = 1
supermovetime = 999

[State 3055, BigBangChargeShake]
type = EnvShake
trigger1 = time = 4
time = 22
ampl = -7
freq = 90

[State 3055, BigBangLaunchFlash]
type = PalFX
trigger1 = time = 26
time = 14
add = 75, 135, 190

[State 3055, LaunchSkyWhiteout]
type = BGPalFX
trigger1 = time = 26
time = 6
add = 110, 165, 220

[State 3055, Snd]
type = PlaySnd
trigger1 = time = 26
value = 0, 4

; MASSIVE dramatic Big Bang screen shake (far heavier than Galick Gun!)
[State 3055, CataclysmicShake]
type = EnvShake
trigger1 = time = 26
time = 34
ampl = -16
freq = 105

[State 3055, BigBangCrater]
type = Explod
trigger1 = time = 26
anim = 2301
pos = 120, 0
postype = p1
removetime = 220
sprpriority = -3
ownpal = 1

[State 3055, Hakai BigBangSphereProj]
type = Projectile
triggerall = var(40) = 5
trigger1 = time = 26
ProjID = 3055
projanim = 2960
projhitanim = 2961
projremanim = 2961
projscale = 1.32, 1.32
projremove = 1
projremovetime = 82
projhits = 1
projmisstime = 4
velocity = 30, 0
velmul = 1.015
offset = 152, -236
attr = S, HP
damage = 130, 6
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 14
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 26
ground.hittime = 28
ground.velocity = -26, -13.5
air.velocity = -24, -13.5
fall = 1
fall.recover = 0

[State 3055, BigBangSphereProj]
type = Projectile
triggerall = var(40) != 5
trigger1 = time = 26
ProjID = 3055
projanim = 2070
projhitanim = 2071
projremanim = 2071
projscale = 1.32, 1.32
projremove = 1
projremovetime = 82
projhits = 6
projmisstime = 4
velocity = 22, 0
velmul = 1.045
offset = 152, -236
attr = S, HP
damage = 52, 3
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 14
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 26
ground.hittime = 28
ground.velocity = -26, -13.5
air.velocity = -24, -13.5
fall = 1
fall.recover = 0

[State 3055, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- Vegeta Mid-Air R1 + Triangle: AERIAL BIG BANG ATTACK (1000 Ki — One-Arm Palm Super Sphere + Massive Sky-Dome Detonation!) ---
[Statedef 3056]
type = A
movetype = A
physics = N
anim = 3052
velset = 0, 0
ctrl = 0
poweradd = -1000

[State 3056, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3056, SuperPause]
type = SuperPause
trigger1 = time = 1
time = 24
movetime = 12
darken = 1
anim = 100
pos = 135, -235

[State 3056, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 1
anim = 2410 + ifelse(var(40) >= 5, 4, ifelse(var(40) = 4, 3, ifelse(var(40) = 3, 2, ifelse(var(40) >= 1, 1, 0))))
ID = 3510
pos = 0, -225
postype = p1
bindtime = -1
removetime = 26
scale = 0.90, 0.90
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3056, PitchBlackBackdrop]
type = BGPalFX
trigger1 = time = 1
time = 26
mul = 0, 0, 0

[State 3056, CosmicSpeedlines]
type = Explod
trigger1 = time = 1
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 36
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3056, Hakai PalmCondenseOrb]
type = Explod
triggerall = var(40) = 5
trigger1 = time = 1
anim = 2960
pos = 142, -232
postype = p1
bindtime = -1
removetime = 21
scale = 0.88, 0.88
sprpriority = 5
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3056, PalmCondenseOrb]
type = Explod
triggerall = var(40) != 5
trigger1 = time = 1
anim = 2075
pos = 142, -232
postype = p1
bindtime = -1
removetime = 21
scale = 0.88, 0.88
sprpriority = 5
trans = add
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3056, Aura]
type = Explod
trigger1 = time = 1
anim = ifelse(var(40) = 3, 2041, ifelse(var(40) = 4, 2042, ifelse(var(40) = 5, 2043, 2030)))
pos = 0, 8
postype = p1
bindtime = -1
removetime = 26
scale = 1.32, 1.32
sprpriority = -1
trans = add
ownpal = 1
supermovetime = 999

[State 3056, Snd]
type = PlaySnd
trigger1 = time = 22
value = 0, 4

[State 3056, CataclysmicAirShake]
type = EnvShake
trigger1 = time = 22
time = 32
ampl = -15
freq = 105

[State 3056, Hakai AirBigBangSphereProj]
type = Projectile
triggerall = var(40) = 5
trigger1 = time = 22
ProjID = 3056
projanim = 2960
projhitanim = 2961
projremanim = 2961
projscale = 1.28, 1.28
projremove = 1
projremovetime = 78
projhits = 1
projmisstime = 4
velocity = 29, ifelse(p2dist y > 35, 12, 2)
velmul = 1.015
offset = 148, -230
attr = A, HP
damage = 130, 6
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 14
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 24
ground.hittime = 26
ground.velocity = -24, -12.5
air.velocity = -24, -12.5
fall = 1
fall.recover = 0

[State 3056, AirBigBangSphereProj]
type = Projectile
triggerall = var(40) != 5
trigger1 = time = 22
ProjID = 3056
projanim = 2070
projhitanim = 2071
projremanim = 2071
projscale = 1.28, 1.28
projremove = 1
projremovetime = 78
projhits = 6
projmisstime = 4
velocity = 21, ifelse(p2dist y > 35, 12, 2)
velmul = 1.04
offset = 148, -230
attr = A, HP
damage = 50, 2
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 14
guard.pausetime = 3, 6
guard.hittime = 12
guard.ctrltime = 12
guard.velocity = -6
sparkno = 3
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 24
ground.hittime = 26
ground.velocity = -24, -12.5
air.velocity = -24, -12.5
fall = 1
fall.recover = 0

[State 3056, End]
type = ChangeState
trigger1 = animtime = 0
value = ifelse(pos y < -30, 755, 50)
ctrl = 1

;===========================================================================
; PHASE 3 — VEGETA MID/LONG-RANGE ULTIMATE (>320px): FINAL FLASH!! (R1+Cross, 2000 Ki)
;   Orchestrated by the Cinematic Combat Director (var(39)=1, Zoom camera, IDs 3510..3515):
;   Act I:  Wide-Arms Outstretched Charge (pose 18, anim 3061) + Twin Blazing Golden Palm Orbs (2084)
;           + Storm Sky Lightning (2095) + Banner (2091) + Rising Wasteland Boulders
;   Act II: Clap Forward (pose 13) + 6f Sakuga B&W Impact Frame + Colossal Golden Planet-Buster Beam (2085/2086)
;   Act III: Clean Director release (var(39)=0, ctrl=1)
;===========================================================================
[Statedef 3060]
type = S
movetype = A
physics = S
anim = 3061
velset = 0, 0
ctrl = 0
poweradd = -2000

[State 3060, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3060, ClaimDirectorOwnership]
type = VarSet
trigger1 = time = 0
v = 39
value = 1
ignorehitpause = 1

[State 3060, IgnitionInvuln]
type = NotHitBy
trigger1 = time < 42
value = SCA, NA, SA, NP, SP, NT, ST

__WINDUP_3060__

[State 3060, DirectorCameraZoom]
type = Zoom
trigger1 = time = [2, 44]
scale = 1.0 + 0.16 * sin((time - 2) * 0.074800)
lag = 0.26
pos = max(-80, min(80, (screenpos x - 640) * 0.32)) * sin((time - 2) * 0.074800), -8 * sin((time - 2) * 0.074800)
stagebound = 1
camerabound = 1
supermovetime = 999
pausemovetime = 999

[State 3060, DirectorLetterbox]
type = Explod
trigger1 = time = 2
anim = 2080
ID = 3513
postype = left
pos = 0, 0
bindtime = -1
removetime = 92
sprpriority = -2
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 2
anim = 2410 + ifelse(var(40) >= 5, 4, ifelse(var(40) = 4, 3, ifelse(var(40) = 3, 2, ifelse(var(40) >= 1, 1, 0))))
ID = 3510
pos = 0, -235
postype = p1
bindtime = -1
removetime = 14
scale = 0.96, 0.96
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, FinalFlashBanner]
type = Explod
trigger1 = time = 15
anim = 2091
ID = 3512
postype = left
pos = ifelse(teamside = 1, 20, 520), 618
bindtime = -1
removetime = 84
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3060, FinalFlashStormSky]
type = BGPalFX
trigger1 = time = 2
time = 46
mul = 24, 18, 6

[State 3060, CosmicSpeedlines]
type = Explod
trigger1 = time = 2
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 80
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3060, StormSkyLightning]
type = Explod
trigger1 = time = 4
anim = 2095
ID = 3515
postype = left
pos = 0, 0
bindtime = -1
removetime = 40
sprpriority = -3
trans = add
ownpal = 1
removeongethit = 1
supermovetime = 999

; Iconic Final Flash TWIN Golden Plasma Orbs blazing at BOTH of Vegeta's outstretched palms (pose 18)!
[State 3060, FinalFlashLeftPalmOrb]
type = Explod
trigger1 = time = 4
anim = 2084
ID = 3514
pos = -132, -252
postype = p1
bindtime = -1
removetime = 40
scale = 0.56, 0.56
sprpriority = 5
trans = addalpha
alpha = 208, 256
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3060, FinalFlashRightPalmOrb]
type = Explod
trigger1 = time = 4
anim = 2084
ID = 3514
pos = 132, -252
postype = p1
bindtime = -1
removetime = 40
scale = 0.56, 0.56
sprpriority = 5
trans = addalpha
alpha = 208, 256
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3060, ChargeAuraSurge]
type = Explod
trigger1 = time = 2 || time = 16 || time = 30
anim = ifelse(var(40) = 3, 2041, ifelse(var(40) = 4, 2042, ifelse(var(40) = 5, 2043, 2030)))
pos = 0, 8
postype = p1
bindtime = -1
removetime = 14
scale = 1.68, 1.68
sprpriority = -1
trans = addalpha
alpha = 105, 256
ownpal = 1
supermovetime = 999

[State 3060, ChargeBioLightning]
type = Explod
triggerall = var(40) = 2
trigger1 = time = 6 || time = 20 || time = 34
anim = 2040
pos = 0, -10
postype = p1
bindtime = -1
removetime = 11
scale = 1.32, 1.32
sprpriority = -1
trans = addalpha
alpha = 190, 256
ownpal = 1
supermovetime = 999

[State 3060, ChargeRumble]
type = EnvShake
trigger1 = time = 4
time = 38
ampl = -9
freq = 95

[State 3060, GroundRipple]
type = Explod
trigger1 = time = 4 || time = 22 || animelem = 2
anim = 2330
pos = 0, 4
postype = p1
removetime = 16
scale = 1.72, 1.72
sprpriority = -2
trans = add
ownpal = 1
supermovetime = 999

[State 3060, RisingBouldersL]
type = Explod
trigger1 = time = 10 || time = 26
anim = 2302
pos = -75, -8
postype = p1
vel = -5, -10
accel = 0, 0.42
removetime = 30
sprpriority = 4
ownpal = 1
supermovetime = 999

[State 3060, RisingBouldersR]
type = Explod
trigger1 = time = 14 || time = 30
anim = 2302
pos = 75, -8
postype = p1
vel = 5, -11
accel = 0, 0.42
removetime = 30
sprpriority = 4
ownpal = 1
supermovetime = 999

; === ACT II: CLAP HANDS FORWARD -> COLOSSAL GOLDEN PLANET-BUSTER FINAL FLASH (animelem = 2) ===
[State 3060, SakugaImpactBW]
type = BGPalFX
trigger1 = animelem = 2
time = 6
color = 0
invertall = 1

[State 3060, SakugaSilhouette]
type = PalFX
trigger1 = animelem = 2
time = 6
color = 0
mul = 25, 25, 25

[State 3060, GoldenHorizonFlare]
type = BGPalFX
trigger1 = animelemtime(2) = 6
time = 32
mul = 195, 145, 32

[State 3060, FinalFlashCrater]
type = Explod
trigger1 = animelem = 2
anim = 2301
pos = 145, 0
postype = p1
removetime = 260
sprpriority = -3
ownpal = 1

[State 3060, ReleaseRoarSnd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 4

[State 3060, PlanetBusterShake]
type = EnvShake
trigger1 = animelem = 2
time = 42
ampl = -18
freq = 108

@beam(3060, 2, 118, -214, 2606)

[State 3060, FinalFlashBeamProj]
type = Projectile
trigger1 = animelem = 2
ProjID = 3060
projpriority = 100
projanim = 2085
projhitanim = 2320
projremanim = 2320
projscale = 1.56, 1.44
projremove = 1
projremovetime = 86
projhits = 10
projmisstime = 3
velocity = 42, 0
offset = 205, -214
attr = S, HP
damage = 44, 0
animtype = Heavy
guardflag =
hitflag = MAF
pausetime = 0, 12
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 26
ground.hittime = 28
ground.velocity = -30, -14.0
air.velocity = -28, -14.0
fall = 1
fall.recover = 0

[State 3060, ReleaseDirectorFlag]
type = VarSet
trigger1 = animtime = 0
v = 39
value = 0
ignorehitpause = 1

[State 3060, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;===========================================================================
; PHASE 3 — VEGETA CLOSE-RANGE ULTIMATE (<=320px): PAIN RUSH!! (R1+Cross, 2000 Ki)
;   Hit-Confirmed Cinematic Combat Director Execution (3065 Opener -> 3066/3067 Cutscene):
;   - Whiff/Block safely exits & releases Director ownership (var(39)=0, Explods cleaned!)
;   - On Connect: 4-angle Z-Vanish Blitz Assault -> Sakuga B&W Impact Frame -> Point-Blank
;     Royal-Violet & Gold Cataclysm Beam (2087) + Big Bang Sky-Dome Detonation (2071)!
;===========================================================================
[Statedef 3065]
type = S
movetype = A
physics = N
anim = 3065
velset = 0, 0
ctrl = 0
poweradd = -2000

[State 3065, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3065, ClaimDirectorOwnership]
type = VarSet
trigger1 = time = 0
v = 39
value = 1
ignorehitpause = 1

__WINDUP_3065__

[State 3065, DirectorZoomOpener]
type = Zoom
trigger1 = time = [1, 14]
scale = 1.0 + 0.12 * sin(time * 0.20944)
lag = 0.25
pos = (screenpos x + facing * p2dist x * 0.5 - 640) * 0.13, 0
stagebound = 1
camerabound = 1
supermovetime = 999
pausemovetime = 999

[State 3065, BudokaiEyeCutIn]
type = Explod
trigger1 = time = 1
anim = 2410 + ifelse(var(40) >= 5, 4, ifelse(var(40) = 4, 3, ifelse(var(40) = 3, 2, ifelse(var(40) >= 1, 1, 0))))
ID = 3510
pos = 0, -230
postype = p1
bindtime = -1
removetime = 26
scale = 0.94, 0.94
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3065, PainRushBanner]
type = Explod
triggerall = var(40) != 5
trigger1 = time = 15
anim = 2092
ID = 3512
postype = left
pos = ifelse(teamside = 1, 20, 520), 618
bindtime = -1
removetime = 38
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 0

[State 3065, DashBurst]
type = VelSet
trigger1 = time = [21, 36]
x = 38
y = ifelse(p2dist y < -36, -10, ifelse(pos y < 0 && p2dist y > 20, 10, 0))

[State 3065, FloorClamp]
type = PosSet
trigger1 = pos y > 0
y = 0

[State 3065, AfterImage]
type = AfterImage
trigger1 = time = 21
time = 24
length = 8
palbright = 85, 25, 130
trans = add

[State 3065, RushSnd]
type = PlaySnd
trigger1 = time = 21
value = 0, 4

[State 3065, BlitzOpenerHit]
type = HitDef
trigger1 = time = [21, 37]
persistent = 0
attr = S, HA
damage = 28, 0
animtype = Heavy
guardflag =
hitflag = MAF
pausetime = 10, 14
sparkno = 3
sparkxy = 0, -200
hitsound = 5, 4
guardsound = 6, 0
ground.velocity = -2, 0
p1stateno = 3066
p2stateno = 3067

[State 3065, Recoil from a superior guard]
type = VelSet
trigger1 = moveguarded
x = ifelse(time < 31, -6, 0)
y = 0

[State 3065, StopIfWhiff]
type = VelMul
trigger1 = time >= 37
x = 0.78

[State 3065, ReleaseDirectorOnWhiff]
type = VarSet
trigger1 = time >= 45
v = 45
value = 0
ignorehitpause = 1

[State 3065, EndWhiff]
type = ChangeState
trigger1 = time >= 45
value = 0
ctrl = 1

;--- PAIN RUSH Hit-Confirmed Cinematic Cutscene (P1 — 4-Angle Z-Vanish Blitz -> Point-Blank Violet-Gold Cataclysm!) ---
[Statedef 3066]
type = S
movetype = A
physics = N
anim = 3066
velset = 0, 0
ctrl = 0

[State 3066, KeepDirectorOwnership]
type = VarSet
trigger1 = time = 0
v = 39
value = 1
ignorehitpause = 1

[State 3066, Invuln]
type = NotHitBy
trigger1 = 1
value = SCA

[State 3066, DirectorLetterbox]
type = Explod
trigger1 = time = 0
anim = 2080
ID = 3513
postype = left
pos = 0, 0
bindtime = -1
removetime = 124
sprpriority = -2
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3066, DirectorCameraTrack]
type = Zoom
trigger1 = time = [0, 118]
scale = 1.0 + min(1.0, min(time / 6.0, (119-time) / 10.0)) * ifelse(time >= 84, 0.105, 0.15)
lag = 0.35
pos = max(-60, min(60, (screenpos x + facing * p2dist x * 0.5 - 640) * 0.16)), 0
stagebound = 1
camerabound = 1
supermovetime = 999
pausemovetime = 999

[State 3066, DarkStormSky]
type = BGPalFX
trigger1 = time % 10 = 0 && time < 88
time = 12
mul = 65, 28, 105

[State 3066, CosmicSpeedlines]
type = Explod
trigger1 = time = 0
anim = 2340
ID = 3511
postype = left
pos = 0, 0
bindtime = -1
removetime = 120
sprpriority = -4
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3066, PainRushBannerHold]
type = Explod
triggerall = var(40) != 5
trigger1 = time = 0
anim = 2092
ID = 3512
postype = left
pos = ifelse(teamside = 1, 20, 520), 618
bindtime = -1
removetime = 120
ontop = 1
ownpal = 1
removeongethit = 1
supermovetime = 999

[State 3066, RapidAfterImage]
type = AfterImage
trigger1 = time = 0 || time = 30 || time = 60
time = 32
length = 9
palbright = 85, 25, 130
trans = add

[State 3066, BlitzHitCounter]
type = HitAdd
triggerall = time = [4,80]
trigger1 = var(40) != 5 && time % 2 = 0
trigger2 = var(40) = 5 && (time % 18 = 4 || time % 18 = 10)
value = ifelse(var(40) = 5, 1, 2)

[State 3066, RapidSnds]
type = PlaySnd
triggerall = time = [4,80]
trigger1 = var(40) != 5 && time % 4 = 0
trigger2 = var(40) = 5 && (time % 18 = 4 || time % 18 = 10)
value = 5, 3

[State 3066, RapidShake]
type = EnvShake
triggerall = time = [4,80]
trigger1 = var(40) != 5 && time % 6 = 0
trigger2 = var(40) = 5 && (time % 18 = 4 || time % 18 = 10)
time = 6
ampl = -7
freq = 110

[State 3066, RapidSparks]
type = Explod
triggerall = time = [4,80]
trigger1 = var(40) != 5 && time % 2 = 0
trigger2 = var(40) = 5 && (time % 18 = 4 || time % 18 = 10)
anim = 2310
pos = ifelse((time % 4 = 0), 75, 115), -205 + ifelse((time % 6 = 0), -58, ifelse((time % 6 = 2), 10, 48))
postype = p1
removetime = 6
scale = 0.88, 0.88
sprpriority = 5
trans = add
ownpal = 1

[State 3066, VanishCrossLeftRight]
type = PosAdd
trigger1 = time = 18 || time = 36 || time = 54 || time = 72
x = p2dist x + 105

[State 3066, VanishTurn]
type = Turn
trigger1 = (time = 19 || time = 37 || time = 55 || time = 73) && p2dist x < 0

[State 3066, VanishFlash]
type = Explod
trigger1 = time = 18 || time = 36 || time = 54 || time = 72
anim = ifelse(var(40) = 5, 2043, 2030)
pos = 0, 0
postype = p1
removetime = 8
scale = 1.18, 1.18
sprpriority = 4
trans = add
ownpal = 1

; === CLIMAX: VANISH BACK -> SAKUGA B&W IMPACT FRAME -> POINT-BLANK VIOLET-GOLD CATACLYSM + SKY-DOME! ===
[State 3066, StepBackForClimax]
type = PosAdd
trigger1 = time = 84
x = -175

[State 3066, ClimaxExecutionPose]
type = ChangeAnim
trigger1 = time = 84
value = ifelse(var(40) = 5, 43069, 3100)

[State 3066, ClimaxRoar]
type = PlaySnd
trigger1 = time = 88
value = 0, 4

[State 3066, ClimaxShake]
type = EnvShake
trigger1 = time = 88
time = 38
ampl = -17
freq = 105

[State 3066, SakugaImpactBW]
type = BGPalFX
trigger1 = time = 88
time = 6
color = 0
invertall = 1

[State 3066, SakugaSilhouette]
type = PalFX
trigger1 = time = 88
time = 6
color = 0
mul = 25, 25, 25

[State 3066, Hakai collapse]
type = Explod
trigger1 = time = 84 && var(40) = 5
anim = 2960
postype = p2
pos = 0,-196
sprpriority = 5
ownpal = 1
removetime = 8
scale = 1.6,1.6

[State 3066, Hakai fragments]
type = Explod
trigger1 = time = 92 && var(40) = 5
anim = 2961
postype = p2
pos = 0,-196
sprpriority = 6
ownpal = 1
removetime = -2
scale = 3.2,3.2

[State 3066, ClimaxVioletGoldBeam]
type = Explod
triggerall = var(40) != 5
trigger1 = time = [88,121]
anim = 2850 + (time / 2) % 8
ID = 3515
pos = 120, -206
postype = p1
removetime = 1
scale = max(0.06, (p2dist x - 120) / 960.0) * min(1.0, (time-87) / 5.0), 1.28 * min(1.0, (122-time) / 8.0)
sprpriority = 5
ownpal = 1
removeongethit = 1

[State 3066, ClimaxSkyDomeDetonation]
type = Explod
triggerall = var(40) != 5
trigger1 = time = 92
anim = 2071
ID = 3515
pos = 0, 0
postype = p2
removetime = 22
scale = 1.22, 1.22
sprpriority = 6
trans = add
ownpal = 1

[State 3066, ClimaxHitCounter]
type = HitAdd
trigger1 = var(40) != 5 && time >= 89 && time <= 114 && (time % 2 = 0)
trigger2 = var(40) = 5 && (time = 92 || time = 100 || time = 108)
value = ifelse(var(40) = 5, 1, 2)

[State 3066, ClimaxMegaCrater]
type = Explod
trigger1 = time = 92
anim = 2301
pos = 0, 0
postype = p2
removetime = 260
sprpriority = -3
ownpal = 1

[State 3066, ReleaseDirectorFlag]
type = VarSet
trigger1 = time >= 126
v = 39
value = 0
ignorehitpause = 1

[State 3066, End]
type = ChangeState
trigger1 = time >= 126
value = 0
ctrl = 1

;--- PAIN RUSH Victim State (P2 — Explicit Non-Lethal Blitz Ticks -> Lethal Climax Launch -> Floor-Safe 5050!) ---
[Statedef 3067]
type = S
movetype = H
physics = N
velset = 0, 0
ctrl = 0

[State 3067, SnapFloor]
type = PosSet
trigger1 = time = 0
y = 0

[State 3067, Interrupted]
type = SelfState
trigger1 = !numenemy || time > 190
trigger2 = time > 2 && (enemynear, stateno != 3066)
value = 5050

; Hit pause on the opener can freeze Vegeta while the victim clock keeps
; running. Follow the director and spend each damage beat only once.
[State 3067, Read attack tick]
type = VarSet
trigger1 = 1
v = 6
value = (enemynear, time)

[State 3067, FlurryAnim]
type = ChangeAnim
trigger1 = time = 0
trigger2 = var(6) < 88 && var(6) != var(7) && ifelse((enemynear, var(40)) = 5, (var(6) % 18 = 4 || var(6) % 18 = 10), var(6) % 4 = 0)
value = ifelse(ifelse((enemynear, var(40)) = 5, var(6) % 18 = 4, var(6) % 8 = 0), 5130, 5131)

[State 3067, FlurryShake]
type = PosAdd
trigger1 = var(6) > 0 && var(6) <= 80 && var(6) != var(7) && ifelse((enemynear, var(40)) = 5, (var(6) % 18 = 4 || var(6) % 18 = 10), var(6) % 4 = 0)
x = ifelse(ifelse((enemynear, var(40)) = 5, var(6) % 18 = 4, var(6) % 8 = 0), 8, -8)

[State 3067, ExplicitBlitzDamage]
type = LifeAdd
trigger1 = var(6) = [4,80] && var(6) != var(7) && ifelse((enemynear, var(40)) = 5, (var(6) % 18 = 4 || var(6) % 18 = 10), var(6) % 4 = 0)
value = ifelse((enemynear, var(40)) = 5, -20, -9)
kill = 0

[State 3067, ExplicitClimaxDamage]
type = LifeAdd
triggerall = var(6) != var(7)
trigger1 = var(6) = 92 || var(6) = 100 || var(6) = 108
value = -48
kill = 1

[State 3067, ClimaxFlash]
type = PalFX
trigger1 = var(6) = 90
time = 24
add = 185, 110, 210

[State 3067, ClimaxBlastLaunch]
type = VelSet
trigger1 = var(6) = 112
x = -26
y = -13

[State 3067, Remember attack tick]
type = VarSet
trigger1 = 1
v = 7
value = var(6)

[State 3067, ExitFall]
type = SelfState
trigger1 = var(6) >= 114
value = 5050
"""


def render_fighter_cmd(is_vegeta):
    r1_block = VEGETA_CMD_R1_SPECIALS if is_vegeta else GOHAN_CMD_R1_SPECIALS
    if not is_vegeta:
        r1_block = cell_games.ROUTES + r1_block
    sd_extra = "" if is_vegeta else "trigger5 = (stateno = 1116 || stateno = 1118) && movehit"
    label = "Vegeta (Phase 2 — Spirit Breaking Cannon / Galick Gun / Big Bang Attack / Dual-DNA Ult)" if is_vegeta else "Teen Gohan (Phase 2 — Masenko / Super Kamehameha / Super Dragon Flight / Father-Son Kamehameha)"
    body = DBZ_CMD_STATES.replace("__CHAR_R1_SPECIALS__", r1_block).replace("__CHAR_SUPERDASH_EXTRA__", sd_extra)
    definitions, routes = heavy_commands()
    for button in "xyabd":
        definitions += f'\n[Command]\nname = "fresh_{button}"\ncommand = {button}\ntime = 1\nbuffer.time = 1\n'
    body = body.replace("; A late Square", routes + "\n; A late Square")
    return f"; DBZ Pain Standardized Command Table — {label}\n" + DBZ_CMD_HEADER + definitions + "\n[Statedef -1]\n" + body


def beam_effects(match):
    state, element, x, y, action = match.groups()
    if state == "3060" and element == "3":
        y = "ifelse(var(40) = 1,-230,-206)"
    layers = [("Travel with the projectile", "0"), ("Release glow", "10")]
    if state in ("1116","1118"):
        layers[0] = ("Upper Galick stream", "ifelse(var(40) = 5,20,0)")
        layers.append(("Lower Galick stream", "40"))
    return "\n".join(f"""[State {state}, {label}]
type = Explod
trigger1 = animelem = {element}{" && var(40) = 5" if offset == "40" else ""}
anim = {offset} + {action}
ID = {6000 + int(state)}
postype = p1
pos = {x}, {y}
bindtime = 0
removetime = -2
sprpriority = 3
ownpal = 1
removeongethit = 1
""" for label, offset in layers)


SSJ2_IGNITION = """[State -2, SSJ2 ignition]
type = Explod
triggerall = var(40) = 2 && roundstate = 2 && !ishelper
trigger1 = time = 1 && (stateno = 100 || stateno = 102 || stateno = 605 || stateno = 766)
trigger2 = time = 0 && (stateno = 205 || stateno = 410)
anim = 2040
pos = -15,0
postype = p1
bindtime = 2
removetime = 6
scale = 1.15,1.10
sprpriority = -1
trans = add
ownpal = 1
removeongethit = 1

"""


def render_fighter_cns(is_vegeta, max_form, start_form, start_bank):
    p2_block = VEGETA_PHASE2_STATES if is_vegeta else GOHAN_PHASE2_STATES
    if not is_vegeta:
        p2_block += cell_games.STATES
    p2_block = p2_block.replace("__WINDUP_3060__",finishers.windup(is_vegeta))
    p2_block = p2_block.replace("__WINDUP_3065__",finishers.windup(is_vegeta, rush=True))
    p2_block = re.sub(r"@beam\((\d+), (\d+), (\d+), (-?\d+), (.+)\)", beam_effects, p2_block)
    slug = "vegeta" if is_vegeta else "teen_gohan"
    if is_vegeta:
        p2_block += destruction.SPHERE.replace("__SPHERE_WINDUP__",finishers.windup(True, sphere=True))
    p2_block = power_scale.ultimate_guards(p2_block)
    cpu_fallback = "1116" if is_vegeta else "ifelse(power >= 1000, 3055, 1015)"
    clash_self = "stateno = 1116" if is_vegeta else "stateno = 3055 || stateno = 1015"
    return (
        DBZ_CNS_STATES
        .replace("\n[Statedef -2]\n", "\n[Statedef -2]\n" + finishers.impact(is_vegeta), 1)
        .replace("__STRUGGLE_COLOR__", "ifelse(var(53), 40, ifelse(prevstateno = 3055, 10, 20))" if is_vegeta
                 else "ifelse(var(53), ifelse(var(40) = 2,30,10-10*var(40)), ifelse(prevstateno = 3055, 10, 0))")
        .replace("__MATCHUP__", rivals.banter("vegeta" if is_vegeta else "teen_gohan"))
        .replace("__RUN_CURVE__", "ifelse(time = 0, 0.74, ifelse(time < 4, 1.18, 0.94))" if is_vegeta
                 else "ifelse(var(40) = 2, ifelse(time = 0, 0.30, ifelse(time < 5, 1.49, 1.07)), "
                      "ifelse(var(40) = 1, ifelse(time < 4, 1.10, 1.02), "
                      "ifelse(time = 0, 0.52, ifelse(time = 1, 0.86, ifelse(time < 6, 1.16, 1.0)))))")
        .replace("__BRAKE__", "0.51" if is_vegeta else "ifelse(var(40) = 2, 0.48, 0.64)")
        .replace("__BACK_X__", "-26.0" if is_vegeta else "ifelse(var(40) = 2, -28.0, -23.0)")
        .replace("__BACK_Y__", "-6.4" if is_vegeta else "-9.2")
        .replace("__CARRY__", "0.45" if is_vegeta else "0.37")
        .replace("__AIR_DASH__", "26.0" if is_vegeta else "ifelse(var(40) = 2, 36.0, 29.0)")
        .replace("__STEP_200__", "13.5" if is_vegeta else "ifelse(var(40) = 2, 15.0, 9.0)")
        .replace("__STEP_205__", "15.0" if is_vegeta else "ifelse(var(40) = 2, 16.0, 10.5)")
        .replace("__STEP_210__", "17.5" if is_vegeta else "ifelse(var(40) = 2, 17.0, 11.5)")
        .replace("__STEP_215__", "15.0" if is_vegeta else "12.5")
        .replace("__LAUNCH_Y__", "-21.5" if is_vegeta else "-26.0")
        .replace("__CHASE_Y__", "-22.0" if is_vegeta else "-27.0")
        .replace("__KICK_HEIGHT__", "ifelse(var(13), -248, -201)" if is_vegeta else "ifelse(var(13), -194, -244)")
        .replace("__AIR_LIFT__", "-10.0" if is_vegeta else "-14.0")
        .replace("__CHAR_PHASE2_STATES__", p2_block + heavy_states(is_vegeta))
        .replace("__CPU_CLASH_FALLBACK__", cpu_fallback)
        .replace("__BEAM_CLASH_SELF__", clash_self)
        .replace("__EGO_HOLD__", " && anim != 40003" if is_vegeta else "")
        .replace("__STAND_ACTION__", """trigger3 = anim = 40003 && animtime = 0
value = ifelse(var(40) = 5 && var(59) >= 21 && anim != 40003 && alive && roundstate = 2, 40003, var(41))""" if is_vegeta else "value = 0 + var(41)")
        .replace("__RELEASE__", "44" if is_vegeta else "38")
        .replace("__FORM_FACING__", "ifelse(var(40) = 5,1,facing)" if is_vegeta else "facing")
        .replace("__FORM_PRIORITY__", "36" if is_vegeta else "34")
        .replace("__FORM_TOP__", "var(40) != 5" if is_vegeta else "1")
        .replace("__EGO_CAST__", awakenings.ego_reveal.cast() if is_vegeta else "")
        .replace("__FORM_MOVETIME__", awakenings.hold(is_vegeta) + " + 10")
        .replace("__FORM_HOLD__", awakenings.hold(is_vegeta))
        .replace("__KICK_HOLD__", "" if is_vegeta else " && stateno != 1030")
        .replace("__RUSH_RANGE__", "350" if is_vegeta else "230")
        .replace("__REACH__", "500" if is_vegeta else "470")
        .replace("__SPEED__", "42" if is_vegeta else "40")
        .replace("__SSJ2_IGNITION__", "" if is_vegeta else SSJ2_IGNITION)
        .replace("__STILL_AURA__", "" if is_vegeta else "triggerall = !(var(40) = 2 && stateno = 0)\n")
        .replace("__ARC_INTERVAL__", "18" if is_vegeta else "ifelse(stateno = 0, 47, 18)")
        .replace("__PUNISH_STEP__", "12" if is_vegeta else "ifelse(var(40) = 2, 21, 12)")
        .replace("__WHEEL__", "ifelse(var(40) = 5,20,0)" if is_vegeta else "var(40)*10")
        .replace("__FORM_STRENGTH__", power_scale.strength(slug, max_form))
        .replace("__MAX_FORM__", str(max_form))
        .replace("__START_FORM__", str(start_form))
        .replace("__START_BANK__", str(start_bank))
    )


def write_fighter_scripts(slug, xscale, yscale, attack_power, speed_mult, jump_vel=-29.0, *, combat_only=False):
    """Regenerate .cmd, .cns, .air AND update ONLY R1 Palette cards (2100..2104) in .sff (leaves protected HUD/config/sprites untouched)."""
    char_dir = os.path.join(IKEMEN, "chars", slug)
    ss_slug = f"{slug}_ssj"
    ss_dir = os.path.join(IKEMEN, "chars", ss_slug)
    os.makedirs(char_dir, exist_ok=True)
    os.makedirs(ss_dir, exist_ok=True)
    pre = slug_prefix(slug)
    is_vegeta = (pre == "vegeta")
    max_form = 5 if is_vegeta else 2
    kfm_dir = os.path.join(IKEMEN, "chars", "kfm720")

    # Character-specific pure DBZ Pain CMD
    cmd = render_fighter_cmd(is_vegeta)
    with open(os.path.join(char_dir, f"{slug}.cmd"), "w") as f:
        f.write(cmd)
    with open(os.path.join(ss_dir, f"{ss_slug}.cmd"), "w") as f:
        f.write(cmd)

    # Regenerate .air with Phase 2 actions (1015 Masenko, 1116 Super Dragon Flight, 2206 Big Bang sphere, 2207 palm orb)
    base_banks = [(0, 0), (10000, 100), (20000, 200), (30000, 300), (40000, 400)] if is_vegeta else [(0, 0), (10000, 100), (20000, 200)]
    ss_banks = [(0, 100), (10000, 100), (20000, 200), (30000, 300), (40000, 400)] if is_vegeta else [(0, 100), (10000, 100), (20000, 200)]
    with open(os.path.join(char_dir, f"{slug}.air"), "w") as f:
        f.write(build_air(form_banks=base_banks, is_vegeta=is_vegeta))
    with open(os.path.join(ss_dir, f"{ss_slug}.air"), "w") as f:
        f.write(build_air(form_banks=ss_banks, is_vegeta=is_vegeta))

    # Standardized CNS built from kfm720.cns skeleton + character-specific Phase 2 kit
    cns_raw = open(os.path.join(kfm_dir, "kfm720.cns"), "r").read()
    cns_raw = strip_statedefs(cns_raw, [0, 11, 20, 100, 105, 120, 130, 131, 132, 140, 150, 151, 152, 153, 154, 155, 191, 200, 210, 230, 410, 600, 610, 630, 800, 810, 820, 1200, 1300, 1310, 1320, 1330, 1340, 1350, 1351])
    cns_raw = re.sub(r"(?m)^IntPersistIndex\s*=\s*\d+", "IntPersistIndex = 50", cns_raw, count=1)

    def build_remap_presets(is_ss_alt):
        form_groups = [100, 200, 300, 400] if is_vegeta else [100, 200]
        src_groups = form_groups if is_ss_alt else ([0] + form_groups)
        pose_indices = list(range(22)) if is_vegeta else (list(range(18)) + [19, 20, 21])
        pose_indices.extend(REACTION_POSES)
        pose_indices.extend(ATTACK_POSES)
        blocks = ["\n; --- IKEMEN GO Renderer-Level Form + Progressive Battle-Damage Sprite Remap Presets ---"]
        for tier, grp_off in [(1, 1000), (2, 1500)]:
            dst = grp_off + (100 if is_ss_alt else 0)
            blocks.append(f"\n[RemapPreset form0_d{tier}]")
            for sg in src_groups:
                for i in pose_indices:
                    blocks.append(f"{sg},{i} = {dst},{i}")
        for fg in [100, 200, 300, 400]:
            actual_fg = fg if (is_vegeta or fg <= 200) else 200
            for tier, grp_off in [(0, 0), (1, 1000), (2, 1500)]:
                dst = grp_off + actual_fg
                blocks.append(f"\n[RemapPreset form{fg}_d{tier}]")
                if not is_vegeta and fg == 200:
                    for i in CELL_POSES:
                        blocks.append(f"200,{i} = {dst},{i}")
                if is_vegeta and fg == 400:
                    for i in EGO_POSES:
                        blocks.append(f"400,{i} = {dst},{i}")
                for sg in src_groups:
                    for i in pose_indices:
                        blocks.append(f"{sg},{i} = {dst},{i}")
        return "\n".join(blocks) + "\n"

    cns_raw = re.sub(r"(?m)^life\s*=\s*\d+", "life = 1295", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^attack\s*=\s*\d+", f"attack = {attack_power}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^xscale\s*=\s*[0-9.]+", f"xscale = {xscale}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^yscale\s*=\s*[0-9.]+", f"yscale = {yscale}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^walk\.fwd\s*=\s*[0-9.]+", f"walk.fwd = {round(13.4 * speed_mult, 1)}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^walk\.back\s*=\s*-[0-9.]+", f"walk.back = -{round(11.4 * speed_mult, 1)}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^run\.fwd\s*=\s*[0-9.]+,\s*0", f"run.fwd = {round(26.5 * speed_mult, 1)}, 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^jump\.neu\s*=\s*0,-[0-9.]+", f"jump.neu = 0,{jump_vel}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^jump\.back\s*=\s*-[0-9.]+,-[0-9.]+", f"jump.back = -11.6,{jump_vel}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^jump\.fwd\s*=\s*[0-9.]+,-[0-9.]+", f"jump.fwd = 12.8,{jump_vel}", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^yaccel\s*=\s*[0-9.]+", "yaccel = 2.05", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^air\.gethit\.groundlevel\s*=\s*\d+", "air.gethit.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^air\.gethit\.groundrecover\.groundlevel\s*=\s*\d+", "air.gethit.groundrecover.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^air\.gethit\.trip\.groundlevel\s*=\s*\d+", "air.gethit.trip.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^down\.bounce\.groundlevel\s*=\s*\d+", "down.bounce.groundlevel = 0", cns_raw, count=1)
    cns_raw = re.sub(r"(?m)^down\.bounce\.offset\s*=\s*0,\s*\d+", "down.bounce.offset = 0, 0", cns_raw, count=1)
    if is_vegeta:
        dbz_quotes = '[Quotes]\nvictory1 = "Know your place! You never stood a chance against the Prince of all Saiyans."\nvictory2 = "Pathetic! Even Kakarot put up more of a fight than that."\nvictory3 = "My Saiyan pride is absolute. Train a thousand years and you still won\'t touch me."\nvictory4 = "Hakai... my battle spirit only burns hotter the harder you strike!"\n'
    else:
        dbz_quotes = '[Quotes]\nvictory1 = "I don\'t like fighting... but I\'ll never let anyone hurt the people I love."\nvictory2 = "Dad, Piccolo—thank you for believing in my hidden power."\nvictory3 = "Once I snap, there\'s no holding back anymore!"\nvictory4 = "Let\'s train again sometime—you pushed me to a whole new level!"\n'
    cns_raw = re.sub(r"(?ms)^\[Quotes\].*?(?=^\[ja\.Quotes\]|\Z)", dbz_quotes + "\n", cns_raw, count=1)

    cns_base = cns_raw.replace("[Quotes]", build_remap_presets(False) + "\n[Quotes]", 1) + "\n" + render_fighter_cns(is_vegeta, max_form, 0, 0)
    with open(os.path.join(char_dir, f"{slug}.cns"), "w") as f:
        f.write(combat_audio.bind(cns_base, is_vegeta))

    ss_cns = re.sub(r"(?m)^attack\s*=\s*\d+", f"attack = {int(attack_power * 1.12)}", cns_raw, count=1).replace("[Quotes]", build_remap_presets(True) + "\n[Quotes]", 1) + "\n" + \
             render_fighter_cns(is_vegeta, max_form, 1, 10000)
    with open(os.path.join(ss_dir, f"{ss_slug}.cns"), "w") as f:
        f.write(combat_audio.bind(ss_cns, is_vegeta))

    if combat_only:
        return

    # Patch R1 Special Arts Palette cards (2100..2104) + Phase 2.5 Authentic Poses (16..18) & Signature VFX (2060..2072) into base + _ssj .sff!
    pal_tmp = os.path.join("/tmp", "dbz_pain_phase2_palettes")
    pal_paths = render_r1_palette_pngs(pre, pal_tmp)
    base_reps = [{"grp": grp, "idx": 0, "path": p, "ax": 0, "ay": 0} for grp, p in sorted(pal_paths.items())]
    if is_vegeta:
        ego_cards = render_r1_palette_pngs(pre, os.path.join(pal_tmp,"ego"), ego=True)
        base_reps.extend(dict(grp=k,idx=1,path=path,ax=0,ay=0) for k,path in ego_cards.items())
    else:
        base_reps.extend(card for card in ultimate_forms.cards(render_r1_palette_pngs, Path(pal_tmp)) if card["idx"] != 0)
        cards = render_r1_palette_pngs(pre, os.path.join(pal_tmp,"ssj2"), ssj2=True)
        base_reps.extend(dict(grp=k,idx=1,path=path,ax=0,ay=0) for k,path in cards.items())
    ss_reps = list(base_reps)

    p25_manifest_path = "/tmp/dbz_pain_phase25_assets/phase25_manifest.json"
    if os.path.exists(p25_manifest_path):
        p25 = json.load(open(p25_manifest_path, "r"))
        # Shared Phase 2.5 authentic VFX
        vfx_list = [
            (2060, 0, p25["vfx_masenko_orb_0"]),
            (2060, 1, p25["vfx_masenko_orb_1"]),
            (2061, 0, p25["vfx_masenko_head"]),
            (2062, 0, p25["vfx_masenko_shaft"]),
            (2063, 0, p25["vfx_kame_head"]),
            (2064, 0, p25["vfx_kame_shaft"]),
            (2070, 0, p25["vfx_bigbang_orb_0"]),
            (2070, 1, p25["vfx_bigbang_orb_1"]),
            (2071, 0, p25["vfx_bigbang_dome_0"]),
            (2071, 1, p25["vfx_bigbang_dome_1"]),
            (2071, 2, p25["vfx_bigbang_dome_2"]),
            (2071, 3, p25["vfx_bigbang_dome_3"]),
            (2072, 0, p25["vfx_galick_head"]),
            # Phase 3 Cinematic Combat Director VFX & Chrome-Arcade Ultimate Banners (2080..2089)
            (2080, 0, p25["p3_cinema_letterbox"]),
            (2081, 0, p25["p3_goku_spirit_0"]),
            (2081, 1, p25["p3_goku_spirit_1"]),
            (2082, 0, p25["p3_fsk_head"]),
            (2082, 1, p25["p3_fsk_shaft"]),
            (2083, 0, p25["p3_ff_orb_0"]),
            (2083, 1, p25["p3_ff_orb_1"]),
            (2084, 0, p25["p3_ff_head"]),
            (2084, 1, p25["p3_ff_shaft"]),
            (2085, 0, p25["p3_painrush_shaft"]),
            (2085, 1, p25["p3_painrush_head"]),
            (2086, 0, p25["p3_banner_fsk"]),
            (2087, 0, p25["p3_banner_ff"]),
            (2088, 0, p25["p3_banner_painrush"]),
            (2089, 0, p25["p3_storm_lightning"]),
        ]
        for grp, idx, item in vfx_list:
            entry = {"grp": grp, "idx": idx, "path": item["path"], "ax": item["ax"], "ay": item["ay"]}
            base_reps.append(entry)
            ss_reps.append(entry)

        if is_vegeta:
            # Vegeta poses: 16=Big Bang One-Arm Palm, 17=Galick Gun Side-Coil, 18=Final Flash Wide-Arms
            veg_groups = [
                (0, p25["vegeta_base_special"]),
                (100, p25["vegeta_ss_special"]),
                (200, p25["vegeta_ssg_special"]),
                (300, p25["vegeta_ssb_special"]),
                (400, p25["vegeta_ue_special"]),
            ]
            for grp, frames in veg_groups:
                for fi, item in enumerate(frames):
                    base_reps.append({"grp": grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
                    if grp >= 100:
                        ss_reps.append({"grp": grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
            # Also populate damaged banks (1000+grp, 1500+grp) with indices 16..18 so RemapSprite never drops poses!
            for grp, frames in veg_groups:
                for off in (1000, 1500):
                    for fi, item in enumerate(frames):
                        base_reps.append({"grp": off + grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
                        if grp >= 100:
                            ss_reps.append({"grp": off + grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
            # Phase 2.6c Vegeta Xenoverse Grapple poses: 19=Hands-Reaching-Out Grab, 20=Collar Chokehold Lift, 21=Point-Blank Gut Blast
            if "vegeta_ss_grapple" in p25:
                veg_grapple_groups = [
                    (0, p25["vegeta_base_grapple"]),
                    (100, p25["vegeta_ss_grapple"]),
                    (200, p25["vegeta_ssg_grapple"]),
                    (300, p25["vegeta_ssb_grapple"]),
                    (400, p25["vegeta_ue_grapple"]),
                ]
                for grp, frames in veg_grapple_groups:
                    for off in (0, 1000, 1500):
                        for fi, item in enumerate(frames):
                            base_reps.append({"grp": off + grp, "idx": 19 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
                            if grp >= 100:
                                ss_reps.append({"grp": off + grp, "idx": 19 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
        else:
            # Gohan poses: 16=Masenko Forehead Stacked-Palm Charge, 17=Masenko High Double-Palm Thrust
            goh_groups = [
                (0, p25["gohan_base_masenko"]),
                (100, p25["gohan_ss_masenko"]),
                (200, p25["gohan_ss_masenko"]),
            ]
            for grp, frames in goh_groups:
                for fi, item in enumerate(frames):
                    base_reps.append({"grp": grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
                    if grp >= 100:
                        ss_reps.append({"grp": grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
            for grp, frames in goh_groups:
                for off in (1000, 1500):
                    for fi, item in enumerate(frames):
                        base_reps.append({"grp": off + grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
                        if grp >= 100:
                            ss_reps.append({"grp": off + grp, "idx": 16 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
            # Phase 2.6c Gohan Xenoverse Grapple poses: 19=Hands-Reaching-Out Grab, 20=Clinch Rising Knee, 21=Two-Handed Hurl
            if "gohan_base_grapple" in p25 and "gohan_ss_grapple" in p25:
                goh_grapple_groups = [
                    (0, p25["gohan_base_grapple"]),
                    (100, p25["gohan_ss_grapple"]),
                    (200, p25["gohan_ss_grapple"]),
                ]
                for grp, frames in goh_grapple_groups:
                    for off in (0, 1000, 1500):
                        for fi, item in enumerate(frames):
                            base_reps.append({"grp": off + grp, "idx": 19 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
                            if grp >= 100:
                                ss_reps.append({"grp": off + grp, "idx": 19 + fi, "path": item["path"], "ax": item["ax"], "ay": item["ay"]})

    replace_sff_sprites(os.path.join(char_dir, f"{slug}.sff"), base_reps)
    replace_sff_sprites(os.path.join(ss_dir, f"{ss_slug}.sff"), ss_reps)
    print(f"Synced Phase 2.5 fighter kit (.cmd/.cns/.air + authentic poses/VFX + R1 palette) for {slug} + {ss_slug} (max_form={max_form})")


def sync_all_fighter_scripts(*, combat_only=False):
    write_fighter_scripts("teen_gohan", xscale=1.42, yscale=1.60, attack_power=100, speed_mult=1.10, jump_vel=-30.2, combat_only=combat_only)
    write_fighter_scripts("vegeta", xscale=1.46, yscale=1.66, attack_power=108, speed_mult=1.03, jump_vel=-28.5, combat_only=combat_only)
    combat_audio.meter_bank(Path(IKEMEN))
    print("DBZ PAIN PHASE 2 FIGHTER SPLIT COMPLETE (protected HUD, config, and fighter sprites untouched).")


def main():
    import sys
    ultimate_forms.validate()
    if "--walk-down" in sys.argv:
        finishers.last_blow.bake(Path(ROOT), sys.argv[sys.argv.index("--walk-down")+1], replace_sff_sprites)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--solo-arts" in sys.argv:
        ultimate_forms.bake(ROOT, render_r1_palette_pngs, replace_sff_sprites)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--scripts-only" in sys.argv or "--combat-only" in sys.argv:
        sync_all_fighter_scripts(combat_only="--combat-only" in sys.argv)
        if "--combat-only" not in sys.argv:
            bake_reactions()
            bake_attacks()
            bake_portraits()
        return
    if "--ego-film" in sys.argv:
        awakenings.bake_royal(Path(ROOT), replace_sff_sprites, source=sys.argv[sys.argv.index("--ego-film")+1])
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--royal-panels" in sys.argv:
        awakenings.bake_royal(Path(ROOT), replace_sff_sprites)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--awakening" in sys.argv:
        awakenings.bake(Path(sys.argv[sys.argv.index("--awakening")+1]), Path(ROOT), replace_sff_sprites)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--cell-games" in sys.argv:
        with tempfile.TemporaryDirectory(prefix="pain-cell-") as tmp:
            folder = Path(tmp)
            awakenings.compile_cinema(Path(ROOT)/"tools",folder,"finisher_fx.swift",folder/"fx")
            subprocess.run([str(folder/"fx"),tmp], check=True)
            cards = render_r1_palette_pngs("teen_gohan", tmp, ssj2=True)
            updates = [dict(grp=k,idx=1,path=v,ax=0,ay=0) for k,v in cards.items()]
            updates.extend(cell_games.sprites(folder))
            for slug in ("teen_gohan","teen_gohan_ssj"):
                replace_sff_sprites(Path(IKEMEN)/"chars"/slug/(slug+".sff"), updates)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--destruction" in sys.argv:
        with tempfile.TemporaryDirectory(prefix="pain-destruction-") as tmp:
            folder = Path(tmp)
            awakenings.compile_cinema(Path(ROOT)/"tools",folder,"finisher_fx.swift",folder/"fx")
            subprocess.run([str(folder/"fx"),tmp,str(finishers.ART/"vegeta_hakai.png")], check=True)
            cards = render_r1_palette_pngs("vegeta", tmp, ego=True)
            updates = list(destruction.sprites(folder))
            updates.extend(dict(grp=k,idx=1,path=v,ax=0,ay=0) for k,v in cards.items())
            for slug in ("vegeta", "vegeta_ssj"):
                target = Path(IKEMEN)/"chars"/slug/(slug+".sff")
                replace_sff_sprites(target, updates)
                if target.stat().st_size >= 100*1024**2:
                    raise ValueError(f"{target} exceeds the GitHub file limit")
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--finishers" in sys.argv:
        finishers.bake(replace_sff_sprites)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--portraits" in sys.argv:
        bake_portraits()
        return
    if "--gohan" in sys.argv:
        bake_attacks(gohan_only=True)
        sync_all_fighter_scripts(combat_only=True)
        return
    if "--attacks" in sys.argv:
        bake_attacks()
        return
    if "--reactions" in sys.argv:
        bake_reactions()
        return
    if "--arcade-fx" in sys.argv:
        bake_arcade_fx()
        return
    manifest = json.load(open(os.path.join(SLICES, "manifest.json")))
    recorded = awakenings.preserve_recording(Path(ROOT))
    ego_art = awakenings.ego_reveal.preserve(Path(ROOT))
    build_stages()
    # Sleek, tall Capcom CPS-3 proportions on 1280x720 localcoord (taller yscale vs xscale kills Funko-Pop proportions!)
    build_fighter("teen_gohan", "Teen Gohan", manifest["gohan"], manifest["gohan_ss"], xscale=1.42, yscale=1.60, attack_power=100, speed_mult=1.08)
    build_fighter("vegeta", "Vegeta", manifest["vegeta"], manifest["vegeta_ss"], xscale=1.46, yscale=1.66, attack_power=106, speed_mult=1.02)
    build_screenpack()
    update_select_and_config()
    bake_arcade_fx()
    bake_reactions()
    bake_attacks()
    bake_portraits()
    finishers.bake(replace_sff_sprites)
    awakenings.bake_royal(Path(ROOT),replace_sff_sprites,ego_art)
    awakenings.restore_recording(Path(ROOT),replace_sff_sprites,recorded)
    ultimate_forms.bake(ROOT, render_r1_palette_pngs, replace_sff_sprites)
    print("DBZ PAIN IKEMEN GO BUILD COMPLETE!")


if __name__ == "__main__":
    main()
