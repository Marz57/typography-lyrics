#!/usr/bin/env python3
"""
cine.py - lirik sinematik di dalam tampilan VS Code (7 bahasa, 7 tema).

Lirik diketik langsung di editor VS Code tiruan lengkap: title bar, activity bar,
Explorer, tab, breadcrumbs, nomor baris, git gutter, bracket pair colorizer,
GitLens, Error Lens, minimap, terminal, status bar.
Kamera sinematik selalu menyorot teks yang sedang diketik; kalau ada jeda
kamera zoom out sampai seluruh interface VS Code terlihat penuh tanpa celah.

  ./cine.py -T 1      # JavaScript  | Dark+          | kursor kedip, percikan api
  ./cine.py -T 2      # Rust        | One Dark Pro   | bara api naik
  ./cine.py -T 3      # Haskell     | Dracula        | ligatur lambda, riak cincin
  ./cine.py -T 4      # SQL         | Monokai        | scanline CRT + glitch
  ./cine.py -T 5      # Lisp        | Tokyo Night    | kurung pelangi
  ./cine.py -T 6      # Elixir      | SynthWave '84  | neon bloom, operator |>
  ./cine.py -T 7      # Assembly    | Gruvbox        | hujan byte hex

  -l lirik.txt   file lirik   (default: lirik.txt / lyrics.txt di folder skrip)
  -m musik.mp3   file musik   (default: audio pertama di folder skrip)
  -T / -typ      pilih bahasa + tema (1-7)
  -R / --ratio   landscape (16:9) atau portrait (9:16)

Format lirik.txt (LRC, timestamp per BARIS dan/atau per KATA):
  [00:12.50] aku masih mencintaimu                  <- baris mulai diketik di 12.50
  [00:16.00] <00:16.00>aku <00:16.40>masih <00:16.90>mencintaimu <00:17.80>
             ^ tiap kata punya waktu mulai ketik sendiri; stempel kosong di
               ujung (<00:17.80>) = waktu baris selesai (opsional)
  [00:20.00] = foo.bar(1)                            <- awalan "=" : kode apa adanya
  Baris tanpa timestamp ikut otomatis (3 detik setelah baris sebelumnya).

Butuh : pip install pygame   (atau pygame-ce)
Kontrol: SPASI pause | R ulang | F fullscreen | [ ] geser sinkron 0.1s | ESC keluar
"""
import argparse
import bisect
import math
import os
import random
import re
import sys

try:
    import pygame
except ImportError:
    sys.exit("pygame belum terpasang. Jalankan: pip install pygame  (atau pygame-ce)")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WINDOW_SIZE = (1280, 720)
PORTRAIT_SIZE = (540, 960)
FPS = 60
DH = 1080.0                      # tinggi kanvas desain; lebarnya mengikuti rasio jendela
AUDIO_EXT = (".mp3", ".ogg", ".wav", ".flac", ".m4a", ".opus")
FX = {"particles": True, "bloom": True, "bokeh": True, "streaks": True,
      "aberration": True, "shake": True, "glitch": True}

ASCII_OPS = str.maketrans({"λ": "\\", "→": "->", "←": "<-", "⇒": "=>", "≠": "/=", "≥": ">=", "≤": "<="})


def has_glyphs(font, chars):
    """True kalau SEMUA karakter benar-benar punya glyph (bukan kotak tofu / kosong)."""
    def shot(ch):
        try:
            return pygame.image.tostring(font.render(ch, False, (255, 255, 255)), "RGBA")
        except Exception:
            return None
    ref = shot("\uffff")                      # karakter tak-ada -> gambar tofu font ini
    for ch in chars:
        img = shot(ch)
        if img is None or img == ref:
            return False
    return True


def clamp(v, a, b):
    return max(a, min(b, v))


# ======================================================================
#  BAHASA: tokenizer + pewarnaan per sintaks
# ======================================================================
class Lang:
    def __init__(self, rules, colors, fixup=None):
        self.re = re.compile("|".join(f"(?P<{n}>{p})" for n, p in rules))
        self.colors = colors
        self.fixup = fixup

    def tokenize(self, text):
        kinds = [(m.group(0), m.lastgroup) for m in self.re.finditer(text)]
        if self.fixup:
            return self.fixup(kinds, self.colors)
        return [(t, self.colors.get(k, self.colors["id"])) for t, k in kinds]


# ---- 1. JavaScript ---------------------------------------------------
JS = Lang(
    [("comment", r"//.*"),
     ("str", r"\"[^\"]*\"?|'[^']*'?|`[^`]*`?"),
     ("kw", r"\b(?:const|let|var|await|async|new|return|function|yield|if|else|for|of|in|break|throw|try|catch)\b"),
     ("fn", r"[A-Za-z_$][\w$]*(?=\()"),
     ("obj", r"[A-Za-z_$][\w$]*(?=\.)"),
     ("num", r"\d+"), ("arrow", r"=>"),
     ("id", r"[A-Za-z_$][\w$]*"), ("ws", r"\s+"), ("punc", r".")],
    {"kw": (190, 130, 255), "fn": (255, 170, 80), "obj": (110, 170, 255),
     "str": (240, 120, 90), "num": (120, 220, 170), "arrow": (255, 200, 120),
     "id": (236, 236, 236), "punc": (175, 175, 185), "comment": (110, 115, 130)})

# ---- 2. Rust ---------------------------------------------------------
RUST = Lang(
    [("comment", r"//.*"),
     ("life", r"'[A-Za-z_]\w*(?!['\w])"),
     ("str", r"\"[^\"]*\"?"),
     ("macro", r"[A-Za-z_]\w*!"),
     ("kw", r"\b(?:fn|let|mut|match|impl|pub|struct|enum|use|as|where|move|loop|if|else|return|dyn|for|in|self|Some|None|Ok|Err)\b"),
     ("type", r"\b[A-Z]\w*"),
     ("fn", r"[A-Za-z_]\w*(?=[(<])"),
     ("num", r"\d+"), ("arrow", r"->|=>"), ("path", r"::"),
     ("id", r"[A-Za-z_]\w*"), ("ws", r"\s+"), ("punc", r".")],
    {"kw": (255, 120, 80), "type": (255, 200, 110), "life": (120, 220, 230),
     "macro": (255, 160, 60), "fn": (255, 215, 150), "str": (170, 210, 120),
     "num": (255, 160, 100), "arrow": (255, 130, 90), "path": (185, 160, 140),
     "id": (232, 222, 208), "punc": (170, 150, 135), "comment": (120, 105, 95)})

# ---- 3. Haskell (dengan ligatur) --------------------------------------
HASKELL = Lang(
    [("comment", r"--.*"),
     ("str", r"\"[^\"]*\"?"),
     ("kw", r"\b(?:let|in|where|do|case|of|if|then|else|data|type|module|import|newtype|instance|class)\b"),
     ("type", r"\b[A-Z]\w*"),
     ("op", r"λ|→|←|⇒|≠|≥|≤|<\$>|>>=|=<<|<\*>|\+\+|::|\$|\.|\|"),
     ("fn", r"[a-z_]\w*'*(?=\s*(?:::|=(?!=)))"),
     ("num", r"\d+"),
     ("id", r"[A-Za-z_]\w*'*"), ("ws", r"\s+"), ("punc", r".")],
    {"kw": (200, 140, 255), "type": (255, 150, 200), "op": (110, 235, 225),
     "fn": (225, 195, 255), "str": (255, 220, 140), "num": (150, 230, 200),
     "id": (238, 232, 245), "punc": (170, 160, 190), "comment": (120, 110, 140)})

# ---- 4. SQL ------------------------------------------------------------
SQL = Lang(
    [("comment", r"--.*"),
     ("str", r"'(?:[^']|'')*'?"),
     ("kw", r"(?i:\b(?:select|from|where|with|as|join|on|group|by|order|limit|having|union|insert|into|values|update|set|delete|and|or|not|in|case|when|then|else|end|over|partition|desc|asc|distinct|exists|returning|conflict|do|nothing)\b)"),
     ("fn", r"[A-Za-z_]\w*(?=\()"),
     ("num", r"\d+"),
     ("id", r"[A-Za-z_]\w*"), ("ws", r"\s+"), ("punc", r".")],
    {"kw": (160, 255, 160), "fn": (90, 235, 125), "str": (215, 255, 195),
     "num": (255, 255, 255), "id": (110, 205, 125), "punc": (70, 155, 88),
     "comment": (60, 110, 70)})

# ---- 5. Lisp (kurung pelangi) -----------------------------------------
RAINBOW = [(255, 110, 110), (255, 190, 90), (240, 230, 100),
           (120, 230, 140), (100, 200, 255), (190, 140, 255)]
LISP_KW = {"define", "lambda", "let", "let*", "letrec", "cond", "else", "if", "begin",
           "define-syntax", "syntax-rules", "quote", "and", "or", "do", "when",
           "unless", "set!"}


def lisp_fixup(kinds, colors):
    out, depth, prev = [], 0, None
    for text, kind in kinds:
        if kind == "paren":
            if text in "([":
                col = RAINBOW[depth % 6]
                depth += 1
                prev = "("
            else:
                depth = max(0, depth - 1)
                col = RAINBOW[depth % 6]
                prev = ")"
        elif kind == "sym":
            if text in LISP_KW:
                col = colors["kw"]
            elif prev == "(":
                col = colors["fn"]
            elif text.startswith("'"):
                col = colors["quote"]
            elif re.fullmatch(r"-?\d+(\.\d+)?", text):
                col = colors["num"]
            else:
                col = colors["id"]
            prev = "sym"
        else:
            col = colors.get(kind, colors["id"])
            if kind != "ws":
                prev = kind
        out.append((text, col))
    return out


LISP = Lang(
    [("comment", r";.*"), ("str", r"\"[^\"]*\"?"), ("paren", r"[()\[\]]"),
     ("ws", r"\s+"), ("sym", r"""[^\s()\[\]";]+""")],
    {"kw": (255, 140, 200), "fn": (120, 200, 255), "quote": (170, 240, 255),
     "str": (255, 215, 130), "num": (140, 235, 170), "id": (225, 235, 245),
     "comment": (110, 125, 145)},
    fixup=lisp_fixup)


# ======================================================================
#  WARNA: meniru tema editor asli tiap bahasa
#  JS = VS Code Dark+ | Rust = One Dark | Haskell = Dracula
#  SQL = Monokai      | Lisp = Tokyo Night + kurung pelangi
# ======================================================================
def make_pal(**c):
    c.setdefault("arrow", c["op"])
    c.setdefault("path", c["op"])
    for k in ("obj", "prop", "param", "type", "const", "life", "macro", "fn", "kw", "str", "num", "quote"):
        c.setdefault(k, c["id"])
    return c


JS_PAL = make_pal(kw=(197, 134, 192), fn=(220, 220, 170), obj=(156, 220, 254), prop=(130, 170, 255),
                  param=(255, 160, 100), type=(78, 201, 176), str=(206, 145, 120), num=(181, 206, 168),
                  op=(212, 212, 212), arrow=(86, 156, 214), punc=(255, 203, 107), id=(156, 220, 254),
                  comment=(106, 153, 85))
RUST_PAL = make_pal(kw=(198, 120, 221), type=(229, 192, 123), fn=(97, 175, 239), macro=(86, 182, 194),
                    life=(209, 154, 102), str=(152, 195, 121), num=(209, 154, 102), const=(209, 154, 102),
                    obj=(224, 108, 117), prop=(224, 108, 117), param=(224, 108, 117), op=(86, 182, 194),
                    arrow=(198, 120, 221), path=(171, 178, 191), punc=(171, 178, 191), id=(171, 178, 191),
                    comment=(92, 99, 112))
HASKELL_PAL = make_pal(kw=(255, 121, 198), type=(139, 233, 253), fn=(80, 250, 123), param=(255, 184, 108),
                       str=(241, 250, 140), num=(189, 147, 249), op=(255, 121, 198), arrow=(255, 121, 198),
                       punc=(248, 248, 242), id=(248, 248, 242), comment=(98, 114, 164))
SQL_PAL = make_pal(kw=(249, 38, 114), fn=(166, 226, 46), type=(102, 217, 239), str=(230, 219, 116),
                   num=(174, 129, 255), const=(174, 129, 255), op=(249, 38, 114), punc=(248, 248, 242),
                   id=(248, 248, 242), comment=(117, 113, 94))
LISP_PAL = make_pal(kw=(187, 154, 247), fn=(122, 162, 247), quote=(125, 207, 255), str=(158, 206, 106),
                    num=(255, 158, 100), op=(137, 221, 255), punc=(192, 202, 245), id=(192, 202, 245),
                    comment=(86, 95, 137))
for _lang, _pal in ((JS, JS_PAL), (RUST, RUST_PAL), (HASKELL, HASKELL_PAL), (SQL, SQL_PAL), (LISP, LISP_PAL)):
    _lang.colors = _pal          # dipakai juga untuk baris "=" (kode apa adanya)

JS_KW = set("const let var await async new return function yield if else for of in break throw try catch".split())
RUST_KW = set("fn let mut match impl pub struct enum use as where move loop if else return dyn for in self".split())
HASKELL_KW = set("let in where do case of if then else data type module import newtype instance class".split())
SQL_KW = set("select from where with as join on group by order limit having union insert into values update "
             "set delete and or not in case when then else end over partition desc asc distinct exists "
             "returning conflict do nothing".split())


# ======================================================================
#  GAYA SINTAKS: lirik-nya sendiri yang diubah jadi "bentuk kode"
#  Tidak ada kerangka/keyword kode asli yang ditempel. Yang berubah hanya:
#  huruf kapital, pemisah, simbol. Tiap token dapat peran (fungsi, properti,
#  tipe, operator, dst) -> warna sesuai peran seperti di editor asli.
#  Kata lirik yang kebetulan sama dengan keyword bahasanya ikut berwarna keyword.
# ======================================================================
def clean_words(raw):
    """Ambil kata-kata lirik; tanda baca dibuang supaya aman jadi identifier."""
    ws = [re.sub(r"[\W_]", "", w) for w in raw.split()]
    return [w for w in ws if w] or ["..."]


def cap(w):
    return w[:1].upper() + w[1:].lower()


def camel(ws):
    return ws[0].lower() + "".join(cap(w) for w in ws[1:])


def P(t):
    return (t, "punc")


def O(t):
    return (t, "op")


def S(t):
    return (t, "str")


def _tf(tf, k, x):
    if tf == "up":
        return x.upper()
    if tf == "all" or (tf == "first" and k == 0) or (tf == "rest" and k > 0):
        return cap(x)
    return x


def _chain(ws, W, sep, first, mid, last, tf=None):
    """kata1 <sep> kata2 <sep> kata3 ... ; peran: pertama / tengah / terakhir."""
    out, n = [], len(ws)
    for k, x in enumerate(ws):
        if k:
            out.append(sep)
        out.append(W(_tf(tf, k, x), last if k == n - 1 else first if k == 0 else mid))
    return out


def _c(sep, first, mid, last, tf=None, pre=(), post=()):
    return lambda w, W: list(pre) + _chain(w, W, sep, first, mid, last, tf) + list(post)


def _str(post, q='"'):
    return lambda w, W: [S(q + " ".join(w) + q)] + ([P(post)] if post else [])


# ---- JavaScript ------------------------------------------------------
def _js_dollar(w, W):
    out = []
    for k, x in enumerate(w):
        out += ([P(" ")] if k else []) + [O("$"), W(x, "obj")]
    return out + [P(";")]


def _js_call(w, W):
    k = max(1, len(w) // 2)
    return ([(camel(w[:k]), "fn"), P("(")]
            + _chain(w[k:], W, P(", "), "param", "param", "param") + [P(");")])


JS_S = [
    _c(O("."), "obj", "prop", "fn", post=[P("();")]),                  # aku.masih.mencintaimu();
    _c((" => ", "arrow"), "param", "param", "obj", post=[P(";")]),     # aku => masih => mencintaimu;
    _c(O("?."), "obj", "prop", "prop", post=[P(";")]),                 # aku?.masih?.mencintaimu;
    _c(P(", "), "prop", "prop", "prop", pre=[P("{ ")], post=[P(" }")]),  # { aku, masih, mencintaimu }
    _c(P(", "), "obj", "obj", "obj", pre=[P("["), O("...")], post=[P("]")]),  # [...aku, masih]
    _js_dollar,                                                        # $aku $masih $mencintaimu;
    _js_call,                                                          # akuMasih(mencintaimu);
    _str(";"),                                                         # "aku masih mencintaimu";
]


# ---- Rust --------------------------------------------------------------
def _rust_amp(w, W):
    out = []
    for k, x in enumerate(w):
        out += ([P(", ")] if k else []) + [O("&"), W(x, "obj")]
    return out + [P(";")]


def _rust_gen(w, W):
    items = ([("'" + w[1], "life")] if len(w) > 1 else []) + [W(cap(x), "type") for x in w[2:]]
    out = [W(cap(w[0]), "type"), P("<")]
    for k, it in enumerate(items):
        out += ([P(", ")] if k else []) + [it]
    return out + [P(">;")]


RUST_S = [
    _c(("::", "path"), "type", "obj", "fn", tf="first", post=[P("();")]),   # Aku::masih::mencintaimu();
    _rust_amp,                                                              # &aku, &masih, &mencintaimu;
    _c((" -> ", "arrow"), "obj", "type", "type", tf="rest", post=[P(";")]),  # aku -> Masih -> Mencintaimu;
    lambda w, W: ([(w[0] + "!", "macro"), P("(")]
                  + _chain(w[1:], W, P(", "), "obj", "obj", "obj") + [P(");")]),  # aku!(masih, mencintaimu);
    _rust_gen,                                                              # Aku<'masih, Mencintaimu>;
    lambda w, W: [("_".join(x.upper() for x in w), "const"), P(";")],       # AKU_MASIH_MENCINTAIMU;
    _str(";"),
]


# ---- Haskell (ligatur ditulis langsung: λ → ← ⇒ ≠) ----------------------
def _hs_lam(w, W):
    return ([("λ", "op"), W(w[0], "param"), (" → ", "arrow")]
            + _chain(w[1:] or w[:1], W, O(" ++ "), "id", "id", "id"))


def _hs_sig(w, W):
    return ([W(w[0], "fn"), O(" :: ")]
            + (_chain(w[1:], W, (" → ", "arrow"), "type", "type", "type", "all") or [P("()")]))


def _hs_bind(w, W):
    return ([W(w[0], "id"), (" ← ", "arrow")]
            + (_chain(w[1:], W, O(" ++ "), "id", "id", "id") or [P("()")]))


def _hs_dollar(w, W):
    return (_chain(w[:-1], W, O(" . "), "fn", "fn", "fn")
            + ([O(" $ ")] if len(w) > 1 else []) + [W(w[-1], "id")])


HASKELL_S = [
    _hs_lam,                                                     # λaku → masih ++ mencintaimu
    _hs_sig,                                                     # aku :: Masih → Mencintaimu
    _hs_bind,                                                    # aku ← masih ++ mencintaimu
    _hs_dollar,                                                  # aku . masih $ mencintaimu
    _c(O(" <$> "), "fn", "fn", "id"),
    _c(O(" >>= "), "fn", "fn", "id"),
    _c((" ⇒ ", "arrow"), "type", "type", "type", tf="all"),      # Aku ⇒ Masih ⇒ Mencintaimu
    _c(O(" ≠ "), "id", "id", "id"),
    _c(P(", "), "id", "id", "id", pre=[P("(")], post=[P(")")]),  # (aku, masih, mencintaimu)
    _str(""),
]


# ---- SQL (HURUF KAPITAL) -------------------------------------------------
def _sql_fn(w, W):
    return ([W(w[0].upper(), "fn"), P("(")]
            + _chain(w[1:], W, P(", "), "id", "id", "id", "up") + [P(");")])


SQL_S = [
    _c(P(", "), "id", "id", "id", "up", post=[P(";")]),          # AKU, MASIH, MENCINTAIMU;
    lambda w, W: [W("_".join(w).upper(), "id"), P(";")],         # AKU_MASIH_MENCINTAIMU;
    _sql_fn,                                                     # AKU(MASIH, MENCINTAIMU);
    _c(O(" || "), "id", "id", "id", "up", post=[P(";")]),
    _c(P(", "), "id", "id", "id", "up", pre=[P("(")], post=[P(")")]),
    _c(P("."), "type", "id", "id", "up", post=[P(";")]),         # AKU.MASIH.MENCINTAIMU;
    _c(O("::"), "id", "id", "type", "up", post=[P(";")]),
    _c(O(" * "), "id", "id", "id", "up", post=[P(";")]),
    _str(";", "'"),                                              # 'aku masih mencintaimu';
]


# ---- Lisp (string -> diwarnai tokenizer LISP: kurung pelangi per kedalaman) --
LISP_S = [
    lambda w, W: "(" + " ".join(w) + ")",
    lambda w, W: "(" + " (".join(w) + ")" * len(w),                      # (aku (masih (mencintaimu)))
    lambda w, W: "'(" + " ".join(w) + ")",
    lambda w, W: "(" + " ".join("(" + x + ")" for x in w) + ")",
    lambda w, W: "(" + "-".join(w) + ")",
    lambda w, W: "(" + w[0] + " . (" + " ".join(w[1:]) + "))",
    lambda w, W: "(" + w[0] + " [" + " ".join(w[1:]) + "])",
    lambda w, W: "'(" + " ".join('"' + x + '"' for x in w) + ")",
]


# Header lines typed before lyrics (language-appropriate imports / boilerplate)
HEADERS = {
    1: [  # JavaScript
        "import { createPlayer } from './player.js';",
        "import lyrics from './lirik.json';",
        "const audio = new Audio('./musik.mp3');",
        "",
        "// cinematic lyric renderer",
    ],
    2: [  # Rust
        "use std::fs;",
        "use std::io::{self, Write};",
        "use serde::{Deserialize, Serialize};",
        "",
        "// cinematic lyric engine",
    ],
    3: [  # Haskell
        "module Lirik where",
        "import Data.Text (Text)",
        "import Control.Monad (forM_)",
        "",
        "-- cinematic lyric renderer",
    ],
    4: [  # SQL
        "-- schema for cinematic lyrics",
        "CREATE TABLE IF NOT EXISTS lyrics (",
        "  id SERIAL PRIMARY KEY,",
        "  line TEXT NOT NULL,",
        "  ts INTERVAL",
        ");",
        "",
    ],
    5: [  # Lisp
        "(defpackage :lirik",
        "  (:use :cl)",
        "  (:export :play))",
        "",
        "(in-package :lirik)",
        "",
    ],
    6: [  # Elixir
        "defmodule Lirik do",
        "  @moduledoc \"Cinematic lyric player\"",
        "  use GenServer",
        "",
        "  # entry point",
    ],
    7: [  # Assembly
        "; NASM x86_64 - cinematic lyric boot",
        "section .data",
        "    msg db 'lirik', 0",
        "section .text",
        "    global _start",
        "",
    ],
}


def codify(th, i, raw):
    """Baris lirik -> daftar (teks, warna). Baris diawali "=" dipakai apa adanya.
    Beberapa style menghasilkan format Prettier-like (indent + newline visual)."""
    raw = raw.strip()
    pal, lang, kws = th["pal"], th["lang"], th["kws"]
    if raw.startswith("="):
        return lang.tokenize(raw[1:].strip())
    ws = [w.lower() for w in clean_words(raw)]

    def W(x, kind):
        if x.lower() in kws:
            kind = "kw"
        elif x.isdigit():
            kind = "num"
        return (x, kind)

    styles = th["styles"]
    out = styles[(i + len(ws)) % len(styles)](ws, W)
    if isinstance(out, str):
        return lang.tokenize(out)
    # flatten tokens; keep as single visual line for schedule compatibility
    # but add leading indent spaces for prettier look on many styles
    tokens = [(t, pal.get(k, pal["id"])) for t, k in out]
    # prettier-ish indent: every other style gets 2-space indent
    if (i % 3) == 1 and tokens and not tokens[0][0].startswith((" ", "\t")):
        tokens = [("  ", pal["id"])] + tokens
    elif (i % 5) == 2 and tokens and not tokens[0][0].startswith((" ", "\t")):
        tokens = [("    ", pal["id"])] + tokens
    return tokens


# ======================================================================
#  BAHASA 6 & 7: Elixir (pipe |>, atom) dan Assembly NASM (label, register)
# ======================================================================
ELIXIR = Lang(
    [("comment", r"#.*"),
     ("str", r"\"[^\"]*\"?"),
     ("sigil", r"~[a-zA-Z]"),
     ("attr", r"@[a-z_]\w*"),
     ("atom", r":[A-Za-z_]\w*|\b[a-z_]\w*:(?!:)"),
     ("kw", r"\b(?:def|defp|defmodule|do|end|fn|case|cond|if|else|when|with|for|in|import|use|alias|unless|raise|rescue|receive|spawn|nil|true|false|and|or|not)\b"),
     ("type", r"\b[A-Z]\w*"),
     ("fn", r"[a-z_]\w*[?!]?(?=\()"),
     ("num", r"\d+"),
     ("op", r"\|>|<>|<-|->|\+\+|--|==|=~|\.\.|&|\||\\\\"),
     ("id", r"[A-Za-z_]\w*"), ("ws", r"\s+"), ("punc", r".")],
    {})
ASM = Lang(
    [("comment", r";.*"),
     ("str", r"\"[^\"]*\"?|'[^']*'?"),
     ("label", r"\.?[A-Za-z_][\w.]*:"),
     ("hex", r"0[xX][0-9a-fA-F]+|\b[0-9][0-9a-fA-F]*[hH]\b"),
     ("num", r"\b\d+\b"),
     ("kw", r"(?i:\b(?:section|global|extern|db|dw|dd|dq|equ|times|resb|resw|resd|resq|align|bits|default|segment)\b)"),
     ("instr", r"(?i:\b(?:mov|push|pop|add|sub|mul|div|imul|idiv|xor|and|or|not|shl|shr|cmp|test|jmp|je|jne|jg|jl|jge|jle|ja|jb|call|ret|int|syscall|lea|inc|dec|nop|loop|leave|enter|hlt)\b)"),
     ("reg", r"(?i:%?\b(?:[re]?(?:ax|bx|cx|dx|si|di|bp|sp)|[abcd][lh]|r(?:8|9|1[0-5])[dwb]?|xmm\d+|rip)\b)"),
     ("id", r"[A-Za-z_$%.]\w*"), ("ws", r"\s+"), ("punc", r".")],
    {})

# SynthWave '84
ELIXIR_PAL = make_pal(kw=(254, 222, 93), fn=(54, 249, 246), type=(254, 68, 80), atom=(249, 126, 114),
                      attr=(255, 139, 57), sigil=(254, 222, 93), str=(255, 139, 57), num=(249, 126, 114),
                      op=(254, 222, 93), arrow=(254, 222, 93), punc=(184, 177, 190), id=(255, 126, 219),
                      obj=(255, 126, 219), param=(255, 126, 219), prop=(255, 126, 219),
                      comment=(132, 139, 189))
# Gruvbox
ASM_PAL = make_pal(kw=(251, 73, 52), instr=(251, 73, 52), reg=(131, 165, 152), hex=(211, 134, 155),
                   num=(211, 134, 155), label=(250, 189, 47), str=(184, 187, 38), op=(142, 192, 124),
                   punc=(168, 153, 132), id=(235, 219, 178), fn=(184, 187, 38), type=(250, 189, 47),
                   obj=(131, 165, 152), param=(131, 165, 152), comment=(146, 131, 116))
ELIXIR.colors = ELIXIR_PAL
ASM.colors = ASM_PAL
ELIXIR_KW = set("def defp defmodule do end fn case cond if else when with for in import use alias unless "
                "raise rescue receive spawn nil true false and or not".split())
ASM_KW = set("section global extern db dw dd dq equ times align bits mov push pop add sub mul div xor and or "
             "not shl shr cmp test jmp je jne call ret int syscall lea inc dec nop loop leave hlt".split())


def _ex_atoms(w, W):
    out = [P("{")]
    for k, x in enumerate(w):
        out += ([P(", ")] if k else []) + [(":" + x, "atom")]
    return out + [P("}")]


def _ex_map(w, W):
    keys, vals = w[::2], w[1::2]
    out = [P("%{")]
    for k, key in enumerate(keys):
        out += ([P(", ")] if k else []) + [(key + ":", "atom"), P(" ")]
        out.append(W(vals[k], "id") if k < len(vals) else ("nil", "kw"))
    return out + [P("}")]


def _ex_mod(w, W):
    out, n = [], len(w)
    for k, x in enumerate(w):
        out += ([P(".")] if k else []) + [W(cap(x), "type") if k < n - 1 else W(x, "fn")]
    return out + [P("()")]


ELIXIR_S = [
    _c(O(" |> "), "obj", "fn", "fn", post=[P("()")]),               # aku |> masih |> mencintaimu()
    lambda w, W: [(":" + "_".join(w), "atom")],                      # :aku_masih_mencintaimu
    _ex_atoms,                                                       # {:aku, :masih, :mencintaimu}
    lambda w, W: [O("~w"), P("("), S(" ".join(w)), P(")a")],         # ~w(aku masih mencintaimu)a
    _ex_map,                                                         # %{aku: masih, mencintaimu: nil}
    _ex_mod,                                                         # Aku.Masih.mencintaimu()
    lambda w, W: [("@" + w[0], "attr")] + (
        [P(" "), S('"' + " ".join(w[1:]) + '"')] if len(w) > 1 else []),   # @aku "masih mencintaimu"
    _c(O(" <> "), "id", "id", "id", pre=[P("&(")], post=[P(")")]),   # &(aku <> masih <> mencintaimu)
    _c((" <- ", "arrow"), "id", "id", "id"),                         # aku <- masih <- mencintaimu
    _str(""),
]

ASM_S = [
    lambda w, W: [("." + "_".join(w) + ":", "label")],               # .aku_masih_mencintaimu:
    _c(O(" + "), "reg", "id", "id", pre=[P("[")], post=[P("]")]),    # [aku + masih + mencintaimu]
    _c(P(", "), "reg", "id", "id"),                                  # aku, masih, mencintaimu
    lambda w, W: [x for k, y in enumerate(w) for x in ([P(" ")] if k else []) + [("%" + y, "reg")]],
    lambda w, W: [x for k, y in enumerate(w) for x in ([P(", ")] if k else []) + [("$" + y, "num")]],
    _c(O(":"), "reg", "id", "id"),                                   # aku:masih:mencintaimu
    lambda w, W: [S('"' + " ".join(w) + '"'), P(", "), ("0", "num")],  # "aku masih mencintaimu", 0
    lambda w, W: [("_".join(w), "label"), P(":")],                   # aku_masih_mencintaimu:
    _c(O(" * "), "id", "id", "id", pre=[P("[")], post=[P("]")]),     # [aku * masih * mencintaimu]
]

# ---- bracket pair colorization (seperti bawaan VS Code) --------------------
BRACKET = [(255, 215, 0), (218, 112, 214), (23, 159, 255)]
BR_RE = re.compile(r"([()\[\]{}])")


def colorize_brackets(tokens, skip):
    out, depth = [], 0
    for text, col in tokens:
        if col in skip or not BR_RE.search(text):
            out.append((text, col))
            continue
        for piece in BR_RE.split(text):
            if not piece:
                continue
            if piece in "([{":
                out.append((piece, BRACKET[depth % 3]))
                depth += 1
            elif piece in ")]}":
                depth = max(0, depth - 1)
                out.append((piece, BRACKET[depth % 3]))
            else:
                out.append((piece, col))
    return out


# ======================================================================
#  TEMA INTERFACE VS CODE (warna meniru tema aslinya)
# ======================================================================
def ui(**c):
    c.setdefault("remote_fg", (255, 255, 255))
    c.setdefault("border", (0, 0, 0))
    c.setdefault("crumb_fg", c["gut_on"])
    c.setdefault("panel", c["ed"])
    c.setdefault("sel", c["line_hl"])
    return c


UI_DARKPLUS = ui(title=(60, 60, 60), title_fg=(204, 204, 204), act=(51, 51, 51), act_fg=(133, 133, 133),
                 act_on=(255, 255, 255), side=(37, 37, 38), side_fg=(204, 204, 204), side_hi=(4, 57, 94),
                 tab_bar=(37, 37, 38), tab_on=(30, 30, 30), tab_off=(45, 45, 45), tab_fg_on=(255, 255, 255),
                 tab_fg_off=(150, 150, 150), tab_top=(0, 122, 204), ed=(30, 30, 30), line_hl=(40, 40, 40),
                 gut=(110, 118, 129), gut_on=(200, 200, 200), status=(0, 122, 204), status_fg=(255, 255, 255),
                 remote=(22, 130, 93), accent=(0, 122, 204), border=(43, 43, 43))
UI_ONEDARK = ui(title=(33, 37, 43), title_fg=(157, 165, 180), act=(40, 44, 52), act_fg=(92, 99, 112),
                act_on=(215, 218, 224), side=(33, 37, 43), side_fg=(157, 165, 180), side_hi=(44, 49, 60),
                tab_bar=(33, 37, 43), tab_on=(40, 44, 52), tab_off=(33, 37, 43), tab_fg_on=(215, 218, 224),
                tab_fg_off=(92, 99, 112), tab_top=(229, 192, 123), ed=(40, 44, 52), line_hl=(44, 49, 60),
                gut=(76, 82, 99), gut_on=(171, 178, 191), status=(33, 37, 43), status_fg=(157, 165, 180),
                remote=(76, 120, 203), accent=(97, 175, 239), border=(24, 26, 31))
UI_DRACULA = ui(title=(25, 26, 33), title_fg=(248, 248, 242), act=(52, 55, 70), act_fg=(98, 114, 164),
                act_on=(248, 248, 242), side=(33, 34, 44), side_fg=(248, 248, 242), side_hi=(68, 71, 90),
                tab_bar=(25, 26, 33), tab_on=(40, 42, 54), tab_off=(25, 26, 33), tab_fg_on=(248, 248, 242),
                tab_fg_off=(98, 114, 164), tab_top=(255, 121, 198), ed=(40, 42, 54), line_hl=(50, 52, 66),
                gut=(98, 114, 164), gut_on=(248, 248, 242), status=(25, 26, 33), status_fg=(248, 248, 242),
                remote=(189, 147, 249), remote_fg=(40, 42, 54), accent=(189, 147, 249), border=(25, 26, 33))
UI_MONOKAI = ui(title=(30, 31, 28), title_fg=(204, 204, 194), act=(39, 40, 34), act_fg=(117, 113, 94),
                act_on=(248, 248, 242), side=(30, 31, 28), side_fg=(204, 204, 194), side_hi=(62, 61, 50),
                tab_bar=(30, 31, 28), tab_on=(39, 40, 34), tab_off=(30, 31, 28), tab_fg_on=(248, 248, 242),
                tab_fg_off=(117, 113, 94), tab_top=(166, 226, 46), ed=(39, 40, 34), line_hl=(62, 61, 50),
                gut=(144, 144, 138), gut_on=(248, 248, 242), status=(62, 61, 50), status_fg=(248, 248, 242),
                remote=(249, 38, 114), accent=(166, 226, 46), border=(25, 26, 22))
UI_TOKYO = ui(title=(22, 22, 30), title_fg=(169, 177, 214), act=(22, 22, 30), act_fg=(86, 95, 137),
              act_on=(169, 177, 214), side=(22, 22, 30), side_fg=(120, 124, 153), side_hi=(41, 46, 66),
              tab_bar=(22, 22, 30), tab_on=(26, 27, 38), tab_off=(22, 22, 30), tab_fg_on=(192, 202, 245),
              tab_fg_off=(86, 95, 137), tab_top=(122, 162, 247), ed=(26, 27, 38), line_hl=(32, 35, 52),
              gut=(59, 66, 97), gut_on=(115, 122, 162), status=(22, 22, 30), status_fg=(86, 95, 137),
              remote=(122, 162, 247), remote_fg=(22, 22, 30), accent=(122, 162, 247), border=(16, 16, 22))
UI_SYNTH = ui(title=(23, 21, 32), title_fg=(255, 255, 255), act=(23, 21, 32), act_fg=(132, 139, 189),
              act_on=(255, 126, 219), side=(36, 27, 47), side_fg=(220, 210, 230), side_hi=(52, 41, 79),
              tab_bar=(36, 27, 47), tab_on=(38, 35, 53), tab_off=(36, 27, 47), tab_fg_on=(255, 255, 255),
              tab_fg_off=(132, 139, 189), tab_top=(54, 249, 246), ed=(38, 35, 53), line_hl=(52, 41, 79),
              gut=(132, 139, 189), gut_on=(255, 255, 255), status=(36, 27, 47), status_fg=(255, 126, 219),
              remote=(255, 126, 219), remote_fg=(36, 27, 47), accent=(54, 249, 246), border=(23, 21, 32))
UI_GRUVBOX = ui(title=(29, 32, 33), title_fg=(235, 219, 178), act=(29, 32, 33), act_fg=(146, 131, 116),
                act_on=(235, 219, 178), side=(29, 32, 33), side_fg=(213, 196, 161), side_hi=(60, 56, 54),
                tab_bar=(29, 32, 33), tab_on=(40, 40, 40), tab_off=(29, 32, 33), tab_fg_on=(235, 219, 178),
                tab_fg_off=(146, 131, 116), tab_top=(250, 189, 47), ed=(40, 40, 40), line_hl=(60, 56, 54),
                gut=(124, 111, 100), gut_on=(235, 219, 178), status=(80, 73, 69), status_fg=(235, 219, 178),
                remote=(215, 153, 33), remote_fg=(40, 40, 40), accent=(250, 189, 47), border=(20, 22, 23))

# font = (daftar nama font dicoba berurutan, bold, italic, glyph wajib ada)
UI_FONTS = "segoeui,ubuntu,notosans,dejavusans,liberationsans,arial,helvetica"

THEMES = {
    1: dict(
        name="JavaScript | Dark+", short="JavaScript", file="lirik.js",
        lang=JS, styles=JS_S, pal=JS_PAL, kws=JS_KW, ui=UI_DARKPLUS, brackets=True,
        font=("jetbrainsmono,firacode,cascadiamono,consolas,menlo,dejavusansmono", False, False, ""),
        tabs=["index.js", "lirik.js", "package.json", "README.md"],
        tree=[(0, "node_modules", "dir"), (0, "src", "dir_open"), (1, "audio", "dir"), (1, "index.js", "js"),
              (1, "lirik.js", "js"), (1, "player.js", "js"), (0, ".gitignore", "git"),
              (0, "lirik.txt", "txt"), (0, "musik.mp3", "mp3"), (0, "package.json", "json"),
              (0, "README.md", "md")],
        term=("node lirik.js", ["[nodemon] 3.0.1", "[nodemon] watching path(s): src/**/*", "[nodemon] starting `node lirik.js`"]),
        diag=[("warn", "'aku' is declared but its value is never read."), ("err", "Cannot find name 'masih'.")],
        cursor=("block", (255, 32, 32)), scale=1.0, branch="main",
        fx=dict(p="spark", pcol=[(255, 170, 60), (255, 120, 40), (255, 220, 120)], ring=False, bloom=0.55,
                scan=False, glitch=False, streak=(255, 135, 35), bokeh=[(255, 150, 50), (70, 130, 220)]),
        cam_k=1.0, shake=1.0, ab=1.0, speed=13,
        shots=[("close", 0), ("pull", -1), ("medium", 1), ("close", 0), ("push", 1), ("wide", -1),
               ("close", 1), ("pull", 0), ("medium", -1), ("push", 0)]),
    2: dict(
        name="Rust | One Dark Pro", short="Rust", file="lirik.rs",
        lang=RUST, styles=RUST_S, pal=RUST_PAL, kws=RUST_KW, ui=UI_ONEDARK, brackets=True,
        font=("sourcecodepro,ubuntumono,liberationmono,couriernew,dejavusansmono", True, False, ""),
        tabs=["main.rs", "lirik.rs", "Cargo.toml", "lib.rs"],
        tree=[(0, "src", "dir_open"), (1, "bin", "dir"), (1, "lib.rs", "rs"), (1, "lirik.rs", "rs"),
              (1, "main.rs", "rs"), (0, "target", "dir"), (0, "Cargo.lock", "lock"), (0, "Cargo.toml", "json"),
              (0, "lirik.txt", "txt"), (0, "musik.mp3", "mp3")],
        term=("cargo run --release", ["   Compiling lirik-cine v0.1.0 (~/lirik-cine)", "    Finished release [optimized] target(s) in 4.21s", "     Running `target/release/lirik-cine`"]),
        diag=[("warn", "unused variable: `aku`"), ("err", "cannot find value `masih` in this scope")],
        cursor=("under", (255, 180, 60)), scale=1.0, branch="master",
        fx=dict(p="ember", pcol=[(255, 140, 60), (230, 90, 40), (255, 200, 120)], ring=False, bloom=0.35,
                scan=False, glitch=False, streak=(255, 120, 40), bokeh=[(255, 140, 60), (200, 90, 40)]),
        cam_k=1.2, shake=1.0, ab=0.8, speed=11,
        shots=[("close", 0), ("push", 1), ("pull", -1), ("close", 0), ("medium", 1), ("push", -1)]),
    3: dict(
        name="Haskell | Dracula", short="Haskell", file="lirik.hs",
        lang=HASKELL, styles=HASKELL_S, pal=HASKELL_PAL, kws=HASKELL_KW, ui=UI_DRACULA, brackets=True,
        font=("firacode,cascadiacode,jetbrainsmono,dejavusansmono,consolas,menlo", False, True, "λ→←⇒≠"),
        tabs=["Main.hs", "Lirik.hs", "cabal.project", "stack.yaml"],
        tree=[(0, "app", "dir"), (0, "src", "dir_open"), (1, "Lirik.hs", "hs"), (1, "Lib.hs", "hs"),
              (1, "Types.hs", "hs"), (0, "test", "dir"), (0, "lirik.txt", "txt"), (0, "musik.mp3", "mp3"),
              (0, "stack.yaml", "json"), (0, "cabal.project", "json")],
        term=("cabal run lirik", ["Resolving dependencies...", "Build profile: -w ghc-9.8.2 -O1", "[1 of 2] Compiling Lirik ( src/Lirik.hs )"]),
        diag=[("warn", "Defined but not used: aku"), ("err", "Variable not in scope: masih")],
        cursor=("bar", (255, 90, 200)), scale=1.0, branch="main",
        fx=dict(p="ring", pcol=[(189, 147, 249), (255, 121, 198), (139, 233, 253)], ring=True, bloom=0.5,
                scan=False, glitch=False, streak=(190, 90, 255), bokeh=[(200, 100, 255), (90, 220, 220)]),
        cam_k=0.9, shake=0.7, ab=1.0, speed=12,
        shots=[("medium", -1), ("wide", 1), ("pull", -1), ("medium", 1), ("push", 1), ("wide", -1)]),
    4: dict(
        name="SQL | Monokai CRT", short="SQL", file="lirik.sql",
        lang=SQL, styles=SQL_S, pal=SQL_PAL, kws=SQL_KW, ui=UI_MONOKAI, brackets=True,
        font=("lucidaconsole,vt323,couriernew,consolas,dejavusansmono", True, False, ""),
        tabs=["schema.sql", "lirik.sql", "seed.sql", "migrate.sql"],
        tree=[(0, "db", "dir_open"), (1, "lirik.sql", "sql"), (1, "migrate.sql", "sql"), (1, "schema.sql", "sql"),
              (1, "seed.sql", "sql"), (0, "backup", "dir"), (0, "lirik.txt", "txt"), (0, "musik.mp3", "mp3"),
              (0, ".env", "git")],
        term=("psql -d lirik -f db/lirik.sql", ["psql (16.2)", "Type \"help\" for help.", "lirik=# \\i db/lirik.sql"]),
        diag=[("warn", "Unknown column 'aku' in 'field list'"), ("err", "syntax error at or near \"masih\"")],
        cursor=("block", (110, 255, 140)), scale=1.0, branch="develop",
        fx=dict(p="spark", pcol=[(110, 255, 140), (166, 226, 46), (200, 255, 200)], ring=False, bloom=0.3,
                scan=True, glitch=True, streak=(80, 255, 130), bokeh=[(60, 255, 120), (30, 200, 90)]),
        cam_k=1.3, shake=1.7, ab=1.6, speed=16,
        shots=[("medium", 0), ("close", 0), ("medium", 1), ("push", 0), ("wide", -1)]),
    5: dict(
        name="Lisp | Tokyo Night", short="Common Lisp", file="lirik.lisp",
        lang=LISP, styles=LISP_S, pal=LISP_PAL, kws=LISP_KW, ui=UI_TOKYO, brackets=False,
        font=("couriernew,liberationmono,ibmplexmono,menlo,dejavusansmono", False, False, ""),
        tabs=["lirik.asd", "lirik.lisp", "package.lisp", "utils.lisp"],
        tree=[(0, "src", "dir_open"), (1, "lirik.lisp", "lisp"), (1, "package.lisp", "lisp"),
              (1, "utils.lisp", "lisp"), (0, "lirik.asd", "json"), (0, "lirik.txt", "txt"),
              (0, "musik.mp3", "mp3"), (0, "README.md", "md")],
        term=("sbcl --load lirik.lisp", ["This is SBCL 2.4.1, an implementation of ANSI Common Lisp.", "* (ql:quickload :lirik)", "To load \"lirik\": Load 1 ASDF system: lirik"]),
        diag=[("warn", "undefined variable: AKU"), ("err", "end of file: unmatched open parenthesis")],
        cursor=("box", (240, 245, 255)), scale=1.0, branch="main",
        fx=dict(p="rainbow", pcol=list(RAINBOW), ring=True, bloom=0.4,
                scan=False, glitch=False, streak=(150, 210, 255), bokeh=[(120, 220, 255), (255, 140, 200)]),
        cam_k=0.55, shake=0.35, ab=0.4, speed=10,
        shots=[("pull", -1), ("push", 1), ("wide", 0), ("pull", 1), ("medium", -1), ("push", -1)]),
    6: dict(
        name="Elixir | SynthWave '84", short="Elixir", file="lirik.ex",
        lang=ELIXIR, styles=ELIXIR_S, pal=ELIXIR_PAL, kws=ELIXIR_KW, ui=UI_SYNTH, brackets=True,
        font=("firacode,jetbrainsmono,cascadiamono,dejavusansmono,consolas,menlo", False, False, ""),
        tabs=["mix.exs", "lirik.ex", "router.ex", "lirik_test.exs"],
        tree=[(0, "lib", "dir_open"), (1, "lirik", "dir"), (1, "lirik.ex", "ex"), (1, "router.ex", "ex"),
              (0, "test", "dir"), (0, "deps", "dir"), (0, "lirik.txt", "txt"), (0, "musik.mp3", "mp3"),
              (0, "mix.exs", "ex"), (0, "mix.lock", "lock")],
        term=("iex -S mix", ["Erlang/OTP 26 [erts-14.2] [64-bit] [smp:8:8] [jit]", "Interactive Elixir (1.16.1) - press Ctrl+C to exit", "iex(1)> Lirik.play()"]),
        diag=[("warn", "variable \"aku\" is unused"), ("err", "undefined function masih/0")],
        cursor=("bar", (255, 126, 219)), scale=1.0, branch="main",
        fx=dict(p="spark", pcol=[(255, 126, 219), (54, 249, 246), (254, 222, 93)], ring=True, bloom=1.0,
                scan=False, glitch=False, streak=(255, 80, 200), bokeh=[(255, 126, 219), (54, 249, 246), (254, 222, 93)]),
        cam_k=1.1, shake=0.9, ab=1.3, speed=13,
        shots=[("close", 0), ("push", 1), ("medium", -1), ("pull", 1), ("wide", 0), ("close", -1)]),
    7: dict(
        name="Assembly | Gruvbox", short="Assembly", file="lirik.asm",
        lang=ASM, styles=ASM_S, pal=ASM_PAL, kws=ASM_KW, ui=UI_GRUVBOX, brackets=True,
        font=("ibmplexmono,liberationmono,ubuntumono,dejavusansmono,consolas,menlo", False, False, ""),
        tabs=["boot.asm", "lirik.asm", "Makefile", "linker.ld"],
        tree=[(0, "boot", "dir"), (0, "src", "dir_open"), (1, "lirik.asm", "asm"), (1, "macros.inc", "asm"),
              (1, "syscalls.asm", "asm"), (0, "build", "dir"), (0, "lirik.txt", "txt"), (0, "musik.mp3", "mp3"),
              (0, "Makefile", "json"), (0, "linker.ld", "lock")],
        term=("nasm -f elf64 lirik.asm && ld lirik.o", ["nasm: assembling lirik.asm -> lirik.o", "ld: linking lirik.o -> a.out", "./a.out"]),
        diag=[("warn", "symbol `aku' undefined"), ("err", "invalid combination of opcode and operands")],
        cursor=("box", (250, 189, 47)), scale=1.0, branch="main",
        fx=dict(p="bytes", pcol=[(250, 189, 47), (184, 187, 38), (254, 128, 25)], ring=False, bloom=0.45,
                scan=False, glitch=True, streak=(254, 128, 25), bokeh=[(250, 189, 47), (211, 134, 155)]),
        cam_k=1.0, shake=1.2, ab=0.9, speed=12,
        shots=[("medium", 0), ("close", 1), ("pull", -1), ("push", 1), ("wide", 0), ("close", -1)]),
}


# ======================================================================
#  INPUT: lirik (timestamp per baris / per kata) + musik
# ======================================================================
TIME_RE = re.compile(r"\[(\d+):(\d+(?:[.:]\d+)?)\]")
WSTAMP_RE = re.compile(r"<(\d+):(\d+(?:[.:]\d+)?)>")
META_RE = re.compile(r"^\[[A-Za-z]+:.*\]$")


def _sec(mm, ss):
    return int(mm) * 60 + float(ss.replace(":", "."))


def parse_lyrics(path):
    """-> (entries, timed). entry = {text, start, tok:[(kata, waktu|None)], end}"""
    entries = []
    with open(path, encoding="utf-8-sig") as f:
        for raw in f:
            raw = raw.strip()
            if not raw:
                continue
            stamps = TIME_RE.findall(raw)
            if not stamps and META_RE.match(raw):
                continue
            rest = TIME_RE.sub("", raw).strip()
            parts = WSTAMP_RE.split(rest)            # [pra, mm, ss, teks, mm, ss, teks, ...]
            toks, end = [], None
            for w in parts[0].split():
                toks.append((w, None))
            for k in range(1, len(parts), 3):
                t = _sec(parts[k], parts[k + 1])
                seg = parts[k + 2].split()
                if not seg:
                    end = t                           # stempel kosong = baris selesai
                for j, w in enumerate(seg):
                    toks.append((w, t if j == 0 else None))
            if not toks:
                continue
            text = " ".join(w for w, _ in toks)
            if stamps:
                base = _sec(*stamps[0])
                for st in stamps:
                    d = _sec(*st) - base
                    entries.append({"text": text, "start": base + d, "end": None if end is None else end + d,
                                    "tok": [(w, None if t is None else t + d) for w, t in toks]})
            else:
                first = next((t for _, t in toks if t is not None), None)
                entries.append({"text": text, "start": first, "end": end, "tok": toks})
    if not entries:
        return [], False
    if all(e["start"] is None for e in entries):
        return entries, False
    last = 0.0
    for e in entries:                                # baris tanpa timestamp ikut otomatis
        if e["start"] is None:
            e["start"] = last + 3.0
        last = e["start"]
    entries.sort(key=lambda e: e["start"])
    return entries, True


def entry_words(e):
    """Kata-kata lirik (huruf kecil) + waktu mulainya, sejajar dengan hasil codify()."""
    tok = list(e["tok"])
    if tok and tok[0][0].startswith("="):            # baris kode apa adanya
        first = tok[0][0][1:]
        tok = ([(first, tok[0][1])] if first else []) + tok[1:]
        return [(w.lower(), t) for w, t in tok] or [("...", None)]
    out = []
    for w, t in tok:
        c = re.sub(r"[\W_]", "", w)
        if c:
            out.append((c.lower(), t))
    return out or [("...", None)]


def word_spans(code, words):
    """Posisi karakter awal tiap kata lirik di dalam string kode (urut, tak peduli huruf besar/kecil)."""
    low, pos, starts = code.lower(), 0, []
    for w in words:
        k = low.find(w, pos)
        if k < 0:
            starts.append(None)
        else:
            starts.append(k)
            pos = k + len(w)
    prev = 0
    for i, s in enumerate(starts):
        if s is None:
            starts[i] = prev
        prev = starts[i]
    return starts


def find_lyrics(arg):
    if arg:
        return arg if os.path.exists(arg) else None
    for d in (os.getcwd(), BASE_DIR):
        for name in ("lirik.txt", "lyrics.txt"):
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    return None


def find_music(arg):
    if arg:
        return arg if os.path.exists(arg) else None
    for d in (os.getcwd(), BASE_DIR):
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        audio = [n for n in names if os.path.splitext(n)[1].lower() in AUDIO_EXT
                 and not n.endswith("_conv.ogg")]
        pref = [n for n in audio if os.path.splitext(n)[0].lower() in ("musik", "music", "lagu", "song", "audio")]
        for n in pref + audio:
            return os.path.join(d, n)
    return None


# ======================================================================
#  TEKSTUR EFEK
# ======================================================================
def make_vignette(w, h):
    """Soft radial vignette + stronger horizontal side falloff (digital-camera DoF)."""
    n = 64
    small = pygame.Surface((n, n), pygame.SRCALPHA)
    for y in range(n):
        for x in range(n):
            nx = (x - (n - 1) / 2) / (n / 2)
            ny = (y - (n - 1) / 2) / (n / 2)
            r = math.hypot(nx, ny) / 1.35
            # classic vignette
            a = clamp(r ** 2.1 * 180, 0, 200)
            # extra side darkening (left/right) for lens focus feel
            side = abs(nx)
            a = max(a, clamp((side - 0.55) / 0.45, 0, 1) ** 1.6 * 160)
            small.set_at((x, y), (0, 0, 0, int(a)))
    return pygame.transform.smoothscale(small, (w, h))


def make_radial(color, size):
    n = 64
    small = pygame.Surface((n, n))
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - n / 2, y - n / 2) / (n / 2)
            f = clamp(1 - r, 0, 1) ** 2
            small.set_at((x, y), tuple(int(c * f) for c in color))
    return pygame.transform.smoothscale(small, (size, size))


def make_soft_circle(color, radius):
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for k in range(radius, 0, -2):
        a = int(255 * (1 - k / radius) ** 1.4 * 0.55)
        pygame.draw.circle(surf, (*color, a), (radius, radius), k)
    return surf


def make_streak(h, color):
    w = 80
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        a = int(255 * math.exp(-(((x - w / 2) / 15) ** 2)))
        pygame.draw.line(surf, (*color, a), (x, 0), (x, h))
    return pygame.transform.rotozoom(surf, -7, 1.0)
def make_scanlines(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(0, h, 3):
        pygame.draw.line(surf, (0, 0, 0, 75), (0, y), (w, y))
    return surf

from types import SimpleNamespace as NS

TITLE_H, STATUS_H, TAB_H, CRUMB_H, ACT_W = 32, 26, 38, 26, 54
GIT_ADD, GIT_MOD = (87, 166, 74), (28, 151, 234)
FILE_COL = {"js": (241, 224, 90), "rs": (222, 165, 132), "hs": (140, 110, 200), "sql": (218, 218, 218),
            "lisp": (63, 182, 139), "ex": (160, 110, 190), "asm": (150, 150, 150), "json": (203, 203, 65),
            "md": (66, 165, 245), "mp3": (200, 120, 220), "txt": (160, 160, 160), "lock": (150, 150, 150),
            "git": (240, 90, 60)}
FILE_LBL = {"js": "JS", "rs": "RS", "hs": "Hs", "sql": "SQ", "lisp": "Li", "ex": "Ex", "asm": "As",
            "json": "{}", "md": "Md", "mp3": "Mp", "txt": "Tx", "lock": "Lk", "git": "G"}


def kind_of(name):
    ext = os.path.splitext(name)[1].lower()
    return {".js": "js", ".rs": "rs", ".hs": "hs", ".sql": "sql", ".lisp": "lisp", ".asd": "json",
            ".ex": "ex", ".exs": "ex", ".asm": "asm", ".inc": "asm", ".json": "json", ".toml": "json",
            ".yaml": "json", ".md": "md", ".mp3": "mp3", ".txt": "txt", ".lock": "lock",
            ".ld": "lock"}.get(ext, "json" if name in ("Makefile", "cabal.project") else "txt")


# ======================================================================
#  APLIKASI
# ======================================================================
class App:
    _FP = {}

    def __init__(self, th, num, entries, timed, music, offset, loop, fullscreen, size):
        pygame.init()
        self.th, self.num, self.ui = th, num, th["ui"]
        # Headers appear instantly (already typed) — do NOT animate typing them
        hdrs = HEADERS.get(num, [])
        header_entries = []
        for h in hdrs:
            if not h.strip():
                header_entries.append({"text": "=", "start": -10.0, "end": -9.0, "tok": [("=", None)]})
            else:
                header_entries.append({"text": "=" + h, "start": -10.0, "end": -9.0, "tok": [(h, None)]})
        self.header_count = len(header_entries)
        self.entries = header_entries + entries
        self.timed = timed
        self.offset, self.loop = offset, loop
        self.fullscreen, self.win_size = fullscreen, size
        self.fonts, self.tcache, self.lcache, self.mcache, self.mm = {}, {}, {}, {}, None
        flags = pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE
        self.screen = pygame.display.set_mode((0, 0) if fullscreen else size, flags)
        pygame.display.set_caption(f"cine.py - T{num}: {th['name']}")
        self.clock = pygame.time.Clock()
        self.ascii_ops = False
        self.dt = 1 / FPS
        self.tokens = []
        skip = {th["pal"]["str"], th["pal"]["comment"]}
        for i, e in enumerate(self.entries):
            tk = codify(th, i, e["text"])
            if th["brackets"]:
                tk = colorize_brackets(tk, skip)
            self.tokens.append(tk)
        self.refresh_code()
        self.sched_ready = False
        self.audio_ok = self.setup_audio(music) if music else False
        self.particles, self.streaks = [], []
        self.prev_frame = None
        # cinematic camera state
        self.roll = 0.0
        self.orbit_a = 0.0
        self.vz = self.vcx = self.vcy = 0.0   # velocities for critical damping
        self.on_resize()
        self.restart()

    def refresh_code(self):
        self.code = ["".join(s for s, _ in tk) for tk in self.tokens]

    # ---------- audio ----------
    def setup_audio(self, path):
        try:
            pygame.mixer.init()
        except Exception as e:
            print(f"[AUDIO] Mixer gagal start: {e}")
            return False
        for cand in (path, self.convert_audio(path)):
            if not cand:
                continue
            try:
                pygame.mixer.music.load(cand)
                print(f"[AUDIO] OK: {cand}")
                return True
            except Exception as e:
                print(f"[AUDIO] Gagal memuat {cand}: {e}")
        print("[AUDIO] Coba: ffmpeg -i musik.mp3 musik.ogg")
        return False

    @staticmethod
    def convert_audio(path):
        import shutil
        import subprocess
        if not shutil.which("ffmpeg"):
            return None
        out = os.path.splitext(path)[0] + "_conv.ogg"
        if not os.path.exists(out):
            print("[AUDIO] Mengonversi dengan ffmpeg...")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, out])
        return out if os.path.exists(out) else None

    # ---------- font ----------
    @staticmethod
    def load_font(size, spec):
        names, bold, italic, need = spec
        f = None
        for n in names.split(","):
            n = n.strip()
            if n not in App._FP:
                App._FP[n] = pygame.font.match_font(n)
            p = App._FP[n]
            if not p:
                continue
            try:
                cand = pygame.font.Font(p, size)
                if need and not has_glyphs(cand, need):
                    continue
            except Exception:
                continue
            f = cand
            break
        if f is None:
            for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                      "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
                      "C:/Windows/Fonts/consola.ttf", "/System/Library/Fonts/Menlo.ttc"):
                if os.path.exists(p):
                    f = pygame.font.Font(p, size)
                    break
        if f is None:
            f = pygame.font.SysFont("consolas,dejavusansmono,menlo,couriernew,monospace", size)
        try:
            if bold:
                f.set_bold(True)
            if italic:
                f.set_italic(True)
        except Exception:
            pass
        return f

    def get_font(self, kind, px):
        px = max(4, int(px))
        key = (kind, px)
        f = self.fonts.get(key)
        if f is None:
            spec = self.th["font"]
            if kind == "mono":
                f = self.load_font(px, spec)
            elif kind == "monor":
                f = self.load_font(px, (spec[0], False, False, ""))
            elif kind == "uib":
                f = self.load_font(px, (UI_FONTS, True, False, ""))
            else:
                f = self.load_font(px, (UI_FONTS, False, False, ""))
            self.fonts[key] = f
        return f

    def measure(self, s, kind, size):
        key = (s, kind, int(round(size)))
        w = self.mcache.get(key)
        if w is None:
            w = self.get_font(kind, int(round(size))).size(s)[0]
            if len(self.mcache) > 4000:
                self.mcache.clear()
            self.mcache[key] = w
        return w

    # ---------- ukuran & tata letak ----------
    def on_resize(self):
        th = self.th
        W, H = self.screen.get_size()
        self.W, self.H = W, H
        self.k0 = H / DH
        self.DW = DH * W / H
        self.mono_d = int(20 * th["scale"])
        self.nsize = int(self.mono_d * 0.9)
        self.LH = int(self.mono_d * 1.5)
        self.dfont = self.get_font("mono", self.mono_d)
        self.cw = self.dfont.size("M")[0]
        need = th["font"][3]
        if need and not self.ascii_ops and not has_glyphs(self.dfont, need):
            self.ascii_ops = True
            print("[FONT] font tidak punya simbol ligatur -> pakai ASCII (\\ -> <- => /=)")
            self.tokens = [[(t.translate(ASCII_OPS), c) for t, c in tk] for tk in self.tokens]
            self.refresh_code()
            self.sched_ready = False
        if not self.sched_ready:
            self.build_schedule()
        self.layout()
        self.tcache.clear()
        self.lcache.clear()
        self.mm = None
        fx = th["fx"]
        self.vig = make_vignette(W, H)
        self.streak_img = make_streak(int(H * 1.5), fx["streak"]) if fx["streak"] else None
        self.tex = [make_soft_circle(c, 40) for c in fx["bokeh"]]
        self.scan = make_scanlines(W, H) if fx["scan"] else None
        rnd = random.Random(3)
        self.bokeh = [{"x": rnd.uniform(0, W), "y": rnd.uniform(0, H), "vy": rnd.uniform(-14, -4),
                       "s": rnd.uniform(0.6, 1.7), "tex": rnd.randrange(len(self.tex)),
                       "a": rnd.uniform(40, 110), "ph": rnd.uniform(0, 6.28)} for _ in range(10)]

    def layout(self):
        DW = self.DW
        L = NS()
        L.title_h, L.status_h, L.tab_h, L.crumb_h, L.act_w = TITLE_H, STATUS_H, TAB_H, CRUMB_H, ACT_W
        L.side_w = 300 if DW >= 1150 else 0
        L.mm_w = 150 if DW >= 950 else 0
        L.panel_h = 230 if DW >= 1150 else 200
        L.side_x = L.act_w
        L.ed_x = L.act_w + L.side_w
        L.ed_w = DW - L.ed_x
        L.tab_y = L.title_h
        L.crumb_y = L.tab_y + L.tab_h
        L.ed_y = L.crumb_y + L.crumb_h
        L.panel_y = DH - L.status_h - L.panel_h
        L.ed_h = L.panel_y - L.ed_y
        L.status_y = DH - L.status_h
        digits = max(2, len(str(len(self.code))))
        self.gw = self.get_font("monor", self.nsize).size("0")[0] * digits
        L.gut_w = self.gw + 58
        L.text_x = L.ed_x + L.gut_w + 6
        L.vis = max(4, int(L.ed_h / self.LH))
        self.L = L

    # ---------- jadwal ketik (dari timestamp per baris / per kata) ----------
    def build_schedule(self):
        th = self.th
        self.kf_t, self.kf_c, self.t0, self.diag = [], [], [], []
        t_free = 1.0
        hc = getattr(self, "header_count", 0)
        for i, e in enumerate(self.entries):
            code = self.code[i]
            Lc = len(code)
            # headers are static — already fully typed from t=-99
            if i < hc:
                kt, kc = [-99.0, -98.0], [Lc, Lc]
            elif self.timed:
                kt, kc = self.line_keyframes(i, e, code)
            else:
                dur = max(0.5, Lc / th["speed"])
                kt, kc = [t_free, t_free + dur], [0, Lc]
                t_free += dur + 1.1
            for j in range(1, len(kt)):
                kt[j] = max(kt[j], kt[j - 1])
                kc[j] = max(kc[j], kc[j - 1])
            self.kf_t.append(kt)
            self.kf_c.append(kc)
            self.t0.append(kt[0])
            h = (i * 31 + Lc * 7 + 5) % 11
            d = None
            if i >= hc and h in (2, 7):
                kind, msg = th["diag"][0 if h == 2 else 1]
                w = [x for x, _ in entry_words(e)]
                msg = msg.replace("aku", w[0]).replace("masih", w[1] if len(w) > 1 else w[0])
                d = (kind, msg)
            self.diag.append(d)
        self.t0r, m = [], -1e9
        for t in self.t0:
            m = max(m, t)
            self.t0r.append(m)
        # song_end only considers lyric lines
        ends = [k[-1] for i, k in enumerate(self.kf_t) if i >= hc]
        self.song_end = max(ends) if ends else 0.0
        self.sched_ready = True

    def line_keyframes(self, i, e, code):
        Lc = len(code)
        ls = e["start"]
        nxt = self.entries[i + 1]["start"] if i + 1 < len(self.entries) else ls + 4.0
        words = entry_words(e)
        ws = [w for w, _ in words]
        tw = [t for _, t in words]
        if all(t is None for t in tw):                    # hanya timestamp baris
            dur = (e["end"] - ls) if (e["end"] is not None and e["end"] > ls) else clamp(nxt - ls - 0.25, 0.4, 4.5)
            return [ls, ls + clamp(min(dur, Lc / 6.0), 0.3, 6.0)], [0, Lc]
        starts = word_spans(code, ws)
        nw = len(ws)
        if tw[0] is None:
            tw[0] = ls
        known = [k for k, t in enumerate(tw) if t is not None]
        for k in range(nw):
            if tw[k] is None:
                prev = max(j for j in known if j < k)
                after = [j for j in known if j > k]
                if after:
                    j = after[0]
                    tw[k] = tw[prev] + (tw[j] - tw[prev]) * (k - prev) / (j - prev)
                else:
                    tw[k] = tw[prev] + 0.35 * (k - prev)
        for k in range(1, nw):
            tw[k] = max(tw[k], tw[k - 1])
        end = tw[-1] + clamp(nxt - tw[-1] - 0.2, 0.3, 1.2)
        if e["end"] is not None and e["end"] > tw[-1]:
            end = e["end"]
        kt, kc = [], []
        pre = starts[0]
        if pre > 0:                                       # awalan seperti "{ " / "(" diketik cepat
            kt.append(tw[0] - min(0.3, 0.05 + pre * 0.04))
            kc.append(0)
        kt.append(tw[0])
        kc.append(pre)
        for k in range(nw):
            cs = starts[k]
            ce = starts[k + 1] if k + 1 < nw else Lc
            t0 = tw[k]
            gap = (tw[k + 1] if k + 1 < nw else end) - t0
            d = clamp((ce - cs) / 20.0, 0.04, max(0.05, gap * 0.9))
            kt += [t0, t0 + d]
            kc += [cs, ce]
        return kt, kc

    def typed_at(self, i, now):
        # headers always fully visible
        if i < getattr(self, "header_count", 0):
            return float(len(self.code[i]))
        ts, cs = self.kf_t[i], self.kf_c[i]
        if now <= ts[0]:
            return 0.0
        if now >= ts[-1]:
            return float(cs[-1])
        j = bisect.bisect_right(ts, now)
        a, b = ts[j - 1], ts[j]
        return cs[j - 1] + (cs[j] - cs[j - 1]) * ((now - a) / max(1e-6, b - a))

    # ---------- state ----------
    def restart(self):
        self.idx, self.last_idx, self.last_ti = 0, -1, 0
        self.typed, self.typing, self.until_next = 0.0, False, 99.0
        self.song_t = self.now = self.t = 0.0
        self.paused = self.finished = False
        self.scr = 0.0
        # begin wide but with initial inward velocity so motion starts immediately
        self.z, self.cx, self.cy = 0.88, self.DW / 2, DH / 2
        self.sway = (0.0, 0.0)
        self.punch = self.shake = self.glitch = self.idle = 0.0
        self.new_chars, self.ring_req = 0, False
        self.particles, self.streaks = [], []
        self.roll = 0.0
        self.orbit_a = 0.0
        self.vz = 0.8          # gentle initial inward momentum
        self.vcx = self.vcy = 0.0
        self.parallax = 0.0
        if self.audio_ok:
            pygame.mixer.music.play()

    def advance_clock(self, dt):
        if self.paused:
            return
        if self.timed and self.audio_ok and pygame.mixer.music.get_busy():
            pos = pygame.mixer.music.get_pos()
            if pos >= 0:
                self.song_t = pos / 1000.0
                return
        self.song_t += dt

    def update(self, dt):
        self.dt = dt
        self.t += dt
        self.advance_clock(dt)
        now = self.song_t + self.offset
        self.now = now
        n = len(self.code)
        idx = max(0, bisect.bisect_right(self.t0r, now) - 1)
        self.idx = idx
        self.typed = self.typed_at(idx, now)
        self.typing = (not self.paused) and self.t0[idx] <= now < self.kf_t[idx][-1]
        self.until_next = (self.t0[idx + 1] - now) if idx + 1 < n else 99.0
        if now > self.song_end + 4.0 and not self.finished:
            if self.loop:
                self.restart()
                return
            if not (self.audio_ok and pygame.mixer.music.get_busy()):
                self.finished = True
        ti = int(self.typed)
        if idx == self.last_idx and self.typing and ti > self.last_ti:
            self.new_chars += min(3, ti - self.last_ti)
        self.last_ti = ti
        self.update_fx(dt)

    # ---------- kamera & efek ----------
    def _smooth_damp(self, current, target, velocity, smooth_time, dt, max_speed=1e9):
        """Critical-damped spring (Unity-style SmoothDamp). Zero overshoot, rock solid."""
        smooth_time = max(0.0001, smooth_time)
        omega = 2.0 / smooth_time
        x = omega * dt
        exp = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
        change = current - target
        max_change = max_speed * smooth_time
        change = clamp(change, -max_change, max_change)
        target = current - change
        temp = (velocity + omega * change) * dt
        new_vel = (velocity - omega * temp) * exp
        output = target + (change + temp) * exp
        # prevent overshoot
        if (target - current > 0) == (output > target):
            output = target
            new_vel = 0.0
        return output, new_vel

    def update_fx(self, dt):
        th, L, DW = self.th, self.L, self.DW
        k = th["cam_k"]
        portrait = self.H > self.W
        self.idle = 0.0 if self.typing else self.idle + dt
        if self.idx != self.last_idx:
            self.last_idx = self.idx
            self.on_new_line()

        # VS Code-like scroll: keep document stable; only scroll when caret would leave view.
        # Zoomed out → always show from top (headers + all written lines visible).
        if self.z < 1.6:
            target_scr = 0.0
        else:
            # keep active line around lower-middle of viewport, never force headers off
            target_scr = max(0.0, self.idx - L.vis * 0.62)
        self.scr += (target_scr - self.scr) * min(1.0, 1.0 - math.exp(-dt * 3.5))

        self.punch = max(0.0, self.punch - dt * 1.5)
        self.shake = max(0.0, self.shake - dt * 2.0)
        self.glitch = max(0.0, self.glitch - dt)

        mode, off = th["shots"][self.idx % len(th["shots"])]
        code = self.code[self.idx] if self.idx < len(self.code) else ""
        p = self.typed / max(1, len(code))
        t = self.t

        # intensity envelope: kalem → agak kencang → kencang → agak kencang → kalem
        # smooth raised-cosine peaks, never abrupt
        phase = (t * 0.11) % (2 * math.pi)
        intensity = 0.35 + 0.65 * (0.5 - 0.5 * math.cos(phase)) ** 1.15

        # ----- cinematic dolly -----
        pause = self.finished or (self.idle > 0.9 and self.until_next > 0.8)
        intro = self.t < 0.7
        if pause:
            zt = 0.88
        elif intro:
            u = clamp(self.t / 0.7, 0, 1)
            ease = 1 - (1 - u) ** 3
            zt = 0.88 + (2.4 - 0.88) * ease
        else:
            if portrait:
                # farther than before so suggestion + text stay readable
                base = {"close": 3.8, "medium": 2.9, "wide": 2.1}.get(mode)
                if base is None:
                    base = 3.6 - 1.2 * p if mode == "pull" else 2.2 + 1.1 * p
                zt = clamp(min(base, DW / (self.cw * 14)), 1.15, 4.4)
            else:
                base = {"close": 7.2, "medium": 4.9, "wide": 2.9}.get(mode)
                if base is None:
                    base = 6.8 - 2.3 * p if mode == "pull" else 3.1 + 2.1 * p
                zt = clamp(min(base * (0.85 + 0.3 * intensity), DW / (self.cw * 12)), 1.2, 8.4)
            pulse = 1.0 + 0.05 * math.sin(t * 0.4)
            zt *= pulse

        smooth_z = (0.88 if not pause else 1.2) / max(0.55, k)
        self.z, self.vz = self._smooth_damp(self.z, zt, self.vz, smooth_z, dt, max_speed=7.5)
        if pause and abs(self.z - 0.88) < 0.004:
            self.z, self.vz = 0.88, 0.0
        z = max(0.82, self.z)

        cw_, ch_ = DW / z, DH / z

        # ----- focus lock: typed text stays optical center; camera orbits around it -----
        if pause and not self.typing:
            fx, fy = DW / 2, DH / 2
        else:
            n = int(self.typed)
            x_end = L.text_x + self.dfont.size(code[:n])[0]
            ycar = L.ed_y + 6 + (self.idx - self.scr) * self.LH + self.LH / 2
            if portrait:
                # hard-center the caret in the frame
                fx = x_end
                fy = ycar
            else:
                margin = 0.48 if z > 4.0 else (0.54 if z > 2.5 else 0.60)
                left = max(L.ed_x - 4, x_end - cw_ * margin)
                fx = left + cw_ / 2
                fy = ycar + off * self.LH * 0.1

        # ----- horizontal orbital: speed & radius follow intensity envelope -----
        ang_speed = (0.10 + 0.28 * intensity) if not pause else 0.05
        self.orbit_a += dt * ang_speed
        a = self.orbit_a
        r_scale = clamp(2.2 / max(1.0, z * 0.5), 0.35, 1.5)
        if portrait:
            orbit_r = (36.0 if z < 2.5 else 24.0) * r_scale * (0.7 + 0.5 * intensity)
        else:
            orbit_r = (90.0 if z < 2.8 else 58.0) * r_scale * (0.65 + 0.55 * intensity)
        ox = math.sin(a) * orbit_r
        ox += math.sin(a * 0.33) * orbit_r * 0.14
        oy = math.cos(a * 0.5) * orbit_r * (0.05 if portrait else 0.07)

        # ----- roll follows same calm→fast→calm envelope -----
        target_roll = math.sin(t * 0.12) * (1.6 + 2.4 * intensity) * (0.7 if portrait else 1.0)
        if pause:
            target_roll *= 0.2
        self.roll += (target_roll - self.roll) * min(1.0, 1.0 - math.exp(-dt * 1.4))

        self.parallax = ox * 0.3

        # ----- pan -----
        # portrait: keep typed text dead-center; motion from roll/sway only
        # landscape: orbit around focus point
        if portrait:
            tx, ty = fx, fy
        else:
            tx, ty = fx + ox, fy + oy
        smooth_p = 0.75 if not pause else 1.1
        max_pan = 320 if portrait else 580
        self.cx, self.vcx = self._smooth_damp(self.cx, tx, self.vcx, smooth_p, dt, max_speed=max_pan)
        self.cy, self.vcy = self._smooth_damp(self.cy, ty, self.vcy, smooth_p * 1.08, dt, max_speed=max_pan * 0.75)

        # ----- micro handheld -----
        damp = clamp((z - 1.0) / 7.0, 0.02, 0.22)
        sh = self.shake * th["shake"] * 0.07 if FX["shake"] else 0.0
        self.sway = (
            (math.sin(t * 0.2) * 0.3 + math.sin(t * 0.5) * 0.1) * damp + random.uniform(-0.03, 0.03) * sh,
            (math.cos(t * 0.17) * 0.22 + math.sin(t * 0.55) * 0.08) * damp + random.uniform(-0.03, 0.03) * sh,
        )

    def on_new_line(self):
        fx = self.th["fx"]
        self.punch = 0.35
        self.shake = 0.28
        if fx["glitch"] and FX["glitch"]:
            self.glitch = 0.08
        self.ring_req = True
        if FX["streaks"] and self.streak_img and random.random() < 0.4:
            self.streaks.append({"t0": self.t, "life": random.uniform(1.6, 2.6),
                                 "x": random.uniform(0.15, 0.85) * self.W,
                                 "vx": random.uniform(-25, 25), "peak": random.uniform(50, 100)})

    # ---------- primitif gambar (koordinat desain -> layar) ----------
    def view(self):
        z = max(0.85, self.z * (1 + 0.012 * self.punch))
        cw_, ch_ = self.DW / z, DH / z
        # kotak pandang SELALU di dalam kanvas
        self.ox = clamp(self.cx + self.sway[0] - cw_ / 2, 0.0, max(0.0, self.DW - cw_))
        self.oy = clamp(self.cy + self.sway[1] - ch_ / 2, 0.0, max(0.0, DH - ch_))
        self.zeff = z
        self.k = self.k0 * z

    def P_(self, x, y):
        return (int(round((x - self.ox) * self.k)), int(round((y - self.oy) * self.k)))

    def R(self, x, y, w, h, col, a=255):
        k = self.k
        x0 = int(math.floor((x - self.ox) * k))
        y0 = int(math.floor((y - self.oy) * k))
        x1 = int(math.ceil((x + w - self.ox) * k))
        y1 = int(math.ceil((y + h - self.oy) * k))
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.W), min(y1, self.H)
        if x1 <= x0 or y1 <= y0:
            return
        if a >= 255:
            self.screen.fill(col, (x0, y0, x1 - x0, y1 - y0))
        else:
            s = pygame.Surface((x1 - x0, y1 - y0))
            s.fill(col)
            s.set_alpha(a)
            self.screen.blit(s, (x0, y0))

    def T(self, s, x, y, kind, size, col, align="l", alpha=255):
        """Teks; y = tengah vertikal. Mengembalikan lebar dalam satuan desain."""
        if not s:
            return 0
        w = self.measure(s, kind, size)
        k = self.k
        X, Y = (x - self.ox) * k, (y - self.oy) * k
        wp, hp = w * k, size * 1.4 * k
        x_left = X - wp if align == "r" else X - wp / 2 if align == "c" else X
        if x_left > self.W or x_left + wp < -4 or Y + hp < 0 or Y - hp > self.H:
            return w
        px = max(4, int(round(size * k)))
        key = (s, col, kind, px, alpha)
        surf = self.tcache.get(key)
        if surf is None:
            surf = self.get_font(kind, px).render(s, True, col)
            if alpha < 255:
                surf.set_alpha(alpha)
            if len(self.tcache) > 2500:
                self.tcache.clear()
            self.tcache[key] = surf
        sw = surf.get_width()
        X = X - sw if align == "r" else X - sw / 2 if align == "c" else X
        self.screen.blit(surf, (int(X), int(Y - surf.get_height() / 2)))
        return w

    def line(self, x1, y1, x2, y2, col, w=1.5):
        pygame.draw.line(self.screen, col, self.P_(x1, y1), self.P_(x2, y2), max(1, int(round(w * self.k))))

    def circ(self, x, y, r, col, w=0):
        pygame.draw.circle(self.screen, col, self.P_(x, y), max(1, int(round(r * self.k))),
                           0 if w == 0 else max(1, int(round(w * self.k))))

    def poly(self, pts, col, w=0):
        pygame.draw.polygon(self.screen, col, [self.P_(*p) for p in pts],
                            0 if w == 0 else max(1, int(round(w * self.k))))

    def rect_o(self, x, y, w, h, col, lw=1.5):
        px, py = self.P_(x, y)
        pygame.draw.rect(self.screen, col, pygame.Rect(px, py, max(2, int(w * self.k)), max(2, int(h * self.k))),
                         max(1, int(round(lw * self.k))))

    def chev(self, x, y, s, col, d="r", w=1.6):
        pts = {"r": [(x - s * .4, y - s), (x + s * .6, y), (x - s * .4, y + s)],
               "l": [(x + s * .4, y - s), (x - s * .6, y), (x + s * .4, y + s)],
               "d": [(x - s, y - s * .4), (x, y + s * .6), (x + s, y - s * .4)]}[d]
        pygame.draw.lines(self.screen, col, False, [self.P_(*p) for p in pts], max(1, int(round(w * self.k))))

    def file_icon(self, x, yc, kind):
        self.R(x - 7, yc - 8, 14, 16, FILE_COL.get(kind, (150, 150, 150)))
        self.T(FILE_LBL.get(kind, ""), x, yc + 0.5, "uib", 8, (24, 24, 24), "c")

    def folder_icon(self, x, yc, opened):
        c = (230, 190, 100) if opened else (200, 160, 80)
        self.R(x - 8, yc - 7, 7, 3, c)
        self.R(x - 8, yc - 4.5, 16, 11, c)

    def icon(self, name, cx, cy, col):
        if name == "explorer":
            self.rect_o(cx - 9, cy - 11, 12, 16, col, 1.8)
            self.rect_o(cx - 3, cy - 5, 12, 16, col, 1.8)
        elif name == "search":
            self.circ(cx - 2, cy - 2, 7, col, 2)
            self.line(cx + 3, cy + 3, cx + 10, cy + 10, col, 2.4)
        elif name == "scm":
            for px_, py_ in ((cx - 6, cy - 9), (cx - 6, cy + 9), (cx + 7, cy - 3)):
                self.circ(px_, py_, 3.2, col, 1.8)
            self.line(cx - 6, cy - 6, cx - 6, cy + 6, col, 1.8)
            self.line(cx + 7, cy, cx - 6, cy + 4, col, 1.8)
        elif name == "run":
            self.poly([(cx - 6, cy - 10), (cx - 6, cy + 10), (cx + 10, cy)], col, 2)
        elif name == "ext":
            self.rect_o(cx - 10, cy - 2, 9, 9, col, 1.8)
            self.rect_o(cx - 10, cy + 8, 9, 9, col, 1.8)
            self.rect_o(cx, cy + 8, 9, 9, col, 1.8)
            self.rect_o(cx + 1, cy - 10, 9, 9, col, 1.8)
        elif name == "account":
            self.circ(cx, cy - 5, 5, col, 1.8)
            pygame.draw.arc(self.screen, col, pygame.Rect(*self.P_(cx - 10, cy + 2), int(20 * self.k), int(20 * self.k)),
                            0.0, math.pi, max(1, int(round(1.8 * self.k))))
        elif name == "gear":
            self.circ(cx, cy, 8, col, 2)
            self.circ(cx, cy, 2.5, col, 0)
            for a in range(8):
                r = a * math.pi / 4
                self.line(cx + 8 * math.cos(r), cy + 8 * math.sin(r), cx + 12 * math.cos(r), cy + 12 * math.sin(r), col, 2.2)

    # ---------- bagian-bagian interface VS Code ----------
    def draw_title(self):
        u, L, DW = self.ui, self.L, self.DW
        h = L.title_h
        self.R(0, 0, DW, h, u["title"])
        self.poly([(13, 12), (24, 6), (30, 9), (30, 23), (24, 26), (13, 20)], (36, 150, 243))
        self.poly([(13, 14), (20, 16), (13, 18)], u["title"])
        if DW >= 900:
            x = 46
            for m in ("File", "Edit", "Selection", "View", "Go", "Run", "Terminal", "Help"):
                x += self.T(m, x, h / 2, "ui", 14, u["title_fg"]) + 22
        title = f"{self.th['file']} - lirik-cine - Visual Studio Code"
        if DW >= 1150:
            bx = DW / 2 - 290
            lighter = tuple(min(255, c + 14) for c in u["title"])
            self.R(bx, 4, 580, h - 8, lighter)
            self.circ(bx + 22, h / 2 - 1, 5, u["title_fg"], 1.4)
            self.line(bx + 25, h / 2 + 2, bx + 30, h / 2 + 7, u["title_fg"], 1.6)
            self.T("lirik-cine", DW / 2, h / 2, "ui", 14, u["title_fg"], "c")
        elif DW >= 640:
            self.T(title, DW / 2, h / 2, "ui", 14, u["title_fg"], "c")
        x0 = DW - 138
        c = u["title_fg"]
        self.line(x0 + 17, h / 2, x0 + 29, h / 2, c, 1.3)
        self.rect_o(x0 + 63, h / 2 - 6, 11, 11, c, 1.3)
        self.line(x0 + 109, h / 2 - 6, x0 + 121, h / 2 + 6, c, 1.3)
        self.line(x0 + 109, h / 2 + 6, x0 + 121, h / 2 - 6, c, 1.3)

    def draw_activity(self):
        u, L = self.ui, self.L
        self.R(0, L.title_h, L.act_w, DH - L.title_h - L.status_h, u["act"])
        cx = L.act_w / 2
        for n, name in enumerate(("explorer", "search", "scm", "run", "ext")):
            yy = L.title_h + 32 + n * 54
            on = n == 0
            col = u["act_on"] if on else u["act_fg"]
            if on:
                self.R(0, yy - 26, 2.5, 52, u["act_on"])
            self.icon(name, cx, yy, col)
            if name == "scm":
                self.circ(cx + 12, yy + 11, 9, u["accent"])
                self.T(str(min(99, self.idx + 1)), cx + 12, yy + 11, "uib", 11, (255, 255, 255), "c")
        by = DH - L.status_h
        self.icon("account", cx, by - 100, u["act_fg"])
        self.icon("gear", cx, by - 44, u["act_fg"])

    def draw_sidebar(self):
        u, L, th = self.ui, self.L, self.th
        if not L.side_w:
            return
        x0, y0 = L.side_x, L.title_h
        h = DH - L.title_h - L.status_h
        fg = u["side_fg"]
        self.R(x0, y0, L.side_w, h, u["side"])
        self.R(x0 + L.side_w - 1, y0, 1, h, u["border"])
        self.T("EXPLORER", x0 + 22, y0 + 22, "ui", 12.5, fg)
        for d in range(3):
            self.circ(x0 + L.side_w - 28 + d * 7, y0 + 22, 1.4, fg)
        ry = y0 + 44
        self.chev(x0 + 14, ry + 13, 4.5, fg, "d")
        self.T("LIRIK-CINE", x0 + 28, ry + 13, "uib", 12.5, fg)
        ry += 28
        for indent, name, kind in th["tree"]:
            is_dir = kind in ("dir", "dir_open")
            sel = name == th["file"] and not is_dir
            if sel:
                self.R(x0, ry, L.side_w - 1, 27, u["side_hi"])
            ix = x0 + 14 + indent * 16
            yc = ry + 13.5
            if is_dir:
                self.chev(ix + 4, yc, 4, fg, "d" if kind == "dir_open" else "r", 1.4)
                self.folder_icon(ix + 22, yc, kind == "dir_open")
                self.T(name, ix + 38, yc, "ui", 14.5, fg)
            else:
                self.file_icon(ix + 22, yc, kind)
                self.T(name, ix + 38, yc, "ui", 14.5, u["tab_fg_on"] if sel else fg)
            ry += 27
        by = y0 + h - 3 * 27
        for n, s in enumerate(("OUTLINE", "TIMELINE", "NPM SCRIPTS")):
            yy = by + n * 27
            self.R(x0, yy, L.side_w - 1, 1, u["border"])
            self.chev(x0 + 14, yy + 14, 4.5, fg, "r")
            self.T(s, x0 + 28, yy + 14, "uib", 12.5, fg)

    def draw_tabs(self):
        u, L, th = self.ui, self.L, self.th
        y, h = L.tab_y, L.tab_h
        self.R(L.ed_x, y, L.ed_w, h, u["tab_bar"])
        x = L.ed_x
        for name in th["tabs"]:
            if x > self.DW:
                break
            on = name == th["file"]
            tw = self.measure(name, "ui", 14) + 64
            self.R(x, y, tw, h, u["tab_on"] if on else u["tab_off"])
            if on:
                self.R(x, y, tw, 2.4, u["tab_top"])
            self.R(x + tw - 1, y, 1, h, u["border"])
            self.file_icon(x + 17, y + h / 2, kind_of(name))
            self.T(name, x + 36, y + h / 2 + 1, "ui", 14, u["tab_fg_on"] if on else u["tab_fg_off"])
            cxx, cyy = x + tw - 20, y + h / 2
            if on and self.typing:                       # belum disimpan -> titik putih
                self.circ(cxx, cyy, 4.5, u["tab_fg_on"])
            elif on:                                     # tersimpan (auto save) -> tombol x
                c = u["tab_fg_on"]
                self.line(cxx - 4, cyy - 4, cxx + 4, cyy + 4, c, 1.5)
                self.line(cxx - 4, cyy + 4, cxx + 4, cyy - 4, c, 1.5)
            x += tw
        self.R(L.ed_x, y + h - 1, L.ed_w, 1, u["border"])

    def draw_crumbs(self):
        u, L, th = self.ui, self.L, self.th
        y = L.crumb_y
        self.R(L.ed_x, y, L.ed_w, L.crumb_h, u["ed"])
        x, yc, c = L.ed_x + 18, y + L.crumb_h / 2, u["crumb_fg"]
        parts = ("lirik-cine", "src", th["file"])
        for n, name in enumerate(parts):
            if n == len(parts) - 1:
                self.file_icon(x + 7, yc, kind_of(name))
                x += 22
            x += self.T(name, x, yc, "ui", 13, c)
            if n < len(parts) - 1:
                x += 10
                self.chev(x, yc, 4, c, "r", 1.2)
                x += 12

    def diag_counts(self):
        lim = self.idx + (1 if self.typed >= len(self.code[self.idx]) else 0)
        e = sum(1 for d in self.diag[:lim] if d and d[0] == "err")
        w = sum(1 for d in self.diag[:lim] if d and d[0] == "warn")
        return e, w

    def draw_panel(self):
        u, L, th = self.ui, self.L, self.th
        y0 = L.panel_y
        self.R(L.ed_x, y0, L.ed_w, L.panel_h, u["panel"])
        self.R(L.ed_x, y0, L.ed_w, 1, u["border"])
        errs, warns = self.diag_counts()
        x = L.ed_x + 22
        for name in ("PROBLEMS", "OUTPUT", "DEBUG CONSOLE", "TERMINAL", "PORTS"):
            if x > self.DW - 80:
                break
            on = name == "TERMINAL"
            w = self.T(name, x, y0 + 19, "ui", 12.5, u["tab_fg_on"] if on else u["tab_fg_off"])
            if on:
                self.R(x, y0 + 35, w, 1.8, u["accent"])
            adv = 28
            if name == "PROBLEMS" and errs + warns:
                self.circ(x + w + 14, y0 + 19, 8, u["accent"])
                self.T(str(errs + warns), x + w + 14, y0 + 19, "uib", 10.5, (255, 255, 255), "c")
                adv = 44
            x += w + adv
        tsize = int(self.mono_d * 0.8)
        rh = 25
        green, blue = (87, 166, 74), (97, 175, 239)
        dim, bright = u["side_fg"], u["tab_fg_on"]
        cmd, out = th["term"]
        prompt = [("lirik@cine", green), (":", dim), ("~/lirik-cine", blue), ("$ ", dim)]
        n = len(self.code)
        frac = clamp((self.idx + self.typed / max(1, len(self.code[self.idx]))) / max(1, n), 0, 1)
        f = int(frac * 24)
        rows = [prompt + [(cmd, bright)]] + [[(s, dim)] for s in out]
        if self.finished:
            rows.append([("OK ", green), (f"lirik selesai ({n} baris, exit code 0)", bright)])
        else:
            rows.append([("[" + "#" * f + "-" * (24 - f) + "] ", blue),
                         (f"{int(frac * 100):3d}%  baris {self.idx + 1}/{n}", dim)])
        rows.append(prompt)
        fit = max(1, int((L.panel_h - 52) / rh))
        rows = rows[-fit:]
        for r, segs in enumerate(rows):
            xx, yy = L.ed_x + 22, y0 + 56 + r * rh
            for s, col in segs:
                xx += self.T(s, xx, yy, "monor", tsize, col)
            if r == len(rows) - 1 and (int(self.t * 1.8) % 2 == 0):
                self.R(xx + 2, yy - tsize * 0.55, tsize * 0.55, tsize * 1.1, bright)

    def draw_status(self):
        u, L, th = self.ui, self.L, self.th
        y, h, DW = L.status_y, L.status_h, self.DW
        yc, fg = y + h / 2, u["status_fg"]
        self.R(0, y, DW, h, u["status"])
        self.R(0, y, 48, h, u["remote"])
        rf = u["remote_fg"]
        self.chev(16, yc, 4.5, rf, "l", 1.6)
        self.chev(30, yc, 4.5, rf, "r", 1.6)
        x = 62
        for dx_, dy_ in ((3, -5), (3, 5), (12, -2)):
            self.circ(x + dx_, yc + dy_, 2.4, fg, 1.2)
        self.line(x + 3, yc - 3, x + 3, yc + 3, fg, 1.2)
        self.line(x + 12, yc, x + 3, yc + 3, fg, 1.2)
        x += 24
        x += self.T(th["branch"] + "*", x, yc, "ui", 13, fg) + 20
        errs, warns = self.diag_counts()
        self.circ(x + 5, yc, 5.5, fg, 1.3)
        self.line(x + 3, yc - 2, x + 7, yc + 2, fg, 1.2)
        self.line(x + 3, yc + 2, x + 7, yc - 2, fg, 1.2)
        x += 16 + self.T(str(errs), x + 16, yc, "ui", 13, fg) + 14
        self.poly([(x + 5, yc - 6), (x + 11, yc + 5), (x - 1, yc + 5)], fg, 1.3)
        x += 18 + self.T(str(warns), x + 18, yc, "ui", 13, fg) + 14
        left_end = x
        xr = DW - 16
        self.icon_bell(xr - 4, yc, fg)
        xr -= 34
        items = [f"Ln {self.idx + 1}, Col {int(self.typed) + 1}", "Spaces: 2", "UTF-8", "LF", th["short"], "Prettier"]
        for s in reversed(items):
            w = self.measure(s, "ui", 13)
            if xr - w - (20 if s == "Prettier" else 0) < left_end + 10:
                break
            if s == "Prettier":
                self.T(s, xr, yc, "ui", 13, fg, "r")
                px_ = xr - w - 12
                pygame.draw.lines(self.screen, fg, False,
                                  [self.P_(px_ - 5, yc), self.P_(px_ - 2, yc + 4), self.P_(px_ + 5, yc - 4)],
                                  max(1, int(round(1.4 * self.k))))
                xr -= w + 36
            else:
                self.T(s, xr, yc, "ui", 13, fg, "r")
                xr -= w + 22

    def icon_bell(self, x, yc, col):
        self.poly([(x - 5, yc + 4), (x - 3, yc + 4), (x - 3, yc - 3), (x + 3, yc - 3), (x + 3, yc + 4), (x + 5, yc + 4),
                   (x + 3, yc - 6), (x - 3, yc - 6)], col, 1.3)
        self.line(x - 6, yc + 5, x + 6, yc + 5, col, 1.4)

    # ---------- editor ----------
    def line_surf(self, i, n, px):
        key = (i, n, px)
        hit = self.lcache.get(key)
        if hit is not None:
            return hit
        font = self.get_font("mono", px)
        parts, rem = [], n
        for text, color in self.tokens[i]:
            if rem <= 0:
                break
            piece = text[:rem]
            rem -= len(piece)
            if piece:
                parts.append(font.render(piece, True, color))
        w = sum(p.get_width() for p in parts)
        surf = pygame.Surface((max(1, w), font.get_height()), pygame.SRCALPHA)
        x = 0
        for p in parts:
            surf.blit(p, (x, 0))
            x += p.get_width()
        if len(self.lcache) > 1400:
            self.lcache.clear()
        self.lcache[key] = surf
        return surf

    def glow_of(self, surf, key):
        g = self.lcache.get(("G",) + key)
        if g is None:
            w, h = surf.get_size()
            small = pygame.transform.smoothscale(surf, (max(1, w // 5), max(1, h // 5)))
            g = pygame.transform.smoothscale(small, (w, h))
            self.lcache[("G",) + key] = g
        return g

    def draw_editor(self):
        u, L, th = self.ui, self.L, self.th
        fx = th["fx"]
        k, LH = self.k, self.LH
        self.R(L.ed_x, L.ed_y, L.ed_w, L.ed_h, u["ed"])
        clip = pygame.Rect(int((L.ed_x - self.ox) * k), int((L.ed_y - self.oy) * k),
                           int((L.ed_w - L.mm_w - 10) * k) + 1, int(L.ed_h * k) + 1).clip(self.screen.get_rect())
        self.screen.set_clip(clip)
        first = self.scr
        # quantize font size to reduce re-raster jitter during slow zoom
        raw_px = self.mono_d * k
        if k > 3.5:
            px = max(4, int(round(raw_px / 2) * 2))
        else:
            px = max(4, int(round(raw_px)))
        caret = None
        # ONLY draw lines up to current idx — never show future lyrics
        top_i = max(0, int(first) - 1)
        bot_i = min(self.idx, len(self.code) - 1)
        sxp = (L.text_x - self.ox) * k
        for i in range(top_i, bot_i + 1):
            y = L.ed_y + 6 + (i - first) * LH
            yc = y + LH / 2
            if y + LH < L.ed_y or y > L.ed_y + L.ed_h:
                continue
            cur = i == self.idx
            code = self.code[i]
            n = int(self.typed) if cur else len(code)
            if n <= 0:
                # still show line number + caret row highlight for empty current line
                if cur:
                    self.R(L.ed_x, y, L.ed_w, LH, u["line_hl"])
                    self.T(str(i + 1), L.ed_x + 16 + self.gw, yc, "monor", self.nsize, u["gut_on"], "r")
                    caret = (sxp, (yc - self.oy) * k - px * 0.5, px * 1.2)
                continue
            if cur:
                self.R(L.ed_x, y, L.ed_w, LH, u["line_hl"])
            self.T(str(i + 1), L.ed_x + 16 + self.gw, yc, "monor", self.nsize, u["gut_on"] if cur else u["gut"], "r")
            self.R(L.ed_x + 5, y + 3, 3, LH - 6, GIT_MOD if i % 6 == 5 else GIT_ADD)
            surf = self.line_surf(i, n, px)
            syp = (yc - self.oy) * k - surf.get_height() / 2
            done = n >= len(code)
            d = self.diag[i] if done else None
            wd = surf.get_width() / k
            if d:
                col = (244, 71, 71) if d[0] == "err" else (205, 158, 23)
                self.R(L.ed_x, y, L.ed_w, LH, col, 30)
                self.T(d[1], L.text_x + wd + 36, yc, "monor", int(self.mono_d * 0.85), col)
                step = max(3, int(4 * k))
                yy = int(syp + surf.get_height() * 0.92)
                pts, xx, up = [], int(sxp), 0
                while xx < sxp + surf.get_width() and len(pts) < 400:
                    pts.append((xx, yy - (int(1.6 * k) if up else 0)))
                    xx += step
                    up ^= 1
                if len(pts) > 1:
                    pygame.draw.lines(self.screen, col, False, pts, 1)
            if cur and FX["bloom"] and fx["bloom"] > 0 and n > 0:
                g = self.glow_of(surf, (i, n, px))
                g.set_alpha(int(210 * fx["bloom"]))
                self.screen.blit(g, (int(sxp), int(syp)))
            # past lines: slight soft dim only (still clearly readable — not hidden)
            if not cur:
                dist = abs(i - self.idx)
                alpha = max(165, 240 - dist * 12)
                surf.set_alpha(alpha)
            else:
                surf.set_alpha(255)
            self.screen.blit(surf, (int(sxp), int(syp)))
            if cur:
                caret = (sxp + surf.get_width(), syp, surf.get_height())
                if done and not self.typing and self.idle > 0.6 and not d and n > 0:
                    self.T(f"You, now  |  lirik: baris {i + 1}", L.text_x + wd + 36, yc, "monor",
                           int(self.mono_d * 0.85), u["gut"])
        suggest_at = None
        if caret:
            suggest_at = self.draw_caret(*caret)
        self.screen.set_clip(None)
        if suggest_at is not None:
            self.draw_suggest(*suggest_at)
        if L.mm_w:
            self.draw_minimap()
        total = max(L.vis, self.idx + 6)
        self.R(self.DW - 10, L.ed_y + L.ed_h * first / total, 9, L.ed_h * L.vis / total, (121, 121, 121), 60)

    def draw_caret(self, x, y, h):
        shape, col = self.th["cursor"]
        on = self.typing or int(self.t * 1.8) % 2 == 0
        cwp = max(3, int(self.cw * 0.62 * self.k))
        x0 = int(x) + 1
        if on:
            if shape == "block":
                pygame.draw.rect(self.screen, col, (x0, int(y + h * .06), cwp, int(h * .88)))
            elif shape == "under":
                pygame.draw.rect(self.screen, col, (x0, int(y + h * .86), int(cwp * 1.4), max(3, int(h * .1))))
            elif shape == "bar":
                pygame.draw.rect(self.screen, col, (x0, int(y + h * .06), max(2, cwp // 3), int(h * .88)))
            else:
                pygame.draw.rect(self.screen, col, (x0, int(y + h * .06), cwp, int(h * .88)), max(2, int(self.k * 1.6)))
        # return suggest anchor (screen px) while typing mid-line
        suggest = None
        if self.typing and self.typed > 1 and int(self.typed) < len(self.code[self.idx]):
            suggest = (x0, int(y + h), h)
        # efek partikel di ujung kursor
        if FX["particles"] and -50 < x < self.W + 50 and -50 < y < self.H + 50:
            fx = self.th["fx"]
            cx_, cy_ = x + cwp / 2, y + h / 2
            if self.new_chars:
                if fx["p"] == "ring":
                    self.spawn("ring", cx_, cy_, 1, 16)
                else:
                    self.spawn(fx["p"], cx_, cy_, self.new_chars)
            if self.ring_req and fx["ring"]:
                self.spawn("ring", cx_, cy_, 1, 70)
        self.new_chars = 0
        self.ring_req = False
        return suggest

    def _natural_suggestions(self, prefix, code, n):
        """Language-aware IntelliSense candidates that look like real completions."""
        pl = prefix.lower()
        th = self.th
        short = th.get("short", "")
        # tokens already typed on this line (identifiers only)
        typed = re.findall(r"[A-Za-z_$][\w$]*", code[:n])
        idents = []
        for t in typed:
            if t.lower().startswith(pl) and t != prefix and t not in idents:
                idents.append(t)
        # remaining lyric words as possible identifiers
        for w, _ in entry_words(self.entries[self.idx]):
            if w.startswith(pl) and w != pl and w not in [x.lower() for x in idents]:
                idents.append(w)
        # keyword matches
        kws = [kw for kw in th["kws"] if kw.startswith(pl) and kw != pl]
        # language-specific natural tails
        tails = {
            "JavaScript": [f"{prefix}", f"{prefix}()", f"{prefix}.map", f"{prefix}.then", f"{prefix}Async"],
            "Rust": [f"{prefix}", f"{prefix}()", f"{prefix}.unwrap()", f"{prefix}.clone()", f"&{prefix}"],
            "Haskell": [f"{prefix}", f"{prefix} xs", f"{prefix} <$>", f"{prefix} >>=", f"λ{prefix}"],
            "SQL": [f"{prefix.upper()}", f"{prefix.upper()}()", f"{prefix.upper()} AS", f"{prefix.upper()}_ID"],
            "Common Lisp": [f"{prefix}", f"({prefix}", f"{prefix}-p", f"{prefix}!", f"*{prefix}*"],
            "Elixir": [f"{prefix}", f"{prefix}()", f"{prefix}!", f":{prefix}", f"{prefix}_"],
            "Assembly": [f"{prefix}", f"{prefix}:", f"[{prefix}]", f"{prefix}, rax"],
        }.get(short, [f"{prefix}", f"{prefix}()", f"{prefix}_"])
        # merge: exact idents first, then keywords, then natural tails matching prefix
        cands = []
        for src in (idents, kws, tails):
            for c in src:
                if c not in cands and (c.lower().startswith(pl) or c.startswith(prefix)):
                    cands.append(c)
        # always keep 3–5 clean entries
        if len(cands) < 3:
            for t in tails:
                if t not in cands:
                    cands.append(t)
        return cands[:5]

    def draw_suggest(self, x, y, h):
        """IntelliSense under caret — scale matches the typing text size."""
        u = self.ui
        code = self.code[self.idx]
        n = int(self.typed)
        prefix = ""
        for ch in reversed(code[:n]):
            if ch.isalnum() or ch in "_$":
                prefix = ch + prefix
            else:
                break
        if len(prefix) < 1:
            return
        cands = self._natural_suggestions(prefix, code, n)
        # same pixel size as the code text currently on screen (+ a little larger)
        font_px = max(11, int(h * 0.78))
        font = self.get_font("mono", font_px)
        row_h = max(font_px + 6, int(h * 0.95))
        pad_x, pad_y = max(8, font_px // 2), max(4, font_px // 3)
        widths = [font.size(c)[0] for c in cands]
        bw = max(widths) + pad_x * 2 + 6
        bh = pad_y * 2 + row_h * len(cands)
        sx = int(x)
        sy = int(y + 3)
        # soft clamp: prefer on-screen but allow slight overflow (still partially visible)
        if sx + bw > self.W - 2:
            sx = max(2, self.W - bw - 2)
        if sy + bh > self.H - 2:
            sy = max(2, int(y - h - bh - 2))
        if sx < 2:
            sx = 2
        if sy < 2:
            sy = 2
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
        panel.fill((*u.get("side", (37, 37, 38)), 250))
        self.screen.blit(panel, (sx, sy))
        pygame.draw.rect(self.screen, u.get("accent", (0, 122, 204)),
                         (sx, sy, bw, bh), max(1, font_px // 10))
        for i, c in enumerate(cands):
            ry = sy + pad_y + i * row_h
            if i == 0:
                hi = pygame.Surface((max(1, bw - 2), row_h), pygame.SRCALPHA)
                hi.fill((*u.get("accent", (0, 122, 204)), 55))
                self.screen.blit(hi, (sx + 1, ry))
            col = u.get("tab_fg_on", (255, 255, 255)) if i == 0 else u.get("side_fg", (180, 180, 180))
            img = font.render(c, True, col)
            self.screen.blit(img, (sx + pad_x, ry + (row_h - img.get_height()) // 2))

    def draw_minimap(self):
        u, L = self.ui, self.L
        mx, my = L.ed_x + L.ed_w - L.mm_w, L.ed_y
        if (mx - self.ox) * self.k > self.W:
            return
        rows = int(L.ed_h // 4)
        start = max(0, self.idx - rows + 20)
        key = (self.idx, int(self.typed) // 2, start)
        if self.mm is None or self.mm[0] != key:
            surf = pygame.Surface((L.mm_w, int(L.ed_h)), pygame.SRCALPHA)
            for i in range(start, min(self.idx, start + rows) + 1):
                y, x = (i - start) * 4, 14
                rem = int(self.typed) if i == self.idx else len(self.code[i])
                for text, col in self.tokens[i]:
                    if rem <= 0 or x > L.mm_w - 8:
                        break
                    seg = min(len(text), rem)
                    rem -= seg
                    if text.strip():
                        pygame.draw.rect(surf, (*col, 170), (x, y, max(1, min(seg * 2, L.mm_w - 8 - x)), 2))
                    x += seg * 2
            self.mm = (key, surf)
        big = pygame.transform.scale(self.mm[1], (int(L.mm_w * self.k) + 1, int(L.ed_h * self.k) + 1))
        self.screen.blit(big, (int((mx - self.ox) * self.k), int((my - self.oy) * self.k)))
        self.R(mx, my + max(0.0, self.scr - start) * 4, L.mm_w, L.vis * 4, (255, 255, 255), 14)

    # ---------- partikel & efek layar ----------
    def spawn(self, kind, x, y, n=1, size=0):
        if len(self.particles) > 260:
            return
        fx, s = self.th["fx"], self.k
        for _ in range(n):
            c = random.choice(fx["pcol"])
            p = {"kind": kind, "x": x, "y": y, "t0": self.t, "col": c, "vx": 0.0, "vy": 0.0, "g": 0.0,
                 "life": 0.6, "size": 2.0 * s}
            if kind == "spark" or kind == "rainbow":
                p.update(vx=random.uniform(-40, 120) * s, vy=random.uniform(-150, -40) * s, g=420 * s,
                         life=random.uniform(0.35, 0.7), size=random.uniform(1.2, 2.4) * s)
                if kind == "rainbow":
                    p["col"] = random.choice(RAINBOW)
            elif kind == "ember":
                p.update(vx=random.uniform(-25, 40) * s, vy=random.uniform(-90, -30) * s,
                         life=random.uniform(0.7, 1.3), size=random.uniform(1.4, 3.0) * s)
            elif kind == "bytes":
                p.update(vx=random.uniform(-10, 30) * s, vy=random.uniform(-80, -25) * s,
                         life=random.uniform(0.7, 1.2), size=random.uniform(9, 14) * s,
                         ch=random.choice("0123456789ABCDEF") + random.choice("0123456789ABCDEF"))
            elif kind == "ring":
                p.update(life=0.7 if size > 30 else 0.45, size=size * s)
            self.particles.append(p)

    def draw_particles(self):
        dt, scr, alive = self.dt, self.screen, []
        for p in self.particles:
            age = self.t - p["t0"]
            if age >= p["life"]:
                continue
            a = 1.0 - age / p["life"]
            col = tuple(int(c * a) for c in p["col"])
            kind = p["kind"]
            if kind == "ring":
                r = int(p["size"] * (age / p["life"]))
                if r > 1:
                    pygame.draw.circle(scr, col, (int(p["x"]), int(p["y"])), r, max(1, int(self.k * 1.2)))
            else:
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                p["vy"] += p["g"] * dt
                if kind == "bytes":
                    img = self.get_font("monor", int(p["size"])).render(p["ch"], True, col)
                    scr.blit(img, (int(p["x"]), int(p["y"])))
                else:
                    pygame.draw.circle(scr, col, (int(p["x"]), int(p["y"])), max(1, int(p["size"] * (0.4 + 0.6 * a))))
            alive.append(p)
        self.particles = alive

    def draw_fx(self):
        th, scr, W, H = self.th, self.screen, self.W, self.H
        fs = clamp((self.zeff - 1.3) / 1.4, 0.0, 1.0)         # efek sinema memudar saat zoom out
        for s in self.streaks[:]:
            age = self.t - s["t0"]
            if age > s["life"]:
                self.streaks.remove(s)
                continue
            if fs > 0.02 and FX["streaks"]:
                img = self.streak_img
                img.set_alpha(int(math.sin(math.pi * age / s["life"]) * s["peak"] * fs))
                scr.blit(img, (int(s["x"] + s["vx"] * age) - img.get_width() // 2, -int(H * 0.25)))
        if FX["bokeh"] and fs > 0.05:
            for p in self.bokeh:
                p["y"] += p["vy"] * self.dt
                if p["y"] < -60:
                    p["y"] = H + 60
                size = int(80 * p["s"])
                img = pygame.transform.scale(self.tex[p["tex"]], (size, size))
                img.set_alpha(int(p["a"] * fs * (0.6 + 0.4 * math.sin(self.t * 0.8 + p["ph"]))))
                scr.blit(img, (int(p["x"]) - size // 2, int(p["y"]) - size // 2))
        if FX["particles"]:
            self.draw_particles()
        if self.glitch > 0 and H > 120:
            for _ in range(3):
                y = random.randint(0, H - 40)
                hh = random.randint(6, 36)
                strip = scr.subsurface((0, y, W, hh)).copy()
                scr.blit(strip, (random.randint(-18, 18), y))
        # side blur / soft focus falloff (digital cinema lens look)
        # slightly smear + darken the outer left/right zones
        side_w = max(24, int(W * 0.14))
        try:
            for side, x0 in (("L", 0), ("R", W - side_w)):
                strip = scr.subsurface((x0, 0, side_w, H)).copy()
                # cheap horizontal blur via scaled intermediate
                tiny = pygame.transform.smoothscale(strip, (max(2, side_w // 6), max(2, H // 4)))
                blur = pygame.transform.smoothscale(tiny, (side_w, H))
                # stronger blur toward the outer edge
                for i in range(4):
                    band = max(2, side_w // 4)
                    if side == "L":
                        bx = i * band
                        src = blur.subsurface((bx, 0, band, H)).copy()
                        src.set_alpha(40 + i * 35)
                        scr.blit(src, (x0 + bx, 0))
                    else:
                        bx = side_w - (i + 1) * band
                        src = blur.subsurface((max(0, bx), 0, band, H)).copy()
                        src.set_alpha(40 + i * 35)
                        scr.blit(src, (x0 + max(0, bx), 0))
        except Exception:
            pass

        # vignette (thin, stronger on sides)
        self.vig.set_alpha(int(70 + 140 * fs))
        scr.blit(self.vig, (0, 0))
        if self.scan is not None:
            self.scan.set_alpha(int(110 + 130 * fs) + random.randint(-12, 12))
            scr.blit(self.scan, (0, 0))
        amt = self.punch * th["ab"] * fs
        if FX["aberration"] and amt > 0.2:
            sh = max(1, int(amt * 5))
            base = scr.copy()
            tint = base.copy()
            tint.fill((150, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
            scr.blit(tint, (-sh, 0), special_flags=pygame.BLEND_RGB_ADD)
            base.fill((0, 0, 150), special_flags=pygame.BLEND_RGB_MULT)
            scr.blit(base, (sh, 0), special_flags=pygame.BLEND_RGB_ADD)

    def draw(self):
        self.view()
        self.screen.fill(self.ui["ed"])
        self.draw_editor()
        self.draw_sidebar()
        self.draw_activity()
        self.draw_tabs()
        self.draw_crumbs()
        self.draw_panel()
        self.draw_status()
        self.draw_title()
        self.draw_fx()
        # dutch angle / continuous roll (dreamy cinematic)
        if abs(self.roll) > 0.15:
            try:
                rot = pygame.transform.rotate(self.screen, self.roll)
                # center the rotated surface
                rw, rh = rot.get_size()
                ox = (self.W - rw) // 2
                oy = (self.H - rh) // 2
                self.screen.fill((0, 0, 0))
                self.screen.blit(rot, (ox, oy))
            except Exception:
                pass
        # cinematic motion blur (stronger when camera is moving hard)
        if self.prev_frame is not None and FX.get("bloom", True):
            speed = abs(self.vz) * 8 + abs(self.vcx) * 0.02 + abs(self.vcy) * 0.02
            blur_a = int(clamp(28 + speed * 18, 28, 55))
            self.prev_frame.set_alpha(blur_a)
            self.screen.blit(self.prev_frame, (0, 0))
        try:
            self.prev_frame = self.screen.copy()
        except Exception:
            self.prev_frame = None
        pygame.display.flip()

    # ---------- loop ----------
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return
                if e.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.screen = pygame.display.set_mode(e.size, pygame.RESIZABLE)
                    self.on_resize()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        return
                    if e.key == pygame.K_SPACE:
                        self.paused = not self.paused
                        if self.audio_ok:
                            (pygame.mixer.music.pause if self.paused else pygame.mixer.music.unpause)()
                    if e.key == pygame.K_r:
                        self.restart()
                    if e.key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
                        self.offset += 0.1 if e.key == pygame.K_RIGHTBRACKET else -0.1
                        print(f"offset sinkron: {self.offset:+.1f}s  (pakai -o {self.offset:+.1f} biar permanen)")
                    if e.key == pygame.K_f:
                        self.fullscreen = not self.fullscreen
                        flags = pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE
                        self.screen = pygame.display.set_mode((0, 0) if self.fullscreen else self.win_size, flags)
                        self.on_resize()
            self.update(dt)
            self.draw()


# ======================================================================
#  CLI
# ======================================================================
def main():
    ap = argparse.ArgumentParser(
        prog="cine.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Lirik sinematik di dalam tampilan VS Code. Baca lirik.txt (LRC, per baris/kata) + file musik.",
        epilog="\n".join(["bahasa + tema (-T):"] + [f"  -T {k}  {v['name']}" for k, v in THEMES.items()]))
    ap.add_argument("-T", "-typ", "-type", "--type", "--typ", dest="typ", type=int, default=1,
                    choices=sorted(THEMES), metavar="1-7", help="pilih bahasa + tema VS Code 1-7 (default 1)")
    ap.add_argument("-l", "--lyrics", help="path lirik (default: lirik.txt / lyrics.txt)")
    ap.add_argument("-m", "--music", help="path musik (default: otomatis cari di folder)")
    ap.add_argument("-o", "--offset", type=float, default=0.0,
                    help="geser sinkron lirik dalam detik (+ = lebih cepat)")
    ap.add_argument("--no-loop", action="store_true", help="jangan ulang otomatis (default: looping terus)")
    ap.add_argument("--fullscreen", action="store_true", help="mulai fullscreen")
    ap.add_argument("--portrait", action="store_true", help="jendela vertikal 540x960 (untuk TikTok/Reels)")
    ap.add_argument("-R", "--ratio", choices=["landscape", "portrait"], default=None,
                    help="rasio jendela: landscape (16:9) atau portrait (9:16)")
    ap.add_argument("--size", metavar="WxH", help="ukuran jendela, contoh 1920x1080")
    ap.add_argument("--no-fx", action="store_true", help="matikan efek sinema (partikel, bloom, glitch, dll)")
    args = ap.parse_args()

    if args.ratio == "portrait" or args.portrait:
        size = PORTRAIT_SIZE
    else:
        size = WINDOW_SIZE
    if args.size:
        try:
            w, h = args.size.lower().split("x")
            size = (max(320, int(w)), max(240, int(h)))
        except ValueError:
            sys.exit("--size harus berformat WxH, contoh 1280x720")
    if args.no_fx:
        for key in FX:
            FX[key] = False

    lyr = find_lyrics(args.lyrics)
    if not lyr:
        sys.exit("lirik.txt tidak ditemukan. Taruh di folder yang sama dengan cine.py "
                 "(format: [mm:ss.xx] teks) atau pakai  -l path/lirik.txt")
    entries, timed = parse_lyrics(lyr)
    if not entries:
        sys.exit(f"{lyr} kosong / tidak ada baris lirik yang terbaca.")
    music = find_music(args.music)
    if args.music and not music:
        print(f"[MUSIK] file tidak ditemukan: {args.music}")
    n_word = sum(1 for e in entries if any(t is not None for _, t in e["tok"]))
    print(f"[LIRIK] {lyr}  ({len(entries)} baris, {'dengan' if timed else 'TANPA'} timestamp"
          f"{f', {n_word} baris dengan timestamp per kata' if n_word else ''})")
    print(f"[MUSIK] {music}" if music else "[MUSIK] tidak ditemukan -> jalan tanpa suara (taruh musik.mp3 atau pakai -m)")
    if not timed:
        print("[INFO] tanpa timestamp: baris diketik dengan kecepatan tetap.")

    th = THEMES[args.typ]
    try:
        App(th, args.typ, entries, timed, music, args.offset, not args.no_loop, args.fullscreen, size).run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
