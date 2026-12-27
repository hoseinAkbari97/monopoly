"""paper_style/compose_paper.py

Composites the transparent Manim foreground (flat filled shapes with thin
dark-brown ink outlines, like the reference character sheet) onto the warm
cream paper sheet with:

  * a small, tight, low-opacity shadow (thin cut-paper lift, no heavy depth)
  * a very light paper grain multiply over the whole frame
  * a gentle warm grade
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

    # small, tight shadow: the pieces look cut from paper, not floating
    sigma = max(2.0, width / 720.0)
    dx = max(2, round(width / 640.0))
    dy = max(3, round(width / 560.0))

    # Shadow colour: warm dark ink brown
    SHADOW_COLOR = "0x3A2A1D"

    filter_complex = (
        # ---- foreground -> original + alpha mask ----
        f"[1:v]format=rgba,split=2[fg][fga];"
        f"[fga]alphaextract,gblur=sigma={sigma:.1f}:steps=2,format=gray,"
        f"geq=lum='p(X,Y)*0.22'[smask];"
        # ---- solid shadow colour with blurred alpha ----
        f"color=c={SHADOW_COLOR}:s={width}x{height}:r={fps},format=rgb24[shcol];"
        f"[shcol][smask]alphamerge[shadow];"
        # ---- paper -> shadow -> foreground ----
        f"[0:v]format=rgb24[bg];"
        f"[bg][shadow]overlay=x={dx}:y={dy}:format=auto:shortest=1[t1];"
        f"[t1][fg]overlay=x=0:y=0:format=auto:shortest=1[t2];"
        # ---- very light paper grain over the whole frame ----
        f"[2:v]format=rgb24[tex];"
        f"[t2]format=rgb24[base];"
        f"[base][tex]blend=all_mode=multiply:all_opacity=0.22:shortest=1,"
        f"format=gbrp,"
        # ---- gentle warm grade ----
        f"eq=contrast=1.02:saturation=1.04:brightness=0.002,"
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
    p.add_argument("--width", type=int, default=2560)
    p.add_argument("--height", type=int, default=1440)
    args = p.parse_args()
    raise SystemExit(0 if compose(args.fg, args.audio, args.out, args.width, args.height) else 1)
