"""Save compact audited receipts without duplicating every raw output inventory."""
from collections import Counter
import math
from pathlib import Path
import statistics
from study import ROOT,HERE,OUT,f

audit=f.read(OUT/'audit/summary.json');assert audit['passed']
registration=f.read(OUT/'registration.json')
screen=f.read(OUT/'screen/summary.json')
confirmations={v:f.read(OUT/('confirmation-'+v)/'summary.json') for v in ['capacity','rate']}
standing=f.read(OUT/'standing/panel/summary.json');five_audit=f.read(OUT/'standing/audit.json')
scale=f.read(OUT/'scale/summary.json')

def medians(panel,cell,method,variant):
    rows=[r for r in f.read(OUT/panel/'attempts.json') if r['cell']==cell and r['method']==method and r['variant']==variant and not r['warmup']]
    done=[r for r in rows if r['status']=='success']
    return dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),
                wall_seconds=statistics.median(r['measurement']['wall_seconds'] for r in done) if done else None,
                peak_rss_mib=statistics.median(r['measurement']['process_peak_rss_bytes']/2**20 for r in done) if done else None)

typical={v:{m:{x:medians('confirmation-'+v,'scale:s50-g100',m,x) for x in ['baseline',v]} for m in ['DTL','DTLX']} for v in confirmations}
profiles=[]
for r in f.read(OUT/'profile/attempts.json'):
    folder=Path(r['measurement']['folder']);p=f.read(folder/'timing.json')
    profiles.append(dict(method=r['method'],variant=r['variant'],profile=p))

receipt_paths=['initial-source.json','original-bundle.json','registration.json','before-timing-amendment.json',
               'capacity-confirmation-registration.json','rate-confirmation-registration.json',
               'runner-startup-errors/summary.json','correctness/commands.json','scale/protocol.json',
               'screen/protocol.json','screen/attempts.json','confirmation-capacity/protocol.json',
               'confirmation-capacity/attempts.json','confirmation-rate/protocol.json','confirmation-rate/attempts.json',
               'profile/attempts.json','audit/summary.json','standing/audit.json','standing/panel/protocol.json',
               'standing/panel/results.json']
receipts={str(OUT/p):f.sha(OUT/p) for p in receipt_paths if (OUT/p).exists()}
result=dict(scope='Known DNA JC whole-inference performance controls; no new biological accuracy claim',
            suite=f.read(HERE/'whole_suite.json'),
            source_manifest=f.sha(OUT/'initial-source.json'),engine=f.read(OUT/'builds/baseline/engine.json'),
            host=registration['host'],screen=screen,confirmations=confirmations,typical=typical,
            dp_work_counts=[dict(method=p['method'],variant=p['variant'],dtl_joins=p['profile'].get('counters',{}).get('dtl_joins')) for p in profiles],
            scale=dict(planned=scale['planned'],statuses=scale['statuses'],rows=[dict(cell=r['cell'],method=r['method'],variant=r['variant'],
                status=r['status'],wall_seconds=r['measurement']['wall_seconds'],peak_rss_mib=r['measurement']['process_peak_rss_bytes']/2**20) for r in scale['rows']]),
            standing=dict(methods=standing['methods'],datasets=standing['datasets'],families=standing['families'],
                          statuses=five_audit.get('statuses'),reused=five_audit.get('reused'),audit_sha256=f.sha(OUT/'standing/audit.json')),
            raw_audit=audit,receipts=receipts,
            decision='No prototype adopted; unchanged product cache defaults and model/search/stopping rules')
dest=ROOT/'docs/validation/dp-reuse-cache-20261027';dest.mkdir(parents=True,exist_ok=True)
f.dump(dest/'summary.json',result)
f.dump(dest/'profiles.json',profiles)
if (OUT/'runner-startup-errors/summary.json').exists():
    f.dump(dest/'startup-repair.json',f.read(OUT/'runner-startup-errors/summary.json'))

capacity=confirmations['capacity']['variants']['capacity']
rate=confirmations['rate']['variants']['rate']
lines=['# 調停DPの再計算・キャッシュと推論全体（2026-10-27）','',
       f"容量拡大で全体時間の短縮を再現した。7入力の等重み幾何平均でDTLは{100*(1-capacity['DTL']['wall_geomean_ratio']):.2f}%、DTLXは{100*(1-capacity['DTLX']['wall_geomean_ratio']):.2f}%短縮。",
       '一方、peak RAMは最大約2倍で、元のRAM採用基準を満たさない。既定容量は変更せず、明示設定として結果を示す。',
       f"率スコア保持数の拡大は独立確認でDTL{100*(1-rate['DTL']['wall_geomean_ratio']):.2f}%、DTLX{100*(1-rate['DTLX']['wall_geomean_ratio']):.2f}%短縮に留まり、初回の大きい改善幅は再現しなかった。",
       '根・η内の重複評価削減も初回の全体時間基準を満たさず、コード試作は製品へ採用していない。','',
       '既存の未commit作業を含むソースを固定し、同じ入力・探索条件でDTL/DTLXを比較した。',
       '製品への採用判定は推論全体の時間・RAM・出力一致を使う。固定DPの倍率から全体時間を推定していない。','',
       '全比較はDNA JC、complete observation（quality fileは渡さない）、ML、all roots、SPR5/K24、seed0、CPU1。',
       '7入力は既知の小規模6入力と50種・100配列の1入力であり、独立した生物学的精度cohortではない。','',
       '## 初回比較','',
       '| 候補 | DTL wall比 | DTLX wall比 | 最大cell peak-RSS比 |',
       '|---|---:|---:|---:|']
labels={'eta':'根・η内の同一スコア再利用','rate':'率スコア512→4096件','capacity':'root/inside128/64→512/256 MiB','combined':'全候補の組合せ'}
for v,methods in screen['variants'].items():
    lines.append(f"| {labels[v]} | {methods['DTL'].get('wall_geomean_ratio',float('nan')):.4f} | {methods['DTLX'].get('wall_geomean_ratio',float('nan')):.4f} | {max(q.get('max_cell_rss_ratio',0) for q in methods.values()):.3f} |")
lines+=['',f"全{screen['planned']}枠の状態は`{screen['statuses']}`。失敗・partial・timeout・missingは0。",
        '比は新/基準。7入力を等重みとし、各入力の対応時間比のlog平均から算出する。',
        '初回は各cell/model/configにwarmup1回と計時3回。短い実行の揺れも除外しない。','',
        '## 独立した確認試験','',
        '率スコア案と容量拡大を別々に新規実行した。初回baseline中央値が0.25秒未満のcell/modelは35対、それ以外は7対。',
        '各組に新規warmup1対を置き、全7入力・両モデルを維持する。速度や精度による入力除外、outlier除去はない。','',
        '| 候補 / モデル | 計時対 | 完走 / 同一出力 | wall比 | 最大cell wall比 | 最大cell RSS比 | 元の採用基準 |',
        '|---|---:|---:|---:|---:|---:|---|']
for v,s in confirmations.items():
    for m,q in s['variants'][v].items():
        lines.append(f"| {labels[v]} / {m} | {q['pairs']} | {q['complete']} / {q['exact']} | {q.get('wall_geomean_ratio',float('nan')):.4f} | {q.get('max_cell_wall_ratio',float('nan')):.4f} | {q.get('max_cell_rss_ratio',float('nan')):.3f} | {'pass' if q['passes'] else 'fail'} |")
lines+=['','元の基準はモデルごとの3%以上短縮、各cellの時間悪化5%以内、peak RSS増加15%以内、全対完走・科学出力一致。',
        '初回の基準未達と確認結果を別に保持する。率スコア案には既存のincumbent除外・ordered mapped topology・exact rate/η bits規則を残した。',
        '容量指定はバイト数とentry上限の両方を増やす。これらの予算はprocess RSSの上限ではない。','',
        '## 典型50種・100配列','',
        '| 候補 / モデル | 基準秒 | 候補秒 | 基準 / 候補 peak MiB |',
        '|---|---:|---:|---:|']
for v,methods in typical.items():
    for m,values in methods.items():
        a,b=values['baseline'],values[v]
        lines.append(f"| {labels[v]} / {m} | {a['wall_seconds']:.3f} | {b['wall_seconds']:.3f} | {a['peak_rss_mib']:.2f} / {b['peak_rss_mib']:.2f} |")
lines+=['','時間とRSSはそれぞれの中央値。上の対応比は、これらの中央値の商とは別の統計量である。','',
        '## 再計算の削減を示す別診断','',
        '50/100で計時を有効にした別実行のdtl_joins counterを示す。通常実行との時間比には使わない。','',
        '| モデル | 基準のjoin数 | 根・ηの再利用案 | 容量拡大 |','|---|---:|---:|---:|']
for m in ['DTL','DTLX']:
    values={p['variant']:p['profile'].get('counters',{}).get('dtl_joins') for p in profiles if p['method']==m}
    lines.append(f"| {m} | {values.get('baseline')} | {values.get('eta')} | {values.get('capacity')} |")
lines+=['','容量拡大は実際のjoin数を減らした。根・ηの重複試行は、この50/100診断ではjoin数が変わらなかった。',
        'これは、削減した重複呼出しが既にnumeric cacheで処理されていたことと整合する。評価budgetの課金は全候補で維持した。','',
        '## 大規模の打切り試験','',
        '| 入力 / モデル / 容量 | 状態 | 観測wall秒 | 打切りまでのpeak MiB |','|---|---|---:|---:|']
for r in result['scale']['rows']:
    lines.append(f"| {r['cell']} / {r['method']} / {r['variant']} | {r['status']} | {r['wall_seconds']:.3f} | {r['peak_rss_mib']:.2f} |")
lines+=['',f"全{scale['planned']}枠: `{scale['statuses']}`。同じbaseline binaryを使い、全コマンド60秒、各1反復。",
        '時間切れは打切りであり、完了時間や完了までのpeak RSSを示さない。進捗の到達段階・仕事量も同一とは限らない。',
        '200/500のDTLXでは60秒内の進捗はη=0 boundaryの初期探索であり、正のηの固定DPを速くしてもこのprefixの完走は保証できない。','',
        '## 共通5手法の更新','',
        '| 方法 | 状態 | family平均wall秒 | family平均peak MiB | RF |','|---|---|---:|---:|---:|']
for r in standing['methods']:
    lines.append(f"| {r['method']} | {r['statuses']} / {r['runs']} | {r['wall_seconds']:.4f} | {r['process_peak_rss_bytes']/2**20:.2f} | {r['unrooted_rf_normalized']:.6f} |")
lines+=['','既存112入力・20family・全5手法の560枠をactual baseline binaryで新規実行し、旧timingの再利用は0。',
        '回帰suiteは60秒wall・500000評価。上の性能比較は120秒wall・10^9評価であり、同じ消費時間・評価数・停止規則を意味しない。',
        '異なるsuiteや以前のbinaryとの時間比を最適化効果に使わない。','',
        '## 正しさ・再現と制限','',
        '- baselineのordinary Release CMake buildとnative CTest71/71。各コード候補で関連7 native test、η候補2本で40境界caseとdeadlineを通過。',
        '- 全科学JSON、最終樹、search trace、評価数、停止理由を照合。argv/build commit、wall/RSS、列挙済みcache/solve counterだけを除外し、別途保存した。',
        '- 全出力inventory、入力hash、frozen source、original bundleを監査。MLの最終調停は通常の独立dense検証を通る。',
        '- 確認runnerは同名run.py衝突で推論開始前に2回停止した。明示file importへ修正し、failed runnerと修正を保存。推論の失敗や計時反復へ混ぜない。',
        '- prototypeを製品へ採用していないため、prototypeの新規reference/sanitizer全suiteは実行していない。製品のモデル・探索・停止規則・既定容量は変更していない。',
        '- Apple M2 Max/macOS27.0.1/AppleClang21、CPU1。共通lockで直列化したが、別の長時間CPU1解析が同じhostで継続しており、静穏な専用hostの測定ではない。',
        '- 既知の短いDNA JC入力に限る。AA、長い配列、独立した生物学的精度、大規模MLの完遂への一般化は未検証。','',
        '[再現手順](../benchmarks/dp_reuse_cache_20261027/README.md) · [集計とraw receipt hash](validation/dp-reuse-cache-20261027/summary.json) · [計時ONの別診断](validation/dp-reuse-cache-20261027/profiles.json)。',
        '全rawと失敗履歴は`benchmarks/results/dp-reuse-cache-20261027/`に保持する。']
(ROOT/'docs/dp_reuse_cache_20261027.md').write_text('\n'.join(lines)+'\n')
for filename,title in [('docs/implementation_status.md','M6: DP再計算・cacheのwhole-inference検証'),('docs/five_method_comparison.md','DP再計算・cache検証の共通5手法更新')]:
    block='<!-- BEGIN DP REUSE CACHE 20261027 -->\n## '+title+'（2026-10-27）\n\n'
    block+='既存ソースを固定し、DTL/DTLXの全体時間を比較。初回280/280成功・出力一致。独立確認と大規模8枠の打切りを全て保持。\n'
    block+='製品へのprototype採用はなく、既定設定は維持。native71/71、全inventory/科学出力監査と既存112入力・20family・全5手法の新規比較を実行。\n\n'
    block+='| 方法 | 状態 | family平均wall秒 |\n|---|---|---:|\n'
    for r in standing['methods']:block+=f"| {r['method']} | {r['statuses']} / {r['runs']} | {r['wall_seconds']:.4f} |\n"
    block+='\n[候補別・独立確認・全状態・限界](dp_reuse_cache_20261027.md) · [機械可読の監査](validation/dp-reuse-cache-20261027/summary.json)。\n'
    block+='<!-- END DP REUSE CACHE 20261027 -->\n\n'
    path=ROOT/filename;text=path.read_text();assert '<!-- BEGIN DP REUSE CACHE 20261027 -->' not in text
    path.write_text(block+text)
print('Wrote audited report and owned documentation blocks',flush=True)
