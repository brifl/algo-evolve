#include "frontier.hpp"
#include "dictionary_rules.hpp"
#include "opportunity.hpp"
#include <chrono>
#include <cstring>
#ifdef AE_CUDA
#include "cuda/batch.hpp"
#endif
#include <algorithm>
#include <bit>
#include <iostream>
#include <numeric>

namespace ae {
namespace {
using namespace dict;

Trace decode_trace(const Json& c) {
    Trace t{};
    t.opening = natural(c.at("wallet"), 5120);
    const auto& ports = c.at("ports");
    require(ports.is_array() && !ports.empty() && ports.size() <= 24 &&
                c.at("answers").size() == ports.size(),
            "dictionary trace length");
    t.length = ports.size();
    unsigned reads = 0;
    for (Word i = 0; i < t.length; ++i) {
        auto& row = ports[i];
        require(row.size() == 4, "dictionary ports");
        for (int k = 0; k < 4; ++k)
            t.ports[i][k] = natural(row.at(k), k == 0 ? 2 : k == 3 ? 64 : 65535);
        if (!t.ports[i][0]) {
            require(++reads <= 8, "too many GETs");
            t.answers[i] = natural(c.at("answers").at(i), 65536);
        }
    }
    return t;
}

Count checked_bill(const Trace& trace, const Trial& t) {
    Count bill = trace.opening - t.left;
    require(sum(t.work, product(std::popcount(t.mask), trace.ports[0][3])) == bill ||
                !std::all_of(trace.ports, trace.ports + trace.length,
                             [&](auto& p) { return p[3] == trace.ports[0][3]; }),
            "wallet not conserved");
    require(std::accumulate(t.bills, t.bills + 3, Count{}) == bill &&
                std::accumulate(t.primitives, t.primitives + 3, Count{}) == t.work,
            "ledger subtotals");
    return bill;
}

Json evidence(const Trace& trace, const Trial& t) {
    Count bill = checked_bill(trace, t);
    Json outputs = Json::array(), memory = Json::array();
    Word q = 0;
    for (Word f = 0; f < trace.length; ++f) {
        if (trace.ports[f][0])
            continue;
        outputs.push_back(t.valid & (1u << q) ? Json(t.outputs[q]) : Json(nullptr));
        ++q;
    }
    for (Word i = 0; i < t.writes; ++i)
        memory.push_back(t.words[i]);
    return {{"status", label(t.status)},
            {"frames", t.completed},
            {"present", t.present},
            {"absent", t.absent},
            {"outputs", outputs},
            {"work", t.work},
            {"bill", bill},
            {"wallet", t.left},
            {"touched", t.mask},
            {"op_work", t.primitives},
            {"op_bill", t.bills},
            {"after_put", memory}};
}

void scalar(World& w, std::span<const gpu::Program> parents, std::span<gpu::Program> children,
            Word count, Settings cfg, Json& states, bool audit, bool neutral_pair = false,
            bool work_only = false, std::span<Count> calls = {}) {
    for (Word s = 0; s < parents.size(); ++s) {
        auto material = unpack(parents[s]);
        for (Word i = 0; i < count; ++i) {
            const auto& c = w.panel[i];
            auto& t = w.trials[s][i];
            t = {};
            Count wallet = c.opening;
            Vm vm(material, 16, {cfg.frame, cfg.lifetime});
            const auto& v = vm.state();
            for (Word f = 0; f < c.length; ++f) {
                Ports ports;
                std::copy_n(c.ports[f], 4, ports.begin());
                vm.begin(ports);
                do {
                    vm.advance_market(cfg.slice, wallet, cfg.pressure ? t.executed : nullptr);
                } while (v.frame.status == Status::Yield && !cfg.one_slice);
                auto& frame = v.frame;
                observe(t, c, f, frame.status, frame.work, wallet, frame.delivered.has_value(),
                        frame.delivered.value_or(0), v.memory.data(), i >= selection);
                if (frame.status != Status::Complete)
                    break;
            }
            for (Word j = 0; j < 16; ++j)
                if (v.touched[j])
                    t.mask |= 1u << j;
            if (!calls.empty())
                calls[s] += vm.invocations();
            if (audit)
                states.push_back(logical(v));
        }
        w.ranks[s] = score(w, s, count, parents[s], cfg.deferred, work_only, cfg.ordering);
    }
    if (cfg.permuted)
        prioritize(w, cfg, parents.size());
    if (cfg.breed)
        for (Word s = 0; s < parents.size(); ++s) {
            lab::Scratch scratch{};
            breed(w, parents.data(), children[s], scratch, cfg, s, parents.size(), neutral_pair);
        }
}

Json receipt(const Birth& b) {
    auto& r = b.receipt;
    auto& e = r.edit;
    require(r.result != lab::Result::DrawLimit, "exhausted proposal stream");
    Json record = {{"parent", r.parent},
                   {"pair", r.pair},
                   {"tie", r.tie},
                   {"kind", edit_name(e.op)},
                   {"body", e.body},
                   {"pos", e.pos},
                   {"result", result_name(r.result)},
                   {"structural", b.structural},
                   {"fallback", b.fallback},
                   {"u7", b.first_draw},
                   {"parent_draws", b.parent_draws},
                   {"edit_draws", b.edit_draws}};
    if (e.op == lab::Edit::Replace || e.op == lab::Edit::Insert)
        record["row"] = assembly(e.row);
    if (b.local.draws) {
        auto& l = b.local;
        record["local"] = {{"draws", l.draws},   {"chosen", l.chosen}, {"field", l.field},
                           {"before", l.before}, {"after", l.after},   {"noop", l.noop}};
    }
    return record;
}

#include "opportunity.inc"
#include "access.inc"
#include "discovery.inc"

Json request(const Json& q, const Json& physical) {
    auto action = q.at("action");
    if (action == "window")
        return discovery_window(q, physical);
    if (action == "intervene")
        return intervention(q);
    if (action == "replay_path")
        return replay_path(q);
    if (action == "replay_edits")
        return replay_edits(q);
    if (action == "edit_access")
        return edit_access(q);
    if (action == "contest")
        return contest(q, physical);
    if (action == "fingerprint")
        return fingerprint(pack(assemble(q.at("program")), {}));
    if (action == "founders") {
        require(!q.contains("founders") && !q.contains("library"),
                "founders must be empty-library lab-v1");
        Lab lab{};
        lab.vm = true;
        lab.seed = natural(q.at("seed"));
        auto n = natural(q.at("population"), slots);
        Word id = natural(q.at("id"), UINT32_MAX);
        Json programs = Json::array();
        for (Word s = 0; s < n; ++s) {
            auto f = founder(lab, {}, id, s);
            programs.push_back(assembly(std::get<Genome>(f)));
        }
        return programs;
    }
    if (action == "fields") {
        auto p = pack(assemble(q.at("program")), {});
        auto pos = natural(q.at("pos"), p.main_length - 1);
        const Row& row = p.main[pos];
        Json options = Json::array();
        for (int i = 0; i < fields(row.op); ++i) {
            Word old, values[65];
            int n = alternatives(p, row, true, i, old, values);
            options.push_back(std::vector<Word>(values, values + n));
        }
        return options;
    }
    if (action == "sites") {
        auto parent = pack(assemble(q.at("program")), {});
        gpu::Program dest{};
        lab::Scratch scratch{};
        Json masks = Json::object();
        for (int op = 1; op <= 6; ++op) {
            auto kind = lab::Edit(op);
            Json mask = Json::array();
            lab::Proposal e;
            auto n = sites(parent, kind, dest, scratch, -1, e);
            for (unsigned j = 0; j < n; ++j) {
                sites(parent, kind, dest, scratch, j, e);
                mask.push_back({e.body, e.pos});
            }
            masks[edit_name(kind)] = mask;
        }
        return masks;
    }
    require(action == "evaluate", "unsupported dictionary operation");
    auto policy = q.value("policy", "baseline");
    bool local_deferred = policy == "D" || policy == "P";
    bool pressure = policy == "A" || policy == "B" || policy == "C" || local_deferred;
    require(policy == "baseline" || policy == "eligible" || pressure, "mutation policy");
    Settings cfg{natural(q.at("seed")),
                 Word(natural(q.at("generation"), UINT32_MAX)),
                 Word(natural(q.at("slice"), 4096)),
                 Word(natural(q.at("frame"), 256)),
                 Word(natural(q.at("lifetime"), 4096)),
                 policy != "baseline",
                 q.at("breed").get<bool>(),
                 q.value("one_slice", false),
                 pressure,
                 policy == "B" || local_deferred,
                 policy == "C" || local_deferred,
                 policy == "P"};
    require(cfg.slice && cfg.frame && cfg.lifetime, "zero limit");
    const auto& input = q.at("worlds");
    require(!input.empty() && input.size() <= 8, "dictionary width");
    auto n = input.at(0).at("programs").size(), count = input.at(0).at("panel").size();
    require(n && n <= slots && count && count <= traces, "dictionary shape");
    bool audit = q.value("audit", false);
    const bool compact = q.value("compact", false);
    const bool channel = q.value("channel", false);
    const Word version = channel ? channel_version(q) : 1;
    require(!channel || compact, "channel assessment requires compact VM");
    require(!compact || (!audit && !cfg.breed && !cfg.one_slice && policy == "D"),
            "compact evaluation only");
    std::vector<World> worlds(input.size());
    std::vector<gpu::Program> parents(n * input.size()), children(parents.size());
    std::vector<Count> calls(channel ? parents.size() : 0);
    for (Word i = 0; i < input.size(); ++i) {
        auto& w = worlds[i];
        auto& source = input.at(i);
        require(source.at("programs").size() == n && source.at("panel").size() == count,
                "mixed geometry");
        w.id = natural(source.at("id"), UINT32_MAX);
        for (Word e = 0; e < count; ++e)
            w.panel[e] = channel ? channel_trace(source.at("panel").at(e), version >= 2, false,
                                                 version == 3)
                                 : decode_trace(source.at("panel").at(e));
        for (Word s = 0; s < n; ++s)
            parents[i * n + s] = pack(assemble(source.at("programs").at(s)), {});
    }

    Json report = {{"worlds", Json::array()}}, states = Json::array();
#ifdef AE_CUDA
    if (physical.at("backend") == "cuda") {
        auto layout = device_layout(n, count, 16, 0, 0);
        layout.dictionary = layout.world_bytes;
        layout.world_bytes = aligned(sum(layout.world_bytes, sizeof(World)), 256);
        DeviceBatch b(layout, input.size(), physical.at("batch_cap"), physical.at("vram_ceiling_bytes"),
                      physical.at("external_headroom_bytes"));
        require(b.worlds() == input.size(), "requested dictionary width not admitted");
        report["device"] = b.dictionary(worlds, parents, children, cfg);
        if (audit)
            for (Count i = 0; i < parents.size() * count; ++i)
                states.push_back(logical(b.sample_vm(i, {cfg.frame, cfg.lifetime})));
    } else
#endif
        for (Word i = 0; i < input.size(); ++i)
            scalar(worlds[i], std::span(parents).subspan(i * n, n),
                   std::span(children).subspan(i * n, n), count, cfg, states, audit, false, false,
                   channel ? std::span(calls).subspan(i*n,n) : std::span<Count>{});
    for (Word i = 0; i < input.size(); ++i) {
        auto& w = worlds[i];
        if (cfg.permuted) {
            require(w.priority_draws != 0xffffffffu, "exhausted priority stream");
            report["priorities"].push_back(
                {{"by_slot", std::vector<Word>(w.priority, w.priority + n)}, {"draws", w.priority_draws}});
        }
        Json rows = Json::array();
        for (Word s = 0; s < n; ++s) {
            const auto& r = w.ranks[s];
            if (channel) {
                rows.push_back(assessment_row(w, s, count, parents[i*n+s],
                    physical.at("backend") == "cuda" ? Json(nullptr) : Json(calls[i*n+s]), version));
                continue;
            }
            if (compact) {
                // Use all requested trials for confirmation. Service rank covers only
                // the first twelve. No slot priority enters this material-level row.
                Count work = 0, bill = 0;
                bool pass = true;
                for (Word e = 0; e < count; ++e) {
                    const auto& c = w.panel[e];
                    const auto& t = w.trials[s][e];
                    work += t.work;
                    bill += checked_bill(c, t);
                    pass &= t.status == Status::Complete && t.completed == c.length;
                    Word index = 0;
                    for (Word f = 0; f < c.length; ++f)
                        if (!c.ports[f][0]) {
                            pass &= (t.valid & (1u << index)) && t.outputs[index] == c.answers[f];
                            ++index;
                        }
                }
                rows.push_back({material_hash(unpack(parents[i * n + s])), r.present, r.absent,
                                r.complete, r.expense, r.bytes, work, bill, pass});
                continue;
            }
            Json row = {
                {"sha256", material_hash(unpack(parents[i * n + s]))},
                {"rank",
                 {std::min(r.present, r.absent), r.present + r.absent, r.complete, r.expense, r.bytes}},
                {"trials", Json::array()}};
            for (Word e = 0; e < count; ++e) {
                auto trial = evidence(w.panel[e], w.trials[s][e]);
                if (pressure) {
                    auto ops = w.trials[s][e].executed;
                    trial["executed"] = {ops[unsigned(Op::In)], ops[unsigned(Op::St)],
                                         ops[unsigned(Op::Ld)], ops[unsigned(Op::Out)]};
                }
                row["trials"].push_back(std::move(trial));
            }
            if (cfg.breed) {
                const auto& birth = w.births[s];
                auto child = unpack(children[i * n + s]);
                row["child"] = {{"material", assembly(child)},
                                {"sha256", material_hash(child)},
                                {"receipt", receipt(birth)}};
            }
            rows.push_back(std::move(row));
        }
        report["worlds"].push_back(std::move(rows));
    }
    if (audit)
        report["states"] = std::move(states);
    return report;
}
} // namespace

void dictionary_service(const Json& physical) {
    std::string line;
    while (std::getline(std::cin, line)) {
        require(line.size() <= 16 * 1024 * 1024, "dictionary input too large");
        auto start = std::chrono::steady_clock::now();
        auto input = Json::parse(line);
        auto parsed = std::chrono::steady_clock::now();
        auto response = request(input, physical);
        if (input.at("action") == "contest")
            response["parse_ns"] = std::chrono::duration_cast<std::chrono::nanoseconds>(parsed-start).count();
        std::cout << response.dump() << std::endl;
    }
}
} // namespace ae
