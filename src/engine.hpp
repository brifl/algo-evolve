#pragma once

#include "genome.hpp"

namespace ae {
struct Limits {
    Count frame = 256, lifetime = 4096;
};
std::string_view label(Status status);

struct Frame {
    explicit Frame(Limits limits);
    void begin(Ports inputs);
    bool admit(Count cost, Count& slice);
    void close();
    void stop(Status reason);

    Count frame_limit, lifetime_left, frame_left{}, work{}, minimum{};
    Status status = Status::Pending;
    Ports ports{};
    std::optional<Word> staged, delivered;
    bool operator==(const Frame&) const = default;
};

struct CallFrame {
    Byte id;
    std::size_t next;
    std::array<Byte, 4> bindings;
    bool operator==(const CallFrame&) const = default;
};

struct VmState {
    explicit VmState(Limits limits) : frame(limits) {}

    Frame frame;
    std::array<Word, 8> regs{};
    std::vector<Word> memory;
    std::vector<bool> touched;
    std::size_t root_next{};
    std::vector<CallFrame> stack;
    Count invoke_price{};
    bool operator==(const VmState&) const = default;
};

class Vm {
  public:
    Vm(const Genome& genome, unsigned words = 16, Limits limits = {}, Pricing pricing = {});
    Vm(Genome&&, unsigned = 16, Limits = {}, Pricing = {}) = delete;
    void begin(Ports inputs);
    Status advance(Count slice);
    Status advance_market(Count slice, Count& wallet, Word* executed = nullptr);

    void restore(VmState state) { s = std::move(state); }
    const VmState& state() const { return s; }

    Count carry_price() const { return carry; }

    Count touched_bytes() const;
    Count invocations() const { return calls; }

  private:
    const Genome& genome;
    VmState s;
    Pricing pricing;
    Count carry{};
    Count calls{};
    Byte resolve(Byte index) const;
    std::size_t& cursor();
    const Row& current() const;
    void primitive(Word* executed = nullptr);
    Count leaf_bill() const;
};

class RingEngine {
  public:
    RingEngine(const Ring& ring, const Wiring& wiring, Limits limits = {});
    RingEngine(Ring&&, const Wiring&, Limits = {}) = delete;
    void begin(Ports inputs);
    Status advance(Count slice);

    void restore(std::pair<Frame, Bytes> state) {
        timing = std::move(state.first);
        signals = std::move(state.second);
    }
    const Frame& frame() const { return timing; }

    const Bytes& state() const { return signals; }

  private:
    const Ring& ring;
    Word output_site;
    Frame timing;
    Bytes signals, next;
    // -1 reads the committed signal, otherwise read the selected external port.
    std::vector<std::int8_t> input_port;
};

// The evaluator owns presentation timing and scoring. Only these four words cross
// the world/organism boundary. A query starts from the closed third frame.
struct RecallCase {
    Word a, b, q;
    static constexpr unsigned scoring_frame = 3;
    Ports ports(unsigned frame) const;
    // A blank result means this completed frame has no score. An abnormal stop
    // scores the episode as a miss, including when it occurs during the prefix.
    std::optional<bool> score(unsigned frame, const Frame& result) const;
};
} // namespace ae
