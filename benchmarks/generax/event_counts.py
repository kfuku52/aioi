"""Development-only marked undated DTL/X1 inside and full-history moments.

Rates are held fixed: the marks multiply event probabilities, not propensities.
The extinction PGF is differentiated too, so extinct side histories contribute.
Conditioning on a particular nonempty G cancels ascertainment; its normalizer
must NOT be differentiated when calculating E[N | G, fitted parameters].
No native runtime imports this module. Only uniform/crown, incomparable
recipients and constant undated propensities are supported.
"""
from collections import Counter
from functools import lru_cache
import math
import numpy as np
from trees import parse

EVENTS = ('D', 'T', 'L', 'X')


def shape(text):
    nodes, root = parse(text)
    def visit(i):
        c = nodes[i]['children']
        if not c:
            return nodes[i]['label']
        if len(c) != 2:
            raise ValueError('Binary rooted trees required')
        return tuple(sorted((visit(c[0]), visit(c[1])), key=str))
    return visit(root)


def tips(g):
    return (g,) if isinstance(g, str) else tuple(sorted(tips(g[0]) + tips(g[1])))


def signature(g):
    if isinstance(g, str):
        raise ValueError('A leaf has no branching signature')
    return tuple(sorted((tips(g[0]), tips(g[1]))))


def confidence(g, mapping):
    a, b = ({mapping[x] for x in tips(c)} for c in g)
    return len(a & b) / len(a | b)


def multiply(a, b):
    out = a * b[..., :1]
    out[..., 1:] += a[..., :1] * b[..., 1:]
    return out


def marked(a, k):
    out = a.copy()
    out[..., k + 1] += a[..., 0]
    return out


class CountInside:
    def __init__(self, species, mapping, rates, detection=None, origin='uniform', marks=None):
        self.arguments=dict(species=species,mapping=dict(mapping),rates=dict(rates),
                            detection=None if detection is None else dict(detection),origin=origin)
        self.nodes, root = parse(species)
        self.n = len(self.nodes)
        self.mapping = mapping
        self.children = [n['children'] for n in self.nodes]
        if any(len(c) not in (0, 2) for c in self.children):
            raise ValueError('Binary species tree required')
        descendants = {}
        def descend(i):
            descendants[i] = {i}.union(*(descend(c) for c in self.children[i]))
            return descendants[i]
        descend(root)
        self.rec = [[j for j in range(self.n) if j not in descendants[i] and i not in descendants[j]] for i in range(self.n)]
        self.leaves = {n['label']: i for i, n in enumerate(self.nodes) if not n['children']}
        if not set(mapping.values()) <= set(self.leaves):
            raise ValueError('Unknown mapped species')
        rho = detection or {s: 1. for s in self.leaves}
        if set(rho) != set(self.leaves) or any(not math.isfinite(v) or not 0 <= v <= 1 for v in rho.values()):
            raise ValueError('Invalid detection probabilities')
        self.rho = np.array([rho.get(n['label'], 0.) if not n['children'] else 0. for n in self.nodes])
        d, t, l = (rates[k] for k in ('duplication', 'transfer', 'loss'))
        if any(not math.isfinite(v) or v < 0 for v in (d, t, l)):
            raise ValueError('Invalid propensities')
        transfer = np.array([t if r else 0. for r in self.rec])
        den = 1 + d + transfer + l
        self.ps, self.pd, self.pt, self.pl = 1/den, d/den, transfer/den, l/den
        offspring=np.zeros((self.n,self.n))
        for i,c in enumerate(self.children):
            offspring[i,i]=2*self.pd[i]+self.pt[i]
            for j in self.rec[i]:offspring[i,j]+=self.pt[i]/len(self.rec[i])
            for j in c:offspring[i,j]+=self.ps[i]
        self.offspring_radius=float(max(abs(np.linalg.eigvals(offspring))))
        if self.offspring_radius>=1:
            raise ValueError('Full branching process is not subcritical')
        self.marks = np.ones(4) if marks is None else np.asarray(marks, dtype=float)
        if self.marks.shape != (4,) or np.any(self.marks <= 0) or not np.all(np.isfinite(self.marks)):
            raise ValueError('Four positive finite PGF marks required')
        self.q = np.full(self.n, 1/self.n) if origin == 'uniform' else np.eye(1, self.n, root)[0]
        if origin not in ('uniform', 'crown'):
            raise ValueError('Unsupported origin')
        self.e = self._extinction()
        self.a = self._hidden()
        self.system = np.eye(self.n) - self.a[:, :, 0]
        radius = max(abs(np.linalg.eigvals(self.a[:, :, 0])))
        self.hidden_radius=float(radius)
        if radius >= 1 - 1e-10:
            raise ValueError('Uncertified hidden contraction')
        self.extinction_derivatives = self._extinction_derivatives()
        # Hidden paths use extinction PGF derivatives, including extinct D/T/L.
        self.a = self._hidden(self.extinction_derivatives)
        self._inside_cache = {}

    def mean(self, value):
        return np.array([np.mean(value[r], axis=0) if r else np.zeros(value.shape[1:]) for r in self.rec])

    def _extinction(self):
        e = np.zeros(self.n)
        for iteration in range(100000):
            nxt = self.pl*self.marks[2] + self.pd*self.marks[0]*e*e
            nxt += self.pt*self.marks[1]*e*self.mean(e[:, None])[:, 0]
            for i, c in enumerate(self.children):
                nxt[i] += self.ps[i] * (e[c[0]]*e[c[1]] if c else 1-self.rho[i])
            if not np.all(np.isfinite(nxt)) or np.max(nxt) > 1e6:
                raise ValueError('Divergent extinction PGF')
            if np.max(abs(nxt-e)) < 2e-15:
                return nxt
            e = nxt
        raise ValueError('Extinction PGF did not converge')

    def _hidden(self, ed=None):
        e = np.zeros((self.n, 5)); e[:, 0] = self.e
        if ed is not None:
            e[:, 1:] = ed
        means = self.mean(e)
        a = np.zeros((self.n, self.n, 5))
        for i, c in enumerate(self.children):
            a[i, i] += 2*self.pd[i]*self.marks[0]*marked(e[i], 0)
            a[i, i] += self.pt[i]*self.marks[1]*marked(means[i], 1)
            for j in self.rec[i]:
                a[i, j] += self.pt[i]*self.marks[1]*marked(e[i], 1)/len(self.rec[i])
            if c:
                a[i, c[0]] += self.ps[i]*e[c[1]]
                a[i, c[1]] += self.ps[i]*e[c[0]]
        return a

    def _extinction_derivatives(self):
        source = np.zeros((self.n, 4))
        source[:, 0] = self.pd*self.marks[0]*self.e**2
        source[:, 1] = self.pt*self.marks[1]*self.e*self.mean(self.e[:, None])[:, 0]
        source[:, 2] = self.pl*self.marks[2]
        return np.linalg.solve(self.system, source)

    def close(self, source):
        value = np.zeros_like(source)
        value[:, 0] = np.linalg.solve(self.system, source[:, 0])
        rhs = source[:, 1:] + np.einsum('ijk,j->ik', self.a[:, :, 1:], value[:, 0])
        value[:, 1:] = np.linalg.solve(self.system, rhs)
        if not np.all(np.isfinite(value)) or np.min(value) < -1e-12:
            raise ValueError('Invalid marked inside')
        return value

    def join(self, u, utips, v, vtips):
        ca, cb = Counter(self.mapping[x] for x in utips), Counter(self.mapping[x] for x in vtips)
        factor = math.prod(1/math.comb(ca[s]+cb[s], ca[s]) for s in ca.keys() | cb.keys())
        source = 2*self.pd[:, None]*self.marks[0]*marked(multiply(u, v), 0)
        source += self.pt[:, None]*self.marks[1]*marked(multiply(u, self.mean(v)) + multiply(v, self.mean(u)), 1)
        for i, c in enumerate(self.children):
            if c:
                source[i] += self.ps[i]*(multiply(u[c[0]], v[c[1]])+multiply(v[c[0]], u[c[1]]))
        return self.close(source*factor)

    def inside(self, g, eta):
        key = (g, eta)
        if key in self._inside_cache:
            return self._inside_cache[key]
        if isinstance(g, str):
            source = np.zeros((self.n, 5)); i = self.leaves[self.mapping[g]]
            source[i, 0] = self.ps[i]*self.rho[i]
            result = self.close(source)
        else:
            u, v = g
            result = self.join(self.inside(u, eta), tips(u), self.inside(v, eta), tips(v))
            result *= 1-eta if any(not isinstance(c, str) for c in g) else 1
            for side in range(2):
                ab, c = g[side], g[1-side]
                if isinstance(ab, str):
                    continue
                for first, other in (ab, ab[::-1]):
                    raw = self.join(self.inside(first, eta), tips(first), self.inside(c, eta), tips(c))
                    outer = self.join(raw, tips(first)+tips(c), self.inside(other, eta), tips(other))
                    result += eta*self.marks[3]/(2*(1+int(not isinstance(other, str))))*marked(outer, 3)
        self._inside_cache[key] = result
        return result

    def evaluate(self, g, eta=0):
        if not 0 <= eta <= 1:
            raise ValueError('Invalid eta')
        if set(tips(g)) != set(self.mapping) or len(tips(g)) != len(self.mapping):
            raise ValueError('Gene labels and mapping differ')
        total = self.q @ self.inside(g, eta)
        if total[0] <= 0 or not np.all(np.isfinite(total)):
            raise ValueError('Zero/nonfinite likelihood')
        z = 1-self.q @ self.e
        return dict(log_unconditional=math.log(total[0]), log_likelihood=math.log(total[0])-math.log(z),
                    expected=dict(zip(EVENTS, (total[1:]/total[0]).tolist())),
                    mean_progeny_spectral_radius=self.offspring_radius,hidden_spectral_radius=self.hidden_radius,
                    extinction_residual=float(np.max(abs(self.system @ self.extinction_derivatives - self._extinction_source()))))

    def _extinction_source(self):
        source = np.zeros((self.n, 4))
        source[:, 0] = self.pd*self.marks[0]*self.e**2
        source[:, 1] = self.pt*self.marks[1]*self.e*self.mean(self.e[:, None])[:, 0]
        source[:, 2] = self.pl*self.marks[2]
        return source

    def variances(self,g,eta=0):
        """One-sided Richardson derivative of tilted conditional means.

        Unlike empirical sample variance this remains nonzero for rare events
        when no occurrence happens to appear in a finite diagnostic sample.
        """
        base=self.evaluate(g,eta)['expected'];out={}
        for j,event in enumerate(EVENTS):
            estimates=[]
            for h in (1e-4,5e-5):
                z=self.marks.copy();z[j]*=math.exp(-h)
                other=CountInside(**self.arguments,marks=z).evaluate(g,eta)['expected'][event]
                estimates.append((base[event]-other)/h)
            value=2*estimates[1]-estimates[0]
            if value < -1e-7:raise ValueError('Negative count variance')
            out[event]=max(0.,value)
        return out


def native_history(document):
    trees = {t['id']: t for t in document['trees']}
    h = trees['H']; nodes = {n['id']: n for n in h['nodes']}
    def subtree(i):
        n = nodes[i]
        return n['label'] if not n['children'] else tuple(sorted((subtree(c) for c in n['children']), key=str))
    events = document['reconciliations'][0]['events']
    ds = [subtree(e['lower_node']) for e in events if e['type'] == 'duplication']
    snodes={n['id']:n for n in trees['S']['nodes']}
    def species_clade(i):
        n=snodes[i]
        return (n['label'],) if not n['children'] else tuple(sorted(x for c in n['children'] for x in species_clade(c)))
    locations={__import__('json').dumps(signature(subtree(e['lower_node']))):species_clade(e['upper_node'])
               for e in events if e['type']=='duplication'}
    hidden_s = sum(e['type'] == 'speciation' and e.get('annotations', {}).get('observed_arity') == 1 for e in events)
    hidden_t = sum(e['type'] == 'transfer' and e.get('annotations', {}).get('observed_arity') == 1 for e in events)
    return dict(counts=dict(D=len(ds), T=sum(e['type'] == 'transfer' for e in events),
                            L=None, X=sum(len(t['blocks']) for t in document['transformations'])),
                frontier_nonobservations=hidden_s+hidden_t, duplications=ds,duplication_species=locations,tree=subtree(h['root']))


class CountSampler:
    """Exact conditional event sampler, including all extinct side histories.

    Parameters/rooted G are fixed. This is not parameter-integrated uncertainty.
    An excessive history aborts the diagnostic, never drops that draw.
    """
    def __init__(self, kernel, g, eta, seed=0):
        if np.any(kernel.marks != 1):
            raise ValueError('Sampling requires untilted event probabilities')
        self.k, self.g, self.eta = kernel, g, eta
        self.rng = np.random.default_rng(seed)
        self.value = lru_cache(None)(self._value)
        self.labels = lru_cache(None)(self._labels)

    def _labels(self, expr):
        return tips(expr[1]) if expr[0]=='F' else self.labels(expr[1])+self.labels(expr[2])

    def _value(self, expr):
        return self.k.inside(expr[1],self.eta) if expr[0]=='F' else self.k.join(
            self.value(expr[1]),self.labels(expr[1]),self.value(expr[2]),self.labels(expr[2]))

    def choose(self, options):
        weights = np.array([max(0.,x[0]) for x in options]); total = sum(weights)
        if not total > 0 or not math.isfinite(total):
            raise ValueError('Empty/nonfinite conditional sample')
        return options[int(self.rng.choice(len(options),p=weights/total))][1:]

    def draw(self, event_limit=100000):
        k=self.k; expr=('F',self.g)
        state=int(self.rng.choice(k.n,p=(k.q*self.value(expr)[:,0])/(k.q@self.value(expr)[:,0])))
        stack=[('observed',expr,state)]; counts=np.zeros(4,dtype=int); steps=0
        while stack:
            steps+=1
            if steps>event_limit:
                raise ValueError('Conditional sampler resource limit; whole diagnostic invalid')
            mode, expr, i=stack.pop()
            if mode=='empty':
                choices=[(k.pl[i],2,[]) ]
                choices.append((k.pd[i]*k.e[i]**2,0,[('empty',None,i)]*2))
                for j in k.rec[i]:
                    choices.append((k.pt[i]*k.e[i]*k.e[j]/len(k.rec[i]),1,[('empty',None,i),('empty',None,j)]))
                c=k.children[i]
                choices.append((k.ps[i]*(k.e[c[0]]*k.e[c[1]] if c else 1-k.rho[i]),None,
                                [('empty',None,s) for s in c]))
                event, tasks=self.choose(choices)
            elif expr[0]=='F' and not isinstance(expr[1],str):
                g=expr[1];a,b=g; base=('B',('F',a),('F',b))
                coeff=1-self.eta if any(not isinstance(c,str) for c in g) else 1.
                choices=[(coeff*self.value(base)[i,0],None,[('observed',base,i)])]
                for side in range(2):
                    ab,c=g[side],g[1-side]
                    if isinstance(ab,str):continue
                    for first,other in (ab,ab[::-1]):
                        term=('B',('B',('F',first),('F',c)),('F',other))
                        w=self.eta/(2*(1+int(not isinstance(other,str))))
                        choices.append((w*self.value(term)[i,0],3,[('observed',term,i)]))
                event,tasks=self.choose(choices)
            else:
                value=self.value(expr)[:,0];choices=[]
                choices.append((2*k.pd[i]*k.e[i]*value[i],0,[('empty',None,i),('observed',expr,i)]))
                for j in k.rec[i]:
                    p=k.pt[i]/len(k.rec[i])
                    choices.append((p*k.e[j]*value[i],1,[('empty',None,j),('observed',expr,i)]))
                    choices.append((p*k.e[i]*value[j],1,[('empty',None,i),('observed',expr,j)]))
                c=k.children[i]
                if c:
                    for first,other in (c,c[::-1]):
                        choices.append((k.ps[i]*k.e[other]*value[first],None,[('empty',None,other),('observed',expr,first)]))
                if expr[0]=='F':
                    leaf=expr[1]
                    w=k.ps[i]*k.rho[i] if i==k.leaves[k.mapping[leaf]] else 0.
                    choices.append((w,None,[]))
                else:
                    u,v=expr[1:];uv,vv=self.value(u)[:,0],self.value(v)[:,0]
                    ca,cb=Counter(k.mapping[x] for x in self.labels(u)),Counter(k.mapping[x] for x in self.labels(v))
                    factor=math.prod(1/math.comb(ca[s]+cb[s],ca[s]) for s in ca.keys()|cb.keys())
                    choices.append((factor*2*k.pd[i]*uv[i]*vv[i],0,[('observed',u,i),('observed',v,i)]))
                    for j in k.rec[i]:
                        p=factor*k.pt[i]/len(k.rec[i])
                        choices.append((p*uv[i]*vv[j],1,[('observed',u,i),('observed',v,j)]))
                        choices.append((p*vv[i]*uv[j],1,[('observed',v,i),('observed',u,j)]))
                    if c:
                        for first,other in (c,c[::-1]):
                            choices.append((factor*k.ps[i]*uv[first]*vv[other],None,[('observed',u,first),('observed',v,other)]))
                event,tasks=self.choose(choices)
            if event is not None:counts[event]+=1
            stack.extend(tasks)
        return counts
