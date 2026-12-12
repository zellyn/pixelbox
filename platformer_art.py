"""
platformer_art.py - every picture in platformer.py.

Each picture is a list of strings: one letter for each pixel.
"." means see-through. The letters are colors, listed in PALETTE.

Change a letter and you change the picture. Change a color in PALETTE
and everything using that letter changes. Animations are lists of
pictures that the game shows one after another.
"""

PALETTE = {
    "k": "#24203a",    # outlines
    "w": "#fff8ec",    # white
    "a": "#a7a5bd",    # light gray
    "A": "#625f7c",    # dark gray
    "o": "#ff9a3c",    # Pip's orange
    "O": "#d9602b",    # Pip's shadow
    "p": "#ff8ec2",    # pink
    "b": "#4a8cff",    # scarf blue
    "B": "#2d5bbd",    # scarf shadow
    "y": "#ffe066",    # yellow
    "Y": "#f0a830",    # gold
    "g": "#a6e35d",    # light grass
    "G": "#56b848",    # grass
    "h": "#2f7d44",    # dark grass
    "d": "#c98a4d",    # dirt
    "D": "#94562f",    # dark dirt
    "e": "#5e3524",    # darkest dirt
    "n": "#8a5a34",    # tree bark
    "N": "#5c3a20",    # dark bark
    "u": "#a77bff",    # beetle purple
    "U": "#6a45c9",    # beetle shadow
    "r": "#ee4d4d",    # red
    "c": "#d4e8ff",    # cloud shadow
    "i": "#c8f0ff",    # foam
    "v": "#4aa8f0",    # water
    "V": "#2f78c8",    # deep water
}


# ----------------------------------------------------------------------
# Pip, our hero. Pip faces right; the game flips the picture to face left.
PIP_IDLE = [    # standing still: 2 frames, the leaf sways
    [
        ".......gG.......",
        "......gGh.......",
        "........h.......",
        ".....kkkkkk.....",
        "....kooooook....",
        "...kooooooook...",
        "..koooooowwook..",
        "..koooooowkook..",
        "..kOooooowkook..",
        "..kOooooooopok..",
        ".Bkbbbbbbbbbbk..",
        "BBkOOooooooOOk..",
        "...kOOooooOOk...",
        "....kkkkkkkk....",
        "....kOk..kOk....",
        "....kkk..kkk....",
    ],
    [
        "........gG......",
        ".......gGh......",
        "........h.......",
        ".....kkkkkk.....",
        "....kooooook....",
        "...kooooooook...",
        "..koooooowwook..",
        "..koooooowkook..",
        "..kOooooowkook..",
        "..kOooooooopok..",
        ".Bkbbbbbbbbbbk..",
        "BBkOOooooooOOk..",
        "...kOOooooOOk...",
        "....kkkkkkkk....",
        "....kOk..kOk....",
        "....kkk..kkk....",
    ],
]

PIP_RUN = [    # running: 4 frames
    [
        "....gG..........",
        ".....gGh........",
        ".......h........",
        ".....kkkkkk.....",
        "....kooooook....",
        "...kooooooook...",
        "..koooooowwook..",
        "..koooooowkook..",
        "..kOooooowkook..",
        "B.kOooooooopok..",
        ".Bkbbbbbbbbbbk..",
        "..kOOooooooOOk..",
        "...kOOooooOOk...",
        "....kkkkkkkk....",
        "...kOk....kOk...",
        "...kkk....kkk...",
    ],
    [
        "....gG..........",
        ".....gGh........",
        ".......h........",
        ".....kkkkkk.....",
        "....kooooook....",
        "...kooooooook...",
        "..koooooowwook..",
        "..koooooowkook..",
        "..kOooooowkook..",
        "..kOooooooopok..",
        ".Bkbbbbbbbbbbk..",
        "BBkOOooooooOOk..",
        "...kOOooooOOk...",
        "....kkkkkkkk....",
        ".....kOOOOk.....",
        ".....kkkkkk.....",
    ],
    [
        "....gG..........",
        ".....gGh........",
        ".......h........",
        ".....kkkkkk.....",
        "....kooooook....",
        "...kooooooook...",
        "..koooooowwook..",
        "..koooooowkook..",
        "..kOooooowkook..",
        "B.kOooooooopok..",
        ".Bkbbbbbbbbbbk..",
        "..kOOooooooOOk..",
        "...kOOooooOOk...",
        "....kkkkkkkk....",
        "..kOk......kOk..",
        "..kkk......kkk..",
    ],
    [
        "....gG..........",
        ".....gGh........",
        ".......h........",
        ".....kkkkkk.....",
        "....kooooook....",
        "...kooooooook...",
        "..koooooowwook..",
        "..koooooowkook..",
        "..kOooooowkook..",
        "..kOooooooopok..",
        ".Bkbbbbbbbbbbk..",
        "BBkOOooooooOOk..",
        "...kOOooooOOk...",
        "....kkkkkkkk....",
        ".....kOOOOk.....",
        ".....kkkkkk.....",
    ],
]

# going up
PIP_JUMP = [
    "....gG..........",
    ".....gGh........",
    ".......h........",
    ".....kkkkkk.....",
    "....kooooook....",
    "...kooooooook...",
    "..koooooowwook..",
    "..koooooowkook..",
    "..kOooooowkook..",
    "B.kOooooooopok..",
    ".Bkbbbbbbbbbbk..",
    "..kOOooooooOOk..",
    "...kOOooooOOk...",
    "....kkkkkkkk....",
    "..kOk......kOk..",
    "..kkk......kkk..",
]

# coming down
PIP_FALL = [
    "........g.......",
    ".......Gg.......",
    "........h.......",
    ".....kkkkkk.....",
    "....kooooook....",
    "...kooooooook...",
    "..koooooowwook..",
    "..koooooowkook..",
    "..kOooooowkook..",
    "..kOooooooopok..",
    ".Bkbbbbbbbbbbk..",
    "BBkOOooooooOOk..",
    "...kOOooooOOk...",
    "....kkkkkkkk....",
    ".....kOOOOk.....",
    ".....kkkkkk.....",
]


# ----------------------------------------------------------------------
# Grumble beetles. Jump on them!
BEETLE_WALK = [    # 2 frames: watch the legs
    [
        "...k....k.......",
        "....k..k........",
        "....kkkkkkkk....",
        "...kuuwwuuuuk...",
        "..kuuwuuuuuuuk..",
        ".kuuuuuuuuuuuuk.",
        ".kuuuuuUuuuuuuk.",
        ".kUUUUUUUUUUUUk.",
        ".kwkUUUUUUUUUUk.",
        "..kUUUUUUUUUUk..",
        "...k..k..k..k...",
        "..k..k..k..k....",
    ],
    [
        "...k....k.......",
        "....k..k........",
        "....kkkkkkkk....",
        "...kuuwwuuuuk...",
        "..kuuwuuuuuuuk..",
        ".kuuuuuuuuuuuuk.",
        ".kuuuuuUuuuuuuk.",
        ".kUUUUUUUUUUUUk.",
        ".kwkUUUUUUUUUUk.",
        "..kUUUUUUUUUUk..",
        "...k..k..k..k...",
        "....k..k..k..k..",
    ],
]

# after you jump on one
BEETLE_SQUASHED = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    ".kkkkkkkkkkkkkk.",
    ".kuuuwUUUUUUUUk.",
    ".kUUUUUUUUUUUUk.",
    "..kkkkkkkkkkkk..",
]


# ----------------------------------------------------------------------
# Things to collect
COIN = [    # 4 frames: it spins
    [
        "..kkkk..",
        ".kwyyyk.",
        "kwyyYyyk",
        "kyyyYyyk",
        "kyyyYyyk",
        "kyyyYYYk",
        ".kYYYYk.",
        "..kkkk..",
    ],
    [
        "...kk...",
        "..kwyk..",
        "..kyYk..",
        "..kyYk..",
        "..kyYk..",
        "..kyYk..",
        "..kYYk..",
        "...kk...",
    ],
    [
        "...kk...",
        "...ky...",
        "...ky...",
        "...ky...",
        "...ky...",
        "...ky...",
        "...kY...",
        "...kk...",
    ],
    [
        "...kk...",
        "..kwyk..",
        "..kyYk..",
        "..kyYk..",
        "..kyYk..",
        "..kyYk..",
        "..kYYk..",
        "...kk...",
    ],
]


# ----------------------------------------------------------------------
# The ground. The game picks GRASS_TOP or DIRT for each # in the level.
GRASS_TOP = [
    ".g...g.g...g..g.",
    "gGg.gGgGg.gGg.gG",
    "ggGgggggGggggGgg",
    "GggggggGggggGggg",
    "GGhGGGGhGGGhGGGG",
    "hddhdddhddhddhdd",
    "dddDddddddDddddd",
    "dddddddDdddddddd",
    "dDdddddddddDDddd",
    "dddddddddddDdddd",
    "ddddDddddddddddd",
    "ddddddaadddddddd",
    "ddddddAAdddddddd",
    "ddDddddddddddddd",
    "ddddddddddddDddd",
    "dddddddddddddddd",
]

DIRT = [
    "dddddDdddddddddd",
    "dddddddddddddddd",
    "ddddddddddddDddd",
    "ddDddddddddddddd",
    "dddddddddddddddd",
    "ddddddddDddddddd",
    "dddddddddddddddd",
    "dddaaddddddddddd",
    "dddAAddddddDdddd",
    "dddddddddddddddd",
    "dddddddddddddDdd",
    "ddddddDddddddddd",
    "dddddddddddddddd",
    "dDdddddddddddddd",
    "ddddddddddDddddd",
    "dddddddddddddddd",
]

# the = blocks floating in the air
PLATFORM = [
    ".g...g.g...g..g.",
    "gGg.gGgGg.gGg.gG",
    "ggGgggggGggggGgg",
    "GggggggGggggGggg",
    "GGhGGGGhGGGhGGGG",
    "hddhdddhddhddhdd",
    "dddDddddddDddddd",
    "dddddddDdddddddd",
    "dDdddddddddDDddd",
    "dddddddddddDdddd",
    "ddddDddddddddddd",
    "ddddddaadddddddd",
    "ddddddAAdddddddd",
    "DddddddddddddddD",
    ".DDDDDDDDDDDDDD.",
    "..eeeeeeeeeeee..",
]


# ----------------------------------------------------------------------
# Decorations: you can walk in front of these
FLOWER = [    # 2 frames, swaying in the wind
    [
        "..p.p...",
        ".ppypp..",
        "..p.p...",
        "...G....",
        ".g.G....",
        "..gG....",
        "...G....",
        "...G....",
    ],
    [
        "...p.p..",
        "..ppypp.",
        "...p.p..",
        "...G....",
        ".g.G....",
        "..gG....",
        "...G....",
        "...G....",
    ],
]

TUFT = [
    ".g...g..",
    ".Gg.gG..",
    "GGgGgG..",
]

BUSH = [
    ".......gggg..gggg.......",
    ".....ggggggGGgggggg.....",
    "...gggGGGGGGGGGGGGggg...",
    "..GGGGGGGGGGGGGGGGGGGG..",
    ".GGGGGGGGGGGGGGGGGGGGGG.",
    ".GGGGhGGGGGGGGGGGGhGGGG.",
    ".GGGGGGGGGGGGGGGGGGGGGG.",
    ".hhhGGGGGGGGGGGGGGGGhhh.",
    "..hhhhhhhhhhhhhhhhhhhh..",
    "...hhhhhhhhhhhhhhhhhh...",
]

TREE = [
    ".........hhhhhh.........",
    "......hhhGGGGGGhhh......",
    "....hhGGGGggggGGGGhh....",
    "...hGGGGGggggggGGGGGh...",
    "..hGGGGGggggggggGGGGGh..",
    ".hGGGGGGggggGGgggGGGGGh.",
    ".hGGGGGGGggGGGGggGGGGGh.",
    "hGGGGGGGGGGGGGGGGGGGGGGh",
    "hGGGGhhGGGGGGGGGGhhGGGGh",
    "hGGGGGGGGGGGGGGGGGGGGGGh",
    "hGGgggGGGGGGGGGGGGggGGGh",
    "hGGGGGGGGGGGGGGGGGGGGGGh",
    ".hGGGGGGGhhGGGGGGGGGGh..",
    ".hGGGGGGGGGGGGGGGGGGGGh.",
    "..hhhhGGGGGGGGGGGGhhhh..",
    "...hhhhhhhhhhhhhhhhhh...",
    "......hhhh.NN.hhhh......",
    "..........NnnN..........",
    "..........NnnN..........",
    "..........NnnN..........",
    "..........NnNN..........",
    "..........NnnN..........",
    "..........NnnN..........",
    "..........NNnN..........",
    "..........NnnN..........",
    ".........NNnnNN.........",
    "........NNnnnnNN........",
    ".......NNNNNNNNNN.......",
]

CLOUD_BIG = [
    "............wwwwww..............",
    "..........wwwwwwwwww............",
    ".....wwww.wwwwwwwwwwww..........",
    "...wwwwwwwwwwwwwwwwwwwww........",
    "..wwwwwwwwwwwwwwwwwwwwwwww......",
    ".wwwwwwwwwwwwwwwwwwwwwwwwwwww...",
    ".wwwwwwwwwwwwwwwwwwwwwwwwwwwwww.",
    ".wwwwwwwwwwwwwwwwwwwwwwwwwwwwww.",
    ".ccccwwwwwwwwwwwwwwwwwwwwwwcccc.",
    "..cccccccccccccccccccccccccccc..",
    "....cccccccccccccccccccccccc....",
]

CLOUD_SMALL = [
    "......wwwwww........",
    "...www.wwwwwwww.....",
    "..wwwwwwwwwwwwwww...",
    ".wwwwwwwwwwwwwwwwww.",
    "wwwwwwwwwwwwwwwwwwww",
    ".ccwwwwwwwwwwwwwwcc.",
    "..cccccccccccccccc..",
    ".....cccccccccc.....",
]

FLAG = [    # the finish line: 2 frames, waving
    [
        "..yy............",
        "..aArrrrrrrrr...",
        "..aArrrrrrrrrr..",
        "..aArrrwwwrrrr..",
        "..aArrwwwwwrrr..",
        "..aArrrwwwrrrr..",
        "..aArrrrrrrrrr..",
        "..aArrrrrrrrr...",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        ".aaaa...........",
        "AAAAAA..........",
        "kkkkkk..........",
    ],
    [
        "..yy............",
        "..aArrrrrrrr....",
        "..aArrrrrrrrrr..",
        "..aArrrwwwrrrr..",
        "..aArrwwwwwrrr..",
        "..aArrrwwwrrrr..",
        "..aArrrrrrrrr...",
        "..aArrrrrrrrrr..",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        "..aA............",
        ".aaaa...........",
        "AAAAAA..........",
        "kkkkkk..........",
    ],
]


# ----------------------------------------------------------------------
# Water at the bottom of holes
WATER = [    # 2 frames: little waves
    [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        ".iii.....iii....",
        "iiiiivvviiiiivvv",
        "vvvvvvvvvvvvvvvv",
        "vvvivvvvvvvivvvv",
        "vvvvvvvvvvvvvvvv",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
    ],
    [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        ".....iii.....iii",
        "vvviiiiivvviiiii",
        "vvvvvvvvvvvvvvvv",
        "vvvvvvvivvvvvvvi",
        "vvvvvvvvvvvvvvvv",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
        "VVVVVVVVVVVVVVVV",
    ],
]

# under the waves
WATER_DEEP = [
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
    "VVVVVVVVVVVVVVVV",
]
