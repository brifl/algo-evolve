#pragma once

#include "genome.hpp"
#include <variant>

namespace ae {
using Material = std::variant<Genome, Ring>;

struct FounderSet {
    Pricing pricing;
    std::vector<Material> slots;
    Genome library;
    std::map<Word, std::pair<Byte, Byte>> pattern;
};

Pricing parse_price(Json spec);
Json resolve_manifest(const std::filesystem::path& path, const std::string& backend_override,
                      const std::string& output_override, FounderSet* material = nullptr);
} // namespace ae
