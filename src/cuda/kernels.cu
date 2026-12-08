#include "layout.hpp"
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
    return a.world + a.slot * b.layout.genome_stride;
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

__device__ void leaf(Batch b, Address a, const Program& p) {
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
        for (int n = 0; n < 4; ++n) {
            s.ports[n] = in.port[n];
        }
        s.frame_left = fuel;
        s.minimum = 0;
        s.valid = false;
        s.delivered_valid = false;
        s.root = 0;
        s.depth = 0;
        s.stop = Status::Active;
        for (auto& r : s.regs) {
            r = 0;
        }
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

void warm_kernels() {
    Batch b{};
    reset(b, 1);
    begin(b, 1, {}, 0);
    advance(b, 1, {});
    b.layout.vm = true;
    advance(b, 1, {});
    summarize(b);
}
} // namespace ae::gpu
