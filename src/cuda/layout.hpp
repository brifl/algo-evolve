#pragma once
#include "../machine.hpp"

#include <cstddef>
#include <cstdint>

// Plain, fixed-width host/device transfer types. Offsets are in bytes relative to
// one complete world. Every lane keeps its logical state across kernel launches.
namespace ae::gpu {
using u8 = std::uint8_t;
using u32 = std::uint32_t;
using u64 = unsigned long long;

struct Program {
    Row main[64], defs[8][8];
    u8 main_length, lengths[8];
    u64 invocation[8], carry;
};

struct Binding {
    u8 id, next, regs[4];
};

struct Lane {
    u64 lifetime_left, frame_left, work, minimum, invoke_price;
    u32 ports[4], regs[8], staged, delivered;
    Binding stack[3];
    u8 root, depth, bank;
    bool valid, delivered_valid;
    Status stop;
};

struct Wiring {
    u32 input[4];
    u32 output;
};

struct Layout {
    u64 world_bytes, genome_stride, offspring, states, memory, touched, signals;
    u64 scores, receipts, scratch, scripts, replicate, dictionary;
    u32 population, episodes, words, sites, site_capacity;
    bool vm;
};

struct Summary {
    u64 correct, completed, work, faults, invocation, carry;
};

struct Counters {
    u32 yielded, breed_error;
    Summary total;
};

struct Batch {
    unsigned char* worlds;
    Counters* counters;
    Layout layout;
    u64 active_bank{};
    u64 count; // number of live episode lanes
};

struct Inputs {
    u32 port[4];
};
inline constexpr int staged_inputs = -2;

void warm_kernels();
void reset(Batch batch, u64 lifetime);
void begin(Batch batch, u64 frame_limit, Inputs inputs, int recall_frame);
void advance(Batch batch, u64 slice, Wiring wiring);
void summarize(Batch batch);
} // namespace ae::gpu
