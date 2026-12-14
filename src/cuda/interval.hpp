#pragma once
#include "../checkpoint.hpp"
#include <cuda_runtime_api.h>

namespace ae {
// Events bracket the default-stream span, including dispatch gaps and blocking
// yield checks. Never sum this with the inclusive host interval.
class Interval {
    struct Event {
        cudaEvent_t event{};
        Event() { check(cudaEventCreate(&event)); }
        ~Event() { cudaEventDestroy(event); }
    };
    Event start, end;
    static void check(cudaError_t status) {
        if (status != cudaSuccess)
            throw std::runtime_error(cudaGetErrorString(status));
    }

  public:
    Interval() = default;
    Interval(const Interval&) = delete;
    void begin() { check(cudaEventRecord(start.event)); }
    Count finish_ns() {
        check(cudaEventRecord(end.event));
        check(cudaEventSynchronize(end.event));
        float ms{};
        check(cudaEventElapsedTime(&ms, start.event, end.event));
        return Count(ms * 1000000.0 + 0.5);
    }
};
} // namespace ae
