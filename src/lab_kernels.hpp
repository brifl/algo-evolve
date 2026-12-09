#pragma once
#include "lab_rules.hpp"

namespace ae::gpu {
void score_slots(Batch b);
void breed_slots(Batch b, u64 seed, u32 generation, lab::Price price, bool neutral, bool scripted);
} // namespace ae::gpu
