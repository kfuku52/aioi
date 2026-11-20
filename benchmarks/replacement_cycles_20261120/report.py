"""Render the signed-off comparisons after numerical and inventory checks."""
import json
from pathlib import Path
from readout import OUT, ROOT, METHODS, CONDITIONS, ARMS, sha

def pct(x):return f'{x*100:.1f}%'
def ci(x):return f'{100*x[0]:+.1f}～{100*x[1]:+.1f}'
def tri(data):return '/'.join(str(i) for i in data)
def nm(arm):return 'aioi DTLX 3循環' if arm=='three' else arm.replace('_',' ')

def main():
    get=lambda f:json.loads((OUT/f).read_text())
    x=get('summary.json');g=get('gate-decision.json')['summary'];h=get('gate-diagnosis.json')
    c=x['cycles']; a=c['all']; b=c['alternates']; b1,b3=(b['arms'][m] for m in ['aioi_DTLX','three'])
    all1,all3=(a['arms'][m] for m in ['aioi_DTLX','three'])
    decision='事前の根精度基準を通過した' if x['cycle_root_criteria'] else '事前の根精度基準は未達だった'
    test=get('quartet.json');sa=get('quartet-sanitized.json');stand=get('standing.json');scaff=get('scaffold-public-reference.json')
    assert test['status']==sa['status']=='pass' and stand['status']=='verified'
    normal=x['normal_inventory']; fixed=x['fixed_inventory']
    exception_counts=', '.join(f'{k} {normal.get(k,0)+fixed.get(k,0)}' for k in ('partial','failed','timeout','missing'))
    title='# 置換型転移と3種類の非可逆循環の独立検証'
    text=[title,'',
      f'0.1.38-devの研究用試作を評価した。置換型転移は真の根付き樹を与えた段階で棄却した。3循環の通常探索は、既定1循環から外れた方向の216家族で根正解率が{pct(b1["root"])}から{pct(b3["root"])}に変わり、{decision}。両試作はこの比較用の実装である。','',
      '![置換型転移・3循環の精度と時間](validation/replacement-cycles-20261120/comparison.png)','',
      '左は真の根付き樹での転移検出、中央は通常探索時の主樹の根正解率、右は各540家族の実時間。矢印は良い方向。時間は線形軸で、箱ひげの表示範囲は1.5 IQR。集計には外れ値を含む全件を用いた。[PDF](validation/replacement-cycles-20261120/comparison.pdf)','',
      '## 受容側の1コピーを置き換える転移','',
      '種樹上で受容コピーの祖先を供与側に一度だけ付け替え、そこに通常のDTLXを適用する。8種では置換なしと56通りの有向種対を比較した。同じ樹形を生む別の置換方向は、それぞれの事前確率を維持して周辺化した。強制的に置換を行う場合の枝配置を評価し、置換した分子のその後の合祖時刻や、移動時に供与・受容の両コピーが存在する確率は別に推定しない。1家族あたり最大1件を従来の転移コールに追加する。これは単一コピーへの末端置換に限定した補助判定であり、複数コピー間の一般的な置換の推定は対象外である。','',
      '| 真の根付き遺伝子樹を使用 | 通常DTLXのTP/FP/FN | 置換追加のTP/FP/FN | 通常 → 置換追加 |','|---|---:|---:|---:|']
    for mech,lab in [('replacement','置換型108家族'),('additive','追加型108家族'),('vertical','転移なし・ILS対照108家族')]:
        u,v=(g[mech][m] for m in ['base','candidate'])
        result=(f"F1 {u['F1']:.3f} → {v['F1']:.3f}" if mech!='vertical' else f"家族FPR {u['positive']}/108 → {v['positive']}/108")
        text.append(f"| {lab} | {tri(u['T2'])} | {tri(v['T2'])} | {result} |")
    text+=['','置換型の84コールのうち63件は既定法も検出した正方向、17件は既定法にもあった誤りだった。新規4件はすべて偽陽性。真の供与・受容のサンプルが真の遺伝子樹上で姉妹にならなかった26家族では、どちらも厳密な正解を得られなかった。姉妹になった82家族でも、既定法が取りこぼした14件を補えなかった。遺伝子系譜の合祖時点と、集団間でコピーが移った時点を区別する必要がある。追加型は受容種に2コピーあるため全108家族で補助判定は適用外だった。','',
        '判定基準に従い、候補の通常探索への追加は見送った。別の324家族（各条件108）で、既定6手法を同じNJ初期樹から比較した。下表は各手法の代表履歴。行末のDTLX複数根支持は同一探索のイベント判定である。根を固定した上表とは家族もデコーダも異なる。','',
        '| 通常探索 | 置換型 厳密F1 ↑ | 置換型 正方向/108 ↑ | 垂直対照 陽性/108 ↓ | 追加型 厳密F1 ↑ |','|---|---:|---:|---:|---:|']
    for m,readout in [*[(m,'representative') for m in METHODS],('aioi_DTLX','mixed')]:
        v,r,ad=(x['search'][k][m][readout] for k in ['vertical','replacement','additive'])
        name=nm(m)+(' 複数根支持' if readout=='mixed' else '')
        text.append(f"| {name} | {r['F1']:.3f} | {r['direction']} | {v['positive']} | {ad['F1']:.3f} |")
    text+=['','## 非可逆循環の拡張','',
       '1循環の5成分を、塩基4種の異なる3巡回順序に同じ重みで適用し、家族ごとの配列尤度を周辺化した。可逆成分の事前確率は両モデルとも0.2。3循環は固定樹で根を評価する段階と、通常探索後の全NNI候補および主樹の検証・根診断に用いる。遺伝子樹の通常探索、D/T/L率・ηの推定、デフォルトの根混合イベント重みは既定と同じ。','',
       '| 配列条件 | n | 同じ推定樹で根だけ再評価（1 → 3） | 通常探索の主樹（1 → 3） | 根正解率差、95%区間（ポイント） |','|---|---:|---:|---:|---:|']
    for k,label in zip([*CONDITIONS,'alternates','all'],['可逆','元の循環方向','別方向1','別方向2','根の左右でGC組成が異なる','別方向2条件を統合（主評価）','全条件']):
        v=c[k];n=v['n'];one,three=(v['arms'][m] for m in ['aioi_DTLX','three'])
        text.append(f"| {label} | {n} | {pct(v['fixed']['one'])} → {pct(v['fixed']['three'])} | {round(one['root']*n)} → {round(three['root']*n)} | {100*v['delta']:+.1f} [{ci(v['ci'])}] |")
    text+=['',f"全家族の方向付き転移micro-F1（同一の複数根判定）は{all1['mixed']['F1']:.4f} → {all3['mixed']['F1']:.4f}（差の95%区間 {ci(a['mixed_T2_F1_ci'])}ポイント）。TP/FP/FNは{tri(all1['mixed']['T2'])} → {tri(all3['mixed']['T2'])}。家族別の実時間比の中央値は{a['cost_ratios']['wall']:.2f}倍。固定樹には実際に推定した同一の樹・枝長・率を与え、根の同点に分数点を付けた。通常探索では返された主樹を採点した。",'',
       f"計算コストを抑える方法として、既定の1循環DTLXが返した樹と枝長を保持し、3循環で各根を再評価した。全540家族の首位の根の正解率は{pct(a['fixed']['three'])}。追加プロセスは中央値{1000*a['root_report_only']['additional_wall']:.1f} ms、既定探索との合計は{a['root_report_only']['combined_wall']:.3f} sで、家族別の実時間増加率の中央値は{100*(a['root_report_only']['paired_wall_ratio']-1):.2f}%。この数値は根スコアを出力するまでを測ったもので、首位の根に移した後のイベント再推定は含まない。",'',
       '| 540家族・通常探索 | 根正解率 ↑ | 無根RF ↓ | 代表履歴のT2 F1 ↑ | 実時間中央値 s ↓ | CPU中央値 s ↓ | ピークRSS中央値 MiB ↓ |','|---|---:|---:|---:|---:|---:|---:|']
    for m in ARMS:
        v=a['arms'][m]
        text.append(f"| {nm(m)} | {pct(v['root'])} | {v['rf']:.5f} | {v['representative']['F1']:.3f} | {v['wall']:.3f} | {v['cpu']:.3f} | {v['rss']:.2f} |")
    text+=['','## 設計・数値検証・適用範囲','',
       f"全1,188家族で生成seedを分離した。置換試験は8種の1,000塩基で、強弱2水準のILSと近距離・遠距離の末端転移を含む。msprimeの集団移動記録と移動したコピーを確認した。3循環は2つの履歴生成器×6イベント条件×5置換条件で各9家族、合計540家族。全入力は1,000塩基。置換方向の2条件は元の生成器の塩基を固定規則で置換したものである。推定に正解や生成条件は渡さず、パラメータは家族間で共有しなかった。精度の区間は設計セル内で対応付き家族再標本化4,000回。",'',
       f"四種の全15種樹×全15遺伝子樹で置換なしと12方向の重みを独立に列挙し、最大誤差は{test['scaffold_mixture_max_error']:.2g}。3循環の各根の対数尤度は非一様GTRのSciPy直接計算から最大{test['scipy_max_error']:.2g}、塩基名と置換率を同時に入れ替えた24通りの最大差は{test['permutation_max_error']:.2g}。同じテストはASan/UBSanでも通過した。全225組のDTLX調停尤度も製品版の独立最終再評価と一致した（最大差 {scaff['maximum_absolute_error']:.2g}）。",'',
       f"通常探索は{x['normal_inventory'].get('success',0):,}/5,724件、同じ推定樹での根の照合は{x['fixed_inventory'].get('success',0):,}/1,080件が完了した（{exception_counts}）。常設5手法は研究用3循環バイナリを指定し{stand['rows']}件を照合した。独立パネルの各推定は同じ端末で1 CPUスレッド、120秒上限、aioiは50万評価を上限とした。3循環は1回の根の尤度計算で3通りの循環を評価するため、探索の評価回数が等しくても計算量は異なる。家族内の手法順を交代し、並列の家族処理および常設ベンチの一部が重なった。DL・DLXはモデル上Tを報告しない。FPRは転移なし家族のうち1件以上を報告した割合。方向の再現は種枝の順序を採点し、厳密F1は4要素（両娘の遺伝子集合と向き付きの種枝）を完全一致で照合した。実データ、複数コピーの置換、タンパク質や可変サイト率モデルはこの試験の範囲外。",'',
       '[事前設計](../benchmarks/replacement_cycles_20261120/design.md) · [独立全家族の集計と区間](validation/replacement-cycles-20261120/summary.json) · [既知樹の判定](validation/replacement-cycles-20261120/gate-decision.json) · [内訳](validation/replacement-cycles-20261120/gate-diagnosis.json) · [入力・推定結果・検証記録](validation/replacement-cycles-20261120/)']
    text+=['','## 再現手順','',
      '基準のReleaseビルドを用意し、研究用実行物を次のようにリンクする。両実行物は同じaioi_coreとBEAGLEを使う。入力と全結果はgzipで配布しており、集計と図は保存済みのファイルから再生成できる。','',
      '```sh','study=benchmarks/replacement_cycles_20261120','sh "$study/build.sh" "$AIOI_RELEASE_BUILD" "$PROBE_BIN"','python "$study/readout.py"','python "$study/report.py"','```','',
      '実行を再現する場合は、新規の作業用コピーに公開済みの入力と四種全列挙の検証記録を配置する。study.py の gate、gate_decision.py、study.py の search と cycles の順に実行する。study.py は各回に --aioi、--bin、--generax で絶対パスを受け取る。数値検査は oracles.py と scaffold_reference.py、入力再生成・独立性の照合は inputs_study.py と audit_inputs.py に収録した。[実装と固定条件](../benchmarks/replacement_cycles_20261120/) · [入力・生成ソフトの版](validation/replacement-cycles-20261120/input-audit.json)']
    (ROOT/'docs/replacement_cycles_20261120.md').write_text('\n'.join(text)+'\n')

if __name__=='__main__':main()
