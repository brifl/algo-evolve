#pragma once
#include "engine.hpp"
#include "lab_rules.hpp"
#include "manifest.hpp"
#include <functional>

namespace ae {
struct Lab {
    Word population, generations, words, site_capacity;
    bool vm, neutral;
    Count seed, slice;
    Limits limits;
    Pricing pricing;
    std::vector<Word> replicates;
    lab::Price price() const;
};

struct Generation {
    std::vector<Material> material;
    std::vector<lab::Score> scores;
    std::vector<lab::Receipt> receipts;
};

using Observe = std::function<void(Word replicate, Word generation, const Generation&)>;
using Plans = std::function<void(const Json&)>;
Lab laboratory(const Json& run, const FounderSet& founders);
gpu::Program pack(const Genome& g, const Pricing& price);
Genome unpack(const gpu::Program& p);
Material founder(const Lab& lab, const FounderSet& founders, Word rep, Word slot);
lab::Score evaluate(const Lab& lab, const Material& candidate, Json* episodes = nullptr);
void generations(const Lab& lab, const FounderSet& founders, const Json& physical,
                 const std::vector<lab::Script>& script, const Observe& observe, const Plans& plan);
#ifdef AE_CUDA
void cuda_generations(const Lab& lab, const FounderSet& founders, const Json& physical,
                      const std::vector<lab::Script>& script, const Observe& observe, const Plans& plan);
#endif
Json run_population(Json run, const FounderSet& founders, const std::filesystem::path& config);
Json candidate(const Lab& lab, const Material& material, const Json& id);
Json replay(const Json& candidate);
void generation_vectors(const Json& vectors, bool cuda, const std::filesystem::path& out);
void save_json(const std::filesystem::path& path, const Json& value);
std::string material_hash(const Material& material);
const char* edit_name(lab::Edit op);
const char* result_name(lab::Result result);
} // namespace ae
