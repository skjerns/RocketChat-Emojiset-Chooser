# Manual installation (without the installer)

The installer does nothing magic: it builds an emoji font from an official image package and installs it for your user. You can do the same by hand in about five minutes. You need Windows 10 (1809+) or 11 and [Python 3](https://www.python.org/downloads/).

## 1. Get the tools

Open a terminal (Win+R → `cmd`) in an empty folder and run:

```
pip install fonttools pillow
curl -LO https://raw.githubusercontent.com/skjerns/RocketChat-Emojiset-Chooser/main/build_font.py
```

## 2. Download the emoji images

Pick one style, download its package and unpack it (`curl` and `tar` are built into Windows):

| Style | Download | Image folder after unpacking |
|---|---|---|
| EmojiOne (classic Rocket.Chat) | `curl -LO https://registry.npmjs.org/emojione-assets/-/emojione-assets-4.5.0.tgz` | `package\png\128` |
| Apple | `curl -LO https://registry.npmjs.org/emoji-datasource-apple/-/emoji-datasource-apple-16.0.0.tgz` | `package\img\apple\64` |
| Twemoji | `curl -LO https://registry.npmjs.org/emoji-datasource-twitter/-/emoji-datasource-twitter-16.0.0.tgz` | `package\img\twitter\64` |
| Noto | `curl -LO https://registry.npmjs.org/emoji-datasource-google/-/emoji-datasource-google-16.0.0.tgz` | `package\img\google\64` |
| OpenMoji | `curl -LO https://github.com/hfg-gmuend/openmoji/releases/download/17.0.0/openmoji-72x72-color.zip` | the unpacked folder |

Unpack with `tar -xzf <file>.tgz` (or `tar -xf openmoji-72x72-color.zip` for OpenMoji).

## 3. Build the font

```
python build_font.py package\png\128 EmojiOne.ttf --name EmojiOne
```

Use the image folder from the table. This takes about a minute.

## 4. Install the font

1. If you used the installer before, uninstall it first (Settings › Apps › "Rocket.Chat Emojiset Chooser"). Only one font named "Apple Color Emoji" can be active.
2. Right-click the `.ttf` file → **Install** (not "Install for all users"). No admin rights needed.
3. Quit Rocket.Chat completely: right-click its tray icon → **Quit**. Closing the window is not enough.
4. Start Rocket.Chat again.

## Uninstall

Settings › Personalization › Fonts → search for "Apple Color Emoji" → Uninstall. Then restart Rocket.Chat.

## Why the font is called "Apple Color Emoji"

Rocket.Chat asks for the fonts `"Apple Color Emoji"`, then `"Segoe UI Emoji"`. Windows has no font of the first name, so it normally uses Segoe UI Emoji. A font installed under that name is picked first, and any emoji it lacks still falls back to Segoe UI Emoji. The font contains whatever images you built it from.
