"""Write the complete numerical readout after checking the run inventories."""
import csv
import json
from collections import Counter
from pathlib import Path
from analyze import MODES, METHODS, OUT, TYPES, TYPE_NAME

VALIDATION = 'validation/generax-matched-cds-20261121'
REPORT = OUT.parents[1] / 'generax_matched_cds_20261121.md'


def read_csv(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def num(v, digits=3):
    return f'{float(v):.{digits}f}' if v not in (None,'') else '—'


def point_interval(r):
    return f"{float(r['difference']):+.3f} [{float(r['ci_low']):+.3f}, {float(r['ci_high']):+.3f}]"


def main():
    rows = read_csv('summary.csv')
    common = {(r['mode'],r['type'],r['method']):r for r in rows if r['subset']=='full' and r['scope']=='common18'}
    completion = read_csv('completion.csv')
    comp = {(r['mode'],r['type'],r['method']):r for r in completion}
    contrasts = read_csv('paired_contrasts.csv')
    cohorts = json.loads((OUT/'cohorts.json').read_text())
    truth = json.loads((OUT/'truth_counts.json').read_text())
    check = json.loads((OUT/'verification.json').read_text())
    report = ['# 同じCDSを使ったGeneRaxとaioiの比較', '',
              'シミュレーションした120個の独立遺伝子家族から、各家族につき1つの300コドンアラインメントを生成した。DNAはその900塩基、タンパク質は標準遺伝暗号による300残基の翻訳、コドンは元の300トリプレットである。8種・各6–12遺伝子で、全1,001配列の300,300コドンについて翻訳と61状態符号からの復元を照合した。',
              '', f"2種類の履歴生成法（undated-forwardとAsymmeTree）のそれぞれについて、S・DL・DTL・X・DLX・DTLXの6条件を各10家族生成した。可逆なコドン置換と同義置換に方向性のある条件が各60家族ある。真の観測可能イベントはDが{truth['D']}件、両側が観測されたTが{truth['T2']}件（{truth['T2_positive_families']}家族）、Lの観測境界が{truth['Lobs']}件、局所再配置Xが{truth['X']}件だった。Xは定義した生成過程での正解である。共通のタンパク質NJ初期樹の根は9/120家族で正しく、平均無根RFは0.0649だった。", '',
              '### 比較条件', '',
              '各家族の全18通りに同一の種樹・対応表・タンパク質NJ初期樹（根と枝長も同一）を与えた。通常の根・樹形・枝長探索を行い、SPR半径を2、各実行を1スレッド・180秒、同時実行を最大8に揃えた。aioiは候補樹の全根枝を比較する設定、GeneRaxは標準の根探索（根の近傍を反復して比較）を使った。各実装の探索順序・停止条件・イベントの確率定義に従う。aioiの上限は50万評価・1,000ラウンド。代表履歴を採点し、支持度計算を省いた。実行環境はApple M2 Max。', '',
              '- **共通の率を固定した比較**ではDNAをJC+R4、タンパク質をLG+R4、コドンをGY94+F3X4+R4とした。各形式内で両エンジンに同じ置換行列・4カテゴリ・該当するD/T/L率を与えた。Xがあるモデルではη=0.2。生成側はGY94（κ=2、ω=0.6、各位置のA/C/G/T=0.30/0.20/0.24/0.26）を基に、4カテゴリの率を0.15/0.55/1.15/2.15とした。推定側ではκ=2、ω=0.5、A/C/G/T=0.27/0.23/0.23/0.27、率0.2/0.6/1.2/2を用いた。',
              '- **家族ごとに率を推定する比較**では、DNAとタンパク質は各ツールで推定した。コドンのGeneRax 2.1.3は、aioiの配列尤度だけで共通の初期樹上のκ・ω・部位率を推定し、F3X4を配列から求めた。その行列と部位率を固定して、GeneRaxでイベント率、根、枝長、樹形を推定した。校正はDL・DTLの各実行に含む。aioiのコドン探索はネイティブの同時最適化を使用した。コドンの時間および精度の比較対象はこの2つのワークフローである。',
              '', '方向付き転移F1は、供与・受容遺伝子側の集合と種樹上の両枝が一致する厳密なマイクロF1。D・L・Xもシミュレーションと推定のイベントを多重度込みで照合した。根正解率は真の遺伝子樹の根の二分割との完全一致。RFは無根の正規化RF距離で、0が完全一致。転移FPRは真の両側転移がない家族で1件以上を呼んだ割合。失敗・時間切れは未採点。時間は検索と履歴出力を含み、共通の初期樹生成・符号化を除外した。', '']
    for mode in ('ml','controlled'):
        title = '家族ごとに率を推定' if mode=='ml' else '共通の率を固定'
        n=len(cohorts[mode+'_full'])
        positive=truth['common_sets'][mode+'_full']['transfer_positive_families']
        true_t=truth['common_sets'][mode+'_full']['events']['T2']
        report.extend([f'## {title}', '',f'全18通りが揃った同じ{n}家族の比較。この共通集合で真の両側転移を含むのは{positive}家族、計{true_t}件。完了列は各組の全120家族に対する件数。時間・CPU・メモリは共通家族の中央値、RSSは子プロセスを含む推定ピークである。Dのみ等で扱えないイベントはダッシュで表した。', '',
                       f'![Tree and event accuracy]({VALIDATION}/accuracy-{mode}.png)', '',
                       '| 入力 | 手法 | 完了/120 | 根正解 | RF ↓ | D F1 ↑ | 方向T F1 ↑ | T FPR ↓ | Lobs F1 ↑ | X F1 ↑ | wall 秒 ↓ | CPU 秒 ↓ | RSS MiB ↓ |',
                       '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for t in TYPES:
            for m in METHODS:
                r=common[mode,t,m];c=comp[mode,t,m];rec=m.split('_')[1]
                vals=[TYPE_NAME[t],m.replace('_',' '),c['success']+'/120',r['root_hits']+'/'+str(n),
                      num(r['rf']),num(r['D_f1']),num(r['T2_f1']) if 'T' in rec else '—',
                      num(r['T2_fpr']) if 'T' in rec else '—',num(r['Lobs_f1']),num(r['X_f1']) if 'X' in rec else '—',
                      num(r['wall'],2),num(r['cpu'],2),num(r['rss'],1)]
                report.append('| '+' | '.join(vals)+' |')
        report.extend(['','同じ家族での差（aioi DTL − GeneRax DTL）。ここでは両手法が完了した家族を使うため、上表と分母が異なる場合がある。角括弧は生成法×イベント条件で層別した家族対応ブートストラップ4,000回の95%区間。複数比較の補正は行っていない。', '',
                       '| 入力 | 対応家族数 | 根正解率の差 | 方向T F1の差 | D F1の差 | RFの差 |','|---|---:|---:|---:|---:|---:|'])
        for t in TYPES:
            cs={r['metric']:r for r in contrasts if r['mode']==mode and r['left']==t+'/aioi_DTL' and r['right']==t+'/GeneRax_DTL'}
            report.append('| '+' | '.join([TYPE_NAME[t],cs['root']['n'],*(point_interval(cs[k]) for k in ('root','T2_f1','D_f1','rf'))])+' |')
        report.append('')
    report.extend(['## 時間と完了状況', '', f'![Wall times]({VALIDATION}/wall-time.png)', '',
                   '壁時計時間は線形軸で、パネルごとに目盛りが異なる。箱は四分位範囲、ひげは1.5 IQR内の最端の観測。個別点と外れ値マーカーは省き、表示範囲もひげから定めた。集計には全対象観測を使った。','',
                   '| 条件 | 完了 | partial | failed | timeout | 出力異常 | missing |','|---|---:|---:|---:|---:|---:|---:|'])
    for mode in ('controlled','ml'):
        rs=[r for r in completion if r['mode']==mode]
        report.append('| '+' | '.join([mode,*(str(sum(int(r[k]) for r in rs)) for k in ('success','partial','failed','timeout','output-error','missing'))])+' |')
    report.extend(['',f'家族ごとの率推定は事前に指定した24家族と追加の96家族の2回に分け、各家族の全手法・全入力を同じ回で測定した。ホストの時間帯による速度変動を確認できるよう、各回のwallとCPU/wallも保存した。[実行回別の内訳]({VALIDATION}/fitted_waves.csv)', '', '## 入力・尤度の検証と再現用データ','',
                   'GeneRaxの61状態行列は、1塩基違いにのみ交換率を与えるGY94を指定したもの。全61状態を含む独立テストに加え、実際のGeneRax出力の枝長をaioiに戻して配列対数尤度を再計算した。', '',
                   '| 条件・入力 | 検証件数 | 最大絶対差（対数尤度） | 出力丸めを考慮した許容値超過 |','|---|---:|---:|---:|'])
    for name,g in sorted(check['sequence_likelihood_checks'].items()):
        report.append(f"| {name} | {g['n']} | {num(g['max_absolute_difference'],6)} | {g['outside_tolerance']} |")
    report.extend(['', 'この比較は小規模な遺伝子樹と300コドンの配列を対象とする。1家族内の形式間比較には同じ遺伝子履歴と観測配列を使用しており、形式の変更は利用できる置換情報と推定モデルを同時に変える。','',' | '.join(
        [f'[全18組の要約]({VALIDATION}/summary.csv)',f'[制限時間・完了状況]({VALIDATION}/completion.csv)',f'[対応差と95%区間]({VALIDATION}/paired_contrasts.csv)',f'[家族別の採点]({VALIDATION}/family_metrics.csv.gz)']),'',
        ' | '.join([f'[入力・正解・初期樹]({VALIDATION}/inputs.jsonl.gz)',f'[初回の実行記録]({VALIDATION}/results.jsonl.gz)',f'[追加96家族の実行記録]({VALIDATION}/extension.jsonl.gz)',f'[独立検証]({VALIDATION}/verification.json)','[設計・実行手順](../benchmarks/generax_matched_cds_20261121/README.md)'])])
    report[2:2] = [
        '**同じCDSからのイベント推定では、DNA入力が最も速く、コドン入力による方向付き転移F1の上昇は確認できなかった。** 家族別に率を推定した共通110家族で、aioi DTLの方向付き転移F1はDNA・タンパク質・コドンの順に0.286、0.280、0.283、wall中央値は0.22、1.49、38.12秒だった。GeneRax DTLはそれぞれ0.180、0.173、0.178、wall中央値は0.09、0.67、18.02秒だった。',
        '',
        'aioi DTLとGeneRax DTLだけが完了した家族を対応させると、家族別推定での転移F1の差はDNAで+0.114、タンパク質で+0.118、コドンで+0.113だった。共通の率を固定するとGeneRax DTLが全3形式でaioi DTLを上回った。観察された順位はパラメータの扱いに依存し、原因を個々の最適化処理に帰属するには追加の比較が必要である。',
        '',
        'DNAの家族別推定では、転移陰性92家族のうち転移を予測したのはGeneRax DTLで22、aioi DTLで16、aioi DTLXで5だった。一方、真の34転移の回収は順に9、13、10件。DTLXの低い偽陽性率には、DTLよりも回収する真の転移が少ないという代償があった。',
        '']
    REPORT.write_text('\n'.join(report)+'\n')


if __name__ == '__main__':
    main()
