"""Predeclared agreement: exact inference states; independently summed final scores."""
import copy, math

FIELDS=['model','search','outputs','seed_diagnostics','dtlx_initialization','parameter_diagnostics','local_msc','msc_eta']
def state(v):
    out=copy.deepcopy({k:v[k] for k in FIELDS})
    if out['parameter_diagnostics'] is not None:out['parameter_diagnostics'].pop('DTL_rate_cache_peak_accounted_bytes',None)
    return out

def numeric_agreement(a,b,tolerance=1e-7):
    if isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys()
        return max((numeric_agreement(a[k],b[k],tolerance) for k in a),default=0)
    if isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b)
        return max((numeric_agreement(x,y,tolerance) for x,y in zip(a,b)),default=0)
    if isinstance(a,(int,float)) and not isinstance(a,bool):
        assert isinstance(b,(int,float)) and math.isfinite(a) and math.isfinite(b)
        delta=abs(a-b);assert delta<=tolerance,(a,b,delta);return delta
    assert a==b,(a,b);return 0

def agreement(a,b):
    assert state(a)==state(b),'Fitted/search/diagnostic state differs'
    delta=numeric_agreement(a['scores'],b['scores'])
    numeric_agreement(a['root_support'],b['root_support'])
    return delta
