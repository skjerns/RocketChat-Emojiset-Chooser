"""
Prepare an existing vector (COLR) emoji font for Rocket.Chat:

  * family renamed to "Apple Color Emoji" (the first name in Rocket.Chat's
    emoji font list, see README), credits kept
  * ASCII code points removed, so digits / '#' / '*' are never taken from it
  * scaled so an emoji is exactly 1em wide (Rocket.Chat clips wider glyphs)

Vector fonts stay sharp at every size, unlike bitmap emoji fonts, which
Windows scales with nearest-neighbour.

    python vector_font.py <in.ttf> <out.ttf> "<style name>" "<credit>"
"""

import sys
from collections import Counter

from fontTools.ttLib import TTFont

FAMILY = "Apple Color Emoji"
PS_NAME = "AppleColorEmoji"


def add_ligatures_without_fe0f(f):
    """Some fonts (OpenMoji) only match sequences written with U+FE0F, e.g.
    1F469 200D 2695 FE0F. Text often omits FE0F, so add the same ligatures
    without it."""
    fe0f = f.getBestCmap().get(0xFE0F)
    if not fe0f or "GSUB" not in f:
        return 0
    added = 0
    for lookup in f["GSUB"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            if getattr(st, "LookupType", None) == 7:          # extension
                st = st.ExtSubTable
            if not hasattr(st, "ligatures"):
                continue
            for first, ligs in st.ligatures.items():
                if first == fe0f:
                    continue
                have = {tuple(l.Component) for l in ligs}
                for lig in list(ligs):
                    short = tuple(c for c in lig.Component if c != fe0f)
                    if short != tuple(lig.Component) and short and short not in have:
                        new = type(lig)()
                        new.Component = list(short)
                        new.CompCount = len(short) + 1
                        new.LigGlyph = lig.LigGlyph
                        ligs.append(new)
                        have.add(short)
                        added += 1
                ligs.sort(key=lambda l: -len(l.Component))   # longest match first
    return added


def prepare(src, dst, pack, credit):
    f = TTFont(src)

    # 1em = the usual emoji advance: changing unitsPerEm scales everything
    # (outlines, COLR paints, metrics) uniformly, nothing else to touch.
    advances = Counter(adv for adv, _ in f["hmtx"].metrics.values() if adv > 0)
    emoji_adv = advances.most_common(1)[0][0]
    f["head"].unitsPerEm = emoji_adv

    for table in f["cmap"].tables:
        for cp in [cp for cp in table.cmap if cp < 0x80]:
            del table.cmap[cp]

    add_ligatures_without_fe0f(f)

    name = f["name"]
    keep = {0, 7, 8, 9, 11, 12, 13, 14}          # copyright, trademark, designer, license ...
    name.names = [n for n in name.names if n.nameID in keep]
    for nid, val in {1: FAMILY, 2: "Regular", 3: PS_NAME + "-" + pack.replace(" ", ""),
                     4: FAMILY, 5: "Version 1.000", 6: PS_NAME,
                     10: pack + " emoji (vector) for Rocket.Chat. The family name only "
                         "exists so that CSS font stacks pick it up; this is not an Apple font. "
                         + credit}.items():
        name.setName(val, nid, 3, 1, 0x409)
    f["OS/2"].fsType = 0
    for t in ("DSIG", "STAT", "fvar", "avar"):
        if t in f:
            del f[t]
    f.save(dst)
    return emoji_adv


if __name__ == "__main__":
    print(prepare(*sys.argv[1:5]))
