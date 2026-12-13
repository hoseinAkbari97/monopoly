"""Scene engine for the modular system. System-only: folder setup, no rendering."""

import json
from pathlib import Path
from typing import Dict, Any, Optional


def ensure_scene_folder(root: Path, scene: Any) -> Dict[str, Any]:
    """Create the scene folder structure. Returns dict with scene_id and scene_dir."""
    scene_id = scene.scene_id
    scene_dir = Path(root) / "scenes" / scene_id
    scene_dir.mkdir(parents=True, exist_ok=True)

    # Write scene.json config
    config_dict = scene.to_dict()
    (scene_dir / "scene.json").write_text(
        json.dumps(config_dict, indent=2), encoding="utf-8"
    )

    # Ensure assets/ subfolder exists
    (scene_dir / "assets").mkdir(parents=True, exist_ok=True)

    return {"scene_id": scene_id, "scene_dir": str(scene_dir)}


def render_scene_stub(scene: Any, root: Path, config: dict) -> Dict[str, Any]:
    """Stub render: only ensures the scene folder/config. No animation render.
    This is intentional for the system-only rebuild phase.
    """
    result = ensure_scene_folder(Path(root), scene)
    # Extract audio segment from narration.wav into scene_dir/audio.wav (preserves original voice)
    try:
        audio_src = Path(root) / config.get("narration_audio", "input/narration.wav")
        if audio_src.exists():
            import subprocess
            out = Path(result["scene_dir"]) / "audio.wav"
            cmd = [
                "ffmpeg", "-y",
                "-ss", str(scene.audio_start),
                "-t", str(scene.duration),
                "-i", str(audio_src),
                "-c:a", "pcm_s16le",
                "-ar", "48000",
                str(out),
            ]
            subprocess.run(cmd, capture_output=True, timeout=30)
    except Exception:
        pass  # audio extraction is best-effort in system-only mode
    return result


def assemble_final_video(project_root: Path, config: dict, manifest: Any) -> str:
    """Assemble final video from scene video files if they exist.

    System-only mode: checks for scene video.mp4 files and concatenates them
    via ffmpeg if present. Raises RuntimeError if none found.
    """
    scenes_dir = Path(project_root) / "scenes"
    video_paths = []
    ids = manifest.ordered_ids()
    for sid in ids:
        p = scenes_dir / sid / "video.mp4"
        if p.exists():
            video_paths.append(str(p))
        else:
            print(f"WARNING: missing video {p}")

    if not video_paths:
        raise RuntimeError("No scene videos found to assemble (none present in system-only mode).")

    # Build concat list and run ffmpeg concat
    output_dir = Path(project_root) / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    list_path = output_dir / "concat_list.txt"
    with open(list_path, "w", encoding="utf-8") as f:
        for vp in video_paths:
            f.write(f"file '{vp}'\n")

    final_path = output_dir / "final_video.mp4"
    import subprocess
    codec = config.get("codec_video", "libx264")
    crf = str(config.get("crf", 18))
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_path),
        "-c:v", codec, "-crf", crf,
        "-pix_fmt", "yuv420p",
        str(final_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg assemble failed: {result.stderr[-500:]}")
    return str(final_path)