#pragma once

#include "genome.hpp"
#include <variant>

namespace ae {
struct FounderSet {
    Pricing pricing;
    std::vector<std::variant<Genome, Ring>> slots;
};

Json resolve_manifest(const std::filesystem::path& path, const std::string& backend_override,
                      const std::string& output_override, FounderSet* material = nullptr);
} // namespace ae
