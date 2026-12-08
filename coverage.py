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
