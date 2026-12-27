"""three_d_style/compose_3d.py

Composites the transparent Manim foreground (3D-shaded shapes from
three_d_render.py) over the lit 3D studio room backdrop with:

  * a soft, offset cast shadow (key light from the upper left)
  * a cinematic corner vignette
  * a warm contrasty grade
  * the narration audio
and writes the final H.264 MP4.
"""

import subprocess
from pathlib import Path

from three_d_assets import ensure_assets


def compose(fg_video, audio_path, out_path, width, height, fps=30, crf="15",
            audio_bitrate="320k", preset="medium", verbose=True):
    fg_video = Path(fg_video)
    audio_path = Path(audio_path)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bg_png, vig_png = ensure_assets(width, height)

    # soft cast shadow: bigger blur and offset than a paper cut-out
    sigma = max(4.0, width / 240.0)
    dx = max(4, round(width / 160.0))
    dy = max(6, round(width / 125.0))
    SHADOW_COLOR = "0x1A120C"

    filter_complex = (
        # ---- foreground -> original + alpha mask ----
        f"[1:v]format=rgba,split=2[fg][fga];"
        f"[fga]alphaextract,gblur=sigma={sigma:.1f}:steps=3,format=gray,"
        f"geq=lum='p(X,Y)*0.46'[smask];"
        # ---- soft shadow colour with blurred alpha ----
        f"color=c={SHADOW_COLOR}:s={width}x{height}:r={fps},format=rgb24[shcol];"
        f"[shcol][smask]alphamerge[shadow];"
        # ---- room -> shadow -> foreground ----
        f"[0:v]format=rgb24[bg];"
        f"[bg][shadow]overlay=x={dx}:y={dy}:format=auto:shortest=1[t1];"
        f"[t1][fg]overlay=x=0:y=0:format=auto:shortest=1[t2];"
        # ---- cinematic vignette ----
        f"[2:v]format=rgba[vig];"
        f"[t2][vig]overlay=x=0:y=0:format=auto:shortest=1[t3];"
        # ---- warm contrasty grade ----
        f"[t3]format=gbrp,"
        f"eq=contrast=1.08:brightness=-0.012:saturation=1.12:gamma=0.98,"
        f"format=yuv420p[v]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", str(fps), "-i", str(bg_png),
        "-i", str(fg_video),
        "-loop", "1", "-framerate", str(fps), "-i", str(vig_png),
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
        print("Compositing 3D-style video ...")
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
    raise SystemExit(0 if compose(args.fg, args.audio, args.out,
                                  args.width, args.height) else 1)
