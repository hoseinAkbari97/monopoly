# Monopoly Documentary Animation Section

## Project Overview
Animated sequence for the Persian narration about a Monopoly game, using The Quirky Observer character in a 1950s mid-century modern OPA style. The sequence consists of 30 sequential visual beats (F001-F030) that tell the story from the game setup through the coin toss and the resulting unfair advantage.

## Project Structure

```
.
├── output/
│   └── final_video.mp4   # 116.28s animation video (1920x1080, 30fps, with audio)
│
├── scenes/
│   └── seconds/          # 117 second-by-second JSON descriptions
│       ├── second_000.json  through second_116.json
│       # Each file contains: beat_id, timestamps, narration, visual_description,
       # character pose/expression, environment, camera, animation settings
│
├── part-1.wav            # Original Persian narration audio (116.28s, 24000 Hz mono)
├── animator.py           # Manim renderer: JSON seconds -> video + narration
├── project.py            # Project CLI: describe, render, preview, report, all
├── describe_seconds.py   # (Re)writes the 117 per-second JSON descriptions
├── config/
│   └── default.json      # Quality presets and style settings
├── media_render/         # Manim work folder (intermediate, safe to delete)
├── .gitignore            # Excludes /output, media_render, __pycache__, *.env, images
└── README.md             # This file
```

## Style Variants

Four separate style folders render the same 117 scene seconds, elements,
motion and narration with a different look. They do not change the main
renderer or its output. Each folder has its own `README.md` with run
commands and details.

| Folder | Style | Output |
|---|---|---|
| `paper_style/` | Flat paper cut-out style | `paper_style/output/final_video_paper.mp4` |
| `three_d_style/` | Lit 3D-look style | `three_d_style/output/final_video_3d.mp4` |
| `neon_style/` | Dark neon vector style | `neon_style/output/final_video_neon.mp4` |
| `vintage_poster/` | 1950s vintage poster style | `vintage_poster/output/final_video_vintage.mp4` |

## Audio
- **File**: `part-1.wav`
- **Duration**: 116.28 seconds (verified via ffprobe)
- **Format**: 24000 Hz mono PCM_s16le
- **Status**: Original narrator voice, not modified, sped up, or regenerated

## 30 Storyboard Beats (F001-F030)
The animation is divided into 30 sequential beats covering:

### Opening: The game (F001-F005)
1. Main character appears, Monopoly board unfolds
2. Gestures toward board, second player appears
3. Wide shot: players opposite at table
4. Trophy/victory symbol appears above board
5. Both players move tokens toward objective

### Apparently equal conditions (F006-F011)
6. Players are strangers, awkward eye contact
7. Rulebook opening, identical rule symbols
8. Top-down symmetrical view
9. Equal starting conditions: identical money & opportunities
10. Dice (luck) vs strategy/thinking symbol
11. Balanced scale representing fair competition

### The coin toss (F012-F018)
12. Hand with coin enters scene
13. Close-up of coin between fingers
14. Coin tossed in air with rotation/motion trails
15. Both players look upward at spinning coin
16. Two possible outcomes shown (heads/tails)
17. Coin frozen in air, Persian text: «شیر یا خط?»

18. Coin lands, main character wins toss

### The unfair advantage (F019-F025)
19. Scale tilts, rules no longer equal
20. Main character receives 2X money
21. 2X comparison visualization
22. Opponent gets 1 die, main gets 2 dice
23. Both roll dice (main: 2, opponent: 1)
24. Main's token passes GO
25. Main gets 2X GO money, opponent gets smaller amount

### The result (F026-F030)
26. Wealth difference becomes visible
27. Time-lapse: main accumulates, opponent falls behind
28. Wide shot: unequal table
29. Main adjusts glasses, curious expression
30. Transition to next documentary section

## JSON Scene Descriptions
117 files (`second_000.json` through `second_116.json`) provide per-second breakdown:
- `scene_id`: Identifier (second_000, second_001, etc.)
- `audio_timestamp`: Second position (0-116)
- `beat_id`: Which of 30 beats (F001-F030)
- `beat_timestamp_start/end`: Time range for that beat
- `second_within_beat`: Position within beat (0-3.876s)
- `narration_segment`: Persian narration text
- `visual_description`: What to visualize
- `character`: `{"pose": "observer_stand|closeup|time_lapse", "expression": "neutral|curious|surprised|joyful|awkward|confused|etc}`
- `environment`: `{"background": "#F7EEDD", "style": "2d_geometric_upa"}`
- `camera`: `{"movement": "static|pan|zoom", "zoom": 1.0}`
- `animation`: `{"style": "2d_geometric", "fps": 30}`

## Rendered Video
- **Main file**: `output/final_video.mp4`
- **Dark neon variant**: `neon_style/output/final_video_neon.mp4` (see `neon_style/README.md`)
- **Duration**: 116.26 seconds (matches `part-1.wav`, 116.28s)
- **Resolution**: 1920 × 1080 pixels
- **Frame rate**: 30 fps (3488 frames)
- **Video codec**: H.264
- **Audio codec**: AAC (192 kbps)
- **Audio sync**: Frame counts follow the audio length, so the picture does not drift

## How to Continue/Modify

### Using the JSON descriptions:
Each `second_NNN.json` file describes one second of animation. To modify or continue:

1. Edit the JSON file to change visual descriptions, character pose/expression, or environment
2. Use Manim or the project's rendering pipeline to regenerate the video
3. Or use the existing `output/final_video.mp4` as the base

### Using the scene folders:
- `scenes/SC001/` through `scenes/SC033/` contain the original scene configs
- Each has `scene.json` with `scene_id`, `duration`, `audio_start`, `audio_end`, `narration`, `visual_description`, `character`, `environment`, `camera`, `animation`, `audio_fade_in/out`, `subtitles`
- These can be used with the project's `cmd_plan`, `cmd_render`, `cmd_assemble` CLI commands

### Rendering the video:
1. `animator.py` reads every `scenes/seconds/second_*.json` in order.
2. It draws the Quirky Observer and the visual for each beat (F001-F030).
3. It renders a silent video at 1920x1080, 30fps.
4. It adds the narration audio with ffmpeg and writes `output/final_video.mp4`.

Commands:
```bash
python3 animator.py                                   # full video with part-1.wav
python3 animator.py --audio other.wav                 # other narration
python3 animator.py --output output/custom.mp4        # other output path
python3 animator.py --limit 4                         # quick test, first 4 seconds
```

To add more seconds, create `second_117.json`, `second_118.json`, ... following the
same schema, then run `python3 animator.py` again. The video length always follows
the audio length.

## Project commands
```bash
python3 project.py describe          # regenerate all second JSONs
python3 project.py render            # full render (config quality)
python3 project.py render --quality high --limit 10
python3 project.py preview           # 720p, first 12 seconds
python3 project.py report            # ffprobe info
python3 project.py all               # describe + render
```

## Deliverables
- `output/final_video.mp4` - Rendered animation (116.26s, with narration)
- `scenes/seconds/second_000.json` - `scenes/seconds/second_116.json` - Per-second descriptions (117 files)
- `animator.py` - Manim renderer
- `project.py` - Project CLI
- `describe_seconds.py` - JSON description generator
- `config/default.json` - Quality presets and style
- `part-1.wav` - Original audio (116.28s)