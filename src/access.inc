// Archive-only operations in the scalar dictionary service. No rank or tournament calls.
Proposal recorded_edit(const Record& r) {
    require(r.kind <= u32(Edit::Elite) && (r.body == UINT32_MAX || r.body < 8) &&
                r.pos <= 64 && (r.row & 255) <= u32(Op::Call),
            "invalid edit receipt");
    Proposal e{Edit(r.kind), r.body == UINT32_MAX ? -1 : int(r.body), int(r.pos)};
    e.row = {Op(r.row & 255), Byte(r.row >> 8), Byte(r.row >> 16), Byte(r.row >> 24), r.k};
    require(e.row.op != Op::Call || e.row.k >> 8 < 8, "invalid callee");
    return e;
}

Json replay_edits(const Json& q) {
    static_assert(std::endian::native == std::endian::little);
    const auto& record = q.at("record");
    const bool final_bank = q.value("final_bank", false);
    const bool lineage = q.value("lineage", false);
    require(!lineage || !final_bank, "choose one replay export");
    Contest c{};
    decode_log(log_bytes(c, turns), record.at("history").get_ref<const std::string&>());
    decode_log(ledger_bytes(c, turns), record.at("ledger").get_ref<const std::string&>());
    const auto start = pack(assemble(q.at("start")), {});
    const auto marked = q.contains("marked") ? pack(assemble(q.at("marked")), {}) : start;
    Bank11 bank, next, previous, next_previous;
    bank.fill(start);
    bank.back() = marked;
    // References 0 and 1 denote the supplied materials. Copies reuse their
    // parent's reference across slots. Only changed edges export bytes.
    std::array<Word, slots> refs{}, next_refs{};
    refs.back() = 1;
    Json generations = Json::array(), changed = Json::array();
    previous = bank;
    u64 family = q.contains("marked") ? 1ull << 63 : 0, exact_mask = family, main = family;
    Json parents = Json::array();
    Word rejected = 0, saved = 0;
    // Include intermediate material on both sealed paths in the byte checks.
    std::array<std::vector<const Json*>, turns> saved_edits;
    for (auto key : {"final", "first"})
        if (record.contains(key)) {
            const auto& choice = record.at(key);
            natural(choice.at("g"), turns - 1);
            for (auto& edit : choice.at("edits"))
                saved_edits[natural(edit.at("g"), turns - 1)].push_back(&edit);
        }
    auto verify = [&](const Program& p, const Json& program) {
        require(identical(p, pack(assemble(program), {})), "saved material mismatch");
        ++saved;
    };
    for (Word g = 0; g < turns; ++g) {
        if (lineage)
            generations.push_back(refs);
        const auto& t = c.history[g];
        const auto& l = c.ledger[g];
        for (auto edit : saved_edits[g])
            verify(bank[natural(edit->at("slot"), 63)], edit->at("program"));
        for (auto key : {"final", "first"})
            if (record.contains(key) && record.at(key).at("g") == g) {
                const auto& choice = record.at(key);
                Word s = natural(choice.at("slot"), 63);
                verify(bank[s], choice.at("program"));
                verify(previous[s], choice.at("prior"));
            }
        u64 f = 0, m = 0, x = 0;
        for (Word s = 0; s < slots; ++s) {
            const auto& r = t.records[s];
            require(fingerprint(bank[s]) == r.material && lab::genome_bytes(bank[s]) == r.bytes,
                    "scored material mismatch");
            if (g + 1 == turns)
                continue;
            require(r.parent < slots, "parent slot");
            auto& p = bank[r.parent];
            auto& child = next[s];
            child = p;
            lab::Scratch scratch{};
            auto result = lab::apply(child, recorded_edit(r), scratch, {});
            require(u32(result) == r.result && (result == Result::Elite) == !s, "edit outcome");
            if (result != Result::Applied) {
                child = p;
                rejected += result != Result::Elite && result != Result::Copy;
            }
            bool same = identical(p, child), body = same_main(p, child);
            require(fingerprint(child) == r.child && same == bool(r.flags & unchanged) &&
                        body == l.slots[s].same_main,
                    "child or identity mismatch");
            if (lineage) {
                next_refs[s] = refs[r.parent];
                if (!same) {
                    next_refs[s] = Word(changed.size()) + 2;
                    changed.push_back(hex_log(encode(unpack(child))));
                }
            }
            next_previous[s] = same ? previous[r.parent] : p;
            u64 from = 1ull << r.parent, to = 1ull << s;
            if (family & from)
                f |= to;
            if ((exact_mask & from) && same)
                x |= to;
            if (main & from) {
                if (body)
                    m |= to;
                if (s && !final_bank && !lineage)
                    parents.push_back({g, s, bool(exact_mask & from), assembly(unpack(p))});
            }
        }
        if (g + 1 < turns) {
            bank = next;
            if (lineage)
                refs = next_refs;
            previous = next_previous;
            family = f;
            main = m;
            exact_mask = x;
        }
        require(family == t.after.family && main == l.main && exact_mask == t.after.marked &&
                    !(exact_mask & ~main) && !(main & ~family),
                "archive continuity masks");
    }
    if (lineage)
        return {{"refs", std::move(generations)}, {"changed", std::move(changed)},
                {"rejected", rejected}, {"verified_materials", saved}};
    if (final_bank) {
        Json programs = Json::array();
        for (const auto& p : bank)
            programs.push_back(assembly(unpack(p)));
        return {{"bank", std::move(programs)}, {"verified_materials", saved}};
    }
    return {{"parents", parents}, {"rejected", rejected}, {"verified_materials", saved}};
}

// Count each eligible position once. For a generated row use the policy's
// structural witness, then validate the requested concrete substitutions too.
Json edit_access(const Json& q) {
    const auto parent = pack(assemble(q.at("program")), {});
    Program dest{};
    lab::Scratch scratch{};
    Json counts = Json::object(), probes = Json::array();
    for (int i = 1; i <= 6; ++i) {
        auto op = Edit(i);
        Proposal e;
        counts[edit_name(op)] = sites(parent, op, dest, scratch, -1, e);
    }
    for (const auto& probe : q.at("probes")) {
        Word pos = natural(probe.at("pos"), parent.main_length);
        auto op = probe.at("replace").get<bool>() ? Edit::Replace : Edit::Insert;
        Proposal e{op, -1, int(pos)};
        e.row = {Op::In, 4, 0, 0, Word(natural(probe.at("port"), 3))};
        dest = parent;
        require(lab::apply(dest, e, scratch, {}) == Result::Applied, "ineligible probe");
        probes.push_back(assembly(unpack(dest)));
    }
    return {{"counts", counts}, {"probes", probes}};
}
