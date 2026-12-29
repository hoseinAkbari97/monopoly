# Vintage Poster Style Video (seconds 0-116)

A fifth version of the Monopoly documentary animation (narration seconds
0-116), printed as a 1950s vintage poster. It uses the same scenes,
elements, layout, motion and narration as the main video, but with a new
printed-ink look.

- Same `scenes/seconds/second_000.json` ... `second_116.json`
- Same `part-1.wav` narration
- Same scenes, elements, layout and animation as the main video
- New visual style: aged cream poster stock, a five-ink screenprint palette
  (brown ink, brick red, poster yellow, sea teal, deep ink blue) with olive
  green and faded salmon, heavy block-print outlines, a printed sunburst
  behind the action, letterpress caption plates, a halftone dot screen, a
  decorative printed border with registration marks, and a warm faded grade
- Separate code: nothing in the main project files or the other style
  folders is changed

## Output

| Property | Value |
|---|---|
| File | `vintage_poster/output/final_video_vintage.mp4` |
| Resolution | 2560 x 1440 (max preset, same as the main video) |
| Frame rate | 30 fps |
| Video | H.264, yuv420p, CRF 15, preset medium |
| Audio | AAC, 320 kbps (same `part-1.wav`) |

## What makes this style different

| | Flat paper style | Vintage poster style |
|---|---|---|
| Colour | full pastel palette | five printing inks on cream paper |
| Outlines | thin brown ink | heavier block-print ink edges |
| Light | flat, even | printed sunburst rays and a cream halo |
| Captions | dark plate, light text | cream letterpress plate, ink text |
| Texture | light paper grain | halftone dot screen, fibre, foxing spots |
| Frame | none | printed poster border with corner blocks |
| Edges | clean | warm darkened paper edges |
| Grade | neutral warm | faded, warm highlights, cool ink |

## How the style is made

1. `vintage_render.py` patches Manim's Cairo camera. It remaps every fill
   and stroke at draw time onto the ink set:
   - light panels (paper, cards, dice, white clothes) -> paper cream
   - dark ink (hair, limbs, outlines, pupils, poles) -> brown ink
   - saturated colours -> brick red, poster yellow, orange, sea teal, deep
     ink blue, olive green, faded salmon or warm skin
   - warm muted tones (skin, wood, brown) -> warm tan overprint
   - text -> brown ink on light plates, paper cream on dark plates
   - every outline is drawn 1.3x wider, so edges read as real ink
2. `animator_vintage.py` is the scene renderer. It keeps the scenes, props
   and character skeleton of the other styles and adds:
   - a printed sunburst of poster-yellow and brick-red rays behind the action
     (`build_background`), plus a cream halo disc
   - letterpress captions: cream plate, brown rule, thin teal rule, ink text
   - a poster-yellow `VS` burst in the face-off scene
3. `vintage_assets.py` generates, from fixed seeds:
   - `paper_bg_{w}x{h}.png` - aged cream stock (mottle, fibre, foxing, warm
     aged edges)
   - `halftone_{w}x{h}.png` - 45 degree dot screen, uneven ink density
   - `poster_frame_{w}x{h}.png` - heavy ink rule, thin teal rule, mustard
     corner blocks, red diamonds, registration marks. The bottom margin is
     narrower so the rule does not cross the caption plate.
   - `paper_grain_{w}x{h}.png` - fibre texture for a multiply pass
   - `edge_burn_{w}x{h}.png` - warm darkened paper edges
4. `compose_vintage.py` uses ffmpeg to stack paper, artwork, dot screen,
   poster frame, edge burn and fibre grain, then adds the faded print grade
   and the narration audio.

## Run

```bash
# full video (default quality: max, 2560x1440)
python3 vintage_poster/animator_vintage.py

# quick preview (720p, first 5 seconds)
python3 vintage_poster/animator_vintage.py --quality preview --limit 5 \
    --output vintage_poster/output/preview_vintage.mp4

# regenerate procedural assets only
python3 vintage_poster/vintage_assets.py 2560 1440
```

Preview renders write Manim work files to `vintage_poster/media_render/`,
which is safe to delete.

## Files

```
vintage_poster/
├── animator_vintage.py    # vintage scene renderer (same scenes and motion)
├── vintage_render.py      # Cairo five-ink colour pass (fills, outlines, text)
├── compose_vintage.py     # paper + dots + frame + edges + grain + grade + audio
├── vintage_assets.py      # procedural paper, halftone, frame, grain, edge burn
├── config/vintage.json    # resolution presets and vintage style settings
├── assets/                # generated paper, screen and frame (created on render)
├── media_render/          # Manim work folder (intermediate)
├── output/                # final_video_vintage.mp4
└── README.md
```
