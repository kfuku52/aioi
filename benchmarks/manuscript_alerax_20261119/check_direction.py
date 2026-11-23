"""Cross-check donor and recipient decoded from XML against native directed edges."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import fit

def main():
    protocol=json.loads((fit.OUT/'protocol.json').read_text())
    binary=Path(protocol['tool_paths'][1]); assert fit.sha(binary)==protocol['ale']
    with tempfile.TemporaryDirectory(prefix='aioi-al-transfer-check-') as tmp:
        d=Path(tmp)
        # Deliberately discordant unrooted topologies make a transfer-containing fixture.
        species='(((A,B),(C,D)),((E,F),(G,H)));'
        gene='((a,(g,h)),(b,(c,d)),(e,f));'
        (d/'species').write_text(species+'\n');(d/'posterior').write_text((gene+'\n')*8)
        (d/'mapping').write_text(''.join(f'{s.lower()} {s}\n' for s in 'ABCDEFGH'))
        (d/'f').write_text('[FAMILIES]\n- family\ngene_tree = posterior\nmapping = mapping\n')
        cmd=[str(binary),'-f','f','-s','species','--species-tree-search','SKIP','--rec-model','UndatedDTL','--seed','3101','-g','64','-p','out']
        with (d/'log').open('w') as f:subprocess.run(cmd,cwd=d,stdout=f,stderr=subprocess.STDOUT,check=True)
        loc=d/'out/reconciliations/all'
        total=0;two_sided=0;asymmetric=0
        for i in range(64):
            xml=loc/f'family_sample_{i}.xml'
            root=ET.parse(xml).getroot()
            for node in root.iter():node.tag=node.tag.split('}')[-1]
            clades={}
            def visit(c):
                children=c.findall('clade')
                name=c.findtext('name')
                value=tuple(sorted(y for x in children for y in visit(x))) if children else (name,)
                clades[name]=value
                return value
            visit(root.find('./spTree/phylogeny/clade'))
            native=Counter()
            for line in (loc/f'family_transfers_{i}.txt').read_text().splitlines():
                src,dest,n=line.split()
                native[clades[src],clades[dest]]+=int(n)
            evt=fit.generax_events(xml,loc/f'family_eventCounts_{i}.txt')
            observed=Counter((tuple(e[2]),tuple(e[3])) for e in map(json.loads,evt['T']))
            assert native==observed
            if observed and observed!=Counter({(y,x):n for (x,y),n in observed.items()}):asymmetric+=1
            total+=sum(native.values());two_sided+=len(evt['T2'])
        assert two_sided>0 and asymmetric>0
        result=dict(sampled_histories=64,native_transfer_events=total,two_sided=two_sided,
                    asymmetric_histories=asymmetric,all_native_branch_multisets_matched=True,
                    binary=protocol['ale'])
        (fit.OUT/'direction-check.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result)
if __name__=='__main__':main()
