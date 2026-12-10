#include "batch.hpp"
#include "../frontier.hpp"
#include <algorithm>
#include <fstream>

namespace ae {
Json cuda_workload(Json run, const FounderSet& founders, const std::filesystem::path& config,
                   bool execute) {
    const auto& l = run.at("logical");
    const auto& p = run.at("physical");
    bool vm = l.at("profile") == "vm32-v1";
    if (execute) {
        require(l.at("task") == "recall-v1", "the bounded smoke schedule requires recall-v1");
    }
    auto layout =
        device_layout(l.at("population"), l.at("episodes"), vm ? l.at("private_words").get<Word>() : 0,
                      vm ? 0 : 5, vm ? 0 : l.at("max_ring_length").get<Word>());
    Limits limits{l.at("frame_work"), l.at("lifetime_work")};
    Count replicates = l.at("replicate_ids").size();
    Count first = 0, waves = 0, work = 0, correct = 0, completed = 0, faults = 0, invoked = 0, carry = 0,
          peak = 0;
    if (execute && founders.pricing.mode == PriceMode::Invoke) {
        Count bound = 0;
        auto episode_work = limits.frame > limits.lifetime / 4 ? limits.lifetime : limits.frame * 4;
        for (const auto& slot : founders.slots) {
            bound = sum(bound, invocation_bound(std::get<Genome>(slot), founders.pricing, episode_work));
        }
        if (founders.slots.empty()) {
            bound = product(layout.population,
                            invocation_bound(founders.library, founders.pricing, episode_work));
        }
        product(product(bound, layout.episodes), replicates);
    }
    if (execute && founders.pricing.mode == PriceMode::Carry) {
        Count per_world = 0;
        for (const auto& slot : founders.slots) {
            per_world = sum(per_world, carry_charge(std::get<Genome>(slot), founders.pricing));
        }
        if (founders.slots.empty()) {
            per_world = product(layout.population, carry_charge(founders.library, founders.pricing));
        }
        product(per_world, replicates);
    }
    std::optional<Lab> generated;
    if (founders.slots.empty()) {
        generated = laboratory(run, founders);
    }
    while (first < replicates) {
        DeviceBatch b(layout, replicates - first, p.at("batch_cap"), p.at("vram_ceiling_bytes"),
                      p.at("external_headroom_bytes"));
        for (Count w = 0; w < b.worlds(); ++w) {
            for (Word slot = 0; slot < layout.population; ++slot) {
                auto material =
                    founders.slots.empty()
                        ? founder(*generated, founders, l.at("replicate_ids").at(first + w), slot)
                        : founders.slots.at(slot);
                if (vm) {
                    b.upload(w, slot, std::get<Genome>(material), founders.pricing);
                } else {
                    b.upload(w, slot, std::get<Ring>(material));
                }
            }
        }
        b.reset(limits.lifetime);
        auto plan = b.plan();
        peak = std::max(peak, natural(plan.at("estimated_attributable_peak_bytes")));
        if (first == 0) {
            run["provenance"]["device_plan"] = std::move(plan);
            if (!execute) {
                return run;
            }
            std::filesystem::path dir = run.at("observation").at("output_dir").get<std::string>();
            require(std::filesystem::create_directories(dir),
                    "smoke needs a fresh output directory: " + dir.string());
            std::ofstream out(dir / "resolved.json", std::ios::binary);
            out.exceptions(std::ios::failbit | std::ios::badbit);
            auto saved = run;
            if (!founders.slots.empty()) {
                auto catalog =
                    config.parent_path() / run.at("provenance").at("founder_catalog").get<std::string>();
                saved["provenance"]["founder_catalog"] =
                    std::filesystem::proximate(std::filesystem::absolute(catalog),
                                               std::filesystem::absolute(dir))
                        .generic_string();
            }
            out << saved.dump(2) << '\n';
            out.close();
        }
        for (int f = 0; f < 4; ++f) {
            b.begin(limits.frame, {}, f);
            while (b.advance(p.at("slice_work"), device_wiring(recall_wiring))) {
            }
        }
        auto s = b.summarize();
        work = sum(work, s.work);
        correct = sum(correct, s.correct);
        completed = sum(completed, s.completed);
        faults = sum(faults, s.faults);
        invoked = sum(invoked, s.invocation);
        carry = sum(carry, s.carry);
        first += b.worlds();
        ++waves;
    }
    run["smoke"] = {{"evaluated_generation", 0},
                    {"waves", waves},
                    {"replicates", first},
                    {"episodes", product(replicates, product(layout.population, layout.episodes))},
                    {"completed", completed},
                    {"correct", correct},
                    {"faults", faults},
                    {"work", work},
                    {"invocation_price", invoked},
                    {"carry_price", carry},
                    {"estimated_attributable_peak_bytes", peak}};
    return run;
}

namespace {
// One admitted founder world, captured across all eight cases after a single bounded offer.
// Completed lanes keep their acknowledged response and their next input remains pending.
void first_frame(DeviceBatch& batch, const Lab& l, const FounderSet& founders, Word rep,
                 const Restart& start) {
    Count consumed = 0;
    for (Word slot = 0; slot < l.population && !start.lanes.is_null(); ++slot) {
        auto m = founder(l, founders, rep, slot);
        for (Word e = 0; e < 8; ++e) {
            const auto& entry = start.lanes.at(slot).at(e);
            check_lane(entry, rep, slot, e, m);
            auto& state = entry.at("state");
            Count lane = Count(slot) * 8 + e;
            if (l.vm)
                batch.restore(lane, decode_vm(state, std::get<Genome>(m), l));
            else {
                auto [frame, signals] = decode_ring(state, l);
                batch.restore(lane, frame, signals);
            }
            if (state.at("frame").at("status") == "YIELD")
                consumed = natural(state.at("frame").at("work"));
        }
    }
    if (!start.pause_work)
        return;
    require(start.pause_work > consumed, "pause position already reached");
    batch.advance(start.pause_work - consumed, device_wiring(recall_wiring));
    Json lanes = Json::array();
    for (Word slot = 0; slot < l.population; ++slot) {
        auto m = founder(l, founders, rep, slot);
        Json cases = Json::array();
        for (Word e = 0; e < 8; ++e) {
            Count lane = Count(slot) * 8 + e;
            Json state;
            if (l.vm)
                state = logical(batch.sample_vm(lane, l.limits));
            else {
                auto [frame, signals] = batch.sample_ring(lane, l.limits);
                state = logical(frame, signals);
            }
            cases.push_back(lane_record(rep, slot, e, m, std::move(state)));
        }
        lanes.push_back(std::move(cases));
    }
    start.pause(std::move(lanes));
}
} // namespace
void cuda_generations(const Lab& l, const FounderSet& founders, const Json& physical,
                      const std::vector<lab::Script>& script, const Observe& observe, const Plans& plan,
                      const Restart& start) {
    auto layout = device_layout(l.population, 8, l.words, l.vm ? 0 : 5, l.site_capacity);
    for (std::size_t first = 0; first < l.replicates.size();) {
        DeviceBatch b(layout, l.replicates.size() - first, physical.at("batch_cap"),
                      physical.at("vram_ceiling_bytes"), physical.at("external_headroom_bytes"));
        for (Count w = 0; w < b.worlds(); ++w) {
            Word rep = l.replicates[first + w];
            b.identify(w, rep, script);
            Generation parent;
            if (start.scored) {
                parent = start.parent(rep);
                b.upload_scores(w, parent.scores);
            }
            for (Word s = 0; s < l.population; ++s) {
                auto m = start.scored ? parent.material.at(s) : founder(l, founders, rep, s);
                if (l.vm) {
                    b.upload(w, s, std::get<Genome>(m), l.pricing);
                } else {
                    b.upload(w, s, std::get<Ring>(m));
                }
            }
        }
        b.reset(l.limits.lifetime);
        if (start.ready)
            start.ready(b.plan());
        if (start.scored)
            b.breed(l, start.scored - 1, !script.empty());
        for (Word gen = start.scored; gen < l.generations; ++gen) {
            b.reset(l.limits.lifetime);
            for (int f = 0; f < 4; ++f) {
                b.begin(l.limits.frame, {}, f);
                if (!f && !gen && (start.pause_work || !start.lanes.is_null()))
                    first_frame(b, l, founders, l.replicates.at(first), start);
                while (b.advance(l.slice, device_wiring(recall_wiring))) {
                }
            }
            b.score_slots();
            for (Count w = 0; w < b.worlds(); ++w) {
                auto population = b.collect(w, gen != 0);
                for (Word id : start.trace_ids) {
                    Word slot = id / 8, e = id % 8;
                    if (slot >= l.population)
                        continue;
                    Count lane = w * l.population * 8 + id;
                    Json state;
                    if (l.vm)
                        state = logical(b.sample_vm(lane, l.limits));
                    else {
                        auto [f, signals] = b.sample_ring(lane, l.limits);
                        state = logical(f, signals);
                    }
                    population.traces.push_back(
                        episode_trace(slot, e, state, population.scores[slot].carry));
                }
                observe(l.replicates[first + w], gen, population);
            }
            if (gen + 1 < l.generations) {
                b.breed(l, gen, !script.empty());
            }
        }
        plan(b.plan()); // sample allocator counters after all generations, before releasing the wave
        first += b.worlds();
    }
}
} // namespace ae
