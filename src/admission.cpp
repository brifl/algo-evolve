#include "admission.hpp"

#include <algorithm>
#include <iostream>

namespace ae {
Count aligned(Count value, Count quantum) {
    require(quantum != 0, "zero allocation granularity");
    auto remainder = value % quantum;
    return remainder ? sum(value, quantum - remainder) : value;
}

Count Capacity::reservation(Count batch) const {
    return aligned(sum(sum(fixed, scratch_fixed), product(batch, sum(world, scratch_per_world))),
                   quantum);
}

Count Capacity::peak(Count batch) const {
    return sum(context, reservation(batch));
}

Count Capacity::admit(Count requested, Count cap, Count ceiling, Count free_after_headroom) const {
    // Context is already resident when the free-memory reading is taken.
    require(quantum != 0, "zero allocation granularity");
    Count available = std::min(ceiling - std::min(ceiling, context), free_after_headroom);
    available -= available % quantum;
    auto base = sum(fixed, scratch_fixed);
    auto unit = sum(world, scratch_per_world);
    require(unit > 0, "empty world allocation");
    if (available < base) {
        return 0;
    }
    return std::min({requested, cap, (available - base) / unit});
}

void capacity_conformance(const Json& v) {
    auto get = [&](const char* key) { return natural(v.at(key)); };
    Capacity c{get("context"),
               get("fixed"),
               get("world_per_replicate"),
               get("scratch_fixed"),
               get("scratch_per_replicate"),
               1};
    auto test = [&](const char* key, Count actual, Count expected) {
        require(actual == expected, "capacity_mib." + std::string(key) + ": expected " +
                                        std::to_string(expected) + ", actual " + std::to_string(actual));
    };
    auto batch = c.admit(max_count, max_count, get("ceiling"), max_count);
    test("admitted", batch, get("admitted"));
    test("peak", c.peak(batch), get("peak"));
    test("next_peak", c.peak(sum(batch, 1)), get("next_peak"));
    test("minimum_one", c.peak(1), get("minimum_one"));
    test("workload_limited", c.admit(4, max_count, get("ceiling"), max_count), 4);
    test("one_world_refusal", c.admit(1, 1, c.peak(1) - 1, max_count), 0);
    test("external_headroom", c.admit(1, 1, max_count, c.reservation(1) - 1), 0);
    std::cout << "PASS capacity_mib batch=" << batch << " peak=" << c.peak(batch)
              << " next_peak=" << c.peak(batch + 1) << " workload_limited=4 minimum_one=" << c.peak(1)
              << " (one unit below refused)\n";
}
} // namespace ae
