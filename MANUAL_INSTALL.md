# Manual installation (without the installer)

The installer does nothing magic: it installs an emoji font for your user. You can do the same by hand.

## Twemoji, Noto, OpenMoji (vector, easiest)

1. Download the font from the [latest release](https://github.com/skjerns/RocketChat-Emojiset-Chooser/releases/latest):
   `RocketChat-Twemoji.ttf`, `RocketChat-Noto.ttf` (Windows 11 only) or `RocketChat-OpenMoji.ttf`.
2. Continue with [Install the font](#install-the-font).

## EmojiOne, Apple (image-based, build it yourself)

These two can't be redistributed, so you build the font from the official images. You need [Python 3](https://www.python.org/downloads/). Open a terminal (Win+R → `cmd`) in an empty folder:

```
pip install fonttools pillow
curl -LO https://raw.githubusercontent.com/skjerns/RocketChat-Emojiset-Chooser/main/build_font.py
```

Download and unpack the images (`curl` and `tar` are built into Windows), then build the font. This takes a few minutes.

**EmojiOne (classic Rocket.Chat):**
```
curl -LO https://registry.npmjs.org/emojione-assets/-/emojione-assets-4.5.0.tgz
tar -xzf emojione-assets-4.5.0.tgz
python build_font.py package\png\128 EmojiOne.ttf --name EmojiOne
```

**Apple:**
```
curl -LO https://registry.npmjs.org/emoji-datasource-apple/-/emoji-datasource-apple-16.0.0.tgz
tar -xzf emoji-datasource-apple-16.0.0.tgz
python build_font.py package\img\apple\64 Apple.ttf --name Apple
```

## Install the font

1. If you used the installer before, uninstall it first (Settings › Apps › "Rocket.Chat Emojiset Chooser"). Only one font named "Apple Color Emoji" can be active.
2. Right-click the `.ttf` file → **Install** (not "Install for all users"). No admin rights needed.
3. Quit Rocket.Chat completely: right-click its tray icon → **Quit**. Closing the window is not enough.
4. Start Rocket.Chat again.

## Uninstall

Settings › Personalization › Fonts → search for "Apple Color Emoji" → Uninstall. Then restart Rocket.Chat.

## Why the font is called "Apple Color Emoji"

Rocket.Chat asks for the fonts `"Apple Color Emoji"`, then `"Segoe UI Emoji"`. Windows has no font of the first name, so it normally uses Segoe UI Emoji. A font installed under that name is picked first, and any emoji it lacks still falls back to Segoe UI Emoji. The font contains whatever images you built it from.
