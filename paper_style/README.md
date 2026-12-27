# Paper-Cutout Style Video (seconds 0-116)

A second version of the Monopoly documentary animation (narration seconds 0-116)
in the flat paper-cutout style of the reference character sheet:
warm cream paper backdrop, flat cut-paper fills, thin dark-brown ink outlines,
and simple puppet characters with pivot joints.

- Same `scenes/seconds/second_000.json` ... `second_116.json`
- Same `part-1.wav` narration
- Same scenes, elements, layout and animation as the main video
- New visual style: flat paper pieces on cream paper (no heavy textures,
  no bulky outlines, no deep shadows)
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
   - the flat palette from the reference sheet: cream paper `#F5EDD9`,
     ink brown `#3A2A1D`, coral red `#E2533C`, mustard yellow `#F0B233`,
     teal `#4E9BAA`, blue `#2F62A6`, soft tan skin `#F1C18C`
   - characters drawn as clean paper puppets: round head, hair curl,
     round glasses, two-colour vest with lapels, teal shirt and shorts,
     dark stick limbs, red / yellow pivot dots at every hinge
   - `build_background()` draws the room elements (floor strip, baseboard,
     corner line, lamp, scattered papers) as flat cut paper on cream
2. `paper_render.py` keeps every shape flat with its thin ink outline
   (same `install()` API as before, now a no-op).
3. `paper_assets.py` generates the cream paper backdrop with very light
   mottle and fibre, plus a light paper-grain overlay.
4. `compose_paper.py` composites the foreground over the paper sheet with a
   small, tight, low-opacity shadow, a light paper-grain multiply, a gentle
   warm grade and the narration audio.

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
├── paper_render.py       # flat-fill switch (no shape patching any more)
├── compose_paper.py      # paper sheet + tight shadow + light grain + audio mux
├── paper_assets.py       # procedural cream paper sheet and grain generator
├── config/paper.json     # resolution presets and style settings
├── assets/               # generated textures (created on first render)
├── media_render/         # Manim work folder (intermediate)
├── output/               # final_video_paper.mp4
└── README.md
```
