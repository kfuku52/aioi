"""Package complete empirical measurements, figures and prose for the manuscript."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('summary',type=Path)
    parser.add_argument('manuscript',type=Path)
    args=parser.parse_args()
    src=args.summary
    audit=json.loads((src/'audit.json').read_text())
    assert audit['planned']==audit['recorded']==11772 and sum(audit['statuses'].values())==11772
    with (src/'endpoints.csv').open() as stream:
        rates=list(csv.DictReader(stream))
    assert len(rates)==108*5
    with (src/'paired.csv').open() as stream:
        contrasts=list(csv.DictReader(stream))
    selected={(r['type'],r['setting']):r for r in contrasts if r['method']=='aioi_DTLX' and
              r['endpoint']=='root' and r['contrast']=='site'}
    def interval(r):
        if not int(r['paired']):return 'no paired completions'
        vals=[100*float(r[k]) for k in ('delta','low','high')]
        return f"{vals[0]:+.1f} percentage points (95% interval {vals[1]:+.1f} to {vals[2]:+.1f}, n = {r['paired']})"
    lines=['# Site-rate variation in empirical gene-tree searches','',
           'We evaluated six reconciliation methods on the same coding alignments and starting gene trees for 100 post-whole-genome-duplication yeast families and nine grass families. The three sequence representations and six site-rate settings yielded 11,772 ordinary searches, of which '+f"{audit['statuses'].get('success',0):,} completed. We assessed yeast root placement against the two synteny-derived copy groups and transfer calls against the labelled donor and recipient in two grass families and seven vertical controls.",'']
    names={'dna':'DNA','aa':'translated protein','codon':'codons'}
    for setting in ('G4','R4','I','G4I','R4I'):
        label={'G4':'+G4','R4':'+R4','I':'+I','G4I':'+G4+I','R4I':'+R4+I'}[setting]
        lines.append('For aioi DTLX, the paired changes in yeast reference-root agreement from equal rates to '+label+
                     ' were '+', '.join(interval(selected[t,setting])+' for '+n for t,n in names.items())+'.')
    lines.extend(['','The intervals are descriptive, unadjusted percentiles from 4,000 paired family resamples. Grass labels support family-level recovery and control-positive rates. The positive sample comprises two families. GeneRax codon timings include calibration at the starting tree.','',
                  '## Figure captions','',
                  'Yeast. Fractions give families with the reference root split or a representative duplication separating the two labelled copy groups, among completed searches. Each column uses a different site-rate model on the same alignments. Grey cells have no completed search.','',
                  'Grasses. Fractions give families with a direction-matched, two-sided transfer among natural positives and families with any two-sided transfer among vertical controls. DL and DLX cannot emit transfers.','',
                  'Computing time. End-to-end elapsed seconds for completed searches, by method, input representation and site-rate model. Boxes show the interquartile range, lines show medians, and whiskers extend to the most extreme observations within 1.5 interquartile ranges. All measurements are retained in the source data.'])
    figures=args.manuscript/'figures/empirical-site-rates'
    figures.mkdir(exist_ok=True,parents=True)
    for stem in ('yeast','grass','wall'):
        for ext in ('png','pdf'):
            name=stem+'.'+ext
            shutil.copyfile(src/name,figures/name)
    draft=args.manuscript/'drafting'
    (draft/'empirical-site-rate-results.md').write_text('\n'.join(lines)+'\n')
    paths=[src/n for n in ('families.csv.gz','completion.csv','endpoints.csv','paired.csv','resources.csv','audit.json')]
    here=Path(__file__).resolve().parent
    paths+=[here/n for n in ('design.md','experiment.py','analyze.py','paper.py')]
    target=draft/'empirical-site-rate-source.zip'
    with tempfile.TemporaryDirectory(dir=draft) as temp:
        archive=Path(temp)/target.name
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for p in paths:z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            assert all(hashlib.sha256(z.read(p.name)).digest()==hashlib.sha256(p.read_bytes()).digest() for p in paths)
        archive.replace(target)
    print('Empirical study figures, paired data and results deposited in',args.manuscript)

if __name__=='__main__':
    main()
