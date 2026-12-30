"""The renders show all layers, whatever was plotted last or is hidden in the PCB editor."""

from __future__ import annotations

import json
import re

from conftest import BOARD, copy_demo, run_fab
from PIL import Image, ImageChops

# The last plot had no copper layers.
NO_COPPER = "(layerselection 0x00000000_00000000_55555555_55555580)"
# Only F.Cu is visible in the PCB editor, so the solder mask and the silkscreen are hidden.
ONLY_F_CU = {"board": {"visible_layers": "00000000_00000000_00000000_00000001"}, "meta": {"version": 5}}


def render(project):
    result = run_fab("render", str(project))
    assert result.returncode == 0, result.stderr[-3000:]
    images = {}
    for side in ("top", "bottom"):
        with Image.open(project / f"build/render/{BOARD}-{side}.png") as image:
            images[side] = image.convert("RGB")
    return images


def test_render_shows_all_layers(tmp_path):
    fast = '\n[render]\nargs = ["--quality", "basic", "--background", "opaque", "-w", "480", "-h", "360"]\n'
    projects = {name: copy_demo(tmp_path / name) for name in ("normal", "hidden")}
    for project in projects.values():
        with (project / "kicad-fab.toml").open("a", encoding="utf-8") as stream:
            stream.write(fast)

    board = projects["hidden"] / f"{BOARD}.kicad_pcb"
    text, count = re.subn(r"\(layerselection [^)]*\)", NO_COPPER, board.read_text(encoding="utf-8"))
    assert count == 1
    board.write_text(text, encoding="utf-8")
    prl = projects["hidden"] / f"{BOARD}.kicad_prl"
    prl.write_text(json.dumps(ONLY_F_CU), encoding="utf-8")

    normal, hidden = render(projects["normal"]), render(projects["hidden"])
    for side, image in normal.items():
        assert len(image.getcolors(1 << 24)) > 10, side
        assert ImageChops.difference(image, hidden[side]).getbbox() is None, side
    assert json.loads(prl.read_text(encoding="utf-8")) == ONLY_F_CU
