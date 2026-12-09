#include "genome.hpp"

#include <algorithm>
#include <string_view>

namespace ae {
namespace {
struct Instruction {
    std::string_view name, operands;
};

constexpr Instruction instructions[] = {{"IMM", "xk"}, {"ADD", "xyz"}, {"MUL", "xyz"},   {"SLT", "xyz"},
                                        {"LD", "xy"},  {"ST", "xy"},   {"IN", "xk"},     {"OUT", "x"},
                                        {"JNZ", "xk"}, {"END", ""},    {"CALL", "ixyzp"}};

Body read_body(const Json& rows, bool main) {
    require(rows.is_array() && rows.size() >= (main ? 1u : 2u) && rows.size() <= (main ? 64u : 8u),
            "BODY_LENGTH");
    Body body;
    for (const auto& asm_row : rows) {
        require(asm_row.is_array() && !asm_row.empty(), "INVALID_ROW");
        auto spec =
            std::ranges::find(instructions, asm_row.at(0).get<std::string>(), &Instruction::name);
        require(spec != std::end(instructions), "UNKNOWN_OPCODE");
        Row row{Op(spec - instructions)};
        require(main || row.op <= Op::St || row.op == Op::Call, "DEFINITION_OPCODE");
        require(asm_row.size() == spec->operands.size() + 1, "OPERAND_COUNT");
        unsigned operand = 1;
        for (char field : spec->operands) {
            const auto& value = asm_row.at(operand++);
            auto reg = [&] { return Byte(natural(value, main ? 7 : 3)); };
            switch (field) {
            case 'x':
                row.x = reg();
                break;
            case 'y':
                row.y = reg();
                break;
            case 'z':
                row.z = reg();
                break;
            case 'p':
                row.k |= reg();
                break;
            case 'i':
                row.k = Word(natural(value, 7)) << 8;
                break;
            case 'k':
                row.k = Word(natural(value, UINT32_MAX));
                break;
            }
        }
        require(row.op != Op::In || row.k < 4, "PORT_INDEX");
        require(row.op != Op::Jnz || row.k <= rows.size(), "BRANCH_TARGET");
        body.push_back(row);
    }
    return body;
}

// A nonzero tier is a memoized, complete result. Inspect even unreachable definitions.
void measure(Genome& genome, Byte id, std::array<bool, 8>& visiting) {
    auto it = genome.definitions.find(id);
    require(it != genome.definitions.end(), "MISSING_DEFINITION");
    auto& def = it->second;
    if (def.tier) {
        return;
    }
    require(!visiting[id], "CALL_CYCLE");
    visiting[id] = true;
    unsigned tier = 1, expanded = 0;
    for (const Row& row : def.rows) {
        if (row.op == Op::Call) {
            measure(genome, row.callee(), visiting);
            const auto& child = genome.definitions.at(row.callee());
            tier = std::max(tier, child.tier + 1);
            expanded += child.expanded;
        } else {
            ++expanded;
        }
    }
    require(tier <= 3 && expanded <= 64, "DEFINITION_LIMIT");
    def.tier = tier;
    def.expanded = expanded;
    visiting[id] = false;
}

void append_le(Bytes& out, Word value, unsigned width) {
    for (unsigned i = 0; i < width; ++i) {
        out.push_back(Byte(value));
        value >>= 8;
    }
}

void append_rows(Bytes& out, const Body& body) {
    for (const Row& row : body) {
        out.insert(out.end(), {Byte(row.op), row.x, row.y, row.z});
        append_le(out, row.k, 4);
    }
}
} // namespace

Json assembly(const Row& row) {
    const auto& spec = instructions[unsigned(row.op)];
    Json out = Json::array({spec.name});
    for (char f : spec.operands) {
        switch (f) {
        case 'x':
            out.push_back(row.x);
            break;
        case 'y':
            out.push_back(row.y);
            break;
        case 'z':
            out.push_back(row.z);
            break;
        case 'p':
            out.push_back(row.fourth());
            break;
        case 'i':
            out.push_back(row.callee());
            break;
        case 'k':
            out.push_back(row.k);
            break;
        }
    }
    return out;
}

Json assembly(const Genome& g) {
    Json out = {{"main", Json::array()}, {"definitions", Json::object()}};
    for (auto& r : g.main) {
        out["main"].push_back(assembly(r));
    }
    for (auto& [id, d] : g.definitions) {
        auto& body = out["definitions"][std::to_string(id)];
        for (auto& r : d.rows) {
            body.push_back(assembly(r));
        }
    }
    return out;
}

Genome assemble(const Json& material) {
    Genome genome;
    genome.main = read_body(material.at("main"), true);
    const auto& defs = material.at("definitions");
    require(defs.is_object() && defs.size() <= 8, "DEFINITION_COUNT");
    for (const auto& [name, rows] : defs.items()) {
        require(name.size() == 1 && name[0] >= '0' && name[0] <= '7', "DEFINITION_ID");
        genome.definitions.emplace(Byte(name[0] - '0'), Definition{read_body(rows, false)});
    }
    validate_graph(genome);
    return genome;
}

void validate_graph(Genome& genome) {
    std::array<bool, 8> visiting{};
    for (auto& [id, def] : genome.definitions) {
        def.tier = 0;
    }
    for (const auto& [id, def] : genome.definitions) {
        measure(genome, id, visiting);
    }
    for (const Row& row : genome.main) {
        require(row.op != Op::Call || genome.definitions.contains(row.callee()), "MISSING_DEFINITION");
    }
}

Bytes encode(const Genome& genome) {
    Bytes out;
    append_le(out, Word(genome.main.size()), 2);
    append_le(out, Word(genome.definitions.size()), 2);
    append_rows(out, genome.main);
    for (const auto& [id, def] : genome.definitions) {
        out.insert(out.end(), {id, Byte(def.rows.size()), 0, 0});
        append_rows(out, def.rows);
    }
    return out;
}

Count surcharge(unsigned expanded, Count preferred, Count scale) {
    if (scale == 0 || preferred >= expanded) {
        return 0;
    }
    Count exponent = expanded - preferred;
    require(exponent <= 64, "surcharge exponent overflow");
    return product(scale, exponent == 64 ? max_count : (Count{1} << exponent) - 1);
}

Count Pricing::price(const Definition& def) const {
    if (mode == PriceMode::Off) {
        return 0;
    }
    return surcharge(def.expanded, preferred.at(def.tier - 1), scale.at(def.tier - 1));
}

Count carry_charge(const Genome& genome, const Pricing& pricing) {
    Count total = 0;
    if (pricing.mode == PriceMode::Carry) {
        for (const auto& [id, def] : genome.definitions) {
            total = sum(total, pricing.price(def));
        }
    }
    return total;
}

Count invocation_bound(const Genome& genome, const Pricing& pricing, Count work) {
    if (pricing.mode != PriceMode::Invoke) {
        return 0;
    }
    // One primitive can enter at most one definition of each tier.
    std::array<Count, 3> peak{};
    for (const auto& [id, def] : genome.definitions) {
        auto& by_tier = peak.at(def.tier - 1);
        by_tier = std::max(by_tier, pricing.price(def));
    }
    return product(work, sum(peak[0], sum(peak[1], peak[2])));
}

Ring read_ring(const Json& material, Word max_length, const Wiring& wiring) {
    const auto& tables = material.at("tables");
    const auto& initial = material.at("initial");
    require(tables.is_array() && tables.size() >= 3 && tables.size() <= max_length, "RING_LENGTH");
    require(initial.is_array() && initial.size() == tables.size(), "RING_INITIAL_LENGTH");
    Json inputs = Json::object();
    for (auto [port, site] : wiring.input_sites) {
        require(port < 4 && site < tables.size(), "INPUT_SITE");
        inputs[std::to_string(port)] = site;
    }
    require(wiring.output_site < tables.size(), "OUTPUT_SITE");
    require(!material.contains("input_sites") || material.at("input_sites") == inputs, "INPUT_WIRING");
    require(!material.contains("output_site") || material.at("output_site") == wiring.output_site,
            "OUTPUT_WIRING");
    Ring ring;
    for (const auto& t : tables) {
        ring.tables.push_back(Byte(natural(t, 255)));
    }
    for (const auto& b : initial) {
        ring.initial.push_back(Byte(natural(b, 1)));
    }
    return ring;
}

Bytes encode(const Ring& ring) {
    Bytes out;
    append_le(out, Word(ring.tables.size()), 4);
    for (std::size_t i = 0; i < ring.tables.size(); ++i) {
        out.insert(out.end(), {ring.tables[i], ring.initial[i]});
    }
    return out;
}
} // namespace ae
