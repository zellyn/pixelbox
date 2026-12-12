"""
platformer_music.py - the music in platformer.py, written as text for music.py.

Each word is one beat. Notes are c d e f g a b, with an octave number (c5 is higher
than c3). "." keeps the note going, "-" is quiet, and k s h are drums.
Lines in a pattern play together; "order" says which patterns play, one after another.
"""

PIP_SONG = {
    "tempo": 300,
    "instruments": {"tune": "square", "bass": "triangle"},
    "patterns": {
        "main": {
            "tune":  "c5 . e5 g5 | a5 g5 e5 . | f5 . a5 f5 | e5 . c5 . | "
                     "d5 . f5 a5 | g5 f5 e5 d5 | e5 c5 d5 b4 | c5 . . - ",
            "bass":  "c3 g3 c3 g3 | a2 e3 a2 e3 | f2 c3 f2 c3 | c3 g3 c3 g3 | "
                     "d3 a3 d3 a3 | g2 d3 g2 d3 | c3 . g2 . | c3 g2 c3 - ",
            "drums": "k h s h | k h s h | k h s h | k h s h | "
                     "k h s h | k h s h | k h s h | k h s s ",
        },
        "middle": {
            "tune":  "a5 . a5 g5 | f5 . e5 . | g5 . g5 f5 | e5 . d5 . | "
                     "f5 . f5 e5 | d5 . c5 . | d5 e5 f5 d5 | g5 . . - ",
            "bass":  "f2 c3 f2 c3 | f2 c3 f2 c3 | c3 g3 c3 g3 | c3 g3 c3 g3 | "
                     "d3 a3 d3 a3 | a2 e3 a2 e3 | g2 d3 g2 d3 | g2 d3 g2 b2 ",
            "drums": "k h s h | k h s h | k h s h | k h s h | "
                     "k h s h | k h s h | k h s h | k s k s ",
        },
    },
    "order": ["main", "main", "middle", "main"],
}


# The crowd goes wild when you reach the flag. One long note on the "applause" instrument.
PIP_CHEER = {
    "tempo": 60,
    "instruments": {"crowd": "applause"},
    "patterns": {"yay": {"crowd": "c . . . . -"}},
}
