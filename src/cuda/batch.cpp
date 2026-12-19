#include "batch.hpp"
#include "interval.hpp"
#include "window_events.hpp"
#include <cstdlib>
#include "../lab_kernels.hpp"
#include <algorithm>
#include <cstring>
#include <chrono>
#include <cuda_runtime_api.h>

namespace ae {
namespace {
constexpr Count mib = 1ull << 20;
constexpr Count counter_bytes = 256;

void cuda_check(cudaError_t e, const char* operation) {
    if (e != cudaSuccess) {
        throw std::runtime_error(std::string(operation) + ": " + cudaGetErrorString(e));
    }
}

Count free_memory() {
    size_t free, total;
    cuda_check(cudaMemGetInfo(&free, &total), "cudaMemGetInfo");
    return free;
}

cudaError_t bounded_pool(cudaMemPool_t* pool, Count max_bytes) {
    cudaMemPoolProps props{};
    props.allocType = cudaMemAllocationTypePinned;
    props.location.type = cudaMemLocationTypeDevice;
    props.location.id = 0;
    props.maxSize = max_bytes;
    return cudaMemPoolCreate(pool, &props);
}

struct Device {
    cudaDeviceProp props{};
    int driver{}, runtime{}, pool_supported{};
    Count warm_delta{}, overhead{}, quantum{};

    Device() {
        cuda_check(cudaSetDevice(0), "open CUDA device 0");
        cuda_check(cudaGetDeviceProperties(&props, 0), "device properties");
        cuda_check(cudaDriverGetVersion(&driver), "driver API version");
        cuda_check(cudaRuntimeGetVersion(&runtime), "runtime version");
        cuda_check(cudaDeviceGetAttribute(&pool_supported, cudaDevAttrMemoryPoolsSupported, 0),
                   "pool support");
        require(pool_supported, "bounded CUDA execution requires device memory pools");
        auto before = free_memory();
        gpu::warm_kernels();
        cuda_check(cudaDeviceSynchronize(), "warm VM, ring, reset, frame and summary kernels");
        // Query the rounded maximum of an empty one-byte pool before reserving payload.
        cudaMemPool_t probe{};
        cuda_check(bounded_pool(&probe, 1), "create sizing probe");
        auto result = cudaMemPoolGetAttribute(probe, cudaMemPoolAttrMaxPoolSize, &quantum);
        cuda_check(cudaMemPoolDestroy(probe), "destroy sizing probe");
        cuda_check(result, "pool allocation granularity");
        require(quantum > 0, "driver did not expose a bounded pool maximum");
        warm_delta = before - std::min(before, free_memory());
        // The first cudaMemGetInfo already owns a primary context. Its size is
        // unattributed on WSL. Reserve a context allowance in addition to warmup.
        overhead = sum(512 * mib, warm_delta);
    }
};

const Device& device() {
    static const Device d;
    return d;
}

// Batches and their synchronous host transfers run on the orchestration thread.
struct Traffic {
    Count upload{}, download{}, ns{};
};
thread_local Traffic traffic;
using Timer = std::chrono::steady_clock;
void read_device(void* dest, const void* source, Count bytes) {
    auto start = Timer::now();
    cuda_check(cudaMemcpy(dest, source, bytes, cudaMemcpyDeviceToHost), "read CUDA sample");
    traffic.download += bytes;
    traffic.ns += std::chrono::duration_cast<std::chrono::nanoseconds>(Timer::now() - start).count();
}

void write_device(void* dest, const void* source, Count bytes) {
    auto start = Timer::now();
    cuda_check(cudaMemcpy(dest, source, bytes, cudaMemcpyHostToDevice), "upload founder");
    traffic.upload += bytes;
    traffic.ns += std::chrono::duration_cast<std::chrono::nanoseconds>(Timer::now() - start).count();
}

Frame unpack(const gpu::Lane& s, Limits limits) {
    Frame f(limits);
    f.lifetime_left = s.lifetime_left;
    f.frame_left = s.frame_left;
    f.minimum = s.minimum;
    f.work = s.work;
    f.status = s.stop;
    std::copy_n(s.ports, 4, f.ports.begin());
    if (s.valid) {
        f.staged = s.staged;
    }
    if (s.delivered_valid) {
        f.delivered = s.delivered;
    }
    return f;
}

Capacity capacity(const gpu::Layout& l) {
    return {device().overhead, counter_bytes, l.world_bytes, 0, 0, device().quantum};
}
} // namespace

gpu::Layout device_layout(Word population, Word episodes, Word words, Word sites, Word site_capacity) {
    require(population && episodes, "empty population or episode schedule");
    require((words > 0 && words <= 65535 && sites == 0) ||
                (!words && sites >= 3 && site_capacity >= sites),
            "invalid device profile dimensions");
    gpu::Layout l{};
    l.population = population;
    l.episodes = episodes;
    l.words = words;
    l.sites = sites;
    l.site_capacity = site_capacity;
    l.vm = words != 0;
    auto lanes = product(population, episodes);
    l.genome_stride = l.vm ? sizeof(gpu::Program) : product(site_capacity, 2);
    l.offspring = aligned(product(population, l.genome_stride), 256);
    l.states = product(l.offspring, 2);
    l.memory = aligned(sum(l.states, product(lanes, sizeof(gpu::Lane))), 256);
    l.touched = sum(l.memory, product(product(lanes, words), sizeof(Word)));
    l.signals = sum(l.touched, product(product(lanes, (words + 31) / 32), sizeof(Word)));
    l.scores = aligned(sum(l.signals, product(lanes, product(2, site_capacity))), alignof(lab::Score));
    l.receipts = sum(l.scores, product(population, sizeof(lab::Score)));
    l.scratch = sum(l.receipts, product(population, sizeof(lab::Receipt)));
    l.scripts = sum(l.scratch, product(population, l.vm ? sizeof(lab::Scratch) : 0));
    l.replicate = sum(l.scripts, product(population, sizeof(lab::Script)));
    l.world_bytes = aligned(sum(l.replicate, sizeof(Word)), 256);
    return l;
}

gpu::Wiring device_wiring(const Wiring& wiring) {
    gpu::Wiring w{{UINT32_MAX, UINT32_MAX, UINT32_MAX, UINT32_MAX}, wiring.output_site};
    for (auto [port, site] : wiring.input_sites) {
        w.input[port] = site;
    }
    return w;
}

struct DeviceBatch::Arena {
    void* base{};
    cudaMemPool_t pool{};
    Count requested{}, reserved{}, peak{};

    ~Arena() {
        if (base) {
            cudaFree(base);
        }
        if (pool) {
            cudaMemPoolDestroy(pool);
        }
    }

    bool allocate(Count bytes, Count allowance, Count headroom) {
        requested = bytes;
        auto result = bounded_pool(&pool, bytes);
        if (result == cudaErrorMemoryAllocation) {
            cudaGetLastError();
            return false;
        }
        cuda_check(result, "create capped device pool");
        Count maximum{};
        cuda_check(cudaMemPoolGetAttribute(pool, cudaMemPoolAttrMaxPoolSize, &maximum),
                   "actual pool maximum");
        auto free = free_memory();
        if (maximum < bytes || maximum > allowance || maximum > free - std::min(free, headroom)) {
            return false;
        }
        result = cudaMallocFromPoolAsync(&base, bytes, pool, nullptr);
        if (result == cudaErrorMemoryAllocation) {
            cudaGetLastError();
            return false;
        }
        cuda_check(result, "reserve complete CUDA worlds");
        cuda_check(cudaDeviceSynchronize(), "commit arena allocation");
        cuda_check(cudaMemPoolGetAttribute(pool, cudaMemPoolAttrReservedMemCurrent, &reserved),
                   "pool reserved");
        cuda_check(cudaMemPoolGetAttribute(pool, cudaMemPoolAttrReservedMemHigh, &peak), "pool peak");
        return true;
    }
};

DeviceBatch::~DeviceBatch() = default;

DeviceBatch::DeviceBatch(gpu::Layout layout, Count requested, Count cap, Count ceiling, Count headroom)
    : requested(requested), cap(cap), ceiling(ceiling), headroom(headroom) {
    uploaded = traffic.upload;
    downloaded = traffic.download;
    transfer_ns = traffic.ns;
    auto costs = capacity(layout);
    auto retry_cap = cap;
    while (retry_cap) {
        free_before = free_memory();
        if (!allocation_retries) {
            initial_free = free_before;
        }
        auto available = free_before - std::min(free_before, headroom);
        auto n = costs.admit(requested, retry_cap, ceiling, available);
        if (!n) {
            break;
        }
        arena = std::make_unique<Arena>();
        if (arena->allocate(sum(counter_bytes, product(n, layout.world_bytes)), costs.reservation(n),
                            headroom)) {
            free_after = free_memory();
            if (arena->peak <= ceiling - device().overhead && free_after >= headroom) {
                world_count = n;
                batch = {static_cast<Byte*>(arena->base) + counter_bytes,
                         static_cast<gpu::Counters*>(arena->base), layout, 0,
                         product(n, product(layout.population, layout.episodes))};
                break;
            }
        }
        arena.reset(); // no simulation has run; no partially advanced lanes to replay
        retry_cap = n / 2;
        ++allocation_retries;
    }
    material_bytes.resize(world_count);
    population_bytes.resize(world_count);
    require(world_count != 0,
            "CUDA capacity refusal: one_world_minimum_bytes=" + std::to_string(costs.peak(1)) +
                " ceiling_bytes=" + std::to_string(ceiling) + " free_bytes=" +
                std::to_string(free_before) + " external_headroom_bytes=" + std::to_string(headroom));
}

DeviceBatch::DeviceBatch(const DeviceBatch& o)
    : DeviceBatch(o.batch.layout, o.world_count, o.world_count, o.ceiling, o.headroom) {
    require(world_count == o.world_count, "cannot fork partial CUDA batch");
    auto bytes = sum(counter_bytes, product(world_count, batch.layout.world_bytes));
    cuda_check(cudaMemcpy(arena->base, o.arena->base, bytes, cudaMemcpyDeviceToDevice),
               "fork device frontier");
    batch.active_bank = o.batch.active_bank;
    has_scores = o.has_scores;
    has_receipts = o.has_receipts;
    material_bytes = o.material_bytes;
    population_bytes = o.population_bytes;
}

Byte* DeviceBatch::slot_at(Count world, Word slot) {
    require(world < world_count && slot < batch.layout.population, "founder slot out of range");
    return batch.worlds + world * batch.layout.world_bytes + batch.active_bank +
           slot * batch.layout.genome_stride;
}

void DeviceBatch::upload(Count world, Word slot, const Genome& g, const Pricing& price) {
    auto p = pack(g, price);
    write_device(slot_at(world, slot), &p, sizeof(p));
    material_bytes.at(world) +=
        sizeof(p) - sizeof(p.main) - sizeof(p.defs) + g.main.size() * sizeof(Row);
    for (const auto& [id, d] : g.definitions)
        material_bytes.at(world) += d.rows.size() * sizeof(Row);
}

void DeviceBatch::upload(Count world, Word slot, const Ring& r) {
    require(r.tables.size() == batch.layout.sites, "ring length differs from task wiring");
    auto dst = slot_at(world, slot);
    write_device(dst, r.tables.data(), r.tables.size());
    write_device(dst + batch.layout.site_capacity, r.initial.data(), r.initial.size());
    material_bytes.at(world) += product(r.tables.size(), 2);
}

void DeviceBatch::reset(Count lifetime) {
    cuda_check(cudaMemsetAsync(batch.counters, 0, sizeof(gpu::Counters)), "initialize counters");
    gpu::reset(batch, lifetime);
    cuda_check(cudaDeviceSynchronize(), "initialize admitted episode state");
}

void DeviceBatch::begin_individual(Count fuel, std::span<const Ports> inputs) {
    require(inputs.size() == batch.count, "one input per lane required");
    const auto& l = batch.layout;
    for (Count i = 0; i < batch.count; ++i) {
        auto offset = l.states + i % (l.population * Count(l.episodes)) * sizeof(gpu::Lane);
        auto base = batch.worlds + i / (l.population * Count(l.episodes)) * l.world_bytes;
        write_device(base + offset + offsetof(gpu::Lane, ports), inputs[i].data(), sizeof(Ports));
    }
    begin(fuel, {}, gpu::staged_inputs);
}

void DeviceBatch::begin(Count fuel, Ports ports, int recall_frame) {
    gpu::begin(batch, fuel, {{ports[0], ports[1], ports[2], ports[3]}}, recall_frame);
    cuda_check(cudaGetLastError(), "begin frame kernel");
}

bool DeviceBatch::advance(Count slice, gpu::Wiring wiring) {
    cuda_check(cudaMemsetAsync(&batch.counters->yielded, 0, sizeof(Word)), "clear yield flag");
    gpu::advance(batch, slice, wiring);
    cuda_check(cudaGetLastError(), "advance kernel");
    Word yielded;
    read_device(&yielded, &batch.counters->yielded, sizeof(yielded));
    return yielded != 0;
}

gpu::Summary DeviceBatch::summarize() {
    cuda_check(cudaMemsetAsync(&batch.counters->total, 0, sizeof(gpu::Summary)), "clear summary");
    gpu::summarize(batch);
    cuda_check(cudaGetLastError(), "summarize kernel");
    gpu::Summary total;
    read_device(&total, &batch.counters->total, sizeof(total));
    return total;
}

const Byte* DeviceBatch::world_of(Count lane) const {
    require(lane < batch.count, "CUDA sample out of range");
    return batch.worlds +
           (lane / (Count(batch.layout.population) * batch.layout.episodes)) * batch.layout.world_bytes;
}

gpu::Lane DeviceBatch::sample_lane(Count lane) const {
    const auto& l = batch.layout;
    gpu::Lane s;
    auto local = lane % (Count(l.population) * l.episodes);
    read_device(&s, world_of(lane) + l.states + local * sizeof(s), sizeof(s));
    return s;
}

VmState DeviceBatch::sample_vm(Count lane, Limits limits) const {
    auto s = sample_lane(lane);
    VmState v(limits);
    v.frame = unpack(s, limits);
    std::copy_n(s.regs, 8, v.regs.begin());
    v.root_next = s.root;
    v.invoke_price = s.invoke_price;
    require(s.depth <= 3, "invalid device stack depth");
    for (unsigned i = 0; i < s.depth; ++i) {
        const auto& b = s.stack[i];
        v.stack.push_back({b.id, b.next, {b.regs[0], b.regs[1], b.regs[2], b.regs[3]}});
    }
    auto& l = batch.layout;
    auto local = lane % (Count(l.population) * l.episodes);
    v.memory.resize(l.words);
    read_device(v.memory.data(), world_of(lane) + l.memory + local * l.words * sizeof(Word),
                l.words * sizeof(Word));
    std::vector<Word> bits((l.words + 31) / 32);
    read_device(bits.data(), world_of(lane) + l.touched + local * bits.size() * sizeof(Word),
                bits.size() * sizeof(Word));
    for (Word i = 0; i < l.words; ++i) {
        v.touched.push_back((bits[i / 32] >> (i % 32)) & 1);
    }
    return v;
}

std::pair<Frame, Bytes> DeviceBatch::sample_ring(Count lane, Limits limits) const {
    auto s = sample_lane(lane);
    auto& l = batch.layout;
    auto local = lane % (Count(l.population) * l.episodes);
    Bytes signals(l.sites);
    read_device(signals.data(), world_of(lane) + l.signals + (local * 2 + s.bank) * l.site_capacity,
                l.sites);
    return {unpack(s, limits), std::move(signals)};
}

namespace {
gpu::Lane pack_frame(const Frame& f) {
    gpu::Lane s{};
    s.lifetime_left = f.lifetime_left;
    s.frame_left = f.frame_left;
    s.minimum = f.minimum;
    s.work = f.work;
    s.stop = f.status;
    std::copy(f.ports.begin(), f.ports.end(), s.ports);
    s.valid = f.staged.has_value();
    s.staged = f.staged.value_or(0);
    s.delivered_valid = f.delivered.has_value();
    s.delivered = f.delivered.value_or(0);
    return s;
}
} // namespace
void DeviceBatch::restore_lane(Count lane, const gpu::Lane& state) {
    auto local = lane % (Count(batch.layout.population) * batch.layout.episodes);
    auto base = const_cast<Byte*>(world_of(lane));
    write_device(base + batch.layout.states + local * sizeof(state), &state, sizeof(state));
}
void DeviceBatch::restore(Count lane, const VmState& v) {
    auto s = pack_frame(v.frame);
    std::copy(v.regs.begin(), v.regs.end(), s.regs);
    s.root = v.root_next;
    s.invoke_price = v.invoke_price;
    s.depth = v.stack.size();
    for (unsigned i = 0; i < s.depth; ++i) {
        s.stack[i].id = v.stack[i].id;
        s.stack[i].next = v.stack[i].next;
        std::copy(v.stack[i].bindings.begin(), v.stack[i].bindings.end(), s.stack[i].regs);
    }
    auto& l = batch.layout;
    auto local = lane % (Count(l.population) * l.episodes);
    auto base = const_cast<Byte*>(world_of(lane));
    write_device(base + l.memory + local * l.words * sizeof(Word), v.memory.data(),
                 l.words * sizeof(Word));
    std::vector<Word> bits((l.words + 31) / 32);
    for (Word i = 0; i < l.words; ++i)
        if (v.touched[i])
            bits[i / 32] |= Word{1} << (i % 32);
    write_device(base + l.touched + local * bits.size() * sizeof(Word), bits.data(),
                 bits.size() * sizeof(Word));
    restore_lane(lane, s);
}
void DeviceBatch::restore(Count lane, const Frame& f, const Bytes& signals) {
    auto& l = batch.layout;
    auto local = lane % (Count(l.population) * l.episodes);
    auto base = const_cast<Byte*>(world_of(lane));
    write_device(base + l.signals + local * 2 * l.site_capacity, signals.data(), signals.size());
    restore_lane(lane, pack_frame(f)); // the restored committed bank is bank zero
}

Count DeviceBatch::sample_carry() const {
    gpu::u64 charge;
    read_device(&charge, batch.worlds + offsetof(gpu::Program, carry), sizeof(charge));
    return charge;
}

void DeviceBatch::identify(Count world, Word replicate, const std::vector<lab::Script>& script) {
    auto base = batch.worlds + world * batch.layout.world_bytes;
    population_bytes.at(world) = sizeof(replicate) + script.size() * sizeof(lab::Script);
    write_device(base + batch.layout.replicate, &replicate, sizeof(replicate));
    if (!script.empty()) {
        write_device(base + batch.layout.scripts, script.data(), script.size() * sizeof(script[0]));
    }
}

void DeviceBatch::upload_scores(Count world, const std::vector<lab::Score>& scores) {
    require(world < worlds() && scores.size() == batch.layout.population, "invalid scored bank");
    has_scores = true;
    write_device(batch.worlds + world * batch.layout.world_bytes + batch.layout.scores, scores.data(),
                 scores.size() * sizeof(lab::Score));
}

void DeviceBatch::score_slots() {
    has_scores = true;
    gpu::score_slots(batch);
    cuda_check(cudaGetLastError(), "score population");
}

void DeviceBatch::breed(const Lab& l, Word gen, bool scripted) {
    gpu::breed_slots(batch, l.seed, gen, l.price(), l.neutral, scripted);
    cuda_check(cudaGetLastError(), "breed offspring");
    Word error{};
    read_device(&error, &batch.counters->breed_error, sizeof(error)); // synchronizes all destinations
    require(!error, error == unsigned(lab::Result::DrawLimit) ? "breeding draw range exhausted"
                                                              : "offspring price overflow");
    has_receipts = true;
    batch.active_bank = batch.layout.offspring - batch.active_bank;
}

Generation DeviceBatch::collect(Count world, bool newborn) {
    const auto& l = batch.layout;
    auto base = batch.worlds + world * l.world_bytes;
    Generation g;
    g.scores.resize(l.population);
    read_device(g.scores.data(), base + l.scores, l.population * sizeof(lab::Score));
    if (newborn) {
        g.receipts.resize(l.population);
        read_device(g.receipts.data(), base + l.receipts, l.population * sizeof(lab::Receipt));
    }
    material_bytes.at(world) = 0;
    for (Word s = 0; s < l.population; ++s) {
        auto src = base + batch.active_bank + s * l.genome_stride;
        if (l.vm) {
            gpu::Program p;
            read_device(&p, src, sizeof(p));
            material_bytes.at(world) +=
                sizeof(p) - sizeof(p.main) - sizeof(p.defs) + p.main_length * sizeof(Row);
            for (auto n : p.lengths)
                material_bytes.at(world) += n * sizeof(Row);
            g.material.push_back(unpack(p));
        } else {
            Ring r{Bytes(l.sites), Bytes(l.sites)};
            read_device(r.tables.data(), src, l.sites);
            read_device(r.initial.data(), src + l.site_capacity, l.sites);
            material_bytes.at(world) += 2 * l.sites;
            g.material.emplace_back(std::move(r));
        }
    }
    return g;
}

Json DeviceBatch::compete(std::span<dict::Contest> worlds, std::span<const gpu::Program> parents,
                          dict::Settings cfg, Word end, std::span<gpu::Program> next) {
    const auto& l = batch.layout;
    require(l.dictionary && l.population == dict::slots && l.episodes == dict::selection &&
            world_count == worlds.size() && parents.size() == world_count * dict::slots &&
            (cfg.continuation ? next.size() == parents.size() : next.empty()), "contest shape");
    auto start = Clock::now();
    for (Count i = 0; i < world_count; ++i) {
        auto base = batch.worlds + i * l.world_bytes;
        write_device(base, &parents[i * dict::slots], dict::slots * sizeof(gpu::Program));
        write_device(base + l.dictionary + offsetof(dict::Contest,input), &worlds[i].input,
                     sizeof(dict::Schedule));
        // Live fixed-capacity structures, including both banks, scratch and the receipt log.
        material_bytes[i] = dict::slots * 2 * sizeof(gpu::Program);
        population_bytes[i] = sizeof(dict::Contest) + dict::slots * sizeof(lab::Scratch);
    }
    auto upload = elapsed_us(start);
    gpu::WindowEvents* events = nullptr;
    if (cfg.continuation && cfg.seed == 230001) {
        const char* profile = std::getenv("AE_SEARCH_PROFILE");
        if (profile && std::strcmp(profile, "1") == 0) {
            static thread_local gpu::WindowEvents pool;
            events = &pool;
        }
    }
    Interval interval;
    interval.begin();
    if (events) events->begin();
    gpu::compete(batch, cfg, end, events);
    cuda_check(cudaGetLastError(), "matched kernels");
    auto ns = interval.finish_ns();
    start = Clock::now();
    for (Count i = 0; i < world_count; ++i) {
        auto base = batch.worlds + i * l.world_bytes;
        if (cfg.continuation)
            read_device(&next[i * dict::slots], base + ((end - cfg.generation) % 2 ? l.offspring : 0),
                        dict::slots * sizeof(gpu::Program));
        read_device(worlds[i].history + cfg.generation,
                    base + l.dictionary + offsetof(dict::Contest,history) + cfg.generation*sizeof(dict::Turn),
                    (end - cfg.generation) * sizeof(dict::Turn));
        if (worlds[i].input.priced)
            read_device(worlds[i].ledger + cfg.generation,
                        base + l.dictionary + offsetof(dict::Contest,ledger) + cfg.generation*sizeof(dict::Ledger),
                        (end - cfg.generation) * sizeof(dict::Ledger));
    }
    auto collect = elapsed_us(start);
    auto report = plan();
    report["layout_bytes"]["dictionary"] = sizeof(dict::Contest);
    report["layout_bytes"]["identity_and_padding"] = l.world_bytes - l.replicate - sizeof(dict::Contest);
    report["measurement"] = {
        {"upload_us", upload}, {"compute_and_breed_ns", ns}, {"collect_us", collect}};
    if (events) report["stage_ns"] = events->spans_ns();
    return report;
}

Json DeviceBatch::dictionary(std::span<dict::World> worlds, std::span<const gpu::Program> parents,
                             std::span<gpu::Program> children, dict::Settings settings) {
    const auto& l = batch.layout;
    require(l.dictionary && l.words == 16 && world_count == worlds.size() &&
                parents.size() == world_count * l.population && parents.size() == children.size(),
            "invalid dictionary batch");
    auto start = Clock::now();
    for (Count i = 0; i < world_count; ++i) {
        auto base = batch.worlds + i * l.world_bytes;
        write_device(base, &parents[i * l.population], l.population * sizeof(gpu::Program));
        write_device(base + l.dictionary, &worlds[i], sizeof(dict::World));
        for (Word s = 0; s < l.population; ++s)
            material_bytes[i] += lab::genome_bytes(parents[i * l.population + s]);
        population_bytes[i] = l.episodes * sizeof(dict::Trace) +
                              l.population * (sizeof(dict::Rank) + l.episodes * sizeof(dict::Trial) +
                                              (settings.breed ? sizeof(dict::Birth) : 0));
    }
    auto upload = elapsed_us(start);
    Interval interval;
    interval.begin();
    reset(settings.lifetime);
    gpu::dictionary(batch, settings);
    cuda_check(cudaGetLastError(), "dictionary kernels");
    auto ns = interval.finish_ns();
    start = Clock::now();
    for (Count i = 0; i < world_count; ++i) {
        auto base = batch.worlds + i * l.world_bytes;
        read_device(&worlds[i], base + l.dictionary, sizeof(dict::World));
        if (settings.breed) {
            read_device(&children[i * l.population], base + l.offspring,
                        l.population * sizeof(gpu::Program));
            for (Word s = 0; s < l.population; ++s)
                material_bytes[i] += lab::genome_bytes(children[i * l.population + s]);
        }
    }
    auto collect = elapsed_us(start);
    auto report = plan();
    report["layout_bytes"]["dictionary"] = sizeof(dict::World);
    report["layout_bytes"]["identity_and_padding"] = l.world_bytes - l.replicate - sizeof(dict::World);
    report["measurement"] = {
        {"upload_us", upload}, {"compute_and_breed_ns", ns}, {"collect_us", collect}};
    return report;
}

Json DeviceBatch::plan() const {
    const auto& d = device();
    const auto& l = batch.layout;
    Count lanes = batch.count, live = sizeof(gpu::Counters);
    for (Count i = 0; i < world_count; ++i)
        live += material_bytes[i] + population_bytes[i];
    if (has_scores)
        live += world_count * l.population * sizeof(lab::Score);
    if (has_receipts)
        live += world_count * l.population * sizeof(lab::Receipt);
    live = sum(live, product(lanes, sizeof(gpu::Lane) + Count(l.words) * 4 +
                                        Count((l.words + 31) / 32) * 4 + Count(l.sites) * 2));
    Count pool_used = 0, used_now = 0;
    cuda_check(cudaMemPoolGetAttribute(arena->pool, cudaMemPoolAttrUsedMemCurrent, &used_now),
               "pool used currently");
    cuda_check(cudaMemPoolGetAttribute(arena->pool, cudaMemPoolAttrUsedMemHigh, &pool_used),
               "pool used peak");
    const auto costs = capacity(l);
    return {{"gpu", d.props.name},
            {"cuda_driver_api", d.driver},
            {"cuda_runtime", d.runtime},
            {"build_nvcc", AE_NVCC_VERSION},
            {"compute_capability", {d.props.major, d.props.minor}},
            {"batch", world_count},
            {"requested_replicates", requested},
            {"batch_cap", cap},
            {"upload_bytes", traffic.upload - uploaded},
            {"download_bytes", traffic.download - downloaded},
            {"blocking_copy_ns", traffic.ns - transfer_ns},
            {"limiting_factor", world_count == requested ? "workload"
                                : world_count == cap     ? "batch_cap"
                                                         : "device_capacity"},
            {"ceiling_bytes", ceiling},
            {"external_headroom_bytes", headroom},
            {"first_free_bytes", initial_free},
            {"free_before_allocation_bytes", free_before},
            {"free_after_allocation_bytes", free_after},
            {"context_allowance_bytes", d.overhead},
            {"warmup_free_delta_bytes", d.warm_delta},
            {"allocator", "capped_private_pool"},
            {"allocation_retries", allocation_retries},
            {"one_world_minimum_bytes", costs.peak(1)},
            {"active_episode_lanes", lanes},
            {"live_payload_bytes", live},
            {"arena_request_bytes", arena->requested},
            {"pool_used_high_bytes", pool_used},
            {"pool_used_current_bytes", used_now},
            {"free_at_sample_bytes", free_memory()},
            {"reserved_bytes", arena->reserved},
            {"peak_reserved_bytes", arena->peak},
            {"estimated_attributable_peak_bytes", sum(d.overhead, arena->peak)},
            {"layout_bytes",
             {{"fixed_counters_aligned", counter_bytes},
              {"per_world", l.world_bytes},
              {"parent_bank", l.offspring},
              {"offspring_bank", l.offspring},
              {"lane_headers_aligned", l.memory - l.states},
              {"private_words", l.touched - l.memory},
              {"touch_bitmap", l.signals - l.touched},
              {"signal_banks_aligned", l.scores - l.signals},
              {"scores", l.receipts - l.scores},
              {"lineage_receipts", l.scratch - l.receipts},
              {"edit_scratch", l.scripts - l.scratch},
              {"script_staging", l.replicate - l.scripts},
              {"identity_and_padding", l.world_bytes - l.replicate},
              {"checkpoint_staging", 0},
              {"pool_granularity", costs.quantum}}}};
}
} // namespace ae
