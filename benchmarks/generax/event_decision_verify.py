"""Development-only independent D2/T2/X indicator PGF for native root mixtures.

The marked event can occur at most once: Z(2)/Z(1)-1 is its probability.
No native code imports this module. Monte Carlo error is checked against the
independent exact probability, including events absent from the native sample.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
import jsonschema
import fair_compare as f
from event_counts import CountInside, shape, tips, multiply, marked
from event_accuracy import species_clades, native_events, key


def native_environment():
    env=dict(f.ENV)
    if sys.platform.startswith('linux'):
        # setup-python exports its own lib directory. The C++ executable has
        # no Python dependency: test its embedded ELF paths consistently with
        # the collector, without weakening the collector's override rejection.
        env.pop('LD_LIBRARY_PATH',None);env.pop('LD_PRELOAD',None)
    return env


def reference_engine(binary):
    # Importing fair_compare does not run its CLI's Linux installation hook.
    # Keep exact native-library/plugin fingerprints on both supported hosts.
    if sys.platform.startswith('linux'):
        from fair_compare_linux import linux_engine
        return linux_engine(binary,native_environment())
    if sys.platform=='darwin':
        return f.engine(binary)
    raise RuntimeError('Event reference engine fingerprints require Linux or macOS')


class Indicator(CountInside):
    def __init__(self, *args, target, tilt=1., **kwargs):
        self.target=target;self.tilt=tilt
        super().__init__(*args, **kwargs)
        self.sp=species_clades(self.arguments['species'])

    def join(self, u, utips, v, vtips):
        result=super().join(u,utips,v,vtips)
        kind,*target=self.target
        if self.tilt==1 or kind=='X':return result
        utips,vtips=tuple(sorted(utips)),tuple(sorted(vtips))
        ca,cb=Counter(self.mapping[x] for x in utips),Counter(self.mapping[x] for x in vtips)
        factor=math.prod(1/math.comb(ca[x]+cb[x],ca[x]) for x in ca.keys()|cb.keys())
        source=np.zeros_like(result);ids={v:k for k,v in self.sp.items()}
        if kind=='D':
            pair,sp=target
            if key(sorted((utips,vtips)))!=key(pair):return result
            i=ids[tuple(sp)]
            source[i]=(self.tilt-1)*factor*2*self.pd[i]*marked(multiply(u[i],v[i]),0)
        elif kind=='T2':
            a,b,s,t=map(tuple,target)
            if (utips,vtips)==(a,b):donor,recipient=u,v
            elif (vtips,utips)==(a,b):donor,recipient=v,u
            else:return result
            i,j=ids[s],ids[t]
            if j not in self.rec[i]:return result
            source[i]=(self.tilt-1)*factor*self.pt[i]/len(self.rec[i])*marked(multiply(donor[i],recipient[j]),1)
        else:raise ValueError(kind)
        return result+self.close(source)

    def inside(self,g,eta):
        if self.target[0]!='X':return super().inside(g,eta)
        cache=(g,eta)
        if cache in self._inside_cache:return self._inside_cache[cache]
        if isinstance(g,str):return super().inside(g,eta)
        u,v=g
        result=self.join(self.inside(u,eta),tips(u),self.inside(v,eta),tips(v))
        result*=1-eta if any(not isinstance(c,str) for c in g) else 1
        for side in range(2):
            ab,c=g[side],g[1-side]
            if isinstance(ab,str):continue
            for first,other in (ab,ab[::-1]):
                raw=self.join(self.inside(first,eta),tips(first),self.inside(c,eta),tips(c))
                outer=self.join(raw,tips(first)+tips(c),self.inside(other,eta),tips(other))
                feature=['X',tips(g),tuple(sorted(tips(first)+tips(c))),tips(ab),tips(c)]
                tilt=self.tilt if key(feature)==key(self.target) else 1.
                result+=eta*tilt/(2*(1+int(not isinstance(other,str))))*marked(outer,3)
        self._inside_cache[cache]=result
        return result


class SplitIndicator(CountInside):
    def __init__(self, *args, daughters, event, **kwargs):
        self.daughters = daughters
        self.event = event
        super().__init__(*args, **kwargs)

    def join(self, u, utips, v, vtips):
        result = super().join(u, utips, v, vtips)
        if sorted((sorted(utips), sorted(vtips))) != self.daughters:
            return result
        ca, cb = (Counter(self.mapping[x] for x in leaves) for leaves in (utips, vtips))
        factor = math.prod(1 / math.comb(ca[x] + cb[x], ca[x]) for x in ca.keys() | cb.keys())
        if self.event == 'transfer':
            extra = self.pt[:, None] * marked(multiply(u, self.mean(v)) + multiply(v, self.mean(u)), 1)
        elif self.event == 'duplication':
            extra = 2 * self.pd[:, None] * marked(multiply(u, v), 0)
        else:
            extra = np.zeros_like(result)
            for i, children in enumerate(self.children):
                if children:
                    a, b = children
                    extra[i] = self.ps[i] * (multiply(u[a], v[b]) + multiply(v[a], u[b]))
        # Adding this contribution doubles the marked event's weight.
        return result + self.close(factor * extra)


def verify_split_counts(post, args, z):
    directed = Counter()
    for item in post['supports']:
        kind, *parts = item['feature']
        if kind == 'T2' and item['count']:
            directed[key(sorted(parts[:2]))] += item['count']
    splits = post['transfer_split_supports']
    observed = {key(row['daughters']): row['transfer_draws'] for row in splits}
    if observed != directed or len(observed) != len(splits):
        raise ValueError('T2 split totals differ from directed counts')
    draws = post['draws']
    for row in splits:
        if sum(row[k] for k in ('transfer_draws', 'duplication_draws', 'speciation_draws', 'absent_draws')) != draws:
            raise ValueError('Split alternatives do not partition all draws')
    roots = [shape(root['gene_tree_newick']) for root in post['roots']]
    for row in sorted(splits, key=lambda r: -r['transfer_draws'])[:4]:
        for event in ('transfer', 'duplication', 'speciation'):
            indicator = SplitIndicator(**args, daughters=row['daughters'], event=event)
            log_likelihoods = [indicator.evaluate(root, post['eta'])['log_likelihood'] for root in roots]
            exact = math.expm1(np.logaddexp.reduce(log_likelihoods) - z)
            tolerance = 6 * math.sqrt(max(exact * (1 - exact), 1 / draws) / draws) + 1 / draws
            if abs(row[event + '_draws'] / draws - exact) > tolerance:
                raise ValueError(('Split event posterior differs', event, row, exact, tolerance))


def verify(binary, output, draws=16384, decoder="viterbi", stability=None):
    checks=[];contracts=[]
    with tempfile.TemporaryDirectory(prefix='aioi-event-decision-') as tmp:
        w=Path(tmp)
        (w/'s').write_text('((A:1,B:1):1,C:2):1;\n')
        (w/'g').write_text('((a:.1,c:.1):.1,(b:.1,d:.1):.1);\n')
        (w/'m').write_text('gene\tspecies\na\tA\nb\tB\nc\tC\nd\tA\n')
        (w/'a').write_text('>a\nAACCGGTTAACC\n>b\nAACCAGTTAACC\n>c\nTTGGCCAATTGG\n>d\nTTGGCCACTTGG\n')
        f.dump(w/'r',dict(duplication=.12,transfer=.04,loss=.2))
        common=['evaluate','--species-tree',str(w/'s'),'--gene-tree',str(w/'g'),'--mapping',str(w/'m'),'--alignment',str(w/'a'),
                '--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(w/'r'),
                '--traceback-mode','viterbi_derivation','--root-support','off']
        def run(extra,code=0):
            p=subprocess.run([str(binary),*common,*extra],capture_output=True,text=True,timeout=120,env=native_environment())
            if p.returncode!=code:raise RuntimeError((p.returncode,p.stderr,extra))
            return json.loads(p.stdout) if p.stdout.startswith('{') else None
        default=run(['--x-rate','fixed:.3'])
        if 'event_inference' in default:raise ValueError('Opt-in stage appeared by default')
        for mode,eta in [('conditional',0.),('conditional',.3),('conditional',1.),('marginal',.3)]:
            extra=['--x-rate',f'fixed:{eta}','--event-inference',mode,'--event-draws',str(draws),'--event-seed','73']
            if decoder=='sampled':extra+=['--event-decoder','sampled','--event-candidates','128','--event-x-beta','2']
            if stability is not None:extra+=['--event-stability',str(stability)]
            if mode=='marginal':extra+=['--event-refit-rounds','1','--x-penalty','.5']
            run_doc=run(extra);jsonschema.validate(run_doc,f.read(f.ROOT/'schemas/run.schema.json'))
            post=run_doc['event_inference'];state=run_doc['reconciliation_state']
            for support in post['supports']:
                feature=support['feature']
                if feature[0]=='X' and set(feature[4])!=set(feature[1])-set(feature[3]):
                    raise ValueError('X remainder must be outer H minus actual target G join')
            if post['root_likelihood_evaluations']!=sum(post[k] for k in ('objective_root_likelihood_evaluations','root_weight_likelihood_evaluations','sampler_likelihood_checks')):raise ValueError('Auxiliary likelihood ledger differs')
            if post['root_weight_likelihood_evaluations']!=len(post['roots']) or not 1<=post['sampler_likelihood_checks']<=len(post['roots']):raise ValueError('Missing root-weight or sampler evaluations')
            args=dict(species=state['species_tree'],mapping=state['mapping'],rates=post['rates'],detection=state['detection'],origin=state['origin'])
            scalar=CountInside(**args);logs=[]
            for r in post['roots']:logs.append(scalar.evaluate(shape(r['gene_tree_newick']),post['eta'])['log_likelihood'])
            logs=np.array(logs);z=np.logaddexp.reduce(logs);weights=np.exp(logs-z)
            if max(abs(weights-np.array([r['weight'] for r in post['roots']])))>1e-9:raise ValueError('Independent root weights differ')
            if abs(z-post['penalty']*post['eta']-post['root_marginal_objective'])>1e-8:raise ValueError('Marginal objective differs')
            if post['root_marginal_objective']<post['initial_root_marginal_objective']-1e-8:raise ValueError('Refit lost incumbent')
            verify_split_counts(post, args, z)
            # Check all frequent events, all selected events and rare supports of
            # each type, without selecting checks by agreement with the oracle.
            candidates=sorted(post['supports'],key=lambda x:(not x['selected'],-x['probability'],key(x['feature'])))
            chosen=[]
            for kind in ('D','T2','X'):
                group=[x for x in candidates if x['feature'][0]==kind]
                chosen+=group[:6]+group[-2:]
            for support in {key(x['feature']):x for x in chosen}.values():
                tilted=[]
                for tilt in (2.,3.):
                    k=Indicator(**args,target=support['feature'],tilt=tilt)
                    values=[k.evaluate(shape(r['gene_tree_newick']),post['eta'])['log_likelihood'] for r in post['roots']]
                    tilted.append(math.expm1(np.logaddexp.reduce(values)-z))
                exact=tilted[0]
                if abs(tilted[1]-2*exact)>1e-8 or not -1e-8<=exact<=1+1e-8:raise ValueError('Indicator PGF not linear')
                tolerance=6*math.sqrt(max(exact*(1-exact),1/draws)/draws)+1/draws
                if abs(support['probability']-exact)>tolerance:raise ValueError(('Native posterior differs',support,exact,tolerance))
                checks.append(dict(mode=mode,initial_eta=eta,event=support['feature'],exact=exact,empirical=support['probability'],tolerance=tolerance))
            if decoder=='sampled':
                # Independently sum sample-level F_beta using published joint
                # event/total histograms; ratio-of-expectations is not equivalent.
                utility=0.
                for kind in ('D','T2','X'):
                    selected_support=[x for x in post['supports'] if x['selected'] and x['feature'][0]==kind]
                    nc=len(selected_support);beta=2. if kind=='X' else 1.
                    value=post['empty_event_draws'].get(kind,0) if not nc else 0.
                    for x in selected_support:
                        if sum(h for n,h in x['counts_by_event_total'])!=x['count']:raise ValueError('Event/count histogram differs')
                        for n,h in x['counts_by_event_total']:value+=(1+beta**2)*h/(beta**2*n+nc)
                    utility+=value/draws
                chosen=post['candidate_utilities'][post['selected_candidate']]
                constraint=post.get('stability_constraint')
                if constraint:
                    for axis,kind in enumerate(('D','T2')):
                        pred=[x for x in post['supports'] if x['selected'] and x['feature'][0]==kind]
                        expected=sum(x['probability'] for x in post['supports'] if x['feature'][0]==kind)
                        den=len(pred)+expected
                        dice=2*sum(x['probability'] for x in pred)/den if den else 1.
                        if abs(dice-chosen['D_T_stability'][axis])>1e-12 or dice+constraint['margin']+1e-12<constraint['reference_D_T'][axis]:raise ValueError('Independent D/T stability check failed')
                if abs(utility-chosen['utility'])>1e-12:raise ValueError('Independent expected F_beta differs')
                if chosen['utility']<max(c['utility'] for c in post['candidate_utilities'] if c.get('stability_feasible',True))-1e-12:raise ValueError('Did not select maximum utility')
                if len(post['candidate_utilities'])!=post['candidate_viterbi_histories']+128:raise ValueError('Sampled candidates missing')
            selected=native_events(post['reconciliation_document'])
            for kind in ('D','T2','X'):
                reported={key(x['feature'][1:]) for x in post['supports'] if x['selected'] and x['feature'][0]==kind}
                if reported!=set(selected[kind]):raise ValueError('Selected support/document signature differs')
            repeated=run(extra)['event_inference']
            if repeated!=post:raise ValueError('Posterior/decision not deterministic at fixed seed')
            if mode=='conditional' and eta==.3:
                for field in ('scores','model','search','reconciliation_state','outputs'):
                    if run_doc[field]!=default[field]:raise ValueError('Conditional companion changed primary state: '+field)
            contracts.append(dict(mode=mode,initial_eta=eta,roots=len(logs),supports=len(post['supports']),objective=post['root_marginal_objective']))
        for extra,code in [(['--event-inference','invented'],3),(['--event-draws','0'],2),(['--event-draws','2'],3),
                           (['--event-inference','conditional','--event-refit-rounds','1'],3),
                           (['--event-inference','conditional','--time-limit','10'],3)]:
            run(['--x-rate','fixed:.3',*extra],code)
        f.dump(w/'r',dict(duplication=0,transfer=0,loss=0))
        infeasible=run(['--x-rate','fixed:0','--event-inference','conditional'],4)
        if infeasible['event_inference'] is not None or infeasible['scores']['feasible']:raise ValueError('Infeasible primary produced a decision')
        jsonschema.validate(infeasible,f.read(f.ROOT/'schemas/run.schema.json'))
    f.dump(output,dict(status='passed',engine=reference_engine(binary),draws=draws,decoder=decoder,exact_indicator_checks=checks,contracts=contracts))
    print(json.dumps(dict(status='passed',indicator_checks=len(checks),contracts=len(contracts))))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--aioi',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--draws',type=int,default=16384);p.add_argument('--decoder',choices=['viterbi','sampled'],default='viterbi');p.add_argument('--stability',type=float);o=p.parse_args();verify(o.aioi.resolve(),o.output,o.draws,o.decoder,o.stability)
