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
    Status status;
};
struct Rank {
    u32 present, absent, complete;
    u64 expense, bytes;
};
struct Birth {
    lab::Receipt receipt;
    u32 first_draw, edit_draws, parent_draws;
    bool fallback, structural;
};
struct Settings {
    u64 seed;
    u32 generation, slice, frame, lifetime;
    bool eligible, breed, one_slice;
};
struct World {
    Trace panel[traces];
    Trial trials[slots][traces];
    Rank ranks[slots];
    Birth births[slots];
    u32 id;
};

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

DICT_FN Rank score(const World& w, u32 slot, u32 count, const Program& p) {
    Rank r{};
    for (u32 i = 0; i < count && i < selection; ++i) {
        const Trial& t = w.trials[slot][i];
        r.present += t.present;
        r.absent += t.absent;
        bool complete = t.status == Status::Complete;
        r.complete += complete;
        r.expense += w.panel[i].opening - (complete ? t.left : 0);
    }
    r.bytes = lab::genome_bytes(p);
    return r;
}

DICT_FN int compare(const Rank& a, const Rank& b) {
    auto ma = a.present < a.absent ? a.present : a.absent,
         mb = b.present < b.absent ? b.present : b.absent;
    if (ma != mb)
        return ma > mb ? -1 : 1;
    if (a.present + a.absent != b.present + b.absent)
        return a.present + a.absent > b.present + b.absent ? -1 : 1;
    if (a.complete != b.complete)
        return a.complete > b.complete ? -1 : 1;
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

DICT_FN Proposal eligible(lab::Stream& rng, const Program& p, Program& dest, lab::Scratch& scratch,
                          bool& fallback) {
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
        if (e.op == Edit::Insert || e.op == Edit::Replace) {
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
                   u32 slot, u32 population) {
    lab::Stream pick{cfg.seed, w.id, cfg.generation, slot, 3},
        edit{cfg.seed, w.id, cfg.generation, slot, 4};
    auto& birth = w.births[slot];
    birth = {};
    auto& r = birth.receipt;
    r = lab::select(w.ranks, population, pick, nullptr, false);
    const auto& parent = parents[r.parent];
    if (slot) {
        birth.first_draw = edit.uniform(7);
        if (cfg.eligible && birth.first_draw) {
            r.edit = eligible(edit, parent, dest, scratch, birth.fallback);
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
    if (pick.exhausted || edit.exhausted)
        r.result = Result::DrawLimit;
}
} // namespace ae::dict
namespace ae::gpu {
void dictionary(Batch b, dict::Settings settings);
}
#undef DICT_FN
