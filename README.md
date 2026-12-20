<div align="center">

# PixelBoard · Windows Kurdish layout

**English** · [کوردی (سۆرانی)](README.ku.md) · [فارسی](README.fa.md)

</div>

An add-on for [PixelBoard](https://github.com/Akshayykadam/PixelBoard) that adds the **Windows "Central Kurdish" keyboard layout** (`KBDKURD`) to your phone as a second layout for *Kurdish (Iraq)*, next to the original one. Letters sit on the same keys as on a Windows PC, and a real **Shift** key brings up the shifted characters.

> **Unofficial project.** It is not affiliated with or endorsed by Google, Microsoft or the PixelBoard author. This repository contains **no** PixelBoard, Gboard or Windows code or binaries: only a script that patches a copy of PixelBoard that *you* download, plus documentation.

## Why

If you type Kurdish (Sorani) on a Windows PC, you know the *Central Kurdish* layout: ق on the Q key, و on W, ە on E, and so on. The Kurdish layouts in Gboard and PixelBoard arrange the letters differently, so the muscle memory you built on the PC does not carry over to the phone.

This project brings the Windows arrangement to the phone without taking anything away: the original Kurdish layout stays, and the Windows one is added as a second layout you can switch to.

Choices that were made on purpose:

- **Shift works like Windows.** The shifted layer is exactly what Shift gives on Windows, for example ڕ (Shift+R), ێ (Shift+Y), ڵ (Shift+L), a zero-width non-joiner (Shift+H) and وو (Shift+W).
- **Clean keys.** There are no tiny symbols on the letter keys and no long-press popups. Symbols come from the numbers key, as usual.
- **The ه key is easy to recognise.** It is drawn as هـ (heh with a tatweel), so it cannot be mistaken for ە (U+06D5), but it types a plain ه (U+0647), without the tatweel.

## The layout

Letters are in the same positions as on the Windows layout. Press **Shift** (bottom-left) to get the second row of each table.

| Key | Q | W | E | R | T | Y | U | I | O | P |
|---|---|---|---|---|---|---|---|---|---|---|
| Normal | ق | و | ە | ر | ت | ی | ئ | ح | ۆ | پ |
| Shift | `` ` `` | وو | ي | ڕ | ط | ێ | ء | ع | ؤ | ث |

| Key | A | S | D | F | G | H | J | K | L |
|---|---|---|---|---|---|---|---|---|---|
| Normal | ا | س | د | ف | گ | هـ | ژ | ک | ل |
| Shift | آ | ش | ذ | إ | غ | ZWNJ | أ | ك | ڵ |

| Key | Z | X | C | V | B | N | M |
|---|---|---|---|---|---|---|---|
| Normal | ز | خ | ج | ڤ | ب | ن | م |
| Shift | ض | ص | چ | ظ | ى | ة | ـ |

The source of these tables is Microsoft's own key table, kept in [`layout/kbdkurd.klc`](layout/kbdkurd.klc). The number row and the bottom row (symbols key, comma, globe, space, period, enter) are PixelBoard's own.

## How to use

You need **Python 3.8 or newer**, the Android SDK **build-tools** (for `apksigner`) and a **JDK** (for `keytool`).

1. Download the official `PixelBoard-1.4.1.apk` from [PixelBoard's releases](https://github.com/Akshayykadam/PixelBoard/releases) and put it next to the script.
2. Run `python pixelboard_kurdish_windows.py PixelBoard-1.4.1.apk`.
3. The script writes `PixelBoard-1.4.1-KurdishWin.apk` and, the first time, creates `pixelboard-kurdish.keystore` next to it. **Keep that keystore.** Builds signed with it can be installed over each other without uninstalling.
4. Uninstall PixelBoard (only the first time, because the new APK has a different signing key), then install the new APK.
5. Open the keyboard's language settings, open **Kurdish (Iraq)** and enable the **PC** layout. Switch between the two layouts with the globe key.

Useful options: `--also-iran` (add the layout to *Kurdish (Iran)* as well), `--no-sign` (write an unsigned APK), `--keystore FILE` (use your own signing key), `--klc FILE` (use another key table). Run the script with `--help` for the full list.

If the script prints `STOPPED`, it found something it does not recognise (a different PixelBoard version, or an APK that was already patched) and left everything alone. Start again from the original APK.

> **Please do not upload the APK the script produces.** It contains Gboard (Google) and PixelBoard code. Share this script instead.

## What the script changes

Three small XML files inside the APK: the Kurdish (Iraq) language entry, its keyboard definition and its key definitions. Everything else is copied byte for byte, the native libraries keep their alignment, and the APK is signed again. The original Kurdish layout is left exactly as it was, and the script checks that itself before it finishes. Details are in [docs/how-it-works.md](docs/how-it-works.md).

## Status and limits

- Written for **PixelBoard 1.4.1** (Gboard 18.8.3). With any other version the script stops instead of guessing.
- **Early release.** The two-layout build has been installed and used on a real phone and works. The generated files are also checked by reading the finished APK back. So far only the author has tried it, so if something looks wrong, please open an issue and include your phone model, Android version and PixelBoard version.
- Phone layout only: tablets and unfolded foldables show the same layout.
- Shift does not change the number row.
- The new layout is labelled **PC**, which is a label Gboard already has.
- By default only *Kurdish (Iraq)* gets the new layout, because that is the locale Windows' Central Kurdish layout belongs to (`ku-Arab-IQ`).

## Credits

- **[PixelBoard](https://github.com/Akshayykadam/PixelBoard)** by Akshay Kadam ([@Akshayykadam](https://github.com/Akshayykadam)), licensed GPL-3.0. This project only exists on top of it. If you share this, please name the original project too.
- **Gboard** is a product of Google LLC; PixelBoard is a modification of it.
- The **Windows "Central Kurdish" layout** (`KBDKURD`, keyboard ID 00000492) is © Microsoft. The key table was read from [kbdlayout.info](https://kbdlayout.info/kbdkurd/).
- Built with the help of Claude (Anthropic). More notes in [NOTICE.md](NOTICE.md).

## License

[GPL-3.0-or-later](LICENSE), the same family of license as PixelBoard. The software is provided "as is", without any warranty. You are responsible for following the licenses and terms of the software you modify.
