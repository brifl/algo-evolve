// Included inside the dictionary service. Prefixes are event-sourced checkpoints.
// Rebuild the bank from immutable starts and Philox keys without executing episodes.
using Clock11 = std::chrono::steady_clock;
using Bank11 = std::array<gpu::Program, slots>;

std::span<Byte> log_bytes(Contest &c, Word end) {
    return {reinterpret_cast<Byte *>(c.history), end * sizeof(Turn)};
}

std::string hex_log(std::span<const Byte> bytes) {
    constexpr char digits[] = "0123456789abcdef";
    std::string out(2 * bytes.size(), '0');
    size_t i = 0;
    for (auto b : bytes) {
        out[i++] = digits[b >> 4];
        out[i++] = digits[b & 15];
    }
    return out;
}

std::span<Byte> ledger_bytes(Contest &c, Word end) {
    return {reinterpret_cast<Byte *>(c.ledger), end * sizeof(Ledger)};
}

void decode_log(std::span<Byte> bytes, const std::string &hex) {
    require(hex.size() == 2 * bytes.size(), "prefix length");
    auto digit = [](char x) {
        require((x >= '0' && x <= '9') || (x >= 'a' && x <= 'f'), "prefix encoding");
        return x <= '9' ? x - '0' : x - 'a' + 10;
    };
    for (size_t i = 0; i < bytes.size(); ++i)
        bytes[i] = digit(hex[2 * i]) * 16 + digit(hex[2 * i + 1]);
}

std::string checkpoint_digest(Contest &c, Word n, const std::string &digest, Count seed) {
    auto fields = Json::array({digest, sha256(ledger_bytes(c, n)), c.input.work_mask, c.input.id,
                               c.input.target, seed, n});
    if (c.input.tournament)
        fields.push_back(c.input.tournament);
    auto binding = fields.dump();
    return sha256({reinterpret_cast<const Byte *>(binding.data()), binding.size()});
}

void load_prefix(Contest &c, const Json &src, Word n, Count seed) {
    if (!n)
        return;
    auto bytes = log_bytes(c, n);
    decode_log(bytes, src.at("history").get_ref<const std::string &>());
    auto digest = sha256(bytes);
    require(digest == src.at("digest").get<std::string>(), "corrupt contest prefix");
    if (c.input.priced) {
        decode_log(ledger_bytes(c, n), src.at("ledger").get_ref<const std::string &>());
        require(checkpoint_digest(c, n, digest, seed) == src.at("checkpoint").get<std::string>(),
                "corrupt cost checkpoint");
    }
}

// Material on changed edges only. Receipts give the full path, including copies.
void ancestry(Json &choice, const Contest &c, const Bank11 *banks) {
    Word s = choice.at("slot").get<Word>();
    Json edits = Json::array();
    for (Word g = choice.at("g").get<Word>(); g; --g) {
        auto &r = c.history[g - 1].records[s];
        if (!(r.flags & unchanged))
            edits.push_back({{"g", g}, {"slot", s}, {"program", assembly(unpack(banks[g][s]))}});
        s = r.parent;
    }
    std::reverse(edits.begin(), edits.end());
    choice["origin"] = s;
    choice["edits"] = std::move(edits);
}

void retain(Json &out, const char *key, const gpu::Program &p, const gpu::Program &prior, Word g,
            Word s) {
    auto genome = unpack(p);
    out[key] = {{"g", g},
                {"slot", s},
                {"program", assembly(genome)},
                {"sha256", material_hash(genome)},
                {"prior", assembly(unpack(prior))}};
}

// Independently regenerate all mutation draws and compare complete receipts, including
// local operand and failed edit paths. The Python reader separately checks rankings,
// tournaments, ancestry and the stopped counter directly from this binary archive.
void reconstruct(Contest &c, Settings cfg, Word end, std::span<gpu::Program> bank, const Json &src,
                 Json &out, Bank11 &prior, Bank11 *banks) {
    World &w = c.w;
    w.id = c.input.id;
    cfg.four = c.input.tournament == 4;
    Bank11 next, next_prior;
    const auto start = pack(assemble(src.at("start")), {});
    const auto founder = src.contains("marked") ? pack(assemble(src.at("marked")), {}) : start;
    for (; cfg.generation < end; ++cfg.generation) {
        auto g = cfg.generation;
        auto &t = c.history[g];
        if (banks)
            std::copy(bank.begin(), bank.end(), banks[g].begin());
        prioritize(w, cfg, slots);
        require(t.priority_draws == w.priority_draws && t.priority_draws != UINT32_MAX,
                "priority cursor");
        Word best = 0;
        for (Word s = 0; s < slots; ++s) {
            auto &r = t.records[s];
            require(r.material == fingerprint(bank[s]) && r.bytes == lab::genome_bytes(bank[s]) &&
                        r.priority == w.priority[s],
                    "scored bank or permutation mismatch");
            w.ranks[s] = {r.present, r.absent, r.complete, r.expense, r.bytes, true};
            int cmp = compare(w.ranks[s], w.ranks[best]);
            if (cmp < 0 || (!cmp && r.priority < w.priority[best]))
                best = s;
            if (g && r.present == 24 && r.absent == 24 && r.complete == selection &&
                !out.contains("first") && !identical(bank[s], start) &&
                !identical(bank[s], founder))
                retain(out, "first", bank[s], prior[s], g, s);
        }
        if (g + 1 == turns) {
            retain(out, "final", bank[best], prior[best], g, best);
            break;
        }
        for (Word s = 0; s < slots; ++s) {
            lab::Scratch scratch{};
            breed(w, bank.data(), next[s], scratch, cfg, s, slots, c.input.neutral);
            auto &birth = w.births[s];
            auto &r = t.records[s];
            Record expected = r;
            edge(expected, birth, bank[birth.receipt.parent], next[s], c.input.target);
            require(birth.receipt.result != Result::DrawLimit &&
                        !std::memcmp(&expected, &r, sizeof(r)),
                    "birth receipt or child mismatch");
            if (banks)
                require(c.ledger[g].slots[s].same_main == same_main(bank[r.parent], next[s]),
                        "main continuity mismatch");
            next_prior[s] = (r.flags & unchanged) ? prior[r.parent] : bank[r.parent];
            if (r.flags & exact)
                require(material_hash(unpack(next[s])) ==
                            src.at("target_sha256").get<std::string>(),
                        "target collision");
        }
        std::copy(next.begin(), next.end(), bank.begin());
        prior = next_prior;
    }
}

// Export only parents that received a proposal while the main mark was live.
// Recompute access on the reconstructed bytes without consuming any stream.
Json tournament_profiles(const Contest &c, const Bank11 *banks, Word end) {
    Json parents = Json::object();
    auto mask = 1ull << 63;
    for (Word g = 0; g < end && g + 1 < turns && mask; ++g) {
        const auto &t = c.history[g];
        u64 seen = 0;
        for (Word s = 1; s < slots; ++s) {
            auto slot = t.records[s].parent;
            auto bit = 1ull << slot;
            if (!(mask & bit) || (seen & bit))
                continue;
            seen |= bit;
            const auto &p = banks[g][slot];
            require(same_main(p, banks[0][63]), "discontinuous tournament parent");
            auto key = std::to_string(t.records[slot].material);
            if (parents.contains(key))
                continue;
            lab::Scratch scratch{};
            Program dest{};
            Proposal e{};
            Json counts = Json::array();
            for (int op = 1; op <= 6; ++op)
                counts.push_back(sites(p, Edit(op), dest, scratch, -1, e));
            parents[key] = {{"program", assembly(unpack(p))}, {"sites", counts}};
        }
        mask = c.ledger[g].main;
    }
    return parents;
}

Json contest(const Json &q, const Json &physical) {
    static_assert(std::endian::native == std::endian::little);
    const auto &input = q.at("worlds");
    require(input.is_array() && !input.empty() && input.size() <= 24, "contest width");
    Word begin = natural(q.at("begin"), turns), end = natural(q.at("end"), turns);
    Settings cfg{natural(q.at("seed")),
                 0,
                 Word(natural(q.at("slice"), 4096)),
                 256,
                 4096,
                 true,
                 true,
                 false,
                 true,
                 true,
                 true,
                 true};
    require(begin <= end && end && cfg.slice, "contest bounds");
    std::vector<Contest> worlds(input.size());
    std::vector<Bank11> prior(input.size());
    bool priced = q.value("pricing", false);
    const bool snapshots = q.value("engineering_snapshots", false);
    require(!snapshots || (priced && begin == 0 && input.size() <= 2 &&
                           physical.at("backend") != "cuda"), "scalar snapshot fixture only");
    std::vector<Bank11> banks(priced ? input.size() * turns : 0);
    std::vector<gpu::Program> initial(slots * input.size());
    Json report = {{"worlds", Json::array()}};
    for (size_t i = 0; i < input.size(); ++i) {
        const auto &src = input[i];
        auto &c = worlds[i];
        auto &x = c.input;
        auto bank = std::span(initial).subspan(i * slots, slots);
        std::fill(bank.begin(), bank.end(), pack(assemble(src.at("start")), {}));
        if (src.contains("marked")) {
            bank.back() = pack(assemble(src.at("marked")), {});
            x.initial.marked = x.initial.family = 1ull << 63;
        }
        x.target = natural(src.at("target"));
        x.id = natural(src.at("id"), UINT32_MAX);
        x.neutral = src.at("neutral").get<bool>();
        if (priced) {
            auto mode = src.at("schedule").get<std::string>();
            require(!x.neutral && (mode == "FF" || mode == "FW" || mode == "WF" || mode == "WW"),
                    "expense schedule");
            x.priced = 1;
            x.work_mask = (mode[0] == 'W') + 2 * (mode[1] == 'W');
            x.initial_main = x.initial.marked;
            for (auto slot : {0u, slots - 1})
                for (Word j = 0; j < bank[slot].main_length; ++j)
                    require(bank[slot].main[j].op != Op::Call, "supplied main calls a definition");
        }
        if (src.contains("tournament")) {
            x.tournament = natural(src.at("tournament"), 4);
            require(priced && !x.work_mask && src.contains("marked") &&
                        (x.tournament == 2 || x.tournament == 4),
                    "tournament requires FF and width two or four");
        }
        Json choices = Json::object();
        load_prefix(c, src, begin, cfg.seed);
        std::copy(bank.begin(), bank.end(), prior[i].begin());
        reconstruct(c, cfg, begin, bank, src, choices, prior[i],
                    priced ? &banks[i * turns] : nullptr);
        if (begin) {
            x.initial = c.history[begin - 1].after;
            if (priced)
                x.initial_main = c.ledger[begin - 1].main;
        }
        report["worlds"].push_back(std::move(choices));
        for (Word g = begin; g < end; ++g) {
            auto &panel = src.at("panels").at(g);
            require(panel.size() == selection, "contest trace count");
            for (Word e = 0; e < selection; ++e) {
                x.panels[g][e] = decode_trace(panel[e]);
                if (priced) {
                    auto &trace = x.panels[g][e];
                    Word present = 0, absent = 0;
                    for (Word f = 0; f < trace.length; ++f)
                        if (!trace.ports[f][0])
                            trace.answers[f] ? ++present : ++absent;
                    require(trace.length == 6 && present == 2 && absent == 2, "cost trace bounds");
                }
            }
        }
    }
    cfg.generation = begin;
    if (begin < end) {
#ifdef AE_CUDA
        if (physical.at("backend") == "cuda") {
            auto layout = device_layout(slots, selection, 16, 0, 0);
            layout.dictionary = layout.world_bytes;
            layout.world_bytes = aligned(sum(layout.world_bytes, sizeof(Contest)), 256);
            DeviceBatch b(layout, input.size(), physical.at("batch_cap"),
                          physical.at("vram_ceiling_bytes"),
                          physical.at("external_headroom_bytes"));
            require(b.worlds() == input.size(), "contest width not admitted");
            report["device"] = b.compete(worlds, initial, cfg, end);
        } else
#endif
            for (size_t i = 0; i < input.size(); ++i) {
                auto &c = worlds[i];
                auto &w = c.w;
                Bank11 bank, next;
                std::copy_n(initial.data() + i * slots, slots, bank.begin());
                Track track = c.input.initial;
                auto settings = cfg;
                settings.four = c.input.tournament == 4;
                Json states;
                for (Word g = begin; g < end; ++g) {
                    if (snapshots) {
                        Json snapshot = Json::array();
                        for (const auto &p : bank)
                            snapshot.push_back(material_hash(unpack(p)));
                        report["worlds"][i]["snapshots"].push_back(std::move(snapshot));
                    }
                    settings.generation = g;
                    settings.breed = g + 1 < turns;
                    std::copy_n(c.input.panels[g], selection, w.panel);
                    scalar(w, bank, next, selection, settings, states, false, c.input.neutral,
                           work_only(c.input, g));
                    for (Word s = 0; s < slots; ++s)
                        record_slot(c, settings, s, bank.data(), next.data());
                    auto &t = c.history[g];
                    t.priority_draws = w.priority_draws;
                    advance_track(t, track, g);
                    advance_main(c, g, begin);
                    track = t.after;
                    bank.swap(next);
                }
            }
    }
    auto start = Clock11::now();
    for (size_t i = 0; i < input.size(); ++i) {
        auto &out = report["worlds"][i];
        auto &c = worlds[i];
        auto paths = priced ? &banks[i * turns] : nullptr;
        reconstruct(c, cfg, end, std::span(initial).subspan(i * slots, slots), input[i], out,
                    prior[i], paths);
        auto bytes = log_bytes(c, end);
        out["digest"] = sha256(bytes);
        out["history"] = hex_log(bytes);
        if (priced) {
            out["ledger"] = hex_log(ledger_bytes(c, end));
            if (c.input.tournament)
                out["profiles"] = tournament_profiles(c, paths, end);
            out["checkpoint"] =
                checkpoint_digest(c, end, out.at("digest").get<std::string>(), cfg.seed);
            for (auto key : {"first", "final"})
                if (out.contains(key))
                    ancestry(out[key], c, paths);
        }
    }
    report["reconstruct_ns"] =
        std::chrono::duration_cast<std::chrono::nanoseconds>(Clock11::now() - start).count();
    return report;
}
