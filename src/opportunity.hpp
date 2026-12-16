#pragma once
#include "dictionary_rules.hpp"

#ifdef __CUDACC__
#define MATCH_FN __host__ __device__ inline
#else
#define MATCH_FN inline
#endif

namespace ae::dict {
constexpr u32 turns = 16;
// Little endian, fixed width. Each turn stores the scored bank and its outgoing
// edges in destination order. Slot i's score is NOT its selected parent's score.
struct Track {
    u64 marked, family;
    u32 primary, attempts, hits, other;
};
struct Record {
    u64 material, child;
    u32 present, absent, complete, expense, bytes, priority, work, bill;
    u32 parent, left, right, flags, kind, body, pos, row, k, result;
    u32 first, parent_draws, edit_draws, local_draws, field, before, after, reserved;
};
struct Turn {
    Record records[slots];
    Track after;
    u32 priority_draws, reserved;
};
static_assert(sizeof(Record) == 120 && sizeof(Turn) == 7720);
struct Schedule {
    u64 target;
    Track initial;
    u32 id, neutral;
    Trace panels[turns][selection];
};
struct Contest {
    World w;
    Schedule input;
    Turn history[turns];
};

MATCH_FN u32 encoded(Row row) {
    return u32(row.op) | (u32(row.x) << 8) | (u32(row.y) << 16) | (u32(row.z) << 24);
}

// Exclude unused rows, padding and derived prices. Fingerprints are only
// indexes. The host verifies every positive against the full program.
MATCH_FN u64 fingerprint(const Program &p) {
    u64 h = 14695981039346656037ull;
    for (int b = -1; b < 8; ++b) {
        int n = b < 0 ? p.main_length : p.lengths[b];
        h = (h ^ n) * 1099511628211ull;
        for (int i = 0; i < n; ++i) {
            Row r = b < 0 ? p.main[i] : p.defs[b][i];
            h = (h ^ encoded(r)) * 1099511628211ull;
            h = (h ^ r.k) * 1099511628211ull;
        }
    }
    return h;
}

MATCH_FN bool identical(const Program &p, const Program &q) {
    for (int b = -1; b < 8; ++b) {
        int n = b < 0 ? p.main_length : p.lengths[b];
        if (n != (b < 0 ? q.main_length : q.lengths[b]))
            return false;
        for (int i = 0; i < n; ++i) {
            Row r = b < 0 ? p.main[i] : p.defs[b][i], s = b < 0 ? q.main[i] : q.defs[b][i];
            if (encoded(r) != encoded(s) || r.k != s.k)
                return false;
        }
    }
    return true;
}

constexpr u32 unchanged = 32, exact = 64;
MATCH_FN void edge(Record &r, const Birth &b, const Program &parent, const Program &child,
                   u64 target) {
    const auto &a = b.receipt;
    const auto &l = b.local;
    r.child = fingerprint(child);
    r.parent = a.parent;
    r.left = a.pair[0];
    r.right = a.pair[1];
    r.flags = a.tie | (b.structural << 1) | (b.fallback << 2) | (l.chosen << 3) | (l.noop << 4) |
              (identical(parent, child) ? unchanged : 0) | (r.child == target ? exact : 0);
    r.kind = u32(a.edit.op);
    r.body = u32(a.edit.body);
    r.pos = a.edit.pos;
    r.row = encoded(a.edit.row);
    r.k = a.edit.row.k;
    r.result = u32(a.result);
    r.first = b.first_draw;
    r.parent_draws = b.parent_draws;
    r.edit_draws = b.edit_draws;
    r.local_draws = l.draws;
    r.field = u32(l.field);
    r.before = l.before;
    r.after = l.after;
}

MATCH_FN void record_slot(Contest &c, Settings cfg, u32 s, const Program *parents,
                          const Program *children) {
    auto &w = c.w;
    auto &r = c.history[cfg.generation].records[s];
    r = {};
    r.material = fingerprint(parents[s]);
    auto rank = w.ranks[s];
    r.present = rank.present;
    r.absent = rank.absent;
    r.complete = rank.complete;
    r.expense = rank.expense;
    r.bytes = rank.bytes;
    r.priority = w.priority[s];
    for (u32 i = 0; i < selection; ++i) {
        auto &t = w.trials[s][i];
        r.work += t.work;
        r.bill += w.panel[i].opening - t.left;
    }
    if (cfg.generation + 1 < turns)
        edge(r, w.births[s], parents[w.births[s].receipt.parent], children[s], c.input.target);
}

// Single ordered reduction per population. Neither mask is read by selection.
MATCH_FN void advance_track(Turn &t, Track prev, u32 g) {
    t.after = prev;
    if (g + 1 == turns)
        return;
    t.after.marked = t.after.family = 0;
    for (u32 s = 0; s < slots; ++s) {
        const auto &r = t.records[s];
        bool mark = (prev.marked >> r.parent) & 1;
        if ((prev.family >> r.parent) & 1)
            t.after.family |= 1ull << s;
        bool arrival = (r.flags & exact) && !(r.flags & unchanged);
        if (mark && (r.flags & unchanged))
            t.after.marked |= 1ull << s;
        if (mark && s) {
            t.after.primary += g > 0;
            t.after.attempts += !t.after.hits;
            t.after.hits += arrival;
        } else if (arrival)
            ++t.after.other;
    }
}
} // namespace ae::dict
namespace ae::gpu {
void compete(Batch b, dict::Settings settings, u32 end);
}
#undef MATCH_FN
