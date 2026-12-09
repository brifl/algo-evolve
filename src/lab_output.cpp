#include "laboratory.hpp"
#include <fstream>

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

void save_json(const fs::path& path, const Json& value) {
    auto tmp = path;
    tmp += ".tmp";
    std::ofstream f;
    f.exceptions(std::ios::failbit | std::ios::badbit);
    f.open(tmp, std::ios::binary);
    f << value.dump() << '\n';
    f.close();
    fs::rename(tmp, path);
}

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

Json run_population(Json run, const FounderSet& founders, const fs::path& config) {
    auto l = laboratory(run, founders);
    fs::path dir = run.at("observation").at("output_dir").get<std::string>();
    require(!fs::exists(dir), "run needs a fresh output directory: " + dir.string());
    if (!founders.slots.empty()) {
        auto& catalog = run["provenance"]["founder_catalog"];
        catalog = fs::proximate(fs::absolute(config.parent_path() / catalog.get<std::string>()),
                                fs::absolute(dir))
                      .generic_string();
    }
    Json plans = Json::array();
    bool opened = false;
    auto open = [&] {
        if (opened) {
            return;
        }
        require(fs::create_directories(dir), "cannot create fresh output directory");
        opened = true;
    };

    struct Previous {
        std::vector<std::string> hashes;
        std::vector<Material> extraction_parents;
    };

    std::map<Word, Previous> previous;
    Count evaluated = 0, births = 0, correct = 0, work = 0;
    auto observe = [&](Word rep, Word gen, const Generation& g) {
        open();
        auto& prev = previous[rep];
        Json slots = Json::array(), hist = Json::object(), edits = Json::object(),
             results = Json::object();
        std::vector<std::string> hashes;
        Word best = 0;
        for (Word s = 0; s < l.population; ++s) {
            auto& score = g.scores.at(s);
            hashes.push_back(material_hash(g.material[s]));
            Json id = {rep, gen, s};
            Json row = {{"id", id}, {"sha256", hashes.back()}, {"score", score_json(score)}};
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
                row["parent_sha256"] = prev.hashes.at(r.parent);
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
                    save_json(dir / "parent.json",
                              candidate(l, prev.extraction_parents.at(r.parent), parent));
                    save_json(dir / "child.json", candidate(l, g.material[s], id));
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
        auto path = dir / ("replicate-" + std::to_string(rep));
        if (!gen) {
            fs::create_directory(path);
        }
        save_json(path / ("generation-" + std::to_string(gen) + ".json"),
                  {{"schema", "algo-evolve.generation/1"},
                   {"replicate", rep},
                   {"generation", gen},
                   {"slots", std::move(slots)},
                   {"distributions", hist},
                   {"operators", edits},
                   {"outcomes", results},
                   {"best_slot", best},
                   {"best_score", score_json(g.scores[best])}});
        prev.hashes = std::move(hashes);
        if (rep == l.replicates.front() && !gen && l.generations > 1) {
            prev.extraction_parents = g.material;
        } else {
            prev.extraction_parents.clear();
        }
        if (gen + 1 == l.generations) {
            previous.erase(rep);
        }
    };
    generations(l, founders, run.at("physical"), {}, observe, [&](const Json& plan) {
        plans.push_back(plan);
        if (plans.size() == 1) {
            run["provenance"]["device_plan"] = plan;
        }
        open();
    });
    Json report = {{"schema", "algo-evolve.result/1"},
                   {"logical_sha256", run.at("logical_sha256")},
                   {"build_revision", run.at("provenance").at("build_revision")},
                   {"episodes", evaluated},
                   {"births", births},
                   {"correct", correct},
                   {"misses", evaluated - correct},
                   {"work", work},
                   {"device_plans", plans}};
    save_json(dir / "resolved.json", run);
    save_json(dir / "result.json", report);
    return report;
}
} // namespace ae
