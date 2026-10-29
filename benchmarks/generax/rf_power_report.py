"""Publish the audited simulation readout locally, retaining historical reports."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import statistics

from latest_six_refresh import METHODS


def read(p):return json.loads(p.read_text())


def number(x):return 'N/A' if x is None else f'{x:.2e}' if 0<abs(x)<1e-4 else f'{x:.4f}'


def publish(base,root):
    analysis=base/'analysis';p=read(base/'protocol.json');s=read(analysis/'summary.json');audit=read(base/'verification.json')
    assert audit['status']=='passed' and read(analysis/'figure-qa.json')['status']=='passed' and read(analysis/'quantitative-validation.json')['status']=='passed'
    with (analysis/'family-metrics.csv').open(newline='') as stream:ff=list(csv.DictReader(stream))
    dest=root/'docs/validation/rf-power-20261027-v1';dest.mkdir(parents=True,exist_ok=True)
    figures=root/'docs/figures';figures.mkdir(exist_ok=True)
    dcs=read(dest/'mean-dcs/summary.json') if (dest/'mean-dcs/validation.json').exists() else None
    if (dest/'protocol.json').exists() and read(dest/'protocol.json')!=p:raise FileExistsError('Preserve other protocols')
    for name in ('protocol.json','verification.json','execution-amendment.json'):
        shutil.copyfile(base/name,dest/name)
    for name in ('summary.json','family-metrics.csv','event-metrics.csv','completion.csv','bootstrap.json','box-statistics.json','boxplot-values.csv','axis-ranges.json','figure-qa.json','analysis-provenance.json','quantitative-validation.json'):
        source=analysis/name
        if source.exists():shutil.copyfile(source,dest/name)
    for path in sorted((analysis/'figures').glob('*')):shutil.copyfile(path,figures/path.name)
    primary={(c['first'],c['second']):c for c in s['contrasts'] if c['profile']=='challenging'}
    xdiff=primary['aioi_DTLX','aioi_DTL'];dxdiff=primary['aioi_DLX','aioi_DL'];gdiff=primary['aioi_DTL','GeneRax_DTL']
    interval_text=lambda c:'N/A' if c['ci98_75'] is None else f"{c['ci98_75'][0]:.4f}〜{c['ci98_75'][1]:.4f}"
    table=s['profiles']['challenging']['methods']
    mainrows={m:[r for r in ff if r['profile']=='challenging' and r['method']==m] for m in METHODS}
    wall=lambda m:statistics.median(float(r['wall']) for r in mainrows[m] if r['wall'])
    select=lambda m:statistics.mean(float(r['selectivity']) for r in mainrows[m] if r.get('selectivity',''))
    dcs_description=(f"推定D nodeの平均DCS（全6手法共通Dあり{dcs['challenging']['common_D_positive_families']}家族）はDTLX {100*dcs['challenging']['methods']['aioi_DTLX']['DCS']['mean']:.2f}%、DTL {100*dcs['challenging']['methods']['aioi_DTL']['DCS']['mean']:.2f}%。" if dcs else
        f"DTLXの低DCS選択性は平均{select('aioi_DTLX'):.5f}、GeneRax DTLは{select('GeneRax_DTL'):.5f}。")
    finding=''
    if xdiff['ci98_75'][1]<0 and dxdiff['ci98_75'][1]<0:
        finding=' この条件ではDTLX対DTL、DLX対DLのRF低下を補正済み区間で確認できた。'
    if gdiff['ci98_75'][0]<=0<=gdiff['ci98_75'][1]:
        finding+=' aioi DTLとGeneRax DTLの差は確定できなかった。'
    lines=['# 120独立家族の6手法比較（2026-10-27）','',
        f"aioi {p['version']}（`{p['commit']}`）とGeneRax 2.1.3を、**独立120家族×2情報量条件**で比較した。各条件は同じ120家族に由来し、独立標本を240と数えない。DTLXは標準ML、X罰則0、event companion OFFの1設定だけである。",'',
        '[事前設計](rf_power_benchmark_design_20261027.md)と[登録JSON](../benchmarks/generax/rf_power_design_20261027.json)に、生成条件、難度選択、主要対比、分母を記録した。新入力のため全6手法をLinuxで新規実行し、GeneRaxの過去の時間は再利用していない。','',
        f"主評価の50 sites条件では、DTLX−DTLの平均normalized RF差が{xdiff['delta_mean']:.4f}（98.75%区間{interval_text(xdiff)}）、DLX−DLが{dxdiff['delta_mean']:.4f}（{interval_text(dxdiff)}）だった。aioi DTL対GeneRax DTLの差は{gdiff['delta_mean']:.4f}（{interval_text(gdiff)}）。"+finding,'',
        f"同条件の転移T2 micro F1はDTLX {table['aioi_DTLX']['events']['T2']['F1']:.4f}、DTL {table['aioi_DTL']['events']['T2']['F1']:.4f}、GeneRax DTL {table['GeneRax_DTL']['events']['T2']['F1']:.4f}。DTLXのD recallは{table['aioi_DTLX']['events']['D']['recall']:.4f}、X recallは{table['aioi_DTLX']['events']['X']['recall']:.4f}（DLXは{table['aioi_DLX']['events']['X']['recall']:.4f}）。"+dcs_description+f"wall中央値はDTLX {wall('aioi_DTLX'):.4f} s、DTL {wall('aioi_DTL'):.4f} s、GeneRax DTL {wall('GeneRax_DTL'):.4f} sだった。イベント指標と時間は記述的比較である。",'',
        '## RF distance','',
        '![RF distributions](figures/rf-power-20261027-v1-rf.png)','',
        '| 条件 | 全6手法共通の反復0成功家族 / 予定 | n≥100 |','|---|---:|---|']
    for profile,part in s['profiles'].items():lines.append(f"| {profile} | {part['common_families']}/120 | {'達成' if part['n100_goal_met'] else '未達'} |")
    lines+=['','主指標はunrooted normalized RF。下の平均値は共通成功家族に条件づけた正確度であり、成功率は別に示す。反復0を事前に固定し、良かった反復を選んでいない。','',
        ('| 条件 | 手法 | nRF平均 ↓ | nRF中央値 ↓ | RF=0の割合 ↑ | wall中央値 s ↓ | 平均DCS（共通Dあり家族）% |' if dcs else '| 条件 | 手法 | nRF平均 ↓ | nRF中央値 ↓ | RF=0の割合 ↑ | wall中央値 s ↓ | selectivity平均 ×10⁻³ ↑ |'),'|---|---|---:|---:|---:|---:|---:|']
    for profile,part in s['profiles'].items():
        for m in METHODS:
            rr=[r for r in ff if r['profile']==profile and r['method']==m];tt=[float(r['wall']) for r in rr if r['wall']]
            vv=[float(r['selectivity']) for r in rr if r.get('selectivity','')]
            t=part['methods'][m]
            support=100*dcs[profile]['methods'][m]['DCS']['mean'] if dcs else 1000*statistics.mean(vv) if vv else None
            lines.append(f"| {profile} | {m} | {number(t['RF_mean'])} | {number(t['RF_median'])} | {number(t['RF_zero_fraction'])} | {number(statistics.median(tt) if tt else None)} | {number(support)} |")
    if dcs:lines+=['','平均DCSは各家族内の推定D nodeを平均し、全6手法がDを推定した共通家族を等重みで平均した条件付き指標（50 sites n=64、100 sites n=67）。D=0は未定義で、0点へ置換しない。[平均DCS・D数・精度の詳しい比較](rf_power_mean_dcs_20261027.md)。これは事後の指標更新であり、RF主評価の登録設計と検定は変更していない。']
    lines+=['','## 事前指定したpaired対比','',
        'Δは最初の手法−比較手法。**負なら最初の手法のRFが小さい**。generator×生成regimeで層化したfamily bootstrapを10000回実行し、同じ家族drawを両情報量条件・全手法で共有した。challengingの主要4対比には98.75% Bonferroni区間を使う。moderateは副次的評価である。','',
        '| 条件 | 最初−比較 | n | Δ平均 nRF | 95%区間 | 98.75%区間 |','|---|---|---:|---:|---|---|']
    interval=lambda x:'N/A' if x is None else f'[{x[0]:.4f}, {x[1]:.4f}]'
    for c in s['contrasts']:lines.append(f"| {c['profile']} | {c['first']} − {c['second']} | {c['n']} | {number(c['delta_mean'])} | {interval(c['ci95'])} | {interval(c['ci98_75'])} |")
    lines+=['','## イベントと時間','',
        '[Point plot＋95%区間版](rf_power_pointplots_20261027.md)も保存した。','',
        ('![Challenging profile](figures/rf-power-20261027-v1-box-mean-dcs-challenging.png)' if dcs else '![Challenging profile](figures/rf-power-20261027-v1-challenging.png)'),'',
        ('![Moderate profile](figures/rf-power-20261027-v1-box-mean-dcs-moderate.png)' if dcs else '![Moderate profile](figures/rf-power-20261027-v1-moderate.png)'),'',
        'boxは家族ごとの中央値・四分位点、ひげは1.5 IQR。個別点と外れ値を描かず、描画範囲も見えるひげから決めた。外れ値は統計・CSVから除去していない。wall timeは0始まりの線形軸で、各家族・手法の3反復の中央値。失敗attemptの時間も残した。','',
        ('主図は相対的なremoval selectivityを平均DCSに置換した。DCSは両childの観測種集合のJaccard係数で、推定Dが載るH（Xモデル）またはGで測る。高いほど種集合の重なりが大きいが、Dの正確さ自体ではない。D数・precision・recallも別に示す。最終Gへ同一の種重複ルールを適用した値と、DCSの集約方法の感度も[平均DCSの比較](rf_power_mean_dcs_20261027.md)に保存した。旧selectivityは[歴史的な補助診断](rf_power_dcs_diagnostics_20261027.md)として残す。' if dcs else 'Selectivityは同じ入力のaioi DTLが示したduplicationのうち、各手法で消えたnodeと−DCSの共分散。DCSは両childの観測種集合のJaccard係数。DTL自身は定義上0であり、Dがない・DCS一定・全保持・全削除でも0となる。単独の精度指標ではない。'),'',
        '| 条件 | 真Dあり | 真Tあり | 真T2あり | 真Lobsあり | 真Xあり | DTLにDあり / DCSに変動あり |','|---|---:|---:|---:|---:|---:|---:|']
    for profile,part in s['profiles'].items():
        dd=[r for r in ff if r['profile']==profile and r['method']=='aioi_DTL' and r['common_accuracy']=='True']
        truth=part['truth_positive_families'];counts=[str(truth[k]) for k in ('D','T','T2','Lobs','X')]
        lines.append('| '+profile+' | '+' | '.join(counts)+f" | {sum(int(r['baseline_D_nodes'])>0 for r in dd)} / {sum(r['variable_DCS']=='True' for r in dd)} |")
    lines+=['','F1/recallのboxは全6手法共通の真イベントあり家族に限る。precisionは予測がある家族だけで定義され、未定義を0へ置換しない。下表は共通家族のイベント数を合計したmicro指標で、boxの中央値とは異なる。候補universe外の予測もFPに含める。FPRは共通候補site内の二値指標であり、樹空間全体の正確度を表さない。','']
    for profile,part in s['profiles'].items():
        lines+=['### '+profile,'','| 手法 | event | TP | FP | FN | precision ↑ | recall ↑ | F1 ↑ | candidate FPR ↓ | count MAE ↓ |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for m in METHODS:
            for k in ('D','T','T2','Lobs','X'):
                e=part['methods'][m]['events'][k]
                lines.append(f"| {m} | {k} | {e['TP']} | {e['FP']} | {e['FN']} | {number(e['precision'])} | {number(e['recall'])} | {number(e['F1'])} | {number(e['candidate_FPR'])} | {number(e['count_MAE'])} |")
    lines+=['','![Observable event count errors](figures/rf-power-20261027-v1-counts.png)','',
        '[challengingのイベント分布](figures/rf-power-20261027-v1-challenging-events.png)、[moderateのイベント分布](figures/rf-power-20261027-v1-moderate-events.png)。','',
        'Dはgene分割とspecies branchを照合するstrict duplication。Tはrecipient側だけが観測された転移も含み、T2は両側観測と方向を要求する。Lobsは観測可能なloss frontier、Xは観測可能なX1 block。完全に絶滅した潜在イベントを代表reconciliationのobservable countsと直接比較しない。構造的にXを持たないモデルのX予測は0である。','',
        '## 実行完了率と検証','',
        f"計測は予定4320に対し実行{audit['actual_rows']}、warmupは予定1440に対し{audit['warmup_rows']}。計測statusは`{audit['statuses']}`、warmup statusは`{audit['warmup_statuses']}`。",'',
        '| 条件 | 手法 | success | partial | failed | timeout | late | output-error | missing |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for profile,part in s['profiles'].items():
        for m in METHODS:
            c=part['methods'][m]['statuses'];lines.append('| '+profile+' | '+m+' | '+' | '.join(str(c[k]) for k in ('success','partial','failed','timeout','late-output','output-error','missing'))+' |')
    lines+=['',f"実行host: `{p['host']['node']}` / {p['host']['processor']}。Grid Engineの1 slotとCPU bindingを各家族で検証した。同一ノードで最大24家族を並列実行し、各家族内の全6手法は直列。各processに同じ120秒whole-command ceilingを適用した。これはconsumed CPUや尤度評価数を一致させる条件ではない。",'',
        'GCC 13.2.0で両ソフトをReleaseビルド。GeneRaxはMPI OFFと既存のassert side-effect修正を使った独立比較用実行物。aioiのnative inference sourceは公開0.1.24と同一。Linuxでnative CTest 71/71、reference-enabled CTest 91/91、install/version検証が通った。[Release receipt](validation/rf-power-20261027-v1/release-receipt.json)。参照検証の初回3件はmacOS用identity collectorのLinux呼出しで失敗し、既存GNU collectorへ接続して全reference testsを再実行した。失敗receiptとログを保存している。','',
        f"独立検証件数: `{audit['checks']}`。独立尤度の最大絶対誤差: `{audit['maximum_independent_error']}`。入力・native source・binary/library・コマンド・生成設定・出力inventoryをhash照合し、反復間のscientific state一致も確認した。",'',
        '## 生成機構による感度と限界','',
        '![Generator sensitivity](figures/rf-power-20261027-v1-generator.png)','',
        'undated forwardとfinite-time AsymmeTreeをそれぞれ60家族、S/DL/DTL/X/DLX/DTLXを各10家族含めた。生成条件はイベントが実現したことを保証しない。admissionは遺伝子数・観測種数・binary条件だけで行い、真イベント数、DCS、RF、手法の勝敗で家族を選んでいない。生成機構別の分母・イベント成績はsummary JSONに保存した。','',
        'pilot24家族の共通NJだけでbranch scale0.5、50/100 sitesを選び、その後に独立120家族を生成した。確認結果を見た難度調整、手法選別、追加家族による有意差探索は行っていない。16種・12–24 genesという範囲のsimulationであり、大規模家族や実データ一般の優越性を示すものではない。モデルのorigin、recipient、root探索、停止規則は完全には同一でなく、同じwall ceiling下の各実装を比較している。共有ノード上の他ジョブによる負荷の影響は残る。','',
        '## 再現用データ','',
        '[Protocol](validation/rf-power-20261027-v1/protocol.json)、[集計](validation/rf-power-20261027-v1/summary.json)、[検証](validation/rf-power-20261027-v1/verification.json)、[family CSV](validation/rf-power-20261027-v1/family-metrics.csv)、[全イベントCSV](validation/rf-power-20261027-v1/event-metrics.csv)、[全予定slot CSV](validation/rf-power-20261027-v1/completion.csv)、[図の値](validation/rf-power-20261027-v1/boxplot-values.csv)、[axis ranges](validation/rf-power-20261027-v1/axis-ranges.json)。', '',
        '[CPU割当て・最大並列数の監査](validation/rf-power-20261027-v1/cluster-validation.json)、[入力・独立seedの監査](validation/rf-power-20261027-v1/input-design-validation.json)、[旧boxplotの描画修正記録](validation/rf-power-20261027-v1/rendering-amendment.json)も保存した。全家族の実行区間は487.3秒（queue/build/監査時間を含まない）。旧boxplotの注釈・ラベル修正では34001個の観測値、四分位点・ひげ、描画範囲をHPC版と完全一致させている。平均DCSへの指標更新は別記した追加集計であり、元の推定結果と履歴は保存している。','',
        '生の実行receipt・出力・buildと初回失敗ログはshirokaneの`~/benchmark_work/aioi-rf-power-20261027-v1/`に保存する。','']
    (root/'docs/rf_power_benchmark_20261027.md').write_text('\n'.join(lines))
    print(dict(report=str(root/'docs/rf_power_benchmark_20261027.md'),published_evidence=str(dest)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);args=parser.parse_args();publish(args.directory.resolve(),args.root.resolve())
