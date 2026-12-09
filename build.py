"""
Build the installer -> dist/RocketChat-Emojiset-Chooser-Setup.exe

The installer contains NO emoji artwork. For every pack it contains
  * a template font (code points, ligatures, metrics; no images)
  * a manifest (glyph id -> image file inside the official package)
  * a small preview strip for the chooser page
At install time it downloads the official package (pinned version, SHA-256
checked) and converter/EmojiFontBuilder.exe builds the font locally.

    python build.py
"""

import hashlib
import io
import os
import subprocess
import tarfile
import urllib.request
import zipfile

import build_font
import coverage
import vector_font

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
ARCHIVES = os.path.join(BUILD, "archives")
SOURCES = os.path.join(BUILD, "sources")
PACKS_OUT = os.path.join(BUILD, "packs")
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
ISCC_CANDIDATES = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"),
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]

NPM = "https://registry.npmjs.org/"

# key: (display name, url, sha256, member prefix inside the archive, credit)
PACKS = {
    "apple": (
        "Apple", NPM + "emoji-datasource-apple/-/emoji-datasource-apple-16.0.0.tgz",
        "b34d1665e136f163b0d4433318df151895b785186e8c729b2211b43017945075",
        "package/img/apple/64/",
        "Apple emoji images from the emoji-datasource-apple package "
        "(https://github.com/iamcal/emoji-data). Copyright Apple Inc."),
    "emojione": (
        "EmojiOne 4.5", NPM + "emojione-assets/-/emojione-assets-4.5.0.tgz",
        "f55c1e3f230f1d552f17d18c936181234c9b155e304002d865124e6b0048acb5",
        "package/png/128/",
        "Emoji artwork provided by EmojiOne (https://www.joypixels.com)."),
    "twemoji": (
        "Twemoji", NPM + "emoji-datasource-twitter/-/emoji-datasource-twitter-16.0.0.tgz",
        "f64a530c63bca463bd8317fdc4615ce63a53a0c65018e4ce2d848aaba7a28877",
        "package/img/twitter/64/",
        "Twemoji graphics by Twitter, Inc. and contributors, CC-BY 4.0."),
    "noto": (
        "Noto Color Emoji", NPM + "emoji-datasource-google/-/emoji-datasource-google-16.0.0.tgz",
        "fb5fd131b362aab7a55542d2a147a79708cce0a8b1c1bbacd470172708b5c438",
        "package/img/google/64/",
        "Noto Emoji by Google, Apache License 2.0."),
    "openmoji": (
        "OpenMoji", "https://github.com/hfg-gmuend/openmoji/releases/download/17.0.0/"
                    "openmoji-72x72-color.zip",
        "fee0c272d0105f5b37e63dcc60c3759bda5a90c5ba2b160f64eaa768149eb5e9",
        "",
        "OpenMoji (https://openmoji.org), CC-BY-SA 4.0."),
}


# Styles that exist as vector (COLR) color fonts under open licenses. These
# stay sharp at every size and are shipped inside the installer (the PNG
# packages above are then only used for the preview strip).
VECTOR = {
    # key: (url, sha256, file inside zip or None, credit)
    "twemoji": (None, None, None,
                "Twemoji graphics by Twitter, Inc. and contributors "
                "(https://github.com/jdecked/twemoji), CC-BY 4.0."),
    "noto": ("https://raw.githubusercontent.com/googlefonts/noto-emoji/"
             "v2026-09-24-unicode18_0/2D/fonts/Noto-COLRv1.ttf",
             "b8e25ea68db82f9e4d0aee921f4420be2be39887bd5c893a2ad98710531f9d0c", None,
             "Noto Emoji by Google (https://github.com/googlefonts/noto-emoji), OFL 1.1."),
    "openmoji": ("https://github.com/hfg-gmuend/openmoji/releases/download/17.0.0/openmoji-font.zip",
                 "1de61d8dcb38d0bebbdd13c7057a65f5d957ead36ce4b61bd635f84e6f3cadba",
                 "OpenMoji-color-glyf_colr_0/OpenMoji-color-glyf_colr_0.ttf",
                 "OpenMoji (https://openmoji.org), CC-BY-SA 4.0."),
}
VECTOR_DIR = os.path.join(BUILD, "vector")
TWEMOJI_TAG = "v17.0.3"


def build_twemoji_colr():
    """Twemoji has no current ready-made vector font, so build one from its
    official SVGs with Google's nanoemoji (COLRv0: works on Windows 10 too).
    Takes ~30 minutes once; the result is cached."""
    out = os.path.join(VECTOR_DIR, "build", "Twemoji-COLRv0.ttf")
    if os.path.isfile(out):
        return out
    git = os.path.join(VECTOR_DIR, "twemoji_git")
    if not os.path.isdir(git):
        subprocess.run(["git", "clone", "--depth", "1", "--branch", TWEMOJI_TAG, "--filter=blob:none",
                        "--sparse", "https://github.com/jdecked/twemoji.git", git], check=True)
        subprocess.run(["git", "-C", git, "sparse-checkout", "set", "assets/svg"], check=True)
    svgs = os.path.join(VECTOR_DIR, "twsvg")
    os.makedirs(svgs, exist_ok=True)
    src = os.path.join(git, "assets", "svg")
    for fn in os.listdir(src):                     # nanoemoji wants emoji_u<cp>_<cp>.svg
        if fn.endswith(".svg"):
            cps = [c.lower() for c in fn[:-4].split("-") if c.lower() != "fe0f"]
            with open(os.path.join(src, fn), "rb") as a, \
                    open(os.path.join(svgs, "emoji_u" + "_".join(cps) + ".svg"), "wb") as b:
                b.write(a.read())
    toml = os.path.join(VECTOR_DIR, "tw.toml")
    with open(toml, "w") as f:
        f.write('family = "Twemoji"\noutput_file = "Twemoji-COLRv0.ttf"\n'
                'color_format = "glyf_colr_0"\nupem = 2048\nwidth = 2048\n'
                'ascender = 1900\ndescender = -500\n\n[axis.wght]\nname = "Weight"\n'
                'default = 400\n\n[master.regular]\nstyle_name = "Regular"\n'
                'srcs = ["twsvg/*.svg"]\n\n[master.regular.position]\nwght = 400\n')
    subprocess.run(["nanoemoji", "tw.toml"], check=True, cwd=VECTOR_DIR)
    return out


def vector_source(key):
    if key == "twemoji":
        return build_twemoji_colr()
    url, sha, member, _ = VECTOR[key]
    path = os.path.join(VECTOR_DIR, key + os.path.splitext(url)[1])
    if not os.path.isfile(path):
        os.makedirs(VECTOR_DIR, exist_ok=True)
        print("  downloading", url)
        with open(path, "wb") as f:
            f.write(urllib.request.urlopen(url).read())
    if hashlib.sha256(open(path, "rb").read()).hexdigest() != sha:
        raise SystemExit("SHA-256 mismatch for " + path)
    if member:
        out = os.path.join(VECTOR_DIR, os.path.basename(member))
        with zipfile.ZipFile(path) as z, open(out, "wb") as f:
            f.write(z.read(member))
        return out
    return path


def archive_path(key):
    url = PACKS[key][1]
    return os.path.join(ARCHIVES, key + (".zip" if url.endswith(".zip") else ".tgz"))


def fetch(key):
    """Download the pinned package (cached) and check its SHA-256."""
    name, url, sha, prefix, _ = PACKS[key]
    path = archive_path(key)
    if not os.path.isfile(path):
        os.makedirs(ARCHIVES, exist_ok=True)
        print("  downloading", url)
        with open(path, "wb") as f:
            f.write(urllib.request.urlopen(url).read())
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    if digest != sha:
        raise SystemExit("SHA-256 mismatch for %s: %s" % (path, digest))
    return path


def extract(key, path):
    """Unpack the pack's PNGs to build/sources/<key> (used for the template
    and the preview only; they are not shipped)."""
    prefix = PACKS[key][3]
    d = os.path.join(SOURCES, key)
    if os.path.isdir(d) and os.listdir(d):
        return d
    os.makedirs(d, exist_ok=True)
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.startswith(prefix) and n.lower().endswith(".png") and "/" not in n[len(prefix):]:
                    with open(os.path.join(d, n[len(prefix):]), "wb") as f:
                        f.write(z.read(n))
    else:
        with tarfile.open(path) as tf:
            for m in tf.getmembers():
                if m.isfile() and m.name.startswith(prefix) and "/" not in m.name[len(prefix):]:
                    m.name = m.name[len(prefix):]
                    tf.extract(m, d, filter="data")
    return d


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


def compile_converter():
    src = os.path.join(HERE, "converter", "EmojiFontBuilder.cs")
    out = os.path.join(BUILD, "EmojiFontBuilder.exe")
    subprocess.run([CSC, "/nologo", "/optimize+", "/target:exe", "/platform:anycpu",
                    "/out:" + out, "/r:System.Drawing.dll", "/r:System.IO.Compression.dll",
                    "/r:System.IO.Compression.FileSystem.dll", src], check=True)
    return out


def main():
    os.makedirs(PACKS_OUT, exist_ok=True)
    emoji_test = os.path.join(BUILD, "emoji-test.txt")
    coverage.load_emoji_test(emoji_test)          # downloads it if missing

    info = []
    for key, (name, url, sha, prefix, credit) in PACKS.items():
        print("==", name)
        d = extract(key, fetch(key))
        make_preview(d, os.path.join(PACKS_OUT, key + ".bmp"))
        for stale in (key + ".ttf", key + ".txt", key + "_v.ttf"):
            if os.path.isfile(os.path.join(PACKS_OUT, stale)):
                os.remove(os.path.join(PACKS_OUT, stale))

        if key in VECTOR:
            # vector font, shipped in the installer
            out = os.path.join(PACKS_OUT, key + "_v.ttf")
            vector_font.prepare(vector_source(key), out, name, VECTOR[key][3])
            n, total, upto = coverage.font_coverage(out, emoji_test)
            info.append('#define Info_%s "%s / %s emojis  |  complete up to %s  |  vector: sharp at any size"'
                        % (key, format(n, ","), format(total, ","), upto))
            url = sha = ext = ""
        else:
            # image-based: template + manifest, images downloaded at install time
            build_font.build(d, os.path.join(PACKS_OUT, key + ".ttf"), pack=name, credit=credit,
                             manifest=os.path.join(PACKS_OUT, key + ".txt"), member_prefix=prefix)
            n, total, upto = coverage.coverage(d, emoji_test)
            size_mb = os.path.getsize(archive_path(key)) / 1e6
            info.append('#define Info_%s "%s / %s emojis  |  complete up to %s  |  image-based, %d MB download"'
                        % (key, format(n, ","), format(total, ","), upto, round(size_mb)))
            ext = os.path.splitext(archive_path(key))[1]
        info.append('#define Missing_%s "%s"' % (key, format(total - n, ",")))
        info.append('#define Url_%s "%s"' % (key, url))
        info.append('#define Sha_%s "%s"' % (key, sha))
        info.append('#define Ext_%s "%s"' % (key, ext))
    with open(os.path.join(PACKS_OUT, "packinfo.iss"), "w", encoding="utf8") as f:
        f.write("\n".join(info) + "\n")

    compile_converter()
    iscc = next((p for p in ISCC_CANDIDATES if os.path.isfile(p)), None)
    if not iscc:
        raise SystemExit("Inno Setup 6 not found (winget install JRSoftware.InnoSetup)")
    subprocess.run([iscc, "/Q", os.path.join(HERE, "installer.iss")], check=True, cwd=HERE)
    print("done:", os.path.join(HERE, "dist", "RocketChat-Emojiset-Chooser-Setup.exe"))


if __name__ == "__main__":
    main()
