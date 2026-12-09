#pragma once
#include <cstdint>

#ifdef __CUDACC__
#define AE_RANDOM_FN __host__ __device__ inline
#else
#define AE_RANDOM_FN inline
#endif
namespace ae {
AE_RANDOM_FN void philox_block(std::uint32_t* c, std::uint32_t lo, std::uint32_t hi) {
    for (int i = 0; i < 10; ++i) {
        std::uint64_t left = std::uint64_t(0xd2511f53u) * c[0],
                      right = std::uint64_t(0xcd9e8d57u) * c[2];
        std::uint32_t next0 = std::uint32_t(right >> 32) ^ c[1] ^ lo,
                      next2 = std::uint32_t(left >> 32) ^ c[3] ^ hi;
        c[0] = next0;
        c[1] = std::uint32_t(right);
        c[2] = next2;
        c[3] = std::uint32_t(left);
        lo += 0x9e3779b9u;
        hi += 0xbb67ae85u;
    }
}
} // namespace ae

#undef AE_RANDOM_FN
