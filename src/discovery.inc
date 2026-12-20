// A discovery window scores N parents and returns the unscored Nth offspring.
// Its stream key is (seed, pair, absolute round, destination, domain).
Word channel_version(const Json& request) {
    auto version = natural(request.value("channel_version", 1), 3);
    require(version > 0, "unknown channel version");
    return version;
}

// Private association oracle. Only original port words reach the interpreter.
struct Associations {
    struct Entry {
        Word key{}, value{};
        bool written{};
    } entries[2];
    Word size{};

    Entry& access(Word key) {
        for (Word i = 0; i < size; ++i)
            if (entries[i].key == key)
                return entries[i];
        require(size < 2, "third external label");
        entries[size].key = key;
        return entries[size++];
    }
};

Trace channel_trace(const Json& item, bool zero, bool twin = false, bool association = false) {
    auto t = decode_trace(item);
    require(t.length == 6 || t.length == 7, "channel frames");
    Word words[16]{}, present = 0, absent = 0;
    Associations keys{};
    for (Word f = 0; f < t.length; ++f) {
        auto p = t.ports[f];
        require(p[0] <= 1 && (association || p[1] < 16) && p[3] == t.ports[0][3] &&
                    (p[3] == 1 || p[3] == 64),
                "channel port");
        auto& value = association ? keys.access(p[1]).value : words[p[1]];
        if (p[0]) {
            require((zero || p[2]) && item.at("answers")[f].is_null(), "write");
            value = p[2];
        } else {
            require(!p[2] && value == t.answers[f], "read oracle");
            t.answers[f] ? ++present : ++absent;
        }
    }
    if (zero)
        require(twin ? present + absent == 5 : present + absent == 4 && present && absent,
                "channel v2 queries");
    else
        require(present == 3 && absent == 1, "channel queries");
    return t;
}

// Answer value determines rank. Only the history tells whether a zero was written.
Json assessment_row(const World& w, Word s, Word count, const Program& p, Json calls, Word version) {
    bool zero = version >= 2;
    Word faults = 0, false_hits = 0, lost_rereads = 0, stale = 0;
    Word present = 0, absent = 0, complete = 0, work = 0, bill = 0, touches = 0;
    std::array<Word, 3> hits{}, offered{};
    std::vector<Word> evidence;
    Word passes = 0;
    Json failure = nullptr;
    for (Word i = 0; i < count; ++i) {
        auto& t = w.trials[s][i];
        auto& trace = w.panel[i];
        work += t.work;
        bill += checked_bill(trace, t);
        touches += std::popcount(t.mask);
        present += t.present;
        absent += t.absent;
        bool ok = t.status == Status::Complete && t.completed == trace.length;
        complete += ok;
        if (zero) {
            Word written = 0, q = 0;
            Associations keys{};
            bool previous_hit = false;
            Word previous_key = 0;
            faults += t.status == Status::Fault;
            evidence.insert(evidence.end(), {u32(t.status), t.completed, t.valid, t.mask,
                                             t.work, t.left});
            for (Word f = 0; f < trace.length; ++f) {
                auto port = trace.ports[f];
                bool known;
                if (version == 3) {
                    auto& entry = keys.access(port[1]);
                    known = entry.written;
                    entry.written |= port[0] != 0;
                } else {
                    Word bit = 1u << port[1];
                    known = written & bit;
                    if (port[0])
                        written |= bit;
                }
                if (port[0]) {
                    previous_hit = false;
                    continue;
                }
                Word k = trace.answers[f] ? 0 : known ? 1 : 2;
                bool valid = t.valid & (1u << q);
                bool correct = valid && t.outputs[q] == trace.answers[f];
                if (version == 3) {
                    false_hits += k == 2 && trace.ports[0][0] && valid && !correct;
                    lost_rereads += previous_hit && previous_key == port[1] && !correct;
                    stale += k == 1 && valid && !correct;
                    previous_hit = k == 0 && correct;
                    previous_key = port[1];
                }
                ++offered[k];
                hits[k] += correct;
                ok &= correct;
                evidence.push_back(valid ? t.outputs[q] : 0);
                ++q;
            }
            require(hits[0] == present && hits[1] + hits[2] == absent, "semantic count mismatch");
            passes |= Word(ok) << i;
        } else {
            ok &= t.present == 3 && t.absent == 1;
        }
        if (failure.is_null() && !ok)
            failure = {i, label(t.status), t.completed, t.valid, t.outputs[0], t.outputs[1],
                       t.outputs[2], t.outputs[3], t.work, trace.opening - t.left};
    }
    auto& first = w.trials[s][0];
    Json result = {{"sha256", material_hash(unpack(p))},
            {"present", present},
            {"absent", absent},
            {"complete", complete},
            {"work", work},
            {"bill", bill},
            {"touches", touches},
            {"calls", calls},
            {"failure", failure},
            {"bytes", lab::genome_bytes(p)},
            {"probe",
             {u32(first.status), first.completed, first.valid, first.outputs[0], first.outputs[1],
              first.outputs[2], first.outputs[3]}}};
    if (zero) {
        result["hits"] = hits;
        result["offered"] = offered;
        result["passes"] = passes;
        result["trials"] = sha256({reinterpret_cast<const Byte*>(evidence.data()),
                                   evidence.size() * sizeof(Word)});
    }
    if (version == 3) {
        result["faults"] = faults;
        result["false_hits"] = false_hits;
        result["lost_rereads"] = lost_rereads;
        result["zero_substitutions"] = stale;
    }
    return result;
}

// Verify the actual elite, intermediate T2 and final T4 winners independently
// of the device comparator. The window verifier also regenerates every draw.
void verify_order(const Turn& turn, Ordering order, Word nonzero) {
    require(nonzero && nonzero < 48, "selection denominators");
    std::array<int, 7> keys[slots];
    Word elite = 0;
    for (Word s = 0; s < slots; ++s) {
        const auto& r = turn.records[s];
        int p = r.present, z = r.absent, n = nonzero;
        int first = order == Ordering::TotalAccuracy ? p + z : std::min(p * (48 - n), z * n);
        bool covered = p && z;
        keys[s] = {-first, -p - z, -int(r.complete), !covered, covered ? int(r.expense) : 0,
                   covered ? int(r.bytes) : 0, int(r.priority)};
        if (keys[s] < keys[elite])
            elite = s;
    }
    require(turn.records[0].parent == elite, "selection elite");
    auto best = [&](Word x, Word y) {
        require(x < slots && y < slots, "selection draw");
        return keys[x] < keys[y] ? x : y;
    };
    for (Word s = 1; s < slots; ++s) {
        const auto& r = turn.records[s];
        auto first = best(r.left, r.right);
        auto second = best(r.reserved & 63, (r.reserved >> 6) & 63);
        require(first == (r.reserved >> 12) && r.parent == best(first, second), "selection winner");
    }
}

// Independently regenerate every priority and birth from the recorded ranks,
// reconstruct rank from the trial ledger and compare the complete live bank.
Json verify_window(Contest& c, Settings cfg, Word n, std::span<const Program> start,
                   std::span<const Program> live, Word version, Word arm) {
    const bool zero = version >= 2;
    Count completed = 0, faults = 0;
    Bank11 bank, next;
    std::copy(start.begin(), start.end(), bank.begin());
    auto& w = c.w;
    w.id = c.input.id;
    Count changed = 0, rejected = 0, work = 0, bill = 0, perfect = 0;
    Bytes parents;
    for (Word g = 0; g < n; ++g) {
        cfg.generation = cfg.base + g;
        auto& t = c.history[g];
        Word maxima[selection]{}, nonzero = 0;
        if (zero) {
            for (Word i = 0; i < selection; ++i) {
                auto& trace = c.input.panels[g][i];
                for (Word f = 0; f < trace.length; ++f)
                    maxima[i] += !trace.ports[f][0] && trace.answers[f];
                nonzero += maxima[i];
            }
        } else
            nonzero = 36;
        prioritize(w, cfg, slots);
        require(t.priority_draws == w.priority_draws && t.priority_draws != UINT32_MAX, "priority");
        for (Word s = 0; s < slots; ++s) {
            auto& r = t.records[s];
            Rank rank{};
            rank.bytes = lab::genome_bytes(bank[s]);
            rank.deferred = true;
            rank.ordering = cfg.ordering;
            rank.offered_nonzero = nonzero;
            Word used = 0, paid = 0;
            for (Word i = 0; i < selection; ++i) {
                auto cost = c.ledger[g].slots[s].trials[i];
                auto ops = cost & 2047, charge = (cost >> 11) & 8191;
                auto a = (cost >> 26) & 3, p = (cost >> 24) & 3, stop = cost >> 28;
                auto& trace = c.input.panels[g][i];
                require(ops <= trace.length * 256 && ops <= charge && charge <= trace.opening &&
                            (charge - ops) % trace.ports[0][3] == 0 &&
                            (charge - ops) / trace.ports[0][3] <= 16 &&
                            (zero ? p <= maxima[i] && a <= 4 - maxima[i] : a <= 1) && stop >= 3 &&
                            stop <= 7,
                        "trial charges");
                used += ops;
                paid += charge;
                rank.present += p;
                rank.absent += a;
                rank.complete += stop == u32(Status::Complete);
                completed += stop == u32(Status::Complete);
                faults += stop == u32(Status::Fault);
                rank.expense += stop == u32(Status::Complete) ? charge : trace.opening;
            }
            require(rank.present == r.present && rank.absent == r.absent &&
                        rank.complete == r.complete && rank.expense == r.expense &&
                        rank.bytes == r.bytes && used == r.work && paid == r.bill &&
                        r.priority == w.priority[s] && fingerprint(bank[s]) == r.material,
                    "scored parent or ledger");
            w.ranks[s] = rank;
            work += used;
            bill += paid;
            perfect += r.present == nonzero && r.absent == 48 - nonzero && r.complete == 12;
        }
        if (cfg.ordering != Ordering::Raw)
            verify_order(t, cfg.ordering, nonzero);
        for (Word s = 0; s < slots; ++s) {
            lab::Scratch scratch{};
            breed(w, bank.data(), next[s], scratch, cfg, s, slots);
            auto& b = w.births[s];
            auto& r = t.records[s];
            auto& parent = bank[b.receipt.parent];
            Record expected = r;
            edge(expected, b, parent, next[s], 0);
            expected.flags &= ~exact;
            require(b.receipt.result != Result::DrawLimit &&
                        !std::memcmp(&r, &expected, sizeof(r)) &&
                        c.ledger[g].slots[s].same_main == same_main(parent, next[s]),
                    "selection or edit mismatch");
            changed += !(r.flags & unchanged);
            rejected += r.result > u32(Result::Elite);
            parents.push_back(Byte(r.parent | ((r.flags & unchanged) ? 0 : 64)));
        }
        bank.swap(next);
    }
    Json programs = Json::array();
    for (Word s = 0; s < slots; ++s) {
        require(identical(bank[s], live[s]), "unscored bank mismatch");
        programs.push_back(assembly(unpack(live[s])));
    }
    Json result = {{"programs", programs},
            {"parents", hex_log(parents)},
            {"history", hex_log(log_bytes(c, n))},
            {"ledger", hex_log(ledger_bytes(c, n))},
            {"changed", changed},
            {"rejected", rejected},
            {"perfect", perfect},
            {"work", work},
            {"bill", bill}};
    if (version == 3) {
        result[arm ? "opaque_completed" : "addressed_completed"] = completed;
        result[arm ? "opaque_faults" : "addressed_faults"] = faults;
    }
    return result;
}

// Independently validate the v3 panel grammar, including position/order balance.
void check_association(const Trace& t, Word pair, Word g, Word arm, Word e) {
    const Word c = e / 2, r = (c + pair + g / 2) % 6;
    const bool immediate = e % 2 == 0, filter = !immediate && r >= 4;
    constexpr Word zero_row[]{1, 1, 0, 0, 1, 0};
    const bool zero = (pair + g) % 2 && e % 2 == zero_row[r];
    const Word replace = !immediate && !filter && r % 2 ? 4 : 3;
    const Word miss = (g / 12 + pair + c + 2 * (r % 2)) % 4;
    const Word a = t.ports[0][1];
    require(t.length == (immediate ? 7 : 6), "association length");
    Word q = 0, x = t.ports[filter ? 0 : 1][2], y = t.ports[replace][2];
    require(x && x != y && (!y == zero), "association replacement");
    for (Word f = 0; f < t.length; ++f) {
        const auto p = t.ports[f];
        const bool write = f == (filter ? 0u : 1u) || f == replace || (immediate && f == 5);
        const bool other = filter && !write && q == miss;
        require(p[0] == write && (arm ? p[1] >= 16 : p[1] < 4) && (p[1] != a) == other,
                "association history");
        if (other)
            require((a > p[1]) == ((g / 48 + pair + c + r) % 2), "association order");
        if (immediate && f == 5)
            require(p[2] && p[2] != x && p[2] != y, "association third value");
        q += !write;
    }
}

Json discovery_window(const Json& q, const Json& physical) {
    static_assert(std::endian::native == std::endian::little);
    const auto& input = q.at("worlds");
    Word n = natural(q.at("rounds"), turns);
    Word base = natural(q.at("base"), 4095);
    require(n && base + n <= 4096 && input.is_array() && !input.empty() && input.size() <= 8,
            "window geometry");
    Settings cfg{natural(q.at("seed")),
                 0,
                 Word(natural(q.at("slice"), 256)),
                 256,
                 4096,
                 true,
                 true,
                 false,
                 true,
                 true,
                 true,
                 true,
                 true,
                 true,
                 base};
    require(cfg.slice, "window slice");
    std::vector<Contest> worlds(input.size());
    std::vector<gpu::Program> start(input.size() * slots), live(start.size());
    const Word version = channel_version(q);
    const bool zero = version >= 2, association = version == 3;
    if (q.contains("selection")) {
        const auto& rule = q.at("selection");
        require(association && (rule == "minimum-rate-v1" || rule == "total-accuracy-v1"),
                "unknown selection policy");
        cfg.ordering = rule == "minimum-rate-v1" ? Ordering::MinimumRate : Ordering::TotalAccuracy;
    }
    const bool spacing = q.value("spacing", false);
    require(!spacing || version == 2, "spacing requires channel v2");
    bool seen[1024]{};
    for (size_t i = 0; i < input.size(); ++i) {
        auto& src = input[i];
        auto& x = worlds[i].input;
        x.id = natural(src.at("id"), spacing || association ? 511 : (zero ? 255 : 63));
        Word key = 2 * x.id + natural(src.at("arm"), 1);
        require(!seen[key] && src.at("programs").size() == slots && src.at("panels").size() == n,
                "duplicate island or invalid bank");
        seen[key] = true;
        x.tournament = 4;
        x.priced = 1;
        for (Word s = 0; s < slots; ++s)
            start[i * slots + s] = pack(assemble(src.at("programs")[s]), {});
        for (Word g = 0; g < n; ++g) {
            auto& panel = src.at("panels")[g];
            require(panel.size() == selection, "training panel");
            // Independently check the declared phase even when a window crosses a block.
            const Word arm = key % 2;
            const Word kind = association ? (base + g + x.id) % 2 :
                              spacing ? (((base + g) / (arm ? 1 : 64)) ^ (x.id >> arm)) & 1 : arm;
            Word zero_writes = 0;
            for (Word e = 0; e < selection; ++e) {
                auto& t = x.panels[g][e];
                t = channel_trace(panel[e], zero && kind, false, association);
                if (association)
                    check_association(t, x.id, base + g, arm, e);
                if (spacing)
                    for (Word f = 0; f < t.length; ++f)
                        zero_writes += t.ports[f][0] && !t.ports[f][2];
                constexpr Word wallets[]{475, 1230, 5120};
                require(t.opening == wallets[(e / 2) % 3] && t.ports[0][3] == (e < 6 ? 1u : 64u),
                        "cell order");
            }
            require(!spacing || zero_writes == kind * 6, "spacing exposure");
        }
    }
    Json report = {{"worlds", Json::array()}};
#ifdef AE_CUDA
    if (physical.at("backend") == "cuda") {
        auto l = device_layout(slots, selection, 16, 0, 0);
        l.dictionary = l.world_bytes;
        l.world_bytes = aligned(sum(l.world_bytes, sizeof(Contest)), 256);
        DeviceBatch b(l, input.size(), physical.at("batch_cap"), physical.at("vram_ceiling_bytes"),
                      physical.at("external_headroom_bytes"));
        require(b.worlds() == input.size(), "window admission");
        report["device"] = b.compete(worlds, start, cfg, n, live);
    } else
#else
    (void)physical;
#endif
        for (size_t i = 0; i < input.size(); ++i) {
            auto& c = worlds[i];
            auto& w = c.w;
            w.id = c.input.id;
            Bank11 bank, next;
            std::copy_n(start.begin() + i * slots, slots, bank.begin());
            Json states;
            for (Word g = 0; g < n; ++g) {
                auto logical = cfg;
                logical.generation = base + g;
                std::copy_n(c.input.panels[g], selection, w.panel);
                scalar(w, bank, next, selection, logical, states, false);
                cfg.generation = g;
                for (Word s = 0; s < slots; ++s)
                    record_slot(c, cfg, s, bank.data(), next.data());
                c.history[g].priority_draws = w.priority_draws;
                bank.swap(next);
            }
            std::copy(bank.begin(), bank.end(), live.begin() + i * slots);
        }
    auto begin = Clock11::now();
    for (size_t i = 0; i < input.size(); ++i) {
        auto out = verify_window(worlds[i], cfg, n, std::span(start).subspan(i * slots, slots),
                                 std::span(live).subspan(i * slots, slots), version,
                                 natural(input[i].at("arm"), 1));
        out["id"] = worlds[i].input.id;
        out["arm"] = input[i].at("arm");
        report["worlds"].push_back(std::move(out));
    }
    report["verify_ns"] =
        std::chrono::duration_cast<std::chrono::nanoseconds>(Clock11::now() - begin).count();
    return report;
}

Json replay_path(const Json& q) {
    auto p = pack(assemble(q.at("founder")), {});
    auto& hex = q.at("records").get_ref<const std::string&>();
    require(hex.size() <= 4096 * 2 * sizeof(Record) && hex.size() % (2 * sizeof(Record)) == 0,
            "path length");
    std::vector<Record> records(hex.size() / (2 * sizeof(Record)));
    decode_log({reinterpret_cast<Byte*>(records.data()), hex.size() / 2}, hex);
    Json samples = Json::array({material_hash(unpack(p))});
    Word i = 0;
    for (auto& r : records) {
        auto child = p;
        lab::Scratch scratch{};
        auto result = lab::apply(child, recorded_edit(r), scratch, {});
        require(u32(result) == r.result, "path edit");
        if (result != Result::Applied)
            child = p;
        require(fingerprint(child) == r.child && identical(p, child) == bool(r.flags & unchanged),
                "path child");
        p = child;
        if (++i % 64 == 0)
            samples.push_back(material_hash(unpack(p)));
    }
    return {{"samples", samples}, {"program", assembly(unpack(p))}};
}

// Restore just before a read. The touch mask, frame and wallet belong to the recipient.
Json intervention(const Json& q) {
    auto p = assemble(q.at("program"));
    Word version = channel_version(q);
    bool twin = version >= 2;
    Trace traces[]{channel_trace(q.at("pair").at(0), twin, twin, version == 3),
                   channel_trace(q.at("pair").at(1), twin, twin, version == 3)};
    Word f = natural(q.at("frame"), 6);
    require(f < traces[0].length && f < traces[1].length && !traces[0].ports[f][0] &&
                !std::memcmp(traces[0].ports[f], traces[1].ports[f], sizeof(Ports)),
            "probe inputs");
    auto step = [](Vm& vm, Count& wallet, const Word* row) {
        Ports ports;
        std::copy_n(row, 4, ports.begin());
        vm.begin(ports);
        while (vm.advance_market(64, wallet) == Status::Yield) {
        }
        return vm.state().frame.status == Status::Complete;
    };
    std::array<VmState, 2> before{VmState({}), VmState({})};
    Count wallets[2]{};
    Count prefix_work = 0, prefix_bill = 0;
    for (int i = 0; i < 2; ++i) {
        Vm vm(p);
        wallets[i] = traces[i].opening;
        for (Word j = 0; j < f; ++j)
            if (!step(vm, wallets[i], traces[i].ports[j]))
                return {{"pre_read_failure", label(vm.state().frame.status)},
                        {"history", i},
                        {"frame", j},
                        {"prefix_work", prefix_work + vm.state().frame.work},
                        {"prefix_bill", prefix_bill + traces[i].opening - wallets[i]}};
        before[i] = vm.state();
        prefix_work += before[i].frame.work;
        prefix_bill += traces[i].opening - wallets[i];
    }
    Json directions = Json::array();
    for (int i = 0; i < 2; ++i) {
        Json controls = Json::array();
        for (int mode = 0; mode < 3; ++mode) {
            auto state = before[i];
            if (mode == 1)
                state.memory.assign(16, 0);
            if (mode == 2)
                state.memory = before[1 - i].memory;
            Vm vm(p);
            vm.restore(state);
            auto wallet = wallets[i];
            step(vm, wallet, traces[i].ports[f]);
            auto& a = vm.state().frame;
            controls.push_back({{"status", label(a.status)},
                                {"answer", a.delivered ? Json(*a.delivered) : Json(nullptr)},
                                {"work", a.work - state.frame.work},
                                {"bill", wallets[i] - wallet},
                                {"wallet", wallet}});
        }
        directions.push_back(controls);
    }
    return {{"directions", directions}, {"prefix_work", prefix_work}, {"prefix_bill", prefix_bill}};
}
