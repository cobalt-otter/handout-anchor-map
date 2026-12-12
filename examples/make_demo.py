"""Create a small fictional ecology handout in a fresh directory."""

import argparse
import textwrap
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

ORCHARD = (
    "Orchard transect",
    "Walk slowly from the first apple tree to the last pear tree. Count each "
    "type of pollinator only once per blossom. Compare activity in sun and shade.",
)
BROOK = (
    "Brook survey",
    "Sketch the curve of the stream and mark the gravel beds on your map. "
    "Which bank shows signs of erosion? Explain how the current moves loose soil.",
)
DUNES = (
    "Dune succession",
    "Look for young grasses on the windward slope. Trace the trail of sand "
    "behind a clump of stems and predict how its shape might change after a storm.",
)
FUNGI = (
    "Fungi and fallen wood",
    "Draw the bracket fungi on a fallen log. Note where moss grows nearby. "
    "Consider how a decomposer returns nutrients to the soil beneath the canopy.",
)
SHORE = (
    "Tide pools",
    "Compare the shells left in a shallow pool with the rocks along its rim. "
    "Find evidence of grazing and describe the texture of the wet surfaces.",
)
MARSH = (
    "Reed beds",
    "Listen to the calls of nesting birds. Plot their directions on a compass "
    "rose and discuss why tall reeds shelter a different community from open water.",
)
INTRO = (
    "Field notebook",
    "Before the walk, record the weather and choose a scale for your sketches. "
    "Leave space next to each observation to add a question for the class.",
)
POND = (
    "Pond depth",
    "Record the depth at three points along the jetty. Compare your readings "
    "with last spring and mark the high water line on your drawing.",
)

OLD = [ORCHARD, BROOK, DUNES, FUNGI, SHORE + MARSH, POND]
NEW = [DUNES, BROOK, INTRO, ORCHARD, FUNGI, FUNGI, SHORE, MARSH,
       (POND[0], POND[1].replace("three", "five"))]


def write_pdf(path: Path, pages: list[tuple[str, ...]]) -> None:
    canvas = Canvas(str(path), pagesize=(540, 440), invariant=1)
    canvas.setTitle("Field journal | Synthetic teaching example")
    canvas.setAuthor("Handout Anchor Map")
    for number, sections in enumerate(pages, 1):
        canvas.setFillColor(HexColor("#166451"))
        canvas.rect(36, 393, 21, 5, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(66, 392, "FIELD JOURNAL    /    OBSERVATION LAB")
        for start in range(0, len(sections), 2):
            y = 333 - 143 * (start // 2)
            canvas.setFillColor(HexColor("#123441"))
            canvas.setFont("Times-Bold", 26)
            canvas.drawString(36, y, sections[start])
            canvas.setFont("Helvetica", 14)
            for i, line in enumerate(textwrap.wrap(sections[start + 1], width=60)):
                canvas.drawString(36, y - 32 - 21 * i, line)
        canvas.setFillColor(HexColor("#45665E"))
        canvas.setFont("Helvetica", 10)
        canvas.drawRightString(504, 28, f"Page {number} of {len(pages)}")
        canvas.showPage()
    canvas.save()


def create(directory: Path) -> None:
    directory.mkdir()
    write_pdf(directory / "old.pdf", OLD)
    write_pdf(directory / "new.pdf", NEW)
    (directory / "assigned.txt").write_text("3,1-2\n3\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory to create")
    args = parser.parse_args()
    try:
        create(args.directory)
    except OSError as exc:
        parser.error(str(exc))
