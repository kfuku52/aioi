"""Render the human-readable results from the archived numeric summaries."""
import json
from panel import OUT,TYPES
from compare import ARMS

def table(rows):
    return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [rows[0],['---']*len(rows[0]),*rows[1:]])

def write():
    data=json.loads((OUT/'summary.json').read_text())
    kernel=json.loads((OUT/'kernel.json').read_text())
    short={'dna':'DNA','aa':'タンパク質','codon':'コドン'}
    stat=[['配列','根の採点','完了家族','根正解 ↑','方向付き転移F1 ↑','TP / FP / FN','根採点 wall 秒 ↓','根採点 RSS MiB ↓']]
    strata=[['配列','生成過程','根正解（対照 → 統合）↑','根正解率差［95%区間］ポイント','転移F1（対照 → 統合）↑','F1差［95%区間］']]
    costs=[['配列','共通準備 秒','根採点 CPU 秒（対照 → 統合）','全工程 wall 秒（対照 → 統合）','全工程 peak RSS MiB（対照 → 統合）']]
    decisions=[]
    statuses=[]
    for dt in TYPES:
        d=data[dt];s=d['all'];n=s['pairs'];name=short[dt]
        a,b=(s['arms'][k] for k in ARMS)
        for title,arm in zip(['reconciliation','配列＋reconciliation'],[a,b]):
            stat.append([name,title,n,arm['root_count'],f"{arm['f1']:.3f}",' / '.join(map(str,arm['counts'])),
                         f"{arm['wall']['profile']:.3f}",f"{arm['rss']['profile']/2**20:.1f}"])
        for cond,label in [('all','全体'),('directional','方向性あり'),('reversible','可逆')]:
            t=d[cond];ca,cb=(t['arms'][k] for k in ARMS)
            def delta(metric,mult,prec):
                value,*limits=[x*mult for x in [t[metric+'_delta'],*t[metric+'_delta_ci']]]
                return f"{value:+.{prec}f} ［{limits[0]:+.{prec}f}, {limits[1]:+.{prec}f}］"
            strata.append([name,label,f"{ca['root_count']} → {cb['root_count']} / {t['pairs']}",delta('root',100,1),
                           f"{ca['f1']:.3f} → {cb['f1']:.3f}",delta('f1',1,3)])
        def pair(metric,phase,scale=1,digits=3):
            return ' → '.join(f"{x[metric][phase]/scale:.{digits}f}" for x in (a,b))
        costs.append([name,f"{a['wall']['setup']:.3f}",pair('cpu','profile'),pair('wall','end_to_end'),
                      pair('rss','end_to_end',2**20,1)])
        failed=[]
        if s['root_delta_ci'][0]<=0:failed.append('根正解率差の95%下限が0以下')
        if s['f1_delta']<0:failed.append('方向付き転移F1が低下')
        if d['reversible']['root_delta']<-.05-1e-12:failed.append('可逆群で根正解率が5ポイントを超えて低下')
        next_step='終端NNIの独立検証に進む' if d['qualifies'] else '終端NNIへの拡張は見送り'
        decisions.append(f"* {name}では、真の根を置ける二分割が推定樹にある家族は{s['true_edge_available']}/{n}。選択根は{s['changed_root']}家族で変わり、正解への変更が{s['root_gained']}、正解からの変更が{s['root_lost']}。方向付き転移の判定が変わったのは{s['changed_calls']}家族。{next_step}。"+('理由は'+'、'.join(failed)+'。' if failed else ''))
        for stage,dic in [('共通準備',d['setup']),*d['status'].items()]:
            statuses.append([name,stage,*[dic.get(k,0) for k in ('success','partial','failed','timeout','missing')]])
    path=OUT.parent.parent/'rate_mixture_roots_20261121.md'
    path.write_text('\n\n'.join([
        '# 速度カテゴリを含む非可逆モデルによる最終根の推定',
        'DNAでは根正解が1家族増え、方向付き転移では偽陽性を増やさずに真陽性を2件追加した。タンパク質では根正解が6家族減り、コドンでも4家族減った。今回の3種類は明示指定で利用可能とし、事前基準に基づいて終端NNIへの拡張と既定採用を見送った。',
        '![配列型別の対応差と95%区間](validation/rate-mixture-roots-20261121/paired-differences.png)',
        '## 事前に固定した対応比較',
        '120の独立したシミュレーション履歴それぞれから、DNA 1,000塩基、タンパク質400残基、標準遺伝暗号の300コドンの配列を別々に生成した。2種類の履歴生成器と6種類のイベント条件を組み合わせ、各セルは方向性あり5家族と可逆5家族。遺伝子樹のサイズは12〜24端点。各配列型の分母は120で、3種類の結果は同じ家族履歴に対応する。',
        '配列型ごとに配列だけからNJ初期樹を作った。距離は3型とも従来のJC補正した状態不一致率を使い、コドンは1コドンを1状態とした。通常のNNIと枝長推定を共通の作業用FreeRateグリッドで実行し、その樹形で+R4の速度・重みとDTLXパラメータをML推定した。根の採点では樹・枝長・推定パラメータを固定した。対照と統合は同じ通常モデルの尤度、主たる根付き樹、全候補辺のreconciliation対数尤度を返すことを各ペアで確認した。',
        table(stat),
        '![配列とreconciliationによる根選択の精度](validation/rate-mixture-roots-20261121/accuracy.png)',
        '根正解は真の根が定める遺伝子二分割との完全一致。方向付き転移は同じ支持度判定（選択した単一根、256標本、seed 0、閾値0.35）で、観測供与側・受容側の遺伝子群と各種枝が一致するT2を照合したmicro-F1。図の点は群の推定量、線は家族単位4,000回の層別対応ブートストラップ95%区間。以下の差の区間は同じ再抽出で計算した。',
        table(strata),
        '\n'.join(decisions),
        '## 実行時間とメモリ',
        table(costs),
        '![追加する最終根採点の時間とメモリ](validation/rate-mixture-roots-20261121/resources.png)',
        'Apple M2 Max、1プロセス1スレッド、4家族並列。最終比較では家族ごとに実行順を無作為化した。共通準備と行列累乗の実装比較では、一部の時間帯に同じホストで検証ジョブも実行した。根採点はCLI起動と共通の固定パラメータ評価・出力も含む。全工程は通常探索・ML fitting・根採点・選択根でのイベント判定を含む。wall/CPUは家族内で加算、RSSは家族内の最大値、表は家族中央値。箱ひげの表示範囲は1.5 IQRのひげから取り、統計には外れ値を含む全観測を使った。',
        '## 数値検証と適用範囲',
        'DNAは3種の4塩基サイクル、タンパク質はNQ.PFAM、コドンはGY94/MG94の8個の4重縮重ボックスに共通の循環を与える。コドンの定常頻度、非同義置換率、平均置換率は保存される。検証では異なる重み、速度0、曖昧文字、ゼロ長枝、Gamma/FreeRateと不変サイトの組合せを含め、全7候補の独立な行列指数・サイト別枝刈り計算と照合した。数値試験の対象にはGY94+F61とMG94+F3X4を含む。120家族のコドン精度比較はGY94+F3X4+R4を用いた。',
        ('枝・カテゴリ間で一様化の行列累乗を共有した。12・16・24端点の対応入力、ウォームアップ後5反復における根採点の最適化後/前wall比中央値は'+
         '、'.join(f"{short[dt]} {kernel[dt]['median_wall_ratio']:.3f}" for dt in TYPES)+'。この比は新機能内部の実装比較。生物学的な評価の対照は上のreconciliation単独。'),
        '方向性あり群は各候補が表現できる過程で生成しており、有利な条件を含む。可逆群は方向性がない場合の対照。今回は生成履歴が既知の配列での評価で、実配列での精度や完全な非可逆行列を探索に用いる場合の性能は評価対象外。',
        table([['配列','段階','success','partial','failed','timeout','missing'],*statuses]),
        '[事前設計](../benchmarks/rate_mixture_roots_20261121/design.md) · [再現手順](../benchmarks/rate_mixture_roots_20261121/README.md) · [全推定量と区間](validation/rate-mixture-roots-20261121/summary.json) · [家族別結果](validation/rate-mixture-roots-20261121/root-comparison.jsonl.gz) · [独立数値検証](validation/rate-mixture-roots-20261121/oracle.json) · [常設5法](validation/rate-mixture-roots-20261121/standing-comparison.md)'
    ])+'\n')
if __name__=='__main__':write()
