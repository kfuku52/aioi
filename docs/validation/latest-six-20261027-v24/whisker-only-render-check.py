from pathlib import Path
import sys,json,hashlib,runpy
import numpy as np
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from matplotlib.figure import Figure
import latest_six_boxplots as plot
records=[];original=Figure.savefig

def save(self, filename, *args, **kwargs):
    if str(filename).endswith('.png'):
        axes=[]
        for ax in self.axes:
            assert not ax.collections,'Individual point collection remains'
            if 'wall time' in ax.get_title(loc='left'):
                assert ax.get_yscale()=='linear' and ax.get_ylim()[0]==0.,'Wall time must use a zero-based linear axis'
            for line in ax.lines:
                assert line.get_marker() in (None,'None','',' '),'Point/outlier marker remains'
            limits=list(map(float,ax.get_ylim()))
            visible=[float(v) for line in ax.lines for v in np.asarray(line.get_ydata()).ravel() if np.isfinite(v)]
            assert all(limits[0]-1e-10<=v<=limits[1]+1e-10 for v in visible),'Visible whisker clipped'
            axes.append(dict(title=ax.get_title(loc="left"),ylim=limits,scale=ax.get_yscale(),individual_point_collections=0,point_or_outlier_markers=0,
                visible_line_min=min(visible) if visible else None,visible_line_max=max(visible) if visible else None))
        records.append(dict(file=str(Path(filename).relative_to(ROOT)),axes=axes))
    return original(self,filename,*args,**kwargs)
Figure.savefig=save
plot.render(ROOT/'benchmarks/results/latest-six-20261027-v24')
assert len(records)==3 and sum(len(r['axes']) for r in records)==28
assert [r['ylim'] for r in records[0]['axes']]==[r['ylim'] for r in records[1]['axes']]
out=ROOT/'docs/validation/latest-six-20261027-v24/axis-ranges.json'
out.write_text(json.dumps(dict(status='passed',policy='Per-box1.5IQR visible whiskers determine limits with padding; main IID/stress cohorts share each metric range. No individual points or outlier markers.',figures=records,axes_checked=28),indent=2)+'\n')
