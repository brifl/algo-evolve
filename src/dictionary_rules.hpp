#pragma once
#include "lab_rules.hpp"

#ifdef __CUDACC__
#define DICT_FN __host__ __device__ inline
#else
#define DICT_FN inline
#endif

namespace ae::dict {
using namespace gpu;
using lab::Edit;
using lab::Proposal;
using lab::Result;
constexpr unsigned selection = 12, traces = 16, slots = 64;
struct Trace {
    u32 ports[24][4], answers[24], length, opening;
};
struct Trial {
    u32 work, left, mask, completed, present, absent;
    u32 queries, valid, outputs[8];
    // GET, PUT, DELETE separately. The first PUT builds, later PUTs may update.
    u32 primitives[3], bills[3];
    u32 writes, words[4][16];
    u32 executed[unsigned(Op::Call)]{}; // Completed primitive rows, including nested leaves.
    Status status;
};
enum class Ordering : u8 { Raw, MinimumRate, TotalAccuracy };
struct Rank {
    u32 present, absent, complete;
    u64 expense, bytes;
    bool deferred;
    Ordering ordering = Ordering::Raw;
    u8 offered_nonzero = 0;
};
struct Local {
    int field = -1;
    u32 before{}, after{}, draws{};
    bool chosen{}, noop{};
};
struct Birth {
    lab::Receipt receipt;
    Local local;
    u32 first_draw, edit_draws, parent_draws, extra;
    bool fallback, structural;
};
struct Settings {
    u64 seed;
    u32 generation, slice, frame, lifetime;
    bool eligible, breed, one_slice, pressure, local, deferred, permuted;
    bool four = false;
    bool continuation = false;
    u32 base = 0;
    Ordering ordering = Ordering::Raw;
};
struct World {
    Trace panel[traces];
    Trial trials[slots][traces];
    Rank ranks[slots];
    Birth births[slots];
    u32 id;
    u32 priority[slots], priority_draws;
};

// One inverse order per scored bank. Never reorder programs or their streams.
DICT_FN void prioritize(World& w, Settings cfg, u32 n) {
    lab::Stream rng{cfg.seed, w.id, cfg.generation, 0, 8};
    u32 order[slots];
    for (u32 i = 0; i < n; ++i)
        order[i] = i;
    for (u32 i = n - 1; i; --i) {
        const auto j = rng.uniform(i + 1);
        const auto temp = order[i];
        order[i] = order[j];
        order[j] = temp;
    }
    for (u32 i = 0; i < n; ++i)
        w.priority[order[i]] = i;
    w.priority_draws = rng.exhausted ? 0xffffffffu : rng.draw;
}

DICT_FN void observe(Trial& t, const Trace& c, u32 f, Status status, u32 work, u32 left, bool valid,
                     u32 output, const u32* memory, bool diagnostic) {
    auto op = c.ports[f][0];
    t.primitives[op] += work - t.work;
    t.bills[op] += (f ? t.left : c.opening) - left;
    t.left = left;
    t.work = work;
    t.status = status;
    if (status != Status::Complete)
        return;
    ++t.completed;
    if (op == 1 && diagnostic && t.writes < 4) {
        for (int i = 0; i < 16; ++i)
            t.words[t.writes][i] = memory[i];
        ++t.writes;
    }
    if (!op) {
        if (valid) {
            t.valid |= 1u << t.queries;
            t.outputs[t.queries] = output;
            if (c.answers[f] == output) {
                if (output)
                    ++t.present;
                else
                    ++t.absent;
            }
        }
        ++t.queries;
    }
}

DICT_FN Rank score(const World& w, u32 slot, u32 count, const Program& p, bool deferred = false,
                   bool work_only = false, Ordering ordering = Ordering::Raw) {
    Rank r{};
    r.deferred = deferred;
    r.ordering = ordering;
    for (u32 i = 0; i < count && i < selection; ++i) {
        // Count the entire offered history even if this program stopped at the first frame.
        if (ordering == Ordering::MinimumRate) {
            const auto& c = w.panel[i];
            for (u32 f = 0; f < c.length; ++f)
                r.offered_nonzero += !c.ports[f][0] && c.answers[f];
        }
        const Trial& t = w.trials[slot][i];
        r.present += t.present;
        r.absent += t.absent;
        bool complete = t.status == Status::Complete;
        r.complete += complete;
        r.expense += !complete ? w.panel[i].opening
                              : work_only ? t.work : w.panel[i].opening - t.left;
    }
    r.bytes = lab::genome_bytes(p);
    return r;
}

DICT_FN u32 first_score(const Rank& r) {
    if (r.ordering == Ordering::TotalAccuracy)
        return r.present + r.absent;
    u32 p = r.present, z = r.absent;
    if (r.ordering == Ordering::MinimumRate) {
        p *= 4 * selection - r.offered_nonzero;
        z *= r.offered_nonzero;
    }
    return p < z ? p : z;
}

DICT_FN int compare(const Rank& a, const Rank& b) {
    auto ma = first_score(a), mb = first_score(b);
    if (ma != mb)
        return ma > mb ? -1 : 1;
    if (a.present + a.absent != b.present + b.absent)
        return a.present + a.absent > b.present + b.absent ? -1 : 1;
    if (a.complete != b.complete)
        return a.complete > b.complete ? -1 : 1;
    if (a.deferred) {
        const bool ca = a.present && a.absent, cb = b.present && b.absent;
        if (ca != cb)
            return ca ? -1 : 1;
        if (!ca)
            return 0;
    }
    if (a.expense != b.expense)
        return a.expense < b.expense ? -1 : 1;
    return a.bytes == b.bytes ? 0 : a.bytes < b.bytes ? -1 : 1;
}

// IMM 0,0 witnesses an available generated-row site. Fixed edits use the
// complete lab validator, including graph, branch and register constraints.
DICT_FN bool possible(const Program& parent, Proposal e, Program& dest, lab::Scratch& scratch) {
    dest = parent;
    e.row = {};
    return lab::apply(dest, e, scratch, {}) == Result::Applied;
}

// Stream sites in canonical order. Only counts and a single selected site
// survive the two passes, even for the largest legal library.
DICT_FN u32 sites(const Program& parent, Edit op, Program& dest, lab::Scratch& scratch, int index,
                  Proposal& selected) {
    u32 count = 0;
    for (int b = -1; b < 8; ++b) {
        int n = b < 0 ? parent.main_length : parent.lengths[b];
        if (!n || (op == Edit::Drop && b < 0))
            continue;
        int end = op == Edit::Drop ? 1 : n + (op == Edit::Insert);
        for (int pos = 0; pos < end; ++pos) {
            Proposal e{op, b, pos};
            if (op == Edit::Inline && (b < 0 ? parent.main[pos] : parent.defs[b][pos]).op != Op::Call)
                continue;
            if (!possible(parent, e, dest, scratch))
                continue;
            if (int(count) == index) {
                selected = e;
                return count + 1;
            }
            ++count;
        }
    }
    return count;
}

// Logical order is encoded register fields, then the immediate or callee.
DICT_FN int fields(Op op) {
    return lab::registers(op) + (op == Op::Imm || op == Op::Call || op == Op::Jnz || op == Op::In);
}

DICT_FN int alternatives(const Program& p, const Row& row, bool main, int field, u32& old, u32* out) {
    int n = 0;
    if (field < lab::registers(row.op)) {
        old = lab::operand(row, field);
        for (u32 i = 0; i < (main ? 8u : 4u); ++i)
            if (i != old)
                out[n++] = i;
    } else if (row.op == Op::Call) {
        old = row.k >> 8;
        for (u32 i = 0; i < 8; ++i)
            if (i != old && p.lengths[i])
                out[n++] = i;
    } else if (row.op == Op::Imm) {
        old = row.k;
        out[n++] = old - 1;
        out[n++] = old + 1;
        for (int i = 0; i < 32; ++i) {
            u32 value = old ^ (1u << i);
            if (value != out[0] && value != out[1])
                out[n++] = value;
        }
    } else {
        old = row.k;
        u32 end = row.op == Op::Jnz ? u32(p.main_length) + 1 : 4;
        for (u32 i = 0; i < end; ++i)
            if (i != old)
                out[n++] = i;
    }
    return n;
}

DICT_FN void one_field(lab::Stream& stream, const Program& p, Proposal& e, Local& receipt) {
    bool main = e.body < 0;
    Row& row = e.row;
    row = main ? p.main[e.pos] : p.defs[e.body][e.pos];
    receipt.chosen = true;
    int count = fields(row.op);
    if (!count) {
        receipt.noop = true;
        return;
    }
    int field = receipt.field = stream.uniform(count);
    u32 values[65];
    int n = alternatives(p, row, main, field, receipt.before, values);
    if (!n) {
        receipt.after = receipt.before;
        receipt.noop = true;
        return;
    }
    u32 value = receipt.after = values[stream.uniform(n)];
    if (field < lab::registers(row.op))
        lab::bind(row, field, value);
    else if (row.op == Op::Call)
        row.k = (value << 8) | (row.k & 255u);
    else
        row.k = value;
}

DICT_FN Proposal eligible(lab::Stream& rng, const Program& p, Program& dest, lab::Scratch& scratch,
                          bool& fallback, lab::Stream* local = nullptr, Local* receipt = nullptr) {
    u32 sizes[7]{}, kinds = 0;
    Proposal e{};
    for (int op = 1; op <= 6; ++op) {
        sizes[op] = sites(p, Edit(op), dest, scratch, -1, e);
        kinds += sizes[op] > 0;
    }
    if (!kinds) {
        fallback = true;
        return e;
    }
    int k = rng.uniform(kinds);
    for (int op = 1; op <= 6; ++op) {
        if (!sizes[op] || k-- != 0)
            continue;
        sites(p, Edit(op), dest, scratch, rng.uniform(sizes[op]), e);
        if (e.op == Edit::Replace && local && !local->uniform(2)) {
            one_field(*local, p, e, *receipt);
        } else if (e.op == Edit::Insert || e.op == Edit::Replace) {
            u8 occupied[8];
            int n = lab::ids(p, occupied);
            bool main = e.body < 0;
            e.row = lab::generate_row(rng, main, p.main_length + (main && e.op == Edit::Insert),
                                      occupied, n);
        }
        break;
    }
    return e;
}

DICT_FN void breed(World& w, const Program* parents, Program& dest, lab::Scratch& scratch, Settings cfg,
                   u32 slot, u32 population, bool neutral_pair = false) {
    lab::Stream pick{cfg.seed, w.id, cfg.generation, slot, 3},
        edit{cfg.seed, w.id, cfg.generation, slot, 4}, local{cfg.seed, w.id, cfg.generation, slot, 7};
    auto& birth = w.births[slot];
    birth = {};
    auto& r = birth.receipt;
    if (!neutral_pair) {
        r = lab::select(w.ranks, population, pick, nullptr, false, cfg.permuted ? w.priority : nullptr);
        if (slot && cfg.four) {
            // Continue this destination's stream. Store the T2 winner and both extra slots.
            birth.extra = r.parent << 12;
            for (int i = 0; i < 2; ++i) {
                auto rival = pick.uniform(population);
                birth.extra |= rival << (6 * i);
                int order = compare(w.ranks[rival], w.ranks[r.parent]);
                if (order < 0) {
                    r.parent = rival;
                    r.tie = false;
                } else if (!order && rival != r.parent) {
                    r.tie = true;
                    if (w.priority[rival] < w.priority[r.parent])
                        r.parent = rival;
                }
            }
        }
    } else if (slot) {
        r.parent = r.pair[0] = pick.uniform(population);
        r.pair[1] = pick.uniform(population);
    } else {
        r.edit.op = Edit::Elite;
        for (u32 i = 0; i < population; ++i)
            if (!w.priority[i])
                r.parent = i;
    }
    const auto& parent = parents[r.parent];
    if (slot) {
        birth.first_draw = edit.uniform(7);
        if (cfg.eligible && birth.first_draw) {
            r.edit = eligible(edit, parent, dest, scratch, birth.fallback, cfg.local ? &local : nullptr,
                              &birth.local);
        } else {
            r.edit = lab::propose_kind(edit, parent, Edit(birth.first_draw));
        }
        if (r.edit.op != Edit::Copy)
            birth.structural = possible(parent, r.edit, dest, scratch);
    }
    dest = parent;
    r.result = lab::apply(dest, r.edit, scratch, {});
    if (r.result != Result::Applied)
        dest = parent;
    birth.parent_draws = pick.draw;
    birth.edit_draws = edit.draw;
    birth.local.draws = local.draw;
    if (pick.exhausted || edit.exhausted || local.exhausted)
        r.result = Result::DrawLimit;
}
} // namespace ae::dict
namespace ae::gpu {
void dictionary(Batch b, dict::Settings settings);
}
#undef DICT_FN
