#pragma once

#include "cuda/layout.hpp"
#include "philox.hpp"

// Value-only lab-v1 rules shared by the scalar and CUDA breeding loops.
// The active parent is immutable. Each proposal edits its reserved child slot.
#ifdef __CUDACC__
#define LAB_FN __host__ __device__ inline
#else
#define LAB_FN inline
#endif

namespace ae::lab {
using namespace gpu;

enum class Edit : u8 { Copy, Replace, Insert, Delete, Factor, Inline, Drop, Elite, Table, Signal };
enum class Result : u8 {
    Applied,
    Copy,
    Elite,
    NotCall,
    Length,
    Forbidden,
    Registers,
    Interior,
    MissingPair,
    Full,
    Empty,
    Referenced,
    Cycle,
    Depth,
    Overflow,
    DrawLimit
};

struct Score {
    u64 correct{}, completed{}, work{}, invocation{}, bytes{}, carry{}, faults{};
};

struct Proposal {
    Edit op{};
    int body{-1}, pos{}, bit{};
    Row row{};
};

struct Receipt {
    Proposal edit{};
    u32 parent{}, pair[2]{};
    bool tie{};
    Result result{};
};

struct Script {
    u32 pair[2];
    Proposal edit;
};

struct Price {
    u64 scale[3], preferred[3], evaluation_work;
    int mode;
};

// Scratch is per destination, explicitly charged in the arena.
struct Scratch {
    Row replacement[8];
    u8 tiers[8], expanded[8];
};

struct Stream {
    u64 seed;
    u32 replicate, generation, slot, domain, draw{}, block[4]{};
    bool exhausted{};

    LAB_FN u32 uniform(u32 n) {
        const u64 range = 1ull << 32, end = range - range % n;
        for (;;) {
            if (draw == (1u << 26)) {
                exhausted = true;
                return 0;
            }
            if (!(draw % 4)) {
                block[0] = replicate;
                block[1] = generation;
                block[2] = slot;
                block[3] = (domain << 24) + draw / 4;
                philox_block(block, u32(seed), u32(seed >> 32));
            }
            u32 word = block[draw++ % 4];
            if (word < end) {
                return word % n;
            }
        }
    }
};

LAB_FN int compare(const Score& a, const Score& b) {
    if (a.correct != b.correct) {
        return a.correct > b.correct ? -1 : 1;
    }
    if (a.completed != b.completed) {
        return a.completed > b.completed ? -1 : 1;
    }
    if (a.work + a.invocation != b.work + b.invocation) {
        return a.work + a.invocation < b.work + b.invocation ? -1 : 1;
    }
    if (a.bytes + a.carry != b.bytes + b.carry) {
        return a.bytes + a.carry < b.bytes + b.carry ? -1 : 1;
    }
    return 0;
}

template<class S>
LAB_FN Receipt select(const S* scores, u32 n, Stream& rng, const Script* script, bool neutral,
                      const u32* priority = nullptr) {
    Receipt r{};
    if (!rng.slot) {
        r.edit.op = Edit::Elite;
    }
    if (neutral) {
        r.parent = rng.uniform(n);
        return r;
    }
    if (!rng.slot) {
        for (u32 i = 1; i < n; ++i) {
            int order = compare(scores[i], scores[r.parent]);
            if (order < 0) {
                r.parent = i;
                r.tie = false;
            }
            if (order == 0) {
                r.tie = true;
                if (priority && priority[i] < priority[r.parent])
                    r.parent = i;
            }
        }
    } else {
        for (int i = 0; i < 2; ++i) {
            r.pair[i] = script ? script->pair[i] : rng.uniform(n);
        }
        const auto a = r.pair[0], b = r.pair[1];
        int order = compare(scores[a], scores[b]);
        r.tie = order == 0 && a != b;
        const bool first = priority ? priority[a] < priority[b] : a < b;
        r.parent = order < 0 || (order == 0 && first) ? a : b;
    }
    return r;
}

LAB_FN int registers(Op op) {
    if (op == Op::Call) {
        return 4;
    }
    if (op == Op::Add || op == Op::Mul || op == Op::Slt) {
        return 3;
    }
    if (op == Op::Ld || op == Op::St) {
        return 2;
    }
    return op == Op::End ? 0 : 1;
}

LAB_FN u8 operand(const Row& r, int i) {
    return i == 0 ? r.x : i == 1 ? r.y : i == 2 ? r.z : u8(r.k);
}

LAB_FN void bind(Row& r, int i, u8 value) {
    if (i == 0) {
        r.x = value;
    } else if (i == 1) {
        r.y = value;
    } else if (i == 2) {
        r.z = value;
    } else {
        r.k = (r.k & ~255u) | value;
    }
}

LAB_FN int ids(const Program& p, u8* occupied) {
    int count = 0;
    for (int i = 0; i < 8; ++i) {
        if (p.lengths[i]) {
            occupied[count++] = i;
        }
    }
    return count;
}

LAB_FN Row generate_row(Stream& rng, bool main, int main_length, const u8* occupied, int count) {
    int base = main ? 10 : 6;
    int index = rng.uniform(base + (count != 0));
    Row r{index == base ? Op::Call : Op(index)};
    for (int i = 0; i < registers(r.op); ++i) {
        bind(r, i, rng.uniform(main ? 8 : 4));
    }
    if (r.op == Op::Imm) {
        constexpr u32 literals[]{0, 1, 2, 3, 0xffffffffu, 0xfffffffeu};
        r.k = literals[rng.uniform(6)];
    }
    if (r.op == Op::In) {
        r.k = rng.uniform(4);
    }
    if (r.op == Op::Jnz) {
        r.k = rng.uniform(main_length + 1);
    }
    if (r.op == Op::Call) {
        r.k |= u32(occupied[rng.uniform(count)]) << 8;
    }
    return r;
}

LAB_FN Proposal propose_kind(Stream& rng, const Program& p, Edit kind) {
    Proposal e{};
    e.op = kind;
    if (e.op == Edit::Copy) {
        return e;
    }
    u8 occupied[8];
    int count = ids(p, occupied);
    if (e.op == Edit::Drop) {
        if (count) {
            e.body = occupied[rng.uniform(count)];
        }
        return e;
    }
    int choice = rng.uniform(count + 1);
    if (choice) {
        e.body = occupied[choice - 1];
    }
    bool main = e.body < 0;
    int length = main ? p.main_length : p.lengths[e.body];
    e.pos = rng.uniform(length + (e.op == Edit::Insert));
    if (e.op == Edit::Insert || e.op == Edit::Replace) {
        e.row = generate_row(rng, main, p.main_length + (main && e.op == Edit::Insert), occupied, count);
    }
    return e;
}

LAB_FN Proposal propose(Stream& rng, const Program& p) {
    return propose_kind(rng,p,Edit(rng.uniform(7)));
}

LAB_FN u64 genome_bytes(const Program& p) {
    u64 bytes = 4 + 8 * p.main_length;
    for (int i = 0; i < 8; ++i) {
        if (p.lengths[i]) {
            bytes += 4 + 8 * p.lengths[i];
        }
    }
    return bytes;
}

// Resolve the acyclic graph bottom up, including retained, unreachable definitions.
LAB_FN Result validate(Program& p, Scratch& s, const Price& price) {
    u64 peak[3]{};
    p.carry = 0;
    for (int i = 0; i < 8; ++i) {
        s.tiers[i] = 0;
        p.invocation[i] = 0;
    }
    for (int pass = 0; pass < 8; ++pass) {
        for (int i = 0; i < 8; ++i) {
            if (!p.lengths[i] || s.tiers[i]) {
                continue;
            }
            int tier = 1, size = 0;
            for (int j = 0; j < p.lengths[i]; ++j) {
                Row r = p.defs[i][j];
                if (r.op != Op::Call) {
                    ++size;
                    continue;
                }
                int child = r.k >> 8;
                if (!s.tiers[child]) {
                    tier = 0;
                    break;
                }
                if (tier <= s.tiers[child]) {
                    tier = s.tiers[child] + 1;
                }
                size += s.expanded[child];
            }
            if (!tier) {
                continue;
            }
            if (tier > 3 || size > 64) {
                return Result::Depth;
            }
            s.tiers[i] = tier;
            s.expanded[i] = size;
            if (!price.mode || price.preferred[tier - 1] >= u64(size)) {
                continue;
            }
            int power = size - price.preferred[tier - 1];
            u64 factor = power == 64 ? ~0ull : (1ull << power) - 1;
            if (price.scale[tier - 1] > ~0ull / factor) {
                return Result::Overflow;
            }
            u64 charge = price.scale[tier - 1] * factor;
            if (price.mode == 1) {
                if (p.carry > ~0ull - charge) {
                    return Result::Overflow;
                }
                p.carry += charge;
            } else {
                p.invocation[i] = charge;
                if (peak[tier - 1] < charge) {
                    peak[tier - 1] = charge;
                }
            }
        }
    }
    for (int i = 0; i < 8; ++i) {
        if (p.lengths[i] && !s.tiers[i]) {
            return Result::Cycle;
        }
    }
    u64 cost = 1;
    for (auto n : peak) {
        if (n > ~0ull - cost) {
            return Result::Overflow;
        }
        cost += n;
    }
    if (price.evaluation_work > ~0ull / cost || p.carry > ~0ull - genome_bytes(p)) {
        return Result::Overflow;
    }
    return Result::Applied;
}

LAB_FN Result apply(Program& p, const Proposal& e, Scratch& s, const Price& price) {
    if (e.op == Edit::Elite) {
        return Result::Elite;
    }
    if (e.op == Edit::Copy) {
        return Result::Copy;
    }
    if (e.op == Edit::Drop) {
        if (e.body < 0) {
            return Result::Empty;
        }
        for (int b = -1; b < 8; ++b) {
            int length = b < 0 ? p.main_length : p.lengths[b];
            const Row* body = b < 0 ? p.main : p.defs[b];
            for (int j = 0; j < length; ++j) {
                if (body[j].op == Op::Call && int(body[j].k >> 8) == e.body) {
                    return Result::Referenced;
                }
            }
        }
        p.lengths[e.body] = 0;
        return validate(p, s, price);
    }
    bool main = e.body < 0;
    Row* body = main ? p.main : p.defs[e.body];
    u8& length = main ? p.main_length : p.lengths[e.body];
    if (e.pos < 0 || e.pos >= length + (e.op == Edit::Insert)) {
        return Result::Length;
    }
    int removed = 1, added = 1;
    Row* replacement = s.replacement;
    if (e.op == Edit::Insert || e.op == Edit::Replace) {
        removed = e.op == Edit::Replace;
        replacement[0] = e.row;
    } else if (e.op == Edit::Delete) {
        added = 0;
    } else if (e.op == Edit::Inline) {
        Row call = body[e.pos];
        if (call.op != Op::Call) {
            return Result::NotCall;
        }
        int id = call.k >> 8;
        added = p.lengths[id];
        for (int j = 0; j < added; ++j) {
            Row r = p.defs[id][j];
            for (int k = 0; k < registers(r.op); ++k) {
                bind(r, k, operand(call, operand(r, k)));
            }
            replacement[j] = r;
        }
    } else {
        if (e.pos + 1 >= length) {
            return Result::MissingPair;
        }
        int id = 0;
        while (id < 8 && p.lengths[id]) {
            ++id;
        }
        if (id == 8) {
            return Result::Full;
        }
        if (main) {
            for (int j = 0; j < length; ++j) {
                if (body[j].op == Op::Jnz && body[j].k == u32(e.pos + 1)) {
                    return Result::Interior;
                }
            }
        }
        u8 actual[4]{};
        int count = 0;
        for (int j = 0; j < 2; ++j) {
            Row r = body[e.pos + j];
            if (r.op > Op::St && r.op != Op::Call) {
                return Result::Forbidden;
            }
            for (int k = 0; k < registers(r.op); ++k) {
                u8 arg = operand(r, k);
                int index = 0;
                while (index < count && actual[index] != arg) {
                    ++index;
                }
                if (index == 4) {
                    return Result::Registers;
                }
                if (index == count) {
                    actual[count++] = arg;
                }
                bind(r, k, index);
            }
            p.defs[id][j] = r;
        }
        p.lengths[id] = 2;
        Row call{Op::Call, 0, 0, 0, u32(id) << 8};
        for (int k = 0; k < 4; ++k) {
            bind(call, k, actual[k < count ? k : 0]);
        }
        replacement[0] = call;
        removed = 2;
    }
    int delta = added - removed, next = length + delta;
    if (next < (main ? 1 : 2) || next > (main ? 64 : 8)) {
        return Result::Length;
    }
    if (main) {
        for (int j = 0; j < length; ++j) {
            Row& r = body[j];
            if (r.op == Op::Jnz && int(r.k) >= e.pos + removed) {
                r.k = int(r.k) + delta;
            }
        }
    }
    if (delta > 0) {
        for (int j = length - 1; j >= e.pos + removed; --j) {
            body[j + delta] = body[j];
        }
    }
    if (delta < 0) {
        for (int j = e.pos + removed; j < length; ++j) {
            body[j + delta] = body[j];
        }
    }
    for (int j = 0; j < added; ++j) {
        body[e.pos + j] = replacement[j];
    }
    length = next;
    return validate(p, s, price);
}

LAB_FN void breed_vm(Program& dest, const Program& parent, Receipt& r, Stream& rng, const Script* script,
                     Scratch& scratch, const Price& price) {
    dest = parent;
    if (rng.slot) {
        r.edit = script ? script->edit : propose(rng, parent);
    }
    r.result = apply(dest, r.edit, scratch, price);
    if (r.result != Result::Applied && r.result != Result::Elite && r.result != Result::Copy) {
        dest = parent;
    }
}

LAB_FN void breed_ring(u8* dest, const u8* parent, int sites, int capacity, Receipt& r, Stream& rng,
                       const Script* script) {
    for (int i = 0; i < sites; ++i) {
        dest[i] = parent[i];
        dest[capacity + i] = parent[capacity + i];
    }
    if (!rng.slot) {
        r.result = Result::Elite;
        return;
    }
    if (script) {
        r.edit = script->edit;
    } else {
        int op = rng.uniform(3);
        r.edit.op = op == 1 ? Edit::Table : op == 2 ? Edit::Signal : Edit::Copy;
        if (op) {
            r.edit.pos = rng.uniform(sites);
        }
        if (op == 1) {
            r.edit.bit = rng.uniform(8);
        }
    }
    if (r.edit.op == Edit::Copy) {
        r.result = Result::Copy;
        return;
    }
    if (r.edit.op == Edit::Table) {
        dest[r.edit.pos] ^= 1 << r.edit.bit;
    } else {
        dest[capacity + r.edit.pos] ^= 1;
    }
    r.result = Result::Applied;
}
} // namespace ae::lab

#undef LAB_FN
