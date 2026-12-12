"""
music.py - write songs as text, and play them. Goes with pixelbox.py.

    import music
    music.play("c d e f g . . -")              # a quick tune

Each word is one beat:
    c d e f g a b       notes (middle octave)
    c5  g3              a number picks the octave: higher numbers are higher notes
    c#  eb  f#5         # makes a note a bit higher (sharp), b a bit lower (flat)
    .                   keep the last note going one more beat
    -                   silence for one beat
    k  s  h             drums: kick, snare, hi-hat
    |                   a bar line, just to help you read. It does nothing.

A whole song has patterns (lines that play together) and an order:

    SONG = {
        "tempo": 200,                            # beats per minute
        "instruments": {"tune": "square", "bass": "triangle"},
        "patterns": {
            "verse": {
                "tune":  "c e g e | c e g e | d f a f | g . . - ",
                "bass":  "c3 . . . | c3 . . . | d3 . . . | g2 . . . ",
                "drums": "k h s h | k h s h | k h s h | k k s - ",
            },
        },
        "order": ["verse", "verse"],
    }
    music.play(SONG, loop=True)      # loop=True starts again at the end
    music.stop()
    music.playing()                  # True while a song is playing

Instruments: square, triangle, sine, piano, bell. A line with no instrument is square.
Drum letters work in any line.

MIDI INSTRUMENTS: the Mac also has a built-in orchestra of 128 instruments, like
"trumpet", "choir", "banjo" or "steel drums", and some silly ones: "helicopter",
"applause", "bird", "telephone", "seashore", "gunshot". print(music.MIDI_INSTRUMENTS)
lists them all. If any line in a song uses one, the whole song plays on the orchestra,
and the drum letters play real drums.
"""
import array
import ctypes
import io
import math
import random
import threading
import wave

import pixelbox
from pixelbox import _msg, _cls, c_bool, c_char_p, c_float, c_ulong

INSTRUMENTS = ("square", "triangle", "sine", "piano", "bell")
RATE = 22050                                  # samples per second
NOTES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
DRUMS = {"k": "kick", "s": "snare", "h": "hat"}

# The General MIDI instruments, in their standard order (so "trumpet" is number 56).
MIDI_INSTRUMENTS = (
    "grand piano, bright piano, electric grand, honky tonk, electric piano, electric piano 2, "
    "harpsichord, clavinet, celesta, glockenspiel, music box, vibraphone, marimba, xylophone, "
    "tubular bells, dulcimer, organ, percussive organ, rock organ, church organ, reed organ, "
    "accordion, harmonica, tango accordion, nylon guitar, steel guitar, jazz guitar, "
    "clean guitar, muted guitar, overdrive guitar, distortion guitar, guitar harmonics, "
    "acoustic bass, fingered bass, picked bass, fretless bass, slap bass, slap bass 2, "
    "synth bass, synth bass 2, violin, viola, cello, contrabass, tremolo strings, pizzicato, "
    "harp, timpani, strings, slow strings, synth strings, synth strings 2, choir, voice oohs, "
    "synth voice, orchestra hit, trumpet, trombone, tuba, muted trumpet, french horn, brass, "
    "synth brass, synth brass 2, soprano sax, alto sax, tenor sax, baritone sax, oboe, "
    "english horn, bassoon, clarinet, piccolo, flute, recorder, pan flute, bottle, shakuhachi, "
    "whistle, ocarina, square lead, saw lead, calliope, chiff, charang, voice lead, fifths, "
    "bass lead, new age pad, warm pad, polysynth, space choir, bowed glass, metal pad, "
    "halo pad, sweep pad, rain, soundtrack, crystal, atmosphere, brightness, goblins, echoes, "
    "sci-fi, sitar, banjo, shamisen, koto, kalimba, bagpipe, fiddle, shanai, tinkle bell, "
    "agogo, steel drums, woodblock, taiko drum, melodic tom, synth drum, reverse cymbal, "
    "guitar fret noise, breath noise, seashore, bird, telephone, helicopter, applause, gunshot"
).split(", ")
# Our own instruments, when a song plays on the orchestra
_MIDI_FOR_OURS = {"square": 80, "triangle": 74, "sine": 73, "piano": 0, "bell": 9}
_MIDI_DRUMS = {"kick": 36, "snare": 38, "hat": 42}

_lock = threading.Lock()
_now_playing = None                           # the NSSound playing right now
_wanted = 0                                   # goes up each time play() or stop() is called
_cache = {}


# ------------------------------------------------------------------ reading a song

def _read_line(text, where):
    """Turn "c e . g3 -" into a list of [beat, length, what] events."""
    events, beat = [], 0
    for word in text.split():
        if word == "|":
            continue
        if word == ".":
            if events and events[-1][0] + events[-1][1] == beat:
                events[-1][1] += 1           # stretch the note before
        elif word == "-":
            pass
        elif word in DRUMS:
            events.append([beat, 1, DRUMS[word]])
        else:
            events.append([beat, 1, _frequency(word, where)])
        beat += 1
    return events, beat


def _frequency(word, where):
    w = word.lower()
    if w[:1] not in NOTES:
        raise ValueError('%s: I don\'t know "%s". Notes are c d e f g a b (like c5 or f#), '
                         '"." holds a note, "-" is a rest, and k s h are drums.' % (where, word))
    semitone, rest = NOTES[w[0]], w[1:]
    if rest[:1] == "#":
        semitone, rest = semitone + 1, rest[1:]
    elif rest[:1] == "b":
        semitone, rest = semitone - 1, rest[1:]
    if rest == "":
        octave = 4
    elif rest.isdigit() and len(rest) == 1:
        octave = int(rest)
    else:
        raise ValueError('%s: I don\'t know "%s". Write the octave as one number after '
                         'the note, like c5 or f#3.' % (where, word))
    midi = 12 * (octave + 1) + semitone
    return 440 * 2 ** ((midi - 69) / 12)


def _read_song(song):
    """Any kind of song -> (seconds per beat, total beats, list of (instrument, events))."""
    if isinstance(song, str):
        song = {"patterns": {"tune": {"tune": song}}}
    elif "patterns" not in song:                    # just one pattern: {"tune": ..., "bass": ...}
        song = {"patterns": {"song": song}}
    patterns = song["patterns"]
    order = song.get("order", list(patterns))
    instruments = song.get("instruments", {})
    for line, instrument in instruments.items():
        if instrument not in INSTRUMENTS and instrument not in MIDI_INSTRUMENTS:
            raise ValueError('"%s" has instrument "%s". Try one of: %s, or one of the '
                             'MIDI instruments, like "trumpet" (print(music.MIDI_INSTRUMENTS) '
                             'lists them)' % (line, instrument, " ".join(INSTRUMENTS)))
    beat_seconds = 60 / song.get("tempo", 200)
    voices, start = {}, 0
    for name in order:
        if name not in patterns:
            raise ValueError('the order has "%s" but there\'s no pattern called that. '
                             'The patterns are: %s' % (name, " ".join(patterns)))
        length = 0
        for line, text in patterns[name].items():
            events, beats = _read_line(text, 'pattern "%s", line "%s"' % (name, line))
            voices.setdefault(line, []).extend([b + start, n, what] for b, n, what in events)
            length = max(length, beats)
        start += length                              # shorter lines just wait for the longest
    return beat_seconds, start, [(instruments.get(line, "square"), events)
                                 for line, events in voices.items()]


# ------------------------------------------------------------------ making the sound

def _note(instrument, frequency, seconds):
    """The samples for one note, from -1 to 1."""
    count = int(RATE * seconds)
    step = frequency / RATE
    if instrument == "square":
        wave_ = [0.5 if (i * step) % 1 < 0.5 else -0.5 for i in range(count)]
    elif instrument == "triangle":
        wave_ = [2 * abs((i * step) % 1 - 0.5) - 0.5 for i in range(count)]
    elif instrument == "sine":
        k = 2 * math.pi * step
        wave_ = [0.8 * math.sin(k * i) for i in range(count)]
    elif instrument == "piano":                      # fades away, with a bit of sparkle
        k, d = 2 * math.pi * step, -4.0 / RATE
        wave_ = [(0.7 * math.sin(k * i) + 0.25 * math.sin(2 * k * i)) * math.exp(d * i)
                 for i in range(count)]
    else:                                            # bell: rings, with a high overtone
        k, d = 2 * math.pi * step, -3.0 / RATE
        wave_ = [(0.6 * math.sin(k * i) + 0.3 * math.sin(3.01 * k * i)) * math.exp(d * i)
                 for i in range(count)]
    attack, release = int(RATE * 0.005), int(RATE * 0.02)   # soft edges, so no clicks
    for i in range(min(attack, count)):
        wave_[i] *= i / attack
    for i in range(min(release, count)):
        wave_[count - 1 - i] *= i / release
    return wave_


def _drum(kind):
    if kind == "kick":                               # a quick drop in pitch: thump
        count, phase, out = int(RATE * 0.15), 0.0, []
        for i in range(count):
            phase += (160 * math.exp(-i / (RATE * 0.03)) + 45) / RATE
            out.append(math.sin(2 * math.pi * phase) * math.exp(-i / (RATE * 0.05)))
        return out
    if kind == "snare":                              # a burst of hiss
        count = int(RATE * 0.12)
        return [(random.uniform(-0.6, 0.6) + 0.3 * math.sin(i * 2 * math.pi * 190 / RATE))
                * math.exp(-i / (RATE * 0.035)) for i in range(count)]
    count, last, out = int(RATE * 0.04), 0.0, []     # hat: a tiny, bright tick
    for i in range(count):
        r = random.uniform(-1, 1)
        out.append((r - last) * 0.25 * math.exp(-i / (RATE * 0.01)))
        last = r
    return out


def _render(song):
    beat_seconds, beats, voices = _read_song(song)
    total = int(RATE * beat_seconds * beats) + 1
    mix = [0.0] * total
    volume = 0.9 / max(1, len(voices)) ** 0.5
    memo = {}
    for instrument, events in voices:
        for beat, length, what in events:
            key = (instrument, what, length) if not isinstance(what, str) else what
            if key not in memo:
                if isinstance(what, str):
                    memo[key] = _drum(what)
                else:
                    seconds = beat_seconds * length - 0.02   # a tiny gap between notes
                    if instrument in ("piano", "bell"):
                        seconds = beat_seconds * length       # these fade by themselves
                    memo[key] = _note(instrument, what, max(0.02, seconds))
            samples = memo[key]
            at = int(RATE * beat_seconds * beat)
            end = min(total, at + len(samples))
            for i in range(at, end):
                mix[i] += samples[i - at] * volume
    loudest = max(1.0, max(abs(v) for v in mix))
    pcm = array.array("h", [int(32000 * v / loudest) for v in mix])
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(pcm.tobytes())
    return buffer.getvalue()


def _sound_from(data):
    nsdata = _msg(_cls("NSData"), "dataWithBytes:length:", data, len(data),
                  argtypes=[c_char_p, c_ulong])
    return _msg(_msg(_cls("NSSound"), "alloc"), "initWithData:", nsdata)


# ------------------------------------------------------------------ the orchestra (MIDI)
# macOS's AudioToolbox can play a "sequence" of MIDI notes with its built-in instruments.

class _MIDINote(ctypes.Structure):
    _fields_ = [("channel", ctypes.c_uint8), ("note", ctypes.c_uint8),
                ("velocity", ctypes.c_uint8), ("release", ctypes.c_uint8),
                ("duration", ctypes.c_float)]


class _MIDIChannel(ctypes.Structure):
    _fields_ = [("status", ctypes.c_uint8), ("data1", ctypes.c_uint8),
                ("data2", ctypes.c_uint8), ("reserved", ctypes.c_uint8)]


class _LoopInfo(ctypes.Structure):
    _fields_ = [("duration", ctypes.c_double), ("loops", ctypes.c_int32)]


_toolbox = None


def _audio_toolbox():
    global _toolbox
    if _toolbox is None:
        t = ctypes.CDLL("/System/Library/Frameworks/AudioToolbox.framework/AudioToolbox")
        P, D = ctypes.c_void_p, ctypes.c_double
        t.MusicTrackNewMIDINoteEvent.argtypes = [P, D, ctypes.POINTER(_MIDINote)]
        t.MusicTrackNewMIDIChannelEvent.argtypes = [P, D, ctypes.POINTER(_MIDIChannel)]
        t.MusicTrackNewExtendedTempoEvent.argtypes = [P, D, D]
        t.MusicTrackSetProperty.argtypes = [P, ctypes.c_uint32, P, ctypes.c_uint32]
        for name in ("MusicSequenceNewTrack", "MusicSequenceGetTempoTrack",
                     "MusicPlayerSetSequence", "MusicPlayerGetTime", "MusicPlayerIsPlaying"):
            getattr(t, name).argtypes = [P, P]
        for name in ("MusicPlayerPreroll", "MusicPlayerStart", "MusicPlayerStop",
                     "DisposeMusicPlayer", "DisposeMusicSequence"):
            getattr(t, name).argtypes = [P]
        _toolbox = t
    return _toolbox


def _check(result, what):
    if result != 0:
        raise RuntimeError("the Mac's music player said no (%s, error %d)" % (what, result))


def _uses_orchestra(voices):
    return any(instrument in MIDI_INSTRUMENTS for instrument, events in voices)


def _make_orchestra_player(song, loop, volume):
    """Build a MIDI sequence from the song and get a player ready. Returns (player, beats)."""
    t = _audio_toolbox()
    beat_seconds, beats, voices = _read_song(song)
    sequence = ctypes.c_void_p()
    _check(t.NewMusicSequence(ctypes.byref(sequence)), "new sequence")
    tempo = ctypes.c_void_p()
    _check(t.MusicSequenceGetTempoTrack(sequence, ctypes.byref(tempo)), "tempo track")
    _check(t.MusicTrackNewExtendedTempoEvent(tempo, 0.0, 60 / beat_seconds), "tempo")
    velocity = max(1, min(127, int(200 * volume)))
    channels = [c for c in range(16) if c != 9]          # channel 10 (9 here) is for drums
    for n, (instrument, events) in enumerate(voices):
        track = ctypes.c_void_p()
        _check(t.MusicSequenceNewTrack(sequence, ctypes.byref(track)), "new track")
        channel = channels[n % len(channels)]
        program = (MIDI_INSTRUMENTS.index(instrument) if instrument in MIDI_INSTRUMENTS
                   else _MIDI_FOR_OURS[instrument])
        t.MusicTrackNewMIDIChannelEvent(track, 0.0, ctypes.byref(
            _MIDIChannel(0xC0 | channel, program, 0, 0)))  # "program change": pick instrument
        for beat, length, what in events:
            if isinstance(what, str):
                note = _MIDINote(9, _MIDI_DRUMS[what], velocity, 0, 0.5)
            else:
                number = int(round(69 + 12 * math.log2(what / 440)))
                note = _MIDINote(channel, number, velocity, 0, length * 0.95)
            _check(t.MusicTrackNewMIDINoteEvent(track, float(beat), ctypes.byref(note)), "note")
        if loop:
            length_ = ctypes.c_double(beats)
            t.MusicTrackSetProperty(track, 5, ctypes.byref(length_), 8)   # track length
            info = _LoopInfo(beats, 0)                                     # 0: loop forever
            t.MusicTrackSetProperty(track, 0, ctypes.byref(info), ctypes.sizeof(info))
    player = ctypes.c_void_p()
    _check(t.NewMusicPlayer(ctypes.byref(player)), "new player")
    _check(t.MusicPlayerSetSequence(player, sequence), "set sequence")
    _check(t.MusicPlayerPreroll(player), "get ready")    # the first time loads the instruments
    return player, sequence, beats


class _Orchestra:
    """A playing MIDI song, with the same stop() and playing() as an NSSound."""
    def __init__(self, player, sequence, beats, loop):
        self.player, self.sequence, self.beats, self.loop = player, sequence, beats, loop

    def stop(self):
        t = _audio_toolbox()
        t.MusicPlayerStop(self.player)
        t.DisposeMusicPlayer(self.player)
        t.DisposeMusicSequence(self.sequence)

    def playing(self):
        if self.loop:
            return True
        now = ctypes.c_double()
        _audio_toolbox().MusicPlayerGetTime(self.player, ctypes.byref(now))
        return now.value < self.beats + 1


# ------------------------------------------------------------------ playing

def play(song, loop=False, volume=0.5):
    """Start playing a song (it stops any song already playing).
    The song can be a string of notes, or a dict with patterns and an order."""
    global _wanted
    _read_song(song)                       # check for mistakes now, so errors show right away
    with _lock:
        _wanted += 1
        ticket = _wanted
    key = repr(song)
    threading.Thread(target=_start, args=(song, key, loop, volume, ticket), daemon=True).start()


def _start(song, key, loop, volume, ticket):
    global _now_playing
    if _uses_orchestra(_read_song(song)[2]):
        player, sequence, beats = _make_orchestra_player(song, loop, volume)
        with _lock:
            if ticket != _wanted:
                _Orchestra(player, sequence, beats, loop).stop()
                return
            _stop_now()
            _check(_audio_toolbox().MusicPlayerStart(player), "start")
            _now_playing = _Orchestra(player, sequence, beats, loop)
        return
    pool = _msg(_cls("NSAutoreleasePool"), "new")
    if key not in _cache:                  # making a song takes a moment; do it once
        _cache[key] = _sound_from(_render(song))
    snd = _cache[key]
    with _lock:
        if ticket != _wanted:              # stop() or another play() came along meanwhile
            _msg(pool, "drain", restype=None)
            return
        _stop_now()
        _msg(snd, "setLoops:", bool(loop), restype=None, argtypes=[c_bool])
        _msg(snd, "setVolume:", float(volume), restype=None, argtypes=[c_float])
        _msg(snd, "play", restype=c_bool, argtypes=[])
        _now_playing = snd
    _msg(pool, "drain", restype=None)


def _stop_now():
    global _now_playing
    if isinstance(_now_playing, _Orchestra):
        _now_playing.stop()
    elif _now_playing:
        _msg(_now_playing, "stop", restype=c_bool, argtypes=[])
    _now_playing = None


def stop():
    """Stop the music."""
    global _wanted
    with _lock:
        _wanted += 1
        _stop_now()


def playing():
    """True while a song is playing."""
    snd = _now_playing
    if isinstance(snd, _Orchestra):
        return snd.playing()
    return bool(snd) and _msg(snd, "isPlaying", restype=c_bool, argtypes=[])


if __name__ == "__main__":                 # python3 music.py plays a little song
    import time
    DEMO = {
        "tempo": 220,
        "instruments": {"tune": "square", "bass": "triangle"},
        "patterns": {
            "a": {
                "tune":  "e5 . g5 e5 | d5 c5 d5 . | e5 . g5 a5 | g5 . . - ",
                "bass":  "c3 . g3 . | g2 . d3 . | a2 . e3 . | g2 . d3 . ",
                "drums": "k h s h | k h s h | k h s h | k h s s ",
            },
            "b": {
                "tune":  "a5 . g5 e5 | f5 e5 d5 . | e5 d5 c5 d5 | c5 . . - ",
                "bass":  "f2 . c3 . | g2 . d3 . | a2 . g2 . | c3 . c3 - ",
                "drums": "k h s h | k h s h | k h s h | k k s - ",
            },
        },
        "order": ["a", "b", "a", "b"],
    }
    music_window = pixelbox.Window(200, 60, title="music.py")
    play(DEMO)
    while music_window.frame():
        music_window.clear("navy")
        music_window.text(10, 22, "playing..." if playing() else "the end!  (close me)")
