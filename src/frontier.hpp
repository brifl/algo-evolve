#pragma once
#include "laboratory.hpp"

namespace ae {
Json logical(const Frame& frame);
Json logical(const VmState& state);
Json logical(const Frame& frame, const Bytes& signals);
VmState decode_vm(const Json& j, const Genome& material, const Lab& l);
std::pair<Frame, Bytes> decode_ring(const Json& j, const Lab& l);
Json lane_record(Word rep, Word slot, Word episode, const Material& m, Json state);
Json episode_trace(Word slot, Word episode, const Json& state, Count carry);
void check_lane(const Json& lane, Word rep, Word slot, Word episode, const Material& material);
} // namespace ae
