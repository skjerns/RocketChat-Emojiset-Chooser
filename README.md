# RocketChat-Emojiset-Chooser

Rocket.Chat 8.7 dropped its own emoji images and now uses the Windows emojis. This installer lets you pick a different emoji style for Rocket.Chat: the classic EmojiOne set, Apple, Twemoji, Noto or OpenMoji.

**[⬇ Download RocketChat-Emojiset-Chooser-Setup.exe](https://github.com/skjerns/RocketChat-Emojiset-Chooser/releases/latest/download/RocketChat-Emojiset-Chooser-Setup.exe)** (6 MB)  ·  or [install manually without the installer](MANUAL_INSTALL.md)

![Comparison](docs/comparison.png)

| Style | Type | Emojis | Complete up to |
|---|---|---|---|
| Twemoji | **vector** (recommended) | 3,932 / 3,963 | Emoji 17.0 (2025) |
| Noto Color Emoji | **vector** (recommended), Windows 11 | 3,951 / 3,963 | Emoji 18.0 (2026) |
| OpenMoji | **vector** (recommended) | 3,932 / 3,963 | Emoji 17.0 (2025) |
| EmojiOne (classic Rocket.Chat) | image-based, 88 MB download during setup | 2,768 / 3,963 | Emoji 11.0 (2018) |
| Apple | image-based, 99 MB download during setup | 3,766 / 3,963 | Emoji 16.0 (2024) |

Vector styles stay sharp at every size and zoom level. EmojiOne and Apple only exist as images; Windows enlarges emoji images in a blocky way, so the fonts contain 23 pre-scaled sizes to keep that barely visible.

- Installs a font for your user only: no admin rights needed, no system files changed.
- Emojis a style doesn't have still show in the Windows style.
- Run it again to switch style. Uninstall via Settings › Apps.
- Silent install: `RocketChat-Emojiset-Chooser-Setup.exe /VERYSILENT /PACK=twemoji` (`twemoji` is the default; also `noto`, `openmoji`, `emojione`, `apple`).

**How it works:** Rocket.Chat's CSS asks for `"Apple Color Emoji"` before `"Segoe UI Emoji"`, so a font registered under that name wins. The vector styles are open-licensed fonts, renamed and resized for Rocket.Chat ([`vector_font.py`](vector_font.py)). For EmojiOne and Apple the installer contains no images: it downloads the official package (pinned version, SHA-256 checked) from npm, and [`EmojiFontBuilder`](converter/EmojiFontBuilder.cs) turns it into a font on your PC.

Build it yourself with `python build.py` (needs fontTools, Pillow, nanoemoji, uharfbuzz and Inno Setup 6).

Sources: [emoji-data](https://github.com/iamcal/emoji-data) (Apple © Apple Inc.) · [emojione-assets](https://www.npmjs.com/package/emojione-assets) (© EmojiOne/JoyPixels) · [Twemoji](https://github.com/jdecked/twemoji) (CC-BY 4.0) · [Noto Emoji](https://github.com/googlefonts/noto-emoji) (OFL 1.1) · [OpenMoji](https://openmoji.org) (CC-BY-SA 4.0)
