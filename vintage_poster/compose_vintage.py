"""vintage_poster/compose_vintage.py

Composites the transparent Manim foreground (five-ink shapes from
vintage_render.py) over the aged paper backdrop from vintage_assets.py:

  * paper stock -> artwork -> halftone dot screen -> printed poster frame
  * warm darkened paper edges
  * paper fibre grain (multiply)
  * a faded warm print grade (lower saturation, warm highlights, cool ink)
  * the narration audio
and writes the final H.264 MP4.
"""

import subprocess
from pathlib import Path

from vintage_assets import ensure_assets


def compose(fg_video, audio_path, out_path, width, height, fps=30, crf="15",
            audio_bitrate="320k", preset="medium", halftone_opacity=0.18,
            grain_opacity=0.20, frame_inset=0.030, verbose=True):
    fg_video = Path(fg_video)
    audio_path = Path(audio_path)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    paper_png, dots_png, frame_png, grain_png, burn_png = ensure_assets(
        width, height, halftone_opacity=halftone_opacity, inset_frac=frame_inset,
    )

    filter_complex = (
        # ---- aged paper -> artwork -> dot screen -> poster frame ----
        f"[0:v]format=rgb24[bg];"
        f"[bg][1:v]overlay=x=0:y=0:format=auto:shortest=1[p1];"
        f"[p1][2:v]overlay=x=0:y=0:format=auto:shortest=1[p2];"
        f"[p2][3:v]overlay=x=0:y=0:format=auto:shortest=1[p3];"
        # ---- warm darkened paper edges ----
        f"[p3][5:v]overlay=x=0:y=0:format=auto:shortest=1[p4];"
        # ---- paper fibre grain (multiply) ----
        f"[p4]format=gbrp[b4];[4:v]format=gbrp[g4];"
        f"[b4][g4]blend=all_mode=multiply:all_opacity={grain_opacity:.2f}:shortest=1,"
        # ---- faded warm print grade ----
        f"eq=contrast=1.14:brightness=0.022:saturation=0.88:gamma=1.03,"
        f"colorbalance=rs=0.035:gs=0.008:bs=-0.030:rm=0.018:gm=0.0:bm=-0.015,"
        f"format=yuv420p[v]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", str(fps), "-i", str(paper_png),
        "-i", str(fg_video),
        "-loop", "1", "-framerate", str(fps), "-i", str(dots_png),
        "-loop", "1", "-framerate", str(fps), "-i", str(frame_png),
        "-loop", "1", "-framerate", str(fps), "-i", str(grain_png),
        "-loop", "1", "-framerate", str(fps), "-i", str(burn_png),
        "-i", str(audio_path),
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "6:a:0",
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", audio_bitrate,
        "-shortest", "-movflags", "+faststart",
        str(out_path),
    ]
    if verbose:
        print("Compositing vintage poster video ...")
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
