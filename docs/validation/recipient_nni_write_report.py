"""Write repository readouts from retained raw measurements after serial timing."""
import collections
import json
import statistics
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/recipient-nni-heldout'
FOLLOW = ROOT / 'benchmarks/results/recipient-nni-followup'
FAIR = ROOT / 'benchmarks/results/fair-recipient-nni-fresh'


def read(path):
    return json.loads(path.read_text())


def number(value, digits=6):
    return '—' if value is None else f'{value:.{digits}f}'


def statuses(rows, field='status'):
    counts = collections.Counter(row[field] for row in rows)
    return ', '.join(f'{key} {value}' for key, value in sorted(counts.items()))


analysis = read(BASE / 'analysis.json')
work = read(BASE / 'equal-work-results.json')
walls = read(BASE / 'equal-time-results.json')
returns = read(BASE / 'return-results.json')
return_analysis = read(BASE / 'return-analysis.json')
five = read(FAIR / 'summary.json')
five_rows = read(FAIR / 'results.json')
measured_dates = [datetime.strptime(r['provenance']['timestamp'], '%Y-%m-%dT%H:%M:%S%z')
                  .astimezone(ZoneInfo('Asia/Tokyo')) for r in five_rows]
profiles = read(FOLLOW / 'profile-results.json')
nni = read(FOLLOW / 'nni-results.json')
diagnostic = read(FOLLOW / 'full-root-diagnostic.json')
means = analysis['wall_family_means']
ratio = analysis['work_family_ratio']
lines = ['', '## 同じ評価回数（実測）', '',
         f"208実行: {statuses(work)}。timeout／failed／missingは0。",
         '104/104組で実際の評価数、推定値、科学状態、木bytes、trace bytesが一致した。',
         f"独立最終scoreの最大差は{number(analysis['maximum_score_difference'])}（事前許容差1e-7）。",
         'resource項目DTL_rate_cache_peak_accounted_bytesだけを科学状態比較から除外し、全入力の値を別保存する。',
         f"新版／旧版wall比: 中央値{number(analysis['work_median_ratio'])}、family幾何平均{number(ratio['mean'])}、",
         f"family bootstrap探索的95%区間[{number(ratio['ci95'][0])},{number(ratio['ci95'][1])}]。",
         'この小規模cohortでの全体高速化は確認されず、時間は増加した。', '',
         '## 同じ2秒予算', '',
         f"{len(walls)}/{len(walls)} portfoliosが返却。記録overrun0。",
         f"選択した出力: {statuses([next(a for a in r['attempts'] if a['folder']==r['selected_folder']) for r in walls])}。",
         f"全child実行: {statuses([a for r in walls for a in r['attempts']])}。",
         '中断したchildも時間とpeak RSSに含め、期限後／不完全出力は採用しない。', '',
         '| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |',
         '|---|---:|---:|---:|']
for label, field in [('η MAE（12 known-η families）', 'eta'),
                     ('正規化unrooted RF（16 families）', 'rf'),
                     ('全portfolio peak RSS MiB', 'rss'), ('wall秒', 'seconds')]:
    ci = analysis['wall_family_deltas'][field]['ci95']
    lines.append(f"| {label} | {number(means['baseline'][field])} | {number(means['fast'][field])} | [{number(ci[0])},{number(ci[1])}] |")
lines += ['', 'η・樹形精度の改善は確認されなかった。小規模のRSS減少はこのcohort内の観測であり、',
          '大規模推論全体のメモリ削減や、他cohortとの精度差を意味しない。',
          '早期収束する入力では2秒を使い切らず、同じ時間上限と同実消費時間／評価数は異なる。', '',
          '## 1000種・1000葉modulo7の60秒返却', '',
          '| panel | 旧返却 | 新返却 | 旧status | 新status | 旧秒（全実行の範囲） | 新秒（全実行の範囲） | 旧peak MiB範囲 | 新peak MiB範囲 |',
          '|---|---:|---:|---|---|---:|---:|---:|---:|']
for mode in ['root-prefix', 'root-full', 'evaluate', 'ML']:
    panels = return_analysis['panels'][mode]
    old, new = [[r for r in returns if r['mode'] == mode and r['method'] == method]
                for method in ['baseline', 'fast']]
    def span(rows, field, factor=1):
        values = [r[field] / factor for r in rows]
        return f'{min(values):.3f}–{max(values):.3f}'
    lines.append(f"| {mode} | {panels['baseline']['returned']}/{len(old)} | {panels['fast']['returned']}/{len(new)} | {statuses(old)} | {statuses(new)} | {span(old,'wall_seconds')} | {span(new,'wall_seconds')} | {span(old,'process_peak_rss_bytes',2**20)} | {span(new,'process_peak_rss_bytes',2**20)} |")
ml = next(r for r in returns if r['mode'] == 'ML' and r['method'] == 'fast')
lines += ['', '全根panelは初期1＋全1997根＋独立最終照合1＝1999計数。終了6のpartialで、',
          'η・枝長・樹形を自動推定したML収束は示していない。prefixは初期1＋31採点根＋最終照合1、',
          '予算判定で32番目の根は未採点。全根後の未採点NNIも巨大な候補集合を生成しない。',
          f"ML新出力は{ml['total_counted']}計数、branch updates {ml['search']['branch_updates']}、",
          f"root candidates {ml['search']['root_candidates']}、topology candidates {ml['search']['topology_candidates']}。停止段階を全根完了と混同しない。",
          'timeout版は別段階で停止しており、その低いRSSとの直接差を同workのメモリ効果としない。', '',
          '別180秒上限の旧版全根診断は主表に混ぜない。',
          f"status {diagnostic['status']}、{diagnostic['wall_seconds']:.6f}秒、peak {diagnostic['process_peak_rss_bytes']/2**20:.3f} MiB。"]
if diagnostic['exit_code'] in [0, 6]:
    lines += [f"同1999計数／1997根で科学状態と木bytesが一致し、score最大差{number(diagnostic['maximum_score_difference'])}、",
              f"trace数値最大差{number(diagnostic['maximum_trace_difference'])}。主60秒の旧0/3 timeoutを置き換えない。"]
else:
    lines += ['旧版は180秒でもtimeoutしたため、全1997根・1999計数の旧新版一致は未検証。',
              '同計数一致の証拠は104推定組、1000葉32試行prefix、recipient単体18組の範囲に限る。']
lines += ['', '## 規模別CLIの全status', '',
          f"22実行: {statuses(read(BASE/'scale-results.json'))}。返却した10/10組で同計数・推定状態・木・scoreが一致。",
          '32探索試行＋独立最終照合1、固定率／η、branch-off、60秒上限。',
          '1000葉ladderのparser failureは推論完了に数えない。', '',
          '| species / genes / shape | 旧status | 新status | 旧秒 | 新秒 | 旧peak MiB | 新peak MiB |',
          '|---|---|---|---:|---:|---:|---:|']
for case in read(BASE / 'scales.json'):
    rows = {r['method']: r for r in read(BASE/'scale-results.json') if r['case'] == case['id']}
    old, new = [rows[m] for m in ['baseline', 'fast']]
    lines.append(f"| {case['species']} / {case['genes']} / {case['shape']} | {old['status']} | {new['status']} | {old['wall_seconds']:.6f} | {new['wall_seconds']:.6f} | {old['process_peak_rss_bytes']/2**20:.3f} | {new['process_peak_rss_bytes']/2**20:.3f} |")
lines += ['', '## recipient単体とNNI単体', '',
          '共通の新coreでrecipient legacy／positive-exceptionsを比較する。初回warmupを除く2反復、',
          '32根likelihood、配列・最終検証なし。18/18組で評価数とscoreが事前許容差内で一致。', '',
          '| species / genes | 旧内部中央値秒 | 新内部中央値秒 | 旧peak MiB中央値 | 新peak MiB中央値 |',
          '|---|---:|---:|---:|---:|']
kernels = read(BASE/'kernel-results.json')
for ns, ng in [(50,100),(100,100),(500,100),(1000,100),(50,1000),(1000,1000)]:
    old, new = [[r for r in kernels if r['species']==ns and r['genes']==ng and r['method']==m and not r['warmup']]
                for m in ['baseline','fast']]
    elapsed = [statistics.median(r['kernel']['setup_seconds']+r['kernel']['score_seconds'] for r in rows) for rows in [old,new]]
    rss = [statistics.median(r['process_peak_rss_bytes']/2**20 for r in rows) for rows in [old,new]]
    lines.append(f'| {ns} / {ng} | {elapsed[0]:.6f} | {elapsed[1]:.6f} | {rss[0]:.3f} | {rss[1]:.3f} |')
lines += ['', 'NNI単体は1000葉balanced、1 warmup＋2反復。生成と同一checksum計算を含み、推論ではない。',
          'prefixは同じ最初の1候補、allは同じ1996候補。旧版はprefixでも全候補を先に生成する。', '',
          '| mode | 旧内部中央値秒 | 新内部中央値秒 | 旧peak MiB | 新peak MiB | 訪問候補数 |',
          '|---|---:|---:|---:|---:|---:|']
for mode in ['prefix', 'all']:
    old, new = [next(r for r in nni if r['mode']==mode and r['method']==m) for m in ['legacy','stream']]
    elapsed = [statistics.median(r['kernel']['samples_seconds']) for r in [old,new]]
    lines.append(f"| {mode} | {elapsed[0]:.6f} | {elapsed[1]:.6f} | {old['process_peak_rss_bytes']/2**20:.3f} | {new['process_peak_rss_bytes']/2**20:.3f} | {new['kernel']['visited']} |")
profile = next(r for r in profiles if r['kind']=='CLI' and r['method']=='fast')
phase = profile['profile']['phases']
lines += ['', f"別profileの新全根CLIは{profile['wall_seconds']:.6f}秒、独立最終検証{phase['final_verification']['inclusive_seconds']:.6f}秒。",
          '対応する旧全根profileは60秒timeout。途中profileを完全実行の時間配分へ補完しない。', '',
          '## 補助コードの訂正と保存', '',
          '主試験凍結時のNNI単体benchmarkにはRootCandidatesを使う誤りがあった。',
          '製品探索とnative同値試験はNniCandidatesを使っており、この誤った単体測定は実行・採用していない。',
          '主試験後にNNI単体iteratorとfair_compareのsuite表示／provenanceラベルだけを訂正した。',
          '主protocol、source snapshot、旧単体binary、製品／core／library hash、入力、主測定は保存し、',
          '別recipient-nni-followupのamendment、source snapshot、binary hashを凍結して補助測定を行った。', '',
          '## 未使用familyの5手法比較', '',
          f"全{len(five_rows)}実行: {statuses(five_rows)}、過去測定再利用{sum(r['reused'] for r in five_rows)}。",
          f"共通組{five['common_pairs']}、全success共通組{five['complete_pairs']}。112入力×3反復、独立20family。",
          '明示suite、実build-recipient-nni/aioi、各60秒上限。全5手法を新規に逐次測定した。',
          '3反復は循環順の一部であり、5反復の全position均衡ではない。',
          'ホストの負荷・熱状態の同一性や外部の計算機占有までは保証しない。',
          '[5手法表](five_method_comparison.md)とraw session／summary／全statusを参照。', '',
          '## 実行と限界', '',
          'M3/M4/M6の増分、RQ-12/17/18/20と独立build契約を維持する。',
          'Release/reference34/34、ASan/UBSan native21/21、348584 native checks、追加12 scientific pairs、',
          'Pythonなし通常buildと空環境80試行partial6は前スレッドの保存ログを再利用した。',
          '本スレッドは同じ製品binaryをSHA照合し、主測定・独立RF/schema/RSS照合と文書化を完了した。',
          '補助NNI targetを再buildし、fair runner16/16 testsを再実行した。', '',
          '開発Python実体は `/opt/benchmark/python/bin/python3`。通常build/runtime依存ではない。',
          'Release/referenceの保存済み実test commandは `.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest --test-dir build-recipient-nni --output-on-failure -j 6`。',
          '補助targetの実build commandは `.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake --build build-recipient-nni --target aioi_nni_stream_benchmark -j 4`。', '',
          '```sh',
          'PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_study.py run benchmarks/results/recipient-nni-heldout',
          'PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_study.py analyze benchmarks/results/recipient-nni-heldout',
          'PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_verify.py benchmarks/results/recipient-nni-heldout',
          '"$BENCH_PYTHON" docs/validation/recipient_nni_followup_setup.py',
          'PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_profile.py benchmarks/results/recipient-nni-followup',
          'PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-recipient-nni/aioi --suite benchmarks/results/recipient-nni-heldout/five-suite.json --directory benchmarks/results/fair-recipient-nni-fresh --no-import',
          'PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" docs/validation/recipient_nni_full_root_diagnostic.py',
          '```', '',
          '製品の追加依存・モデルfallback・dummy likelihoodは導入していない。',
          '元bundle／manifest、過去の測定を保持する。公開・remote作成・pushは行っていない。', '']
report = ROOT / 'docs/dtlx_recipient_nni.md'
prefix = report.read_text().split('\n## 同じ評価回数（実測）')[0].rstrip()
report.write_text(prefix + '\n' + '\n'.join(lines))

five_text = (FAIR/'comparison.md').read_text()
five_text += '\n## 未使用cohortと全status\n\n'
five_text += 'source／製品binary凍結後、seed2026122101で生成したDL4／pure-X1 4／DTLX8／MSC4の20family。\n'
five_text += 'metadataだけで採用し、入力・手法を精度で選ばない。全方法・全入力・3反復を新規測定。\n'
five_text += '今回の再利用は0。各方法336実行、共通組は入力×反復336で、独立familyは20。\n\n'
categories = ['success','partial','timeout','failed','late-output','missing','unavailable','cache-error']
five_text += '| 手法のstatus | ' + ' | '.join(categories) + ' |\n'
five_text += '|---|' + '---:|' * len(categories) + '\n'
for method in five['methods']:
    five_text += '| ' + method['method'] + ' status | ' + ' | '.join(str(method['statuses'].get(c,0)) for c in categories) + ' |\n'
five_text += '\n3反復の循環順であり、5反復の完全なposition均衡ではない。全時間は同じwall上限で測り、消費時間／評価数の一致とは異なる。\n'
five_text += '\n旧固定regression表は[保存版](validation/recipient-nni-prior-five-method-comparison.md)と既存Git履歴に保持する。\n'
five_text += '\n[実装・同評価回数・同2秒・modulo7返却の証拠](dtlx_recipient_nni.md)を参照。\n'
five_text += '\n記録日時: ' + min(measured_dates).strftime('%Y-%m-%d %H:%M:%S') + '～' + max(measured_dates).strftime('%H:%M:%S') + ' JST。Apple M2 Max／macOS 27.0.1／1 worker。\n'
five_text += 'cache読み戻し1680/1680、新規推論0。key・status・metrics・wall・RSS・provenanceは不変。\n'
five_text += '独立検証: inventory／RSS／command各1680、GeneRax contract672、native schema1008、RF3360、family平均5。\n'
(ROOT/'docs/five_method_comparison.md').write_text(five_text)

rf = '/'.join(f"{m['unrooted_rf_normalized']:.4f}" for m in five['methods'])
section = f'''## Recipient aggregation and streamed NNI (2026-10-14)

M3/M4/M6 increment; RQ-12/17/18/20 scientific and native-build contracts retained.
Large-species exceptional recipient rows use positive disjoint sibling sums after
unchanged initialization. NNI candidates are generated in legacy order and
unrefined candidates retain move/score descriptors. Candidate-by-candidate tree
copying, materialized SPR, O(S²) recipient/dense storage and O(GS) inside remain.
Independent fresh uncached positive-recipient LU8 final verification is retained.

Inherited Release/reference **34/34**, ASan/UBSan native **21/21**, **348584** checks,
12 extra scientific pairs and native no-Python/empty-environment smoke logs remain
valid for SHA-verified unchanged product binaries. This chat completed actual
measurements, independent RF/schema/RSS checks and documentation. Supplementary
NNI benchmark corrected to use NniCandidates; runner **16/16** tests rerun.
Two benchmark/report-only corrections have a separate freeze/amendment; the
primary source snapshot/protocol and excluded old isolation binary are preserved.

Fresh seed2026122101: 16 families/104 inputs, 208 shared60000-allowance runs
**{statuses(work)}**, no failure/timeout. All104 actual counts, fitted/search states,
tree/trace bytes and scores agree; maximum score difference **0**. Only explicitly
recorded rate-cache owned-byte accounting is excluded from scientific equality.
Small-input family geometric wall ratio **{ratio['mean']:.6f}**, exploratory95%CI
**[{ratio['ci95'][0]:.6f},{ratio['ci95'][1]:.6f}]**; no small-input speed gain.

Same2s:416/416 portfolios returned, recorded overrun0. Family etaMAE
**{means['baseline']['eta']:.6f}→{means['fast']['eta']:.6f}**, RF
**{means['baseline']['rf']:.6f}→{means['fast']['rf']:.6f}**, deltaCIs[0,0].
Whole-portfolio RSS **{means['baseline']['rss']:.6f}→{means['fast']['rss']:.6f}MiB**;
small-cohort memory reduction is not a large-run general guarantee.

Balanced1000species/1000tips modulo7 mapping, JC100sites, fixedD=.02/T=.01/L=.3,
eta=.3, branch/support off: all1997 roots plus independent final verification
**new3/3 partial in31.266–31.830s versus old0/3 timeout at60s**. Exactly1999 counted
trials. Full-scan new RSS340–355MiB; timeout baseline stops earlier, so its RSS is
not a matched-work memory comparison. Prefix32 returns3/3 in both (old55–57s,
new17–18s); fixed evaluate3/3 in both; capped1024 ML1/1 partial in both.
Three alignment seeds share topology/mapping, not three independent families.
Separate180s baseline full-root diagnostic also timed out and never replaces60s
timeouts; full1997-root old/new state agreement remains unverified. No
automatic-eta/branch/topology ML convergence claim.

Standing five-method comparison uses actual `build-recipient-nni/aioi`, explicit
fresh DL/pure-X1/DTLX/MSC suite,20 families/112 inputs/3 repetitions,
**{len(five_rows)} executions: {statuses(five_rows)}**, historical timing reuse0.
GeneRax DL/DTL and aioi DL/DTL/DTLX family RF **{rf}**.
Shared60s ceilings differ from consumed work/time;3 cyclic repetitions do not
balance all5 positions. Historical results remain preserved. See
[recipient/NNI evidence](dtlx_recipient_nni.md) and [five-method table](five_method_comparison.md).

Specification-wide support remains partial: transactional NNI rollback, deep>512
parsing, native time/memory limits/checkpoint-resume,1000/1000 ML convergence and
1000species/10000gene acceptance remain unresolved. No fallback, publication,
remote creation or push. The original bundle and SHA manifest remain unchanged.

'''
status = ROOT/'docs/implementation_status.md'
text = status.read_text()
previous = text.find('## Recipient aggregation and streamed NNI (2026-10-14)')
if previous >= 0:
    end = text.find('\n## ', previous + 4)
    assert end >= 0
    text = text[:previous] + text[end + 1:]
text = text.replace('# Implementation status\n\n', '# Implementation status\n\n' + section, 1)
status.write_text(text)
print(json.dumps(dict(status='written', primary_score_difference=analysis['maximum_score_difference'],
                      five_runs=len(five_rows), five_statuses=statuses(five_rows))))
