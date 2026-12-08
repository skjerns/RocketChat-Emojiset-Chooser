"""
One-step build: download the emoji packs, build one font per pack, compile the
Inno Setup installer -> dist/RocketChat-Emojiset-Chooser-Setup.exe

    python build.py            # all packs
    python build.py emojione   # only some packs (installer still expects all)
"""

import io
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

import build_font
import coverage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "build", "sources")
FONTS = os.path.join(HERE, "build", "fonts")
ISCC_CANDIDATES = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"),
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]


def download(url):
    print("  downloading", url)
    return urllib.request.urlopen(url).read()


def rmtree(path):
    """shutil.rmtree that also removes git's read-only files on Windows."""
    def onexc(func, p, exc):
        os.chmod(p, 0o666)
        func(p)
    if os.path.isdir(path):
        shutil.rmtree(path, onexc=onexc)


def sparse_clone(repo, subdir, dest, *more):
    """Fetch only one folder of a GitHub repo (shallow, sparse)."""
    rmtree(dest)
    subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none",
                    "--sparse", "https://github.com/%s.git" % repo, dest], check=True)
    subprocess.run(["git", "-C", dest, "sparse-checkout", "set", subdir, *more], check=True)


def fetch_emojione(d):
    data = download("https://registry.npmjs.org/emojione-assets/-/emojione-assets-4.5.0.tgz")
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        for m in tf.getmembers():
            if m.isfile() and m.name.startswith("package/png/128/"):
                m.name = os.path.basename(m.name)
                tf.extract(m, d, filter="data")


def fetch_twemoji(d):
    tmp = d + "_git"
    sparse_clone("jdecked/twemoji", "assets/72x72", tmp)
    shutil.move(os.path.join(tmp, "assets", "72x72"), d)
    rmtree(tmp)


def fetch_noto(d):
    tmp = d + "_git"
    sparse_clone("googlefonts/noto-emoji", "2D/png/128", tmp,
                 "third_party/region-flags/png")
    shutil.move(os.path.join(tmp, "2D", "png", "128"), d)
    # Flags live separately, named by region code (DE.png, GB-ENG.png).
    flags = os.path.join(tmp, "third_party", "region-flags", "png")
    for fn in os.listdir(flags):
        code = fn[:-4].upper()
        if len(code) == 2 and code.isalpha():          # DE -> regional indicators
            cps = [0x1F1E6 + ord(c) - ord("A") for c in code]
        elif code in ("GB-ENG", "GB-SCT", "GB-WLS"):   # subdivision tag flags
            tag = code.replace("-", "").lower()
            cps = [0x1F3F4] + [0xE0000 + ord(c) for c in tag] + [0xE007F]
        else:
            continue
        src = os.path.join(flags, fn)
        with open(src, "rb") as f:
            head = f.read(8)
        if head[1:4] != b"PNG":
            # git symlink checked out as a text file holding the target name
            with open(src, encoding="utf8") as f:
                src = os.path.join(flags, os.path.basename(f.read().strip()))
        shutil.copy(src,
                    os.path.join(d, "-".join("%x" % c for c in cps) + ".png"))
    rmtree(tmp)


def fetch_openmoji(d):
    data = download("https://github.com/hfg-gmuend/openmoji/releases/download/"
                    "17.0.0/openmoji-618x618-color.zip")
    os.makedirs(d, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if n.lower().endswith(".png"):
                with open(os.path.join(d, os.path.basename(n)), "wb") as f:
                    f.write(z.read(n))


PACKS = {
    "emojione": ("EmojiOne 4.5", fetch_emojione,
                 "Emoji artwork provided by EmojiOne (https://www.joypixels.com), "
                 "EmojiOne Free License."),
    "twemoji": ("Twemoji", fetch_twemoji,
                "Twemoji graphics by Twitter, Inc. and other contributors "
                "(https://github.com/jdecked/twemoji), CC-BY 4.0."),
    "noto": ("Noto Color Emoji", fetch_noto,
             "Noto Emoji by Google (https://github.com/googlefonts/noto-emoji), "
             "Apache License 2.0."),
    "openmoji": ("OpenMoji", fetch_openmoji,
                 "OpenMoji (https://openmoji.org), CC-BY-SA 4.0."),
}


PREVIEW = [0x1F600, 0x1F602, 0x1F60D, 0x1F914, 0x1F44D, 0x2764, 0x1F389,
           0x1F680, 0x1F525, 0x1F440, (0x1F1E9, 0x1F1EA)]


def make_preview(png_dir, out_bmp, size=32, gap=6):
    """A strip of sample emojis on white, as BMP for the installer page."""
    from PIL import Image
    singles, seqs = build_font.collect(png_dir)
    w = len(PREVIEW) * (size + gap) - gap + 8
    strip = Image.new("RGB", (w, size + 8), "white")
    x = 4
    for e in PREVIEW:
        path = seqs.get(e) if isinstance(e, tuple) else singles.get(e)
        if path:
            im = Image.open(path).convert("RGBA")
            im.thumbnail((size, size), Image.LANCZOS)
            strip.paste(im, (x + (size - im.width) // 2, 4 + (size - im.height) // 2), im)
        x += size + gap
    strip.save(out_bmp)


def main():
    wanted = sys.argv[1:] or list(PACKS)
    os.makedirs(FONTS, exist_ok=True)
    emoji_test = os.path.join(HERE, "build", "emoji-test.txt")
    coverage.load_emoji_test(emoji_test)       # downloads it if missing
    for key in wanted:
        name, fetch, credit = PACKS[key]
        print("==", name)
        d = os.path.join(SRC, key)
        if not os.path.isdir(d):
            fetch(d)
        build_font.build(d, os.path.join(FONTS, key + ".ttf"), pack=name, credit=credit)
        make_preview(d, os.path.join(FONTS, key + ".bmp"))

    # coverage line shown under each pack in the installer
    with open(os.path.join(FONTS, "packinfo.iss"), "w", encoding="utf8") as f:
        for key in PACKS:
            n, total, upto = coverage.coverage(os.path.join(SRC, key), emoji_test)
            f.write('#define Info_%s "%s / %s emojis  |  complete up to %s"\n'
                    % (key, format(n, ","), format(total, ","), upto))

    iscc = next((p for p in ISCC_CANDIDATES if os.path.isfile(p)), None)
    if not iscc:
        raise SystemExit("Inno Setup 6 not found (winget install JRSoftware.InnoSetup)")
    subprocess.run([iscc, "/Q", os.path.join(HERE, "installer.iss")], check=True, cwd=HERE)
    print("done:", os.path.join(HERE, "dist", "RocketChat-Emojiset-Chooser-Setup.exe"))


if __name__ == "__main__":
    main()
