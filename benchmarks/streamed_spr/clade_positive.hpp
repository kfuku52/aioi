#pragma once

// Standalone, unit exposures, full detection, uniform origins. The caller
// supplies complete, disjoint target intervals from joint_probe::Partition.
#include "clade_joint.hpp"
#include <cfenv>
#include <limits>
#include <map>
#include <memory>

namespace positive_probe {
using namespace joint_probe;

// Nonnegative outward arithmetic. Keep structural zeros exact. A positive
// product can round to zero, in which case the successor still covers it.
inline double up(double x) { return std::nextafter(x, INFINITY); }
inline double down(double x) { return std::nextafter(x, -INFINITY); }
inline double add(double a, double b) { return a && b ? up(a+b) : a+b; }
inline double mul(double a, double b) { return a && b ? up(a*b) : 0.; }

// ln(m) = 2 atanh((m-1)/(m+1)). On [1,2) the geometric
// remainder after the loop is less than three times the next power.
inline double log_power(int e) {
    return up(e*(e<0?0x1.62e42fefa39efp-1:0x1.62e42fefa39f0p-1));
}
inline double log_upper(double x) {
    check(std::isnormal(x) && x>0,"Unsafe logarithm");
    int e=std::ilogb(x);
    const double m=std::scalbn(x,-e);
    const double t=up((m-1)/down(m+1)), square=mul(t,t);
    double sum=0,term=t;
    for(unsigned k=1;k<36;k+=2) {
        sum=add(sum,up(term/k));
        term=mul(term,square);
    }
    return up(add(2*sum,mul(3,term))+log_power(e));
}

struct Row {
    std::vector<double> x;
    int power = 0;
    double low=0;
    void normalize(double inflation=1) {
        const double high = *std::max_element(x.begin(),x.end());
        check(std::isnormal(high) && high>0, "Unsafe inside scale");
        int shift = std::ilogb(high);
        const double by = std::scalbn(inflation,-shift);
        low=INFINITY;
        for(double& v:x) {
            v=inflation==1?mul(v,by):v*by;
            low=std::min(low,v);
        }
        power += shift;
        check(std::abs(power)<10000000, "Inside exponent out of range");
    }
    // Only alternatives with the very same labels may be combined here.
    void combine(const Row& b, bool maximum) {
        if(x.empty()) { *this=b; return; }
        const int p=std::max(power,b.power);
        const auto scale=[&](int e){ return std::scalbn(1.,std::max(-1022,e-p)); };
        const double l=scale(power), r=scale(b.power);
        for(size_t i=0;i<x.size();++i) {
            const double a=mul(l,x[i]), c=mul(r,b.x[i]);
            x[i]=maximum ? std::max(a,c) : add(a,c);
        }
        power=p;
        low=0; // recompute before using the batched roundoff allowance
    }
    void weight(double w) {
        for(double& v:x) v=mul(v,w);
        low=0;
    }
};

// A positive elimination of the full transfer system. For outside sum t,
// the solved node and its entire subtree have affine responses z+h*t and
// u+g*t. Each child's outside sum includes its sibling's entire response.
// Eliminate the two coupled sums at their parent, then propagate t down.
class Operator {
    struct Branch {
        NodeId l=0,r=0;
        size_t size=1;
        double s=0,d=0,t=0,loss=0,divisor=0;
        double inv=0,left=0,right=0,h=0,g=0,pivot=0,gl=0,gr=0;
    };
    std::vector<Branch> a;
    std::vector<NodeId> order;
    NodeId root;
    std::map<std::string,NodeId> tips;
    double correction=0;
    // For strictly positive operands and bounded coefficients, every
    // monomial in a solve is short and every nonzero intermediate normal.
    // Pay for all rounding at normalization. Otherwise round each operation.
    bool batched=true;
    template<bool Batch> struct Math {
        static double plus(double x,double y) { return Batch?x+y:add(x,y); }
        static double times(double x,double y) { return Batch?x*y:mul(x,y); }
    };
    template<bool Batch=false>
    std::vector<double> means(const std::vector<double>& x) const {
        constexpr auto plus=Math<Batch>::plus, times=Math<Batch>::times;
        auto sums=x;
        for(auto i:order) {
            const auto& b=a[i];
            if(b.size>1) sums[i]=plus(sums[i],plus(sums[b.l],sums[b.r]));
        }
        sums[root]=0;
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto& b=a[*it];
            if(b.size==1) continue;
            const double l=sums[b.l],r=sums[b.r];
            sums[b.l]=plus(sums[*it],r);
            sums[b.r]=plus(sums[*it],l);
        }
        for(size_t i=0;i<a.size();++i) sums[i]=times(sums[i],a[i].divisor);
        return sums;
    }
    template<bool Batch=false>
    Row solve(Row y) const {
        constexpr auto plus=Math<Batch>::plus, times=Math<Batch>::times;
        std::vector<double> total(a.size()), outside(a.size());
        for(auto i:order) {
            const auto& b=a[i];
            if(b.size==1) { total[i]=y.x[i]=times(b.inv,y.x[i]); continue; }
            const auto l=b.l,r=b.r;
            const double vl=times(b.pivot,plus(total[l],times(a[l].g,total[r])));
            const double vr=times(b.pivot,plus(total[r],times(a[r].g,total[l])));
            outside[l]=vr;
            outside[r]=vl;
            const double dl=times(b.left,plus(y.x[l],times(a[l].h,vr)));
            const double dr=times(b.right,plus(y.x[r],times(a[r].h,vl)));
            y.x[i]=times(b.inv,plus(y.x[i],plus(dl,dr)));
            total[i]=plus(y.x[i],plus(vl,vr));
        }
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto i=*it;
            const auto& b=a[i];
            y.x[i]=plus(y.x[i],times(b.h,outside[i]));
            if(b.size==1) continue;
            outside[b.l]=plus(outside[b.l],times(b.gr,outside[i]));
            outside[b.r]=plus(outside[b.r],times(b.gl,outside[i]));
        }
        y.normalize(Batch?1+64*double(a.size()+1)*std::numeric_limits<double>::epsilon():1);
        return y;
    }
public:
    double min_pivot=1;
    size_t recipients=0;
    Operator(const Tree& species, const std::map<std::string,std::string>& mapping,
             DtlParameters rates, const UndatedDtl& model)
        : a(species.nodes.size()), order(postorder(species)), root(species.root) {
        check(std::numeric_limits<double>::is_iec559 && std::fegetround()==FE_TONEAREST &&
              std::nextafter(0.,1.)>0 && std::numeric_limits<double>::min()*.5>0,
              "Need nearest binary64 with gradual underflow");
        check(model.finite_process_bound()<1 && model.extinction_residual()<1e-11,
              "Missing process or extinction certificate");
        for(auto i:order) {
            auto& b=a[i];
            const auto& n=species.nodes[i];
            if(n.leaf()) tips.emplace(n.label,i);
            else {
                b.l=n.children.at(0); b.r=n.children.at(1);
                b.size+=a[b.l].size+a[b.r].size;
            }
        }
        std::vector<size_t> count(a.size());
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto i=*it;
            auto& b=a[i];
            if(b.size>1) {
                count[b.l]=count[i]+a[b.r].size;
                count[b.r]=count[i]+a[b.l].size;
            }
            recipients+=count[i];
            b.divisor=count[i]?up(1./double(count[i])):0;
            const double t=count[i]?rates.transfer:0.;
            const double den=down(down(down(1+rates.duplication)+t)+rates.loss);
            b.s=up(1/den); b.d=up(rates.duplication/den);
            b.t=t?up(t/den):0; b.loss=up(rates.loss/den);
        }
        // A supersolution of the observation fixed point covers the
        // minimal extinction. Test every inequality after inflating E.
        auto e=model.extinction();
        for(double& y:e) {
            y=up(y+1.e-10);
            check(y>0 && y<1, "Invalid extinction bracket");
        }
        const auto w=means(e);
        double z=0;
        for(auto i:order) {
            auto& b=a[i];
            const auto l=b.l,r=b.r;
            const double spec=b.size>1?mul(b.s,mul(e[l],e[r])):0;
            const double rhs=add(add(b.loss,spec),mul(e[i],add(mul(b.d,e[i]),mul(b.t,w[i]))));
            check(rhs<=e[i],"Extinction supersolution failed");
            z=down(z+down(1-e[i]));
            const double diag=down(1-add(mul(2*b.d,e[i]),mul(b.t,w[i])));
            check(diag>.01,"Unsafe diagonal");
            b.inv=up(1/diag);
            const double c=mul(mul(b.t,e[i]),b.divisor);
            if(b.size==1) { b.g=b.h=mul(c,b.inv); continue; }
            b.left=mul(b.s,e[r]); b.right=mul(b.s,e[l]);
            const double pivot=down(1-mul(a[l].g,a[r].g));
            check(pivot>.01,"Unsafe sibling pivot");
            min_pivot=std::min(min_pivot,pivot);
            b.pivot=up(1/pivot);
            const double gl=mul(b.pivot,mul(a[l].g,add(1,a[r].g)));
            const double gr=mul(b.pivot,mul(a[r].g,add(1,a[l].g)));
            b.gl=add(1,gl); b.gr=add(1,gr);
            const double dl=mul(b.left,mul(a[l].h,b.gr));
            const double dr=mul(b.right,mul(a[r].h,b.gl));
            b.h=mul(b.inv,add(c,add(dl,dr)));
            b.g=add(b.h,add(gl,gr));
            check(std::isfinite(b.g),"Unsafe elimination");
        }
        // q=1/n cancels in sum(F)/sum(1-E). One copy divisor at the root.
        for(const auto& b:a)
            for(double v:{b.d,b.s,b.t,b.divisor,b.left,b.right,b.inv,b.h,b.g,b.pivot,b.gl,b.gr})
                if(v && !(v>=0x1p-48 && v<=0x1p16)) batched=false;
        check(z>0,"Unsafe ascertainment");
        correction=log_upper(up(1/z));
        std::vector<unsigned> copies(a.size());
        for(const auto& [label,s]:mapping) {
            const auto k=++copies[tips.at(s)];
            if(k>1) correction=up(correction+log_upper(up(1./k)));
        }
    }
    Row leaf(const std::string& s) const {
        Row y{std::vector<double>(a.size())};
        const auto i=tips.at(s);
        y.x[i]=a[i].s;
        return solve(std::move(y));
    }
    Row raw(const Row& u, const Row& v) const {
        if(batched && u.low>=0x1p-180 && v.low>=0x1p-180) return product<true>(u,v);
        return product<false>(u,v);
    }
    template<bool Batch>
    Row product(const Row& u,const Row& v) const {
        constexpr auto plus=Math<Batch>::plus, times=Math<Batch>::times;
        const auto wu=means<Batch>(u.x),wv=means<Batch>(v.x);
        Row y{std::vector<double>(a.size()),u.power+v.power};
        for(size_t i=0;i<a.size();++i) {
            const auto& b=a[i];
            const double d=times(2*b.d,times(u.x[i],v.x[i]));
            const double t=times(b.t,plus(times(u.x[i],wv[i]),times(v.x[i],wu[i])));
            const double s=b.size==1?0:times(b.s,plus(times(u.x[b.l],v.x[b.r]),times(u.x[b.r],v.x[b.l])));
            y.x[i]=plus(plus(d,t),s);
        }
        return solve<Batch>(std::move(y));
    }
    double score(const Row& y) const {
        double sum=0;
        for(double v:y.x) sum=add(sum,v);
        const double log_r=up(up(log_upper(sum)+log_power(y.power))+correction);
        check(std::isfinite(log_r),"Invalid root sum");
        // Extra separation from the floating production scorers. Their
        // entire solver and libm error is not certified by this margin.
        return up(log_r+1.e-5);
    }
};

// F covers a set of placements. Retain their possible root splits too.
// A parent rotation bypasses F and consumes the two grandchildren directly.
struct F;
using Ptr=std::shared_ptr<const F>;
struct F {
    Row row;
    std::vector<std::pair<Ptr,Ptr>> splits;
    bool internal() const { return !splits.empty(); }
};

class Bound {
    const Tree& gene;
    double eta;
    std::vector<Ptr> inside;
    static Ptr merge(Ptr x, const Ptr& y, const Ptr& z) {
        auto f=std::make_shared<F>(*x);
        for(const auto& p:{y,z}) {
            f->row.combine(p->row,true);
            f->splits.insert(f->splits.end(),p->splits.begin(),p->splits.end());
        }
        f->row.low=*std::min_element(f->row.x.begin(),f->row.x.end());
        return f;
    }
    Ptr join(const Ptr& l, const Ptr& r) const {
        auto f=std::make_shared<F>();
        f->splits.emplace_back(l,r);
        if(!eta || (!l->internal() && !r->internal())) {
            f->row=op.raw(l->row,r->row);
            return f;
        }
        if(eta<1) {
            f->row=op.raw(l->row,r->row);
            f->row.weight(up(1-eta));
        }
        auto rotate=[&](const F& v,const F& c) {
            Row best;
            for(const auto& [a,b]:v.splits) {
                auto term=[&](const Ptr& x,const Ptr& y) {
                    auto value=op.raw(op.raw(x->row,c.row),y->row);
                    value.weight(up(eta/(y->internal()?4.:2.)));
                    return value;
                };
                auto sum=term(a,b);
                sum.combine(term(b,a),false);
                best.combine(sum,true);
            }
            if(!best.x.empty()) f->row.combine(best,false);
        };
        rotate(*l,*r);
        rotate(*r,*l);
        f->row.normalize();
        return f;
    }
    Ptr envelope(const Ptr& cut,NodeId v) const {
        auto stem=join(cut,inside[v]);
        const auto& c=gene.nodes[v].children;
        if(c.empty()) return stem;
        auto left=join(envelope(cut,c[0]),inside[c[1]]);
        auto right=join(inside[c[0]],envelope(cut,c[1]));
        return merge(stem,left,right);
    }
    NodeId parent(NodeId v) const { return gene.nodes[v].parent.value(); }
    NodeId sibling(NodeId v) const {
        const auto& c=gene.nodes[parent(v)].children;
        return c[c.front()==v];
    }
public:
    Operator op;
    Bound(const Tree& t,const Tree& s,const std::map<std::string,std::string>& m,
          DtlParameters rates,double x,const UndatedDtl& dtl)
        : gene(t),eta(x),inside(t.nodes.size()),op(s,m,rates,dtl) {
        std::map<std::string,Ptr> leaves;
        std::map<std::pair<Ptr,Ptr>,Ptr> forks;
        for(auto v:postorder(gene)) {
            const auto& node=gene.nodes[v];
            if(node.leaf()) {
                const auto& species=m.at(node.label);
                auto& tip=leaves[species];
                if(!tip) tip=std::make_shared<F>(F{op.leaf(species),{}});
                inside[v]=tip;
            } else {
                const auto& a=inside[node.children[0]];
                const auto& b=inside[node.children[1]];
                auto& ptr=forks[{a,b}];
                if(!ptr) ptr=join(a,b);
                inside[v]=ptr;
            }
        }
    }
    double original() const { return op.score(inside[gene.root]->row); }

    class Lane {
        const Bound& b;
        std::vector<Ptr> reduced;
        std::optional<NodeId> active;
        std::vector<NodeId> path;
        void prepare(NodeId cut) {
            if(active==cut) return;
            for(auto i:path) reduced[i]=b.inside[i];
            path.clear();
            active=cut;
            auto i=b.parent(cut);
            path.push_back(i);
            reduced[i]=b.inside[b.sibling(cut)];
            while(b.parent(i)!=b.gene.root) {
                const auto p=b.parent(i);
                reduced[p]=b.join(reduced[i],b.inside[b.sibling(i)]);
                path.push_back(p);
                i=p;
            }
        }
    public:
        explicit Lane(const Bound& bound):b(bound),reduced(b.inside) {}
        double upper(NodeId cut,NodeId v) {
            prepare(cut);
            auto graft=b.envelope(b.inside[cut],v);
            for(auto i=v;i!=b.gene.root;i=b.parent(i)) {
                if(b.parent(i)==b.parent(cut)) continue;
                graft=b.join(graft,reduced[b.sibling(i)]);
            }
            return b.op.score(graft->row);
        }
    };
};
}
