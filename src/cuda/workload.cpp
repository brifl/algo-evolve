#include "batch.hpp"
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

void cuda_generations(const Lab& l, const FounderSet& founders, const Json& physical,
                      const std::vector<lab::Script>& script, const Observe& observe,
                      const Plans& plan) {
    auto layout = device_layout(l.population, 8, l.words, l.vm ? 0 : 5, l.site_capacity);
    for (std::size_t first = 0; first < l.replicates.size();) {
        DeviceBatch b(layout, l.replicates.size() - first, physical.at("batch_cap"),
                      physical.at("vram_ceiling_bytes"), physical.at("external_headroom_bytes"));
        for (Count w = 0; w < b.worlds(); ++w) {
            Word rep = l.replicates[first + w];
            b.identify(w, rep, script);
            for (Word s = 0; s < l.population; ++s) {
                auto m = founder(l, founders, rep, s);
                if (l.vm) {
                    b.upload(w, s, std::get<Genome>(m), l.pricing);
                } else {
                    b.upload(w, s, std::get<Ring>(m));
                }
            }
        }
        for (Word gen = 0; gen < l.generations; ++gen) {
            b.reset(l.limits.lifetime);
            for (int f = 0; f < 4; ++f) {
                b.begin(l.limits.frame, {}, f);
                while (b.advance(l.slice, device_wiring(recall_wiring))) {
                }
            }
            b.score_slots();
            for (Count w = 0; w < b.worlds(); ++w) {
                observe(l.replicates[first + w], gen, b.collect(w, gen != 0));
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
