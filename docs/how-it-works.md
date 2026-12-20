# How it works

This page is for developers and for anyone who wants to check what the script really does to an APK. The file names below are the ones in PixelBoard 1.4.1; they are obfuscated and differ between builds, so the script finds them through `resources.arsc` and the language entry's `string_id` instead of hard-coding paths.

## 1. How Gboard describes a language

PixelBoard is a patched Gboard. Each language is described by a few small compiled XML files inside the APK:

```
language entry          <ime language="ku-IQ" string_id="ime_kurdish_iraq">
 └─ <include> per layout ("variant")     main_def=…  variant=…  variant_label=…
      └─ main_def                         keyboard definition: which row layout, which key files
           ├─ softkeys                    what each key id types (and what its cap shows)
           └─ key_mapping                 which key id sits at which grid position (D01 … B07)
```

A language can offer several layouts by listing several `<include>` elements with different `variant` names. Gboard does this for Arabic, Swedish and many others (the app's code only registers the first layout of each language; the others come from the XML). A `main_def` can branch with `<if language="…" variant="…">`.

## 2. What the script changes

| File (PixelBoard 1.4.1) | Change |
| --- | --- |
| `res/QVs.xml`, the Kurdish (Iraq) language entry | A second `<include>` with `variant="kurdish_windows"` and the label of Gboard's existing "PC" string. |
| `res/1ax.xml`, its keyboard definition | An `<if language="ku-IQ" variant="kurdish_windows">` branch with the Latin-shaped 10/9/7 row layout (it contains the Shift key), the number-row include that goes with that layout, and a `key_mapping` with a Shift state. Everything that was there before moves into the `<else>` branch, unchanged. |
| `res/AbJ.xml`, its key definitions | 52 key definitions appended: 26 normal, 26 shifted. The existing definitions are untouched. |
| the key mapping file | Not touched. |

All other entries of the APK are copied byte for byte. Stored entries keep zipalign-style alignment (4 bytes, and 16 KiB for native libraries, as in the original). The old v1 signature files are removed and the APK is signed again with v2/v3.

## 3. The Shift layer

Gboard has no "shifted character" attribute on a key. A second layer is a second set of key ids plus a key mapping that applies only while the keyboard is in the `SHIFT` state:

```
<key_mapping>                      D01 → id(q)   D02 → id(w)  …      (normal characters)
<key_mapping state="SHIFT,CAPS">   D01 → id(Q)   D02 → id(W)  …      (shifted characters)
<key_mapping state="CAPS+SHIFT">   back to the normal ids          (same pattern as Gboard's Georgian layout)
```

Gboard's own Georgian QWERTY layout is a script without letter case that has a Shift layer, so the script copies its recipe: the phone/split layouts, the number-row include and the position ids all come from that layout, found through its `string_id` (`ime_georgian_qwerty`).

The 52 key ids are the ids Gboard's English layout uses for `a`–`z` and `A`–`Z`. They are only handles; the characters they type are defined by this project. During development, a scan of every file the Kurdish keyboard loads found none that references these ids, so they cannot collide with anything else.

The characters themselves come from [`layout/kbdkurd.klc`](../layout/kbdkurd.klc), Microsoft's key table: scancodes `10`–`19` (Q–P), `1e`–`26` (A–L) and `2c`–`32` (Z–M), unshifted and shifted. The Windows punctuation keys (`[ ] ; ' , . /`) have no slot on the phone layout and are left to PixelBoard's symbols page.

Two details:

- **The heh key.** Its cap is `press_label="هـ"` (U+0647 U+0640) while `press_data="ه"` (U+0647), so what is typed is a plain heh.
- **Invisible characters.** The shifted H key types a zero-width non-joiner (U+200C) and shows the text `ZWNJ` on its cap.

## 4. Keeping the original layout untouched

After building, the script reads the new APK back and resolves the `<if language variant>` branches the way Gboard does, once for the original layout (`kurdish`) and once for the new one (`kurdish_windows`). It refuses to finish unless, for the original layout, the keyboard definition is identical to the original one, the original key definitions are identical, and the key mapping file is byte-identical.

## 5. Safety checks

The script stops (and writes nothing) if:

- the Kurdish (Iraq) letter grid is not exactly the stock one it knows;
- the key file or keyboard definition is also used by another language;
- the APK was patched by an older version of this script (start again from the original APK);
- Gboard's reference layouts (Georgian QWERTY, English) or the "PC" label are not found exactly once.

If the APK already has the PC layout, the script says so and does nothing. `--force` skips the stock-grid check only.

## 6. Verify a result yourself

```
apksigner verify --verbose PixelBoard-1.4.1-KurdishWin.apk
zipalign -c 4 PixelBoard-1.4.1-KurdishWin.apk
aapt dump xmltree PixelBoard-1.4.1-KurdishWin.apk res/QVs.xml
apktool d -s -o out PixelBoard-1.4.1-KurdishWin.apk     # then diff out/res against a decode of the original
```

The `apktool` diff should list exactly three files under `res/xml`.

## 7. Known limits and ideas

- Phone layout only; tablets and unfolded foldables show the same layout.
- The number row does not switch to symbols on Shift (it is shared Gboard code).
- The layout is labelled "PC" because that is a string Gboard already contains. A different label needs an edit of `resources.arsc`.
- Only PixelBoard 1.4.1 (Gboard 18.8.3) is supported. Other versions need their ids re-checked.
- A proper PixelBoard patch (Morphe, Kotlin/Smali) would survive upstream updates better than patching the finished APK. This script was the quickest way to try the idea.
