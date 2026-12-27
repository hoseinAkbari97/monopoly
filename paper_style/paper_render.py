"""paper_style/paper_render.py

Flat paper-cutout look, matching the reference character sheet:

  * every shape keeps its flat solid fill colour (cut paper piece)
  * every shape keeps the thin dark-brown ink outline (no heavy cartoon
    outline, no tone-on-tone swap, no edge wobble)
  * paper grain is added once, over the whole frame, in compose_paper.py

The module keeps the same `install()` / `uninstall()` API as before, so the
renderer entry point does not need to know it is a no-op.
"""

_INSTALLED = False


def install():
    """Nothing to patch: the flat paper look comes from the palette and the
    grain overlay in compose_paper.py."""
    global _INSTALLED
    _INSTALLED = True


def uninstall():
    global _INSTALLED
    _INSTALLED = False
