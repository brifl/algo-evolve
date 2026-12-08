#pragma once

#include <array>
#include <cstdint>
#include <filesystem>
#include <limits>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include <nlohmann/json.hpp>

namespace ae {
using Json = nlohmann::json;
using Byte = std::uint8_t;
using Word = std::uint32_t;
using Count = std::uint64_t;
using Ports = std::array<Word, 4>;
using Bytes = std::vector<Byte>;
constexpr Count max_count = std::numeric_limits<Count>::max();

void require(bool condition, std::string_view message);
Json read_json(const std::filesystem::path& path);
Count natural(const Json& value, Count maximum = max_count);
Count product(Count a, Count b);
Count sum(Count a, Count b);
std::string sha256(std::span<const Byte> bytes);
std::string hex_word(Word word);
Ports philox(Ports counter, std::array<Word, 2> key);
} // namespace ae
