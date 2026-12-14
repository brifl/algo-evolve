#include "laboratory.hpp"
#include "checkpoint.hpp"
#include "progress.hpp"
#include "frontier.hpp"
#include <algorithm>
#include <csignal>
#include <memory>
#include <sys/resource.h>

namespace ae {
namespace fs = std::filesystem;

namespace {
Json score_json(const lab::Score& s) {
    return {{"correct", s.correct}, {"completed", s.completed},         {"work", s.work},
            {"bytes", s.bytes},     {"invocation_price", s.invocation}, {"carry_price", s.carry},
            {"faults", s.faults}};
}

Json body_json(const Material& m) {
    if (auto g = std::get_if<Genome>(&m)) {
        return assembly(*g);
    }
    const auto& r = std::get<Ring>(m);
    return {{"tables", r.tables}, {"initial", r.initial}};
}

Json pricing_json(const Pricing& p) {
    if (p.mode == PriceMode::Off) {
        return {{"mode", "off"}};
    }
    return {
        {"mode", p.mode == PriceMode::Invoke ? "invoke" : "carry"}, {"a", p.scale}, {"k", p.preferred}};
}

void count(Json& counts, const std::string& key) {
    counts[key] = counts.value(key, Count(0)) + 1;
}

Json edit_args(const lab::Proposal& e) {
    if (e.op == lab::Edit::Elite || e.op == lab::Edit::Copy) {
        return Json::object();
    }
    if (e.op == lab::Edit::Table) {
        return {{"site", e.pos}, {"bit", e.bit}};
    }
    if (e.op == lab::Edit::Signal) {
        return {{"site", e.pos}};
    }
    if (e.op == lab::Edit::Drop) {
        return {{"definition", e.body}};
    }
    Json out = {{"body", e.body < 0 ? Json("main") : Json(e.body)}, {"row", e.pos}};
    if (e.op == lab::Edit::Replace || e.op == lab::Edit::Insert) {
        out["new"] = assembly(e.row);
    }
    return out;
}
} // namespace

Json candidate(const Lab& l, const Material& m, const Json& id) {
    return {{"schema", "algo-evolve.candidate/1"},
            {"id", id},
            {"profile", l.vm ? "vm32-v1" : "ring-lut-v1"},
            {"task", "recall-v1"},
            {"private_words", l.words},
            {"frame_work", l.limits.frame},
            {"lifetime_work", l.limits.lifetime},
            {"tier_price", pricing_json(l.pricing)},
            {"sha256", material_hash(m)},
            {"material", body_json(m)}};
}

Json replay(const Json& c) {
    require(c.at("schema") == "algo-evolve.candidate/1" && c.at("task") == "recall-v1",
            "unknown replay schema or task");
    Lab l{};
    l.vm = c.at("profile") == "vm32-v1";
    require(l.vm || c.at("profile") == "ring-lut-v1", "unknown replay profile");
    l.words = natural(c.at("private_words"), 65535);
    l.limits = {natural(c.at("frame_work")), natural(c.at("lifetime_work"))};
    l.slice = 64;
    l.pricing = parse_price(c.at("tier_price"));
    Material m = l.vm ? Material(assemble(c.at("material")))
                      : Material(read_ring(c.at("material"), 5, recall_wiring));
    require(l.vm ? l.words > 0 : std::get<Ring>(m).tables.size() == 5, "invalid replay dimensions");
    require(material_hash(m) == c.at("sha256").get<std::string>(), "candidate hash mismatch");
    Json episodes = Json::array();
    auto score = evaluate(l, m, &episodes);
    return {{"schema", "algo-evolve.replay/1"},
            {"id", c.at("id")},
            {"sha256", material_hash(m)},
            {"score", score_json(score)},
            {"episodes", episodes}};
}

namespace {
lab::Score read_score(const Json& s) {
    return {natural(s.at("correct"), 8), natural(s.at("completed"), 8),
            natural(s.at("work")),       natural(s.at("invocation_price")),
            natural(s.at("bytes")),      natural(s.at("carry_price")),
            natural(s.at("faults"), 8)};
}

volatile std::sig_atomic_t pause_requested = 0;
struct Paused {
    Json result;
};

fs::path prefix(Word rep, Word gen, std::string_view type) {
    return fs::path("replicate-" + std::to_string(rep)) /
           (std::string(type) + "-" + std::to_string(gen) + ".json");
}
Count option(const Options& opts, const std::string& key, Count fallback = 0) {
    if (!opts.contains(key))
        return fallback;
    const auto& s = opts.at(key);
    require(!s.empty() && s.find_first_not_of("0123456789") == s.npos, "invalid " + key);
    return std::stoull(s);
}
std::string link_record(const std::string& prior, const Json& record, const Json& bank) {
    return digest(prior + digest(record.dump()) + digest(bank.dump()));
}
Json execute_population(Json run, const FounderSet& founders, fs::path dir, const Options& opts,
                        std::unique_ptr<RunStore> store = {}, Json frontier = nullptr) {
    auto l = laboratory(run, founders);
    auto& physical = run.at("physical");
    const auto& settings = run.at("observation");
    const auto interval = natural(settings.at("checkpoint_every_generations"));
    const Word keep = natural(settings.at("keep_last"), UINT32_MAX);
    const Count stop_after = option(opts, "--pause-after-generations");
    auto pause_work = option(opts, "--pause-at-work");
    require(!pause_work || l.vm || pause_work >= 5, "pause allowance cannot admit a ring tick");
    // Account for host JSON trees, encoded copies and the largest resident generation.
    // First-frame snapshots hold one world's lanes. Scored snapshots refer to immutable banks.
    auto host_required =
        sum(1u << 18, sum(product(l.replicates.size(), 2048), product(l.population, 128u << 10)));
    if (pause_work || (!frontier.is_null() && frontier.contains("lanes")))
        host_required =
            sum(host_required, product(product(l.population, 8), sum(8192, product(l.words, 128))));
    require(host_required <= natural(physical.at("host_ceiling_bytes")),
            "checkpoint host staging required_bytes=" + std::to_string(host_required));
    bool restoring = bool(store);
    Count admission_us = 0;
    bool first_admission = true;
    Json plans = Json::array();
    Count evaluated = 0, births = 0, correct = 0, work = 0, new_records = 0;
    if (!restoring) {
        require(!fs::exists(dir), "run needs a fresh output directory: " + dir.string());
        run["provenance"]["run_id"] = new_run_id();
        frontier = {{"schema", "algo-evolve.population-frontier/1"}, {"worlds", Json::object()}};
        for (auto rep : l.replicates)
            frontier["worlds"][std::to_string(rep)] = {
                {"scored", 0}, {"next", "founders"}, {"chain", ""}};
    }
    auto ready = [&](const Json& plan) {
        if (store)
            return;
        require(fs::create_directories(dir), "cannot create fresh output directory");
        store = std::make_unique<RunStore>(dir);
        store->quota = physical.at("disk_quota_bytes");
        store->host_limit = physical.at("host_ceiling_bytes");
        if (!plan.empty())
            run["provenance"]["device_plan"] = plan;
        if (!founders.slots.empty()) {
            Json catalog;
            for (Word s = 0; s < l.population; ++s) {
                std::string name = run.at("logical").at("founders").at(s).at("name");
                catalog[l.vm ? "genomes" : "rings"][name] = body_json(founders.slots[s]);
            }
            store->record("founders.json", catalog);
            run["provenance"]["founder_catalog"] = "founders.json";
        }
        store->record("resolved.json", run);
    };
    auto read_bank = [&](Word rep, Word gen) {
        Generation g;
        auto record = read_json(dir / prefix(rep, gen, "generation"));
        auto bank = read_json(dir / prefix(rep, gen, "material"));
        require(bank.size() == l.population && record.at("slots").size() == l.population,
                "invalid scored population length");
        for (Word s = 0; s < l.population; ++s) {
            const auto& row = record.at("slots").at(s);
            auto m = l.vm ? Material(assemble(bank.at(s)))
                          : Material(read_ring(bank.at(s), 5, recall_wiring));
            require(row.at("id") == Json({rep, gen, s}) &&
                        material_hash(m) == row.at("sha256").get<std::string>(),
                    "scored bank material identity mismatch");
            g.material.push_back(std::move(m));
            g.scores.push_back(read_score(row.at("score")));
        }
        return g;
    };
    auto& worlds = frontier.at("worlds");
    require(frontier.at("schema") == "algo-evolve.population-frontier/1" &&
                worlds.size() == l.replicates.size(),
            "incompatible population frontier");
    if (restoring) {
        auto validated_at = Clock::now();
        for (auto rep : l.replicates) {
            auto& w = worlds.at(std::to_string(rep));
            Word scored = natural(w.at("scored"), l.generations);
            std::string chain, trace_chain;
            for (Word gen = 0; gen < scored; ++gen) {
                auto record = read_json(dir / prefix(rep, gen, "generation"));
                auto bank = read_json(dir / prefix(rep, gen, "material"));
                if (w.contains("trace_chain")) {
                    auto trace = read_json(dir / prefix(rep, gen, "episodes"));
                    trace_chain = digest(trace_chain + trace.dump());
                }
                chain = link_record(chain, record, bank);
                for (const auto& row : record.at("slots")) {
                    auto s = read_score(row.at("score"));
                    evaluated = sum(evaluated, 8);
                    correct = sum(correct, s.correct);
                    work = sum(work, s.work);
                    births += gen != 0;
                }
                if (rep == l.replicates.front() && gen == 1) {
                    Word slot = l.population > 1 ? 1 : 0;
                    auto parent = record.at("slots").at(slot).at("parent_id");
                    for (auto name : {"parent", "child"}) {
                        Json id = std::string_view(name) == "parent" ? parent : Json({rep, gen, slot});
                        auto expected =
                            candidate(l, read_bank(rep, id.at(1)).material.at(id.at(2)), id);
                        require(read_json(dir / (std::string(name) + ".json")) == expected,
                                "conflicting committed export: " + std::string(name));
                    }
                }
            }
            require(trace_chain == w.value("trace_chain", std::string()), "episode trace checksum");
            require(chain == w.at("chain").get<std::string>(),
                    "committed record checksum: replicate-" + std::to_string(rep));
            require(w.at("next") == (scored == l.generations ? "done"
                                     : scored                ? "breed"
                                     : frontier.contains("lanes") && rep == l.replicates.front()
                                         ? "first-frame"
                                         : "founders"),
                    "invalid next phase");
        }
        require(frontier.at("totals") == Json({evaluated, births, correct, work}),
                "frontier totals mismatch");
        if (frontier.contains("lanes")) {
            const auto& lanes = frontier.at("lanes");
            require(lanes.size() == l.population, "invalid live population length");
            Word rep = l.replicates.front();
            for (Word s = 0; s < l.population; ++s) {
                const auto& cases = lanes.at(s);
                require(cases.size() == 8, "invalid live episode count");
                auto m = founder(l, founders, rep, s);
                for (Word e = 0; e < 8; ++e) {
                    check_lane(cases.at(e), rep, s, e, m);
                    const auto& state = cases.at(e).at("state");
                    if (l.vm)
                        decode_vm(state, std::get<Genome>(m), l);
                    else
                        decode_ring(state, l);
                }
            }
        }
        store->read_us += elapsed_us(validated_at);
        plans = frontier.at("plans");
        if (!frontier.contains("result") && fs::exists(dir / "result.json")) {
            Json final_manifest;
            auto final = store->restore(dir / "checkpoints/latest", final_manifest);
            require(final.contains("result"),
                    "orphan result conflicts with an incomplete latest frontier");
            return execute_population(run, founders, dir, opts, std::move(store), std::move(final));
        }
        if (frontier.contains("result")) {
            const auto& result = frontier.at("result");
            store->record("result.json", result);
            return result;
        }
    }
    require(!pause_work || worlds.at(std::to_string(l.replicates.front())).at("scored") == 0,
            "--pause-at-work requires the first founder frame");
    // Preserve the original resolved bytes across physical overrides.
    Json immutable = restoring ? read_json(dir / "resolved.json") : Json();
    Progress progress(natural(settings.at("progress_every_generations")),
                      option(opts, "--sample-delay-ms"));
    frontier["execution"] = {{"physical", physical},
                             {"revision", run.at("provenance").at("build_revision")},
                             {"source_checkpoint", store ? store->source : std::string()}};
    auto publish = [&] {
        frontier["totals"] = {evaluated, births, correct, work};
        frontier["plans"] = plans;
        return store->publish(restoring ? immutable : run, frontier, keep);
    };
    auto stop = [&](Clock::time_point paused_at) {
        auto pointer = publish();
        throw Paused{{{"status", "paused"},
                      {"checkpoint", pointer},
                      {"work", work},
                      {"snapshot_bytes", store->last_bytes},
                      {"checkpoint_write_us", store->write_us},
                      {"pause_publication_us", store->last_write_us},
                      {"pause_us", elapsed_us(paused_at)},
                      {"host_staging_bound_bytes", host_required}}};
    };
    Count progress_us{};
    auto observe = [&](Word rep, Word gen, const Generation& g) {
        auto observed_at = Clock::now();
        Json prev;
        if (gen)
            prev = read_json(dir / prefix(rep, gen - 1, "generation"));
        Json slots = Json::array(), hist = Json::object(), edits = Json::object(),
             results = Json::object();
        Word best = 0;
        for (Word s = 0; s < l.population; ++s) {
            auto& score = g.scores.at(s);
            auto hash = material_hash(g.material[s]);
            Json id = {rep, gen, s};
            Json row = {{"id", id}, {"sha256", hash}, {"score", score_json(score)}};
            if (lab::compare(score, g.scores[best]) < 0) {
                best = s;
            }
            for (auto key : {"correct", "completed", "work"}) {
                auto& distribution = hist[key];
                if (distribution.is_null()) {
                    distribution = Json::object();
                }
                count(distribution, std::to_string(natural(row.at("score").at(key))));
            }
            if (gen) {
                const auto& r = g.receipts[s];
                Json parent = {rep, gen - 1, r.parent};
                row["parent_id"] = parent;
                row["parent_sha256"] = prev.at("slots").at(r.parent).at("sha256");
                row["op"] = edit_name(r.edit.op);
                row["result"] = result_name(r.result);
                row["args"] = edit_args(r.edit);
                row["slot_tiebreak"] = r.tie;
                if (s && !l.neutral) {
                    row["tournament"] = {r.pair[0], r.pair[1]};
                }
                count(edits, edit_name(r.edit.op));
                count(results, result_name(r.result));
                if (rep == l.replicates.front() && gen == 1 && s == (l.population > 1 ? 1u : 0u)) {
                    store->record("parent.json",
                                  candidate(l, read_bank(rep, 0).material.at(r.parent), parent));
                    store->record("child.json", candidate(l, g.material[s], id));
                }
                ++births;
            } else {
                row["origin"] = founders.slots.empty()
                                    ? Json("lab-v1")
                                    : run.at("logical").at("founders").at(s).at("name");
                row["founder_material"] = body_json(g.material[s]);
            }
            slots.push_back(std::move(row));
            evaluated = sum(evaluated, 8);
            correct = sum(correct, score.correct);
            work = sum(work, score.work);
        }
        Json record = {{"schema", "algo-evolve.generation/1"},
                       {"replicate", rep},
                       {"generation", gen},
                       {"slots", std::move(slots)},
                       {"distributions", hist},
                       {"operators", edits},
                       {"outcomes", results},
                       {"best_slot", best},
                       {"best_score", score_json(g.scores[best])}};

        Json bank = Json::array();
        for (const auto& m : g.material)
            bank.push_back(body_json(m));
        store->record(prefix(rep, gen, "material"), bank);
        if (!g.traces.empty())
            store->record(prefix(rep, gen, "episodes"), g.traces);
        store->record(prefix(rep, gen, "generation"), record);
        auto& w = worlds.at(std::to_string(rep));
        if (!g.traces.empty())
            w["trace_chain"] = digest(w.value("trace_chain", std::string()) + g.traces.dump());
        w["chain"] = link_record(w.at("chain"), record, bank);
        w["scored"] = gen + 1;
        w["next"] = gen + 1 == l.generations ? "done" : "breed";
        auto offered_at = Clock::now();
        progress.offer(rep, gen, best, g.scores[best].correct, g.scores[best].work,
                       g.scores[best].bytes);
        progress_us += elapsed_us(offered_at);
        frontier.erase("lanes");
        ++new_records;
        if (pause_requested || (stop_after && new_records == stop_after))
            stop(observed_at);
        if (interval && (gen + 1) % interval == 0)
            publish();
    };
    // World groups are formed from logical cursors. A new allocation may split a previous wave.
    for (size_t i = 0; i < l.replicates.size();) {
        auto rep = l.replicates[i];
        Word scored = worlds.at(std::to_string(rep)).at("scored");
        if (scored == l.generations) {
            ++i;
            continue;
        }
        Lab group = l;
        group.replicates = {rep};
        ++i;
        Restart restart;
        if (rep == l.replicates.front() && scored == 0) {
            restart.pause_work = pause_work;
            restart.lanes = frontier.value("lanes", Json());
        }
        if (!restart.pause_work && restart.lanes.is_null())
            while (i < l.replicates.size() &&
                   worlds.at(std::to_string(l.replicates[i])).at("scored") == scored)
                group.replicates.push_back(l.replicates[i++]);
        restart.trace_ids = settings.at("trace_episode_ids").get<std::vector<Word>>();
        std::sort(restart.trace_ids.begin(), restart.trace_ids.end());
        restart.scored = scored;
        restart.parent = [&](Word id) { return read_bank(id, scored - 1); };
        auto group_start = Clock::now();
        restart.ready = [&](const Json& plan) {
            if (restoring && first_admission)
                admission_us = elapsed_us(group_start);
            first_admission = false;
            ready(plan);
            if (!plan.empty())
                frontier["active_device_plan"] = plan;
        };
        restart.pause = [&](Json lanes) {
            frontier["lanes"] = std::move(lanes);
            worlds.at(std::to_string(rep))["next"] = "first-frame";
            stop(Clock::now());
        };
        generations(
            group, founders, physical, {}, observe, [&](const Json& p) { plans.push_back(p); },
            restart);
    }
    struct rusage usage{};
    getrusage(RUSAGE_SELF, &usage);
    Json report = {{"schema", "algo-evolve.result/1"},
                   {"logical_sha256", run.at("logical_sha256")},
                   {"build_revision", run.at("provenance").at("build_revision")},
                   {"episodes", evaluated},
                   {"births", births},
                   {"correct", correct},
                   {"misses", evaluated - correct},
                   {"work", work},
                   {"device_plans", plans},
                   {"worlds", worlds},
                   {"recovery",
                    {{"source_checkpoint", store->source},
                     {"physical", physical},
                     {"checkpoint_write_us", store->write_us},
                     {"restore_us", store->read_us},
                     {"required_record_us", store->record_us},
                     {"progress_offer_us", progress_us},
                     {"initial_readmission_us", admission_us},
                     {"last_snapshot_bytes", store->last_bytes},
                     {"peak_chunk_bytes", store->peak_chunk},
                     {"observation", progress.finish()},
                     {"writer", "synchronous"},
                     {"host_peak_rss_bytes", Count(usage.ru_maxrss) * 1024},
                     {"host_staging_bound_bytes", host_required},
                     {"application_pinned_bytes", 0}}}};
    frontier["result"] = report;
    publish();
    store->record("result.json", report);
    return report;
}
} // namespace

void request_pause(int) { pause_requested = 1; }

Json run_population(Json run, const FounderSet& founders, const fs::path&, const Options& opts) {
    try {
        fs::path dir = run.at("observation").at("output_dir").get<std::string>();
        return execute_population(run, founders, dir, opts);
    } catch (const Paused& p) {
        return p.result;
    }
}

Json resume_population(const fs::path& checkpoint, const Options& opts) {
    auto dir = fs::absolute(checkpoint).parent_path().parent_path();
    auto store = std::make_unique<RunStore>(dir);
    auto original = read_json(dir / "resolved.json");
    store->host_limit = natural(original.at("physical").at("host_ceiling_bytes"));
    Json saved;
    auto frontier = store->restore(checkpoint, saved);
    FounderSet founders;
    auto backend = opts.contains("--backend") ? opts.at("--backend")
                                              : saved.at("physical").at("backend").get<std::string>();
    require(backend == saved.at("physical").at("backend").get<std::string>(),
            "resume requires original backend");
    auto run = resolve_manifest(dir / "resolved.json", backend, "", &founders);
    auto& p = run.at("physical");
    auto cap = option(opts, "--batch-cap", p.at("batch_cap"));
    auto slice = option(opts, "--slice-work", p.at("slice_work"));
    require(cap && cap <= UINT32_MAX && slice &&
                (run.at("logical").at("profile") == "vm32-v1" || slice >= 5),
            "invalid resume scheduling");
    p["slice_work"] = slice;
    p["batch_cap"] = cap;
    store->quota = option(opts, "--disk-quota-bytes", p.at("disk_quota_bytes"));
    p["disk_quota_bytes"] = store->quota;
    try {
        return execute_population(run, founders, dir, opts, std::move(store), std::move(frontier));
    } catch (const Paused& paused) {
        return paused.result;
    }
}
} // namespace ae
