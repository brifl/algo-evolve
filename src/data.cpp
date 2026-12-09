#include "data.hpp"
#include "philox.hpp"

#include <fstream>
#include <iomanip>
#include <openssl/evp.h>
#include <set>
#include <sstream>

namespace ae {
void require(bool condition, std::string_view message) {
    if (!condition) {
        throw std::runtime_error(std::string(message));
    }
}

Json read_json(const std::filesystem::path& path) {
    std::ifstream file(path, std::ios::binary);
    require(file.good(), "cannot open " + path.string());
    std::vector<std::set<std::string>> keys;
    auto strict = [&](int, Json::parse_event_t event, Json& value) {
        using Event = Json::parse_event_t;
        if (event == Event::object_start) {
            keys.emplace_back();
        }
        if (event == Event::object_end) {
            keys.pop_back();
        }
        if (event == Event::key) {
            const auto& name = value.get_ref<const std::string&>();
            require(keys.back().insert(name).second, "duplicate key " + name);
        }
        if (event == Event::value) {
            require(!value.is_number_float(), "expected exact integer");
        }
        return true;
    };
    try {
        return Json::parse(file, strict);
    } catch (const std::exception& e) {
        throw std::runtime_error(path.string() + ": " + e.what());
    }
}

Count natural(const Json& value, Count maximum) {
    require(value.is_number_unsigned() || (value.is_number_integer() && value.get<std::int64_t>() >= 0),
            "expected unsigned integer, got " + value.dump());
    auto n = value.get<Count>();
    require(n <= maximum, "integer out of range: " + value.dump());
    return n;
}

Count product(Count a, Count b) {
    require(!b || a <= max_count / b, "64-bit product overflow");
    return a * b;
}

Count sum(Count a, Count b) {
    require(a <= max_count - b, "64-bit sum overflow");
    return a + b;
}

std::string sha256(std::span<const Byte> bytes) {
    std::array<unsigned char, 32> digest{};
    require(EVP_Digest(bytes.data(), bytes.size(), digest.data(), nullptr, EVP_sha256(), nullptr) == 1,
            "SHA-256 failed");
    std::ostringstream out;
    for (auto b : digest) {
        out << std::hex << std::setfill('0') << std::setw(2) << unsigned(b);
    }
    return out.str();
}

std::string hex_word(Word word) {
    std::ostringstream out;
    out << std::hex << std::setfill('0') << std::setw(8) << word;
    return out.str();
}

Ports philox(Ports counter, std::array<Word, 2> key) {
    philox_block(counter.data(), key[0], key[1]);
    return counter;
}
} // namespace ae
