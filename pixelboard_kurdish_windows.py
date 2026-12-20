#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Add the Windows "Central Kurdish" keyboard layout (KBDKURD.DLL, KLID 00000492, ku-Arab-IQ) to PixelBoard as a
SECOND Kurdish layout ("PC"), next to the original one.

PixelBoard is a patched Gboard.  Gboard describes a language as a small XML entry that can list several layouts
(like Arabic or Swedish do).  This script keeps every original file as it is and adds, for "Kurdish (Iraq)":
  * a second layout entry labelled "PC"           (so you can enable/choose either layout in the language settings)
  * the Latin-shaped 10/9/7 key rows with a real Shift key for it
  * 26 normal + 26 shifted key definitions built from Microsoft's own key table (the shifted layer is what Windows
    gives you with Shift; the heh key is drawn as heh+tatweel but types plain U+0647)
Nothing else in the APK changes (all other entries are copied byte-for-byte, native-library alignment is kept) and it
is re-signed.

  python pixelboard_kurdish_windows.py PixelBoard-1.4.1.apk
  python pixelboard_kurdish_windows.py PixelBoard-1.4.1.apk --also-iran      # same for "Kurdish (Iran)"

Needs: Python 3.8+, and the Android SDK build-tools `apksigner` (+ `keytool` from a JDK to create a signing key).
Use --no-sign to get an unsigned APK and sign it yourself.

Unofficial: not affiliated with or endorsed by Google, Microsoft or the PixelBoard author.  This script contains no
PixelBoard/Gboard code; it patches a copy you downloaded yourself.  Do not redistribute the APK it produces (it contains
Gboard and PixelBoard code) - share this script instead.

Copyright (C) 2026 Ramtin
This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
version.  It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied
warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more details.
"""
import argparse
import glob
import io
import os
import re
import shutil
import struct
import subprocess
import sys
import unicodedata
import zipfile
import zlib


# =============================================================================
# 1. The Windows layout (Microsoft KBDKURD table, as exported to KLC by kbdlayout.info)
# =============================================================================

KLC_TEXT = r'''
; Central Kurdish Keyboard Layout (Windows KBDKURD.DLL, KLID 00000492, ku-Arab-IQ)
; Source: https://kbdlayout.info/kbdkurd/download/klc  (generated from KBDTABLES in kbdkurd.dll 10.0.29667.1000)
; Only the LAYOUT and LIGATURE sections are kept here.

KBD	KBDKURD	"Central Kurdish Keyboard Layout"
LOCALENAME	"ku-Arab-IQ"
LOCALEID	"00000492"

SHIFTSTATE

0	// Column 4
1	// Column 5 : Shift
2	// Column 6 :       Ctrl
3	// Column 7 : Shift Ctrl

LAYOUT		// an extra '@' at the end is a dead key

//SC	VK_		Cap	0	1	2	3
//--	---		----	----	----	----	----

02	1		0	0661	0021	-1	200d	// ARABIC-INDIC DIGIT ONE, EXCLAMATION MARK, <none>, ZERO WIDTH JOINER
03	2		0	0662	0040	-1	200c	// ARABIC-INDIC DIGIT TWO, COMMERCIAL AT, <none>, ZERO WIDTH NON-JOINER
04	3		0	0663	0023	-1	200e	// ARABIC-INDIC DIGIT THREE, NUMBER SIGN, <none>, LEFT-TO-RIGHT MARK
05	4		0	0664	0024	-1	200f	// ARABIC-INDIC DIGIT FOUR, DOLLAR SIGN, <none>, RIGHT-TO-LEFT MARK
06	5		0	0665	066a	-1	-1	// ARABIC-INDIC DIGIT FIVE, ARABIC PERCENT SIGN, <none>, <none>
07	6		0	0666	005e	-1	-1	// ARABIC-INDIC DIGIT SIX, CIRCUMFLEX ACCENT, <none>, <none>
08	7		0	0667	0026	-1	-1	// ARABIC-INDIC DIGIT SEVEN, AMPERSAND, <none>, <none>
09	8		0	0668	002a	-1	-1	// ARABIC-INDIC DIGIT EIGHT, ASTERISK, <none>, <none>
0a	9		0	0669	0029	-1	-1	// ARABIC-INDIC DIGIT NINE, RIGHT PARENTHESIS, <none>, <none>
0b	0		0	0660	0028	-1	-1	// ARABIC-INDIC DIGIT ZERO, LEFT PARENTHESIS, <none>, <none>
0c	OEM_MINUS	0	002d	005f	-1	-1	// HYPHEN-MINUS, LOW LINE, <none>, <none>
0d	OEM_PLUS	0	003d	002b	-1	-1	// EQUALS SIGN, PLUS SIGN, <none>, <none>
10	Q		0	0642	0060	-1	-1	// ARABIC LETTER QAF, GRAVE ACCENT, <none>, <none>
11	W		0	0648	%%	-1	-1	// ARABIC LETTER WAW, <null>, <none>, <none>
12	E		0	06d5	064a	-1	-1	// ARABIC LETTER AE, ARABIC LETTER YEH, <none>, <none>
13	R		0	0631	0695	-1	-1	// ARABIC LETTER REH, ARABIC LETTER REH WITH SMALL V BELOW, <none>, <none>
14	T		0	062a	0637	-1	-1	// ARABIC LETTER TEH, ARABIC LETTER TAH, <none>, <none>
15	Y		0	06cc	06ce	-1	-1	// ARABIC LETTER FARSI YEH, ARABIC LETTER YEH WITH SMALL V, <none>, <none>
16	U		0	0626	0621	-1	-1	// ARABIC LETTER YEH WITH HAMZA ABOVE, ARABIC LETTER HAMZA, <none>, <none>
17	I		0	062d	0639	-1	-1	// ARABIC LETTER HAH, ARABIC LETTER AIN, <none>, <none>
18	O		0	06c6	0624	-1	-1	// ARABIC LETTER OE, ARABIC LETTER WAW WITH HAMZA ABOVE, <none>, <none>
19	P		0	067e	062b	-1	-1	// ARABIC LETTER PEH, ARABIC LETTER THEH, <none>, <none>
1a	OEM_4		0	005d	007d	001b	-1	// RIGHT SQUARE BRACKET, RIGHT CURLY BRACKET, <control>, <none>
1b	OEM_6		0	005b	007b	001d	-1	// LEFT SQUARE BRACKET, LEFT CURLY BRACKET, <control>, <none>
1e	A		0	0627	0622	-1	-1	// ARABIC LETTER ALEF, ARABIC LETTER ALEF WITH MADDA ABOVE, <none>, <none>
1f	S		0	0633	0634	-1	-1	// ARABIC LETTER SEEN, ARABIC LETTER SHEEN, <none>, <none>
20	D		0	062f	0630	-1	-1	// ARABIC LETTER DAL, ARABIC LETTER THAL, <none>, <none>
21	F		0	0641	0625	-1	-1	// ARABIC LETTER FEH, ARABIC LETTER ALEF WITH HAMZA BELOW, <none>, <none>
22	G		0	06af	063a	-1	-1	// ARABIC LETTER GAF, ARABIC LETTER GHAIN, <none>, <none>
23	H		0	0647	200c	-1	-1	// ARABIC LETTER HEH, ZERO WIDTH NON-JOINER, <none>, <none>
24	J		0	0698	0623	-1	-1	// ARABIC LETTER JEH, ARABIC LETTER ALEF WITH HAMZA ABOVE, <none>, <none>
25	K		0	06a9	0643	-1	-1	// ARABIC LETTER KEHEH, ARABIC LETTER KAF, <none>, <none>
26	L		0	0644	06b5	-1	-1	// ARABIC LETTER LAM, ARABIC LETTER LAM WITH SMALL V, <none>, <none>
27	OEM_1		0	061b	003a	-1	-1	// ARABIC SEMICOLON, COLON, <none>, <none>
28	OEM_7		0	0027	0022	001c	-1	// APOSTROPHE, QUOTATION MARK, <control>, <none>
29	OEM_3		0	0060	007e	-1	-1	// GRAVE ACCENT, TILDE, <none>, <none>
2b	OEM_5		0	005c	007c	001c	-1	// REVERSE SOLIDUS, VERTICAL LINE, <control>, <none>
2c	Z		0	0632	0636	-1	-1	// ARABIC LETTER ZAIN, ARABIC LETTER DAD, <none>, <none>
2d	X		0	062e	0635	-1	-1	// ARABIC LETTER KHAH, ARABIC LETTER SAD, <none>, <none>
2e	C		0	062c	0686	-1	-1	// ARABIC LETTER JEEM, ARABIC LETTER TCHEH, <none>, <none>
2f	V		0	06a4	0638	-1	-1	// ARABIC LETTER VEH, ARABIC LETTER ZAH, <none>, <none>
30	B		0	0628	0649	-1	-1	// ARABIC LETTER BEH, ARABIC LETTER ALEF MAKSURA, <none>, <none>
31	N		0	0646	0629	-1	-1	// ARABIC LETTER NOON, ARABIC LETTER TEH MARBUTA, <none>, <none>
32	M		0	0645	0640	-1	-1	// ARABIC LETTER MEEM, ARABIC TATWEEL, <none>, <none>
33	OEM_COMMA	0	060c	003e	-1	-1	// ARABIC COMMA, GREATER-THAN SIGN, <none>, <none>
34	OEM_PERIOD	0	002e	003c	-1	-1	// FULL STOP, LESS-THAN SIGN, <none>, <none>
35	OEM_2		0	002f	061f	-1	-1	// SOLIDUS, ARABIC QUESTION MARK, <none>, <none>
39	SPACE		0	0020	0020	-1	-1	// SPACE, SPACE, <none>, <none>
56	OEM_102		0	005c	002f	-1	-1	// REVERSE SOLIDUS, SOLIDUS, <none>, <none>
53	DECIMAL		0	002e	002e	-1	-1	// FULL STOP, FULL STOP, <none>, <none>

LIGATURE

//VK_	Mod#	Char0	Char1	Char2	Char3
//----	----	----	----	----	----

W	1	0648	0648		// ARABIC LETTER WAW + ARABIC LETTER WAW

ENDKBD
'''


# =============================================================================
# 2. Android binary XML (AXML) reader/writer
# =============================================================================

RES_XML = 0x0003
RES_STRING_POOL = 0x0001
RES_XML_RESOURCE_MAP = 0x0180
RES_XML_START_NAMESPACE = 0x0100
RES_XML_END_NAMESPACE = 0x0101
RES_XML_START_ELEMENT = 0x0102
RES_XML_END_ELEMENT = 0x0103
RES_XML_CDATA = 0x0104

TYPE_REFERENCE = 0x01
TYPE_STRING = 0x03
TYPE_INT_DEC = 0x10
TYPE_INT_BOOLEAN = 0x12


class Elem:
    """name, attrs = [(name, kind, value)], kind in {'str','ref','int'}"""

    def __init__(self, name, attrs=None, children=None):
        self.name = name
        self.attrs = list(attrs or [])
        self.children = list(children or [])

    def get(self, name, default=None):
        for n, k, v in self.attrs:
            if n == name:
                return v
        return default

    def find_all(self, name):
        return [c for c in self.children if c.name == name]

    def __repr__(self):
        return f"<Elem {self.name} {len(self.attrs)} attrs {len(self.children)} children>"


# --------------------------------------------------------------------------- reading
def _read_pool(d, off):
    _t, hs, size, count, _style_count, flags, strings_start, _styles_start = struct.unpack_from("<HHIIIIII", d, off)
    utf8 = bool(flags & 0x100)
    offs = struct.unpack_from("<%dI" % count, d, off + hs)
    out = []
    base = off + strings_start
    for o in offs:
        p = base + o
        if utf8:
            l = d[p]; p += 1
            if l & 0x80:
                l = ((l & 0x7F) << 8) | d[p]; p += 1
            bl = d[p]; p += 1
            if bl & 0x80:
                bl = ((bl & 0x7F) << 8) | d[p]; p += 1
            out.append(d[p:p + bl].decode("utf-8"))
        else:
            l = struct.unpack_from("<H", d, p)[0]; p += 2
            if l & 0x8000:
                l = ((l & 0x7FFF) << 16) | struct.unpack_from("<H", d, p)[0]; p += 2
            out.append(d[p:p + l * 2].decode("utf-16le"))
    return out, size


def parse(d):
    """bytes -> (root Elem, info dict).  Raises on anything unexpected."""
    t, hs, total = struct.unpack_from("<HHI", d, 0)
    if t != RES_XML:
        raise ValueError("not a binary XML file")
    if total != len(d):
        raise ValueError(f"size field {total} != data length {len(d)}")
    off = hs
    strings = None
    resmap = []
    stack = []
    root = None
    info = {"raw_refs": []}
    while off < total:
        t, hs, sz = struct.unpack_from("<HHI", d, off)
        if t == RES_STRING_POOL:
            strings, _ = _read_pool(d, off)
        elif t == RES_XML_RESOURCE_MAP:
            resmap = list(struct.unpack_from("<%dI" % ((sz - hs) // 4), d, off + hs))
        elif t in (RES_XML_START_NAMESPACE, RES_XML_END_NAMESPACE, RES_XML_CDATA):
            raise ValueError(f"unsupported node type 0x{t:04x}")
        elif t == RES_XML_START_ELEMENT:
            ns, name, astart, asize, acount, _idi, _ci, _si = struct.unpack_from("<iIHHHHHH", d, off + 16)
            if ns != -1:
                raise ValueError("namespaced element unsupported")
            attrs = []
            p = off + 16 + astart
            for _ in range(acount):
                ans, aname, raw, vsize, res0, dtype, data = struct.unpack_from("<iIiHBBI", d, p)
                if ans != -1:
                    raise ValueError("namespaced attribute unsupported")
                an = strings[aname]
                if dtype == TYPE_STRING:
                    attrs.append((an, "str", strings[data]))
                    if raw != data:
                        raise ValueError(f"string attr {an}: raw {raw} != data {data}")
                elif dtype == TYPE_REFERENCE:
                    attrs.append((an, "ref", data))
                    info["raw_refs"].append(raw)
                elif dtype == TYPE_INT_DEC:
                    attrs.append((an, "int", data))
                    info.setdefault("raw_ints", []).append(raw)
                elif dtype == TYPE_INT_BOOLEAN:
                    attrs.append((an, "bool", data))
                else:
                    raise ValueError(f"unsupported attr type 0x{dtype:02x} on {an}")
                if vsize != 8 or res0 != 0:
                    raise ValueError("unexpected Res_value header")
                p += 20
            e = Elem(strings[name], attrs)
            if stack:
                stack[-1].children.append(e)
            else:
                if root is not None:
                    raise ValueError("multiple roots")
                root = e
            stack.append(e)
        elif t == RES_XML_END_ELEMENT:
            stack.pop()
        else:
            raise ValueError(f"unknown chunk 0x{t:04x}")
        off += sz
    info["resmap"] = resmap
    info["strings"] = strings
    return root, info


# --------------------------------------------------------------------------- writing
def _enc_len(n):
    if n < 0x80:
        return bytes([n])
    return bytes([0x80 | (n >> 8), n & 0xFF])


def _build_pool(strings):
    data = bytearray()
    offsets = []
    for s in strings:
        offsets.append(len(data))
        b = s.encode("utf-8")
        chars = len(s.encode("utf-16le")) // 2
        data += _enc_len(chars) + _enc_len(len(b)) + b + b"\x00"
    while len(data) % 4:
        data.append(0)
    strings_start = 28 + 4 * len(strings)
    size = strings_start + len(data)
    out = struct.pack("<HHIIIIII", RES_STRING_POOL, 28, size, len(strings), 0, 0x100, strings_start, 0)
    out += struct.pack("<%dI" % len(strings), *offsets) + bytes(data)
    return out


def build(root, raw_ref_value=-1):
    strings, index = [], {}

    def S(s):
        if s not in index:
            index[s] = len(strings)
            strings.append(s)
        return index[s]

    nodes = bytearray()
    line = [1]

    def emit(e):
        line[0] += 1
        ln = line[0]
        name_i = S(e.name)
        ab = bytearray()
        for n, kind, v in e.attrs:
            ni = S(n)
            if kind == "str":
                si = S(v)
                ab += struct.pack("<iIiHBBI", -1, ni, si, 8, 0, TYPE_STRING, si)
            elif kind == "ref":
                ab += struct.pack("<iIiHBBI", -1, ni, raw_ref_value, 8, 0, TYPE_REFERENCE, v)
            elif kind == "int":
                ab += struct.pack("<iIiHBBI", -1, ni, -1, 8, 0, TYPE_INT_DEC, v & 0xFFFFFFFF)
            elif kind == "bool":
                ab += struct.pack("<iIiHBBI", -1, ni, -1, 8, 0, TYPE_INT_BOOLEAN, v & 0xFFFFFFFF)
            else:
                raise ValueError(kind)
        nodes.extend(struct.pack("<HHIII", RES_XML_START_ELEMENT, 16, 36 + len(ab), ln, 0xFFFFFFFF))
        nodes.extend(struct.pack("<iIHHHHHH", -1, name_i, 20, 20, len(e.attrs), 0, 0, 0))
        nodes.extend(ab)
        for c in e.children:
            emit(c)
        line[0] += 1
        nodes.extend(struct.pack("<HHIII", RES_XML_END_ELEMENT, 16, 24, line[0], 0xFFFFFFFF))
        nodes.extend(struct.pack("<iI", -1, name_i))

    emit(root)
    pool = _build_pool(strings)
    resmap = struct.pack("<HHI", RES_XML_RESOURCE_MAP, 8, 8)
    total = 8 + len(pool) + len(resmap) + len(nodes)
    return struct.pack("<HHI", RES_XML, 8, total) + pool + resmap + bytes(nodes)


# --------------------------------------------------------------------------- helpers
def dump(e, indent=0, out=None):
    """Readable text dump (for diffing/inspection)."""
    out = [] if out is None else out
    parts = []
    for n, k, v in e.attrs:
        if k == "ref":
            parts.append(f'{n}=@0x{v:08x}')
        elif k in ("int", "bool"):
            parts.append(f"{n}={v}")
        else:
            parts.append(f'{n}="{v}"')
    out.append("  " * indent + f"<{e.name} " + " ".join(parts) + ">")
    for c in e.children:
        dump(c, indent + 1, out)
    return out


# =============================================================================
# 3. resources.arsc reader: resource id -> file path
# =============================================================================

RES_TABLE = 0x0002
RES_TABLE_PACKAGE = 0x0200
RES_TABLE_TYPE = 0x0201

FLAG_SPARSE = 0x01
FLAG_OFFSET16 = 0x02
ENTRY_COMPLEX = 0x0001
ENTRY_COMPACT = 0x0008


def _pool(d, off):
    _t, hs, size, count, _sc, flags, strings_start, _ss = struct.unpack_from("<HHIIIIII", d, off)
    utf8 = bool(flags & 0x100)
    offs = struct.unpack_from("<%dI" % count, d, off + hs)
    base = off + strings_start

    def get(i):
        p = base + offs[i]
        if utf8:
            l = d[p]; p += 1
            if l & 0x80:
                p += 1
            bl = d[p]; p += 1
            if bl & 0x80:
                bl = ((bl & 0x7F) << 8) | d[p]; p += 1
            return d[p:p + bl].decode("utf-8", "replace")
        l = struct.unpack_from("<H", d, p)[0]; p += 2
        if l & 0x8000:
            l = ((l & 0x7FFF) << 16) | struct.unpack_from("<H", d, p)[0]; p += 2
        return d[p:p + l * 2].decode("utf-16le", "replace")

    return get, count, size


def file_resources(arsc):
    """-> dict resource_id -> [path, ...] for every entry whose value is a string (i.e. file references)."""
    t, hs, size, pkg_count = struct.unpack_from("<HHII", arsc, 0)
    if t != RES_TABLE:
        raise ValueError("not a resource table")
    off = hs
    global_get, _n, psize = _pool(arsc, off)
    off += psize
    out = {}
    while off < size:
        ct, chs, csz = struct.unpack_from("<HHI", arsc, off)
        if ct == RES_TABLE_PACKAGE:
            pkg_id = struct.unpack_from("<I", arsc, off + 8)[0]
            poff = off + chs
            pend = off + csz
            while poff < pend:
                tt, ths, tsz = struct.unpack_from("<HHI", arsc, poff)
                if tt == RES_TABLE_TYPE:
                    type_id, flags, _res, entry_count, entries_start = struct.unpack_from("<BBHII", arsc, poff + 8)
                    tbl = poff + ths
                    if flags & FLAG_SPARSE:
                        pairs = struct.unpack_from("<%dH" % (entry_count * 2), arsc, tbl)
                        items = [(pairs[2 * i], pairs[2 * i + 1] * 4) for i in range(entry_count)]
                    elif flags & FLAG_OFFSET16:
                        offs = struct.unpack_from("<%dH" % entry_count, arsc, tbl)
                        items = [(i, o * 4) for i, o in enumerate(offs) if o != 0xFFFF]
                    else:
                        offs = struct.unpack_from("<%dI" % entry_count, arsc, tbl)
                        items = [(i, o) for i, o in enumerate(offs) if o != 0xFFFFFFFF]
                    for idx, eo in items:
                        e = poff + entries_start + eo
                        esize, eflags, _key = struct.unpack_from("<HHI", arsc, e)
                        if eflags & ENTRY_COMPLEX:
                            continue
                        if eflags & ENTRY_COMPACT:
                            dtype = (eflags >> 8) & 0xFF
                            data = struct.unpack_from("<I", arsc, e + 4)[0]
                        else:
                            _vs, _r0, dtype, data = struct.unpack_from("<HBBI", arsc, e + 8)
                        if dtype == 0x03:
                            rid = (pkg_id << 24) | (type_id << 16) | idx
                            out.setdefault(rid, []).append(global_get(data))
                poff += tsz
        off += csz
    return out


# =============================================================================
# 4. The layout generator (Windows key table -> Gboard files)
# =============================================================================

PC_VARIANT = "kurdish_windows"
PC_LABEL_TEXT = "PC"                      # an existing Gboard string; shown in the layout list

WIN_ROWS = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
LATIN_ORDER = "".join(WIN_ROWS)
WIN_SCANCODES = (["10", "11", "12", "13", "14", "15", "16", "17", "18", "19"]
                 + ["1e", "1f", "20", "21", "22", "23", "24", "25", "26"]
                 + ["2c", "2d", "2e", "2f", "30", "31", "32"])

TPL_PLAIN = 0x7F0B2669       # key whose label is its own character (what Gboard uses for ordinary letter keys)
TPL_LABELED = 0x7F0B2662     # key whose label differs from the inserted text (press_label)

HEH, TATWEEL = "\u0647", "\u0640"
# Keys whose cap text differs from what they type.  heh is drawn as heh+tatweel so it can't be mistaken for AE (U+06D5)
CAP_LABELS = {HEH: HEH + TATWEEL, "\u200c": "ZWNJ", "\u200d": "ZWJ", "\u200e": "LRM", "\u200f": "RLM"}

POSITIONS = [f"D{i:02d}" for i in range(1, 12)] + [f"C{i:02d}" for i in range(1, 12)] + [f"B{i:02d}" for i in range(0, 10)]


# ----------------------------------------------------------------------------- the Windows layout (KLC)
def parse_klc(text):
    """KLC text -> {scancode: (vk, base, shift)} where base/shift are strings (shift None when empty)."""
    rows, ligs, section = {}, {}, None
    for raw in text.splitlines():
        if raw.lstrip().startswith(";"):
            continue
        line = raw.split("//")[0].strip()
        if not line:
            continue
        head = line.split()[0]
        if head in ("SHIFTSTATE", "LAYOUT", "LIGATURE", "KEYNAME", "KEYNAME_EXT", "ENDKBD", "KBD", "LOCALENAME", "LOCALEID"):
            section = head
            continue
        tok = line.split()
        if section == "LAYOUT":
            rows[tok[0]] = (tok[1], tok[3:])
        elif section == "LIGATURE":
            ligs[(tok[0], int(tok[1]))] = "".join(chr(int(c, 16)) for c in tok[2:])

    def decode(cell, vk, state):
        if cell == "-1":
            return None
        if cell == "%%":
            return ligs[(vk, state)]
        return chr(int(cell.rstrip("@"), 16))

    return {sc: (vk, decode(cols[0], vk, 0), decode(cols[1], vk, 1)) for sc, (vk, cols) in rows.items()}


def pc_specs(klc):
    out = []
    for vk, sc in zip(LATIN_ORDER, WIN_SCANCODES):
        k, base, shift = klc[sc]
        assert k == vk and base and shift, (k, vk)
        out.append(dict(vk=vk, base=base, shift=shift))
    return out


# ----------------------------------------------------------------------------- key definitions
def _pc_key(key_id, press):
    label = CAP_LABELS.get(press, press)
    a = {"id": ("ref", key_id), "press_data": ("str", press)}
    if label != press:
        a["press_label"] = ("str", label)
        return TPL_LABELED, Elem("softkey", [(n, k, v) for n, (k, v) in sorted(a.items())])
    return TPL_PLAIN, Elem("softkey", [(n, k, v) for n, (k, v) in sorted(a.items())])


def pc_softkey_lists(lower_ids, upper_ids, sp):
    assert len(lower_ids) == len(upper_ids) == len(sp) == 26
    lists = {TPL_PLAIN: [], TPL_LABELED: []}
    for kid, s in zip(lower_ids, sp):
        t, e = _pc_key(kid, s["base"]); lists[t].append(e)
    for kid, s in zip(upper_ids, sp):
        t, e = _pc_key(kid, s["shift"]); lists[t].append(e)
    return [Elem("softkey_list", [("splitter", "str", ","), ("template_id", "ref", t)], lists[t])
            for t in (TPL_PLAIN, TPL_LABELED) if lists[t]]


def add_softkeys(stock_root, lists):
    """Stock softkeys file + extra key definitions (the stock definitions stay exactly as they were)."""
    kids = []
    for c in stock_root.children:
        kids.append(Elem(c.name, c.attrs, c.children + lists) if c.name == "softkeys" else c)
    return Elem(stock_root.name, stock_root.attrs, kids)


# ----------------------------------------------------------------------------- key mapping (normal + Shift state)
def _block(state, ids, views, dups):
    maps = []
    for i, v in enumerate(views):
        maps.append(Elem("mapping", [("key_id", "ref", ids[i]), ("view_id", "ref", v)]))
        if i in dups:
            maps.append(Elem("mapping", [("key_id", "ref", ids[i]), ("view_id", "ref", dups[i])]))
    return Elem("key_mapping", [("state", "str", state)] if state else [], maps)


def pc_mapping_blocks(lower_ids, upper_ids, views, dups):
    return [_block(None, lower_ids, views, dups),
            _block("SHIFT,CAPS", upper_ids, views, dups),
            _block("CAPS+SHIFT", lower_ids, views, dups)]      # shift + auto-caps together -> normal layer again


# ----------------------------------------------------------------------------- reading Gboard's own reference layouts
def iter_elems(e):
    yield e
    for c in e.children:
        yield from iter_elems(c)


def latin_letter_ids(softkeys_root):
    """{letter: key id} for the 26+26 single-letter keys of a Latin letters softkeys file."""
    out = {}
    for e in iter_elems(softkeys_root):
        if e.name == "softkey":
            pd = e.get("press_data")
            if pd and len(pd) == 1 and pd.isalpha() and pd.isascii():
                out.setdefault(pd, set()).add(e.get("id"))
    assert all(len(v) == 1 for v in out.values()), "ambiguous letter ids"
    out = {k: next(iter(v)) for k, v in out.items()}
    assert len(out) == 52 and all(c in out for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return out


def pc_phone_positions(mapping_root):
    """Latin-layout mapping (Georgian QWERTY style): -> (26 view ids in D01..B07 order, {index: dup view id})."""
    entries = [(m.get("key_id"), m.get("view_id")) for m in mapping_root.find_all("key_mapping")[0].find_all("mapping")]
    views, dups, prev = [], {}, None
    for kid, vid in entries:
        if prev is not None and kid == prev:
            dups[len(views) - 1] = vid          # same key shown twice (split keyboard with duplicate keys)
        else:
            views.append(vid)
        prev = kid
    assert len(views) >= 26 and len(dups) == 2, (len(views), len(dups))
    return views[:26], dups


def pc_layout_views(main_root):
    """The four body layouts of a Latin-style main_def, in document order: tablet, split+dup, split, phone."""
    kb = main_root.find_all("keyboard")[0]
    lay = [e.get("layout") for e in iter_elems(kb) if e.name == "view" and e.get("layout") is not None]
    assert len(lay) == 4, lay
    return dict(tablet=lay[0], split_dup=lay[1], split=lay[2], phone=lay[3])


def pc_numberrow_include(main_root):
    for c in main_root.children:
        if c.name == "if" and c.get("enable_number_row") is not None:      # boolean attribute (type 0x12)
            return c.children[0].get("href")
    raise ValueError("no number-row include")


# ----------------------------------------------------------------------------- the keyboard definition (main_def)
def pc_condition(language):
    return [("language", "str", language), ("variant", "str", PC_VARIANT)]


def build_pc_main(stock_main, g_layouts, g_numrow, blocks, language, map_href):
    """Stock main_def + an <if language variant> branch for the PC layout.  The stock parts move into the <else>."""
    assert [c.name for c in stock_main.children][:2] == ["include", "keyboard"]
    kb = stock_main.children[1]
    body = kb.children[-1]
    assert body.name == "view" and body.get("layout") is None
    stock_chain = kb.children[:-1]
    pc_chain = Elem("if", pc_condition(language), [
        Elem("if", [("keyboard_mode", "str", "split")], [
            Elem("if", [("split_with_duplicate_keys", "bool", 0xFFFFFFFF)],
                 [Elem("view", [("layout", "ref", g_layouts["split_dup"]), ("type", "str", "body")])]),
            Elem("else", [], [Elem("view", [("layout", "ref", g_layouts["split"]), ("type", "str", "body")])]),
        ]),
        Elem("else", [], [Elem("view", [("layout", "ref", g_layouts["phone"]), ("type", "str", "body")])]),
    ])
    new_body_kids = []
    swapped = 0
    for c in body.children:
        if c.name == "include" and c.get("href") == map_href:
            new_body_kids.append(Elem("if", pc_condition(language), blocks))
            new_body_kids.append(Elem("else", [], [c]))
            swapped += 1
        else:
            new_body_kids.append(c)
    assert swapped == 1, "mapping include not found in the body view"
    new_kb = Elem(kb.name, kb.attrs, [pc_chain, Elem("else", [], stock_chain), Elem(body.name, body.attrs, new_body_kids)])
    out = []
    for c in stock_main.children:
        if c is kb:
            out.append(new_kb)
        elif c.name == "if" and c.get("enable_number_row") is not None:
            out.append(Elem("if", c.attrs, [Elem("if", pc_condition(language), [Elem("include", [("href", "ref", g_numrow)])]),
                                            Elem("else", [], c.children)]))
        else:
            out.append(c)
    return Elem(stock_main.name, stock_main.attrs, out)


def project(e, language, variant):
    """Resolve the <if language/variant> branches for one concrete layout (what Gboard does when it loads it)."""
    only_lv = lambda x: x.attrs and {n for n, k, v in x.attrs} <= {"language", "variant"}
    out, prev = [], None
    for c in e.children:
        if c.name == "if" and only_lv(c):
            taken = all((language in v.split("|")) if n == "language" else (variant in v.split("|"))
                        for n, k, v in c.attrs)
            if taken:
                out.extend(project(c, language, variant).children)
            prev = taken
        elif c.name == "else" and prev is not None:
            if not prev:
                out.extend(project(c, language, variant).children)
            prev = None
        else:
            out.append(project(c, language, variant))
            prev = None
    return Elem(e.name, e.attrs, out)


# ----------------------------------------------------------------------------- the language entry (second layout)
def add_pc_ime(file_root, label_id):
    ime = file_root.children[0]
    inc = ime.children[0]
    assert ime.name == "ime" and inc.name == "include" and len(ime.children) == 1
    attrs = []
    for n, k, v in inc.attrs:
        if n == "variant":
            attrs.append((n, "str", PC_VARIANT))
        elif n == "variant_label":
            attrs.append((n, "ref", label_id))
        else:
            attrs.append((n, k, v))
    new_ime = Elem(ime.name, ime.attrs, ime.children + [Elem("include", attrs)])
    return Elem(file_root.name, file_root.attrs, [new_ime] + file_root.children[1:])


# ----------------------------------------------------------------------------- stock layout helpers (safety check)
def stock_position_ids(mapping_root):
    """First <key_mapping>: distinct key ids in order of first appearance (split-mode duplicates are skipped)."""
    km = mapping_root.find_all("key_mapping")[0]
    ids = []
    for m in km.find_all("mapping"):
        kid = m.get("key_id")
        if kid not in ids:
            ids.append(kid)
    return ids


def stock_grid(softkeys_root, position_ids):
    id2press = {}
    for soft in softkeys_root.find_all("softkeys"):
        for lst in soft.find_all("softkey_list"):
            for sk in lst.find_all("softkey"):
                id2press[sk.get("id")] = sk.get("press_data")
    return {pos: id2press.get(kid) for pos, kid in zip(POSITIONS, position_ids)}, set(id2press)


# =============================================================================
# 4b. APK rewriting (copy everything byte-for-byte, replace chosen entries, keep alignment)
# =============================================================================

SIG_LFH = 0x04034B50
SIG_CDH = 0x02014B50
SIG_EOCD = 0x06054B50
PAD_TLV_ID = 0xD935          # the extra-field id zipalign uses for padding

LFH = "<IHHHHHIIIHH"          # 30 bytes
CDH = "<I6H3I5H2I"            # 46 bytes


def read_entries(raw):
    i = raw.rfind(b"PK\x05\x06")
    if i < 0:
        raise ValueError("no end-of-central-directory record")
    _sig, _d, _cd, _n, total, cd_size, cd_off, _cl = struct.unpack_from("<IHHHHIIH", raw, i)
    if total == 0xFFFF or cd_off == 0xFFFFFFFF:
        raise ValueError("zip64 archives are not supported")
    entries, p = [], cd_off
    for _ in range(total):
        f = struct.unpack_from(CDH, raw, p)
        (_s, vmade, vneed, flag, comp, mtime, mdate, crc, csz, usz, nl, el, cl, dstart, iattr, eattr, lho) = f
        name = raw[p + 46:p + 46 + nl]
        cd_extra = raw[p + 46 + nl:p + 46 + nl + el]
        comment = raw[p + 46 + nl + el:p + 46 + nl + el + cl]
        entries.append(dict(vmade=vmade, vneed=vneed, flag=flag, comp=comp, mtime=mtime, mdate=mdate, crc=crc,
                            csz=csz, usz=usz, dstart=dstart, iattr=iattr, eattr=eattr, lho=lho,
                            name=name, cd_extra=cd_extra, comment=comment))
        p += 46 + nl + el + cl
    return entries


def _strip_padding(extra):
    """Drop zipalign padding (0xD935 TLVs and any trailing non-TLV zero bytes); keep other TLVs."""
    keep, p = b"", 0
    while p + 4 <= len(extra):
        tid, tl = struct.unpack_from("<HH", extra, p)
        if p + 4 + tl > len(extra):
            break
        if tid != PAD_TLV_ID:
            keep += extra[p:p + 4 + tl]
        p += 4 + tl
    return keep


def is_v1_signature(name):
    return name == "META-INF/MANIFEST.MF" or re.fullmatch(r"META-INF/[^/]+\.(SF|RSA|DSA|EC)", name) is not None


def rewrite(raw, replace=None, drop=is_v1_signature):
    """raw: original APK bytes.  replace: {name: new_uncompressed_bytes}.  -> new APK bytes (unsigned)."""
    replace = dict(replace or {})
    entries = sorted(read_entries(raw), key=lambda e: e["lho"])
    out = bytearray()
    cd = bytearray()
    used = set()
    count = 0
    for e in entries:
        name = e["name"].decode("utf-8")
        if drop(name):
            continue
        lho = e["lho"]
        (sig, ver, flag, comp, mt, md, crc, csz, usz, nl, el) = struct.unpack_from(LFH, raw, lho)
        if sig != SIG_LFH:
            raise ValueError(f"bad local header for {name}")
        if flag & 0x8:
            raise ValueError(f"{name}: data descriptors not supported")
        lfh_name = raw[lho + 30:lho + 30 + nl]
        lfh_extra = raw[lho + 30 + nl:lho + 30 + nl + el]
        data = raw[lho + 30 + nl + el:lho + 30 + nl + el + csz]
        if name in replace:
            new = replace[name]
            used.add(name)
            cobj = zlib.compressobj(9, zlib.DEFLATED, -15)
            cdata = cobj.compress(new) + cobj.flush()
            if len(cdata) >= len(new):
                comp, cdata = 0, new
            else:
                comp = 8
            crc, csz, usz, data = zlib.crc32(new) & 0xFFFFFFFF, len(cdata), len(new), cdata
        extra = _strip_padding(lfh_extra)
        if comp == 0:
            align = 16384 if name.endswith(".so") else 4
            data_pos = len(out) + 30 + nl + len(extra)
            pad = (-data_pos) % align
            if 0 < pad < 4:
                pad += align                     # a TLV needs at least 4 bytes
            if pad:
                extra += struct.pack("<HH", PAD_TLV_ID, pad - 4) + b"\x00" * (pad - 4)
        new_lho = len(out)
        out += struct.pack(LFH, SIG_LFH, ver, flag, comp, mt, md, crc, csz, usz, nl, len(extra))
        out += lfh_name + extra + data
        cd += struct.pack(CDH, SIG_CDH, e["vmade"], e["vneed"], flag, comp, mt, md, crc, csz, usz, nl,
                          len(e["cd_extra"]), len(e["comment"]), e["dstart"], e["iattr"], e["eattr"], new_lho)
        cd += e["name"] + e["cd_extra"] + e["comment"]
        count += 1
    missing = set(replace) - used
    if missing:
        raise KeyError(f"entries to replace not found in APK: {sorted(missing)}")
    cd_off = len(out)
    out += cd
    out += struct.pack("<IHHHHIIH", SIG_EOCD, 0, 0, count, count, len(cd), cd_off, 0)
    return bytes(out)


def alignment_report(raw):
    """-> (bad_so_16k, bad_stored_4): lists of names whose stored data isn't aligned as zipalign would."""
    bad_so, bad4 = [], []
    for e in read_entries(raw):
        if e["comp"] != 0:
            continue
        lho = e["lho"]
        nl, el = struct.unpack_from("<HH", raw, lho + 26)
        data_off = lho + 30 + nl + el
        name = e["name"].decode("utf-8")
        if name.endswith(".so") and data_off % 16384:
            bad_so.append(name)
        if data_off % 4:
            bad4.append(name)
    return bad_so, bad4


# =============================================================================
# 5. Driver: find the files in the APK, validate, patch, sign, self-check
# =============================================================================
VARIANTS = {
    "iq": dict(string_id="ime_kurdish_iraq", language="ku-IQ", title="Kurdish (Iraq)",
               stock=dict(D="چ پ ق ڤ ف غ ع ه خ ح ج", C="ش س ی ب ل ا ت ن م ک گ", B="ئ ڕ ر ێ ڵ ە و ز ۆ د")),
    "ir": dict(string_id="ime_kurdish_iran", language="ku-IR", title="Kurdish (Iran)",
               stock=dict(D="ڤ ئ ێ ق ف غ ع ە خ ح ج", C="ش س ی ب ل ا ت ن م ک گ", B="ژ ه ۆ ز ڵ ر د پ و چ")),
}


class Refuse(Exception):
    pass


def res_xml_names(z, max_size):
    return [n for n in z.namelist() if n.startswith("res/") and n.endswith(".xml") and z.getinfo(n).file_size < max_size]


def find_ime(z, string_id):
    """-> (path, file root, <ime> element) of the language entry with this string_id."""
    tag = string_id.encode()
    hits = []
    for n in res_xml_names(z, 4000):
        d = z.read(n)
        if tag not in d:
            continue
        try:
            root = parse(d)[0]
        except ValueError:
            continue
        if root.children and root.children[0].name == "ime" and root.children[0].get("string_id") == string_id:
            hits.append((n, root, root.children[0]))
    if len(hits) != 1:
        raise Refuse(f"expected exactly one language entry '{string_id}', found {[h[0] for h in hits]}")
    return hits[0]


def referrers(z, rid):
    needle = struct.pack("<I", rid)
    return [n for n in res_xml_names(z, 300_000) if needle in z.read(n)]


def body_view(main_root):
    kb = main_root.find_all("keyboard")[0]
    v = kb.children[-1]
    if v.name != "view" or v.get("layout") is not None:
        raise Refuse("unexpected keyboard definition structure")
    return v


def mapping_includes(load, view):
    found = []
    for c in iter_elems(view):
        if c.name == "include" and any(g.name == "key_mapping" for g in load(c.get("href")).children):
            if c.get("href") not in found:
                found.append(c.get("href"))
    return found


def locate(z, res, variant):
    """-> the files that define the given Kurdish language entry (paths, parsed trees, ids)."""
    v = VARIANTS[variant]
    ime_path, ime_file, ime = find_ime(z, v["string_id"])
    if ime.get("language") != v["language"]:
        raise Refuse(f"{v['title']}: language entry has language {ime.get('language')!r}")

    def load(rid):
        return parse(z.read(res[rid][0]))[0]

    inc = ime.children[0]
    main_id = inc.get("main_def")
    main_root = load(main_id)
    view = body_view(main_root)
    sks = [c.get("href") for c in view.children if c.name == "softkeys"]
    mps = mapping_includes(load, view)
    if not sks or len(mps) != 1:
        raise Refuse(f"{v['title']}: unexpected keyboard definition structure")
    sk_id, mp_id = sks[0], mps[0]
    for what, rid, expect in (("key file", sk_id, [res[main_id][0]]), ("keyboard definition", main_id, [ime_path])):
        users = referrers(z, rid)
        if users != expect:
            raise Refuse(f"{v['title']}: the {what} is also used by {users}; refusing to touch other languages")
    return dict(variant=variant, title=v["title"], language=v["language"], ime_path=ime_path, ime_file=ime_file, ime=ime,
                stock_variant=inc.get("variant"), main_path=res[main_id][0], main_root=main_root, map_id=mp_id,
                map_root=load(mp_id), sk_path=res[sk_id][0], sk_root=load(sk_id), n_layouts=len(ime.children))


def locate_reference(z, res):
    """Gboard's own Latin-shaped layouts (Georgian QWERTY, English): source of the layout / key ids to reuse."""
    def load(rid):
        return parse(z.read(res[rid][0]))[0]

    _, _, gime = find_ime(z, "ime_georgian_qwerty")
    gmain = load(gime.children[0].get("main_def"))
    mps = mapping_includes(load, body_view(gmain))
    if len(mps) != 1:
        raise Refuse("reference layout (Georgian QWERTY) has an unexpected structure")
    views, dups = pc_phone_positions(load(mps[0]))
    _, _, eime = find_ime(z, "ime_english_united_states")
    lang_def = next(c.get("lang_def") for c in eime.children if c.name == "include" and c.get("lang_def"))
    ld = load(lang_def)
    e_sk = [c.get("href") for c in ld.find_all("keyboard")[0].find_all("view")[0].children if c.name == "softkeys"][0]
    labels = [rid for rid, vals in res.items() if vals == [PC_LABEL_TEXT]]
    if len(labels) != 1:
        raise Refuse(f"expected exactly one '{PC_LABEL_TEXT}' string resource, found {len(labels)}")
    return dict(layouts=pc_layout_views(gmain), numrow=pc_numberrow_include(gmain), views=views, dups=dups,
                letters=latin_letter_ids(load(e_sk)), label_id=labels[0])


def stock_rows(info):
    ids = stock_position_ids(info["map_root"])
    if len(ids) != 32:
        return None
    grid, idset = stock_grid(info["sk_root"], ids)
    if idset != set(ids) or any(grid[p] is None for p in POSITIONS):
        return None
    return {r: " ".join(grid[p] for p in POSITIONS if p[0] == r) for r in "DCB"}


def make_files(info, klc, ref):
    lower = [ref["letters"][c.lower()] for c in LATIN_ORDER]
    upper = [ref["letters"][c.upper()] for c in LATIN_ORDER]
    sk = add_softkeys(info["sk_root"], pc_softkey_lists(lower, upper, pc_specs(klc)))
    blocks = pc_mapping_blocks(lower, upper, ref["views"], ref["dups"])
    main = build_pc_main(info["main_root"], ref["layouts"], ref["numrow"], blocks, info["language"], info["map_id"])
    ime = add_pc_ime(info["ime_file"], ref["label_id"])
    # the original layout must come out exactly as it was once the <if language variant> branches are resolved
    if dump(project(main, info["language"], info["stock_variant"])) != dump(info["main_root"]):
        raise Refuse("internal error: the original layout would not be preserved")
    return {info["ime_path"]: build(ime, raw_ref_value=-1), info["main_path"]: build(main, raw_ref_value=-1),
            info["sk_path"]: build(sk, raw_ref_value=-1)}


# ----------------------------------------------------------------------------- reading the result back
def describe(z_new, res_new, z_old, info_old, label_text):
    """Re-open the NEW apk and report, for both layouts, what Gboard will load."""
    info = locate(z_new, res_new, info_old["variant"])
    inc = info["ime"].children
    variants = [(c.get("variant"), res_new[c.get("variant_label")][0]) for c in inc]
    lines = [f"  layouts offered: {variants}"]
    # 1) original layout
    orig = project(info["main_root"], info["language"], info["stock_variant"])
    same_main = dump(orig) == dump(info_old["main_root"])
    n_old = len(info_old["sk_root"].find_all("softkeys")[0].children)
    same_sk = [dump(a) for a in info["sk_root"].find_all("softkeys")[0].children[:n_old]] == \
              [dump(a) for a in info_old["sk_root"].find_all("softkeys")[0].children]
    same_map = z_new.read(res_new[info["map_id"]][0]) == z_old.read(res_new[info["map_id"]][0])
    lines.append(f"  original layout '{info['stock_variant']}': keyboard definition identical={same_main}, "
                 f"key definitions identical={same_sk}, key mapping file untouched={same_map}")
    if not (same_main and same_sk and same_map):
        raise Refuse("internal error: the original layout changed")
    # 2) PC layout
    pc = project(info["main_root"], info["language"], PC_VARIANT)
    body = body_view(pc)
    blocks = [c for c in body.children if c.name == "key_mapping"]
    defs = {e.get("id"): e for e in iter_elems(info["sk_root"]) if e.name == "softkey"}
    for b in blocks:
        for m in b.find_all("mapping"):
            if m.get("key_id") not in defs:
                raise Refuse("internal error: a mapped key has no definition")

    def active(spec, state):
        return any(all(p in state for p in alt.split("+")) for alt in spec.split(","))

    def mapping_for(state):
        cur = {}
        for b in blocks:
            if b.get("state") is None or active(b.get("state"), state):
                for m in b.find_all("mapping"):
                    cur[m.get("view_id")] = m.get("key_id")
        return cur

    order = []
    for m in blocks[0].find_all("mapping"):
        if m.get("view_id") not in order:
            order.append(m.get("view_id"))
    for label, state in (("normal", set()), ("after pressing Shift", {"SHIFT"})):
        cur = mapping_for(state)
        pos = []
        for v in order:
            if pos and cur[pos[-1]] == cur[v]:
                continue
            pos.append(v)
        if len(pos) != 26:
            raise Refuse(f"internal error: {len(pos)} key positions")
        lines.append(f"  PC layout, {label}:")
        for a, b in ((0, 10), (10, 19), (19, 26)):
            lines.append("    " + "  ".join(defs[cur[v]].get("press_label") or defs[cur[v]].get("press_data") for v in pos[a:b]))
    return "\n".join(lines)


# ----------------------------------------------------------------------------- signing
def find_apksigner():
    for name in ("apksigner", "apksigner.bat"):
        p = shutil.which(name)
        if p:
            return p
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if sdk:
        cands = sorted(glob.glob(os.path.join(sdk, "build-tools", "*", "apksigner*")), reverse=True)
        cands = [c for c in cands if c.endswith(("apksigner", "apksigner.bat"))]
        if cands:
            return cands[0]
    return None


def sign(apksigner, unsigned, out, ks, ks_pass, alias):
    base = [apksigner, "sign", "--ks", ks, "--ks-pass", f"pass:{ks_pass}", "--key-pass", f"pass:{ks_pass}",
            "--ks-key-alias", alias, "--v1-signing-enabled", "false", "--v2-signing-enabled", "true",
            "--v3-signing-enabled", "true", "--out", out, unsigned]
    subprocess.run(base, check=True)
    idsig = out + ".idsig"
    if os.path.exists(idsig):
        os.remove(idsig)
    subprocess.run([apksigner, "verify", "--verbose", out], check=True)


def make_keystore(path, password, alias):
    keytool = shutil.which("keytool")
    if not keytool:
        raise Refuse("keytool not found (install a JDK) - or pass --keystore for an existing keystore")
    subprocess.run([keytool, "-genkeypair", "-keystore", path, "-storetype", "PKCS12", "-storepass", password,
                    "-keypass", password, "-alias", alias, "-keyalg", "RSA", "-keysize", "4096", "-validity", "36500",
                    "-dname", "CN=PixelBoard Kurdish Windows layout (unofficial build)"], check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Add the Windows 'Central Kurdish' layout to PixelBoard as a second "
                                             "Kurdish layout ('PC'), next to the original one")
    ap.add_argument("apk", help="stock PixelBoard APK (tested with 1.4.1 = Gboard 18.8.3)")
    ap.add_argument("-o", "--output", help="output APK (default: <input>-KurdishWin.apk)")
    ap.add_argument("--also-iran", action="store_true",
                    help="also add the 'PC' layout to 'Kurdish (Iran)' (default: only 'Kurdish (Iraq)' = ku-Arab-IQ, "
                         "the locale Windows' Central Kurdish layout belongs to)")
    ap.add_argument("--klc", help="use this KLC file instead of the built-in Microsoft KBDKURD table")
    ap.add_argument("--keystore", help="signing keystore (default: create pixelboard-kurdish.keystore next to the output)")
    ap.add_argument("--ks-pass", default="changeit", help="keystore password (default: changeit)")
    ap.add_argument("--ks-alias", default="pbkurdish", help="key alias (default: pbkurdish)")
    ap.add_argument("--no-sign", action="store_true", help="write an unsigned APK only")
    ap.add_argument("--force", action="store_true", help="skip the 'stock layout looks as expected' safety check")
    a = ap.parse_args(argv)

    out_path = a.output or re.sub(r"\.apk$", "", a.apk) + "-KurdishWin.apk"
    klc = parse_klc(open(a.klc, encoding="utf-8").read() if a.klc else KLC_TEXT)

    raw = open(a.apk, "rb").read()
    z = zipfile.ZipFile(io.BytesIO(raw))
    res = file_resources(z.read("resources.arsc"))
    ref = locate_reference(z, res)

    replace, patched = {}, []
    todo = ["iq"] + (["ir"] if a.also_iran else [])
    for v in todo:
        info = locate(z, res, v)
        if any(c.get("variant") == PC_VARIANT for c in info["ime"].children):
            print(f"{info['title']}: already has the PC layout - nothing to do")
            continue
        got = stock_rows(info)
        if got != VARIANTS[v]["stock"] and not a.force:
            raise Refuse(f"{info['title']}: this APK does not contain the stock layout the script was written for "
                         f"(already patched by an older version of this script, or a different PixelBoard/Gboard version).\n"
                         f"  found    {got}\n  expected {VARIANTS[v]['stock']}\n"
                         f"Start from the original PixelBoard APK (or use --force).")
        files = make_files(info, klc, ref)
        replace.update(files)
        patched.append((v, info))
        print(f"{info['title']}: will rewrite {', '.join(sorted(files))}")
    if not replace:
        return 0

    new_apk = rewrite(raw, replace=replace)
    bad_so, bad4 = alignment_report(new_apk)
    if bad_so or bad4:
        raise Refuse(f"internal error: alignment broken ({bad_so[:3]}, {len(bad4)})")

    # ---- self-check: re-open the *new* APK and read the keyboards back the way the app will
    z2 = zipfile.ZipFile(io.BytesIO(new_apk))
    assert z2.testzip() is None
    res2 = file_resources(z2.read("resources.arsc"))
    print()
    for v, info in patched:
        print(f"{VARIANTS[v]['title']} after patching:\n{describe(z2, res2, z, info, PC_LABEL_TEXT)}\n")

    unsigned = out_path if a.no_sign else out_path + ".unsigned.tmp"
    open(unsigned, "wb").write(new_apk)
    if a.no_sign:
        print(f"wrote UNSIGNED {out_path}; sign it with:  apksigner sign --ks <keystore> --v1-signing-enabled false "
              f"--v2-signing-enabled true --v3-signing-enabled true {out_path}")
        return 0
    apksigner = find_apksigner()
    if not apksigner:
        os.replace(unsigned, out_path)
        raise Refuse(f"apksigner not found (Android SDK build-tools). Unsigned APK left at {out_path}; sign it with:\n"
                     f"  apksigner sign --ks <keystore> --v1-signing-enabled false --v2-signing-enabled true "
                     f"--v3-signing-enabled true {out_path}")
    ks = a.keystore or os.path.join(os.path.dirname(os.path.abspath(out_path)), "pixelboard-kurdish.keystore")
    if not os.path.exists(ks):
        print(f"creating signing key {ks}")
        make_keystore(ks, a.ks_pass, a.ks_alias)
    sign(apksigner, unsigned, out_path, ks, a.ks_pass, a.ks_alias)
    os.remove(unsigned)
    print(f"\nDone: {out_path}")
    print("Note: Android only installs this over an existing PixelBoard if it is signed with the same key as that install. "
          "A build signed with a different key (e.g. the official release) must be uninstalled first (settings are lost).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Refuse as e:
        print(f"\nSTOPPED: {e}", file=sys.stderr)
        sys.exit(2)
