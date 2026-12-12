"""
palettes.py - famous color palettes for letter sprites. Goes with pixelbox.py.

Pixel artists often pick a small set of colors that look good together and use
only those. These are some of the best-known ones. Each is a plain dict: a letter
for each color. Use one like this:

    from palettes import PICO8
    w.sprite(10, 10, HERO, palette=PICO8, size=4)

or start a new sprite file with one:

    python3 spriteedit.py my_art.py PICO8

The letters try to make sense: k is black, w is white, r is red, and so on.
A capital letter is usually a darker version (g is green, G is dark green).
These letters are in every palette here (and in pixelbox's own colors), so a sprite
that only uses them can be drawn with any palette:  k w a r o y g b n
Run this file (python3 palettes.py) to see them all.
"""

# PICO-8, the colors of the PICO-8 fantasy console (2015). Bright and friendly.
PICO8 = {
    "k": "#000000",   # black
    "B": "#1d2b53",   # dark blue
    "U": "#7e2553",   # dark purple
    "G": "#008751",   # dark green
    "n": "#ab5236",   # brown
    "A": "#5f574f",   # dark gray
    "a": "#c2c3c7",   # light gray
    "w": "#fff1e8",   # white
    "r": "#ff004d",   # red
    "o": "#ffa300",   # orange
    "y": "#ffec27",   # yellow
    "g": "#00e436",   # green
    "b": "#29adff",   # blue
    "l": "#83769c",   # lavender
    "p": "#ff77a8",   # pink
    "s": "#ffccaa",   # peach
}

# DawnBringer 16, by the pixel artist DawnBringer (2011). Soft and earthy.
DB16 = {
    "k": "#140c1c",   # black
    "U": "#442434",   # dark plum
    "B": "#30346d",   # navy
    "A": "#4e4a4e",   # dark gray
    "n": "#854c30",   # brown
    "G": "#346524",   # dark green
    "r": "#d04648",   # red
    "e": "#757161",   # stone
    "b": "#597dce",   # blue
    "o": "#d27d2c",   # orange
    "a": "#8595a1",   # gray
    "g": "#6daa2c",   # green
    "s": "#d2aa99",   # skin
    "c": "#6dc2ca",   # sky
    "y": "#dad45e",   # yellow
    "w": "#deeed6",   # white
}

# Commodore 64, the home computer (1982). Old-school and a bit muted.
C64 = {
    "k": "#000000",   # black
    "w": "#ffffff",   # white
    "R": "#880000",   # red
    "c": "#aaffee",   # cyan
    "u": "#cc44cc",   # purple
    "G": "#00cc55",   # green
    "B": "#0000aa",   # blue
    "y": "#eeee77",   # yellow
    "o": "#dd8855",   # orange
    "n": "#664400",   # brown
    "r": "#ff7777",   # light red
    "A": "#333333",   # dark gray
    "a": "#777777",   # gray
    "g": "#aaff66",   # light green
    "b": "#0088ff",   # light blue
    "l": "#bbbbbb",   # light gray
}

# DawnBringer 32 (2012). DB16's big sister: more in-between shades.
DB32 = {
    "k": "#000000",   # black
    "K": "#222034",   # night
    "U": "#45283c",   # dark plum
    "N": "#663931",   # dark brown
    "n": "#8f563b",   # brown
    "o": "#df7126",   # orange
    "d": "#d9a066",   # tan
    "s": "#eec39a",   # skin
    "y": "#fbf236",   # yellow
    "l": "#99e550",   # lime
    "g": "#6abe30",   # green
    "t": "#37946e",   # teal
    "G": "#4b692f",   # dark green
    "e": "#524b24",   # olive brown
    "E": "#323c39",   # dark slate
    "I": "#3f3f74",   # indigo
    "B": "#306082",   # dark blue
    "b": "#5b6ee1",   # blue
    "v": "#639bff",   # light blue
    "c": "#5fcde4",   # sky
    "i": "#cbdbfc",   # ice
    "w": "#ffffff",   # white
    "a": "#9badb7",   # light gray
    "A": "#847e87",   # gray
    "h": "#696a6a",   # dark gray
    "H": "#595652",   # darker gray
    "u": "#76428a",   # purple
    "r": "#ac3232",   # red
    "m": "#d95763",   # rose
    "p": "#d77bba",   # pink
    "L": "#8f974a",   # olive
    "D": "#8a6f30",   # dark tan
}

# Endesga 32, by the pixel artist Endesga (2019). Rich, with warm shadows.
ENDESGA32 = {
    "T": "#be4a2f",   # rust
    "t": "#d77643",   # clay
    "e": "#ead4aa",   # sand
    "d": "#e4a672",   # tan
    "n": "#b86f50",   # brown
    "N": "#733e39",   # dark brown
    "U": "#3e2731",   # dark plum
    "R": "#a22633",   # dark red
    "r": "#e43b44",   # red
    "o": "#f77622",   # orange
    "Y": "#feae34",   # gold
    "y": "#fee761",   # yellow
    "g": "#63c74d",   # green
    "G": "#3e8948",   # dark green
    "h": "#265c42",   # forest
    "H": "#193c3e",   # deep forest
    "B": "#124e89",   # dark blue
    "b": "#0099db",   # blue
    "c": "#2ce8f5",   # cyan
    "w": "#ffffff",   # white
    "a": "#c0cbdc",   # light gray
    "A": "#8b9bb4",   # gray
    "q": "#5a6988",   # slate
    "Q": "#3a4466",   # dark slate
    "K": "#262b44",   # night
    "k": "#181425",   # black
    "m": "#ff0044",   # hot red
    "u": "#68386c",   # purple
    "P": "#b55088",   # plum
    "p": "#f6757a",   # pink
    "s": "#e8b796",   # skin
    "D": "#c28569",   # dark skin
}

ALL = {"PICO8": PICO8, "DB16": DB16, "C64": C64, "DB32": DB32, "ENDESGA32": ENDESGA32}


if __name__ == "__main__":                       # python3 palettes.py shows them all
    from pixelbox import Window
    w = Window(400, 260, title="Palettes", scale=2)
    while w.frame():
        w.clear("#2a2838")
        for row, (name, palette) in enumerate(ALL.items()):
            y = 10 + row * 50
            w.text(10, y, name, "white", 9)
            for i, (letter, color) in enumerate(palette.items()):
                x = 10 + i % 16 * 24
                top = y + 14 + i // 16 * 16
                w.rect(x, top, 22, 14, color)
                w.text(x + 2, top + 2, letter, "black" if sum(int(color[j:j + 2], 16)
                       for j in (1, 3, 5)) > 380 else "white", 8)
