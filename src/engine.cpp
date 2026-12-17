#include "engine.hpp"

#include <algorithm>
#include <bit>

namespace ae {
std::string_view label(Status status) {
    constexpr std::string_view names[] = {"PENDING",        "ACTIVE",      "YIELD", "COMPLETE",
                                          "LIFETIME_LIMIT", "FRAME_LIMIT", "FAULT", "CREDIT_LIMIT"};
    return names[static_cast<unsigned>(status)];
}

Frame::Frame(Limits limits) : frame_limit(limits.frame), lifetime_left(limits.lifetime) {
    require(frame_limit && lifetime_left, "fuel must be positive");
}

void Frame::begin(Ports inputs) {
    require(status == Status::Pending || status == Status::Complete,
            "frame already active or terminal");
    ports = inputs;
    staged.reset();
    delivered.reset();
    frame_left = frame_limit;
    minimum = 0;
    status = Status::Active;
}

void Frame::stop(Status reason) {
    status = reason;
    minimum = 0;
    staged.reset();
}

void Frame::close() {
    delivered = staged;
    ports = {};
    stop(Status::Complete);
}

bool Frame::admit(Count cost, Count& slice) {
    require(status == Status::Active || status == Status::Yield, "no active frame");
    if (cost > lifetime_left) {
        stop(Status::LifetimeLimit);
    } else if (cost > frame_left) {
        stop(Status::FrameLimit);
    } else if (cost > slice) {
        minimum = cost;
        status = Status::Yield;
    } else {
        status = Status::Active;
        minimum = 0;
        slice -= cost;
        lifetime_left -= cost;
        frame_left -= cost;
        work += cost; // bounded by the initial lifetime allowance
        return true;
    }
    return false;
}

Vm::Vm(const Genome& genome, unsigned words, Limits limits, Pricing pricing)
    : genome(genome), s(limits), pricing(pricing) {
    require(words >= 1 && words <= 65535, "private_words out of range");
    s.memory.resize(words);
    s.touched.resize(words);
    carry = carry_charge(genome, pricing);
    invocation_bound(genome, pricing, limits.lifetime);
}

void Vm::begin(Ports inputs) {
    s.frame.begin(inputs);
    s.regs = {};
    s.root_next = 0;
    s.stack.clear();
}

Byte Vm::resolve(Byte index) const { return s.stack.empty() ? index : s.stack.back().bindings[index]; }

std::size_t& Vm::cursor() { return s.stack.empty() ? s.root_next : s.stack.back().next; }

const Row& Vm::current() const {
    if (s.stack.empty()) {
        return genome.main.at(s.root_next);
    }
    const auto& call = s.stack.back();
    return genome.definitions.at(call.id).rows.at(call.next);
}

void Vm::primitive(Word* executed) {
    // The whole descent belongs to the first admitted leaf. The caller's cursor
    // is its return position, even when multiple calls start on the same leaf.
    while (current().op == Op::Call) {
        ++calls;
        const Row& call = current();
        CallFrame child{call.callee(),
                        0,
                        {resolve(call.x), resolve(call.y), resolve(call.z), resolve(call.fourth())}};
        ++cursor();
        s.stack.push_back(child);
        if (pricing.mode == PriceMode::Invoke) {
            s.invoke_price = sum(s.invoke_price, pricing.price(genome.definitions.at(child.id)));
        }
    }
    const Row& row = current();
    auto& x = s.regs[resolve(row.x)];
    Word y = s.regs[resolve(row.y)], z = s.regs[resolve(row.z)];
    auto next = cursor() + 1;
    switch (row.op) {
    case Op::Imm:
        x = row.k;
        break;
    case Op::Add:
        x = y + z;
        break;
    case Op::Mul:
        x = y * z;
        break;
    case Op::Slt:
        x = std::bit_cast<std::int32_t>(y) < std::bit_cast<std::int32_t>(z);
        break;
    case Op::Ld:
    case Op::St: {
        Word address = row.op == Op::Ld ? y : x;
        if (address >= s.memory.size()) {
            s.frame.stop(Status::Fault);
            return; // preserve the offending leaf and its resolved bindings
        }
        s.touched[address] = true;
        if (row.op == Op::Ld) {
            x = s.memory[address];
        } else {
            s.memory[address] = y;
        }
        break;
    }
    case Op::In:
        x = s.frame.ports[row.k];
        break;
    case Op::Out:
        s.frame.staged = x;
        break;
    case Op::Jnz:
        if (x != 0) {
            next = row.k;
        }
        break;
    case Op::End:
        next = genome.main.size();
        break;
    case Op::Call:
        throw std::logic_error("call descent did not reach a leaf");
    }
    if (executed)
        ++executed[unsigned(row.op)];
    cursor() = next;
    while (!s.stack.empty() && cursor() == genome.definitions.at(s.stack.back().id).rows.size()) {
        s.stack.pop_back();
    }
    if (s.stack.empty() && s.root_next == genome.main.size()) {
        s.frame.close();
    }
}

Status Vm::advance(Count slice) {
    while (s.frame.admit(1, slice)) {
        primitive();
        if (s.frame.status != Status::Active) {
            break;
        }
    }
    return s.frame.status;
}

Count Vm::touched_bytes() const { return 4 * Count(std::ranges::count(s.touched, true)); }

// Look through calls without committing the return cursors or invocation state.
Count Vm::leaf_bill() const {
    std::array<Byte, 8> map{0, 1, 2, 3, 4, 5, 6, 7};
    if (!s.stack.empty())
        std::copy_n(s.stack.back().bindings.begin(), 4, map.begin());
    auto row = current();
    while (row.op == Op::Call) {
        map = {map[row.x], map[row.y], map[row.z], map[row.fourth()]};
        row = genome.definitions.at(row.callee()).rows.front();
    }
    if (row.op != Op::Ld && row.op != Op::St)
        return 1;
    auto address = s.regs[map[row.op == Op::Ld ? row.y : row.x]];
    return address < s.memory.size() && !s.touched[address] ? 1 + Count(s.frame.ports[3]) : 1;
}

Status Vm::advance_market(Count slice, Count& wallet, Word* executed) {
    auto& f = s.frame;
    for (;;) {
        if (f.lifetime_left && f.frame_left && slice) {
            const auto bill = leaf_bill();
            if (bill > wallet) {
                f.stop(Status::CreditLimit);
                break;
            }
            wallet -= bill;
        }
        if (!f.admit(1, slice))
            break;
        primitive(executed);
        if (f.status != Status::Active)
            break;
    }
    return f.status;
}

RingEngine::RingEngine(const Ring& ring, const Wiring& wiring, Limits limits)
    : ring(ring), output_site(wiring.output_site), timing(limits), signals(ring.initial),
      next(signals.size()), input_port(signals.size(), -1) {
    require(output_site < signals.size(), "OUTPUT_SITE");
    for (auto [port, site] : wiring.input_sites) {
        require(port < 4 && site < signals.size() && input_port[site] == -1, "INPUT_WIRING");
        input_port[site] = std::int8_t(port);
    }
}

void RingEngine::begin(Ports inputs) { timing.begin(inputs); }

Status RingEngine::advance(Count slice) {
    const auto n = signals.size();
    if (!timing.admit(n, slice)) {
        return timing.status;
    }
    auto read = [&](std::size_t i) -> Word {
        return input_port[i] < 0 ? signals[i] : timing.ports[input_port[i]] & 1u;
    };
    for (std::size_t i = 0; i < n; ++i) {
        Word index = 4 * read(i == 0 ? n - 1 : i - 1) + 2 * read(i) + read(i + 1 == n ? 0 : i + 1);
        next[i] = (ring.tables[i] >> index) & 1u;
    }
    signals.swap(next);
    timing.staged = signals[output_site];
    timing.close();
    return timing.status;
}

Ports RecallCase::ports(unsigned frame) const {
    const std::array<Ports, 4> schedule{{{a, 0, 0, 0}, {0, b, 0, 0}, {}, {0, 0, q, 1}}};
    return schedule.at(frame);
}

std::optional<bool> RecallCase::score(unsigned frame, const Frame& result) const {
    if (result.status == Status::FrameLimit || result.status == Status::LifetimeLimit ||
        result.status == Status::Fault) {
        return false;
    }
    require(result.status == Status::Complete, "score requires a committed frame");
    if (frame != scoring_frame) {
        return std::nullopt;
    }
    return result.delivered == (q == 0 ? a : b);
}
} // namespace ae
