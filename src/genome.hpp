#pragma once

#include "data.hpp"
#include "machine.hpp"
#include <map>
#include <optional>

namespace ae {
using Body = std::vector<Row>;

struct Definition {
    Body rows;
    unsigned tier{}, expanded{};
};

struct Genome {
    Body main;
    std::map<Byte, Definition> definitions;
};

Json assembly(const Row& row);
Json assembly(const Genome& genome);
Genome assemble(const Json& material);
void validate_graph(Genome& genome);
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
