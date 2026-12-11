#!/usr/bin/env python3
"""
Generate zero-credit film-festival quality 16:9 or 3:4 covers from any dome-arc 2K image.

Usage:
  python3 make_covers.py \
    --image /path/to/shot.png \
    --ratio 16:9 \
    --title "重 庆 味 道" \
    --en "CHONGQING FLAVORS · BEYOND THE ARC" \
    --sub "十六镜同弧 · 舌尖上的山城烟火" \
    --tag "BEYOND THE ARC" \
    --theme dark \
    --bg-color 0x050506 \
    --output /path/to/cover.png
"""
import argparse
import os
import shutil
import subprocess
import tempfile

FONT_CN = "/System/Library/Fonts/Supplemental/Songti.ttc"
FONT_EN = "/System/Library/Fonts/Supplemental/Georgia.ttf"


def find_ffmpeg():
    candidates = [
        shutil.which("ffmpeg"),
        "/Users/a1/.gemini/antigravity/scratch/chongqing-film/.venv/bin/ffmpeg",
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError("ffmpeg not found.")


def spaced(text: str) -> str:
    return " ".join(list(text))


def main():
    ap = argparse.ArgumentParser(description="Render 16:9 or 3:4 film-festival cover.")
    ap.add_argument("--image", required=True)
    ap.add_argument("--ratio", choices=["16:9", "3:4"], required=True)
    ap.add_argument("--title", required=True, help="Main Chinese title (e.g. '重 庆 味 道')")
    ap.add_argument("--en", required=True, help="English subtitle (will be uppercase-tracked if plain)")
    ap.add_argument("--sub", default="", help="Chinese tagline beneath English")
    ap.add_argument("--tag", default="BEYOND THE ARC", help="Top micro-header")
    ap.add_argument("--theme", choices=["dark", "light"], default="dark")
    ap.add_argument("--bg-color", default="0x050506", help="Pad color for 3:4 vertical canvas")
    ap.add_argument("--pad-y", type=int, default=650, help="Vertical offset of image inside 1080x1440 canvas")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    ff = find_ffmpeg()
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    is_light = args.theme == "light"
    c_title = "0x1A1C22@0.94" if is_light else "0xFAF7F0@0.97"
    c_accent = "0x1A1C22@0.68" if is_light else "0xE8C88A@0.86"
    c_sub = "0x1A1C22@0.76" if is_light else "0xF5F0E6@0.84"
    c_border = "0x1A1C22@0.20" if is_light else "0xE8C88A@0.24"
    c_div = "0x1A1C22@0.45" if is_light else "0xE8C88A@0.68"
    sh = "white@0.20" if is_light else "black@0.62"

    en_disp = args.en if "  " in args.en else spaced(args.en.upper())
    tag_disp = args.tag if "  " in args.tag else spaced(args.tag.upper())

    with tempfile.TemporaryDirectory(prefix="same_arc_cover_") as tmp:
        def wt(name, val):
            p = os.path.join(tmp, f"{name}.txt")
            open(p, "w", encoding="utf-8").write(val)
            return p

        f_title = wt("title", args.title)
        f_en = wt("en", en_disp)
        f_tag = wt("tag", tag_disp)
        f_sub = wt("sub", args.sub)

        if args.ratio == "16:9":
            vf = [
                "scale=1920:1080:flags=lanczos:force_original_aspect_ratio=increase",
                "crop=1920:1080",
                "eq=contrast=1.05:saturation=1.06",
                "vignette=PI/6",
                f"drawbox=x=44:y=44:w=1832:h=992:color={c_border}:t=1",
                f"drawtext=fontfile='{FONT_EN}':textfile='{f_tag}':fontcolor={c_accent}:fontsize=15:x=(w-tw)/2:y=80",
                f"drawtext=fontfile='{FONT_CN}':textfile='{f_title}':fontcolor={c_title}:fontsize=136:x=(w-tw)/2:y=148:shadowcolor={sh}:shadowx=0:shadowy=5",
                f"drawbox=x=860:y=312:w=200:h=1:color={c_div}:t=fill",
                f"drawtext=fontfile='{FONT_EN}':textfile='{f_en}':fontcolor={c_accent}:fontsize=16:x=(w-tw)/2:y=336",
            ]
            if args.sub:
                vf.append(f"drawtext=fontfile='{FONT_CN}':textfile='{f_sub}':fontcolor={c_sub}:fontsize=25:x=(w-tw)/2:y=376")
        else:
            vf = [
                "scale=1080:608:flags=lanczos",
                "eq=contrast=1.05:saturation=1.06",
                f"pad=1080:1440:0:{args.pad_y}:{args.bg_color}",
                "vignette=PI/6",
                f"drawbox=x=38:y=38:w=1004:h=1364:color={c_border}:t=1",
                f"drawtext=fontfile='{FONT_EN}':textfile='{f_tag}':fontcolor={c_accent}:fontsize=16:x=(w-tw)/2:y=118",
                f"drawtext=fontfile='{FONT_CN}':textfile='{f_title}':fontcolor={c_title}:fontsize=128:x=(w-tw)/2:y=196:shadowcolor={sh}:shadowx=0:shadowy=4",
                f"drawbox=x=440:y=360:w=200:h=1:color={c_div}:t=fill",
                f"drawtext=fontfile='{FONT_EN}':textfile='{f_en}':fontcolor={c_accent}:fontsize=20:x=(w-tw)/2:y=388",
            ]
            if args.sub:
                vf.append(f"drawtext=fontfile='{FONT_CN}':textfile='{f_sub}':fontcolor={c_sub}:fontsize=26:x=(w-tw)/2:y=450")

        subprocess.run([
            ff, "-y", "-hide_banner", "-v", "error",
            "-i", args.image, "-vf", ",".join(vf), "-frames:v", "1", args.output,
        ], check=True)
    print(f"COVER_SAVED={args.output} ({os.path.getsize(args.output)} bytes)")


if __name__ == "__main__":
    main()
