#include "engine.hpp"

#include <iostream>
#include <map>

using namespace ae;

namespace {
void run_frame(Vm& vm, Ports ports, const Json& expected, Count slice, const std::string& context) {
    vm.begin(ports);
    while (vm.advance(slice) == Status::Yield) {
    }
    const auto& frame = vm.state().frame;
    require(frame.status == Status::Complete, context + " did not complete");
    Json actual = frame.delivered ? Json(*frame.delivered) : Json(nullptr);
    require(actual == expected, context + " expected " + expected.dump() + ", got " + actual.dump());
}

void replay(Vm& vm, const Json& trace, unsigned start, unsigned end, Count slice) {
    for (unsigned i = start; i < end; ++i) {
        run_frame(vm, trace.at("ports").at(i).get<Ports>(), trace.at("outputs").at(i), slice,
                  trace.at("id").get<std::string>() + " frame " + std::to_string(i));
    }
}

const Json& case_by_id(const Json& cases, const std::string& id) {
    for (const auto& trace : cases) {
        if (trace.at("id") == id) {
            return trace;
        }
    }
    throw std::runtime_error("unknown trace " + id);
}

// Replay an unlimited scalar trace and count the completed GETs in its affordable prefix.
unsigned affordable_gets(const Genome& genome, unsigned words, const Json& trace, const Json& price) {
    Vm vm(genome, words);
    auto credits = natural(price.at("credits"));
    auto word_price = natural(price.at("word_price"));
    unsigned served = 0;
    for (const auto& frame : trace.at("ports")) {
        auto ports = frame.get<Ports>();
        vm.begin(ports);
        for (;;) {
            auto status = vm.advance(1);
            Count bill = sum(vm.state().frame.work, product(vm.touched_bytes() / 4, word_price));
            if (bill > credits) {
                return served;
            }
            if (status == Status::Complete) {
                served += ports[0] == 0;
                break;
            }
            require(status == Status::Yield, "hot-key control stopped during prefix replay");
        }
    }
    return served;
}

void check_control(const Genome& genome, const std::string& name, const Json& fixture) {
    const unsigned words = unsigned(natural(fixture.at("private_words"), 65535));
    const auto& cases = fixture.at("cases");
    const auto& fork = fixture.at("shared_prefix");
    const auto& left = case_by_id(cases, fork.at("cases").at(0));
    const auto& right = case_by_id(cases, fork.at("cases").at(1));
    const unsigned prefix_frames = unsigned(natural(fork.at("frames")));
    for (const auto& price : fixture.at("hot_key_prices")) {
        auto count = affordable_gets(genome, words, case_by_id(cases, "hot_key"), price);
        require(count == natural(price.at("get_completions").at(name)), name + " affordable GET count");
    }
    for (unsigned i = 0; i < prefix_frames; ++i) {
        require(left.at("ports").at(i) == right.at("ports").at(i) &&
                    left.at("outputs").at(i) == right.at("outputs").at(i), "different fork prefixes");
    }

    for (unsigned slice : {1, 2, 3, 4, 7, 64}) {
        Vm prefix(genome, words);
        replay(prefix, left, 0, prefix_frames, slice);
        for (const auto& trace : cases) {
            const bool branch = trace.at("id") == left.at("id") || trace.at("id") == right.at("id");
            Vm vm = branch ? prefix : Vm(genome, words);
            require(trace.at("ports").size() == trace.at("outputs").size(), "trace length");
            replay(vm, trace, branch ? prefix_frames : 0, trace.at("ports").size(), slice);
            const auto& e = trace.at("expected").at(name);
            std::string context = name + " " + trace.at("id").get<std::string>();
            auto work = vm.state().frame.work;
            auto touched = vm.touched_bytes() / 4;
            require(work == natural(e.at("work")), context + " work");
            require(touched == natural(e.at("touched_words")), context + " touched words");
            if (branch) {
                require(e.at("memory") == vm.state().memory, context + " final memory");
            }
            if (trace.at("id") == "hot_key") {
                for (const auto& price : fixture.at("hot_key_prices")) {
                    Count bill = sum(work, product(touched, natural(price.at("word_price"))));
                    require(bill == natural(price.at(name)), context + " bill");
                }
            }
        }
        Vm cold(genome, words);
        run_frame(cold, {0, 4097, 0, 0}, 0, slice, name + " cold GET");
        auto warm = prefix;
        run_frame(warm, {0, 4097, 0, 0}, 8, slice, name + " warm GET");
    }
}

// All 12^3 streams of three operations over three keys, including two PUT values.
void short_histories(const Genome& genome, unsigned words) {
    constexpr std::array<Word, 3> keys{0, 4097, 65535};
    for (unsigned code = 0; code < 12 * 12 * 12; ++code) {
        Vm vm(genome, words);
        std::map<Word, Word> table;
        auto remaining = code;
        for (unsigned step = 0; step < 3; ++step, remaining /= 12) {
            auto choice = remaining % 12;
            auto key = keys[choice / 4];
            auto action = choice % 4;
            Word op = action == 0 ? 0 : action == 1 ? 2 : 1;
            Word value = action == 3 ? 65535 : 0;
            Json expected = nullptr;
            if (op == 0) {
                expected = table.contains(key) ? table.at(key) + 1 : 0;
            } else if (op == 1) {
                table[key] = value;
            } else {
                table.erase(key);
            }
            run_frame(vm, {op, key, value, 0}, expected, 64, "short history " + std::to_string(code));
        }
    }
}
} // namespace

int main(int argc, char** argv) {
    try {
        require(argc == 2, "usage: dictionary-witness docs/fixtures/dictionary-v1.json");
        const auto fixture = read_json(argv[1]);
        require(fixture.at("schema") == "algo-evolve.dictionary-witness/1", "unknown fixture schema");
        for (const auto& [name, material] : fixture.at("evaluator_only").items()) {
            auto genome = assemble(material);
            check_control(genome, name, fixture);
            short_histories(genome, unsigned(natural(fixture.at("private_words"), 65535)));
            std::cout << "PASS " << name << ": " << fixture.at("cases").size()
                      << " traces at six slices, cold/warm fork, 1728 short histories\n";
        }
    } catch (const std::exception& error) {
        std::cerr << "FAIL " << error.what() << '\n';
        return 1;
    }
}
