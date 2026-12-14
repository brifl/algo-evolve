#include "batch.hpp"
#include "interval.hpp"
#include <algorithm>

namespace ae {
namespace {
// Fixed kernel inputs only. Domain 1 selects the material for each slot.
Genome program(bool light, Word tag) {
    Genome g;
    if (light) {
        g.main.push_back({Op::Imm, 0, 0, 0, tag});
        for (int i = 0; i < 29; ++i)
            g.main.push_back({Op::Add, 1, 1, 0});
    } else {
        g.main = {{Op::In, 0},
                  {Op::Imm, 1, 0, 0, tag},
                  {Op::Jnz, 0, 0, 0, 8},
                  {Op::Imm, 2, 0, 0, 24},
                  {Op::Imm, 3, 0, 0, UINT32_MAX},
                  {Op::Add, 1, 1, 2},
                  {Op::Add, 2, 2, 3},
                  {Op::Jnz, 2, 0, 0, 5}};
    }
    g.main.push_back({Op::Out, 1});
    g.main.push_back({Op::End});
    validate_graph(g);
    return g;
}

Ring pattern(Word sites, Word tag) {
    Ring r{Bytes(sites), Bytes(sites)};
    for (Word i = 0; i < sites; ++i) {
        r.tables[i] = Byte((tag >> (8 * (i % 4))) ^ (i * 37));
        r.initial[i] = (tag >> (i % 32)) & 1;
    }
    return r;
}

Word key(Word rep, Word slot) { return philox({rep, 0, slot, 1u << 24}, {1, 0})[0]; }

Count reference(DeviceBatch& b, Word rep, Word slot, Word population, Count world, Word sites,
                bool light, Limits limits) {
    Count work = 0;
    auto tag = key(rep, slot);
    auto g = program(light, tag);
    auto r = pattern(sites, tag);
    for (Word e = 0; e < 8; ++e) {
        Count lane = (world * population + slot) * 8 + e;
        RecallCase c{e >> 2, (e >> 1) & 1, e & 1};
        if (!sites) {
            Vm vm(g, 16, limits);
            for (int f = 0; f < 4; ++f) {
                vm.begin(c.ports(f));
                require(vm.advance(256) == Status::Complete, "benchmark VM failed");
            }
            require(vm.state() == b.sample_vm(lane, limits), "benchmark VM parity");
            work += vm.state().frame.work;
        } else {
            RingEngine ring(r, recall_wiring, limits);
            for (int f = 0; f < 4; ++f) {
                ring.begin(c.ports(f));
                require(ring.advance(sites) == Status::Complete, "benchmark ring failed");
            }
            auto [frame, signals] = b.sample_ring(lane, limits);
            require(ring.frame() == frame && ring.state() == signals, "benchmark ring parity");
            work += frame.work;
        }
    }
    return work;
}
} // namespace

Json benchmark(const Json& preset, const std::string& workload, const fs::path& out) {
    Word sites = workload == "ring5"      ? 5
                 : workload == "ring256"  ? 256
                 : workload == "ring4096" ? 4096
                                          : 0;
    bool light = workload == "light";
    require(sites || light || workload == "divergent", "unknown benchmark workload");
    auto& p = preset.at("physical");
    auto& l = preset.at("logical");
    require(p.at("backend") == "cuda" && l.at("master_seed") == "0000000000000001", "need CUDA seed 1");
    auto ids = l.at("replicate_ids").get<std::vector<Word>>();
    Word population = l.at("population");
    Limits limits{std::max(256u, sites), std::max(4096u, 4 * sites)};
    Count slice = std::max(Count(sites), natural(p.at("slice_work")));
    require(fs::create_directories(out), "benchmark needs fresh output");
    auto layout = device_layout(population, 8, sites ? 0 : 16, sites, sites);
    DeviceBatch b(layout, ids.size(), p.at("batch_cap"), p.at("vram_ceiling_bytes"),
                  p.at("external_headroom_bytes"));
    require(b.worlds() == ids.size(), "benchmark width not admitted, refusing partial result");
    Json spec = {{"schema", "algo-evolve.kernel/1"},
                 {"workload", workload},
                 {"seed", 1},
                 {"domain", 1},
                 {"replicate_ids", ids},
                 {"population", population},
                 {"episodes", 8},
                 {"frames", 4},
                 {"sites", sites},
                 {"wiring", "recall-v1"},
                 {"frame_work", limits.frame},
                 {"lifetime_work", limits.lifetime},
                 {"slice_work", slice},
                 {"physical", p},
                 {"provenance", preset.at("provenance")}};
    if (!sites)
        spec["slot_0"] = assembly(program(light, key(ids.front(), 0)));
    save_json(out / "kernel.json", spec);
    auto t = Clock::now();
    for (Count w = 0; w < b.worlds(); ++w)
        for (Word s = 0; s < population; ++s) {
            auto tag = key(ids[w], s);
            if (sites)
                b.upload(w, s, pattern(sites, tag));
            else
                b.upload(w, s, program(light, tag), {});
        }
    Count upload = elapsed_us(t);
    const auto wiring = device_wiring(recall_wiring);
    auto execute = [&]() {
        b.reset(limits.lifetime);
        for (int f = 0; f < 4; ++f) {
            b.begin(limits.frame, {}, f);
            while (b.advance(slice, wiring)) {
            }
        }
        return b.summarize();
    };
    auto warm = execute();
    auto work = reference(b, ids.front(), 0, population, 0, sites, light, limits);
    require(work == reference(b, ids.back(), population - 1, population, b.worlds() - 1, sites, light,
                              limits),
            "unexpected work variation");
    Count slots = product(population, b.worlds());
    require(warm.work == product(slots, work) && warm.completed == product(slots, 8) && !warm.faults,
            "warmup counters differ from reference");
    Interval timer;
    Json report = {{"spec", spec}, {"upload_us", upload}, {"samples", Json::array()}};
    for (int i = 0; i < 5; ++i) {
        t = Clock::now();
        timer.begin();
        auto s = execute();
        auto ns = timer.finish_ns();
        auto us = elapsed_us(t);
        require(s.work == warm.work && s.completed == warm.completed && !s.faults &&
                    s.correct == warm.correct && ns && us,
                "timed counters differ from warmup or empty interval");
        Json sample = {{"elapsed_us", us},
                       {"event_ns", ns},
                       {"completed", s.completed},
                       {"faults", s.faults},
                       {"work", s.work}};
        save_json(out / ("sample-" + std::to_string(i) + ".json"), sample);
        report["samples"].push_back(sample);
    }
    report["plan"] = b.plan();
    save_json(out / "result.json", report);
    return report;
}
} // namespace ae
