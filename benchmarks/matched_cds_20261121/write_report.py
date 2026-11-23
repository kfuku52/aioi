"""Render the benchmark tables from the paired estimates and process inventory."""
import json
from run import ARMS, OUT, ROOT, STARTS, TYPES

NAMES={'dna':'DNA','aa':'タンパク質','codon':'コドン'}
MODELS={'dna':'JC+R4 / 3-cycle','aa':'LG+R4 / NQ.PFAM','codon':'GY94+F3X4+R4 / 同義サイクル'}
EVIDENCE={'reconciliation':'reconciliation単独','joint':'配列＋reconciliation'}

def table(header,rows):
    return '\n'.join('| '+' | '.join(map(str,line))+' |' for line in [header,['---']*len(header),*rows])

def diff(stat,scale,places):
    v,lo,hi=(x*scale for x in stat)
    return f'{v:+.{places}f} [{lo:+.{places}f}, {hi:+.{places}f}]'

def write():
    s=json.loads((OUT/'summary.json').read_text())
    m=json.loads((OUT/'receipt.json').read_text())
    v=json.loads((OUT/'input-verification.json').read_text())
    common=s['common']['all']
    out=['# 同じコドンアラインメントをDNA・タンパク質・コドンとして解析した比較',
         f"120家族それぞれの300コドン（900塩基）を共通の入力にした。DNAとコドンには同一のFASTAを渡し、タンパク質にはその場で標準遺伝暗号に従って翻訳した300残基を渡した。{v['tip_sequences']:,}本の末端配列と全{v['translated_triplets']:,}コドンの対応を検証した。",
         '共通初期樹では、reconciliation単独の根正解が全形式で90/120だった。非可逆な配列情報を加えるとDNAで88、タンパク質・コドンで86になった。転移F1の最高値はタンパク質のreconciliation単独（0.327）。同義置換に方向性を与えた60家族でも、コドンの同義サイクルを加えたときのF1は0.370のままだった。',
         '## 共通初期樹からの通常探索',
         '翻訳した配列だけから作ったNJ初期樹を、根・枝長を含めて3形式に共通とした。そこから各形式の置換モデルでNNI探索と枝長の最適化を行い、得られた樹形でFreeRateとDTLXパラメータをML推定した。各形式内の根の比較では同じ推定樹・枝長・パラメータを使った。']
    rows=[]
    for dt in TYPES:
        for arm in ARMS:
            e=common['estimates'][dt][arm]
            rows.append([NAMES[dt],MODELS[dt],EVIDENCE[arm],f"{e['root_count']}/{common['n']}",f"{e['f1']:.3f}",
                         ' / '.join(map(str,e['counts'])),f"{e['rf']:.4f}",f"{e['cost']['wall']:.3f}",
                         f"{e['cost']['cpu']:.3f}",f"{e['cost']['rss']/2**20:.1f}"])
    out.append(table(['形式','置換モデル / 根モデル','根の採点','根正解 ↑','方向付き転移F1 ↑','TP / FP / FN',
                      '正規化RF ↓','全工程wall秒 ↓','CPU秒 ↓','peak RSS MiB ↓'],rows))
    out.extend(['![共通CDSを解析した根と方向付き転移の精度](validation/matched-cds-20261121/accuracy.png)',
                '根正解は真の根が定める遺伝子集合の二分割との完全一致。方向付きT2は観測された供与側と受容側の遺伝子集合と対応種枝が一致した転移。両条件とも選んだ根の上で256標本、seed 0、閾値0.35の同じイベント判定を使った。RFは無根樹の距離。'])
    rows=[]
    for arm in ARMS:
        for pair,metrics in common['between'][arm].items():
            a,b=pair.split('-')
            ratio,lo,hi=metrics['paired_wall_ratio']
            rows.append([EVIDENCE[arm],f'{NAMES[a]} − {NAMES[b]}',diff(metrics['root'],100,1),diff(metrics['f1'],1,3),
                         f'{ratio:.2f} [{lo:.2f}, {hi:.2f}]'])
    out.extend(['## 同じ家族での形式間の差',
                table(['根の採点','比較の向き','根正解率差・ポイント [95%区間]','F1差 [95%区間]','wall比・左/右 ↓ [95%区間]'],rows),
                '![形式間の対応差と95%区間](validation/matched-cds-20261121/contrasts.png)',
                '家族を単位として履歴生成器・イベント条件・配列の生成過程で層別し、全6条件を同じインデックスで4,000回再抽出した。F1は各再抽出内でTP・FP・FNを合算して計算した。区間はパーセンタイル95%区間で、多重比較補正は行っていない。'])
    rows=[]
    for dt in TYPES:
        for scope,label in [('all','全家族'),('directional','同義置換に方向性あり'),('reversible','可逆')]:
            sub=s['common'][scope];a,b=(sub['estimates'][dt][x] for x in ARMS);d=sub['within'][dt]
            rows.append([NAMES[dt],label,sub['n'],f"{a['root_count']} → {b['root_count']}",diff(d['root'],100,1),
                         f"{a['f1']:.3f} → {b['f1']:.3f}",diff(d['f1'],1,3)])
    out.extend(['## 根の採点に非可逆モデルを加えた効果',
                table(['形式','生成過程','n','根正解・単独 → 統合','根正解率差・ポイント [95%区間]',
                       'F1・単独 → 統合','F1差 [95%区間]'],rows),
                '60家族には4重縮重コドンの第3位置の同義置換に方向性を与え、60家族には可逆な生成過程を用いた。翻訳すると同義置換前後は同じアミノ酸になる。結果はこのコドン生成則・配列長・置換モデル・根モデルの組合せに条件づけられる。'])
    out.append(f"入力の補足集計では、コドンが末端間で異なる{v['variable_codon_columns']:,}列のうち{v['variable_codon_columns_invariant_in_translation']:,}列は、翻訳後には全末端で同じアミノ酸だった。家族ごとのこの割合の中央値は{v['median_family_fraction_invariant_after_translation']:.1%}。これは観測できる列の変化で、過去の置換回数の推定には使っていない。")
    rows=[]
    for dt in TYPES:
        for start,title in [('common','共通初期樹'),('own','各形式の初期樹')]:
            sub=s[start]['all'];a,b=(sub['estimates'][dt][x] for x in ARMS)
            rows.append([NAMES[dt],title,sub['n'],f"{a['root_count']} → {b['root_count']}",f"{a['f1']:.3f} → {b['f1']:.3f}",
                         f"{b['rf']:.4f}"])
    out.extend(['## 初期樹の感度分析',
                table(['形式','通常探索の開始点','n','根正解・単独 → 統合','F1・単独 → 統合','正規化RF ↓'],rows),
                f"2つの開始条件で720通りの家族・形式・開始点を計画した。タンパク質の開始点は両条件で同一。その重複をまとめた{m['unique']}通りのうち{m['fresh']}通りを新規実行した。各形式固有の初期樹を使う感度分析のコドン120通りは、入力・初期樹・実行物と動的ライブラリ・実行条件・出力一式の照合後、先行比較の結果を再利用した。主比較の時間は全3形式で今回の実測。"])
    out.extend(['## 実行資源と検証',
                '![同時期に測定した全工程のwallとRSS](validation/matched-cds-20261121/resources.png)',
                'Apple M2 Max、1プロセス1スレッド、同時実行数4、実行順を無作為化。全工程は通常探索・固定樹形ML・根の採点・転移判定に使ったプロセスのwall/CPUの合計。RSSは逐次プロセスの最大。表は家族中央値。FASTA変換・NJ初期化は計時外。箱ひげ図は線形軸、外れ値を描かず1.5 IQRのひげから範囲を取り、全観測を統計に用いた。'])
    status=[]
    for start in STARTS:
        for dt in TYPES:
            for phase,counts in s[start]['inventory'][dt].items():
                status.append([start,NAMES[dt],phase,*[counts[k] for k in ('success','partial','failed','timeout','missing')]])
    out.extend([table(['開始点','形式','段階','完了','部分完了','失敗','時間超過','欠損'],status),
                '[事前設計](../benchmarks/matched_cds_20261121/design.md) · [再現手順](../benchmarks/matched_cds_20261121/README.md) · [入力の照合](validation/matched-cds-20261121/input-verification.json) · [全統計と区間](validation/matched-cds-20261121/summary.json) · [家族別の推定樹・イベント・計時](validation/matched-cds-20261121/executions.jsonl.gz)'])
    (ROOT/'docs/matched_cds_20261121.md').write_text('\n\n'.join(out)+'\n')

if __name__=='__main__':write()
