"""Launch pinned Checkpoint 14 containers or verify their evidence offline."""

from checkpoint11 import Study, main
from dictionary_engine import ROOT
from memory_cost import EXAMPLE
import tournament_run
import tournament_stats

STUDY = Study(
    14,
    __file__,
    "tournament",
    tournament_run,
    tournament_stats,
    27,
    "confirmed",
    "shared streams and two fixed-bank comparisons",
    "Both repairs and both block 132 controls passed. The payload shortcut failed.",
    (EXAMPLE, ROOT / "tests/dictionary_witness.cpp", ROOT / "tests/interrupt_writer.c"),
    desktop_width=tournament_run.DESKTOP_WIDTH,
    smoke_blocks=tournament_run.SMOKE_BLOCKS,
)

if __name__ == "__main__":
    raise SystemExit(main(STUDY))
