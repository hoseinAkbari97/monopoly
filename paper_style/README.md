# Paper-Cutout Style Video (seconds 0-116)

A second version of the Monopoly documentary animation (narration seconds 0-116)
in the handmade paper-collage style of `sample2.jpg`.

- Same `scenes/seconds/second_000.json` ... `second_116.json`
- Same `part-1.wav` narration
- Same scenes, elements, layout and animation as the main video
- New visual style: layered felt / corrugated paper / woven cloth / painted paper
  cutouts on a painted sky-blue wooden board
- Separate code: nothing in the main project files is changed

## Output

| Property | Value |
|---|---|
| File | `paper_style/output/final_video_paper.mp4` |
| Resolution | 2560 x 1440 (max preset, same as the main video) |
| Frame rate | 30 fps |
| Video | H.264, yuv420p, CRF 15, preset medium |
| Audio | AAC, 320 kbps (same `part-1.wav`) |

## How the style is made

1. `animator_paper.py` is a separate copy of `animator.py` with:
   - the paper-collage colour palette sampled from `sample2.jpg`
     (crimson felt, mustard, olive green, cream/kraft papers, terracotta skin,
     ink-brown edges, painted sky-blue board)
   - `build_background()` draws the same room elements (floor strip,
     baseboard/corner lines, lamp, scattered papers) as cut paper, without
     the full-frame wall so the board shows behind them
   - `config.transparent = True`: Manim writes a transparent foreground
     (qtrle `.mov` with alpha)
2. `paper_render.py` patches the Cairo camera while Manim renders, so the
   collage look is built into every shape:
   - every filled shape is filled with a real material texture chosen from its
     colour: felt (reds, dark pieces), corrugated/ribbed paper (mustard, yellow,
     brown cardboard), knit paper (cream/white), woven cloth (tan/blue),
     embossed paper towel (whites), painted paper (greens/olive/blues) and
     kraft paper (tan/brown wrappers)
   - the thick dark cartoon outline on filled pieces is replaced by a thin,
     darker shade of the piece's own paper colour; small drawn features
     (glasses, pupils, text) keep their ink lines
   - shape edges get a small smooth hand-cut wobble
   Textures are clipped exactly to each shape, move and rotate with it, and
   stay sharp at any resolution.
3. `paper_assets.py` generates the procedural backdrop: bright sky-blue painted
   wooden board with fine horizontal grain and brushed variation, plus a light
   paper-grain overlay.
4. `compose_paper.py` composites the foreground over the board with a soft
   drop shadow from the foreground alpha, a light paper-grain multiply, a
   gentle grade/sharpen and the narration audio.

## Run

```bash
# full video (default quality: max, 2560x1440)
python3 paper_style/animator_paper.py

# quick preview (720p, first N seconds)
python3 paper_style/animator_paper.py --quality preview --limit 5 \
    --output paper_style/output/preview_paper.mp4

# regenerate procedural assets only
python3 paper_style/paper_assets.py 2560 1440
```

## Files

```
paper_style/
├── animator_paper.py     # paper-style renderer (copy of animator.py, styled)
├── paper_render.py       # per-shape paper/felt/cloth textures + cut edges
├── compose_paper.py      # board + drop shadow + light grain + audio mux
├── paper_assets.py       # procedural wood board and paper grain generator
├── config/paper.json     # resolution presets and style settings
├── assets/               # generated textures (created on first render)
├── media_render/         # Manim work folder (intermediate)
├── output/               # final_video_paper.mp4
└── README.md
```
