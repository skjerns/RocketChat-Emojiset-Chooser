Rocket.Chat Emojiset Chooser
============================

Since version 8.7, Rocket.Chat no longer ships its own emoji images and uses
the emoji font of the operating system instead (on Windows: Segoe UI Emoji).

This setup installs an emoji style of your choice as a font, FOR YOUR USER
ACCOUNT ONLY:

  * EmojiOne          - the classic Rocket.Chat emojis (before 8.7)
  * Apple             - iPhone / Mac style
  * Twemoji           - Twitter / Discord style        (vector)
  * Noto Color Emoji  - Google / Android style         (vector, Windows 11)
  * OpenMoji          - open-source line-art style     (vector)

Vector styles are drawn from shapes, so they stay sharp at every size and
zoom level. EmojiOne and Apple only exist as images; Windows enlarges those
with a simple, blocky method, so at some zoom levels they can look a bit
blocky.

How it works:
  * The vector styles are included in this setup.
  * For EmojiOne and Apple this setup contains no images. It downloads them
    from the official package on the npm registry (checked against a fixed
    SHA-256 checksum) and turns them into a font on this PC. An internet
    connection is needed for these two.
  * No administrator rights needed, no Windows system files are changed.
  * Emojis missing from the chosen style keep showing up in the Windows style.
  * Other programs (Teams, Outlook, Word, ...) are not affected. Websites that
    ask for Apple's emoji font first may also show the chosen style.
  * To switch style, simply run this setup again and pick another one.

Technical note: the font is registered under the family name
"Apple Color Emoji" because that is the first name in Rocket.Chat's emoji font
list.

Uninstall: Settings > Apps > Installed apps > "Rocket.Chat Emojiset Chooser".
Then restart Rocket.Chat.

Sources and licenses:
  Apple: emoji-datasource-apple (github.com/iamcal/emoji-data), (c) Apple Inc.
         Downloaded during setup.
  EmojiOne: emojione-assets 4.5, (c) EmojiOne / JoyPixels. Downloaded during setup.
  Twemoji: (c) Twitter, Inc. and contributors, CC-BY 4.0 (github.com/jdecked/twemoji).
  Noto Emoji: (c) Google, SIL Open Font License 1.1 (github.com/googlefonts/noto-emoji).
  OpenMoji: openmoji.org, CC-BY-SA 4.0.
  The included vector fonts were renamed and resized for Rocket.Chat.
