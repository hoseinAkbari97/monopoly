"""paper_style/compose_paper.py

Composites the transparent Manim foreground (qtrle .mov with alpha; every shape
already carries its own paper/felt texture from paper_render.py) onto the
painted sky-blue wooden board with:

  * a soft drop shadow generated from the foreground alpha (cut-paper depth)
  * a very light paper grain multiply over the whole frame
  * a gentle colour grade and slight sharpening
  * the narration audio
and writes the final H.264 MP4.
"""

import subprocess
from pathlib import Path

from paper_assets import ensure_assets


def compose(fg_video, audio_path, out_path, width, height, fps=30, crf="15",
            audio_bitrate="320k", preset="medium", verbose=True):
    fg_video = Path(fg_video)
    audio_path = Path(audio_path)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bg_png, tex_png = ensure_assets(width, height)

    # shadow size scales with resolution (looks like sample2.jpg)
    sigma = max(3.5, width / 340.0)
    dx = max(3, round(width / 330.0))
    dy = max(4, round(width / 290.0))

    # Shadow colour: warm dark ink brown
    SHADOW_COLOR = "0x2B1E13"

    filter_complex = (
        # ---- foreground -> original + alpha mask ----
        f"[1:v]format=rgba,split=2[fg][fga];"
        f"[fga]alphaextract,gblur=sigma={sigma:.1f}:steps=2,format=gray,"
        f"geq=lum='p(X,Y)*0.52'[smask];"
        # ---- solid shadow colour with blurred alpha ----
        f"color=c={SHADOW_COLOR}:s={width}x{height}:r={fps},format=rgb24[shcol];"
        f"[shcol][smask]alphamerge[shadow];"
        # ---- board -> shadow -> foreground ----
        f"[0:v]format=rgb24[bg];"
        f"[bg][shadow]overlay=x={dx}:y={dy}:format=auto:shortest=1[t1];"
        f"[t1][fg]overlay=x=0:y=0:format=auto:shortest=1[t2];"
        # ---- very light paper grain over the whole frame ----
        f"[2:v]format=rgb24[tex];"
        f"[t2]format=rgb24[base];"
        f"[base][tex]blend=all_mode=multiply:all_opacity=0.30:shortest=1,"
        f"format=gbrp,"
        # ---- grade: warm contrast, saturation, light sharpen ----
        f"eq=contrast=1.05:saturation=1.10:brightness=0.004,"
        f"unsharp=5:5:0.35:5:5:0.0,"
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
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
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
