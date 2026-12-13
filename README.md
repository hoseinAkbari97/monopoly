# Monopoly Documentary Animation Section

## Project Overview
Animated sequence for the Persian narration about a Monopoly game, using The Quirky Observer character in a 1950s mid-century modern OPA style. The sequence consists of 30 sequential visual beats (F001-F030) that tell the story from the game setup through the coin toss and the resulting unfair advantage.

## Project Structure

```
.
├── output/               # Rendered video and reports
│   ├── final_video.mp4   # 116.28s animation video (1920x1080, 30fps)
│   └── render_report.txt # Render properties report
│
├── scenes/               # Scene configuration folders
│   ├── SC001/ - SC033/ # 33 scene folders with scene.json configs
│   └── seconds/          # 117 second-by-second JSON descriptions
│       ├── second_000.json  through second_116.json
│       # Each file contains: beat_id, timestamps, narration, visual_description,
       # character pose/expression, environment, camera, animation settings
│
├── part-1.wav            # Original Persian narration audio (116.28s, 24000 Hz mono)
├── scene_manifest.json   # Manifest of all 33 scenes (SC001-SC033)
├── .gitignore            # Excludes /output, __pycache__, *.env, scenes/*/audio.wav, images
└── README.md             # This file
```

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
- **File**: `output/final_video.mp4`
- **Duration**: 116.28 seconds (exact match to `part-1.wav`)
- **Resolution**: 1920 × 1080 pixels
- **Frame rate**: 30 fps
- **Video codec**: libx264 (crf 18)
- **Audio codec**: AAC (192 kbps)
- **Audio sync**: Perfect sync verified with ffprobe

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

### Regenerating the video with Manim:
1. The `animator.py` file (if needed) creates a Manim scene
2. Run: `manim render -c config/default.json -ql animator.py MonopolyAnimator`
3. Output goes to `media/videos/manim/media/1080p30/MonopolyAnimator/rendered_video.mp4`

## Deliverables
- `output/final_video.mp4` - Rendered animation (116.28s)
- `scenes/seconds/second_000.json` - `scenes/seconds/second_116.json` - Per-second descriptions (117 files)
- `scenes/SC001/` - `scenes/SC033/` - Scene configs (33 folders)
- `output/render_report.txt` - Render properties report
- `part-1.wav` - Original audio (116.28s)
- `scene_manifest.json` - Project manifest