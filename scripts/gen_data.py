#!/usr/bin/env python3
"""Generate compact static Blood lookup & inverted-index tables for Switchblade Unicode Search."""

from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

# High-value everyday developer, typography, macOS, math, Greek, and currency aliases.
CURATED_ALIASES: dict[int, list[str]] = {
    # Whitespace & invisible
    0x0009: ["tab"],
    0x0020: ["space", "sp"],
    0x00A0: ["nbsp", "nonbreaking", "space"],
    0x200B: ["zwsp", "zero", "invisible"],
    0x200C: ["zwnj"],
    0x200D: ["zwj"],
    0xFEFF: ["bom", "zwnbsp"],
    # Punctuation & typography
    0x0021: ["bang", "exclamation"],
    0x0023: ["hash", "octothorpe", "pound", "sharp"],
    0x0026: ["amp", "and"],
    0x002A: ["star", "mult", "times", "glob"],
    0x002D: ["minus", "dash", "hyphen"],
    0x002F: ["slash"],
    0x005C: ["backslash"],
    0x005E: ["caret", "ctrl", "control", "hat"],
    0x005F: ["underscore"],
    0x0060: ["backtick", "grave"],
    0x007C: ["pipe", "bar"],
    0x007E: ["tilde", "approx"],
    0x00A7: ["section", "sec"],
    0x00A9: ["copyright", "copy"],
    0x00AB: ["guillemet", "laquo", "chevron", "quote"],
    0x00AC: ["not", "neg", "lnot"],
    0x00AE: ["registered", "reg"],
    0x00B0: ["degree", "deg", "temp"],
    0x00B1: ["plusminus", "pm"],
    0x00B5: ["micro", "mu"],
    0x00B6: ["pilcrow", "paragraph", "para"],
    0x00B7: ["middot", "interpunct", "dot", "bullet"],
    0x00BB: ["guillemet", "raquo", "chevron", "quote"],
    0x00BF: ["inverted", "spanish", "question"],
    0x00D7: ["times", "multiply", "mult", "cross", "x"],
    0x00F7: ["divide", "div"],
    0x2013: ["endash", "en", "dash", "ndash"],
    0x2014: ["emdash", "em", "dash", "mdash"],
    0x2018: ["quote", "curly", "lsquo", "single"],
    0x2019: ["quote", "curly", "rsquo", "apostrophe"],
    0x201C: ["quote", "curly", "ldquo", "double"],
    0x201D: ["quote", "curly", "rdquo", "double"],
    0x2020: ["dagger"],
    0x2021: ["ddagger", "double", "dagger"],
    0x2022: ["bullet", "dot", "bull"],
    0x2026: ["ellipsis", "dots", "hellip"],
    0x2030: ["permille", "permil"],
    0x2032: ["prime", "feet", "minutes"],
    0x2033: ["doubleprime", "dprime", "inches", "seconds"],
    0x2039: ["lsaquo", "chevron", "quote"],
    0x203A: ["rsaquo", "chevron", "quote"],
    0x203D: ["interrobang", "bang"],
    0x2122: ["trademark", "tm", "trade"],
    # Currency
    0x0024: ["dollar", "usd", "money", "currency"],
    0x00A2: ["cent", "currency"],
    0x00A3: ["pound", "gbp", "sterling", "currency"],
    0x00A5: ["yen", "jpy", "yuan", "cny", "currency"],
    0x20AC: ["euro", "eur", "currency"],
    0x20B9: ["rupee", "inr", "currency"],
    0x20BD: ["ruble", "rub", "currency"],
    0x20A9: ["won", "krw", "currency"],
    0x20BA: ["lira", "try", "currency"],
    0x20B4: ["hryvnia", "uah", "currency"],
    0x20AA: ["shekel", "ils", "currency"],
    0x20AB: ["dong", "vnd", "currency"],
    0x20B1: ["peso", "php", "currency"],
    0x0E3F: ["baht", "thb", "currency"],
    0x20BF: ["bitcoin", "btc", "crypto", "currency"],
    # Greek (crucial: Unicode spells lambda as LAMDA!)
    0x039B: ["lambda", "capital"],
    0x03BB: ["lambda", "fn", "func"],
    0x0394: ["delta", "diff", "change"],
    0x03B4: ["delta"],
    0x03A0: ["pi", "prod"],
    0x03C0: ["pi"],
    0x03A3: ["sigma", "sum"],
    0x03C3: ["sigma"],
    0x03A9: ["omega", "ohm"],
    0x03C9: ["omega"],
    0x03B1: ["alpha"],
    0x03B2: ["beta"],
    0x03B3: ["gamma"],
    0x03B5: ["epsilon", "eps"],
    0x03B8: ["theta"],
    0x03BC: ["mu", "micro"],
    0x03C6: ["phi"],
    0x03C4: ["tau"],
    0x03C8: ["psi"],
    # Arrows
    0x2190: ["left", "arrow", "larr", "back"],
    0x2191: ["up", "arrow", "uarr"],
    0x2192: ["right", "arrow", "rarr", "next", "to"],
    0x2193: ["down", "arrow", "darr"],
    0x2194: ["leftrightarrow", "harr", "both", "bi"],
    0x2195: ["updownarrow", "varr"],
    0x2196: ["nwarrow", "upleft"],
    0x2197: ["nearrow", "upright", "external"],
    0x2198: ["searrow", "downright"],
    0x2199: ["swarrow", "downleft"],
    0x21A9: ["hookleftarrow", "return", "undo"],
    0x21AA: ["hookrightarrow", "redo"],
    0x21B5: ["enter", "return", "crarr", "newline"],
    0x21BA: ["undo", "ccw", "counterclockwise", "refresh"],
    0x21BB: ["redo", "cw", "clockwise", "refresh", "reload"],
    0x21D0: ["impliedby", "lArr", "double"],
    0x21D2: ["implies", "rArr", "fat", "double"],
    0x21D4: ["iff", "hArr", "equiv", "double"],
    0x21A6: ["mapsto", "maps"],
    0x21E4: ["backtab", "shift", "tab"],
    0x21E5: ["tab", "indent"],
    0x21E7: ["shift", "mac", "key", "modifier"],
    0x21EA: ["capslock", "caps", "mac", "key"],
    # macOS / keyboard / technical symbols
    0x2303: ["ctrl", "control", "mac", "key", "modifier"],
    0x2318: ["cmd", "command", "meta", "super", "mac", "apple", "key", "clover"],
    0x2325: ["opt", "option", "alt", "mac", "key", "modifier"],
    0x2326: ["forward", "delete", "del", "mac", "key"],
    0x232B: ["backspace", "delete", "del", "mac", "key"],
    0x238B: ["esc", "escape", "mac", "key"],
    0x23CE: ["enter", "return", "newline", "mac", "key"],
    0x23CF: ["eject", "mac", "key"],
    0x2423: ["space", "open", "box", "visiblespace"],
    0xF8FF: ["apple", "logo", "mac"],
    # Math & logic
    0x2200: ["forall", "all", "universal"],
    0x2202: ["partial", "deriv", "del"],
    0x2203: ["exists", "exist"],
    0x2204: ["nexists"],
    0x2205: ["emptyset", "empty", "null", "void"],
    0x2207: ["nabla", "del", "grad", "gradient"],
    0x2208: ["in", "elem", "element", "member"],
    0x2209: ["notin", "notmember"],
    0x220F: ["prod", "product"],
    0x2211: ["sum", "sigma", "summation"],
    0x2212: ["minus", "subtract", "sub"],
    0x2217: ["ast", "star", "conv"],
    0x2218: ["circ", "compose", "ring"],
    0x2219: ["cdot", "bullet", "dot"],
    0x221A: ["sqrt", "root", "radical"],
    0x221D: ["propto", "proportional"],
    0x221E: ["infinity", "inf", "infty", "forever"],
    0x2220: ["angle"],
    0x2225: ["parallel", "norm"],
    0x2227: ["and", "land", "wedge"],
    0x2228: ["or", "lor", "vee"],
    0x2229: ["cap", "intersect", "intersection"],
    0x222A: ["cup", "union"],
    0x222B: ["int", "integral"],
    0x2234: ["therefore"],
    0x2235: ["because", "since"],
    0x223C: ["sim", "tilde"],
    0x2243: ["simeq"],
    0x2245: ["cong", "congruent"],
    0x2248: ["approx", "almost", "nearly", "about"],
    0x2254: ["coloneq", "assign"],
    0x2260: ["neq", "ne", "notequal"],
    0x2261: ["equiv", "identical", "congruent", "hamburger"],
    0x2264: ["leq", "le", "lte"],
    0x2265: ["geq", "ge", "gte"],
    0x226A: ["ll", "muchless"],
    0x226B: ["gg", "muchgreater"],
    0x2282: ["subset", "sub"],
    0x2283: ["supset", "sup"],
    0x2286: ["subseteq", "sube"],
    0x2287: ["supseteq", "supe"],
    0x2295: ["oplus", "xor"],
    0x2297: ["otimes", "tensor"],
    0x22A2: ["vdash", "proves", "turnstile"],
    0x22A4: ["top", "true"],
    0x22A5: ["bot", "bottom", "perp", "false"],
    0x22C5: ["cdot", "dot", "mult"],
    0x22EE: ["vdots"],
    0x22EF: ["cdots"],
    # Checkmarks, stars, UI & misc symbols
    0x2605: ["star", "filled", "fav", "favorite"],
    0x2606: ["star", "outline", "empty", "favorite"],
    0x2610: ["checkbox", "unchecked", "todo", "box"],
    0x2611: ["checkbox", "checked", "done", "tick"],
    0x2612: ["checkbox", "crossed", "x"],
    0x2660: ["spade", "card", "suit"],
    0x2663: ["club", "card", "suit"],
    0x2665: ["heart", "love", "card", "suit"],
    0x2666: ["diamond", "card", "suit"],
    0x26A0: ["warn", "warning", "alert", "caution"],
    0x26A1: ["bolt", "lightning", "zap", "fast"],
    0x2713: ["check", "checkmark", "tick", "ok", "yes", "done"],
    0x2714: ["check", "checkmark", "tick", "heavy", "ok", "done"],
    0x2715: ["cross", "multiply", "close", "x"],
    0x2716: ["cross", "multiply", "heavy", "x"],
    0x2717: ["cross", "xmark", "no", "fail", "wrong", "x"],
    0x2718: ["cross", "xmark", "heavy", "no", "fail"],
    0x2728: ["sparkles", "magic", "ai", "stars"],
    0x2764: ["heart", "love"],
    0x279C: ["arrow", "right", "heavy"],
    0x27A1: ["arrow", "right", "black"],
    0x25B2: ["triangle", "up", "play"],
    0x25B6: ["triangle", "right", "play"],
    0x25BC: ["triangle", "down", "dropdown"],
    0x25C0: ["triangle", "left"],
    0x25CF: ["circle", "dot", "filled", "bullet"],
    0x25CB: ["circle", "outline", "ring"],
    0x25A0: ["square", "filled", "stop"],
    0x25A1: ["square", "outline", "box"],
    0x25C6: ["diamond", "filled", "lozenge"],
    0x25C7: ["diamond", "outline"],
    0x2500: ["hline", "line", "box", "horizontal"],
    0x2502: ["vline", "line", "box", "vertical"],
    0x250C: ["corner", "topleft", "box"],
    0x2510: ["corner", "topright", "box"],
    0x2514: ["corner", "bottomleft", "box"],
    0x2518: ["corner", "bottomright", "box"],
    0x251C: ["tee", "branch", "tree", "box"],
}

# Curated showcase shown on empty query (ordered intentionally) AND given popular tie-break priority.
POPULAR_SHOWCASE: list[int] = [
    0x2192, 0x2190, 0x2191, 0x2193, 0x2194, 0x21D2, 0x21D4, 0x21A6,
    0x2318, 0x2325, 0x21E7, 0x2303, 0x232B, 0x23CE, 0x21E5, 0x238B,
    0x2014, 0x2013, 0x2026, 0x2022, 0x00B7, 0x201C, 0x201D, 0x2019,
    0x00A9, 0x00AE, 0x2122, 0x00B0, 0x00A7, 0x00B6, 0x2020, 0x2021,
    0x2260, 0x2264, 0x2265, 0x2248, 0x2261, 0x221E, 0x00B1, 0x00D7,
    0x00F7, 0x221A, 0x2211, 0x222B, 0x2202, 0x2207, 0x2200, 0x2203,
    0x2208, 0x2282, 0x222A, 0x2229, 0x2205, 0x00AC, 0x2227, 0x2228,
    0x2713, 0x2714, 0x2717, 0x2715, 0x2605, 0x2606, 0x2665, 0x26A0,
    0x20AC, 0x00A3, 0x00A5, 0x20BF, 0x00A2, 0x20B9,
    0x03BB, 0x03C0, 0x0394, 0x03B1, 0x03B2, 0x03B3, 0x03B8, 0x03BC,
    0x03C3, 0x03A3, 0x03A9, 0x03C9, 0x03C6,
    0x25CF, 0x25CB, 0x25B6, 0x25C6, 0x2610, 0x2611, 0x21B5, 0x21BB,
]
POPULAR_SET = set(POPULAR_SHOWCASE) | set(CURATED_ALIASES.keys())

# Invisible / stripped scalars that need a safe visible badge in Switchblade UI text.
INVISIBLE_CPS = (
    set(range(0x0000, 0x0021))
    | set(range(0x007F, 0x00A1))
    | {
        0x00AD, 0x034F, 0x061C, 0x115F, 0x1160, 0x1680, 0x17B4, 0x17B5,
        0x180E, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006,
        0x2007, 0x2008, 0x2009, 0x200A, 0x200B, 0x200C, 0x200D, 0x200E,
        0x200F, 0x2028, 0x2029, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
        0x202F, 0x205F, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0x2066,
        0x2067, 0x2068, 0x2069, 0x206A, 0x206B, 0x206C, 0x206D, 0x206E,
        0x206F, 0x3000, 0x2800, 0x3164, 0xFEFF, 0xFFA0,
    }
)


def ascii_mask32(s: str) -> int:
    m = 0
    for ch in s:
        o = ord(ch)
        if 97 <= o <= 122:
            m |= 1 << (o - 97)
        elif 48 <= o <= 57:
            m |= 1 << (26 + ((o - 48) % 6))
    return m


def block_category(name: str) -> int:
    low = name.lower()
    if "arrow" in low:
        return 1  # arrow.right / blue
    if "math" in low:
        return 2  # equal / purple
    if "currency" in low:
        return 3  # number / green
    if "punctuation" in low:
        return 4  # text.quote / amber
    if "technical" in low or "control" in low or "optical" in low:
        return 5  # command / teal
    if "box drawing" in low or "block element" in low or "geometric" in low or "braille" in low or "legacy computing" in low:
        return 6  # square.grid.2x2 / accent
    if "number" in low or "superscript" in low or "enclosed" in low or "counting" in low:
        return 7  # number.square / teal
    if "emoticon" in low or "pictograph" in low or "transport" in low:
        return 8  # face.smiling / amber
    if "symbol" in low or "dingbat" in low or "ornament" in low or "music" in low or "chess" in low or "card" in low or "domino" in low or "mahjong" in low or "alchem" in low:
        return 9  # star / amber
    return 0  # textformat / accent (Latin, Greek, Cyrillic, scripts, letters)


def blood_escape_str(s: str) -> str:
    # Input is pure ASCII printable + '|'; escape backslash and double quote and '$' (Blood interpolation!)
    out = []
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "$":
            out.append("\\$")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        else:
            out.append(ch)
    return "".join(out)


def fmt_int_array(values: list[int], per_line: int, hex_width: int = 0) -> str:
    lines = []
    for i in range(0, len(values), per_line):
        chunk = values[i : i + per_line]
        if hex_width > 0:
            row = ", ".join(f"0x{v:0{hex_width}x}" for v in chunk)
        else:
            row = ", ".join(str(v) for v in chunk)
        lines.append("    " + row + ",")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Generate static Blood lookup and inverted-index tables (data.blood) from Unicode JSON datasets."
    )
    ap.add_argument(
        "--assets-dir",
        type=Path,
        required=True,
        help="Directory containing dataset.json, full-dataset.json, and html.json",
    )
    ap.add_argument("--out", type=Path, required=True, help="Output .blood file path")
    args = ap.parse_args()

    with open(args.assets_dir / "dataset.json") as f:
        ds_min = json.load(f)
    with open(args.assets_dir / "full-dataset.json") as f:
        ds_full = json.load(f)
    with open(args.assets_dir / "html.json") as f:
        ds_html = json.load(f)

    min_codes = {c["c"] for c in ds_min["characters"]}
    blocks = sorted(ds_full["blocks"], key=lambda b: b["startCode"])
    block_starts = [b["startCode"] for b in blocks]
    chars = sorted(ds_full["characters"], key=lambda c: c["c"])

    cp_to_idx: dict[int, int] = {c["c"]: i for i, c in enumerate(chars)}
    versions = sorted({c.get("u", "") or "1.1" for c in chars})
    ver_to_idx = {v: i for i, v in enumerate(versions)}

    # Build HTML entities maps.
    # For each codepoint, keep the shortest (cleanest) entity name as primary display entity.
    html_all: list[tuple[str, str, int]] = []  # (lower_name, orig_name, char_idx)
    html_best_by_cp: dict[int, str] = {}
    seen_entity_pair: set[tuple[str, int]] = set()
    for ent in ds_html["html_entities"]:
        cp = ent["code"]
        if cp not in cp_to_idx:
            continue
        raw = ent["value"]
        if raw.startswith("&") and raw.endswith(";"):
            ename = raw[1:-1]
        else:
            ename = raw
        if not ename or not ename.isascii():
            continue
        cidx = cp_to_idx[cp]
        key = (ename.lower(), cidx)
        if key not in seen_entity_pair:
            seen_entity_pair.add(key)
            html_all.append((ename.lower(), ename, cidx))
        prev = html_best_by_cp.get(cp)
        # Prefer shortest, then lowercase over capitalized (e.g. rarr over Rarr if same cp)
        if prev is None or (len(ename), ename != ename.lower(), ename) < (len(prev), prev != prev.lower(), prev):
            html_best_by_cp[cp] = ename

    # Pack HTML_BLOB & deduplicate strings across HTML_BY_CP and HTML_BY_NAME.
    html_blob_parts: list[str] = []
    html_str_pos: dict[str, tuple[int, int]] = {}
    html_cursor = 0

    def intern_html(s: str) -> tuple[int, int]:
        nonlocal html_cursor
        if s in html_str_pos:
            return html_str_pos[s]
        off = html_cursor
        ln = len(s)
        html_blob_parts.append(s)
        html_cursor += ln
        html_str_pos[s] = (off, ln)
        return (off, ln)

    html_by_cp_vals: list[int] = []
    for cp in sorted(html_best_by_cp.keys()):
        ename = html_best_by_cp[cp]
        off, ln = intern_html(ename)
        assert off < (1 << 20) and ln < (1 << 12)
        html_by_cp_vals.append((cp << 32) | (off << 12) | ln)

    html_all.sort(key=lambda t: (t[0], t[2]))
    html_by_name_vals: list[int] = []
    for _low, orig, cidx in html_all:
        off, ln = intern_html(orig)
        assert cidx < (1 << 20) and off < (1 << 20) and ln < (1 << 12)
        html_by_name_vals.append((cidx << 32) | (off << 12) | ln)
    html_blob = "".join(html_blob_parts)

    # Build character tables + TEXT_BLOB + inverted index.
    text_parts: list[str] = []
    text_cursor = 0
    char_meta: list[int] = []
    char_aux: list[int] = []
    char_mask: list[int] = []
    common_indices: list[int] = []

    # Block contiguous ranges [start, count]
    block_first = [0xFFFF] * len(blocks)
    block_count = [0] * len(blocks)

    # Word postings: word -> list of (priority_tuple, char_idx)
    word_postings_raw: dict[str, dict[int, int]] = defaultdict(dict)
    word_has_common: set[str] = set()

    token_re = re.compile(r"[a-z0-9]+")

    for i, c in enumerate(chars):
        cp = c["c"]
        name_low = c["n"].lower().strip()
        old_low = (c.get("o") or "").lower().strip()
        aliases: list[str] = []
        seen_a: set[str] = set()
        for a in list(c.get("a") or []) + CURATED_ALIASES.get(cp, []):
            al = a.lower().strip()
            if al and al not in seen_a and al != name_low and al != old_low:
                seen_a.add(al)
                aliases.append(al)

        # Build extra string: `<old>` or `|<a1>|<a2>` or `<old>|<a1>|<a2>`
        if aliases:
            extra_str = old_low + "|" + "|".join(aliases)
        else:
            extra_str = old_low

        assert name_low.isascii() and extra_str.isascii()
        assert len(name_low) <= 255 and len(extra_str) <= 255, (cp, len(name_low), len(extra_str))

        text_off = text_cursor
        text_parts.append(name_low)
        if extra_str:
            text_parts.append(extra_str)
        text_cursor += len(name_low) + len(extra_str)
        assert text_cursor < (1 << 22), f"TEXT_BLOB exceeded 4 MiB: {text_cursor}"

        is_common = 1 if cp in min_codes else 0
        is_popular = 1 if cp in POPULAR_SET else 0
        has_html = 1 if cp in html_best_by_cp else 0
        is_invisible = 1 if cp in INVISIBLE_CPS else 0

        if is_common:
            common_indices.append(i)

        # Find block index
        bi = bisect.bisect_right(block_starts, cp) - 1
        if bi < 0 or cp > blocks[bi]["endCode"]:
            bi = 0
        if block_count[bi] == 0:
            block_first[bi] = i
        block_count[bi] += 1

        ver_idx = ver_to_idx[c.get("u", "") or "1.1"]
        m_cp = c.get("m")
        mirror_plus1 = (cp_to_idx[m_cp] + 1) if (m_cp is not None and m_cp in cp_to_idx) else 0

        meta = (
            (cp & 0x1FFFFF)
            | ((text_off & 0x3FFFFF) << 21)
            | ((len(name_low) & 0xFF) << 43)
            | ((len(extra_str) & 0xFF) << 51)
            | (is_common << 59)
            | (is_popular << 60)
            | (has_html << 61)
            | (is_invisible << 62)
        )
        aux = (mirror_plus1 & 0x1FFFF) | ((bi & 0x1FF) << 17) | ((ver_idx & 0x3F) << 26)

        char_meta.append(meta)
        char_aux.append(aux)
        char_mask.append(ascii_mask32(name_low + " " + extra_str))

        # Index tokens from official name, old name, and aliases.
        name_toks = set(token_re.findall(name_low))
        alias_toks = set(token_re.findall(extra_str))
        all_toks = name_toks | alias_toks
        for tok in all_toks:
            # Rank key inside posting list (smaller = earlier in posting list!):
            # 0: popular, 1: common, 2: exact single-word alias/name, 3: name_len, 4: has_html, 5: char_idx
            exact_hit = 0 if (tok == name_low or tok in seen_a) else 1
            in_name = 0 if tok in name_toks else 1
            rank = (
                (0 if is_popular else 1),
                (0 if is_common else 1),
                exact_hit,
                in_name,
                len(name_low),
                (0 if has_html else 1),
                i,
            )
            word_postings_raw[tok][i] = rank
            if is_common:
                word_has_common.add(tok)

    # Sort COMMON_INDICES so popular, HTML-named, concise everyday symbols come first.
    common_indices.sort(
        key=lambda idx: (
            0 if ((char_meta[idx] >> 60) & 1) else 1,
            0 if ((char_meta[idx] >> 61) & 1) else 1,
            (char_meta[idx] >> 43) & 0xFF,
            idx,
        )
    )
    text_blob = "".join(text_parts)

    # Build sorted vocabulary + postings arrays.
    sorted_words = sorted(word_postings_raw.keys())
    word_blob_parts: list[str] = []
    word_off: list[int] = [0]
    word_mask: list[int] = []
    word_flags: list[int] = []
    post_off: list[int] = [0]
    postings: list[int] = []

    w_cursor = 0
    for w in sorted_words:
        word_blob_parts.append(w)
        w_cursor += len(w)
        word_off.append(w_cursor)
        word_mask.append(ascii_mask32(w))
        wlen = min(len(w), 127)
        wflag = wlen | (0x80 if w in word_has_common else 0)
        word_flags.append(wflag)

        plist = sorted(word_postings_raw[w].items(), key=lambda kv: kv[1])
        for cidx, _rank in plist:
            postings.append(cidx)
        post_off.append(len(postings))

    word_blob = "".join(word_blob_parts)
    common_word_indices = [wi for wi, w in enumerate(sorted_words) if w in word_has_common]

    # Blocks table
    block_blob_parts: list[str] = []
    block_off: list[int] = [0]
    block_cat: list[int] = []
    block_range: list[int] = []
    b_cursor = 0
    for bi, b in enumerate(blocks):
        bname = b["blockName"]
        assert bname.isascii()
        block_blob_parts.append(bname)
        b_cursor += len(bname)
        block_off.append(b_cursor)
        block_cat.append(block_category(bname))
        start_i = block_first[bi] if block_count[bi] > 0 else 0
        cnt_i = block_count[bi]
        assert start_i < (1 << 16) and cnt_i < (1 << 16)
        block_range.append((start_i << 16) | cnt_i)
    block_blob = "".join(block_blob_parts)

    # Versions table
    ver_blob_parts: list[str] = []
    ver_off: list[int] = [0]
    v_cursor = 0
    for v in versions:
        ver_blob_parts.append(v)
        v_cursor += len(v)
        ver_off.append(v_cursor)
    ver_blob = "".join(ver_blob_parts)

    # Popular showcase indices (validated)
    popular_indices = [cp_to_idx[cp] for cp in POPULAR_SHOWCASE if cp in cp_to_idx]

    # Emit Blood source file.
    out_text = f'''/// Auto-generated compact Unicode 17.0 static tables and inverted search index.
/// Generated by scripts/gen_data.py — zero startup parsing, zero heap allocations.
namespace unicode_symbols

pub const CHAR_COUNT: u64 = {len(chars)}
pub const COMMON_COUNT: u64 = {len(common_indices)}
pub const POPULAR_COUNT: u64 = {len(popular_indices)}
pub const WORD_COUNT: u64 = {len(sorted_words)}
pub const COMMON_WORD_COUNT: u64 = {len(common_word_indices)}
pub const POST_COUNT: u64 = {len(postings)}
pub const BLOCK_COUNT: u64 = {len(blocks)}
pub const VER_COUNT: u64 = {len(versions)}
pub const HTML_CP_COUNT: u64 = {len(html_by_cp_vals)}
pub const HTML_NAME_COUNT: u64 = {len(html_by_name_vals)}

/// Packed per-character metadata sorted strictly by Unicode code point ascending:
/// bits 0..20: codepoint | 21..42: text_off | 43..50: name_len | 51..58: extra_len
/// bit 59: is_common | bit 60: is_popular | bit 61: has_html | bit 62: is_invisible
pub const CHAR_META: [u64; {len(chars)}] = [
{fmt_int_array(char_meta, 6, 16)}
]

/// Packed auxiliary metadata:
/// bits 0..16: mirror_idx + 1 (0 = none) | 17..25: block_idx | 26..31: version_idx
pub const CHAR_AUX: [u32; {len(chars)}] = [
{fmt_int_array(char_aux, 10, 8)}
]

/// 32-bit lowercase ASCII presence bitmask per character (a-z in 0..25, digits folded in 26..31).
pub const CHAR_MASK: [u32; {len(chars)}] = [
{fmt_int_array(char_mask, 10, 8)}
]

/// Indices into `CHAR_META` belonging to the 5,811-character Common Unicode subset.
pub const COMMON_INDICES: [u16; {len(common_indices)}] = [
{fmt_int_array(common_indices, 16)}
]

/// Curated everyday symbols shown on empty query.
pub const POPULAR_INDICES: [u16; {len(popular_indices)}] = [
{fmt_int_array(popular_indices, 16)}
]

/// Contiguous lowercase ASCII names, old Unicode 1.0 names, and `|`-separated aliases.
pub const TEXT_BLOB: str = "{blood_escape_str(text_blob)}"

/// Lexicographically sorted unique lowercase search tokens.
pub const WORD_BLOB: str = "{blood_escape_str(word_blob)}"

/// Byte offsets into `WORD_BLOB` for each token `w` (`WORD_OFF[w]..WORD_OFF[w + 1]`).
pub const WORD_OFF: [u32; {len(word_off)}] = [
{fmt_int_array(word_off, 14)}
]

/// 32-bit character presence mask for each vocabulary word.
pub const WORD_MASK: [u32; {len(word_mask)}] = [
{fmt_int_array(word_mask, 10, 8)}
]

/// Bit 7: has_common_posting; bits 0..6: clamped word length.
pub const WORD_FLAGS: [u8; {len(word_flags)}] = [
{fmt_int_array(word_flags, 20)}
]

/// Indices of vocabulary words that appear in the Common Unicode subset (fast tier-1 fuzzy scan).
pub const COMMON_WORD_INDICES: [u16; {len(common_word_indices)}] = [
{fmt_int_array(common_word_indices, 16)}
]

/// Posting slice offsets into `POSTINGS` (`POST_OFF[w]..POST_OFF[w + 1]`).
pub const POST_OFF: [u32; {len(post_off)}] = [
{fmt_int_array(post_off, 14)}
]

/// Pre-ranked `char_idx` postings (popular -> common -> concise -> has_html -> codepoint).
pub const POSTINGS: [u16; {len(postings)}] = [
{fmt_int_array(postings, 16)}
]

/// Unicode block names blob, offsets, UI icon category, and contiguous `(start_idx << 16) | count`.
pub const BLOCK_BLOB: str = "{blood_escape_str(block_blob)}"

pub const BLOCK_OFF: [u32; {len(block_off)}] = [
{fmt_int_array(block_off, 14)}
]

pub const BLOCK_CAT: [u8; {len(block_cat)}] = [
{fmt_int_array(block_cat, 24)}
]

pub const BLOCK_RANGE: [u32; {len(block_range)}] = [
{fmt_int_array(block_range, 10, 8)}
]

/// Unicode version strings blob and byte offsets.
pub const VER_BLOB: str = "{blood_escape_str(ver_blob)}"

pub const VER_OFF: [u16; {len(ver_off)}] = [
{fmt_int_array(ver_off, 16)}
]

/// HTML named entities (original case, without `&` and `;`).
pub const HTML_BLOB: str = "{blood_escape_str(html_blob)}"

/// Sorted by code point: `(cp << 32) | (off << 12) | len`.
pub const HTML_BY_CP: [u64; {len(html_by_cp_vals)}] = [
{fmt_int_array(html_by_cp_vals, 6, 16)}
]

/// Sorted by lowercase entity name: `(char_idx << 32) | (off << 12) | len`.
pub const HTML_BY_NAME: [u64; {len(html_by_name_vals)}] = [
{fmt_int_array(html_by_name_vals, 6, 16)}
]
'''

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(out_text, encoding="utf-8")

    # Summary stats
    est_rodata = (
        len(char_meta) * 8
        + len(char_aux) * 4
        + len(char_mask) * 4
        + len(common_indices) * 2
        + len(popular_indices) * 2
        + len(text_blob)
        + len(word_blob)
        + len(word_off) * 4
        + len(word_mask) * 4
        + len(word_flags)
        + len(post_off) * 4
        + len(postings) * 2
        + len(block_blob)
        + len(block_off) * 4
        + len(block_cat)
        + len(block_range) * 4
        + len(ver_blob)
        + len(ver_off) * 2
        + len(html_blob)
        + len(html_by_cp_vals) * 8
        + len(html_by_name_vals) * 8
    )
    print(f"Wrote {args.out} ({len(out_text):,} bytes source)")
    print(
        f"  chars={len(chars):,} common={len(common_indices):,} popular={len(popular_indices):,} "
        f"words={len(sorted_words):,} postings={len(postings):,} blocks={len(blocks)} "
        f"html_cp={len(html_by_cp_vals):,} html_name={len(html_by_name_vals):,}"
    )
    print(f"  text_blob={len(text_blob):,} B, word_blob={len(word_blob):,} B, est_rodata={est_rodata:,} B ({est_rodata / (1024*1024):.2f} MiB)")


if __name__ == "__main__":
    main()
