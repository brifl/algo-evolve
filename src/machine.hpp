#pragma once
#include <cstdint>

namespace ae {
// The canonical eight-byte row and the frontier status have identical numeric
// meanings in both interpreters. Each backend implements the transition itself.
enum class Op : std::uint8_t { Imm, Add, Mul, Slt, Ld, St, In, Out, Jnz, End, Call };

struct Row {
    Op op{};
    std::uint8_t x{}, y{}, z{};
    std::uint32_t k{};

    std::uint8_t callee() const { return std::uint8_t(k >> 8); }

    std::uint8_t fourth() const { return std::uint8_t(k); }
};

static_assert(sizeof(Row) == 8);
enum class Status : std::uint8_t {
    Pending,
    Active,
    Yield,
    Complete,
    LifetimeLimit,
    FrameLimit,
    Fault,
    CreditLimit
};
} // namespace ae
