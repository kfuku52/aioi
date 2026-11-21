"""Write the numerical report for the shared site-heterogeneity experiment."""
import csv
import json
from common import OUT,ROOT,SETTINGS,METHODS
from assess import GROUPS

NAMES=dict(equal='一定',I='+I',G4='+G4',G4I='+G4+I',R4='+R4',R4I='+R4+I')
TYPES=dict(dna='DNA',aa='タンパク質',codon='コドン')
BASE='validation/site-rates-matched-cds-20261121'
DOC=ROOT/'docs/site_rates_matched_cds_20261121.md'


def read(n):
    with (OUT/n).open() as f:return list(csv.DictReader(f))
def groupname(p,t):
    return TYPES[t]+('・真の不変コドン25%' if p=='invariant25' else '・元のCDS')
def val(row,k,places=3):
    return f'{float(row[k]):.{places}f}' if row[k]!='' else '—'
def line(*values):
    return '| '+' | '.join(map(str,values))+' |'

def main():
    sums=read('summary.csv');comp=read('completion.csv')
    tab={(r['panel'],r['type'],r['method'],r['setting']):r for r in sums if r['scope']=='common36'}
    status={(r['panel'],r['type'],r['method'],r['setting']):r for r in comp}
    truths=json.loads((OUT/'common_truth.json').read_text());audit=json.loads((OUT/'likelihood_audit.json').read_text())
    text=['# 部位間速度変動と不変サイトが系統推定に与えた影響','',
          '前回と同じ独立120家族の300コドンのCDSを使い、DNA（900塩基）、タンパク質（300残基）、コドン（300サイト）で、GeneRax DL・DTLおよびaioi DL・DLX・DTL・DTLXを比較した。各家族内で種樹、遺伝子と種の対応、翻訳配列から作ったNJ初期樹を揃え、通常の根・枝長・樹形探索を行った。','',
          '一定速度を対照とし、+G4では4つの等確率カテゴリをもつ離散ガンマ分布の形状、+R4では4つの速度とその重みを推定した。+Iは置換率0のカテゴリの割合を推定する。一定・G4・R4のそれぞれで+Iの追加を比較した。元のCDSの生成速度は0.15、0.55、1.15、2.15の4通り（等頻度）で、すべて正だった。','',
          '同じ家族のDNA陽性対照では、無作為に選んだ75コドンを全遺伝子で同じ状態に固定した。残る225コドンを保存し、翻訳から初期樹を再計算した。真の不変コドンは各家族でちょうど25%。可変サイトの枝長は維持した。観測上たまたま同じ塩基・残基が並ぶ列もあるため、定数列の割合は真の不変サイト割合と異なる。実際の定数列割合の家族中央値は、元のDNAで77.1%、タンパク質63.0%、コドン51.5%、25%陽性対照のDNAで82.8%だった。','',
          'GeneRaxのコドン検索には、共通初期樹の配列尤度からaioiが校正したGY94行列と部位モデルを与えた。校正時間を含む。GeneRaxのDNA・タンパク質とaioiの3形式は各ツールのML探索を使った。一定速度のDNA・aioi DTLXでは、この条件だけで働く終端非可逆NNIを無効にした。前回のR4を含む全条件を新たに計測した。Apple M2 Max、1スレッド・最大180秒、最大8実行の並列。aioiの上限は50万評価・1,000ラウンド。両ツールともSPR半径2。','',
          f'![根と方向付き転移]({BASE}/transfer-roots.png)','',
          f'![重複・喪失・局所不一致と樹形]({BASE}/events-rf.png)','',
          f'![推定時間]({BASE}/wall-time.png)','',
          '## 全6手法の比較','',
          '各入力で6手法×6部位モデルがすべて完了した共通家族を採点した。根正解は真の根の二分割との一致、RFは無根の正規化距離。方向付き転移F1では、観測できる両側の遺伝子集合、供与枝と受容枝の向きのすべてを照合した。D・観測可能な喪失境界（Lobs）・局所不一致（X）も多重度を含めて採点した。FPRは真の両側転移がない家族のうち1件以上の転移を呼んだ割合。資源は共通家族の中央値。']
    for p,t in GROUPS:
        c=truths[p+'/'+t]
        text.extend(['',f'### {groupname(p,t)}','',f"全36条件共通で{c['n']}/120家族。真の両側転移は{c['n_T2_positive']}家族の{c['truth']['T2']}件。",
                     '',line('手法','部位モデル','完了/120','根正解 ↑','RF ↓','D F1 ↑','方向T F1 ↑','T FPR ↓','Lobs F1 ↑','X F1 ↑','wall 秒 ↓','CPU 秒 ↓','RSS MiB ↓'),
                     '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for m in METHODS:
            rec=m.split('_')[1]
            for s in SETTINGS:
                r=tab[p,t,m,s];n=status[p,t,m,s]['success']
                text.append(line(m.replace('_',' '),NAMES[s],n+'/120',r['root_hits']+'/'+r['n'],val(r,'rf'),val(r,'D_f1'),
                           val(r,'T2_f1') if 'T' in rec else '—',val(r,'T2_fpr') if 'T' in rec else '—',
                           val(r,'Lobs_f1'),val(r,'X_f1') if 'X' in rec else '—',val(r,'wall',2),val(r,'cpu',2),val(r,'rss',1)))
    text.extend(['','## 不変割合の推定','',
                 '元のDNAと25%陽性対照の両方を完了した同じ家族を使い、aioiのML出力で不変割合を照合した。表はDTLでの家族中央値。GeneRaxのDNA出力からは最終的な不変割合を取得していない。','',
                 line('部位モデル','対応家族','真の割合0%','真の割合25%','中央値の差の95%区間（ポイント）'),'|---|---:|---:|---:|---:|'])
    for r in read('invariant-recovery.csv'):
        if r['method']=='aioi_DTL':
            text.append(line(NAMES[r['setting']],r['n'],f"{float(r['median_zero']):.1%}",f"{float(r['median_quarter']):.1%}",
                f"[{100*float(r['change_ci_low']):.1f}, {100*float(r['change_ci_high']):.1f}]"))
    text.extend(['',f'[aioi 4手法のパラメータ回収と絶対誤差]({BASE}/invariant-recovery.csv)'])
    text.extend(['','## 完了状況と検算','','制限時間を超えた実行は未採点。以下は全試行の件数。','',
                 line('入力','完了','partial','failed','timeout','出力不整合','missing'),'|---|---:|---:|---:|---:|---:|---:|'])
    for p,t in GROUPS:
        cc=[r for r in comp if (r['panel'],r['type'])==(p,t)]
        text.append(line(groupname(p,t),*(sum(int(r[k]) for r in cc) for k in ('success','partial','failed','timeout','output-error','missing'))))
    n=sum(x['n'] for x in audit['summary'].values());mx=max(x['maximum_abs_delta'] for x in audit['summary'].values())
    text.extend(['',f'全61コドンを含む独立の4遺伝子テストで3形式×6モデルの固定樹尤度を照合した。実際のGeneRaxコドン検索で返った樹でも{n}件をaioiで再計算し、配列対数尤度の最大絶対差は{mx:.6g}、記録済み許容差を超えたものは{len(audit["exceptions"])}件だった。','',
                 '各手法ごとに両条件が成功した家族を対応づけ、生成法×イベント条件で層別した4,000回のブートストラップで差の95%区間を求めた。多重比較補正は行っていない。','',
                 ' · '.join(f'[{label}]({BASE}/{name})' for label,name in [('手法・モデル別サマリー','summary.csv'),('対応差と95%区間','paired.csv'),('全失敗・上限内訳','completion.csv'),('家族別指標','families.csv.gz'),('尤度検証','likelihood_audit.json'),('実行記録のハッシュ','inventory.json')]),
                 '','[事前設計と再現手順](../benchmarks/site_rates_matched_cds_20261121/README.md)'])
    text[2:2]=[
        '**部位モデルの違いは、転移推定よりもタンパク質の樹形とコドンの計算時間に強く表れた。** 元のDNAでaioi DTLの方向付き転移F1は0.283–0.299、GeneRax DTLは0.182–0.183。全36条件共通のコドン114家族では、aioi DTLの方向付き転移F1は全条件で0.288、根正解も87/114だった。一定速度から+G4、+R4、+R4+Iに変えるとwall中央値は5.03秒から24.32、35.15、43.27秒に増えた。',
        '',
        'タンパク質では、aioi DTLXの一定速度と+G4がともに完了した120家族の平均無根RFが0.0206から0.0086に改善した。対応差は−0.0120（95%区間 −0.0244〜−0.0021）。同じ比較の方向付き転移F1の差は+0.0084（0〜+0.0221）。今回の6〜12遺伝子の家族では、樹形の改善が同程度の転移回収の増加を伴うとは限らなかった。',
        '',
        'DNAのaioi DTLで+I単独は真の不変割合0%・25%の両方を過大推定した。+G4+Iは25%対照で中央値22.5%となったが、+G4に+Iを加えてもこの対照の方向付き転移F1は0.278のままだった。元の生成過程は4つの正のカテゴリで、真の連続ガンマ分布や大きな遺伝子樹での順位は検証していない。','']
    stops=json.loads((OUT/'partial_diagnostics.json').read_text())
    assert len(stops)==9 and all(r['replay']==6 and 'max-evaluations' in r['stop'] for r in stops)
    text.extend(['',f'180秒の時間切れ15件は、すべてaioiコドンの+R4（10件）または+R4+I（5件）。partial 9件はすべて+R4+Iで、同じコマンドから9件とも評価回数上限が再現した（うち2件は正のηからの探索）。[停止理由の再実行記録]({BASE}/partial_diagnostics.json)'])
    DOC.write_text('\n'.join(text)+'\n')

if __name__=='__main__':main()
