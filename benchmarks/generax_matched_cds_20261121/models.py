"""One character per standard-code sense codon in GeneRax's multistate reader."""
import string
from itertools import product

DNA = 'ACGT'
TABLE = 'KNKNTTTTRSRSIIMIQHQHPPPPRRRRLLLLEDEDAAAAGGGGVVVV*Y*YSSSS*CWCLFLF'
CODE = dict(zip(map(''.join,product(DNA,repeat=3)),TABLE))
CODONS = [k for k,v in CODE.items() if v!='*']
SYMBOLS = (string.ascii_uppercase+string.ascii_lowercase+string.digits)[:61]
ENCODE = dict(zip(CODONS,SYMBOLS))
DECODE = dict(zip(SYMBOLS,CODONS))
WORK_RATES = [.2,.6,1.2,2.]
WORK_WEIGHTS = [.25]*4
COMPOSITION = [.27,.23,.23,.27]*3
KAPPA = 2.
OMEGA = .5

def recode(seq):
    tokens=[seq[i:i+3] for i in range(0,len(seq),3)]
    encoded=''.join(ENCODE[t] for t in tokens)
    assert ''.join(DECODE[x] for x in encoded)==seq
    return encoded

def exchange(a,b,kappa,omega):
    diff=[i for i in range(3) if a[i]!=b[i]]
    if len(diff)!=1:return 0.
    i=diff[0]
    scale=kappa if {a[i],b[i]} in ({'A','G'},{'C','T'}) else 1.
    return scale if CODE[a]==CODE[b] else scale*omega

def matrix_file(path,comp=COMPOSITION,kappa=KAPPA,omega=OMEGA):
    freq=[comp[DNA.index(a)]*comp[4+DNA.index(b)]*comp[8+DNA.index(c)] for a,b,c in CODONS]
    lines=[' '.join(str(exchange(x,y,kappa,omega)) for y in CODONS[:i]) for i,x in enumerate(CODONS) if i]
    lines.append(' '.join(format(x/sum(freq),'.17g') for x in freq))
    path.write_text('\n'.join(lines)+'\n')

def gene_model(dt,matrix,site_rates=WORK_RATES,weights=WORK_WEIGHTS):
    def vector(x):return '{'+'/'.join(format(v,'.17g') for v in x)+'}'
    rates='+R4'+vector(site_rates)+vector(weights)
    if dt=='codon':
        return 'MULTI61_GTR{'+str(matrix)+'}+M{'+SYMBOLS+'}{-?}'+rates
    return ('JC' if dt=='dna' else 'LG')+rates
