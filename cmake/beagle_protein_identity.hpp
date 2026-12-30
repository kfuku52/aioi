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

// For a zero-length tip edge only one parent contributes at an
// observed site. Skip the other 19 dots only for values in [0,2].
// This ensures each omitted dot is finite and nonnegative, so its
// product with the off-diagonal coefficient is positive zero.
inline bool bounded_protein_values(const double* row) {
    unsigned bad=0;
    for(int i=0;i<20;++i) {
        std::uint64_t bits;
        std::memcpy(&bits,row+i,sizeof bits);
        bad|=bits>0x4000000000000000ULL;
    }
    return !bad;
}

// A single identity operand replaces its projection with the input
// plus zero. A nonfinite entry could otherwise propagate to *every*
// parent through a zero coefficient. Refuse the whole category first.
inline bool protein_identity_operand(const double* matrix,const double* rows,int patterns) {
    if(patterns<8 || !protein_identity_matrix(matrix)) return false;
    for(int site=0;site<patterns;++site,rows+=20)
        if(!bounded_protein_values(rows)) return false;
    return true;
}

inline bool protein_identity_tip(double* dest,const int* states,const double* partials,
                                const double* tip,const double* matrix,int patterns) {
    if(!protein_identity_matrix(tip)) return false;
    int gaps=0;
    for(int s=0;s<patterns;++s)
        if(states[s]==20 && ++gaps>patterns/8) return false;
    for(int i=0;i<20;++i) if(!bounded_protein_values(matrix+21*i)) return false;
    for(int s=0;s<patterns;++s,dest+=20,partials+=20) {
        if(!bounded_protein_values(partials)) return false;
        const int state=states[s];
        if(state!=20) std::memset(dest,0,20*sizeof(double));
        const int first=state==20?0:state,last=state==20?20:state+1;
        for(int i=first;i<last;++i) {
            const double* row=matrix+21*i;
            double even=0.,odd=0.;
            for(int j=0;j<20;j+=2) {
                even+=row[j]*partials[j];
                odd+=row[j+1]*partials[j+1];
            }
            dest[i]=tip[i*21+state]*(even+odd);
        }
    }
    return true;
}

// Evaluate one category of a compact-tip/partial update. When the
// partial edge has zero length, each dot is its diagonal term plus
// zeros. Retain the addition for signed zero and subnormal handling.
// A rejected category is recomputed from the disjoint input.
inline bool protein_identity_states(double* dest,const int* states,const double* partials,
                                    const double* tip,const double* matrix,int patterns) {
    if(patterns<=0) return true;
    const auto d=reinterpret_cast<std::uintptr_t>(dest),p=reinterpret_cast<std::uintptr_t>(partials);
    const auto count=static_cast<std::size_t>(patterns)*20;
    if((d<p?p-d:d-p)<count*sizeof(double)) return false;
    if(!protein_identity_matrix(matrix)) return protein_identity_tip(dest,states,partials,tip,matrix,patterns);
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
