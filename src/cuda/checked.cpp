#include "checked.hpp"
#include <algorithm>
#include <iostream>

namespace ae {
namespace {
Json logical(const Frame& s) {
    return {{"frame_limit", s.frame_limit},
            {"lifetime_left", s.lifetime_left},
            {"frame_left", s.frame_left},
            {"work", s.work},
            {"minimum", s.minimum},
            {"status", label(s.status)},
            {"ports", s.ports},
            {"staged", s.staged ? Json(*s.staged) : Json(nullptr)},
            {"delivered", s.delivered ? Json(*s.delivered) : Json(nullptr)}};
}

Json logical(const VmState& s) {
    Json stack = Json::array();
    for (const auto& f : s.stack) {
        stack.push_back({{"id", f.id}, {"next", f.next}, {"bindings", f.bindings}});
    }
    return {{"frame", logical(s.frame)},     {"regs", s.regs},           {"memory", s.memory},
            {"touched", s.touched},          {"root_next", s.root_next}, {"stack", stack},
            {"invoke_price", s.invoke_price}};
}

[[noreturn]] void divergence(const std::string& id, Count slice, const Json& cpu, const Json& gpu) {
    auto change = Json::diff(cpu, gpu).at(0);
    Json::json_pointer path(change.at("path").get<std::string>());
    throw std::runtime_error(id + " slice=" + std::to_string(slice) + " " + path.to_string() +
                             ": reference " + (cpu.contains(path) ? cpu.at(path).dump() : "absent") +
                             ", CUDA " + (gpu.contains(path) ? gpu.at(path).dump() : "absent"));
}

void compare_vm(std::string_view id, Count slice, const VmState& cpu, const VmState& gpu) {
    if (gpu != cpu) {
        divergence(std::string(id) + " work=" + std::to_string(cpu.frame.work), slice, logical(cpu),
                   logical(gpu));
    }
}

void compare_ring(std::string_view id, Count slice, const RingEngine& cpu,
                  const std::pair<Frame, Bytes>& gpu) {
    if (cpu.frame() != gpu.first || cpu.state() != gpu.second) {
        divergence(std::string(id), slice, {{"frame", logical(cpu.frame())}, {"signals", cpu.state()}},
                   {{"frame", logical(gpu.first)}, {"signals", gpu.second}});
    }
}

// The directed vector workloads have a fixed, small working set.
constexpr Count conformance_ceiling = 1ull << 30;

void device_capacity_edges(const Ring& ring) {
    Count quantum, overhead;
    {
        DeviceBatch probe(device_layout(1, 1, 0, 5, 5), 1, 1, conformance_ceiling, 0);
        probe.upload(0, 0, ring);
        probe.reset(4096);
        auto plan = probe.plan();
        quantum = plan.at("layout_bytes").at("pool_granularity");
        overhead = plan.at("context_allowance_bytes");
    }
    // Six reserved bytes per configured site (two founder banks and two signal
    // banks). Size one complete world between half a pool quantum and one quantum.
    auto layout = device_layout(1, 1, 0, 5, Word(quantum / 10));
    auto limit = sum(overhead, quantum);
    {
        DeviceBatch admitted(layout, 4, 4, limit, 0);
        require(admitted.worlds() == 1, "CUDA capacity must admit one of four complete worlds");
        admitted.upload(0, 0, ring);
        admitted.reset(4096);
        auto plan = admitted.plan();
        require(plan.at("one_world_minimum_bytes") == limit &&
                    plan.at("estimated_attributable_peak_bytes") == limit,
                "CUDA exact-cap reservation differs");
    }
    std::string refusal;
    try {
        DeviceBatch too_small(layout, 1, 1, limit - 1, 0);
    } catch (const std::runtime_error& e) {
        refusal = e.what();
    }
    require(refusal.starts_with(
                "CUDA capacity refusal: one_world_minimum_bytes=" + std::to_string(limit) + " "),
            "expected exact CUDA one-world refusal, got " + refusal);
    std::cout << "PASS device capacity: batch=1 of 4 at ceiling=" << limit << ", refused at "
              << limit - 1 << " bytes\n";
}
} // namespace

CheckedVm::CheckedVm(const Genome& genome, unsigned words, Limits limits, Pricing pricing)
    : oracle(genome, words, limits, pricing),
      batch(device_layout(1, 1, words, 0, 0), 1, 1, conformance_ceiling, 0), limits(limits),
      sample(limits), id("vm genome=" + sha256(encode(genome))) {
    batch.upload(0, 0, genome, pricing);
    batch.reset(limits.lifetime);
    compare(0);
    require(carry_price() == oracle.carry_price(), "CUDA carry price mismatch");
}

void CheckedVm::compare(Count slice) {
    sample = batch.sample_vm(0, limits);
    compare_vm(id, slice, oracle.state(), sample);
}

void CheckedVm::begin(Ports in) {
    oracle.begin(in);
    batch.begin(limits.frame, in);
    compare(0);
}

Status CheckedVm::advance(Count slice) {
    oracle.advance(slice);
    batch.advance(slice);
    compare(slice);
    return sample.frame.status;
}

Count CheckedVm::touched_bytes() const {
    return Count(std::count(sample.touched.begin(), sample.touched.end(), true)) * 4;
}

CheckedRing::CheckedRing(const Ring& r, const Wiring& w, Limits limits)
    : oracle(r, w, limits),
      batch(device_layout(1, 1, 0, r.tables.size(), r.tables.size()), 1, 1, conformance_ceiling, 0),
      wiring(device_wiring(w)), limits(limits), sample{Frame(limits), {}} {
    batch.upload(0, 0, r);
    batch.reset(limits.lifetime);
    compare(0);
}

void CheckedRing::compare(Count slice) {
    sample = batch.sample_ring(0, limits);
    compare_ring("ring", slice, oracle, sample);
}

void CheckedRing::begin(Ports in) {
    oracle.begin(in);
    batch.begin(limits.frame, in);
    compare(0);
}

Status CheckedRing::advance(Count slice) {
    oracle.advance(slice);
    batch.advance(slice, wiring);
    compare(slice);
    return sample.first.status;
}

// Repack the same four logical replicates, including a short final wave. Slots
// diverge within a warp and each genome sees eight different device-generated histories.
void cuda_batch_conformance(const Json& vectors) {
    const auto& catalog = vectors.at("genomes");
    std::vector<Genome> genomes;
    for (auto name : {"always0", "recall", "bad_address", "nested"}) {
        genomes.push_back(assemble(catalog.at(name)));
    }
    auto ring = read_ring(vectors.at("rings").at("recall"), 5, recall_wiring);
    device_capacity_edges(ring);
    for (bool vm : {true, false}) {
        auto layout = device_layout(vm ? 4 : 1, 8, vm ? 16 : 0, vm ? 0 : 5, vm ? 0 : 5);
        for (Word width : {1u, 3u}) {
            for (Count slice : {vm ? 1u : 5u, vm ? 4u : 7u, 64u}) {
                for (Word first = 0; first < 4;) {
                    DeviceBatch batch(layout, 4 - first, width, conformance_ceiling, 0);
                    std::vector<Vm> cpus;
                    std::vector<RingEngine> rings;
                    for (Word w = 0; w < batch.worlds(); ++w) {
                        for (Word slot = 0; slot < layout.population; ++slot) {
                            const auto& g = genomes[(slot + first + w) % genomes.size()];
                            if (vm) {
                                batch.upload(w, slot, g, {});
                            } else {
                                batch.upload(w, slot, ring);
                            }
                            for (Word e = 0; e < 8; ++e) {
                                if (vm) {
                                    cpus.emplace_back(g);
                                } else {
                                    rings.emplace_back(ring, recall_wiring);
                                }
                            }
                        }
                    }
                    batch.reset(4096);
                    for (int f = 0; f < 4; ++f) {
                        batch.begin(256, {}, f);
                        for (size_t i = 0; i < (vm ? cpus.size() : rings.size()); ++i) {
                            auto e = Word(i % 8);
                            auto ports = RecallCase{e >> 2, (e >> 1) & 1, e & 1}.ports(f);
                            if (vm && cpus[i].state().frame.status != Status::Fault) {
                                cpus[i].begin(ports);
                            }
                            if (!vm) {
                                rings[i].begin(ports);
                            }
                        }
                        bool pending;
                        do {
                            pending = batch.advance(slice, device_wiring(recall_wiring));
                            bool cpu_pending = false;
                            for (size_t i = 0; i < (vm ? cpus.size() : rings.size()); ++i) {
                                auto id = "batch width=" + std::to_string(width) + " replicate=" +
                                          std::to_string(first + i / (layout.population * 8)) +
                                          " lane=" + std::to_string(i % (layout.population * 8));
                                if (vm) {
                                    auto& cpu = cpus[i];
                                    auto status = cpu.state().frame.status;
                                    if (status == Status::Active || status == Status::Yield) {
                                        cpu.advance(slice);
                                    }
                                    compare_vm(id, slice, cpu.state(), batch.sample_vm(i, {}));
                                    cpu_pending |= cpu.state().frame.status == Status::Yield;
                                } else {
                                    rings[i].advance(slice);
                                    compare_ring(id, slice, rings[i], batch.sample_ring(i, {}));
                                }
                            }
                            require(cpu_pending == pending, "batch continuation flag differs");
                        } while (pending);
                    }
                    first += batch.worlds();
                }
            }
        }
    }
    std::cout << "PASS CPU/CUDA logical frontiers: 4 replicates at physical batches 1 and 3, tail 1; "
                 "VM slices 1,4,64 and ring slices 5,7,64\n";
}
} // namespace ae
