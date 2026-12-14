#include "checkpoint.hpp"
#include "frontier.hpp"
#ifdef AE_CUDA
#include "cuda/batch.hpp"
#endif
#include <algorithm>
#include <bit>
#include <set>

namespace ae {
namespace {
constexpr Limits limits{256, 65536};
constexpr Word entities = 16;
using Point = std::array<int, 3>;
struct Schedule {
    std::array<int, 4> line;
    std::vector<Point> points;
    Word draws;
};

Schedule generate(Word replicate, Word entity) {
    lab::Stream stream{1, replicate, 0, entity, 2};
    auto draw = [&](int n) {
        int value = stream.uniform(n);
        require(!stream.exhausted, "task RNG depleted");
        return value;
    };
    auto shuffle = [&](auto& points) {
        for (int n = points.size(); n > 1; --n)
            std::swap(points[n - 1], points[draw(n)]);
    };
    for (;;) {
        int u, v;
        do {
            u = draw(7) - 3;
            v = draw(7) - 3;
        } while (!u && !v);
        int offset = draw(9) - 4, flip = draw(2);
        std::vector<Point> classes[2];
        for (int x = -8; x <= 8; ++x)
            for (int y = -8; y <= 8; ++y) {
                int value = u * x + v * y + offset;
                if (value) {
                    int label = (value > 0) ^ flip;
                    classes[label].push_back({x, y, label});
                }
            }
        if (classes[0].size() < 32 || classes[1].size() < 32)
            continue;
        for (auto& group : classes)
            shuffle(group);
        Schedule result{{u, v, offset, flip}, {}, 0};
        std::set<std::pair<int, int>> seen;
        for (int base : {0, 16}) {
            std::vector<Point> phase;
            for (auto& group : classes)
                phase.insert(phase.end(), group.begin() + base, group.begin() + base + 16);
            shuffle(phase);
            int ones = 0;
            for (auto [x, y, label] : phase) {
                int z = u * x + v * y + offset;
                require(z && label == ((z > 0) ^ flip) && seen.emplace(x, y).second,
                        "tie, mislabelled or repeated point");
                ones += label;
            }
            require(ones == 16, "unbalanced phase");
            result.points.insert(result.points.end(), phase.begin(), phase.end());
        }
        result.draws = stream.draw;
        return result;
    }
}

void step(Vm& vm, Ports ports, Count slice) {
    vm.begin(ports);
    while (vm.advance(slice) == Status::Yield) {
    }
    require(vm.state().frame.status == Status::Complete, "control failed to complete frame");
}
Point coefficients(const Vm& vm) {
    auto& m = vm.state().memory;
    return {std::bit_cast<int>(m[0]), std::bit_cast<int>(m[1]), std::bit_cast<int>(m[2])};
}
void known_answer(const Genome& program, const Json& check) {
    require(program.main.size() == 39 && program.definitions.empty(), "expected 39-row evaluator");
    Vm vm(program, 16, limits);
    for (int i = 0; i < 4; ++i) {
        step(vm, check.at("ports").at(i).get<Ports>(), 7);
        auto& f = vm.state().frame;
        require(f.work == check.at("work").at(i) &&
                    f.delivered.has_value() == check.at("valid").at(i) &&
                    (f.delivered ? Json(*f.delivered) : Json(nullptr)) == check.at("outputs").at(i),
                "four-frame evaluator mismatch");
    }
    require(coefficients(vm) == check.at("final_signed_weights").get<Point>(),
            "signed weight mismatch");
}

Ports present(Point p, Word phase, bool feedback) {
    return {Word(p[0]), Word(p[1]), phase == 1 && feedback ? Word(p[2]) : 0, phase};
}

// This oracle uses signed arithmetic and has no dependency on VM registers or bytecode.
struct Learner {
    int a{}, b{}, bias{};
    int predict(int x, int y) const { return a * x + b * y + bias >= 0; }
    void teach(int x, int y, int target) {
        int error = target - predict(x, y);
        a += error * x;
        b += error * y;
        bias += error;
    }
};

struct Trial {
    const Schedule& schedule;
    Vm vm, sliced, restored, cleared, rekeyed;
    Learner oracle;
    int correct{}, ablated{}, inverted{};
    Count work{};
    std::string predictions;
    Trial(const Schedule& s, const Genome& g)
        : schedule(s), vm(g, 16, limits), sliced(vm), restored(vm), cleared(vm), rekeyed(vm) {}

    Point point(int f) const { return schedule.points.at(f < 64 ? f / 2 : f - 32); }
    static Word phase(int f) { return f < 64 ? f % 2 : 2; }
    Ports input(int f, bool feedback) const { return present(point(f), phase(f), feedback); }

    void frame(int f, bool feedback, Json* trace) {
        auto [x, y, label] = point(f);
        auto ports = input(f, feedback);
        if (f == 64) {
            auto copy = vm.state();
            restored.restore(copy);
            rekeyed.restore(copy);
            std::fill_n(copy.memory.begin(), 3, 0);
            cleared.restore(copy);
        }
        step(vm, ports, 256);
        step(sliced, ports, 7);
        const auto& state = vm.state();
        auto& result = state.frame;
        require(state == sliced.state(), "sliced VM state mismatch");
        int prediction = oracle.predict(x, y);
        bool reveal = phase(f) == 1;
        work += reveal ? 37 : 24;
        if (reveal)
            oracle.teach(x, y, feedback ? label : 0);
        else
            predictions.push_back('0' + prediction);
        require(result.work == work && result.lifetime_left == limits.lifetime - work &&
                    result.frame_left == limits.frame - (reveal ? 37 : 24) && result.ports == Ports{} &&
                    (reveal ? !result.delivered : result.delivered == Word(prediction)) &&
                    coefficients(vm) == Point{oracle.a, oracle.b, oracle.bias},
                "signed oracle or fuel mismatch");
        if (f >= 64) {
            step(restored, ports, 31);
            step(cleared, ports, 31);
            Point changed{x, y, 1 - label};
            step(rekeyed, present(changed, phase(f), feedback), 31);
            require(restored.state() == state && rekeyed.state() == state,
                    "restore or query key leaked");
            auto& zero = cleared.state().frame;
            require(zero.delivered == 1 && coefficients(cleared) == Point{} && zero.work == work &&
                        zero.lifetime_left == result.lifetime_left,
                    "coefficient intervention failed");
            correct += result.delivered == Word(label);
            inverted += rekeyed.state().frame.delivered == Word(changed[2]);
            ablated += zero.delivered == Word(label);
        }
        if (trace)
            trace->push_back({{"frame", f},
                              {"ports", ports},
                              {"answer_key", label},
                              {"weights", coefficients(vm)},
                              {"state", logical(state)}});
    }
};

} // namespace

Json control(const Json& vectors, const fs::path& out, const Json& physical, bool cuda,
             bool development) {
    const auto& fixture = vectors.at("evaluator_only");
    auto program = assemble(fixture.at("perceptron"));
    known_answer(program, fixture.at("check"));
    Word reps = development ? 16 : 1;
    std::vector<Schedule> schedules;
    Json pinned = {{"generator", "hidden-boundary-v1/philox4x32-10"},
                   {"seed", 1},
                   {"generation", 0},
                   {"domain", 2},
                   {"fixture_sha256", digest(fixture.dump())}};
    for (Word r = 0; r < reps; ++r)
        for (Word e = 0; e < entities; ++e) {
            auto s = generate(r, e);
            Json entry = {{"replicate", r},
                          {"entity", e},
                          {"draws", s.draws},
                          {"line", s.line},
                          {"points", s.points}};
            entry["sha256"] = digest(entry.dump());
            pinned["schedules"].push_back(entry);
            schedules.push_back(std::move(s));
        }
    require(fs::create_directories(out), "control needs a fresh directory");
    save_json(out / "schedules.json", pinned);
    Json result = {{"schedule_sha256", digest(pinned.dump())},
                   {"replicates", reps},
                   {"frames_per_lifetime", 96},
                   {"physical", physical},
                   {"known_answer", true},
                   {"failures", 0}};
    for (Word first = 0; first < reps;) {
        Word width = 1;
#ifdef AE_CUDA
        std::unique_ptr<DeviceBatch> batch;
        if (cuda) {
            batch = std::make_unique<DeviceBatch>(
                device_layout(1, entities, 16, 0, 0), reps - first, physical.at("batch_cap"),
                physical.at("vram_ceiling_bytes"), physical.at("external_headroom_bytes"));
            width = batch->worlds();
            for (Word w = 0; w < width; ++w)
                batch->upload(w, 0, program, {});
        }
#else
        require(!cuda, "CUDA unavailable");
#endif
        for (bool feedback : {true, false}) {
            std::string arm = feedback ? "true" : "zero";
            std::vector<Trial> trials;
            for (Word i = 0; i < width * entities; ++i)
                trials.emplace_back(schedules.at(first * entities + i), program);
            Json trace = Json::array();
#ifdef AE_CUDA
            if (batch)
                batch->reset(limits.lifetime);
#endif
            for (int f = 0; f < 96; ++f) {
#ifdef AE_CUDA
                if (batch) {
                    std::vector<Ports> ports;
                    for (auto& t : trials)
                        ports.push_back(t.input(f, feedback));
                    batch->begin_individual(limits.frame, ports);
                    while (batch->advance(physical.at("slice_work"))) {
                    }
                }
#endif
                for (Word i = 0; i < trials.size(); ++i) {
                    auto& t = trials[i];
                    t.frame(f, feedback, !first && !i ? &trace : nullptr);
#ifdef AE_CUDA
                    if (batch && batch->sample_vm(i, limits) != t.vm.state())
                        throw std::runtime_error("CUDA state mismatch " + arm + " lifetime " +
                                                 std::to_string(first * entities + i) + " frame " +
                                                 std::to_string(f));
#endif
                }
            }
            if (!first)
                save_json(out / (arm + "-trace.json"), trace);
            for (Word w = 0; w < width; ++w) {
                Json row = {{"replicate", first + w},
                            {"arm", arm},
                            {"total", entities * 32},
                            {"schedule_sha256", result.at("schedule_sha256")}};
                int correct = 0;
                Count work = 0;
                for (Word e = 0; e < entities; ++e) {
                    auto& t = trials.at(w * entities + e);
                    require(t.work == 2720 && t.ablated == 16 && t.correct + t.inverted == 32,
                            "invalid control totals");
                    row["lifetimes"].push_back({{"entity", e},
                                                {"correct", t.correct},
                                                {"cleared", t.ablated},
                                                {"predictions", t.predictions},
                                                {"weights", coefficients(t.vm)}});
                    correct += t.correct;
                    work += t.work;
                }
                row.update({{"correct", correct}, {"work", work}});
                result["rows"].push_back(std::move(row));
            }
        }
#ifdef AE_CUDA
        if (batch)
            result["plans"].push_back(batch->plan());
#endif
        first += width;
    }
    save_json(out / "control.json", result);
    return result;
}
} // namespace ae
