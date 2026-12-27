# Dark Neon Vector Style Video (seconds 0-116)

A fourth version of the Monopoly documentary animation (narration seconds
0-116), rendered as a dark neon vector animation. It uses the same scenes,
elements, layout, motion and narration as the main video, but with a new
visual style.

- Same `scenes/seconds/second_000.json` ... `second_116.json`
- Same `part-1.wav` narration
- Same scenes, elements, layout and animation as the main video
- New visual style: deep indigo panels, near-black backdrops, electric cyan
  and magenta outlines, vivid neon accent fills, bright text, a dark
  perspective grid room with a glowing horizon, and a soft bloom pass
- Separate code: nothing in the main project files or the other style
  folders is changed

## Output

| Property | Value |
|---|---|
| File | `neon_style/output/final_video_neon.mp4` |
| Resolution | 2560 x 1440 (max preset, same as the main video) |
| Frame rate | 30 fps |
| Video | H.264, yuv420p, CRF 15, preset medium |
| Audio | AAC, 320 kbps (same `part-1.wav`) |

## How the style is made

1. `animator_neon.py` is a copy of the 3D-look scene code adapted for the
   neon style. It keeps the same scenes, props and character skeleton. The
   3D-only contact shadows and glossy highlights are removed so the shapes
   read as clean neon vector art.
2. `neon_render.py` patches Manim's Cairo camera. It remaps every fill and
   stroke to the neon palette at draw time:
   - light panels (paper, cards, dice, white clothes) -> deep indigo panels
   - dark ink (hair, limbs, outlines, pupils, poles) -> electric cyan
   - saturated colours (vests, flames, money, gems) -> vivid neon hues
   - large backdrops -> near-black tinted panels
   - text -> ice white or the bright neon version of its colour
3. `neon_assets.py` generates the dark grid backdrop (`neon_bg_{w}x{h}.png`)
   and a corner vignette (`vignette_{w}x{h}.png`):
   - deep navy gradient with cyan and magenta haze
   - faint wall grid, perspective floor grid and glowing horizon at world
     y = -2.95 (the same floor seam used by all scenes)
4. `compose_neon.py` uses ffmpeg to composite the foreground over the
   backdrop, add wide and tight bloom, a vignette and a saturated neon grade,
   then adds the narration audio.

## Run

```bash
# full video (default quality: max, 2560x1440)
python3 neon_style/animator_neon.py

# quick preview (720p, first N seconds)
python3 neon_style/animator_neon.py --quality preview --limit 5 \
    --output neon_style/output/preview_neon.mp4

# regenerate procedural assets only
python3 neon_style/neon_assets.py 2560 1440
```

## Files

```
neon_style/
├── animator_neon.py       # neon scene renderer (same scenes and motion)
├── neon_render.py         # Cairo neon colour pass (fills, outlines, text)
├── compose_neon.py        # backdrop + bloom + vignette + grade + audio
├── neon_assets.py         # procedural dark grid backdrop and vignette
├── config/neon.json       # resolution presets and neon style settings
├── assets/                # generated backdrop/vignette (created on first render)
├── media_render/          # Manim work folder (intermediate)
├── output/                # final_video_neon.mp4
└── README.md
```
