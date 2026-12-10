#pragma once
#include "data.hpp"
#include <chrono>

namespace ae {
namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;
std::string new_run_id();
Count elapsed_us(Clock::time_point start);
std::string digest(std::string_view data);
void save_json(const fs::path& path, const Json& value);

// The directory descriptor is also the kernel-owned single-writer lease.
class RunStore {
  public:
    explicit RunStore(fs::path directory, bool writer = true);
    ~RunStore();
    RunStore(const RunStore&) = delete;
    fs::path dir;
    Count quota = max_count, host_limit = max_count;
    void record(const fs::path& relative, const Json& value);
    Json publish(const Json& resolved, const Json& frontier, unsigned keep);
    Json restore(const fs::path& checkpoint, Json& resolved);
    Count last_write_us{}, record_us{}, write_us{}, read_us{}, last_bytes{}, peak_chunk{};
    std::string source;

  private:
    Count used{};
    int lease;
    std::string published;
    void reserve(Count bytes, const fs::path& section) const;
};
} // namespace ae
