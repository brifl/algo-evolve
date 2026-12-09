#include "manifest.hpp"
#include "genome.hpp"

#include <algorithm>
#include <set>

namespace ae {
namespace {
using Path = std::filesystem::path;

void fields(const Json& obj, std::initializer_list<std::string_view> allowed) {
    require(obj.is_object(), "expected JSON object");
    for (const auto& [key, value] : obj.items()) {
        require(std::ranges::find(allowed, key) != allowed.end(), "unknown manifest field " + key);
    }
}

void defaults(Json& obj, const Json& values) {
    for (const auto& [key, value] : values.items()) {
        if (!obj.contains(key)) {
            obj[key] = value;
        }
    }
}

Count number(const Json& obj, const char* key, Count minimum = 1, Count maximum = max_count) {
    const auto n = natural(obj.at(key), maximum);
    require(n >= minimum, std::string(key) + " below minimum");
    return n;
}

void ids(const Json& list, Count max_id) {
    require(list.is_array(), "expected ID array");
    std::set<Count> seen;
    for (const auto& id : list) {
        require(seen.insert(natural(id, max_id)).second, "duplicate logical ID");
    }
}

bool ascii_id(const std::string& s) {
    return !s.empty() && std::ranges::all_of(s, [](unsigned char c) { return c >= 32 && c <= 126; });
}

void normalize_seed(Json& seed) {
    auto s = seed.get<std::string>();
    require(s.size() == 16, "master_seed requires 16 hex digits");
    for (auto& c : s) {
        if (c >= 'A' && c <= 'F') {
            c += 'a' - 'A';
        }
        require((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'), "invalid master_seed digit");
    }
    seed = s;
}

Pricing resolve_price(Json& spec) {
    fields(spec, {"mode", "a", "k"});
    Pricing pricing;
    auto mode = spec.at("mode").get<std::string>();
    if (mode == "off") {
        require(spec.size() == 1, "off pricing takes no tier parameters");
        return pricing;
    }
    require(mode == "carry" || mode == "invoke", "unknown tier price mode");
    pricing.mode = mode == "carry" ? PriceMode::Carry : PriceMode::Invoke;
    const auto& a = spec.at("a");
    const auto& k = spec.at("k");
    require(a.is_array() && k.is_array() && a.size() == k.size() && a.size() <= 3,
            "expected paired tier arrays a and k for tiers 1 through 3");
    for (std::size_t t = 0; t < a.size(); ++t) {
        pricing.scale[t] = natural(a.at(t));
        pricing.preferred[t] = natural(k.at(t));
    }
    spec["a"] = pricing.scale;
    spec["k"] = pricing.preferred;
    return pricing;
}

void resolve_physical(Json& p, const std::string& backend) {
    fields(p, {"backend", "slice_work", "batch_cap", "vram_ceiling_bytes", "external_headroom_bytes",
               "host_ceiling_bytes", "pinned_staging_bytes", "disk_quota_bytes"});
    constexpr Count gib = Count{1} << 30;
    defaults(p, {{"backend", "reference"},
                 {"slice_work", 64},
                 {"batch_cap", 1},
                 {"vram_ceiling_bytes", 20 * gib},
                 {"external_headroom_bytes", gib},
                 {"host_ceiling_bytes", 8 * gib},
                 {"pinned_staging_bytes", gib / 4},
                 {"disk_quota_bytes", 128 * gib}});
    if (!backend.empty()) {
        p["backend"] = backend;
    }
#ifdef AE_CUDA
    require(p.at("backend") == "reference" || p.at("backend") == "cuda", "unknown backend");
#else
    require(p.at("backend") == "reference", "this build supports backend reference");
#endif
    number(p, "slice_work");
    number(p, "batch_cap", 1, UINT32_MAX);
    number(p, "vram_ceiling_bytes");
    number(p, "external_headroom_bytes", 0);
    number(p, "pinned_staging_bytes", 0, number(p, "host_ceiling_bytes"));
    number(p, "disk_quota_bytes");
}

void resolve_observation(Json& o, const std::string& output) {
    fields(o, {"output_dir", "progress_every_generations", "checkpoint_every_generations", "keep_last",
               "trace_episode_ids"});
    defaults(o, {{"output_dir", "runs/reference"},
                 {"progress_every_generations", 1},
                 {"checkpoint_every_generations", 1},
                 {"keep_last", 2},
                 {"trace_episode_ids", Json::array()}});
    if (!output.empty()) {
        o["output_dir"] = output;
    }
    require(!o.at("output_dir").get<std::string>().empty(), "empty output directory");
    number(o, "progress_every_generations", 0);
    number(o, "keep_last", number(o, "checkpoint_every_generations", 0) ? 1 : 0);
    ids(o.at("trace_episode_ids"), UINT32_MAX);
}
} // namespace

Pricing parse_price(Json spec) {
    return resolve_price(spec);
}

Json resolve_manifest(const Path& path, const std::string& backend_override,
                      const std::string& output_override, FounderSet* material) {
    Json run = read_json(path);
    fields(run, {"schema", "logical", "physical", "observation", "logical_sha256", "provenance"});
    require(run.at("schema") == "algo-evolve.run/1", "unknown manifest schema");
    bool resolved = run.contains("logical_sha256");
    require(resolved == run.contains("provenance"), "incomplete resolved manifest");
    defaults(run, {{"physical", Json::object()}, {"observation", Json::object()}});
    auto& p = run.at("physical");
    resolve_physical(p, backend_override);
    resolve_observation(run.at("observation"), output_override);
    auto& l = run.at("logical");
    fields(l, {"profile", "task", "evolution", "master_seed", "replicate_ids", "population",
               "evaluated_generations", "episodes", "founders", "private_words", "max_ring_length",
               "frame_work", "lifetime_work", "tier_price", "selection"});
    const bool vm = l.at("profile") == "vm32-v1";
    const bool recall = l.at("task") == "recall-v1";
    require(vm || l.at("profile") == "ring-lut-v1", "unknown profile");
    require(recall || (vm && l.at("task") == "hidden-boundary-v1"), "unsupported task/profile");
    require(l.at("evolution") == "lab-v1", "unknown evolution rules");
    defaults(l, {{"population", 256},
                 {"evaluated_generations", 1},
                 {"frame_work", 256},
                 {"lifetime_work", recall ? 4096 : 65536},
                 {"tier_price", {{"mode", "off"}}}});
    require(!l.contains("selection") || l.at("selection") == "neutral" ||
                l.at("selection") == "tournament",
            "unknown selection");
    normalize_seed(l.at("master_seed"));
    ids(l.at("replicate_ids"), UINT32_MAX);
    require(!l.at("replicate_ids").empty(), "no replicate IDs");
    auto population = number(l, "population", 1, UINT32_MAX);
    auto generations = number(l, "evaluated_generations", 1, UINT32_MAX);
    if (recall) {
        defaults(l, {{"episodes", 8}});
    }
    auto episodes = number(l, "episodes", 1, UINT32_MAX);
    require(!recall || episodes == 8, "recall-v1 requires all eight episodes");
    auto frame_work = number(l, "frame_work");
    auto lifetime = number(l, "lifetime_work");
    // Four recall frames, or 32 prediction/feedback pairs followed by 32 queries.
    Count frames = recall ? 4 : 96;
    if (!vm) {
        frame_work = frame_work < 5 ? 0 : 5;
    }
    Count episode_work = frame_work > lifetime / frames ? lifetime : frame_work * frames;
    auto evaluation_work = product(episode_work, episodes);
    auto carriers = product(population, product(generations, l.at("replicate_ids").size()));
    product(carriers, episodes);
    product(carriers, evaluation_work);
    auto price = resolve_price(l.at("tier_price"));
    if (material) {
        material->pricing = price;
        material->slots.clear();
        material->library = {};
        material->pattern.clear();
    }
    Word ring_limit = 0;
    if (vm) {
        require(!l.contains("max_ring_length"), "max_ring_length requires a ring");
        defaults(l, {{"private_words", 16}});
        number(l, "private_words", 1, 65535);
    } else {
        require(!l.contains("private_words") && price.mode == PriceMode::Off, "VM-only setting on ring");
        defaults(l, {{"max_ring_length", 5}});
        ring_limit = Word(number(l, "max_ring_length", 5, UINT32_MAX));
        require(number(p, "slice_work") >= 5, "automatic slice cannot admit a recall tick");
        // Reference payload: inherited table and bit, two signal banks and the port selector.
        auto ring_bytes = product(ring_limit, 5);
        require(ring_bytes <= number(p, "host_ceiling_bytes"), "ring exceeds reference host ceiling");
    }

    const auto& source = l.at("founders");
    std::string catalog_path;
    if (source.is_object() && source.contains("generator")) {
        fields(source, {"generator", vm ? "definitions" : "pattern"});
        require(source.at("generator") == "lab-v1", "unknown founder generator");
        if (vm && source.contains("definitions")) {
            auto seed = assemble({{"main", {{"END"}}}, {"definitions", source.at("definitions")}});
            sum(encode(seed).size() + 7 * sizeof(Row), carry_charge(seed, price));
            sum(evaluation_work, invocation_bound(seed, price, evaluation_work));
            if (material) {
                material->library = std::move(seed);
            }
        } else if (!vm && source.contains("pattern")) {
            std::set<Word> used;
            require(source.at("pattern").is_array(), "expected sites");
            for (auto& site : source.at("pattern")) {
                fields(site, {"site", "table", "initial"});
                Word index = natural(site.at("site"), 4);
                require(used.insert(index).second, "duplicate pattern site");
                Byte table = natural(site.at("table"), 255), initial = natural(site.at("initial"), 1);
                if (material) {
                    material->pattern[index] = {table, initial};
                }
            }
        }
    } else {
        Json names = Json::array();
        if (resolved) {
            catalog_path = run.at("provenance").at("founder_catalog").get<std::string>();
            require(source.is_array(), "expected resolved founder list");
            for (const auto& entry : source) {
                names.push_back(entry.at("name"));
            }
        } else {
            fields(source, {"catalog", "names"});
            catalog_path = source.at("catalog").get<std::string>();
            names = source.at("names");
        }
        auto catalog = read_json(path.parent_path() / catalog_path);
        const auto& materials = catalog.at(vm ? "genomes" : "rings");
        require(names.is_array() && names.size() == population,
                "one explicit founder required per slot");
        Json founders = Json::array();
        for (const auto& name : names) {
            auto id = name.get<std::string>();
            require(ascii_id(id), "founder name must be ASCII");
            const auto& entry = materials.at(id);
            Bytes bytes;
            if (vm) {
                auto genome = assemble(entry);
                bytes = encode(genome);
                sum(bytes.size(), carry_charge(genome, price));
                sum(evaluation_work, invocation_bound(genome, price, evaluation_work));
                if (material) {
                    material->slots.emplace_back(std::move(genome));
                }
            } else {
                auto ring = read_ring(entry, ring_limit, recall_wiring);
                require(ring.tables.size() == 5, "recall-v1 requires five sites");
                bytes = encode(ring);
                if (material) {
                    material->slots.emplace_back(std::move(ring));
                }
            }
            founders.push_back({{"name", id}, {"sha256", sha256(bytes)}});
        }
        if (resolved) {
            require(source == founders, "resolved founder material changed");
        }
        l["founders"] = std::move(founders);
    }
    std::string identity = Json{{"schema", "algo-evolve.logical/1"}, {"logical", l}}.dump();
    auto digest = sha256({reinterpret_cast<const Byte*>(identity.data()), identity.size()});
    if (resolved) {
        require(run.at("logical_sha256") == digest, "logical manifest hash mismatch");
    }
    run["logical_sha256"] = digest;
    run["provenance"] = {{"founder_catalog", catalog_path},
                         {"build_revision", AE_BUILD_REVISION},
                         {"platform", AE_BUILD_PLATFORM}};
    return run;
}
} // namespace ae
