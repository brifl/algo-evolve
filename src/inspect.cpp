#include "checkpoint.hpp"
#include "laboratory.hpp"
#include <charconv>
#include <iomanip>
#include <sstream>

namespace ae {
namespace {
Word index(std::string_view s) {
    Word n{};
    auto [end, error] = std::from_chars(s.data(), s.data() + s.size(), n);
    require(error == std::errc{} && end == s.data() + s.size(), "invalid logical index");
    return n;
}
Json selection(const Options& opts) {
    if (!opts.contains("--select"))
        return nullptr;
    std::istringstream in(opts.at("--select"));
    Json id = Json::array();
    for (std::string field; std::getline(in, field, ',');)
        id.push_back(index(field));
    require(id.size() == 3, "--select expects replicate,generation,slot");
    return id;
}
void attach(Json& selected, const Json& c) {
    auto replayed = replay(c);
    require(selected.at("id") == c.at("id") && selected.at("sha256") == c.at("sha256") &&
                selected.at("score") == replayed.at("score"),
            "inspection replay differs from committed record");
    selected["candidate"] = c;
    selected["episodes"] = std::move(replayed.at("episodes"));
}
} // namespace
Json inspect(const fs::path& dir, const Options& opts) {
    auto id = selection(opts);
    Json out = {{"schema", "algo-evolve.inspection/1"},
                {"run", dir.generic_string()},
                {"generations", Json::array()},
                {"selected", nullptr}};
    if (fs::exists(dir / "inspection.json")) {
        auto source = read_json(dir / "inspection.json");
        require(source.at("schema") == "algo-evolve.scripted-control/1" &&
                    digest(source.at("experiment").dump()) ==
                        source.at("logical_sha256").get<std::string>(),
                "scripted control identity mismatch");
        auto c = read_json(dir / "child.json");
        require(id.is_null() || id == c.at("id"), "scripted export contains only the selected child");
        auto replayed = replay(c);
        auto parent = read_json(dir / "parent.json");
        require(c.at("sha256") == source.at("child_sha256") &&
                    parent.at("sha256") == source.at("parent_sha256") &&
                    parent.at("id") == source.at("parent_id"),
                "scripted parent mismatch");
        out["logical_sha256"] = source.at("logical_sha256");
        out["run_id"] = source.at("run_id");
        out["source"] = source.at("experiment");
        out["selected"] = {{"id", c.at("id")},
                           {"sha256", c.at("sha256")},
                           {"parent_id", parent.at("id")},
                           {"parent_sha256", parent.at("sha256")},
                           {"op", source.at("op")},
                           {"result", source.at("outcome")},
                           {"candidate", c},
                           {"score", replayed.at("score")},
                           {"episodes", replayed.at("episodes")}};
        return out;
    }
    if (!fs::exists(dir / "resolved.json") && fs::exists(dir / "child.json")) {
        auto c = read_json(dir / "child.json");
        require(id.is_null() || id == c.at("id"), "individual missing from older extraction");
        auto r = replay(c);
        out["selected"] = {
            {"id", c.at("id")},
            {"sha256", c.at("sha256")},
            {"candidate", c},
            {"episodes", r.at("episodes")},
            {"score", r.at("score")},
            {"missing", "run identity, parent receipt and operator provenance unrecorded"}};
        out["run_id"] = nullptr;
        out["logical_sha256"] = nullptr;
        out["source"] = "unrecorded";
        return out;
    }
    auto run = read_json(dir / "resolved.json");
    FounderSet founders;
    founders.pricing = parse_price(run.at("logical").at("tier_price"));
    auto l = laboratory(run, founders);
    out["logical_sha256"] = run.at("logical_sha256");
    out["run_id"] = run.at("provenance").value("run_id", std::string("unrecorded"));
    out["source"] = "lab-v1";
    for (auto rep : l.replicates) {
        auto base = dir / ("replicate-" + std::to_string(rep));
        for (Word gen = 0; gen < l.generations; ++gen) {
            auto path = base / ("generation-" + std::to_string(gen) + ".json");
            if (!fs::exists(path))
                break;
            auto g = read_json(path);
            auto& best = g.at("best_score");
            Json totals = {{"correct", 0u}, {"work", 0u}, {"bytes", 0u}};
            for (auto& row : g.at("slots"))
                for (auto& [key, n] : totals.items())
                    n = sum(natural(n), natural(row.at("score").at(key)));
            out["generations"].push_back({{"replicate", rep},
                                          {"generation", gen},
                                          {"best", best},
                                          {"best_slot", g.at("best_slot")},
                                          {"population", g.at("slots").size()},
                                          {"totals", totals}});
            if ((id.is_null() && rep == l.replicates.front()) ||
                (!id.is_null() && id.at(0) == rep && id.at(1) == gen)) {
                Word slot = id.is_null() ? g.at("best_slot").get<Word>() : id.at(2).get<Word>();
                out["selected"] = g.at("slots").at(slot);
            }
        }
    }
    auto& selected = out.at("selected");
    if (!selected.is_null()) {
        const auto& key = selected.at("id");
        auto material =
            dir / ("replicate-" + key.at(0).dump()) / ("material-" + key.at(1).dump() + ".json");
        selected["episodes"] = nullptr;
        Json body;
        if (fs::exists(material))
            body = read_json(material).at(natural(key.at(2)));
        else if (selected.contains("founder_material"))
            body = selected.at("founder_material");
        if (!body.is_null()) {
            auto m = l.vm ? Material(assemble(body)) : Material(read_ring(body, 5, recall_wiring));
            attach(selected, candidate(l, m, key));
        } else {
            for (auto name : {"child.json", "parent.json"}) {
                if (!fs::exists(dir / name))
                    continue;
                auto c = read_json(dir / name);
                if (c.at("id") == key) {
                    attach(selected, c);
                    break;
                }
            }
            if (selected.at("episodes").is_null())
                selected["missing"] = "individual material unavailable in this archive";
        }
        auto trace = material.parent_path() / ("episodes-" + key.at(1).dump() + ".json");
        if (fs::exists(trace)) {
            selected["observed_episodes"] = Json::array();
            for (const auto& episode : read_json(trace))
                if (episode.at("slot") == key.at(2))
                    selected["observed_episodes"].push_back(episode);
        }
    }
    if (fs::exists(dir / "checkpoints/latest") && (selected.is_null() || opts.contains("--episode"))) {
        RunStore store(dir, false);
        store.host_limit = natural(run.at("physical").at("host_ceiling_bytes"));
        Json manifest;
        auto f = store.restore(dir / "checkpoints/latest", manifest);
        if (f.contains("lanes")) {
            if (id.is_null())
                id = {l.replicates.front(), 0, 0};
            require(id.at(0) == l.replicates.front() && id.at(1) == 0,
                    "individual outside active frontier");
            Word e = opts.contains("--episode") ? index(opts.at("--episode")) : 0;
            out["active_lane"] = f.at("lanes").at(natural(id.at(2))).at(e);
            out["source_checkpoint"] = store.source;
        }
    }
    require(id.is_null() || !selected.is_null() || out.contains("active_lane"),
            "individual not recorded");
    return out;
}

std::string render_inspection(const Json& out) {
    std::ostringstream text;
    text << "Run " << out.at("run").get<std::string>() << "\n";
    const auto& gens = out.at("generations");
    if (!gens.empty()) {
        text << "rep  gen   best /8     work  bytes     population mean (correct /8, work, bytes)\n";
        for (auto& g : gens) {
            auto& best = g.at("best");
            auto& totals = g.at("totals");
            double n = g.at("population").get<double>();
            text << std::setw(3) << g.at("replicate").dump() << std::setw(5)
                 << g.at("generation").dump() << "   " << std::string(natural(best.at("correct")), '#')
                 << std::string(8 - natural(best.at("correct")), '.') << std::setw(7)
                 << best.at("work").dump() << std::setw(7) << best.at("bytes").dump() << std::fixed
                 << std::setprecision(2);
            for (auto key : {"correct", "work", "bytes"})
                text << std::setw(9) << totals.at(key).get<double>() / n;
            text << "\n";
        }
    }
    if (out.contains("active_lane"))
        text << "Committed lane " << out.at("active_lane").dump() << "\n";
    auto& s = out.at("selected");
    if (s.is_null())
        return text.str();
    text << "Individual " << s.at("id").dump() << "  " << s.at("sha256").get<std::string>() << "\n";
    if (s.contains("parent_id"))
        text << "Parent " << s.at("parent_id").dump() << "  " << s.at("op").get<std::string>() << " "
             << s.at("result").get<std::string>() << "\n";
    if (out.at("source").is_object())
        text << "Source  supplied scripted laboratory edit\n";
    auto& score = s.at("score");
    text << "Score " << score.at("correct") << "/8   work " << score.at("work") << "   bytes "
         << score.at("bytes") << "\n";
    if (s.contains("missing") && !s.at("episodes").is_null())
        text << s.at("missing").get<std::string>() << "\n";
    if (s.at("episodes").is_null())
        text << s.at("missing").get<std::string>() << "\n";
    else {
        text << "Outputs (a,b,q order) ";
        for (auto& e : s.at("episodes"))
            text << " " << e.at("output").dump();
        text << "\n";
    }
    return text.str();
}
} // namespace ae
