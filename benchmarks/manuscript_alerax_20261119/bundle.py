"""Archive the new arm and the exact existing data needed to reproduce its figure."""
import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

ROOT=Path(__file__).resolve().parents[2]
def build(destination):
    study=ROOT/'docs/validation/manuscript-alerax-20261119'
    older=ROOT/'docs/validation/manuscript-confirmation-20261119'
    paths=[p for p in study.rglob('*') if p.is_file() and p.name!='lock']
    assert not any(p.suffix=='.active' for p in paths)
    paths.extend(older/f for f in ['inputs.jsonl.gz','protocol.json','family-metrics.csv.gz','summary.json'])
    paths.extend([ROOT/'docs/manuscript_alerax_20261119.md',ROOT/'docs/manuscript_confirmation_20261119.md'])
    for d in ('manuscript_alerax_20261119','manuscript_confirmation_20261119','generax'):
        directory=ROOT/'benchmarks'/d
        paths+=list(directory.glob('*.py'))+list(directory.glob('*.md'))
    hashes={}
    with NamedTemporaryFile(dir=destination.parent,suffix='.zip.tmp',delete=False) as scratch:
        tmp=Path(scratch.name)
    try:
        with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=3) as z:
            for p in sorted(set(paths)):
                name=p.relative_to(ROOT).as_posix()
                data=p.read_bytes()
                hashes[name]=hashlib.sha256(data).hexdigest()
                z.writestr(name,data,compress_type=ZIP_STORED if name.endswith(('.gz','.png','.pdf')) else ZIP_DEFLATED)
            help_text="""Read docs/manuscript_alerax_20261119.md and benchmarks/manuscript_alerax_20261119/design.md, extension.md and secondary.md.
From the root of the unpacked archive, using the dependencies listed in the original confirmation protocol:
  python3 benchmarks/manuscript_alerax_20261119/score.py
  python3 benchmarks/manuscript_alerax_20261119/plot.py docs/validation/manuscript-alerax-20261119 docs/validation/manuscript-confirmation-20261119 figures
The original six-arm raw evidence is in the separate independent-confirmation-source.zip. This archive includes the exact inputs, their previous six-arm measurements, both AleRax execution phases, posterior tree draws, diagnostic traces and deduplicated reconciliation XML/count evidence. The peak RSS column covers native executables. setup.md describes the binaries; source repositories retain their own licences.
"""
            z.writestr('README.txt',help_text);hashes['README.txt']=hashlib.sha256(help_text.encode()).hexdigest()
            z.writestr('SHA256SUMS',''.join(f'{h}  {name}\n' for name,h in sorted(hashes.items())))
        with ZipFile(tmp) as z:
            assert z.testzip() is None
            for name,h in hashes.items():assert hashlib.sha256(z.read(name)).hexdigest()==h
        tmp.replace(destination)
    finally:tmp.unlink(missing_ok=True)
    print('Verified',len(hashes),'members;',destination.stat().st_size,'bytes')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('destination',type=Path)
    build(cli.parse_args().destination)
