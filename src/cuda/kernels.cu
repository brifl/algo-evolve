#include "../lab_kernels.hpp"
#include "../dictionary_rules.hpp"
#include "../opportunity.hpp"
#include "layout.hpp"
#include "window_events.hpp"
#include <cuda_runtime.h>

namespace ae::gpu {
namespace {
constexpr unsigned threads = 128;

struct Address {
    u8* world;
    Lane* state;
    u64 lane, slot;
};

__device__ Address locate(Batch b, u64 i) {
    u64 per = u64(b.layout.population) * b.layout.episodes;
    auto world = b.worlds + (i / per) * b.layout.world_bytes;
    return {world, reinterpret_cast<Lane*>(world + b.layout.states) + i % per, i % per,
            (i % per) / b.layout.episodes};
}

__device__ u32* words(Batch b, Address a) {
    return reinterpret_cast<u32*>(a.world + b.layout.memory) + a.lane * b.layout.words;
}

__device__ u32* bitmap(Batch b, Address a) {
    return reinterpret_cast<u32*>(a.world + b.layout.touched) + a.lane * ((b.layout.words + 31) / 32);
}

__device__ u8* signals(Batch b, Address a, unsigned bank) {
    return a.world + b.layout.signals + (2 * a.lane + bank) * b.layout.site_capacity;
}

__device__ u8* material(Batch b, Address a) {
    return a.world + b.active_bank + a.slot * b.layout.genome_stride;
}

__device__ void stop(Lane& s, Status reason) {
    s.stop = reason;
    s.minimum = 0;
    s.valid = false;
}

__device__ void close_frame(Lane& s) {
    s.delivered_valid = s.valid;
    s.delivered = s.staged;
    for (auto& p : s.ports) {
        p = 0;
    }
    stop(s, Status::Complete);
}

__device__ bool admit(Lane& s, u64 cost, u64& slice) {
    if (s.lifetime_left < cost) {
        stop(s, Status::LifetimeLimit);
    } else if (s.frame_left < cost) {
        stop(s, Status::FrameLimit);
    } else if (slice < cost) {
        s.stop = Status::Yield;
        s.minimum = cost;
    } else {
        s.stop = Status::Active;
        s.minimum = 0;
        s.frame_left -= cost;
        s.lifetime_left -= cost;
        slice -= cost;
        s.work += cost;
        return true;
    }
    return false;
}

__device__ bool runnable(const Lane& s) {
    return s.stop == Status::Active || s.stop == Status::Yield;
}

__device__ u32 reg(const Lane& s, u32 i) {
    return s.depth ? s.stack[s.depth - 1].regs[i] : i;
}

__device__ u8& cursor(Lane& s) {
    return s.depth ? s.stack[s.depth - 1].next : s.root;
}

__device__ const Row& row(const Program& p, Lane& s) {
    return s.depth ? p.defs[s.stack[s.depth - 1].id][cursor(s)] : p.main[s.root];
}

__device__ void leaf(Batch b, Address a, const Program& p, u32* executed=nullptr) {
    Lane& s = *a.state;
    while (row(p, s).op == Op::Call) {
        const auto r = row(p, s);
        u8 id = r.k >> 8;
        Binding child{id, 0, {u8(reg(s, r.x)), u8(reg(s, r.y)), u8(reg(s, r.z)), u8(reg(s, r.k & 255))}};
        ++cursor(s);
        s.stack[s.depth++] = child;
        s.invoke_price += p.invocation[id];
    }
    const auto r = row(p, s);
    u32& x = s.regs[reg(s, r.x)];
    u32 y = s.regs[reg(s, r.y)], z = s.regs[reg(s, r.z)];
    u8 next = cursor(s) + 1;
    switch (r.op) {
    case Op::Imm:
        x = r.k;
        break;
    case Op::Add:
        x = y + z;
        break;
    case Op::Mul:
        x = y * z;
        break;
    case Op::Slt:
        x = (y ^ 0x80000000u) < (z ^ 0x80000000u);
        break;
    case Op::Ld:
    case Op::St: {
        u32 addr = r.op == Op::Ld ? y : x;
        if (addr >= b.layout.words) {
            stop(s, Status::Fault);
            return;
        }
        bitmap(b, a)[addr / 32] |= 1u << (addr % 32);
        if (r.op == Op::Ld) {
            x = words(b, a)[addr];
        } else {
            words(b, a)[addr] = y;
        }
        break;
    }
    case Op::In:
        x = s.ports[r.k];
        break;
    case Op::Out:
        s.staged = x;
        s.valid = true;
        break;
    case Op::Jnz:
        if (x) {
            next = r.k;
        }
        break;
    case Op::End:
        next = p.main_length;
        break;
    case Op::Call:
        return; // descent above always reached a leaf
    }
    if (executed) ++executed[unsigned(r.op)];
    cursor(s) = next;
    while (s.depth && cursor(s) == p.lengths[s.stack[s.depth - 1].id]) {
        --s.depth;
    }
    if (!s.depth && s.root == p.main_length) {
        close_frame(s);
    }
}

__global__ void reset_kernel(Batch b, u64 lifetime) {
    for (u64 i = u64(blockIdx.x) * blockDim.x + threadIdx.x; i < b.count;
         i += u64(gridDim.x) * blockDim.x) {
        auto a = locate(b, i);
        *a.state = {};
        a.state->lifetime_left = lifetime;
        if (b.layout.vm) {
            for (u32 n = 0; n < b.layout.words; ++n) {
                words(b, a)[n] = 0;
            }
            for (u32 n = 0; n < (b.layout.words + 31) / 32; ++n) {
                bitmap(b, a)[n] = 0;
            }
        } else {
            for (u32 n = 0; n < b.layout.sites; ++n) {
                signals(b, a, 0)[n] = material(b, a)[b.layout.site_capacity + n];
            }
        }
    }
}

__device__ void start_frame(Lane& s, u64 fuel, const u32* ports) {
    if (ports)
        for (int n=0;n<4;++n) s.ports[n]=ports[n];
    s.frame_left=fuel;
    s.minimum=0;
    s.valid=false;
    s.delivered_valid=false;
    s.root=0;
    s.depth=0;
    s.stop=Status::Active;
    for (auto& r:s.regs) r=0;
}

__global__ void begin_kernel(Batch b, u64 fuel, Inputs inputs, int frame) {
    for (u64 i = u64(blockIdx.x) * blockDim.x + threadIdx.x; i < b.count;
         i += u64(gridDim.x) * blockDim.x) {
        auto a = locate(b, i);
        auto& s = *a.state;
        if (s.stop != Status::Pending && s.stop != Status::Complete) {
            continue;
        }
        auto in = inputs;
        if (frame >= 0) {
            unsigned e = a.lane % b.layout.episodes;
            in = {{u32(frame == 0 && (e & 4)), u32(frame == 1 && (e & 2)), u32(frame == 3 && (e & 1)),
                   u32(frame == 3)}};
        }
        start_frame(s,fuel,frame==staged_inputs?nullptr:in.port);
    }
}

// A denied instruction cannot even descend a pending CALL. Resolve just the
// address register against a copy of the bindings before admitting the leaf.
__device__ u64 debit(const Program& p,Lane& s,u32 touched) {
    Row r=row(p,s);
    u8 map[8];
    for(int i=0;i<8;++i) map[i]=(s.depth && i<4)?reg(s,i):i;
    while(r.op==Op::Call) {
        u8 child[]{map[r.x],map[r.y],map[r.z],map[r.k&255]};
        for(int j=0;j<4;++j) map[j]=child[j];
        r=p.defs[r.k>>8][0];
    }
    if(r.op!=Op::Ld && r.op!=Op::St) return 1;
    u32 addr=s.regs[map[r.op==Op::Ld?r.y:r.x]];
    return addr<16 && !(touched&(1u<<addr))?1ull+s.ports[3]:1;
}

__global__ void dictionary_kernel(Batch b,dict::Settings cfg) {
    for (u64 i=u64(blockIdx.x)*blockDim.x+threadIdx.x;i<b.count;i+=u64(gridDim.x)*blockDim.x) {
        auto a=locate(b,i);
        auto& w=*reinterpret_cast<dict::World*>(a.world+b.layout.dictionary);
        u32 e=a.lane%b.layout.episodes;
        auto& s=*a.state;
        const auto& p=*reinterpret_cast<const Program*>(material(b,a));
        const auto& trace=w.panel[e];
        auto& t=w.trials[a.slot][e];
        t={};
        u64 wallet=trace.opening;
        for(u32 f=0;f<trace.length;++f) {
            start_frame(s,cfg.frame,trace.ports[f]);
            do {
                u64 slice=cfg.slice;
                while(runnable(s)) {
                    if(slice && s.frame_left && s.lifetime_left) {
                        auto cost=debit(p,s,*bitmap(b,a));
                        if(cost>wallet) {stop(s,Status::CreditLimit);break;}
                        wallet-=cost;
                    }
                    if(!admit(s,1,slice)) break;
                    leaf(b,a,p,cfg.pressure ? t.executed : nullptr);
                }
            } while(s.stop==Status::Yield && !cfg.one_slice);
            dict::observe(t,trace,f,s.stop,s.work,wallet,s.delivered_valid,s.delivered,
                          words(b,a),e>=dict::selection);
            if(s.stop!=Status::Complete) break;
        }
        t.mask=*bitmap(b,a);
    }
}

__global__ void dictionary_slots(Batch b,dict::Settings cfg,bool breed,bool matched=false) {
    for(u64 i=u64(blockIdx.x)*blockDim.x+threadIdx.x;i<b.count/b.layout.episodes;
        i+=u64(gridDim.x)*blockDim.x) {
        auto a=locate(b,i*b.layout.episodes);
        auto& w=*reinterpret_cast<dict::World*>(a.world+b.layout.dictionary);
        auto programs=reinterpret_cast<const Program*>(a.world+b.active_bank);
        if(!breed) {
            if(!a.slot && cfg.permuted) dict::prioritize(w,cfg,b.layout.population);
            bool work = matched && dict::work_only(reinterpret_cast<dict::Contest*>(&w)->input,
                                                    cfg.generation);
            w.ranks[a.slot]=dict::score(w,a.slot,b.layout.episodes,programs[a.slot],cfg.deferred,
                                        work,cfg.ordering);
        } else {
            auto dest=reinterpret_cast<Program*>(a.world+b.layout.offspring-b.active_bank);
            auto scratch=reinterpret_cast<lab::Scratch*>(a.world+b.layout.scratch);
            bool neutral=matched && reinterpret_cast<dict::Contest*>(&w)->input.neutral;
            cfg.four = matched && reinterpret_cast<dict::Contest*>(&w)->input.tournament == 4;
            dict::breed(w,programs,dest[a.slot],scratch[a.slot],cfg,a.slot,b.layout.population,neutral);
        }
    }
}

__global__ void matched_turn(Batch b, dict::Settings cfg, bool finish, u32 first) {
    auto base = b.worlds + blockIdx.x * b.layout.world_bytes;
    auto& c = *reinterpret_cast<dict::Contest*>(base + b.layout.dictionary);
    auto g = cfg.generation;
    auto s = threadIdx.x;
    if (!finish) {
        if (!s)
            c.w.id = c.input.id;
        if (s < dict::selection)
            c.w.panel[s] = c.input.panels[g][s];
        return;
    }
    auto parents = reinterpret_cast<const Program*>(base + b.active_bank);
    auto children = reinterpret_cast<const Program*>(base + b.layout.offspring - b.active_bank);
    dict::record_slot(c, cfg, s, parents, children);
    __syncthreads();
    if (!s) {
        auto& t = c.history[g];
        t.priority_draws = c.w.priority_draws;
        t.reserved = 0;
        if (cfg.continuation) {
            t.after = {};
            c.ledger[g].main = 0;
            return;
        }
        dict::advance_track(t, g == first ? c.input.initial : c.history[g-1].after, g);
        dict::advance_main(c,g,first);
    }
}

__global__ void vm_kernel(Batch b, u64 allowance) {
    for (u64 i = u64(blockIdx.x) * blockDim.x + threadIdx.x; i < b.count;
         i += u64(gridDim.x) * blockDim.x) {
        auto a = locate(b, i);
        auto& s = *a.state;
        auto slice = allowance;
        const auto& p = *reinterpret_cast<const Program*>(material(b, a));
        while (runnable(s) && admit(s, 1, slice)) {
            leaf(b, a, p);
        }
        if (s.stop == Status::Yield) {
            atomicExch(&b.counters->yielded, 1);
        }
    }
}

__device__ u8 read_site(const Lane& s, const u8* old, Wiring w, u32 i) {
    for (int k = 0; k < 4; ++k) {
        if (w.input[k] == i) {
            return s.ports[k] & 1;
        }
    }
    return old[i];
}

__global__ void ring_kernel(Batch b, u64 allowance, Wiring w) {
    __shared__ bool run;
    for (u64 i = blockIdx.x; i < b.count; i += gridDim.x) {
        auto a = locate(b, i);
        auto& s = *a.state;
        if (!threadIdx.x) {
            auto slice = allowance;
            run = runnable(s) && admit(s, b.layout.sites, slice);
            if (s.stop == Status::Yield) {
                atomicExch(&b.counters->yielded, 1);
            }
        }
        __syncthreads();
        if (run) {
            auto old = signals(b, a, s.bank), next = signals(b, a, 1 - s.bank);
            u32 n = b.layout.sites;
            for (u64 j = threadIdx.x; j < n; j += blockDim.x) {
                u32 index = 4 * read_site(s, old, w, j ? j - 1 : n - 1) + 2 * read_site(s, old, w, j) +
                            read_site(s, old, w, j + 1 == n ? 0 : j + 1);
                next[j] = (material(b, a)[j] >> index) & 1;
            }
            __syncthreads();
            if (!threadIdx.x) {
                s.bank = 1 - s.bank;
                s.valid = true;
                s.staged = next[w.output];
                close_frame(s);
            }
        }
        __syncthreads();
    }
}

__global__ void summary_kernel(Batch b) {
    for (u64 i = u64(blockIdx.x) * blockDim.x + threadIdx.x; i < b.count;
         i += u64(gridDim.x) * blockDim.x) {
        auto a = locate(b, i);
        auto& s = *a.state;
        auto& total = b.counters->total;
        unsigned e = a.lane % b.layout.episodes;
        unsigned answer = (e & 1) ? ((e >> 1) & 1) : ((e >> 2) & 1);
        if (s.stop == Status::Complete) {
            atomicAdd(&total.completed, 1ULL);
            if (s.delivered_valid && s.delivered == answer) {
                atomicAdd(&total.correct, 1ULL);
            }
        }
        if (s.stop == Status::Fault) {
            atomicAdd(&total.faults, 1ULL);
        }
        atomicAdd(&total.work, s.work);
        atomicAdd(&total.invocation, s.invoke_price);
        if (b.layout.vm && e == 0) {
            const auto& p = *reinterpret_cast<const Program*>(material(b, a));
            atomicAdd(&total.carry, p.carry);
        }
    }
}

__global__ void score_kernel(Batch b) {
    for (u64 i = u64(blockIdx.x) * blockDim.x + threadIdx.x; i < b.count / b.layout.episodes;
         i += u64(gridDim.x) * blockDim.x) {
        auto a = locate(b, i * b.layout.episodes);
        lab::Score score{};
        if (b.layout.vm) {
            const auto& p = *reinterpret_cast<Program*>(material(b, a));
            score.bytes = lab::genome_bytes(p);
            score.carry = p.carry;
        } else {
            score.bytes = 4 + 2ull * b.layout.sites;
        }
        for (u32 e = 0; e < b.layout.episodes; ++e) {
            const Lane& s = a.state[e];
            u32 answer = (e & 1) ? ((e >> 1) & 1) : (e >> 2);
            score.completed += s.stop == Status::Complete;
            score.correct += s.stop == Status::Complete && s.delivered_valid && s.delivered == answer;
            score.faults += s.stop == Status::Fault;
            score.work += s.work;
            score.invocation += s.invoke_price;
        }
        reinterpret_cast<lab::Score*>(a.world + b.layout.scores)[a.slot] = score;
    }
}

__global__ void breed_kernel(Batch b, u64 seed, u32 generation, lab::Price price, bool neutral,
                             bool scripted) {
    for (u64 i = u64(blockIdx.x) * blockDim.x + threadIdx.x; i < b.count / b.layout.episodes;
         i += u64(gridDim.x) * blockDim.x) {
        auto a = locate(b, i * b.layout.episodes);
        u32 rep = *reinterpret_cast<u32*>(a.world + b.layout.replicate);
        u32 s = a.slot;
        lab::Stream pick{seed, rep, generation, s, neutral ? 5u : 3u}, edit{seed, rep, generation, s, 4};
        auto script =
            scripted ? reinterpret_cast<lab::Script*>(a.world + b.layout.scripts) + s : nullptr;
        auto scores = reinterpret_cast<lab::Score*>(a.world + b.layout.scores);
        auto r = lab::select(scores, b.layout.population, pick, script, neutral);
        auto parent = a.world + b.active_bank + r.parent * b.layout.genome_stride;
        auto dest = a.world + (b.layout.offspring - b.active_bank) + s * b.layout.genome_stride;
        if (b.layout.vm) {
            auto& scratch = reinterpret_cast<lab::Scratch*>(a.world + b.layout.scratch)[s];
            lab::breed_vm(*reinterpret_cast<Program*>(dest), *reinterpret_cast<const Program*>(parent),
                          r, edit, script, scratch, price);
        } else {
            lab::breed_ring(dest, parent, b.layout.sites, b.layout.site_capacity, r, edit, script);
        }
        if (pick.exhausted || edit.exhausted) {
            r.result = lab::Result::DrawLimit;
        }
        if (r.result == lab::Result::DrawLimit || r.result == lab::Result::Overflow) {
            atomicMax(&b.counters->breed_error, unsigned(r.result));
        }
        reinterpret_cast<lab::Receipt*>(a.world + b.layout.receipts)[s] = r;
    }
}

unsigned blocks(u64 n) {
    return n > 65535 ? 65535 : unsigned(n ? n : 1);
}

unsigned grid(Batch b) {
    return blocks((b.count + threads - 1) / threads);
}
} // namespace

void reset(Batch b, u64 lifetime) {
    reset_kernel<<<grid(b), threads>>>(b, lifetime);
}

void begin(Batch b, u64 fuel, Inputs inputs, int frame) {
    begin_kernel<<<grid(b), threads>>>(b, fuel, inputs, frame);
}

void advance(Batch b, u64 slice, Wiring wiring) {
    if (b.layout.vm) {
        vm_kernel<<<grid(b), threads>>>(b, slice);
    } else {
        ring_kernel<<<blocks(b.count), threads>>>(b, slice, wiring);
    }
}

void summarize(Batch b) {
    summary_kernel<<<grid(b), threads>>>(b);
}

void score_slots(Batch b) {
    score_kernel<<<blocks((b.count / b.layout.episodes + threads - 1) / threads), threads>>>(b);
}

void breed_slots(Batch b, u64 seed, u32 generation, lab::Price price, bool neutral, bool scripted) {
    breed_kernel<<<blocks((b.count / b.layout.episodes + threads - 1) / threads), threads>>>(
        b, seed, generation, price, neutral, scripted);
}

void dictionary(Batch b,dict::Settings cfg) {
    dictionary_kernel<<<grid(b),threads>>>(b,cfg);
    auto n=blocks((b.count/b.layout.episodes+threads-1)/threads);
    dictionary_slots<<<n,threads>>>(b,cfg,false);
    if(cfg.breed) dictionary_slots<<<n,threads>>>(b,cfg,true);
}

void compete(Batch b, dict::Settings cfg, u32 end, WindowEvents* events) {
    auto first = cfg.generation;
    auto worlds = unsigned(b.count / (dict::slots * dict::selection));
    auto n = blocks((worlds * dict::slots + threads - 1) / threads);
    // Each child reads the completed rank bank and writes its own slot.
    // Spread the small, irregular edit grid independently of scoring.
    auto breed_threads = cfg.continuation ? 4u : threads;
    auto breed_blocks = blocks((worlds * dict::slots + breed_threads - 1) / breed_threads);
    for (; cfg.generation < end; ++cfg.generation) {
        reset(b, cfg.lifetime);
        matched_turn<<<worlds, dict::slots>>>(b, cfg, false, first);
        if (events) events->mark();
        dictionary_kernel<<<grid(b), threads>>>(b, cfg);
        if (events) events->mark();
        auto logical = cfg;
        logical.generation += cfg.base;
        dictionary_slots<<<n, threads>>>(b, logical, false, true);
        if (events) events->mark();
        if (cfg.continuation || cfg.generation + 1 < dict::turns)
            dictionary_slots<<<breed_blocks, breed_threads>>>(b, logical, true, true);
        if (events) events->mark();
        matched_turn<<<worlds, dict::slots>>>(b, cfg, true, first);
        if (events) events->mark();
        b.active_bank = b.layout.offspring - b.active_bank;
    }
}

void warm_kernels() {
    Batch b{};
    reset(b, 1);
    begin(b, 1, {}, 0);
    advance(b, 1, {});
    b.layout.vm = true;
    advance(b, 1, {});
    summarize(b);
    b.layout.episodes = 8;
    dictionary(b,{});
    score_slots(b);
    breed_slots(b, 0, 0, {}, false, false);
}
} // namespace ae::gpu
