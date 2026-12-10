#pragma once
#include "data.hpp"
#include <condition_variable>
#include <mutex>
#include <optional>
#include <thread>

namespace ae {
// A CPU consumer owns at most one delivered sample and one replaceable pending sample.
class Progress {
  public:
    Progress(Count cadence, Count delay_ms);
    ~Progress();
    void offer(Word rep, Word generation, Word best, Count correct, Count work, Count bytes);
    Json finish();

  private:
    struct Sample {
        Word rep, generation, slot;
        Count correct, work, bytes;
    };
    void consume();
    Count interval, delay;
    std::mutex mutex;
    std::condition_variable changed;
    std::optional<Sample> latest;
    Count dropped{}, delivered{};
    bool closing{};
    int sink{-1};
    std::thread thread;
};
} // namespace ae
