# RocketChatOldEmojis

Rocket.Chat 8.7 dropped its own emoji images and now uses the Windows emojis. This installer brings back the classic EmojiOne emojis, or lets you pick Twemoji, Noto or OpenMoji instead.

**[⬇ Download RocketChatOldEmojis-Setup.exe](https://github.com/skjerns/RocketChatOldEmojis/releases/latest/download/RocketChatOldEmojis-Setup.exe)**

![Comparison](docs/comparison.png)

- Installs a font for your user only: no admin rights needed, no system files changed.
- Emojis a pack doesn't have still show in the Windows style.
- Run it again to switch style. Uninstall via Settings › Apps.

**How it works:** Rocket.Chat's CSS asks for `"Apple Color Emoji"` before `"Segoe UI Emoji"`. The installer registers the chosen pack under that family name, so Rocket.Chat uses it. It contains no Apple artwork.

Build it yourself with `python build.py` (needs fontTools, Pillow, git and Inno Setup 6).

Credits: EmojiOne by EmojiOne/JoyPixels · Twemoji (CC-BY 4.0) · Noto Emoji (Apache 2.0) · OpenMoji (CC-BY-SA 4.0)
