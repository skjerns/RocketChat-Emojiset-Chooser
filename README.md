# RocketChat-Emojiset-Chooser

Rocket.Chat 8.7 dropped its own emoji images and now uses the Windows emojis. This installer lets you pick a different emoji style for Rocket.Chat: the classic EmojiOne set, Apple, Twemoji, Noto or OpenMoji.

**[⬇ Download RocketChat-Emojiset-Chooser-Setup.exe](https://github.com/skjerns/RocketChat-Emojiset-Chooser/releases/latest/download/RocketChat-Emojiset-Chooser-Setup.exe)** (2 MB)  ·  or [install manually without the installer](MANUAL_INSTALL.md)

![Comparison](docs/comparison.png)

| Style | Emojis | Complete up to | Download during setup |
|---|---|---|---|
| EmojiOne (classic Rocket.Chat) | 2,768 / 3,963 | Emoji 11.0 (2018) | 88 MB |
| Apple | 3,766 / 3,963 | Emoji 16.0 (2024) | 99 MB |
| Twemoji | 3,769 / 3,963 | Emoji 16.0 (2024) | 62 MB |
| Noto Color Emoji | 3,769 / 3,963 | Emoji 16.0 (2024) | 74 MB |
| OpenMoji | 3,932 / 3,963 | Emoji 17.0 (2025) | 8 MB |

- Installs a font for your user only: no admin rights needed, no system files changed.
- Emojis a style doesn't have still show in the Windows style.
- Run it again to switch style. Uninstall via Settings › Apps.
- Silent install: `RocketChat-Emojiset-Chooser-Setup.exe /VERYSILENT /PACK=apple` (`emojione`, `apple`, `twemoji`, `noto`, `openmoji`).

**How it works:** Rocket.Chat's CSS asks for `"Apple Color Emoji"` before `"Segoe UI Emoji"`, so a font registered under that name wins. The installer contains no emoji images. It downloads the chosen style's official package (pinned version, SHA-256 checked) from npm or GitHub, and [`EmojiFontBuilder`](converter/EmojiFontBuilder.cs) turns it into a font on your PC.

Build it yourself with `python build.py` (needs fontTools, Pillow and Inno Setup 6).

Image sources: [emoji-data](https://github.com/iamcal/emoji-data) (Apple © Apple Inc., Twemoji CC-BY 4.0, Noto Apache 2.0) · [emojione-assets](https://www.npmjs.com/package/emojione-assets) (© EmojiOne/JoyPixels) · [OpenMoji](https://openmoji.org) (CC-BY-SA 4.0)
