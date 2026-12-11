#!/usr/bin/env python3
"""
Assemble a pixel-locked centered-dome-arc (∩) 24s cinematic promo video.

Usage:
  python3 assemble_arc_video.py --config project.json

Config JSON schema:
{
  "output_mp4": "/abs/path/final.mp4",
  "qa_sheet": "/abs/path/qa_6frames.jpg",       # optional
  "audio_path": "/abs/path/audio.m4a",          # optional; defaults to skill's ref_beat_audio.m4a
  "fps": 24,
  "finale_en": "Chongqing Flavors",
  "finale_cn": "重   庆   味   道",
  "finale_dark_text": false,                    # true for bright finale sky, false for dark finale bg
  "finale_y_en": 265,
  "finale_y_cn": 348,
  "shots": [
    {
      "id": "01",
      "type": "vid",                            # "vid" or "img"
      "path": "/abs/path/clip.mp4",
      "trim_ss": 0.50,                          # seconds into source video (skip frozen start frames!)
      "slow_factor": 1.0,                       # >1.0 gently slows clip (e.g. 1.15 for 4s->4.16s finale)
      "t0": 0.000,
      "t1": 2.292,
      "cn_label": "01  山 城 油 茶",             # empty string hides badge
      "en_label": "SHANCHENG OIL TEA",
      "dark_label": true,                       # true = charcoal text (bright sky); false = ivory white (dark sky)
      "is_finale": false
    }
  ]
}
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_AUDIO = os.path.join(SKILL_DIR, "resources", "ref_beat_audio.m4a")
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
    raise FileNotFoundError("ffmpeg not found in PATH or known local paths.")


def main():
    ap = argparse.ArgumentParser(description="Assemble same-arc locked-tripod promo video.")
    ap.add_argument("--config", required=True, help="Path to project JSON config")
    args = ap.parse_args()

    cfg = json.load(open(args.config, "r", encoding="utf-8"))
    ff = find_ffmpeg()
    fps = int(cfg.get("fps", 24))
    audio_path = cfg.get("audio_path") or DEFAULT_AUDIO
    out_mp4 = cfg["output_mp4"]
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)

    finale_en = cfg.get("finale_en", "")
    finale_cn = cfg.get("finale_cn", "")
    finale_dark = bool(cfg.get("finale_dark_text", False))
    finale_y_en = int(cfg.get("finale_y_en", 265))
    finale_y_cn = int(cfg.get("finale_y_cn", 348))

    with tempfile.TemporaryDirectory(prefix="same_arc_build_") as tmp:
        clips = []
        for idx, s in enumerate(cfg["shots"]):
            sid = s.get("id", f"{idx+1:02d}")
            stype = s.get("type", "vid")
            spath = s["path"]
            vss = float(s.get("trim_ss", 0.5))
            sfac = float(s.get("slow_factor", 1.0))
            dur = float(s["t1"]) - float(s["t0"])
            frames = max(1, int(round(dur * fps)))
            out_seg = os.path.join(tmp, f"seg_{idx:02d}_{sid}.mp4")
            clips.append(out_seg)

            if stype == "vid":
                src_dur = (dur / sfac) + 0.18
                vf_parts = [
                    f"trim=start={vss:.3f}:duration={src_dur:.3f}",
                    f"setpts={sfac:.4f}*(PTS-STARTPTS)",
                    f"fps={fps}",
                    "scale=1920:1080:flags=lanczos:force_original_aspect_ratio=increase",
                    "crop=1920:1080",
                    "unsharp=3:3:0.35:3:3:0.0",
                ]
            else:
                vf_parts = [
                    "scale=1920:1080:flags=lanczos:force_original_aspect_ratio=increase",
                    "crop=1920:1080",
                    "noise=alls=3:allf=t+u",
                ]

            cn_lbl = s.get("cn_label", "")
            en_lbl = s.get("en_label", "")
            dark_lbl = bool(s.get("dark_label", False))
            if cn_lbl:
                lbl_col = "0x1A1E24@0.90" if dark_lbl else "0xF7F5F0@0.95"
                sub_col = "0x1A1E24@0.65" if dark_lbl else "0xF7F5F0@0.72"
                bar_col = "0x1A1E24@0.48" if dark_lbl else "0xF7F5F0@0.52"
                sh_col = "white@0.25" if dark_lbl else "black@0.58"

                cn_f = os.path.join(tmp, f"cn_{idx:02d}.txt")
                en_f = os.path.join(tmp, f"en_{idx:02d}.txt")
                open(cn_f, "w", encoding="utf-8").write(cn_lbl)
                open(en_f, "w", encoding="utf-8").write(en_lbl)

                vf_parts.append(f"drawbox=x=64:y=56:w=2:h=62:color={bar_col}:t=fill")
                vf_parts.append(
                    f"drawtext=fontfile='{FONT_CN}':textfile='{cn_f}':fontcolor={lbl_col}:fontsize=32:"
                    f"x=84:y=53:shadowcolor={sh_col}:shadowx=0:shadowy=1"
                )
                if en_lbl:
                    vf_parts.append(
                        f"drawtext=fontfile='{FONT_EN}':textfile='{en_f}':fontcolor={sub_col}:fontsize=15:"
                        f"x=85:y=98:shadowcolor={sh_col}:shadowx=0:shadowy=1"
                    )

            if s.get("is_finale"):
                en_col = "0x1E1E22" if finale_dark else "0xFAF7F0"
                cn_col = "0x1E1E22@0.84" if finale_dark else "0xE8C88A@0.92"
                f_sh = "white@0.20" if finale_dark else "black@0.55"
                if finale_en:
                    ef = os.path.join(tmp, "finale_en.txt")
                    open(ef, "w", encoding="utf-8").write(finale_en)
                    vf_parts.append(
                        f"drawtext=fontfile='{FONT_EN}':textfile='{ef}':fontcolor={en_col}:fontsize=64:"
                        f"x=(w-tw)/2:y={finale_y_en}:shadowcolor={f_sh}:shadowx=0:shadowy=3:alpha='min(1,t/0.40)'"
                    )
                if finale_cn:
                    cf = os.path.join(tmp, "finale_cn.txt")
                    open(cf, "w", encoding="utf-8").write(finale_cn)
                    vf_parts.append(
                        f"drawtext=fontfile='{FONT_CN}':textfile='{cf}':fontcolor={cn_col}:fontsize=30:"
                        f"x=(w-tw)/2:y={finale_y_cn}:shadowcolor={f_sh}:shadowx=0:shadowy=2:alpha='min(1,t/0.55)'"
                    )

            vf_parts.append("format=yuv420p")
            vf_str = ",".join(vf_parts)

            if stype == "vid":
                cmd = [
                    ff, "-y", "-hide_banner", "-v", "error", "-i", spath,
                    "-vf", vf_str, "-frames:v", str(frames), "-r", str(fps), "-an",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", out_seg,
                ]
            else:
                cmd = [
                    ff, "-y", "-hide_banner", "-v", "error", "-loop", "1", "-i", spath,
                    "-vf", vf_str, "-frames:v", str(frames), "-r", str(fps),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", out_seg,
                ]
            subprocess.run(cmd, check=True)

        concat_f = os.path.join(tmp, "concat.txt")
        with open(concat_f, "w", encoding="utf-8") as f:
            for c in clips:
                f.write(f"file '{c}'\n")

        subprocess.run([
            ff, "-y", "-hide_banner", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", concat_f,
            "-i", audio_path,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart", out_mp4,
        ], check=True)

        qa_sheet = cfg.get("qa_sheet")
        if qa_sheet:
            os.makedirs(os.path.dirname(os.path.abspath(qa_sheet)), exist_ok=True)
            total_t = float(cfg["shots"][-1]["t1"])
            qa_ts = [round(total_t * r, 2) for r in (0.06, 0.25, 0.45, 0.62, 0.78, 0.92)]
            qa_imgs = []
            for i, ts in enumerate(qa_ts):
                im = os.path.join(tmp, f"qa_{i}.jpg")
                subprocess.run([
                    ff, "-y", "-hide_banner", "-v", "error",
                    "-ss", f"{ts:.2f}", "-i", out_mp4, "-vframes", "1",
                    "-vf", "scale=640:360", "-q:v", "2", im,
                ], check=True)
                qa_imgs.append(im)
            subprocess.run([
                ff, "-y", "-hide_banner", "-v", "error",
                "-i", qa_imgs[0], "-i", qa_imgs[1], "-i", qa_imgs[2],
                "-i", qa_imgs[3], "-i", qa_imgs[4], "-i", qa_imgs[5],
                "-filter_complex", "[0:v][1:v][2:v]hstack=3[t];[3:v][4:v][5:v]hstack=3[b];[t][b]vstack=2[out]",
                "-map", "[out]", "-q:v", "2", qa_sheet,
            ], check=True)
            print(f"QA_SHEET={qa_sheet} ({os.path.getsize(qa_sheet)} bytes)")

    print(f"OUTPUT_MP4={out_mp4} ({os.path.getsize(out_mp4)} bytes)")


if __name__ == "__main__":
    main()
