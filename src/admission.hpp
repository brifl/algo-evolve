#pragma once

#include "data.hpp"

namespace ae {
// All quantities use the same unit (bytes for a real plan, MiB for the sizing vector).
struct Capacity {
    Count context, fixed, world, scratch_fixed, scratch_per_world, quantum;
    Count reservation(Count batch) const;
    Count peak(Count batch) const;
    Count admit(Count requested, Count cap, Count ceiling, Count free_after_headroom) const;
};

Count aligned(Count value, Count quantum);
void capacity_conformance(const Json& vector);
} // namespace ae
