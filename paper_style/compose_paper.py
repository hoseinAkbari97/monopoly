"""paper_style/compose_paper.py

Composites the transparent Manim foreground (qtrle .mov with alpha) onto the
painted blue wooden board with:
  * a soft drop shadow generated from the foreground alpha (cut-paper depth)
  * a warm paper/fibre texture multiplied over the whole frame
  * a gentle colour grade, slight sharpening and film grain
  * the narration audio
and writes the final H.264 MP4.
"""

import subprocess
from pathlib import Path

from paper_assets import ensure_assets


def compose(fg_video, audio_path, out_path, width, height, fps=30, crf="15",
            audio_bitrate="320k", verbose=True):
    fg_video = Path(fg_video)
    audio_path = Path(audio_path)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bg_png, tex_png = ensure_assets(width, height)

    # scale shadow effects with resolution
    sigma = max(5.0, width / 300.0)          # blur radius of the drop shadow
    dx = max(4, round(width / 290.0))        # shadow offset x
    dy = max(5, round(width / 250.0))        # shadow offset y

    # Shadow colour: warm dark ink brown
    SHADOW_COLOR = "0x2B1E13"

    filter_complex = (
        # ---- foreground -> original + alpha mask ----
        f"[1:v]format=rgba,split=2[fg][fga];"
        f"[fga]alphaextract,gblur=sigma={sigma:.1f}:steps=2,format=gray,"
        f"geq=lum='p(X,Y)*0.60'[smask];"
        # ---- solid shadow colour with blurred alpha ----
        f"color=c={SHADOW_COLOR}:s={width}x{height}:r={fps},format=rgb24[shcol];"
        f"[shcol][smask]alphamerge[shadow];"
        # ---- board -> shadow -> foreground ----
        f"[0:v]format=rgb24[bg];"
        f"[bg][shadow]overlay=x={dx}:y={dy}:format=auto:shortest=1[t1];"
        f"[t1][fg]overlay=x=0:y=0:format=auto:shortest=1[t2];"
        # ---- multiply the paper/fibre texture over the frame ----
        f"[2:v]format=rgb24[tex];"
        f"[t2]format=rgb24[base];"
        f"[base][tex]blend=all_mode=multiply:all_opacity=0.95:shortest=1,"
        f"format=gbrp,"
        # ---- grade: warm contrast, slight saturation, sharpen, grain ----
        f"eq=contrast=1.06:saturation=1.12:brightness=0.006,"
        f"unsharp=5:5:0.45:5:5:0.0,"
        f"noise=alls=3:allf=t,"
        f"format=yuv420p[v]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", str(fps), "-i", str(bg_png),
        "-i", str(fg_video),
        "-loop", "1", "-framerate", str(fps), "-i", str(tex_png),
        "-i", str(audio_path),
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "3:a:0",
        "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", audio_bitrate,
        "-shortest", "-movflags", "+faststart",
        str(out_path),
    ]
    if verbose:
        print("Compositing paper-style video ...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("ffmpeg composite failed:")
        print(result.stderr[-2500:])
        return False
    if verbose:
        print(f"Done: {out_path}")
    return True


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("fg")
    p.add_argument("audio")
    p.add_argument("out")
    p.add_argument("--width", type=int, default=3840)
    p.add_argument("--height", type=int, default=2160)
    args = p.parse_args()
    raise SystemExit(0 if compose(args.fg, args.audio, args.out, args.width, args.height) else 1)
