#pragma once
#include "../opportunity.hpp"
#include <array>
#include <cuda_runtime_api.h>
#include <stdexcept>
#include <vector>

namespace ae::gpu {
// One boundary before the first generation, then five per generation.
// Reuse across windows. The caller completes the ordinary outer interval
// before reading any pair, so there is no wait at a stage boundary.
class WindowEvents {
    static void check(cudaError_t status) {
        if (status != cudaSuccess)
            throw std::runtime_error(cudaGetErrorString(status));
    }
    struct Event {
        cudaEvent_t value{};
        Event() { check(cudaEventCreate(&value)); }
        ~Event() { cudaEventDestroy(value); }
    };
    std::array<Event, 1 + 5 * dict::turns> events;
    unsigned used{};

  public:
    WindowEvents() = default;
    WindowEvents(const WindowEvents&) = delete;
    void begin() {
        used = 0;
        mark();
    }
    void mark() { check(cudaEventRecord(events.at(used++).value)); }
    std::vector<unsigned long long> spans_ns() const {
        std::vector<unsigned long long> spans;
        for (unsigned i = 1; i < used; ++i) {
            float ms{};
            check(cudaEventElapsedTime(&ms, events[i - 1].value, events[i].value));
            spans.push_back(static_cast<unsigned long long>(ms * 1e6 + 0.5));
        }
        return spans;
    }
};
} // namespace ae::gpu
