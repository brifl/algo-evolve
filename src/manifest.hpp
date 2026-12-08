#pragma once

#include "data.hpp"

namespace ae {
Json resolve_manifest(const std::filesystem::path& path, const std::string& backend_override,
                      const std::string& output_override);
}
