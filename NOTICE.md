# Notice

## What this repository is

A script and documentation that add the Windows "Central Kurdish" keyboard layout to a copy of PixelBoard that **you** download. It is an unofficial, independent project. It is not affiliated with, sponsored by or endorsed by Google, Microsoft or the author of PixelBoard.

## Third-party material

- **PixelBoard** (not included here). By Akshay Kadam, <https://github.com/Akshayykadam/PixelBoard>, licensed GPL-3.0. This project only works on top of it. Please read and respect its own license and legal disclaimer.
- **Gboard** (not included here). A product of Google LLC. "Google", "Gboard", "Android" and "Pixel" are trademarks of Google LLC, used here only to identify the software this project works with.
- **Windows keyboard layout data** (`layout/kbdkurd.klc`). The key table of Microsoft's `KBDKURD` layout (keyboard ID 00000492): a plain list of which character each key gives. © Microsoft. It was read from <https://kbdlayout.info/kbdkurd/> (generated from the Windows `kbdkurd.dll` tables) and is included so that the layout can be reproduced and checked. "Windows" and "Microsoft" are trademarks of Microsoft Corporation.

## Tools used while developing (not included)

Apktool, the Android SDK build-tools (`aapt`, `apksigner`, `zipalign`) and Androguard were used to inspect APKs and to check the results. To *run* the script you need `apksigner` (Android SDK build-tools) and `keytool` (a JDK).

## Do not redistribute the generated APK

The APK the script produces contains Gboard (Google) and PixelBoard code. Do not upload it to GitHub or anywhere else. Share the script instead; everyone can run it on their own copy of PixelBoard.

## AI assistance

This project was developed with Claude (Anthropic) as a coding and writing assistant. The maintainer is responsible for what is published here. The Kurdish and Persian pages should be read by native speakers; corrections are welcome as issues or pull requests.

## No warranty

Everything is provided "as is", without warranty of any kind. Sideloading modified apps is at your own risk, and you are responsible for following the licenses and terms of the software you modify.
