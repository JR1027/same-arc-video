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
  "label_style": "top_center",                  # "top_center" (default, 上方居中横排中英双语), "center_vertical", or "top_left"
  "img_motion": true,                           # true = add ultra-smooth subtle 3.5% breath push-in on static images
  "label_fontsize": 48,                         # font size for center_vertical / top_center (default 48)
  "label_center_y": 290,                        # vertical center Y (1080p) for center_vertical (default 290)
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


def find_font_cn():
    candidates = [
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return FONT_CN


def find_font_en():
    candidates = [
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "C:/Windows/Fonts/georgia.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return FONT_EN


def detect_dark_label(ff, stype, spath, vss, tmp, idx, style="top_left"):
    """Auto-sample background brightness in the label region: bright bg -> dark text (True), dark bg -> white text (False)."""
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return False

    sample_img = spath
    if stype == "vid":
        sample_img = os.path.join(tmp, f"luma_{idx:02d}.jpg")
        try:
            subprocess.run([
                ff, "-y", "-hide_banner", "-v", "error",
                "-ss", f"{vss:.2f}", "-i", spath, "-vframes", "1",
                "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                sample_img,
            ], check=True)
        except Exception:
            return False

    try:
        im = Image.open(sample_img).convert("L")
        w, h = im.size
        if style == "center_vertical":
            box = (int(w * 0.40), int(h * 0.14), int(w * 0.60), int(h * 0.40))
        elif style == "top_center":
            box = (int(w * 0.28), int(h * 0.08), int(w * 0.72), int(h * 0.22))
        else:
            box = (int(w * 0.03), int(h * 0.04), int(w * 0.30), int(h * 0.14))
        mean_luma = ImageStat.Stat(im.crop(box)).mean[0]
        return mean_luma > 142.0
    except Exception:
        return False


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
    font_cn = find_font_cn()
    font_en = find_font_en()
    fps = int(cfg.get("fps", 24))
    label_style = cfg.get("label_style", "top_center")
    img_motion = bool(cfg.get("img_motion", True))
    label_fontsize = int(cfg.get("label_fontsize", 48))
    label_center_y = int(cfg.get("label_center_y", 290))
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
                if img_motion and frames > 1:
                    vf_parts = [
                        "scale=2880:1620:flags=lanczos:force_original_aspect_ratio=increase",
                        "crop=2880:1620",
                        (
                            f"zoompan=z='1+0.035*(on/{frames})':"
                            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                            f"d={frames}:s=1920x1080:fps={fps}"
                        ),
                        "noise=alls=2:allf=t+u",
                    ]
                else:
                    vf_parts = [
                        "scale=1920:1080:flags=lanczos:force_original_aspect_ratio=increase",
                        "crop=1920:1080",
                        "noise=alls=3:allf=t+u",
                    ]

            cn_lbl = s.get("cn_label", "")
            en_lbl = s.get("en_label", "")
            shot_style = s.get("label_style", label_style)
            if "dark_label" in s and s["dark_label"] is not None:
                dark_lbl = bool(s["dark_label"])
            else:
                dark_lbl = detect_dark_label(ff, stype, spath, vss, tmp, idx, shot_style)
            if cn_lbl:
                lbl_col = "0x22252A@0.88" if dark_lbl else "0xF5F2EB@0.92"
                sub_col = "0x22252A@0.65" if dark_lbl else "0xF5F2EB@0.72"
                bar_col = "0x22252A@0.48" if dark_lbl else "0xF5F2EB@0.52"
                sh_col = "white@0.22" if dark_lbl else "black@0.48"

                cn_f = os.path.join(tmp, f"cn_{idx:02d}.txt")
                if shot_style == "top_center":
                    # 上方居中横排中英双语：落在拱弧上方干净天幕处（不遮挡主体）
                    en_f = os.path.join(tmp, f"en_{idx:02d}.txt")
                    open(cn_f, "w", encoding="utf-8").write(cn_lbl)
                    open(en_f, "w", encoding="utf-8").write(en_lbl)
                    vf_parts.append(
                        f"drawtext=fontfile='{font_cn}':textfile='{cn_f}':fontcolor={lbl_col}:"
                        f"fontsize={label_fontsize}:x=(w-text_w)/2:y=115:"
                        f"shadowcolor={sh_col}:shadowx=0:shadowy=2"
                    )
                    if en_lbl:
                        vf_parts.append(
                            f"drawtext=fontfile='{font_en}':textfile='{en_f}':fontcolor={sub_col}:"
                            f"fontsize=18:x=(w-text_w)/2:y=178:"
                            f"shadowcolor={sh_col}:shadowx=0:shadowy=1"
                        )
                elif shot_style == "center_vertical":
                    # 居中竖排宋体：落在拱弧正上方天幕中心（如「永\n川\n茶\n山」）
                    vert_text = "\n".join(ch for ch in cn_lbl if not ch.isspace())
                    open(cn_f, "w", encoding="utf-8").write(vert_text)
                    vf_parts.append(
                        f"drawtext=fontfile='{font_cn}':textfile='{cn_f}':fontcolor={lbl_col}:"
                        f"fontsize={label_fontsize}:line_spacing=10:"
                        f"x=(w-text_w)/2:y=max(70\\,{label_center_y}-text_h/2):"
                        f"shadowcolor={sh_col}:shadowx=0:shadowy=2"
                    )
                else:
                    en_f = os.path.join(tmp, f"en_{idx:02d}.txt")
                    open(cn_f, "w", encoding="utf-8").write(cn_lbl)
                    open(en_f, "w", encoding="utf-8").write(en_lbl)

                    vf_parts.append(f"drawbox=x=64:y=56:w=2:h=62:color={bar_col}:t=fill")
                    vf_parts.append(
                        f"drawtext=fontfile='{font_cn}':textfile='{cn_f}':fontcolor={lbl_col}:fontsize=32:"
                        f"x=84:y=53:shadowcolor={sh_col}:shadowx=0:shadowy=1"
                    )
                    if en_lbl:
                        vf_parts.append(
                            f"drawtext=fontfile='{font_en}':textfile='{en_f}':fontcolor={sub_col}:fontsize=15:"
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
                        f"drawtext=fontfile='{font_en}':textfile='{ef}':fontcolor={en_col}:fontsize=64:"
                        f"x=(w-tw)/2:y={finale_y_en}:shadowcolor={f_sh}:shadowx=0:shadowy=3:alpha='min(1,t/0.40)'"
                    )
                if finale_cn:
                    cf = os.path.join(tmp, "finale_cn.txt")
                    open(cf, "w", encoding="utf-8").write(finale_cn)
                    vf_parts.append(
                        f"drawtext=fontfile='{font_cn}':textfile='{cf}':fontcolor={cn_col}:fontsize=30:"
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
                if img_motion and frames > 1:
                    cmd = [
                        ff, "-y", "-hide_banner", "-v", "error", "-i", spath,
                        "-vf", vf_str, "-frames:v", str(frames), "-r", str(fps),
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
