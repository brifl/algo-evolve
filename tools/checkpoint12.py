"""Launch the pinned memory-cost comparison or rebuild its sealed report offline."""

import memory_run
import memory_stats
from checkpoint11 import Study, main
from memory_cost import EXAMPLE

STUDY = Study(
    12,
    __file__,
    "memory-cost",
    memory_run,
    memory_stats,
    24,
    memory_stats.PRIMARY,
    "matched execution and verified schedule paths",
    "Both repairs and both block 132 controls passed. The payload shortcut failed.",
    (EXAMPLE,),
)

if __name__ == "__main__":
    raise SystemExit(main(STUDY))
