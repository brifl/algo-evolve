#pragma once

#include "../admission.hpp"
#include "../engine.hpp"
#include "../laboratory.hpp"
#include "../manifest.hpp"
#include "layout.hpp"
#include "../dictionary_rules.hpp"
#include "../opportunity.hpp"
#include <memory>

namespace ae {
gpu::Layout device_layout(Word population, Word episodes, Word words, Word sites, Word site_capacity);
gpu::Wiring device_wiring(const Wiring& wiring);

class DeviceBatch {
  public:
    DeviceBatch(gpu::Layout layout, Count requested, Count cap, Count ceiling, Count headroom);
    DeviceBatch(const DeviceBatch&);
    ~DeviceBatch();
    DeviceBatch& operator=(const DeviceBatch&) = delete;

    Count worlds() const { return world_count; }

    void upload(Count world, Word slot, const Genome& genome, const Pricing& pricing);
    void upload(Count world, Word slot, const Ring& ring);
    void reset(Count lifetime);
    void begin(Count fuel, Ports inputs = {}, int recall_frame = -1);
    void begin_individual(Count fuel, std::span<const Ports> inputs);
    bool advance(Count slice, gpu::Wiring wiring = {});
    gpu::Summary summarize();
    VmState sample_vm(Count lane, Limits limits) const;
    std::pair<Frame, Bytes> sample_ring(Count lane, Limits limits) const;
    void restore(Count lane, const VmState& state);
    void restore(Count lane, const Frame& frame, const Bytes& signals);
    Count sample_carry() const;
    Json plan() const;
    void identify(Count world, Word replicate, const std::vector<lab::Script>& script);
    void score_slots();
    void upload_scores(Count world, const std::vector<lab::Score>& scores);
    void breed(const Lab& lab, Word generation, bool scripted);
    Generation collect(Count world, bool newborn);
    Json compete(std::span<dict::Contest>, std::span<const gpu::Program>, dict::Settings, Word end,
                 std::span<gpu::Program> next = {});
    Json dictionary(std::span<dict::World> worlds, std::span<const gpu::Program> parents,
                    std::span<gpu::Program> children, dict::Settings settings);

  private:
    struct Arena;
    std::unique_ptr<Arena> arena;
    gpu::Batch batch{};
    Count world_count{}, requested, cap, ceiling, headroom, free_before{}, free_after{};
    bool has_scores{}, has_receipts{};
    std::vector<Count> material_bytes, population_bytes;
    Count uploaded{}, downloaded{}, transfer_ns{};
    Count initial_free{}, allocation_retries{};
    const Byte* world_of(Count lane) const;
    gpu::Lane sample_lane(Count lane) const;
    void restore_lane(Count lane, const gpu::Lane& state);
    Byte* slot_at(Count world, Word slot);
};

Json cuda_workload(Json run, const FounderSet& founders, const std::filesystem::path& config,
                   bool execute);
void cuda_batch_conformance(const Json& vectors);
Json benchmark(const Json& preset, const std::string& workload, const std::filesystem::path& out);
} // namespace ae
