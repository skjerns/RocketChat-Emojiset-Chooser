Rocket.Chat Emojiset Chooser
============================

Since version 8.7, Rocket.Chat no longer ships its own emoji images and uses
the emoji font of the operating system instead (on Windows: Segoe UI Emoji).

This setup installs an emoji style of your choice as a font, FOR YOUR USER
ACCOUNT ONLY:

  * EmojiOne          - the classic Rocket.Chat emojis (before 8.7)
  * Twemoji           - Twitter / Discord style
  * Noto Color Emoji  - Google / Android style
  * OpenMoji          - open-source line-art style

  * No administrator rights needed, no Windows system files are changed.
  * Emojis missing from the chosen style keep showing up in the Windows style.
  * Country flags show up as flags instead of two letters.
  * Other programs (Teams, Outlook, Word, ...) are not affected. Websites that
    ask for Apple's emoji font first may also show the chosen style.
  * To switch style, simply run this setup again and pick another one.

Technical note: the font is registered under the family name
"Apple Color Emoji" because that is the first name in Rocket.Chat's emoji font
list. It does not contain any Apple artwork.

Uninstall: Settings > Apps > Installed apps > "Rocket.Chat Emojiset Chooser".
Then restart Rocket.Chat.

Credits:
  EmojiOne artwork provided by EmojiOne (https://www.joypixels.com).
  Twemoji by Twitter, Inc. and contributors, CC-BY 4.0.
  Noto Emoji by Google, Apache License 2.0; flags from region-flags (public domain).
  OpenMoji (https://openmoji.org), CC-BY-SA 4.0.
