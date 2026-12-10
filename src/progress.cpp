#include "progress.hpp"
#include <chrono>
#include <fcntl.h>
#include <unistd.h>

namespace ae {
Progress::Progress(Count cadence, Count delay_ms) : interval(cadence), delay(delay_ms) {
    require(delay <= 60000, "sample delay exceeds one minute");
    if (!interval)
        return;
    // Independent flags leave the operator's original stderr descriptor untouched.
    sink = open("/proc/self/fd/2", O_WRONLY | O_NONBLOCK | O_CLOEXEC | O_APPEND);
    thread = std::thread([this] { consume(); });
}
Progress::~Progress() { finish(); }
void Progress::offer(Word rep, Word gen, Word best, Count correct, Count work, Count bytes) {
    if (!interval || (Count(gen) + 1) % interval)
        return;
    std::lock_guard lock(mutex);
    dropped += latest.has_value();
    latest = Sample{rep, gen, best, correct, work, bytes};
    changed.notify_one();
}
void Progress::consume() {
    std::unique_lock lock(mutex);
    for (;;) {
        changed.wait(lock, [&] { return closing || latest.has_value(); });
        if (!latest)
            return;
        auto s = *latest;
        latest.reset();
        if (delay && !closing)
            changed.wait_for(lock, std::chrono::milliseconds(delay), [&] { return closing; });
        lock.unlock();
        auto line = "rep " + std::to_string(s.rep) + " gen " + std::to_string(s.generation) + " slot " +
                    std::to_string(s.slot) + "   " + std::to_string(s.correct) + "/8   " +
                    std::to_string(s.work) + " work   " + std::to_string(s.bytes) + " bytes\n";
        bool sent = sink >= 0 && write(sink, line.data(), line.size()) == ssize_t(line.size());
        lock.lock();
        if (sent)
            ++delivered;
        else
            ++dropped;
    }
}
Json Progress::finish() {
    if (thread.joinable()) {
        {
            std::lock_guard lock(mutex);
            closing = true;
        }
        changed.notify_all();
        thread.join();
        if (sink >= 0)
            close(sink);
    }
    return {
        {"cadence", interval}, {"queue_capacity", 1}, {"delivered", delivered}, {"dropped", dropped}};
}
} // namespace ae
