#include "admission.hpp"
#include "engine.hpp"
#ifdef AE_CUDA
#include "cuda/checked.hpp"
#endif

#include "laboratory.hpp"
#include <algorithm>
#include <bit>
#include <iostream>
#include <set>

namespace ae {
namespace {
constexpr unsigned slices[] = {1, 2, 3, 4, 7, 64};

// Inputs select the material, ports and scheduling offers. Expectations are read
// only at observation boundaries, never passed to either engine.
void check(const std::string& id, std::string_view field, const Json& actual, const Json& expected) {
    if (actual == expected) {
        return;
    }
    if (actual.is_array() && expected.is_array()) {
        for (std::size_t i = 0; i < std::min(actual.size(), expected.size()); ++i) {
            check(id, std::string(field) + "[" + std::to_string(i) + "]", actual.at(i), expected.at(i));
        }
        check(id, std::string(field) + ".length", actual.size(), expected.size());
    }
    throw std::runtime_error(id + " " + std::string(field) + ": expected " + expected.dump() +
                             ", actual " + actual.dump());
}

Json output(const Frame& frame) {
    if (frame.delivered) {
        return *frame.delivered;
    }
    return nullptr;
}

template <class Vm> void finish(Vm& vm, Count slice) {
    require(slice > 0, "automatic VM slice must be positive");
    while (vm.advance(slice) == Status::Yield) {
    }
}

void complete(const std::string& id, const Frame& frame) {
    check(id, "status", label(frame.status), "COMPLETE");
    check(id, "cleared ports", frame.ports, Ports{});
    check(id, "staged response valid", frame.staged.has_value(), false);
}

Json positions(const VmState& state) {
    Json rows = Json::array();
    for (const auto& call : state.stack) {
        rows.push_back({call.id, call.next});
    }
    return rows;
}

void canonical(const Json& vectors, const Genome& witness) {
    auto bytes = encode(witness);
    // The unchanged elite is the checked-in canonical recall byte/hash vector.
    const auto& elite = vectors.at("generation").at("seed1_children").at(0);
    check("genomes.recall", "bytes", bytes.size(), elite.at("bytes"));
    check("genomes.recall", "sha256", sha256(bytes), elite.at("sha256"));
    std::cout << "PASS genomes.recall canonical bytes=" << bytes.size() << " sha256=" << sha256(bytes)
              << '\n';
}

template <class Vm>
Vm vm_prefix(const Genome& genome, const RecallCase& task, unsigned slice, const Json& before) {
    Vm vm(genome);
    const auto& s = vm.state();
    for (unsigned f = 0; f < task.scoring_frame; ++f) {
        vm.begin(task.ports(f));
        finish(vm, slice);
        complete("recall.vm.prefix", s.frame);
        check("recall.vm.prefix", "scored", task.score(f, s.frame).has_value(), false);
        check("recall.vm.prefix", "output", output(s.frame), nullptr);
        if (task.a == 1 && task.b == 0) {
            check("recall.fork_10", "memory frame " + std::to_string(f), {s.memory[0], s.memory[1]},
                  {1, 0});
            check("recall.fork_10", "VM prefix work", s.frame.work, 13 * (f + 1));
        }
    }
    if (task.a == 1 && task.b == 0) {
        check("recall.fork_10.before_query", "vm_memory_0_1", {s.memory[0], s.memory[1]},
              before.at("vm_memory_0_1"));
        check("recall.fork_10.before_query", "vm_work", s.frame.work, before.at("vm_work"));
    }
    return vm;
}

template <class RingEngine>
RingEngine ring_prefix(const Ring& ring, const RecallCase& task, const Json& before) {
    RingEngine engine(ring, recall_wiring);
    for (unsigned f = 0; f < task.scoring_frame; ++f) {
        engine.begin(task.ports(f));
        engine.advance(64);
        complete("recall.ring.prefix", engine.frame());
        check("recall.ring.prefix", "scored", task.score(f, engine.frame()).has_value(), false);
        if (task.a == 1 && task.b == 0) {
            check("recall.fork_10", "ring frame " + std::to_string(f), engine.state(),
                  f == 0 ? Json({0, 1, 0, 0, 0}) : Json({0, 1, 1, 0, 0}));
            check("recall.fork_10", "ring prefix work", engine.frame().work, 5 * (f + 1));
        }
    }
    if (task.a == 1 && task.b == 0) {
        check("recall.fork_10.before_query", "ring_state", engine.state(), before.at("ring_state"));
        check("recall.fork_10.before_query", "ring_work", engine.frame().work, before.at("ring_work"));
    }
    return engine;
}

std::string case_id(const RecallCase& task) {
    return "recall" + Json({task.a, task.b, task.q}).dump();
}

void check_schedule(const RecallCase& task, const Json& frames) {
    for (unsigned f = 0; f < 4; ++f) {
        Json ports = frames.at(f);
        for (auto& port : ports) {
            if (port == "a") {
                port = task.a;
            } else if (port == "b") {
                port = task.b;
            } else if (port == "q") {
                port = task.q;
            }
        }
        check(case_id(task), "ports frame " + std::to_string(f), task.ports(f), ports);
    }
}

template <class Vm, class RingEngine>
void recall(const Json& v, const Genome& genome, const Ring& ring) {
    const auto& rows = v.at("cases");
    check("recall", "columns", v.at("columns"), {"a", "b", "q", "answer", "vm_work", "ring_work"});
    check("recall", "ports", v.at("ports"), {"A", "B", "Q", "E"});
    check("recall", "scoring_frame", RecallCase::scoring_frame, v.at("scoring_frame"));
    check("recall", "frame count", v.at("frames").size(), 4);
    check("recall", "case count", rows.size(), 8);
    const auto& fork = v.at("fork_10");
    std::set<Count> vm_charges, ring_charges;
    // Index only the inputs so that both queries use copies of the same prefix.
    std::map<std::array<Word, 3>, const Json*> cases;
    for (const auto& row : rows) {
        check("recall", "case width", row.size(), 6);
        std::array key{Word(natural(row.at(0), 1)), Word(natural(row.at(1), 1)),
                       Word(natural(row.at(2), 1))};
        require(cases.emplace(key, &row).second, "duplicate recall case");
    }
    for (Word a : {0u, 1u}) {
        for (Word b : {0u, 1u}) {
            auto prefix_ring = ring_prefix<RingEngine>(ring, {a, b, 0}, fork.at("before_query"));
            for (Word q : {0u, 1u}) {
                RecallCase task{a, b, q};
                const auto& row = *cases.at({a, b, q});
                auto id = case_id(task);
                check_schedule(task, v.at("frames"));
                auto query = prefix_ring;
                query.begin(task.ports(3));
                query.advance(64);
                complete(id, query.frame());
                check(id, "ring_output", output(query.frame()), row.at(3));
                check(id, "ring recall score", task.score(3, query.frame()).value(), true);
                check(id, "ring_work", query.frame().work, row.at(5));
                ring_charges.insert(query.frame().work);
                if (a == 1 && b == 0) {
                    const auto& after = fork.at(q ? "after_q1" : "after_q0");
                    check(id, "ring_state", query.state(), after.at("ring_state"));
                    check(id, "fork output", output(query.frame()), after.at("output"));
                }
            }
            std::array<std::optional<VmState>, 2> single_step;
            for (auto slice : slices) {
                auto prefix = vm_prefix<Vm>(genome, {a, b, 0}, slice, fork.at("before_query"));
                for (Word q : {0u, 1u}) {
                    RecallCase task{a, b, q};
                    const auto& row = *cases.at({a, b, q});
                    auto id = case_id(task) + ".vm slice=" + std::to_string(slice);
                    auto query = prefix;
                    query.begin(task.ports(3));
                    finish(query, slice);
                    const auto& s = query.state();
                    complete(id, s.frame);
                    check(id, "output", output(s.frame), row.at(3));
                    check(id, "VM recall score", task.score(3, s.frame).value(), true);
                    check(id, "vm_work", s.frame.work, row.at(4));
                    vm_charges.insert(s.frame.work);
                    check(id, "touched_bytes", query.touched_bytes(), 8);
                    if (single_step[q]) {
                        check(id, "same final state as slice 1", s == *single_step[q], true);
                    } else {
                        single_step[q] = s;
                    }
                }
            }
        }
    }
    std::cout << "PASS recall.cases and recall.fork_10: 8/8 VM (slices 1,2,3,4,7,64), 8/8 ring"
              << " VM primitives/case=" << Json(vm_charges)
              << " ring updates/case=" << Json(ring_charges) << '\n';
}

template <class Vm>
void call_trace(const std::string& name, const Genome& genome, const Json& expected) {
    std::string id = "calls." + name;
    Vm paused(genome);
    paused.begin({});
    auto first = natural(expected.at("first_slice"));
    check(id, "pause status", label(paused.advance(first)), "YIELD");
    const auto& s = paused.state();
    check(id, "pause work", s.frame.work, first);
    check(id, "root_next", s.root_next, expected.at("root_next"));
    check(id, "active_def_rows", positions(s), expected.at("active_def_rows"));
    check(id, "partial_r3", s.regs[3], expected.at("partial_r3"));
    check(id, "staged", s.frame.staged.has_value(), false);
    auto resumed = paused;
    // The inner ADD returns immediately. If nested, the outer ADD is still pending.
    check(id, "resumed status", label(resumed.advance(1)), "YIELD");
    check(id, "r3 after inner ADD", resumed.state().regs[3], 17);
    check(id, "stack after inner return", positions(resumed.state()),
          name == "nested" ? Json::array({{1, 1}}) : Json::array());
    finish(resumed, 2);
    const auto& end = resumed.state();
    complete(id, end.frame);
    check(id, "full_work", end.frame.work, expected.at("full_work"));
    check(id, "output", output(end.frame), expected.at("output"));
    check(id, "returned stack", positions(end), Json::array());
    for (auto slice : slices) {
        Vm vm(genome);
        vm.begin({});
        finish(vm, slice);
        check(id, "resumed vs fresh, slice " + std::to_string(slice), vm.state() == end, true);
    }
    std::cout << "PASS " << id << " work=" << s.frame.work << " root_next=" << s.root_next
              << " active_defs=" << positions(s).dump() << " r3=" << s.regs[3]
              << " -> output=" << output(end.frame) << " work=" << end.frame.work << '\n';
}

template <class Vm> void fuel(const Genome& genome, const Json& calls) {
    for (bool lifetime : {true, false}) {
        std::string name = lifetime ? "lifetime4" : "frame4";
        const auto& expected = calls.at(name);
        for (auto slice : slices) {
            Vm vm(genome, 16, lifetime ? Limits{256, 4} : Limits{4, 4096});
            vm.begin({});
            finish(vm, slice);
            const auto& s = vm.state();
            check(name, "status", label(s.frame.status), expected.at("status"));
            check(name, "work", s.frame.work, expected.at("work"));
            check(name, "r3", s.regs[3], expected.at("r3"));
            check(name, "output_valid", s.frame.delivered.has_value(), expected.at("output_valid"));
            check(name, "active_def_rows", positions(s), calls.at("nested").at("active_def_rows"));
        }
    }
    std::cout << "PASS calls.lifetime4 and calls.frame4\n";
}

template <class Vm> void vm_edges(const Json& genomes, const Json& edges) {
    for (std::string name : {"bad_address", "wrap", "alias"}) {
        auto genome = assemble(genomes.at(name));
        const auto& e = edges.at(name);
        for (auto slice : slices) {
            Vm vm(genome);
            vm.begin({});
            finish(vm, slice);
            const auto& s = vm.state();
            check(name, "work", s.frame.work, e.at("work"));
            if (name == "bad_address") {
                check(name, "status", label(s.frame.status), e.at("status"));
                check(name, "pc", s.root_next, e.at("pc"));
                check(name, "output", output(s.frame), nullptr);
                check(name, "touched_bytes", vm.touched_bytes(), 0);
            } else {
                complete(name, s.frame);
                check(name, "output", output(s.frame), e.at("output"));
                if (name == "wrap") {
                    check(name, "r2", s.regs[2], e.at("r2"));
                    check(name, "r3", s.regs[3], e.at("r3"));
                }
            }
        }
    }
    std::cout << "PASS edges.bad_address, edges.wrap, edges.alias\n";
}

template <class RingEngine> void ring_edges(const Ring& shift, const Json& edges) {
    RingEngine engine(shift, Wiring{{}, 0});
    engine.begin({});
    for (std::string name : {"ring_short_slice", "ring_one_tick"}) {
        const auto& e = edges.at(name);
        auto status = engine.advance(natural(e.at("offer")));
        check(name, "state", engine.state(), e.at("state"));
        check(name, "work", engine.frame().work, e.at("work"));
        if (name == "ring_short_slice") {
            check(name, "status", label(status), e.at("status"));
            check(name, "minimum", engine.frame().minimum, e.at("minimum"));
        } else {
            complete(name, engine.frame());
        }
    }
    std::cout << "PASS edges.ring_short_slice, edges.ring_one_tick\n";
}

// Prose-contract boundaries that have no independent row in the JSON catalog.
template <class Vm, class RingEngine> void boundaries(const Genome& witness, const Ring& shift) {
    Vm last(witness, 16, {7, 7});
    last.begin({});
    check("exact fuel", "pre-END status", label(last.advance(6)), "YIELD");
    check("exact fuel", "staged", last.state().frame.staged.value(), 17);
    check("exact fuel", "delivered", output(last.state().frame), nullptr);
    last.advance(1);
    complete("exact fuel", last.state().frame);
    check("exact fuel", "lifetime remainder", last.state().frame.lifetime_left, 0);
    check("exact fuel", "frame remainder", last.state().frame.frame_left, 0);

    auto store_fault = assemble(
        {{"main", {{"IMM", 0, 16}, {"OUT", 0}, {"ST", 0, 0}}}, {"definitions", Json::object()}});
    for (auto limits : {Limits{2, 2}, Limits{2, 3}, Limits{3, 3}}) {
        Vm vm(store_fault, 16, limits);
        vm.begin({});
        finish(vm, 1);
        const auto& s = vm.state();
        auto reason = limits.lifetime == 2 ? Status::LifetimeLimit
                      : limits.frame == 2  ? Status::FrameLimit
                                           : Status::Fault;
        check("abnormal frame", "reason", label(s.frame.status), label(reason));
        check("abnormal frame", "offending or pending row", s.root_next, 2);
        check("abnormal frame", "staged", s.frame.staged.has_value(), false);
        check("abnormal frame", "episode score", RecallCase{0, 0, 0}.score(0, s.frame).value(), false);
        check("abnormal frame", "delivered", output(s.frame), nullptr);
        check("abnormal frame", "work", s.frame.work, limits.frame);
        check("abnormal frame", "memory writes", s.memory, std::vector<Word>(16));
        check("abnormal frame", "touched_bytes", vm.touched_bytes(), 0);
    }
    // Taken branch to the sentinel and ordinary fall-through on the last leaf.
    auto jump =
        assemble({{"main", {{"IN", 0, 0}, {"JNZ", 0, 3}, {"OUT", 0}}}, {"definitions", Json::object()}});
    for (Word signal : {0u, 1u}) {
        Vm vm(jump, 16, {3, 3});
        vm.begin({signal, 0, 0, 0});
        finish(vm, 1);
        complete("main exit", vm.state().frame);
        check("main exit", "output", output(vm.state().frame), signal ? Json(nullptr) : Json(0));
        check("main exit", "work", vm.state().frame.work, signal ? 2 : 3);
    }
    // A nested leaf must compose two nonidentity register maps before reading aliased actuals.
    auto aliases =
        assemble({{"main", {{"IMM", 7, 2}, {"IMM", 6, 3}, {"CALL", 1, 6, 7, 7, 7}, {"OUT", 7}}},
                  {"definitions",
                   {{"0", {{"ADD", 3, 0, 1}, {"MUL", 3, 3, 2}}},
                    {"1", {{"CALL", 0, 1, 0, 2, 3}, {"ADD", 3, 3, 0}}}}}});
    Vm vm(aliases);
    vm.begin({});
    finish(vm, 1);
    check("nested aliases", "output", output(vm.state().frame), 28);
    check("nested aliases", "work", vm.state().frame.work, 6);
    for (auto limits : {Limits{4, 4}, Limits{4, 5}, Limits{5, 5}}) {
        RingEngine engine(shift, Wiring{{}, 0}, limits);
        engine.begin({});
        engine.advance(5);
        if (limits.frame == 5) {
            complete("ring exact fuel", engine.frame());
            check("ring exact fuel", "work", engine.frame().work, 5);
        } else {
            check("ring limit", "status", label(engine.frame().status),
                  limits.lifetime < 5 ? "LIFETIME_LIMIT" : "FRAME_LIMIT");
            check("ring limit", "work", engine.frame().work, 0);
            check("ring limit", "state", engine.state(), shift.initial);
        }
    }
    std::cout
        << "PASS contract boundaries: exact fuel, staged-output discard, main exit, nested aliases\n";
}

template <class Vm> void pricing(const Genome& nested, const Json& edges) {
    const auto& curve = edges.at("price");
    Json charges = Json::array();
    for (const auto& size : curve.at("sizes")) {
        charges.push_back(surcharge(unsigned(natural(size, 64)), natural(curve.at("tier_preferred")),
                                    natural(curve.at("scale"))));
    }
    check("edges.price", "surcharges", charges, curve.at("surcharges"));
    const auto& e = edges.at("nested_price");
    Pricing policy;
    for (PriceMode mode : {PriceMode::Carry, PriceMode::Invoke}) {
        policy.mode = mode;
        Json expanded = Json::array(), prices = Json::array();
        for (const auto& [id, def] : nested.definitions) {
            unsigned i = def.tier - 1;
            policy.scale.at(i) = natural(e.at("scale_by_tier").at(i));
            policy.preferred.at(i) = natural(e.at("preferred_by_tier").at(i));
            expanded.push_back(def.expanded);
            prices.push_back(policy.price(def));
        }
        check("edges.nested_price", "expanded_by_tier", expanded, e.at("expanded_by_tier"));
        check("edges.nested_price", "prices_by_tier", prices, e.at("prices_by_tier"));
        Vm vm(nested, 16, {}, policy);
        vm.begin({});
        vm.advance(3);
        check("edges.nested_price", "pending root CALL", vm.state().root_next, 3);
        check("edges.nested_price", "pending stack", positions(vm.state()), Json::array());
        check("edges.nested_price", "before first leaf", vm.state().invoke_price, 0);
        auto invoke = mode == PriceMode::Invoke ? e.at("total_price") : Json(0);
        auto carry = mode == PriceMode::Carry ? e.at("total_price") : Json(0);
        vm.advance(1);
        check("edges.nested_price", "price at first leaf", vm.state().invoke_price, invoke);
        finish(vm, 1);
        check("edges.nested_price", "price on completion", vm.state().invoke_price, invoke);
        check("edges.nested_price", "carry", vm.carry_price(), carry);
        check("edges.nested_price", "work", vm.state().frame.work, e.at("work"));
    }
    std::cout << "PASS edges.price, edges.nested_price (carry and invoke)\n";
}

void invalid_founders(const Json& cases) {
    std::set<std::string> seen;
    for (const auto& material : cases) {
        auto name = material.at("name").get<std::string>();
        require(seen.insert(name).second, "duplicate invalid founder " + name);
        Count work = 0;
        std::string reason = "ADMITTED";
        try {
            auto genome = assemble(material);
            Vm vm(genome);
            vm.begin({});
            finish(vm, 64);
            work = vm.state().frame.work;
        } catch (const std::runtime_error& e) {
            reason = e.what();
        }
        check(name, "error", reason, material.at("error"));
        check(name, "work", work, material.at("work"));
    }
    for (auto name : {"dangling_call", "recursive_definition", "branch_past_end"}) {
        require(seen.contains(name), std::string("missing invalid founder ") + name);
    }
    std::cout << "PASS invalid_founders (" << seen.size() << " admission errors)\n";
}

template <std::size_t N> std::array<Word, N> words(const Json& values) {
    require(values.is_array() && values.size() == N, "wrong word array length");
    std::array<Word, N> out;
    for (std::size_t i = 0; i < N; ++i) {
        out[i] = Word(natural(values.at(i), UINT32_MAX));
    }
    return out;
}

void rng(const Json& v) {
    auto block = philox(words<4>(v.at("counter")), words<2>(v.at("key")));
    Json actual = Json::array();
    for (auto word : block) {
        actual.push_back(hex_word(word));
    }
    check("rng", "output_hex", actual, v.at("output_hex"));
    std::cout << "PASS host rng Philox4x32-10 " << actual.dump() << '\n';
}

template <class Vm> void evaluator_trace(const Json& v) {
    // Ordinary VM execution. This namespace is never searched by the manifest resolver.
    auto genome = assemble(v.at("perceptron"));
    const auto& e = v.at("check");
    Vm vm(genome);
    Json valid = Json::array(), outputs = Json::array(), work = Json::array(), weights = Json::array();
    for (const auto& ports : e.at("ports")) {
        vm.begin(words<4>(ports));
        finish(vm, 64);
        const auto& f = vm.state().frame;
        complete("evaluator_only", f);
        valid.push_back(f.delivered.has_value());
        outputs.push_back(output(f));
        work.push_back(f.work);
    }
    for (unsigned i = 0; i < 3; ++i) {
        weights.push_back(std::bit_cast<std::int32_t>(vm.state().memory[i]));
    }
    check("evaluator_only", "valid", valid, e.at("valid"));
    check("evaluator_only", "outputs", outputs, e.at("outputs"));
    check("evaluator_only", "work", work, e.at("work"));
    check("evaluator_only", "final_signed_weights", weights, e.at("final_signed_weights"));
    std::cout << "PASS evaluator_only.perceptron four-frame trace\n";
}
} // namespace

template <class Vm, class RingEngine> static void execution_vectors(const Json& v) {
    const auto& genomes = v.at("genomes");
    auto witness = assemble(genomes.at("recall"));
    canonical(v, witness);
    auto circuit = read_ring(v.at("rings").at("recall"), 5, recall_wiring);
    recall<Vm, RingEngine>(v.at("recall"), witness, circuit);
    auto nested = assemble(genomes.at("nested"));
    auto multiply_add = assemble(genomes.at("multiply_add"));
    call_trace<Vm>("multiply_add", multiply_add, v.at("calls").at("multiply_add"));
    call_trace<Vm>("nested", nested, v.at("calls").at("nested"));
    fuel<Vm>(nested, v.at("calls"));
    vm_edges<Vm>(genomes, v.at("edges"));
    auto shift = read_ring(v.at("rings").at("shift"), 5, Wiring{{}, 0});
    ring_edges<RingEngine>(shift, v.at("edges"));
    boundaries<Vm, RingEngine>(multiply_add, shift);
    pricing<Vm>(nested, v.at("edges"));
    invalid_founders(v.at("invalid_founders"));
    rng(v.at("rng"));
    evaluator_trace<Vm>(v.at("evaluator_only"));
}

void conform(const std::filesystem::path& path, bool cuda, const std::filesystem::path& out) {
    auto v = read_json(path);
    check("vectors", "schema", v.at("schema"), "algo-evolve.conformance/1");
    capacity_conformance(v.at("capacity_mib"));
    if (cuda) {
#ifdef AE_CUDA
        execution_vectors<CheckedVm, CheckedRing>(v);
        cuda_batch_conformance(v);
#else
        throw std::runtime_error("this build supports backend reference");
#endif
    } else {
        execution_vectors<Vm, RingEngine>(v);
    }
    generation_vectors(v, cuda, out);
}
} // namespace ae
