#!/usr/bin/env python3
"""Build video.mp4 for 'Astral Age Sprint: One Minute of Star Magic'.

A 60-second vertical (1080x1920, 30 fps) pilot for an 80s New Age space
magic fantasy series. Four original shots, each 15.7 s with a slow
Ken Burns zoom, crossfaded 1 s apart. All visuals are original images
generated for this entry (shots/shot-N.webp); the soundtrack is an
original ambient pad synthesized from sine tones with ffmpeg — no
borrowed footage, art, music or characters anywhere.

Run from the repository root:  python3 build_video.py
Writes video.mp4 in the repository root.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "shots"
FPS = 30
SHOT_S = 15.75          # seconds per shot
FRAMES = int(SHOT_S * FPS)  # 472
FADE_S = 1.0
OUT = ROOT / "video.mp4"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# (name, zoom direction) — alternate zoom in / out so the sheet's stills differ
SHOT_DEFS = [
    ("shot-1", "in"),
    ("shot-2", "out"),
    ("shot-3", "in"),
    ("shot-4", "out"),
]

# One dreamy chord per shot (Hz): Am9, Fmaj7, Cmaj7, G6
CHORDS = [
    [110.00, 130.81, 164.81, 246.94],
    [87.31, 110.00, 130.81, 164.81],
    [130.81, 164.81, 196.00, 246.94],
    [98.00, 123.47, 146.83, 164.81],
]


def run(cmd, what):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], file=sys.stderr)
        print(r.stderr[-2000:], file=sys.stderr)
        raise SystemExit(f"{what} failed (exit {r.returncode})")


def shot_segment(webp: Path, out: Path, direction: str) -> None:
    if direction == "in":
        z = f"1+0.12*on/{FRAMES - 1}"
    else:
        z = f"1.12-0.12*on/{FRAMES - 1}"
    vf = (
        f"scale=2160:3840,"
        f"zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'"
        f":d={FRAMES}:s=1080x1920:fps={FPS},format=yuv420p"
    )
    run([
        "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(webp),
        "-vf", vf, "-frames:v", str(FRAMES),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        str(out),
    ], f"shot segment {webp.name}")


def chord_segment(freqs, out: Path) -> None:
    inputs = []
    for f in freqs:
        inputs += ["-f", "lavfi", "-i",
                   f"sine=frequency={f}:sample_rate=48000:duration={SHOT_S}"]
    filt = (
        f"amix=inputs={len(freqs)}:normalize=0,volume=0.16,"
        f"tremolo=f=0.12:d=0.35,"
        f"afade=t=in:st=0:d=2,afade=t=out:st={SHOT_S - 2}:d=2"
    )
    run([
        "ffmpeg", "-v", "error", "-y", *inputs,
        "-filter_complex", filt, "-t", str(SHOT_S),
        "-c:a", "aac", "-b:a", "96k", str(out),
    ], f"chord segment {out.name}")


def main() -> None:
    work = ROOT / ".build"
    work.mkdir(exist_ok=True)

    segs, auds = [], []
    for name, direction in SHOT_DEFS:
        seg = work / f"{name}.mp4"
        shot_segment(SHOTS / f"{name}.webp", seg, direction)
        segs.append(seg)
    for i, freqs in enumerate(CHORDS):
        aud = work / f"chord-{i}.m4a"
        chord_segment(freqs, aud)
        auds.append(aud)

    # Video: 3 x 1 s crossfades. Audio: concat the 4 pads + a faint pink-noise
    # bed, gentle echo, overall fade in/out.
    inputs = []
    for s in segs:
        inputs += ["-i", str(s)]
    for a in auds:
        inputs += ["-i", str(a)]
    inputs += ["-f", "lavfi", "-i",
               "anoisesrc=color=pink:duration=60:sample_rate=48000"]

    vf = (
        "[0:v][1:v]xfade=transition=fade:duration=1:offset=14.7333[x1];"
        "[x1][2:v]xfade=transition=fade:duration=1:offset=29.4667[x2];"
        "[x2][3:v]xfade=transition=fade:duration=1:offset=44.2[vout];"
        # opening title, 0.5-5.5 s
        "[vout]drawtext=fontfile={font}:text='ASTRAL AGE':fontsize=72:"
        "fontcolor=white:borderw=2:bordercolor=black@0.5:"
        "x=(w-text_w)/2:y=h*0.78:"
        "alpha='if(lt(t,0.5),0,if(lt(t,1.5),(t-0.5),"
        "if(lt(t,4.5),1,if(lt(t,5.5),(5.5-t),0))))'[v1];"
        # end card, 55-59.5 s
        "[v1]drawtext=fontfile={font}:text='ASTRAL AGE':fontsize=72:"
        "fontcolor=white:borderw=2:bordercolor=black@0.5:"
        "x=(w-text_w)/2:y=h*0.42:"
        "alpha='if(lt(t,55),0,if(lt(t,56),(t-55),"
        "if(lt(t,59),1,if(lt(t,59.9),(59.9-t),0))))'[v2];"
        "[v2]drawtext=fontfile={font}:text='ONE MINUTE OF STAR MAGIC':"
        "fontsize=30:fontcolor=white:borderw=1:bordercolor=black@0.5:"
        "x=(w-text_w)/2:y=h*0.50:"
        "alpha='if(lt(t,55),0,if(lt(t,56),(t-55),"
        "if(lt(t,59),1,if(lt(t,59.9),(59.9-t),0))))'[vfinal]"
    ).format(font=FONT)
    af = (
        "[4:a][5:a][6:a][7:a]concat=n=4:v=0:a=1[pad];"
        "[8:a]volume=0.012,lowpass=f=500[bed];"
        "[pad][bed]amix=inputs=2:normalize=0,"
        "aecho=0.8:0.7:60|90:0.25|0.18,"
        "afade=t=in:st=0:d=1,afade=t=out:st=57:d=3[aout]"
    )
    run([
        "ffmpeg", "-v", "error", "-y", *inputs,
        "-filter_complex", vf + ";" + af,
        "-map", "[vfinal]", "-map", "[aout]",
        "-t", "60", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k",
        str(OUT),
    ], "final mux")
    print("wrote", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
