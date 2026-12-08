#pragma once
#include "batch.hpp"

namespace ae {
// Conformance adapters mirror each operation on the accepted scalar oracle.
// The fixture harness reads the downloaded CUDA state. Production stepping
// only transfers a yield flag and bounded summaries.
class CheckedVm {
  public:
    CheckedVm(const Genome& genome, unsigned words = 16, Limits limits = {}, Pricing pricing = {});
    void begin(Ports inputs);
    Status advance(Count slice);

    const VmState& state() const { return sample; }

    Count carry_price() const { return batch.sample_carry(); }

    Count touched_bytes() const;

  private:
    void compare(Count slice);
    Vm oracle;
    DeviceBatch batch;
    Limits limits;
    VmState sample;
    std::string id;
};

class CheckedRing {
  public:
    CheckedRing(const Ring& ring, const Wiring& wiring, Limits limits = {});
    void begin(Ports inputs);
    Status advance(Count slice);

    const Frame& frame() const { return sample.first; }

    const Bytes& state() const { return sample.second; }

  private:
    void compare(Count slice);
    RingEngine oracle;
    DeviceBatch batch;
    gpu::Wiring wiring;
    Limits limits;
    std::pair<Frame, Bytes> sample;
};
} // namespace ae
