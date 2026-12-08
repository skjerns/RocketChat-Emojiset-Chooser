Rocket.Chat Emojiset Chooser
============================

Since version 8.7, Rocket.Chat no longer ships its own emoji images and uses
the emoji font of the operating system instead (on Windows: Segoe UI Emoji).

This setup installs an emoji style of your choice as a font, FOR YOUR USER
ACCOUNT ONLY:

  * EmojiOne          - the classic Rocket.Chat emojis (before 8.7)
  * Apple             - iPhone / Mac style
  * Twemoji           - Twitter / Discord style
  * Noto Color Emoji  - Google / Android style
  * OpenMoji          - open-source line-art style

How it works:
  * This setup contains no emoji images. It downloads the images of the style
    you pick from its official package (npm registry or GitHub; the file is
    checked against a fixed SHA-256 checksum) and turns them into a font on
    this PC. An internet connection is needed during setup.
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

Image sources and licenses (downloaded at install time):
  Apple: emoji-datasource-apple (github.com/iamcal/emoji-data), (c) Apple Inc.
  EmojiOne: emojione-assets 4.5, (c) EmojiOne / JoyPixels.
  Twemoji: emoji-datasource-twitter, (c) Twitter, Inc. and contributors, CC-BY 4.0.
  Noto: emoji-datasource-google, (c) Google, Apache License 2.0.
  OpenMoji: openmoji.org, CC-BY-SA 4.0.
