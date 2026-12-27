"""neon_style/compose_neon.py

Composites the transparent Manim foreground (neon-coloured shapes from
neon_render.py) over the dark neon grid backdrop from neon_assets.py with:

  * wide + tight bloom (screen blend) so bright lines and text glow
  * a dark corner vignette
  * a saturated neon colour grade
  * the narration audio
and writes the final H.264 MP4.
"""

import subprocess
from pathlib import Path

from neon_assets import ensure_assets


def compose(fg_video, audio_path, out_path, width, height, fps=30, crf="15",
            audio_bitrate="320k", preset="medium", verbose=True):
    fg_video = Path(fg_video)
    audio_path = Path(audio_path)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bg_png, vig_png = ensure_assets(width, height)

    # bloom radii scale with the output width so 720p / 1080p / 1440p match
    wide = max(8.0, width / 92.0)
    tight = max(2.2, width / 410.0)

    filter_complex = (
        # ---- backdrop + foreground ----
        f"[0:v]format=gbrp[bg];"
        f"[1:v]format=rgba[fg];"
        f"[bg][fg]overlay=x=0:y=0:format=gbrp:shortest=1,split=2[t1][t2];"
        # ---- wide glow ----
        f"[t2]gblur=sigma={wide:.1f}:steps=3,"
        f"eq=contrast=1.22:brightness=0.035[bwide];"
        f"[t1][bwide]blend=all_mode=screen:all_opacity=0.78[t3];"
        # ---- tight glow ----
        f"[t3]format=gbrp,split=2[t4][t5];"
        f"[t5]gblur=sigma={tight:.1f}:steps=2,"
        f"eq=contrast=1.12:brightness=0.025[bnear];"
        f"[t4][bnear]blend=all_mode=screen:all_opacity=0.40[t6];"
        # ---- vignette ----
        f"[t6][2:v]overlay=x=0:y=0:format=gbrp:shortest=1[t7];"
        # ---- neon grade ----
        f"[t7]format=gbrp,"
        f"eq=contrast=1.06:brightness=-0.006:saturation=1.30:gamma=0.98,"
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
        print("Compositing dark neon vector video ...")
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
