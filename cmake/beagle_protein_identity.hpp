// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace aioi_beagle {

// This is the padded 20 x 21 CPU representation. The final column
// belongs to compact missing tips and is never a partial coefficient.
inline bool protein_identity_matrix(const double* matrix) {
    static const double diagonal[39]={0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1};
    for(int i=0;i<20;++i)
        if(std::memcmp(matrix+21*i,diagonal+19-i,20*sizeof(double))) return false;
    return true;
}

// Evaluate one category of a compact-tip/partial update. When the
// partial edge has zero length, each dot is its diagonal term plus
// zeros. Retain the addition for signed zero and subnormal handling.
// A rejected category is recomputed from the disjoint input.
inline bool protein_identity_states(double* dest,const int* states,const double* partials,
                                    const double* tip,const double* matrix,int patterns) {
    if(patterns<=0) return true;
    if(!protein_identity_matrix(matrix)) return false;
    const auto d=reinterpret_cast<std::uintptr_t>(dest),p=reinterpret_cast<std::uintptr_t>(partials);
    const auto count=static_cast<std::size_t>(patterns)*20;
    if((d<p?p-d:d-p)<count*sizeof(double)) return false;
    alignas(32) double columns[21][20];
    for(int j=0;j<=20;++j) for(int i=0;i<20;++i) columns[j][i]=tip[i*21+j];
    for(std::size_t s=0;s<count;s+=20) {
        const double* column=columns[states[s/20]];
        unsigned invalid=0;
        for(std::size_t j=0;j<20;++j) {
            const double value=partials[s+j];
            std::uint64_t bits;
            std::memcpy(&bits,&value,sizeof bits);
            // Negative values, infinities and NaNs require the full dot.
            invalid|=bits>=0x7ff0000000000000ULL;
            dest[s+j]=column[j]*(value+0.);
        }
        if(invalid) return false;
    }
    return true;
}

}
