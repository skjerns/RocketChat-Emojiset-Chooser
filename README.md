# RocketChat-Emojiset-Chooser

Rocket.Chat 8.7 dropped its own emoji images and now uses the Windows emojis. This installer brings back the classic EmojiOne emojis, or lets you pick Twemoji, Noto or OpenMoji instead.

**[⬇ Download RocketChat-Emojiset-Chooser-Setup.exe](https://github.com/skjerns/RocketChat-Emojiset-Chooser/releases/latest/download/RocketChat-Emojiset-Chooser-Setup.exe)**

![Comparison](docs/comparison.png)

| Pack | Emojis | Complete up to |
|---|---|---|
| EmojiOne (classic Rocket.Chat) | 2,768 / 3,963 | Emoji 11.0 (2018) |
| Twemoji | 3,932 / 3,963 | Emoji 17.0 (2025) |
| Noto Color Emoji | 3,951 / 3,963 | Emoji 18.0 (2026) |
| OpenMoji | 3,932 / 3,963 | Emoji 17.0 (2025) |

- Installs a font for your user only: no admin rights needed, no system files changed.
- Emojis a pack doesn't have still show in the Windows style.
- Run it again to switch style. Uninstall via Settings › Apps.

**How it works:** Rocket.Chat's CSS asks for `"Apple Color Emoji"` before `"Segoe UI Emoji"`. The installer registers the chosen pack under that family name, so Rocket.Chat uses it. It contains no Apple artwork.

Build it yourself with `python build.py` (needs fontTools, Pillow, git and Inno Setup 6).

Credits: EmojiOne by EmojiOne/JoyPixels · Twemoji (CC-BY 4.0) · Noto Emoji (Apache 2.0) · OpenMoji (CC-BY-SA 4.0)
