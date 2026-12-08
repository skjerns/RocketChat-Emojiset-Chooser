"""
Build a color-bitmap emoji font from a folder of emoji PNGs (EmojiOne-style
file names such as ``1f600.png`` or ``1f468-200d-1f469-200d-1f467.png``).

The font family is named "Apple Color Emoji" ON PURPOSE: Rocket.Chat (>= 8.7)
and its UI library list that family *first* in their CSS font stacks, before
"Segoe UI Emoji". Installing this font for the current user therefore makes
Rocket.Chat render these images, while every emoji the font does not contain
(e.g. newer Unicode 13+ emojis) still falls back to Windows' Segoe UI Emoji.
No system font is touched.

Usage (see MANUAL_INSTALL.md):
    python build_font.py <png_dir> <out.ttf> [--name "EmojiOne"]
"""

import argparse
import io
import os
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable

FAMILY = "Apple Color Emoji"
PS_NAME = "AppleColorEmoji"
VERSION = "1.000"

UPEM = 2048
PPEM = 128                       # reference strike: emoji image is exactly 1em
IMG = 128
ADVANCE = UPEM                   # 1em wide, so Rocket.Chat's 1em emoji box never clips it
ASCENT = 1900
DESCENT = 500
# vertical position of the bitmap: bottom of the image this many px below baseline
BITMAP_DESCENT_PX = 15           # at PPEM; ~0.12em below the baseline

# Code points we never map, so the font can never take over ordinary text
# (digits, '#', '*', etc.). Keycap emojis therefore fall back to Segoe UI Emoji.
def skip_cp(cp):
    return cp < 0x80

# Invisible, zero-width helper code points needed so sequences can be shaped.
ZERO_WIDTH = [0x200D, 0xFE0F, 0xFE0E] + list(range(0xE0020, 0xE0080))


def gname(cps):
    return "u" + "_".join("%04X" % c for c in cps)


def read_png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG: " + path)
    return struct.unpack(">II", head[16:24])


def official_sequences(emoji_test):
    """Map 'sequence without ZWJ' -> real sequence (both without FE0F), from
    Unicode's emoji-test.txt. EmojiOne file names omit the ZWJ characters."""
    canon = {}
    if not emoji_test:
        return canon
    if not os.path.isfile(emoji_test):
        import urllib.request
        print("downloading Unicode's emoji list ...")
        os.makedirs(os.path.dirname(emoji_test), exist_ok=True)
        with open(emoji_test, "wb") as f:
            f.write(urllib.request.urlopen(
                "https://unicode.org/Public/emoji/latest/emoji-test.txt").read())
    for line in open(emoji_test, encoding="utf8"):
        if "; fully-qualified" not in line:
            continue
        cps = tuple(int(x, 16) for x in line.split(";")[0].split()
                    if int(x, 16) not in (0xFE0F, 0xFE0E))
        canon.setdefault(tuple(c for c in cps if c != 0x200D), cps)
    return canon


EMOJI_TEST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "build", "emoji-test.txt")


def collect(png_dir, emoji_test=EMOJI_TEST):
    canon = official_sequences(emoji_test)
    valid = set(canon.values())
    singles, seqs = {}, {}
    for fn in sorted(os.listdir(png_dir)):
        if not fn.lower().endswith(".png"):
            continue
        stem = fn[:-4].lower()
        if stem.startswith("emoji_u"):          # Noto naming
            stem = stem[len("emoji_u"):]
        try:
            cps = [int(x, 16) for x in stem.replace("_", "-").split("-")]
        except ValueError:
            continue
        if any(0xE000 <= c <= 0xF8FF or c >= 0xF0000 for c in cps):
            continue                            # private-use extras (OpenMoji)
        # Variation selectors are skipped by the shaper (HarfBuzz) while
        # matching ligatures, so sequences are stored without them.
        cps = tuple(c for c in cps if c not in (0xFE0F, 0xFE0E))
        if not cps or any(skip_cp(c) for c in cps):
            continue
        if len(cps) > 1 and cps not in valid:
            cps = canon.get(cps, cps)           # re-insert missing ZWJs
        path = os.path.join(png_dir, fn)
        if len(cps) == 1:
            singles.setdefault(cps[0], path)
        else:
            seqs.setdefault(cps, path)
    # Lone regional-indicator letters only make sense if the pack also has the
    # flags; otherwise leave them out so flags fall back to Windows.
    if not any(0x1F1E6 <= s[0] <= 0x1F1FF for s in seqs):
        for c in range(0x1F1E6, 0x1F200):
            singles.pop(c, None)
    return singles, seqs


# Bitmap sizes (pixels per em) stored in the font. Rocket.Chat shows emojis at
# 12 / 14 / 22 / 44 CSS px, times the display scaling (100/125/150/200 %).
# Windows picks the nearest stored size and scales it with nearest-neighbour
# (blocky). Sizes ~8 % apart keep that scaling under ~4 %, which is hardly
# visible, at any zoom level.
STRIKES = [12, 13, 14, 15, 16, 17, 18, 20, 22, 24, 26, 28, 30, 33, 36, 39, 42, 44, 48, 52, 55, 60, 66]


QUANTIZE = True  # 256-colour palette PNGs: ~3x smaller, visually identical


def scale_all(path):
    """Return [(png_bytes, w, h)] for every strike, Lanczos-resampled."""
    from PIL import Image
    src = Image.open(path).convert("RGBA")
    out = []
    for ppem in STRIKES:
        size = round(IMG * ppem / PPEM)
        scale = size / max(src.width, src.height)
        w, h = max(1, round(src.width * scale)), max(1, round(src.height * scale))
        im = Image.new("RGBA", (size, size))
        im.paste(src.resize((w, h), Image.LANCZOS), ((size - w) // 2, (size - h) // 2))
        buf = io.BytesIO()
        if QUANTIZE:
            im = im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        im.save(buf, "PNG", optimize=True)
        out.append((buf.getvalue(), size, size))
    return out


def missing_components(singles, seqs):
    have = set(singles) | set(ZERO_WIDTH)
    return {c for cps in seqs for c in cps if c not in have and not skip_cp(c)}


def empty_glyph():
    return TTGlyphPen(None).glyph()


def build(png_dir, out_path, fmt="cbdt", pack="EmojiOne 4.5",
          credit="Emoji artwork provided by EmojiOne (https://www.joypixels.com).",
          manifest=None, member_prefix=""):
    singles, seqs = collect(png_dir)

    glyph_order = [".notdef"]
    cmap = {}
    advances = {".notdef": (ADVANCE, 0)}
    images = {}  # glyph name -> png path

    for cp in ZERO_WIDTH:
        n = gname((cp,))
        glyph_order.append(n)
        cmap[cp] = n
        advances[n] = (0, 0)

    # Building blocks of sequences that the pack has no picture for on their
    # own (e.g. Apple's set lacks a standalone U+2640 FEMALE SIGN, needed by
    # all "woman ..." sequences): blank glyphs, so the ligatures still work.
    # They stay before the image glyphs, keeping those contiguous.
    for cp in sorted(missing_components(singles, seqs)):
        n = gname((cp,))
        glyph_order.append(n)
        cmap[cp] = n
        advances[n] = (ADVANCE, 0)

    for cp, path in sorted(singles.items()):
        n = gname((cp,))
        if n in advances:
            continue
        glyph_order.append(n)
        cmap[cp] = n
        advances[n] = (ADVANCE, 0)
        images[n] = path

    ligs = []
    for cps, path in sorted(seqs.items()):
        if not all(c in cmap for c in cps):
            print("  skip (component missing):", os.path.basename(path))
            continue
        n = gname(cps)
        glyph_order.append(n)
        advances[n] = (ADVANCE, 0)
        images[n] = path
        ligs.append((cps, n))

    fb = FontBuilder(UPEM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf({n: empty_glyph() for n in glyph_order})
    fb.setupHorizontalMetrics(advances)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=-DESCENT)
    fb.setupNameTable({
        "familyName": FAMILY,
        "styleName": "Regular",
        "uniqueFontIdentifier": PS_NAME + "-" + pack.replace(" ", "") + "-" + VERSION,
        "fullName": FAMILY,
        "psName": PS_NAME,
        "version": "Version " + VERSION,
        "description": pack + " emoji artwork packaged as a font for Rocket.Chat. "
                       "The family name only exists so that CSS font stacks "
                       "pick it up; this is not an Apple font.",
        "licenseDescription": credit,
    })
    fb.setupOS2(
        sTypoAscender=ASCENT, sTypoDescender=-DESCENT, sTypoLineGap=0,
        usWinAscent=ASCENT, usWinDescent=DESCENT,
        fsType=0, achVendID="NONE",
    )
    fb.setupPost()
    fb.setupHead(unitsPerEm=UPEM)
    fb.setupMaxp()

    # Ligatures for ZWJ sequences, flags, skin tones, ...
    fea = ["languagesystem DFLT dflt;", "feature ccmp {"]
    for cps, n in ligs:
        fea.append("  sub %s by %s;" % (" ".join(cmap[c] for c in cps), n))
    fea.append("} ccmp;")
    addOpenTypeFeaturesFromString(fb.font, "\n".join(fea))

    if manifest:
        # Template mode: no artwork in the font. The installer's converter
        # (converter/EmojiFontBuilder.cs) adds the bitmaps on the user's PC,
        # taking image files from the official package as listed here.
        gid = {n: i for i, n in enumerate(glyph_order)}
        with open(manifest, "w", encoding="utf8", newline="\n") as f:
            f.write("# %s: glyph id <TAB> file inside the downloaded package\n" % pack)
            f.write("strikes\t%s\n" % " ".join(map(str, STRIKES)))
            f.write("metrics\t%d %d %d %d %d\n" % (UPEM, ASCENT, DESCENT, PPEM, BITMAP_DESCENT_PX))
            for n in sorted(images, key=gid.get):
                f.write("%d\t%s%s\n" % (gid[n], member_prefix, os.path.basename(images[n])))
    elif fmt == "sbix":
        add_sbix(fb.font, images)
    else:
        add_cbdt(fb.font, images, glyph_order)

    fb.font.save(out_path)
    print("wrote %s: %d glyphs, %d single emojis, %d sequences%s"
          % (out_path, len(glyph_order), len(singles), len(ligs),
             " (template)" if manifest else ""))


def add_sbix(font, images):
    from fontTools.ttLib.tables._s_b_i_x import table__s_b_i_x
    from fontTools.ttLib.tables.sbixStrike import Strike
    from fontTools.ttLib.tables.sbixGlyph import Glyph

    sbix = table__s_b_i_x()
    sbix.version = 1
    sbix.flags = 1
    strike = Strike(ppem=PPEM, resolution=72)
    for n in font.getGlyphOrder():
        if n in images:
            with open(images[n], "rb") as f:
                data = f.read()
            strike.glyphs[n] = Glyph(glyphName=n, graphicType="png ",
                                     imageData=data, originOffsetX=0,
                                     originOffsetY=-BITMAP_DESCENT_PX)
    sbix.strikes[PPEM] = strike
    font["sbix"] = sbix


def add_cbdt(font, images, glyph_order):
    """CBDT/CBLC (format 17 = small metrics + PNG), as Noto Color Emoji uses."""
    from fontTools.ttLib.tables import C_B_D_T_, C_B_L_C_
    from fontTools.ttLib.tables.BitmapGlyphMetrics import SmallGlyphMetrics
    from fontTools.ttLib.tables.E_B_L_C_ import (
        Strike, SbitLineMetrics, BitmapSizeTable, eblc_index_sub_table_1)
    from fontTools.ttLib.tables.C_B_D_T_ import cbdt_bitmap_format_17

    cbdt = newTable("CBDT")
    cbdt.version = 3.0
    cblc = newTable("CBLC")
    cblc.version = 3.0

    gid = {n: i for i, n in enumerate(glyph_order)}
    names = sorted((n for n in glyph_order if n in images), key=gid.get)

    # index sub tables over contiguous glyph id runs
    runs, cur = [], []
    for n in names:
        if cur and gid[n] != gid[cur[-1]] + 1:
            runs.append(cur)
            cur = []
        cur.append(n)
    if cur:
        runs.append(cur)

    def line_metrics(asc, desc, wmax):
        lm = SbitLineMetrics()
        lm.ascender, lm.descender = asc, desc
        lm.widthMax = wmax
        for a in ("caretSlopeNumerator", "caretSlopeDenominator", "caretOffset",
                  "minOriginSB", "minAdvanceSB", "maxBeforeBL", "minAfterBL",
                  "pad1", "pad2"):
            setattr(lm, a, 0)
        return lm

    # Pre-scale every emoji to many sizes with a high-quality filter.
    # Chromium/DirectWrite picks the strike closest to the rendered size and
    # only scales a little (with a cheap filter), so small emojis stay smooth.
    print("  resampling %d emojis to %d sizes ..." % (len(names), len(STRIKES)))
    with ProcessPoolExecutor() as ex:
        scaled = dict(zip(names, ex.map(scale_all, [images[n] for n in names],
                                        chunksize=32)))

    cblc.strikes, cbdt.strikeData = [], []
    for si, ppem in enumerate(STRIKES):
        descent_px = round(BITMAP_DESCENT_PX * ppem / PPEM)
        adv = round(ADVANCE * ppem / UPEM)
        bitmaps, wmax = {}, 0
        for n in names:
            data, w, h = scaled[n][si]
            m = SmallGlyphMetrics()
            m.width, m.height = w, h
            m.BearingX = max(0, (adv - w) // 2)
            m.BearingY = h - descent_px
            m.Advance = adv
            bmp = cbdt_bitmap_format_17(b"", font)
            bmp.metrics = m
            bmp.imageData = data
            bitmaps[n] = bmp
            wmax = max(wmax, w)

        asc = round(ASCENT * ppem / UPEM)
        desc = -round(DESCENT * ppem / UPEM)
        bst = BitmapSizeTable()
        bst.hori = line_metrics(asc, desc, wmax)
        bst.vert = line_metrics(asc, desc, wmax)
        bst.colorRef = 0
        bst.startGlyphIndex = gid[names[0]]
        bst.endGlyphIndex = gid[names[-1]]
        bst.ppemX = bst.ppemY = ppem
        bst.bitDepth = 32
        bst.flags = 1

        subs = []
        for run in runs:
            st = eblc_index_sub_table_1(None, font)
            st.indexFormat = 1
            st.imageFormat = 17
            st.names = run
            st.firstGlyphIndex = gid[run[0]]
            st.lastGlyphIndex = gid[run[-1]]
            subs.append(st)

        strike = Strike()
        strike.bitmapSizeTable = bst
        strike.indexSubTables = subs
        cblc.strikes.append(strike)
        cbdt.strikeData.append(bitmaps)

    font["CBDT"] = cbdt
    font["CBLC"] = cblc


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build an emoji font from a folder of emoji PNGs.")
    ap.add_argument("png_dir", help="folder with the emoji images, e.g. package/png/128")
    ap.add_argument("out", help="font file to write, e.g. EmojiOne.ttf")
    ap.add_argument("--name", default="Custom", help="name of the emoji style (only stored in the font's description)")
    a = ap.parse_args()
    build(a.png_dir, a.out, pack=a.name, credit="Emoji images: " + a.name + ".")
