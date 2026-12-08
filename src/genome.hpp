#pragma once

#include "data.hpp"
#include <map>
#include <optional>

namespace ae {
enum class Op : Byte { Imm, Add, Mul, Slt, Ld, St, In, Out, Jnz, End, Call };

struct Row {
    Op op{};
    Byte x{}, y{}, z{};
    Word k{};

    Byte callee() const { return Byte(k >> 8); }

    Byte fourth() const { return Byte(k); }
};

using Body = std::vector<Row>;

struct Definition {
    Body rows;
    unsigned tier{}, expanded{};
};

struct Genome {
    Body main;
    std::map<Byte, Definition> definitions;
};

Genome assemble(const Json& material);
Bytes encode(const Genome& genome);

enum class PriceMode { Off, Carry, Invoke };

struct Pricing {
    PriceMode mode = PriceMode::Off;
    // Index zero denotes tier one.
    std::array<Count, 3> scale{}, preferred{};
    Count price(const Definition& def) const;
};

Count surcharge(unsigned expanded, Count preferred, Count scale);
Count carry_charge(const Genome& genome, const Pricing& pricing);
Count invocation_bound(const Genome& genome, const Pricing& pricing, Count work);

struct Ring {
    Bytes tables, initial;
};

struct Wiring {
    std::map<unsigned, Word> input_sites;
    Word output_site;
};

inline const Wiring recall_wiring{{{0, 0}, {1, 4}, {2, 2}}, 2};
Ring read_ring(const Json& material, Word max_length, const Wiring& wiring);
Bytes encode(const Ring& ring);
} // namespace ae
