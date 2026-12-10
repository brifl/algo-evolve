#include "laboratory.hpp"
#include "checkpoint.hpp"
#include <iostream>

namespace ae {
namespace {
void equal(std::string field, const Json& actual, const Json& expected) {
    require(actual == expected,
            "generation." + field + ": expected " + expected.dump() + ", actual " + actual.dump());
}

lab::Script decode(const Json& draw, Word population) {
    lab::Script s{};
    if (draw.value("elite", false)) {
        return s;
    }
    require(draw.at("tournament").size() == 2, "expected tournament pair");
    for (int k = 0; k < 2; ++k) {
        s.pair[k] = natural(draw.at("tournament").at(k), population - 1);
    }
    auto& e = s.edit;
    auto name = draw.at("op").get<std::string>();
    for (int i = 0; i < 7; ++i) {
        if (name == edit_name(lab::Edit(i))) {
            e.op = lab::Edit(i);
        }
    }
    require(name == edit_name(e.op), "unknown script edit");
    if (e.op != lab::Edit::Copy) {
        require(draw.at("body") == "main", "golden script requires main");
        e.pos = natural(draw.at("row"), 63);
        if (draw.contains("new")) {
            e.row = assemble({{"main", {draw.at("new")}}, {"definitions", Json::object()}}).main.at(0);
        }
    }
    return s;
}

void operator_edges(const Json& physical) {
    const Json material = {{"main",
                            {{"IMM", 6, 7},
                             {"JNZ", 6, 4},
                             {"CALL", 1, 7, 5, 7, 3},
                             {"ADD", 5, 7, 4},
                             {"OUT", 5},
                             {"JNZ", 6, 6}}},
                           {"definitions",
                            {{"0", {{"IMM", 0, 0}, {"ADD", 1, 1, 0}}},
                             {"1", {{"CALL", 0, 3, 2, 1, 0}, {"ST", 0, 1}}},
                             {"2", {{"LD", 0, 0}, {"LD", 0, 0}}}}}};
    FounderSet f;
    f.slots.assign(8, assemble(material));
    Lab l{8, 2, 16, 0, true, false, 1, 3, {}, {}, {0}};
    std::vector<lab::Script> scripts(8);
    scripts[1].edit = {lab::Edit::Inline, -1, 2};
    scripts[2].edit = {lab::Edit::Factor, -1, 2};
    scripts[3].edit = {lab::Edit::Delete, -1, 4};
    scripts[4].edit = {lab::Edit::Drop, 2};
    scripts[5].edit = {lab::Edit::Drop, 0};
    scripts[6].edit = {lab::Edit::Replace, 0, 0, 0, Row{Op::Call}};
    scripts[7].edit = {lab::Edit::Insert, -1, 4, 0, Row{Op::Jnz, 0, 0, 0, 4}};
    generations(
        l, f, physical, scripts,
        [&](Word, Word gen, const Generation& g) {
            if (!gen) {
                return;
            }
            auto body = [&](int s) { return assembly(std::get<Genome>(g.material[s])); };
            for (int s : {1, 2, 3, 4, 7}) {
                equal("edit.applied", result_name(g.receipts[s].result), "APPLIED");
            }
            auto inlined = body(1);
            equal("inline.call_aliases", inlined.at("main").at(2), {"CALL", 0, 3, 7, 5, 7});
            equal("inline.store", inlined.at("main").at(3), {"ST", 7, 5});
            equal("inline.retained", inlined.at("definitions"), material.at("definitions"));
            auto factored = body(2);
            equal("factor.renamed", factored.at("definitions").at("3"),
                  {{"CALL", 1, 0, 1, 0, 2}, {"ADD", 1, 0, 3}});
            equal("factor.actuals", factored.at("main").at(2), {"CALL", 3, 7, 5, 3, 4});
            equal("delete.target", body(3).at("main").at(1), {"JNZ", 6, 4});
            equal("delete.sentinel", body(3).at("main").back(), {"JNZ", 6, 5});
            equal("drop.unused", body(4).at("definitions").contains("2"), false);
            equal("drop.referenced", result_name(g.receipts[5].result), "REFERENCED");
            equal("replace.cycle", result_name(g.receipts[6].result), "CALL_CYCLE");
            for (int s : {5, 6}) {
                equal("rejected.material", body(s), material);
            }
            auto inserted = body(7).at("main");
            equal("insert.existing_target", inserted.at(1), {"JNZ", 6, 5});
            equal("insert.generated_target", inserted.at(4), {"JNZ", 0, 4});
            equal("insert.sentinel", inserted.back(), {"JNZ", 6, 7});
        },
        [](const Json&) {});
    std::cout
        << "PASS lab-v1 edit boundaries, nested substitutions, rejected copies and branch rebasing\n";
}
} // namespace

void generation_vectors(const Json& v, bool cuda, const std::filesystem::path& out) {
    const auto& expected = v.at("generation");
    FounderSet f;
    for (auto& name : expected.at("parents")) {
        f.slots.push_back(assemble(v.at("genomes").at(name.get<std::string>())));
    }
    Lab l{Word(f.slots.size()), 2, 16, 0, true, false, 1, 64, {}, {}, {0}};
    Json physical = {{"backend", cuda ? "cuda" : "reference"},
                     {"batch_cap", 1},
                     {"vram_ceiling_bytes", 4ull << 30},
                     {"external_headroom_bytes", 1ull << 30}};
    std::vector<lab::Script> script;
    for (auto& draw : expected.at("draws")) {
        script.push_back(decode(draw, l.population));
    }
    for (bool scripted : {true, false}) {
        generations(
            l, f, physical, scripted ? script : std::vector<lab::Script>{},
            [&](Word, Word gen, const Generation& g) {
                for (Word s = 0; s < l.population; ++s) {
                    const auto& score = g.scores[s];
                    std::string prefix = (scripted ? "scripted" : "seed1") + std::string(".g") +
                                         std::to_string(gen) + ".slot" + std::to_string(s) + ".";
                    auto check = [&](const char* field, const Json& actual, const Json& want) {
                        equal(prefix + field, actual, want);
                    };
                    if (!gen) {
                        check("correct", score.correct, expected.at("parent_correct").at(s));
                        check("completed", score.completed, expected.at("parent_completed").at(s));
                        check("work", score.work, expected.at("parent_work").at(s));
                        check("bytes", score.bytes, expected.at("parent_bytes").at(s));
                        continue;
                    }
                    const auto& r = g.receipts[s];
                    if (scripted) {
                        check("parent", r.parent, expected.at("winner_slots").at(s));
                        check("result", result_name(r.result), expected.at("edit_results").at(s));
                        check("correct", score.correct, expected.at("child_correct").at(s));
                        check("work", score.work, expected.at("child_work").at(s));
                        check("bytes", score.bytes, expected.at("child_bytes").at(s));
                        if (r.edit.op == lab::Edit::Factor) {
                            const auto& child = std::get<Genome>(g.material[s]);
                            check("branch", child.main.at(1).k, expected.at("factored_branch_target"));
                            auto extracted = candidate(l, g.material[s], {0, gen, s});
                            auto fresh = replay(extracted);
                            check("replay.correct", fresh.at("score").at("correct"), score.correct);
                            check("replay.work", fresh.at("score").at("work"), score.work);
                            if (!out.empty()) {
                                require(std::filesystem::create_directories(out),
                                        "conform extraction needs a fresh directory");
                                save_json(out / "child.json", extracted);
                                save_json(out / "parent.json",
                                          candidate(l, f.slots.at(r.parent), {0, 0, r.parent}));
                                save_json(out / "replay.json", fresh);
                                Json experiment = {{"fixture", "platform-v1/generation"},
                                                   {"parents", expected.at("parents")},
                                                   {"draws", expected.at("draws")},
                                                   {"vectors_sha256", digest(v.dump())},
                                                   {"profile", "vm32-v1"},
                                                   {"task", "recall-v1"},
                                                   {"evolution", "lab-v1"}};
                                save_json(out / "inspection.json",
                                          {{"schema", "algo-evolve.scripted-control/1"},
                                           {"run_id", new_run_id()},
                                           {"child_sha256", extracted.at("sha256")},
                                           {"parent_sha256", material_hash(f.slots.at(r.parent))},
                                           {"logical_sha256", digest(experiment.dump())},
                                           {"experiment", experiment},
                                           {"parent_id", {0, 0, r.parent}},
                                           {"op", edit_name(r.edit.op)},
                                           {"outcome", result_name(r.result)},
                                           {"scripted", true}});
                            }
                        }
                    } else {
                        const auto& x = expected.at("seed1_children").at(s);
                        check("slot", s, x.at("slot"));
                        check("parent", r.parent, x.at("parent"));
                        check("tournament", s ? Json({r.pair[0], r.pair[1]}) : Json::array(),
                              x.at("tournament"));
                        check("op", edit_name(r.edit.op), x.at("op"));
                        Json args = Json::array();
                        if (r.edit.op == lab::Edit::Insert || r.edit.op == lab::Edit::Replace) {
                            args = {r.edit.pos, assembly(r.edit.row)};
                        }
                        check("args", args, x.at("args"));
                        check("correct", score.correct, x.at("correct"));
                        check("completed", score.completed, x.at("completed"));
                        check("work", score.work, x.at("work"));
                        check("bytes", score.bytes, x.at("bytes"));
                        check("sha256", material_hash(g.material[s]), x.at("sha256"));
                    }
                }
            },
            [](const Json&) {});
        std::cout << "PASS generation."
                  << (scripted ? "draws and factored child replay" : "seed1_children") << '\n';
    }
    operator_edges(physical);
    auto ring = read_ring(v.at("rings").at("recall"), 5, recall_wiring);
    f.slots = {ring, ring};
    l.population = 2;
    l.vm = false;
    l.words = 0;
    l.site_capacity = 5;
    const auto& x = expected.at("ring_edit");
    script.assign(2, {});
    auto& edit = script[1].edit;
    edit.op = lab::Edit::Table;
    edit.pos = natural(x.at("site"), 4);
    edit.bit = natural(x.at("bit"), 7);
    generations(
        l, f, physical, script,
        [&](Word, Word gen, const Generation& g) {
            if (!gen) {
                return;
            }
            equal("ring_edit.new_table", std::get<Ring>(g.material[1]).tables.at(edit.pos),
                  x.at("new_table"));
            equal("ring_edit.correct", g.scores[1].correct, x.at("correct"));
            equal("ring_edit.total", g.scores[1].completed, x.at("total"));
        },
        [](const Json&) {});
    std::cout << "PASS generation.ring_edit\n";
}
} // namespace ae
