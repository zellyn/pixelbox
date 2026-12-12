"""
Stamp a new version number everywhere and build the zip. Run it right before committing:

    /usr/bin/python3 tools/release.py

The version is 1.<number of commits, counting the one about to be made>, so it goes up by
itself and two different releases never share a number. It is written into:
    pixelbox.py              VERSION = "1.8"   (the demo shows it: python3 pixelbox.py)
    pixelbox-manual.html     at the very top
    README.md                the download line
and the zip is rebuilt as pixelbox_1.8.zip (any older pixelbox*.zip is deleted).
"""
import glob
import os
import re
import subprocess
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# What goes in the zip: what a kid needs, nothing else.
FILES = ["pixelbox.py", "pixelbox-manual.html", "music.py", "palettes.py", "dogfight.py",
         "platformer.py", "platformer_art.py", "platformer_music.py", "spriteedit.py",
         "musicedit.py",
         "README.md"]


def stamp(path, pattern, replacement):
    full = os.path.join(ROOT, path)
    text = open(full).read()
    new, count = re.subn(pattern, replacement, text)
    if count != 1:
        raise SystemExit("couldn't find the version in %s (pattern %s)" % (path, pattern))
    open(full, "w").write(new)


def main():
    commits = int(subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=ROOT))
    version = "1.%d" % (commits + 1)
    stamp("pixelbox.py", r'VERSION = "[^"]*"', 'VERSION = "%s"' % version)
    stamp("pixelbox-manual.html", r'<span id="version">[^<]*</span>',
          '<span id="version">version %s</span>' % version)
    stamp("README.md", r"\*\*Version [^*]*\*\*: download `pixelbox_[^`]*\.zip`",
          "**Version %s**: download `pixelbox_%s.zip`" % (version, version))
    for old in glob.glob(os.path.join(ROOT, "pixelbox*.zip")):
        os.remove(old)
    name = "pixelbox_%s.zip" % version
    with zipfile.ZipFile(os.path.join(ROOT, name), "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            # a folder inside the zip, so unzipping makes pixelbox_1.8/ and not a mess
            z.write(os.path.join(ROOT, f), "pixelbox_%s/%s" % (version, f))
    print("version %s: %s (%d KB)" % (version, name,
                                       os.path.getsize(os.path.join(ROOT, name)) // 1024))


main()
