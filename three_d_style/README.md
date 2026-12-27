# 3D Style Video (seconds 0-116)

A third version of the Monopoly documentary animation (narration seconds
0-116), rendered as a lit 3D animation: same scenes, elements, layout and
motion as the main video, but with glossy shaded shapes, a warm sunlit
studio room, soft cast shadows, depth and a cinematic grade.

- Same `scenes/seconds/second_000.json` ... `second_116.json`
- Same `part-1.wav` narration
- Same scenes, elements, layout and animation as the main video
- New visual style: 3D-lit surfaces (light from the upper left), rounded
  tube limbs with highlights, glossy heads and glasses, layered soft
  contact shadows, a 3D room backdrop (lit plaster wall, wooden
  baseboard, polished perspective floor), soft global shadows, vignette
  and warm grade
- Separate code: nothing in the main project files is changed

## Output

| Property | Value |
|---|---|
| File | `three_d_style/output/final_video_3d.mp4` |
| Resolution | 2560 x 1440 (max preset, same as the main video) |
| Frame rate | 30 fps |
| Video | H.264, yuv420p, CRF 15, preset medium |
| Audio | AAC, 320 kbps (same `part-1.wav`) |

## How the style is made

1. `animator_3d.py` is a copy of `animator_paper.py` restyled for 3D:
   - rich warm palette: coral `#E8563A`, mustard `#F2B133`, teal `#3E9AAE`,
     blue `#2F67B8`, soft skin `#F0BC88`, dark outline `#2B1D13`
   - characters keep the same skeleton and attributes used by the scene
     animators, but gain rounded tube limbs with a highlight line, a glossy
     head highlight and rim shade, glossy glasses lenses and a soft layered
     contact shadow
   - `build_background()` is now empty: the lit 3D room comes from the
     backdrop image in the compositing step
2. `three_d_render.py` patches Manim's Cairo camera: every filled shape
   gets a soft directional light->shade gradient, and dark ink outlines on
   filled shapes are softened so edges come from light and shade.
3. `three_d_assets.py` generates the 3D room backdrop (sunlit plaster wall,
   dado rail, wooden baseboard, perspective plank floor with a light pool)
   and a soft RGBA corner vignette.
4. `compose_3d.py` composites the foreground over the room with a soft,
   offset cast shadow, the vignette and a warm contrasty grade, then muxes
   the narration audio.

## Run

```bash
# full video (default quality: max, 2560x1440)
python3 three_d_style/animator_3d.py

# quick preview (720p, first N seconds)
python3 three_d_style/animator_3d.py --quality preview --limit 5 \
    --output three_d_style/output/preview_3d.mp4

# regenerate procedural assets only
python3 three_d_style/three_d_assets.py 2560 1440
```

## Files

```
three_d_style/
├── animator_3d.py       # 3D-style renderer (copy of animator_paper.py, restyled)
├── three_d_render.py    # Cairo shading patch (gradient fills, soft outlines)
├── compose_3d.py        # room backdrop + soft shadow + vignette + grade + audio
├── three_d_assets.py    # procedural 3D room backdrop and vignette generator
├── config/three_d.json  # resolution presets and style settings
├── assets/              # generated backdrop/vignette (created on first render)
├── media_render/        # Manim work folder (intermediate)
├── output/              # final_video_3d.mp4
└── README.md
```
