"""Project CLI for the Monopoly documentary animation.

Commands:
  python3 project.py describe          # (re)write all second JSONs
  python3 project.py render            # full render (config quality)
  python3 project.py render --quality high --limit 10
  python3 project.py preview           # 720p, first 12 seconds
  python3 project.py report            # ffprobe info for the output video
  python3 project.py all               # describe + render

Config: config/default.json (override with --config).
"""

import argparse
import subprocess
import sys
from pathlib import Path

import animator
import describe_seconds


def cmd_describe(args):
    describe_seconds.main()
    return 0


def cmd_render(args):
    cfg = animator.load_config(args.config)
    ok = animator.render_all(cfg, quality_name=args.quality, limit=args.limit,
                            output=args.output, audio=args.audio)
    return 0 if ok else 1


def cmd_preview(args):
    cfg = animator.load_config(args.config)
    ok = animator.render_all(cfg, quality_name="preview", limit=args.seconds,
                            output=args.output or "output/preview.mp4",
                            audio=args.audio)
    return 0 if ok else 1


def cmd_report(args):
    cfg = animator.load_config(args.config)
    video = args.video or cfg["output"]
    if not Path(video).exists():
        print(f"Missing: {video}")
        return 1
    subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", video])
    return 0


def cmd_all(args):
    describe_seconds.main()
    return cmd_render(args)


def main():
    parser = argparse.ArgumentParser(prog="project.py")
    parser.add_argument("--config", default="config/default.json")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("describe", help="Regenerate all second JSON files")

    p = sub.add_parser("render", help="Render the full video")
    p.add_argument("--quality", default=None, choices=["preview", "high", "max"])
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--output", default=None)
    p.add_argument("--audio", default=None)

    p = sub.add_parser("preview", help="Quick 720p preview")
    p.add_argument("--seconds", type=int, default=12)
    p.add_argument("--output", default=None)
    p.add_argument("--audio", default=None)

    p = sub.add_parser("report", help="Show video properties")
    p.add_argument("--video", default=None)

    p = sub.add_parser("all", help="Describe then render")
    p.add_argument("--quality", default=None, choices=["preview", "high", "max"])
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--output", default=None)
    p.add_argument("--audio", default=None)

    args = parser.parse_args()
    if args.command == "describe":
        return cmd_describe(args)
    if args.command == "render":
        return cmd_render(args)
    if args.command == "preview":
        return cmd_preview(args)
    if args.command == "report":
        return cmd_report(args)
    if args.command == "all":
        return cmd_all(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
