#include "laboratory.hpp"
#include <algorithm>

namespace ae {
using lab::Edit;
using lab::Result;

Lab laboratory(const Json& run, const FounderSet& f) {
    const auto& l = run.at("logical");
    require(l.at("task") == "recall-v1", "lab-v1 run requires recall-v1");
    return {l.at("population"),
            l.at("evaluated_generations"),
            l.value("private_words", 0u),
            l.value("max_ring_length", 0u),
            l.at("profile") == "vm32-v1",
            l.value("selection", std::string("tournament")) == "neutral",
            std::stoull(l.at("master_seed").get<std::string>(), nullptr, 16),
            run.at("physical").at("slice_work"),
            {l.at("frame_work"), l.at("lifetime_work")},
            f.pricing,
            l.at("replicate_ids")};
}

lab::Price Lab::price() const {
    Count episode = limits.frame > limits.lifetime / 4 ? limits.lifetime : limits.frame * 4;
    lab::Price p{{}, {}, product(episode, 8), int(pricing.mode)};
    std::copy_n(pricing.scale.data(), 3, p.scale);
    std::copy_n(pricing.preferred.data(), 3, p.preferred);
    return p;
}

gpu::Program pack(const Genome& g, const Pricing& price) {
    gpu::Program p{};
    p.main_length = g.main.size();
    std::copy(g.main.begin(), g.main.end(), p.main);
    p.carry = carry_charge(g, price);
    for (auto& [id, d] : g.definitions) {
        p.lengths[id] = d.rows.size();
        std::copy(d.rows.begin(), d.rows.end(), p.defs[id]);
        if (price.mode == PriceMode::Invoke) {
            p.invocation[id] = price.price(d);
        }
    }
    return p;
}

Genome unpack(const gpu::Program& p) {
    Genome g;
    g.main.assign(p.main, p.main + p.main_length);
    for (int i = 0; i < 8; ++i) {
        if (p.lengths[i]) {
            g.definitions[i].rows.assign(p.defs[i], p.defs[i] + p.lengths[i]);
        }
    }
    validate_graph(g);
    return g;
}

Material founder(const Lab& l, const FounderSet& f, Word rep, Word slot) {
    if (!f.slots.empty()) {
        return f.slots.at(slot);
    }
    lab::Stream rng{l.seed, rep, 0, slot, 1};
    if (l.vm) {
        auto p = pack(f.library, l.pricing);
        Byte occupied[8];
        int count = lab::ids(p, occupied);
        p.main_length = 8;
        for (int i = 0; i < 8; ++i) {
            p.main[i] = lab::generate_row(rng, true, 8, occupied, count);
        }
        lab::Scratch scratch{};
        require(lab::validate(p, scratch, l.price()) == Result::Applied,
                "generated founder price overflow");
        require(!rng.exhausted, "founder draw range exhausted");
        return unpack(p);
    }
    Ring r;
    for (int i = 0; i < 5; ++i) {
        r.tables.push_back(rng.uniform(256));
        r.initial.push_back(rng.uniform(2));
    }
    for (auto& [site, value] : f.pattern) {
        r.tables.at(site) = value.first;
        r.initial.at(site) = value.second;
    }
    require(!rng.exhausted, "founder draw range exhausted");
    return r;
}

lab::Score evaluate(const Lab& l, const Material& material, Json* episodes) {
    lab::Score score{};
    score.bytes = std::visit([](const auto& x) { return encode(x).size(); }, material);
    for (Word e = 0; e < 8; ++e) {
        RecallCase task{e >> 2, (e >> 1) & 1, e & 1};
        auto play = [&](auto& engine, auto frame) {
            for (unsigned i = 0; i < 4; ++i) {
                engine.begin(task.ports(i));
                while (engine.advance(l.slice) == Status::Yield) {
                }
                if (frame().status != Status::Complete) {
                    break;
                }
            }
            const Frame& f = frame();
            bool correct = task.score(3, f).value();
            score.correct += correct;
            score.completed += f.status == Status::Complete;
            score.work = sum(score.work, f.work);
            score.faults += f.status == Status::Fault;
            if (episodes) {
                episodes->push_back({{"case", {task.a, task.b, task.q}},
                                     {"correct", correct},
                                     {"status", label(f.status)},
                                     {"output", f.delivered ? Json(*f.delivered) : Json(nullptr)},
                                     {"work", f.work}});
            }
        };
        if (l.vm) {
            Vm vm(std::get<Genome>(material), l.words, l.limits, l.pricing);
            play(vm, [&]() -> const Frame& { return vm.state().frame; });
            score.invocation = sum(score.invocation, vm.state().invoke_price);
            score.carry = vm.carry_price();
        } else {
            RingEngine ring(std::get<Ring>(material), recall_wiring, l.limits);
            play(ring, [&]() -> const Frame& { return ring.frame(); });
        }
    }
    return score;
}

namespace {
Material vary(const Lab& l, const Material& parent, lab::Receipt& r, lab::Stream& rng,
              const lab::Script* script) {
    if (l.vm) {
        gpu::Program dest;
        lab::Scratch scratch{};
        lab::breed_vm(dest, pack(std::get<Genome>(parent), l.pricing), r, rng, script, scratch,
                      l.price());
        return unpack(dest);
    }
    const Ring& ring = std::get<Ring>(parent);
    Byte src[10], dst[10];
    std::copy_n(ring.tables.data(), 5, src);
    std::copy_n(ring.initial.data(), 5, src + 5);
    lab::breed_ring(dst, src, 5, 5, r, rng, script);
    return Ring{{dst, dst + 5}, {dst + 5, dst + 10}};
}
} // namespace

void generations(const Lab& l, const FounderSet& founders, const Json& physical,
                 const std::vector<lab::Script>& script, const Observe& observe, const Plans& plan) {
    require(script.empty() || script.size() == l.population, "script size differs from population");
#ifdef AE_CUDA
    if (physical.at("backend") == "cuda") {
        cuda_generations(l, founders, physical, script, observe, plan);
        return;
    }
#endif
    for (Word rep : l.replicates) {
        Generation current;
        for (Word s = 0; s < l.population; ++s) {
            current.material.push_back(founder(l, founders, rep, s));
        }
        for (Word gen = 0; gen < l.generations; ++gen) {
            for (const auto& m : current.material) {
                current.scores.push_back(evaluate(l, m));
            }
            observe(rep, gen, current);
            if (gen + 1 == l.generations) {
                break;
            }
            Generation next;
            for (Word s = 0; s < l.population; ++s) {
                lab::Stream pick{l.seed, rep, gen, s, l.neutral ? 5u : 3u}, edit{l.seed, rep, gen, s, 4};
                const auto* decoded = script.empty() ? nullptr : &script[s];
                auto r = lab::select(current.scores.data(), l.population, pick, decoded, l.neutral);
                next.material.push_back(vary(l, current.material[r.parent], r, edit, decoded));
                require(!pick.exhausted && !edit.exhausted, "breeding draw range exhausted");
                require(r.result != Result::Overflow, "offspring price overflow");
                next.receipts.push_back(r);
            }
            current = std::move(next);
        }
    }
}

std::string material_hash(const Material& m) {
    return std::visit([](const auto& x) { return sha256(encode(x)); }, m);
}

const char* edit_name(Edit op) {
    constexpr const char* names[] = {"COPY",   "REPLACE",  "INSERT", "DELETE",     "FACTOR",
                                     "INLINE", "DROP_DEF", "ELITE",  "FLIP_TABLE", "FLIP_SIGNAL"};
    return names[unsigned(op)];
}

const char* result_name(Result r) {
    constexpr const char* names[] = {
        "APPLIED",           "COPY",           "ELITE",           "NOT_CALL",         "BODY_LENGTH",
        "DEFINITION_OPCODE", "REGISTER_COUNT", "BRANCH_INTERIOR", "MISSING_PAIR",     "DEFINITION_COUNT",
        "EMPTY_LIBRARY",     "REFERENCED",     "CALL_CYCLE",      "DEFINITION_LIMIT", "PRICE_OVERFLOW",
        "DRAW_LIMIT"};
    return names[unsigned(r)];
}
} // namespace ae
