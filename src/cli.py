"""CLI for the modular scene system. System only - no animation or voice generation."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(_ROOT), str(_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import argparse
import json

from src.scene.schema import SceneManifest, SceneConfig
from src.scene.engine import (
    ensure_scene_folder,
    assemble_final_video,
    render_scene_stub,
)
from src.audio.segmenter import segment_audio, probe_audio


def _load_config(root: Path) -> dict:
    path = root / "config" / "default.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _load_manifest(root: Path) -> SceneManifest:
    path = root / "scene_manifest.json"
    if path.exists():
        return SceneManifest.from_json(str(path))
    return SceneManifest(scenes=[])


def cmd_init(args):
    root = Path(args.root or ".")
    for d in ["assets/character", "assets/backgrounds", "assets/props", "assets/fonts",
              "input", "scenes", "output", "config"]:
        (root / d).mkdir(parents=True, exist_ok=True)
    cfg = root / "config" / "default.json"
    if not cfg.exists():
        cfg.write_text(json.dumps({
            "project_id": "monopoly-part-1",
            "project_name": "Monopoly Part 1",
            "resolution": [1920, 1080],
            "fps": 30,
            "background": "#FAF5E4",
            "codec_video": "libx264",
            "codec_audio": "aac",
            "audio_sample_rate": 48000,
            "audio_bitrate": "192k",
            "crf": 18,
            "preset": "medium",
            "scene_target_min": 3.0,
            "scene_target_max": 5.0,
            "scene_hard_min": 1.5,
            "scene_hard_max": 6.5,
            "preview_scale": 0.5,
            "seed": 42,
            "character_reference": "assets/character/reference.jpg",
            "narration_text": "input/narration.txt",
            "narration_audio": "input/narration.wav",
        }, indent=2), encoding="utf-8")
    manifest = root / "scene_manifest.json"
    if not manifest.exists():
        SceneManifest(scenes=[]).to_json_path(str(manifest))
    si = root / "input" / "scene_instructions.json"
    if not si.exists():
        si.write_text(json.dumps({"scenes": []}, indent=2), encoding="utf-8")
    print(f"Project initialized at {root}")


def cmd_plan(args):
    root = Path(args.root or ".")
    config = _load_config(root)
    narration_path = root / config.get("narration_text", "input/narration.txt")
    audio_path = root / config.get("narration_audio", "input/narration.wav")
    text = narration_path.read_text(encoding="utf-8").strip() if narration_path.exists() else ""
    if not audio_path.exists():
        print("No audio file found. Provide narration.txt and narration.wav")
        sys.exit(2)

    total = probe_audio(str(audio_path))["duration"]
    chunks = segment_audio(
        str(audio_path),
        target_scene_min=float(config.get("scene_target_min", 3.0)),
        target_scene_max=float(config.get("scene_target_max", 5.0)),
    )
    sentences = [s.strip() for s in text.replace("\n", " ").split(".") if s.strip()]
    descriptions = {
        1: "The character standing beside a Monopoly board.",
        2: "The character observing two players with unequal amounts of money.",
        3: "The character reacting with surprise as one player's wealth increases.",
    }
    scenes = []
    for i, ch in enumerate(chunks, start=1):
        seg = sentences[i - 1] if i - 1 < len(sentences) else (sentences[-1] if sentences else "")
        scenes.append(SceneConfig(
            scene_id=f"SC{i:03d}",
            duration=ch["duration"],
            audio_start=ch["audio_start"],
            audio_end=ch["audio_end"],
            narration=(seg + ".") if seg else "Scene narration",
            visual_description=descriptions.get(i, "Scene visual description."),
        ))

    manifest = SceneManifest(scenes=scenes)
    manifest.total_narration_seconds = round(total, 3)
    manifest.total_video_seconds = round(sum(s.duration for s in scenes), 3)
    manifest.to_json_path(str(root / "scene_manifest.json"))

    instr = root / "input" / "scene_instructions.json"
    instr.write_text(
        json.dumps({"scenes": [s.to_dict() for s in scenes]}, indent=2),
        encoding="utf-8",
    )
    for s in scenes:
        ensure_scene_folder(root, s)
    print(f"Planned {len(scenes)} scenes from audio duration {total:.1f}s")
    for s in scenes:
        print(f"  {s.scene_id}: dur={s.duration:.1f}s audio[{s.audio_start:.1f}-{s.audio_end:.1f}]")


def cmd_render(args):
    root = Path(args.root or ".")
    config = _load_config(root)
    manifest = _load_manifest(root)
    if args.scene:
        scene = next((s for s in manifest.scenes if s.scene_id == args.scene), None)
        if scene is None:
            print(f"Scene {args.scene} not found in manifest.")
            sys.exit(2)
        result = render_scene_stub(scene, root, config)
        print(f"Scene folder ready: {result['scene_id']} -> {result['scene_dir']}")
        print("No animation was rendered. This is system-only mode.")
    else:
        for s in manifest.scenes:
            render_scene_stub(s, root, config)
        print(f"Scene folders ready for {len(manifest.scenes)} scenes. No animation rendered.")


def cmd_replace(args):
    root = Path(args.root or ".")
    config = _load_config(root)
    manifest = _load_manifest(root)
    instructions = root / "input" / "scene_instructions.json"
    scene = None
    if instructions.exists():
        data = json.loads(instructions.read_text(encoding="utf-8"))
        for item in data.get("scenes", []):
            if item.get("scene_id") == args.scene:
                scene = SceneConfig(**item)
                break
    if scene is None:
        scene = next((s for s in manifest.scenes if s.scene_id == args.scene), None)
    if scene is None:
        print(f"Scene {args.scene} not found.")
        sys.exit(2)
    result = render_scene_stub(scene, root, config)
    print(f"Replaced only {result['scene_id']} folder data: {result['scene_dir']}")
    print("No animation was rendered. No other scene was changed.")


def cmd_assemble(args):
    root = Path(args.root or ".")
    config = _load_config(root)
    manifest = _load_manifest(root)
    try:
        final = assemble_final_video(root, config, manifest)
    except RuntimeError as exc:
        print(str(exc))
        print("No final video was made. Scene videos do not exist yet.")
        return
    print(f"Final video assembled: {final}")


def cmd_status(args):
    root = Path(args.root or ".")
    manifest = _load_manifest(root)
    print(f"Scenes: {len(manifest.scenes)}")
    for s in manifest.scenes:
        folder = root / "scenes" / s.scene_id
        files = sorted(p.name for p in folder.iterdir()) if folder.exists() else []
        print(f"  {s.scene_id}: files={', '.join(files) if files else '(none)'}")


def main():
    parser = argparse.ArgumentParser(description="Modular scene system for independent 3-5 second scenes")
    sub = parser.add_subparsers(dest="command")
    p_init = sub.add_parser("init", help="Initialize project files")
    p_init.add_argument("--root", default=".")
    p_plan = sub.add_parser("plan", help="Plan scenes from narration and audio, make scene folders")
    p_plan.add_argument("--root", default=".")
    p_render = sub.add_parser("render", help="Prepare one scene folder (system only, no animation render)")
    p_render.add_argument("scene", nargs="?", help="Scene ID e.g. SC001")
    p_render.add_argument("--root", default=".")
    p_replace = sub.add_parser("replace", help="Replace one scene folder only")
    p_replace.add_argument("scene")
    p_replace.add_argument("--root", default=".")
    p_asm = sub.add_parser("assemble", help="Assemble final video from scene videos if present")
    p_asm.add_argument("--root", default=".")
    p_status = sub.add_parser("status", help="Show scene folders and files")
    p_status.add_argument("--root", default=".")
    args = parser.parse_args()
    if args.command == "init":
        cmd_init(args)
    elif args.command == "plan":
        cmd_plan(args)
    elif args.command == "render":
        cmd_render(args)
    elif args.command == "replace":
        cmd_replace(args)
    elif args.command == "assemble":
        cmd_assemble(args)
    elif args.command == "status":
        cmd_status(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()