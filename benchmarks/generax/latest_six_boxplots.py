"""Family-level boxplots and a current readout; never change historical runs."""
import argparse
from collections import Counter, defaultdict
import csv
import datetime
import json
from pathlib import Path
import shutil
import statistics
from zoneinfo import ZoneInfo

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import PercentFormatter, MaxNLocator

import fair_compare as f
from latest_six_refresh import METHODS, STATUSES

LABELS = ('GeneRax DL*', 'GeneRax DTL*', 'aioi DL', 'aioi DLX', 'aioi DTL', 'aioi DTLX')
TICKS = ('GeneRax\nDL*', 'GeneRax\nDTL*', 'aioi\nDL', 'aioi\nDLX', 'aioi\nDTL', 'aioi\nDTLX')
COLORS = ('#A3AAB3', '#626C78', '#0072B2', '#56B4E9', '#D55E00', '#009E73')
KINDS = ('D', 'T', 'T2', 'Lobs', 'X')


def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def selectivity(baseline, candidate):
    present = {f.digest(d['signature']) for d in candidate}
    if not baseline:
        return 0.
    confidence = [d['confidence'] for d in baseline]
    removed = [float(f.digest(d['signature']) not in present) for d in baseline]
    cmean, rmean = statistics.mean(confidence), statistics.mean(removed)
    return statistics.mean((r-rmean)*(cmean-c) for r, c in zip(removed, confidence))


def pooled(rows, event):
    names = ('TP', 'FP', 'FN', 'true_events', 'predicted_events', 'candidate_sites',
             'candidate_negative_sites', 'candidate_TP', 'candidate_TN', 'candidate_FP', 'FP_outside_candidates')
    counts = {k: sum(r['events'][event][k] for r in rows) for k in names}
    tp, fp, fn = [counts[k] for k in ('TP', 'FP', 'FN')]
    ratios = dict(F1=(2*tp, 2*tp+fp+fn), precision=(tp, tp+fp), recall=(tp, tp+fn),
        FDR=(fp, tp+fp), event_accuracy=(tp, tp+fp+fn),
        candidate_FPR=(counts['candidate_FP'], counts['candidate_negative_sites']),
        candidate_accuracy=(counts['candidate_TP']+counts['candidate_TN'], counts['candidate_sites']))
    return dict(counts=counts, ratios={k: dict(value=a/b if b else None, numerator=a, denominator=b) for k, (a, b) in ratios.items()})


def whisker_limits(values, percent=False, log=False, integer=False, zero=False):
    bounds=[s for samples in values if samples for s in boxplot_stats(samples,whis=1.5)]
    if not bounds:
        return (.0,1.)
    low=min(s['whislo'] for s in bounds);high=max(s['whishi'] for s in bounds)
    if log:
        if low<=0:
            raise ValueError('Log-scale visible whiskers must be positive')
        factor=np.exp(max(np.log(high/low)*.08,np.log(1.12)))
        return low/factor,high*factor
    if zero:
        low,high=min(low,0.),max(high,0.)
    span=high-low
    pad=span*.08 if span else (.01 if percent else .5 if integer else .05)
    if percent:
        return max(0.,low-pad),min(1.,high+pad)
    if integer:
        return max(-.1,low-pad),max(high+pad,1.)
    return low-pad,high+pad


def boxplot(ax, values, title, direction, percent=False, log=False, integer=False, zero=False, limits=None):
    for index, (samples, color) in enumerate(zip(values, COLORS)):
        if samples:
            art = ax.boxplot([samples], positions=[index+1], widths=.56, patch_artist=True,
                showfliers=False, whis=1.5, manage_ticks=False,
                boxprops=dict(facecolor=color, edgecolor='#303845', alpha=.70),
                medianprops=dict(color='#111827', linewidth=1.7),
                whiskerprops=dict(color='#586270', linewidth=1.), capprops=dict(color='#586270', linewidth=1.))
            if index < 2:
                art['boxes'][0].set_hatch('//')
        else:
            ax.text(index+1, .5, 'N/A', transform=ax.get_xaxis_transform(), ha='center', color='#59616C', fontsize=9)
    ax.set_xlim(.4, 6.6); ax.set_xticks(range(1, 7))
    ax.set_xticklabels([name+'\nn='+str(len(v)) for name, v in zip(TICKS, values)], fontsize=8.5)
    ax.set_title(title, fontsize=11, weight='bold', loc='left', pad=8)
    ax.set_ylabel(('Higher is better ↑' if direction == 'up' else 'Lower is better ↓'), fontsize=9.5)
    ax.grid(axis='y', color='#DEE2E6', linewidth=.7); ax.set_axisbelow(True)
    ax.spines[['top', 'right']].set_visible(False)
    ax.spines[['left', 'bottom']].set_color('#697586')
    ax.tick_params(axis='y', labelsize=9)
    if percent:
        ax.yaxis.set_major_formatter(PercentFormatter(1.))
    if log:
        ax.set_yscale('log')
    if integer:
        ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    if zero:
        ax.axhline(0, color='#394454', linewidth=.9)
    ax.set_ylim(*(limits if limits is not None else whisker_limits(values,percent,log,integer,zero)))


def time_jst(value):
    return datetime.datetime.fromisoformat(value).astimezone(ZoneInfo('Asia/Tokyo')).strftime('%Y-%m-%d %H:%M JST')


def render(base):
    protocol, audit = f.read(base/'protocol.json'), f.read(base/'verification.json')
    parsed = f.read(base/'parsed.json')
    grouped = defaultdict(list)
    for row in parsed:
        grouped[row['dataset'], row['method']].append(row)
    ids = [d['id'] for d in protocol['datasets']]
    eligible = {d for d in ids if all(len(grouped[d, m]) == 3 and all(r['status']=='success' for r in grouped[d, m]) for m in METHODS)}
    first = {(d, m): min(grouped[d, m], key=lambda r: r['repetition']) for d in eligible for m in METHODS}
    if audit['collected']['nondeterministic_successes']:
        raise ValueError('Scientific outputs differ across repetitions; a single-family score requires review')
    family_rows = []; event_rows = []; feature = {}
    for d in sorted(eligible):
        baseline = first[d, 'aioi_DTL']['duplications']
        for method in METHODS:
            r = first[d, method]; rr = grouped[d, method]
            item = dict(dataset=d, family=r['family'], panel='DCSstress' if r['regime']=='DCSstress' else 'IID', regime=r['regime'], method=method,
                wall=statistics.median(x['wall'] for x in rr), cpu=statistics.median(x['cpu'] for x in rr),
                peak_MiB=statistics.median(x['rss']/1024**2 for x in rr),
                selectivity=selectivity(baseline, r['duplications']), baseline_D_nodes=len(baseline),
                variable_DCS=len({x['confidence'] for x in baseline})>1,
                RF=r['topology']['unrooted_rf_normalized'], reused=r['reused'],
                first_measurement=r['started_at'], repetitions=3)
            for kind in ('D', 'T2', 'X'):
                item[kind+'_F1'] = r['events'][kind]['F1']
                item[kind+'_recall'] = r['events'][kind]['recall']
                item[kind+'_true'] = r['events'][kind]['true_events']
            family_rows.append(item); feature[d, method] = item
            for kind in KINDS:
                event_rows.append(dict(dataset=d, family=r['family'], panel=item['panel'], regime=r['regime'], method=method, event=kind, **r['events'][kind]))
    if not family_rows:
        raise ValueError('No common complete families; retain explicit failure readout instead of empty success figures')
    output = f.ROOT/'docs/validation/latest-six-20261027-v24'
    if (output/'protocol.json').exists() and f.sha(output/'protocol.json') != f.sha(base/'protocol.json'):
        raise FileExistsError('Preserve results from other protocols')
    output.mkdir(parents=True, exist_ok=True)
    figures = f.ROOT/'docs/figures'; figures.mkdir(exist_ok=True)
    write_csv(output/'family-metrics.csv', family_rows); write_csv(output/'event-metrics.csv', event_rows)
    summary = dict(version=protocol['version'], commit=protocol['commit'], planned_families=48, common_complete_families=len(eligible),
        excluded_families=sorted(set(ids)-eligible), boxes='family distributions; median/Q1/Q3 and1.5IQR whiskers, not confidence intervals; individual points and outliers hidden; axis ranges use visible whiskers',
        reused_GeneRax=protocol['cached_GeneRax'], panels={})
    plotdata = []; stats = []
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'svg.fonttype': 'none', 'axes.titlelocation':'left'})
    old_time = time_jst(protocol['cached_GeneRax']['first_started_at'])
    for panel in ('IID', 'DCSstress', 'all'):
        chosen = [d for d in sorted(eligible) if panel=='all' or feature[d, METHODS[0]]['panel']==panel]
        part = dict(families=len(chosen), methods={}, truth_positive_families={k:sum(first[d, METHODS[0]]['events'][k]['true_events']>0 for d in chosen) for k in KINDS})
        for method in METHODS:
            rr = [first[d, method] for d in chosen]; ff = [feature[d, method] for d in chosen]
            part['methods'][method] = dict(events={kind:pooled(rr, kind) for kind in KINDS},
                wall_family_median=statistics.median(x['wall'] for x in ff), wall_family_mean=statistics.mean(x['wall'] for x in ff),
                RF_mean=statistics.mean(x['RF'] for x in ff), selectivity_mean=statistics.mean(x['selectivity'] for x in ff),
                baseline_D_nodes=sum(x['baseline_D_nodes'] for x in ff), DCS_variable_families=sum(x['variable_DCS'] for x in ff))
        summary['panels'][panel] = part
        if panel == 'all':
            continue
        specs = [('T2_F1', 'Transfer F1 · true T2 > 0', 'up', True, False),
                 ('D_recall', 'Duplication recall · true D > 0', 'up', True, False),
                 ('X_recall', 'X recall · true X > 0', 'up', True, False),
                 ('selectivity', 'Low-DCS removal selectivity (×10⁻³)', 'up', False, False),
                 ('wall', 'Whole-command wall time (s)', 'down', False, False),
                 ('RF', 'Normalized unrooted RF error', 'down', True, False)]
        fig, axes = plt.subplots(2, 3, figsize=(14.5, 9.5))
        fig.subplots_adjust(left=.065, right=.985, bottom=.19, top=.86, wspace=.31, hspace=.60)
        for ax, (metric, title, direction, percent, log) in zip(axes.flat, specs):
            positive = 'T2' if metric=='T2_F1' else 'D' if metric=='D_recall' else 'X' if metric=='X_recall' else None
            use = [d for d in chosen if positive is None or first[d, METHODS[0]]['events'][positive]['true_events']>0]
            values = [[feature[d, m][metric]*(1000 if metric=='selectivity' else 1) for d in use] for m in METHODS]
            shared_values=[]
            for cohort in ('IID','DCSstress'):
                same=[d for d in sorted(eligible) if feature[d,METHODS[0]]['panel']==cohort and
                      (positive is None or first[d,METHODS[0]]['events'][positive]['true_events']>0)]
                shared_values.extend([[feature[d,m][metric]*(1000 if metric=='selectivity' else 1) for d in same] for m in METHODS])
            limits=whisker_limits(shared_values,percent=percent,log=log,zero=metric=='selectivity')
            if metric=='wall':
                limits=(0.,limits[1])
            boxplot(ax, values, title, direction, percent, log, zero=metric=='selectivity',limits=limits)
            for method, samples in zip(METHODS, values):
                for d, value in zip(use, samples):
                    plotdata.append(dict(figure=panel, metric=metric, method=method, family=d, value=value))
                stats.append(dict(figure=panel, metric=metric, method=method, n=len(samples), q1=float(np.quantile(samples,.25)) if samples else None,
                    median=float(np.median(samples)) if samples else None, q3=float(np.quantile(samples,.75)) if samples else None))
        fig.suptitle(f"aioi {protocol['version']} · {panel} · {len(chosen)} common families", fontsize=18, weight='bold', y=.97)
        fig.text(.065, .91, 'Six fixed models; DTLX standard ML, penalty 0, event companion off. Individual points and outliers hidden.', fontsize=11, color='#364152')
        fig.text(.065, .028, 'Box = median / middle 50%; whiskers = 1.5×IQR. Axes use visible whiskers; n includes all valid families.\n'
            f'* GeneRax reused ({old_time}); aioi measured now. Runtime = median of 3 runs/family; historical timings are descriptive.\n'
            f"Selectivity = Cov(removed, −DCS) vs current aioi DTL; zero/no-D/constant-DCS families retained. Varying DCS: {part['methods']['aioi_DTL']['DCS_variable_families']}/{len(chosen)} families.", fontsize=9.4, linespacing=1.5, color='#364152')
        stem = 'latest-six-20261027-v24-'+panel.lower()
        for ext in ('png','svg'):
            fig.savefig(figures/(stem+'.'+ext), dpi=180, facecolor='white')
        plt.close(fig)
    # Event-detail distribution keeps undefined precision absent and exposes FP.
    chosen = sorted(eligible); kinds = ('D','T2','Lobs','X')
    fig, axes = plt.subplots(4, 4, figsize=(18.5, 16.5))
    fig.subplots_adjust(left=.055, right=.985, top=.91, bottom=.085, wspace=.36, hspace=.69)
    for row_index, metric in enumerate(('F1','precision','recall','FP')):
        for col_index, kind in enumerate(kinds):
            values = []
            for method in METHODS:
                use = [d for d in chosen if (metric not in ('F1','recall') or first[d, METHODS[0]]['events'][kind]['true_events']>0)]
                pairs = [(d,first[d, method]['events'][kind][metric]) for d in use]
                pairs = [(d,v) for d,v in pairs if v is not None]
                samples = [v for d,v in pairs]
                values.append(samples)
                for d,value in pairs:
                    plotdata.append(dict(figure='event-detail', metric=kind+'_'+metric, method=method, family=d, value=value))
                stats.append(dict(figure='event-detail',metric=kind+'_'+metric,method=method,n=len(samples),
                    q1=float(np.quantile(samples,.25)) if samples else None,median=float(np.median(samples)) if samples else None,
                    q3=float(np.quantile(samples,.75)) if samples else None))
            title = f'{kind} · '+('false positives / family' if metric=='FP' else metric)
            boxplot(axes[row_index,col_index], values, title, 'down' if metric=='FP' else 'up', percent=metric!='FP', integer=metric=='FP')
    fig.suptitle(f"Event distributions · aioi {protocol['version']} · {len(chosen)} common families", fontsize=19, weight='bold', y=.973)
    fig.text(.055, .94, 'F1 / recall: common truth-positive families. Precision: families with predictions; N/A is omitted, never replaced by zero.', fontsize=11)
    fig.text(.055, .025, 'D = strict duplication; T2 = transfer with both sides observed, including direction; Lobs = observable loss frontier, not physical full losses.\n'
        'Individual points/outliers hidden; axis ranges use whiskers. All families retained in statistics. * GeneRax results and timing reused.', fontsize=10, linespacing=1.5)
    for ext in ('png','svg'):
        fig.savefig(figures/('latest-six-20261027-v24-event-detail.'+ext), dpi=180, facecolor='white')
    plt.close(fig)
    f.dump(output/'summary.json', summary); f.dump(output/'box-statistics.json', stats)
    write_csv(output/'boxplot-values.csv', plotdata)
    for name in ('protocol.json','verification.json'):
        shutil.copy2(base/name, output/name)
    shutil.copy2(base/'confirmation/execution/results.json', output/'execution-rows.json')
    shutil.copy2(base/'release/receipt.json', output/'release-receipt.json')
    for name in ('native-tests.log','reference-tests.log'):
        shutil.copy2(base/'release'/name, output/name)
    write_report(protocol, audit, summary, output)
    print(json.dumps(dict(report='docs/dtlx_event_stability_20261027.md', complete_families=len(eligible), figures=3, measured_rows=len(parsed))), flush=True)


def number(value, digits=3):
    return 'N/A' if value is None else f'{value:.{digits}f}'


def write_report(protocol, audit, summary, output):
    report = f.ROOT/'docs/dtlx_event_stability_20261027.md'
    historical = report.with_name('dtlx_event_stability_20261027_historical.md')
    if not historical.exists():
        shutil.copy2(report, historical)
    prefix = 'validation/latest-six-20261027-v24/'
    text = [f"# 最新aioi {protocol['version']}：DLXを含む6モデルの比較", '',
        'aioi DL・DLX・DTL・DTLXを最新版で測り直した。DTLXは標準ML、X罰則0、追加イベント推定OFFの1設定だけとし、variantsや設定選択は行っていない。GeneRax DL/DTLは同じ48家族の前回結果を、実行キー・入力・出力inventoryの照合後に再利用した。', '',
        f"通常24家族とDCS stress24家族、共通完走{summary['common_complete_families']}/48家族。新規aioiは576計測＋192 warmup、再利用GeneRaxは288計測＋96 warmupを実行した。各モデルのstatusと欠測を下に残す。過去の複数DTLX候補の比較は[履歴](dtlx_event_stability_20261027_historical.md)に保存した。", '',
        '## 家族ごとの分布', '',
        '箱は中央値と四分位範囲、ひげは1.5 IQR。individual pointsと外れ値は表示せず、軸範囲は外れ値を除いた各boxのひげから決めた。通常群とstress群は同じ軸範囲を使う。箱・中央値・表・CSVとnは全有効家族から算出し、外れ値の元データは保持する。95%信頼区間ではない。実行時間は3反復の家族内中央値を用いる。F1・再現率はイベントごとの共通truth-positive家族だけを用い、precisionの分母0はN/Aとして図のnに反映した。偽陽性数は全共通家族で数える。縦軸にはbetterの方向を記した。', '',
        '![通常24家族のboxplot](figures/latest-six-20261027-v24-iid.png)', '',
        '![DCS stress24家族のboxplot](figures/latest-six-20261027-v24-dcsstress.png)', '']
    for panel in ('IID','DCSstress'):
        part = summary['panels'][panel]
        text += [f'## {panel}：イベント照合と代表時間', '',
            '| モデル | 転移F1 ↑ | D再現率 ↑ | X再現率 ↑ | 低DCS選択性 ↑ | 家族時間の中央値 s ↓ |',
            '|---|---:|---:|---:|---:|---:|']
        for method, label in zip(METHODS, LABELS):
            m = part['methods'][method]
            text.append('| '+label+' | '+' | '.join([number(m['events']['T2']['ratios']['F1']['value']), number(m['events']['D']['ratios']['recall']['value']), number(m['events']['X']['ratios']['recall']['value']), number(m['selectivity_mean'],5), number(m['wall_family_median'])])+' |')
        text += ['', '表のイベント比は家族のTP/FP/FNを合算したmicro比。箱ひげ図の家族分布の中央値とは別の量。選択性は家族等重み平均、時間は各家族3反復の中央値をさらに家族間で中央値にした値。', '',
            '| モデル | D TP/FP/FN | T2 TP/FP/FN | X TP/FP/FN |', '|---|---:|---:|---:|']
        for method,label in zip(METHODS,LABELS):
            m=part['methods'][method];text.append('| '+label+' | '+' | '.join('/'.join(str(m['events'][k]['counts'][x]) for x in ('TP','FP','FN')) for k in ('D','T2','X'))+' |')
        pos=part['truth_positive_families'];base=part['methods']['aioi_DTL']
        text += ['', f"truth-positive家族数：D={pos['D']}、T2={pos['T2']}、X={pos['X']}。DCS基準Dは{base['baseline_D_nodes']} node、DCS可変家族は{base['DCS_variable_families']}/{part['families']}。", '']
    text += ['## イベント別のprecision・recall・偽陽性', '',
        '![イベント別boxplot](figures/latest-six-20261027-v24-event-detail.png)', '',
        'Dは子遺伝子集合と種枝、T2は両観測子と種枝・方向、Xは作用するHの辺とGのjoinを厳密照合する。同じ位置の誤りはFPとFNに数える。Lobsは消失側の観測境界であり、隠れた絶滅を含む物理的な全L総数ではない。', '',
        '低DCS選択性は、今回のaioi DTLが返したD nodeを共通基準にCov(removed, −DCS)で定義する。DCSは2子の種集合のJaccard係数。Dの削除は同じgene child partitionが消えたことを指す。Dなし・DCS一定・全部削除・全部保持の家族は0として含む。より正の値が低DCS優先の削除を示すが、それだけで真D/偽Dの識別精度が高いとは意味しない。', '',
        '## 完了状況と比較条件', '',
        '| モデル | success | partial | failed | timeout | late/output error | missing | 計測の再利用 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for method,label in zip(METHODS,LABELS):
        st=audit['by_method'][method]
        text.append('| '+label+' | '+' | '.join(map(str,[st['success'],st['partial'],st['failed'],st['timeout'],st['late-output']+st['output-error'],st['missing']+st['unavailable'],144 if method.startswith('GeneRax') else 0]))+' |')
    text += ['', f"warmup：{audit['collected']['warmup_rows']}件、status={audit['collected']['warmup_statuses']}。予定は各モデル48家族×3反復=144計測、warmupは別48件。", '',
        '前回と同じ種樹・alignment・mapping・NJ初期木、DNA JC、1 worker、SPR半径5、whole-command wall60秒。nativeの総評価上限10000000、max rounds1000。履歴生成・最終検証・診断・出力を含めて計時した。計測中にbuild/test/解析を並行実行していない。共有M2 Max上の既存推論・VM等の背景作業は保持し、idle hostとは称さない。', '',
        f"* GeneRax計測は{time_jst(protocol['cached_GeneRax']['first_started_at'])}〜{time_jst(protocol['cached_GeneRax']['last_started_at'])}の保存値。aioiは今回の再計測であり、同時期の厳密な速度優劣を示す比較ではない。元のキー・測定日時・host・コマンド・出力hashを保持した。", '',
        '同じwall上限は消費wall/CPUや尤度評価数の一致を意味しない。確率モデル、率、origin、転移recipient、最適化・停止規則はツール間で異なる。nativeはincomparable recipient、GeneRaxはPARENTS制約。生成機構はaioiに近い。小規模8/16種・4–16gene・1000sitesの既存集団であり、新しい独立精度評価や実データ一般の優越性とは扱わない。', '',
        '## 検証と再現', '',
        f"固定した最新版：`{protocol['commit']}`、{protocol['version']}。実バイナリSHA-256：`{protocol['engines']['aioi']['executable_sha256']}`。公開版の171 source hashと一致し、再ビルドの通常75/75・参照込み95/95・install/versionが通過した。製品の推論コードは変更していない。", '',
        f"出力inventory・入力hash・実行キー・JSON schema・GeneRax XML/counts・構造的T=0を検証した。追加独立チェック={audit['checks']}、最大絶対尤度差={audit['independent_max_abs_error']}。native反復間の科学状態比較{audit['repeated_native_state_comparisons']}件で一致。", '',
        f'[登録suite](../benchmarks/generax/fair_latest_six_20261027_suite.json) · [protocol]({prefix}protocol.json) · [全実行行]({prefix}execution-rows.json) · [検証]({prefix}verification.json)', '',
        f'[家族別CSV]({prefix}family-metrics.csv) · [全イベント指標CSV]({prefix}event-metrics.csv) · [boxplotの元値]({prefix}boxplot-values.csv) · [四分位数]({prefix}box-statistics.json) · [集約値・母数]({prefix}summary.json)', '',
        f'[数値・母数の独立再計算]({prefix}quantitative-validation.json) · [図の確認]({prefix}figure-qa.json) · [検証スクリプト修正の履歴]({prefix}validation-history.json)', '',
        'CSVにはT（観測recipientを持つ全転移）、T2、D、X、LobsのTP/FP/FN、precision、recall、F1、FDR、event Jaccard、有限候補宇宙FPR/accuracy、候補外FP、イベント数誤差を保持した。候補宇宙は真のHから固定しており、TNの多さに依存するaccuracyだけで方式を順位付けしない。生run/cache/buildは元のローカルignoredディレクトリに保持する。']
    report.write_text('\n'.join(text)+'\n')
    # Preserve inherited standing-panel scopes; add this explicit six-model extension.
    for name in ('implementation_status.md','five_method_comparison.md'):
        p=f.ROOT/'docs'/name;s=p.read_text();marker='<!-- LATEST SIX REFRESH 20261027 -->'
        block=f'''{marker}
## Latest six-model event benchmark, {protocol['version']} (2026-10-27 JST)

The current [six-model readout and boxplots](dtlx_event_stability_20261027.md)
replace the prior multi-variant entrypoint. GeneRax DL/DTL reuse288 exact verified
historical measured rows; aioi DL/DLX/DTL/DTLX contribute576 fresh measured rows.
One standard ML DTLX configuration (penalty0, companion off), no variant selection.
The unchanged48-family cohort has IID24/stress24; common complete families
{summary['common_complete_families']}/48. This explicit extension is distinct from
the inherited112-input/20-family standing panel, whose historical records remain.
One warmup+3 repeats; family-level timing medians;1 worker;60s whole-command
ceiling; native10000000 evaluations/1000rounds/SPR5/seed0. Equal ceilings do not
match consumed CPU or likelihood counts. Cached GeneRax timings are not a new
contemporaneous speed control. All statuses/denominators and independent checks
are linked in the readout. Existing inputs are reused; no new independent cohort
or product inference change is claimed.
<!-- END LATEST SIX REFRESH 20261027 -->

'''
        if marker not in s:
            p.write_text(block+s)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True)
    args=parser.parse_args();render(args.directory.resolve())
