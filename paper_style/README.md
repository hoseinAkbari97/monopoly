# Paper-Cutout Style Video (seconds 0-116)

A second version of the Monopoly documentary animation (narration seconds 0-116)
in the handmade paper-collage style of `sample2.jpg`.

- Same `scenes/seconds/second_000.json` ... `second_116.json`
- Same `part-1.wav` narration
- Same scenes, elements, layout and animation as the main video
- New visual style: felt / paper collage on a painted sky-blue wooden board
- Separate code: nothing in the main project files is changed

## Output

| Property | Value |
|---|---|
| File | `paper_style/output/final_video_paper.mp4` |
| Resolution | 3840 x 2160 (4K, main video is 2560 x 1440) |
| Frame rate | 30 fps |
| Video | H.264, yuv420p, CRF 15, preset slow |
| Audio | AAC, 320 kbps (same `part-1.wav`) |

## How the style is made

1. `animator_paper.py` is a separate copy of `animator.py` with:
   - a paper-collage colour palette sampled from `sample2.jpg`
     (felt red, mustard, olive green, cream/kraft papers, terracotta skin,
     dark ink-brown edges, painted sky-blue board)
   - `build_background()` draws the same room elements (floor strip,
     baseboard/corner lines, lamp, scattered papers) as cut paper, without
     the full-frame wall so the board shows behind them
   - `config.transparent = True`: Manim writes a transparent foreground
     (qtrle `.mov` with alpha)
2. `paper_assets.py` generates the procedural assets:
   - painted sky-blue wooden board backdrop with grain, plank seams and
     brush strokes
   - warm paper/fabric fibre texture (pulp blotches, fibres, weave, grain)
3. `compose_paper.py` composites the foreground over the board with:
   - a soft drop shadow made from the foreground alpha (cut-paper depth)
   - the paper/fibre texture multiplied over the whole frame
   - a light grade, sharpening and film grain
   - the narration audio

## Run

```bash
# full 4K video (default quality: max)
python3 paper_style/animator_paper.py

# quick preview (720p, first N seconds)
python3 paper_style/animator_paper.py --quality preview --limit 5 \
    --output paper_style/output/preview_paper.mp4

# regenerate procedural assets only
python3 paper_style/paper_assets.py 3840 2160
```

## Files

```
paper_style/
├── animator_paper.py     # paper-style renderer (copy of animator.py, styled)
├── compose_paper.py      # board + drop shadow + paper texture + audio mux
├── paper_assets.py       # procedural wood board and paper texture generator
├── config/paper.json     # 4K preset and style settings
├── assets/               # generated textures (created on first render)
├── media_render/         # Manim work folder (intermediate)
├── output/               # final_video_paper.mp4
└── README.md
```
