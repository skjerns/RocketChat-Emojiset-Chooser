"""Count how many official Unicode emojis an emoji pack covers."""

import os
import urllib.request

import build_font

TEST_URL = "https://unicode.org/Public/emoji/latest/emoji-test.txt"
YEAR = {"0.6": 2015, "0.7": 2015, "1.0": 2015, "2.0": 2015, "3.0": 2016,
        "4.0": 2016, "5.0": 2017, "11.0": 2018, "12.0": 2019, "12.1": 2019,
        "13.0": 2020, "13.1": 2020, "14.0": 2021, "15.0": 2022, "15.1": 2023,
        "16.0": 2024, "17.0": 2025, "18.0": 2026}


def load_emoji_test(cache):
    if not os.path.isfile(cache):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with open(cache, "wb") as f:
            f.write(urllib.request.urlopen(TEST_URL).read())
    out = []
    for line in open(cache, encoding="utf8"):
        if "; fully-qualified" not in line:
            continue
        cps = tuple(int(x, 16) for x in line.split(";")[0].split()
                    if int(x, 16) not in (0xFE0F, 0xFE0E))
        ver = line.split("#", 1)[1].split()[1].lstrip("E")
        out.append((cps, ver))
    return out


def coverage(png_dir, cache):
    singles, seqs = build_font.collect(png_dir)
    cmap = set(singles) | set(build_font.ZERO_WIDTH) | build_font.missing_components(singles, seqs)
    tests = load_emoji_test(cache)

    def has(cps):
        if len(cps) == 1:
            return cps[0] in singles
        return cps in seqs and all(c in cmap for c in cps)

    vers = sorted({v for _, v in tests}, key=lambda v: tuple(map(int, v.split("."))))
    complete = None
    for v in vers:
        group = [c for c, vv in tests if vv == v]
        if sum(map(has, group)) >= 0.95 * len(group):
            complete = v
        else:
            break
    n = sum(has(c) for c, _ in tests)
    upto = "Emoji %s (%s)" % (complete, YEAR.get(complete, "?")) if complete else "-"
    return n, len(tests), upto


if __name__ == "__main__":
    import sys
    print(coverage(sys.argv[1], os.path.join("build", "emoji-test.txt")))


def font_coverage(font_path, cache):
    """Like coverage(), but for a finished font: shape every official emoji
    (as Rocket.Chat inserts it, with FE0F) with HarfBuzz, the engine Chromium
    uses, and count those that come out as one visible glyph."""
    import uharfbuzz as hb
    load_emoji_test(cache)
    font = hb.Font(hb.Face(hb.Blob.from_file_path(font_path)))
    tests = []
    for line in open(cache, encoding="utf8"):
        if "; fully-qualified" not in line:
            continue
        text = "".join(chr(int(x, 16)) for x in line.split(";")[0].split())
        ver = line.split("#", 1)[1].split()[1].lstrip("E")
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {})
        gids = [g.codepoint for g in buf.glyph_infos]
        visible = [p for p in buf.glyph_positions if p.x_advance > 0]
        tests.append((0 not in gids and len(visible) == 1, ver))

    vers = sorted({v for _, v in tests}, key=lambda v: tuple(map(int, v.split("."))))
    complete = None
    for v in vers:
        group = [ok for ok, vv in tests if vv == v]
        if sum(group) >= 0.95 * len(group):
            complete = v
        else:
            break
    n = sum(ok for ok, _ in tests)
    upto = "Emoji %s (%s)" % (complete, YEAR.get(complete, "?")) if complete else "-"
    return n, len(tests), upto
