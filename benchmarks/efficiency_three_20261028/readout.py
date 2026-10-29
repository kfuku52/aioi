"""Render only independently audited evidence; retain all denominators."""
import collections
import hashlib
import json
import math
import statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
def read(p):return json.loads(Path(p).read_text())
def med(a):return statistics.median(a)
audit=read(BASE/'audit.json');assert audit['passed']
panels={p.parent.name:dict(rows=read(p),pairs=read(p.with_name('pairs.json'))) for p in sorted(BASE.glob('timing-*/attempts.json'))}
names={'baseline':'基準','stream':'部分木保持','means':'選択的平均','adaptive':'自動再配分'}
all_names={**names,'gc':'件数判定修正','product':'実worktree修正版'}
aggregate={}
for name,panel in panels.items():
    values=[]
    for cell in sorted({r['cell'] for r in panel['rows']}):
        for method in sorted({r['method'] for r in panel['rows']}):
            for variant in all_names:
                rows=[r for r in panel['rows'] if r['cell']==cell and r['method']==method and r['variant']==variant and not r['warmup']]
                if not rows:continue
                pairs=[p for p in panel['pairs'] if p['cell']==cell and p['method']==method and p['variant']==variant and not p['warmup'] and p.get('exact')]
                entry=dict(cell=cell,method=method,variant=variant,planned=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),wall_seconds=med(r['measurement']['wall_seconds'] for r in rows),peak_MiB=med(r['measurement']['process_peak_rss_bytes'] for r in rows)/1048576,
                    peak_MiB_range=[min(r['measurement']['process_peak_rss_bytes'] for r in rows)/1048576,max(r['measurement']['process_peak_rss_bytes'] for r in rows)/1048576],
                    blocks=sorted({r['memory']['site_block_patterns'] for r in rows if r.get('memory')}))
                if pairs:entry.update(wall_ratio=statistics.geometric_mean(p['wall_ratio'] for p in pairs),peak_ratio=med(p['rss_ratio'] for p in pairs),exact_pairs=len(pairs),complete_pairs=sum(p['complete'] for p in pairs))
                values.append(entry)
    aggregate[name]=values
def compact_five(v):
    p=BASE/'five'/v/'audit.json';d=read(p);provenance=d.pop('measurement_provenance')
    timestamps=sorted(x['provenance']['timestamp'] for x in provenance if x['reused'])
    d['raw_audit']=dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    d['reused_measurement_timestamps']=dict(first=timestamps[0],last=timestamps[-1],count=len(timestamps)) if timestamps else dict(count=0)
    return d
gc_regressions=[]
for panel in ['timing-complete-gc-v1','timing-legacy-aa-gc-confirm','timing-prefix-gc-confirm','timing-large-sequence-gc-confirm']:
    for x in aggregate[panel]:
        if x['variant']=='gc':gc_regressions.append(dict(panel=panel,**x))
assert all(x['wall_ratio']<=1.05 and x['peak_ratio']<=1.15 for x in gc_regressions),'Retain a failing candidate as experimental, inspect gates before adoption'
assert all(x['wall_ratio']<=.97 and x['peak_ratio']<=1.15 for x in aggregate['timing-dna50-gc-confirm'] if x['variant']=='gc')
adoption=dict(stream='Not enabled: split random AA8/256 gains about16%, but larger-prefix peak RAM exceeds the1.15 regression gate; no larger completed ML evidence.',means='Not enabled: no consistent >=3% complete-inference gain.',adaptive='Not enabled: DNA complete inference regresses about20% with about40% more RAM.',prototype_format='The original three prototypes emit exactly two unregistered memory diagnostics and fail the production schema. This is retained as an additional adoption blocker; their diagnostic envelope and strict common-contract projection are checked separately. No product schema is weakened.',gc='Adopted: expanded-policy predicate includes entry limits as well as bytes. Independent DNA whole-inference confirmation, all registered regressions and exact science pass. Numeric quotas, models, search and stopping rules are unchanged.',gc_regressions=gc_regressions)
summary=dict(audit=audit,aggregates=aggregate,probes=read(BASE/'probe-v3/summary.json'),adaptive_checks=read(BASE/'adaptive-checks-v2/stdout.json'),five={v:read(BASE/'five'/v/'summary.json') for v in all_names},five_audit={v:compact_five(v) for v in all_names},adoption=adoption,remote_compaction=read(BASE/'shiro-compacted/evidence.json'))
out=ROOT/'docs/validation/efficiency-three-20261028';out.mkdir(parents=True,exist_ok=True)
(out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.iterdir() if p.is_file() and p.suffix in ['.py','.cpp','.json','.md','.gz']}
for name in ['src/reconciliation/undated.cpp','tests/unit/inside_reuse_tests.cpp','tests/unit/candidate_dp_tests.cpp','tests/unit/dtlx_cache_failure_tests.cpp','tests/unit/memory_budget_tests.cpp']:
    sources[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
for name in ['benchmarks/generax/fair_compare.py','benchmarks/generax/conditions_verify.py','benchmarks/dtlx_speed_validation_20261027/verify_five.py']:
    sources[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
(out/'source.json').write_text(json.dumps(sources,indent=2)+'\n')
lines=['# 追加効率化3案の検証（2026-10-28）','',
'基準は公開済み`57670f94`（0.1.26-dev）。3案を個別の通常CMake buildで比較した。',
'各試作は共通の補助構造を含み、compile flagで1案を有効にする。比較対象はその試作実行物全体であり、単一の内部機構だけの寄与率とは区別する。別途採用する件数判定修正は、この共通構造を含まない基準sourceから作成した。',
'ローカル測定はApple M2 Max/macOS、CPU1、共通lockによる直列実行。共有hostであり専用無負荷hostではない。',
'Shirokaneの環境確認と追加試験は別の来歴で記録する。旧Intel3領域には依存せず、展開・buildはnode scratch、永続領域は少数の圧縮archiveとlogに制限する。','',
'## 完全推論','',
'LG+G4+I、ML、all roots、SPR5/K24、100rounds/500000評価、seed0、180秒wall上限。各1warmup＋3計時反復。',
'階層的な合成AA8×256は81patternsへ圧縮され、全patternがRAM内に収まる。従前のrandom AA8×256は256patternsで、48MiB指定時の分割を検査する。',
'階層合成は20状態・枝ごとの変化確率0.02で生成した。LG過程の厳密simulationや生物学的な精度検証としては扱わない。',
'後者は、前者が分割を通らないことを確認後、候補の新しい計時前に入力hashと同一条件を追加登録した。元の条件は除外していない。','',
'| 入力 / モデル | 基準 秒 / MiB | 部分木保持 秒（新/旧） | 選択的平均 秒（新/旧） | 自動再配分 秒（新/旧） |','|---|---:|---:|---:|---:|']
for panel_name in ['timing-complete-v2','timing-legacy-aa-v1']:
    values=aggregate[panel_name]
    for method in ['DTL','DTLX']:
        row={v:next(x for x in values if x['method']==method and x['variant']==v) for v in names}
        label=('階層AA8/256' if panel_name=='timing-complete-v2' else 'random AA8/256')+' / '+method
        cells=[f"{row['baseline']['wall_seconds']:.3f} / {row['baseline']['peak_MiB']:.2f}"]
        for v in ['stream','means','adaptive']:cells.append(f"{row[v]['wall_seconds']:.3f} ({row[v]['wall_ratio']:.4f})")
        lines.append('| '+label+' | '+' | '.join(cells)+' |')
lines+=['','比は対応wall比の幾何平均、秒とRAMはそれぞれの中央値。warmupは性能集計から除外し、出力照合には残す。','',
'## 根探索・率推定のDNA対照','',
'既存50種/100配列/100sites、JC、128MiB、ML、all roots/SPR5/K24、100rounds/10^9評価、120秒wall。各1warmup＋3計時反復。',
'小さいDTLのscanと固定根prefixだけでは自動再配分が発動しないため、寸法とphase coverageで追加登録した。精度や候補の測定速度による入力選択ではない。AAの集計へ混ぜない。','',
'| モデル | 基準 秒 / MiB | 部分木保持 秒（新/旧） | 選択的平均 秒（新/旧） | 自動再配分 秒（新/旧） |','|---|---:|---:|---:|---:|']
values=aggregate['timing-dna50-v1']
for method in ['DTL','DTLX']:
    row={v:next(x for x in values if x['method']==method and x['variant']==v) for v in names}
    fields=[f"{row['baseline']['wall_seconds']:.3f} / {row['baseline']['peak_MiB']:.2f}"]
    for v in ['stream','means','adaptive']:
        x=row[v];fields.append(f"{x['wall_seconds']:.3f} ({x.get('wall_ratio',float('nan')):.4f}); {x['statuses']}")
    lines.append('| '+method+' | '+' | '.join(fields)+' |')
lines+=['',
'## 大きい入力の完全ML試行','',
'64/128/256配列×1000sitesと64配列×5000sites、64種、同じML/探索設定。各1回、120秒wall上限の記述的試験。',
'timeoutは打切りであり、完了時間比・科学出力一致・最終RAMを示さない。','',
'| 入力 / モデル | 基準 | 部分木保持 | 選択的平均 | 自動再配分 |','|---|---|---|---|---|']
values=aggregate['timing-scale-v2']
for cell in sorted({x['cell'] for x in values}):
    for method in ['DTL','DTLX']:
        fields=[]
        for variant in names:
            x=next(x for x in values if x['cell']==cell and x['method']==method and x['variant']==variant)
            fields.append(f"{x['statuses']} / {x['wall_seconds']:.2f}s")
        lines.append('| '+cell+' / '+method+' | '+' | '.join(fields)+' |')
lines+=['','## 固定評価数のprefix','',
'固定率D=.1/T=.04/L=.2、DTLX eta=.3、固定根、1round/40評価、CPU1、各3対応反復、180秒wall上限。',
'全体推論の完了時間とは区別する。入力は64種、合成階層AA。比はモデル内の対応比を入力・モデル等重みで集計した。','',
'| 配列×sites | 部分木保持 wall比 / peak比 | 選択的平均 wall比 / peak比 | 自動再配分 wall比 / peak比 |','|---|---:|---:|---:|']
values=aggregate['timing-prefix-v2']
for cell in sorted({x['cell'] for x in values}):
    fields=[]
    for variant in ['stream','means','adaptive']:
        chosen=[x for x in values if x['cell']==cell and x['variant']==variant]
        fields.append(f"{statistics.geometric_mean(x['wall_ratio'] for x in chosen):.4f} / {max(x['peak_ratio'] for x in chosen):.4f}")
    lines.append('| '+cell+' | '+' | '.join(fields)+' |')
lines+=['','## 2000配列×5000AAの配列評価','',
'64種、LG+G4+I、reconciliation none、fixed evaluate、2GiB、各2反復、180秒wall上限。DTL/DTLXの完全MLではない。','',
'| 設定 | wall中央値秒 | peak中央値MiB（範囲） |','|---|---:|---:|']
for x in aggregate['timing-large-sequence-v2']:lines.append(f"| {names[x['variant']]} | {x['wall_seconds']:.3f} | {x['peak_MiB']:.2f} ({x['peak_MiB_range'][0]:.2f}–{x['peak_MiB_range'][1]:.2f}) |")
lines+=['','この共有hostのRSSは反復間の変動が大きい。たとえば基準は910–1415MiBであり、2反復の中央値をcache機構単独によるRAM削減効果と解釈しない。']
lines+=['','## 検出した件数上限の判定不備と修正','',
'自動RAM計画はbyte上限とは独立にinside cacheの件数を増やす。旧処理は64MiB超だけを拡張予算と扱い、件数だけが4096超になった場合もplan更新と弱参照metadata掃除を小容量扱いしていた。',
'共通判定を`bytes > default.bytes || entries > default.entries`へ修正した。数値cacheの割当・モデル・探索順・停止規則は同じ。3案の共通実験scaffoldingを含まない基準sourceから作った独立候補である。',
'初回探索後、同じ登録DNA条件で新しい1warmup＋3対応反復を行った。以下は独立確認epochだけの集計。','',
'| モデル | 基準 秒 / MiB | 修正 秒 / MiB | 対応wall比 | 完了・科学出力一致 |','|---|---:|---:|---:|---:|']
for method in ['DTL','DTLX']:
    a=next(x for x in aggregate['timing-dna50-gc-confirm'] if x['method']==method and x['variant']=='baseline')
    b=next(x for x in aggregate['timing-dna50-gc-confirm'] if x['method']==method and x['variant']=='gc')
    lines.append(f"| {method} | {a['wall_seconds']:.3f} / {a['peak_MiB']:.2f} | {b['wall_seconds']:.3f} / {b['peak_MiB']:.2f} | {b['wall_ratio']:.4f} | {b['complete_pairs']}/{b['planned']} |")
lines+=['','計時ONの別診断では、同じ呼出回数の`dtl_inside_prepare`排他時間がDTL9.568→0.308秒、DTLX13.252→0.538秒。これらの診断時間は通常計時の比へ混ぜない。','',
'| 回帰入力 / モデル | 修正wall比 | peak比 | 完了対応数 / 一致対応数 |','|---|---:|---:|---:|']
for x in gc_regressions:
    lines.append(f"| {x['panel']} / {x['cell']} / {x['method']} | {x['wall_ratio']:.4f} | {x['peak_ratio']:.4f} | {x['complete_pairs']} / {x['exact_pairs']} |")
lines+=['','修正候補と実worktreeの調停coreはbyte一致。entryだけを増やす8MiB/16384件と64MiB/4097件でもdense oracle、通常予算とのbit一致、eta探索、例外後rollback、入れ子予算復元を検査する。candidate frontierと公開Treeの一致、およびentry-only拡張での初回NNI編集の各allocationを失敗させた同じbackendのbit一致復旧も含む。',
'実worktreeのRelease79 native、installとPATH内にcompiler/Pythonを置かない`--version`を検査。同一coreの独立候補はreference20・ASan/UBSan79を通過し、実worktreeで変更した4つの回帰試験をその固定sanitizer libraryに対して新しくcompile・実行した。成功済みの無関係なsanitizer試験は繰り返さない。',
'この修正は採用する。元の3案は既定で有効化しない。部分木保持はrandom AA8/256で約16%短縮する一方、大きいprefixのRAMが1.15倍の採用上限を超える。選択的平均には一貫した3%以上の完全推論短縮がなく、自動再配分はDNA完全推論で約20%遅く、RAMも約40%増えた。',
'DNAの倍率を2000配列へ外挿しない。元の3案をGC修正へ重ねた場合の追加性能効果は、この個別比較の範囲外である。','',
'## 修正後の64配列AA完全ML追加試行','',
'既存64種/64配列/1000AA入力を、元のMac条件（192MiB、100rounds/500000評価、120秒wall）で基準・修正それぞれ新しく1回実行した。修正発見後、追加測定前に入力・全2モデル・条件を登録した記述的試験。','',
'| モデル | 基準 状態 / wall秒 | 修正 状態 / wall秒 |','|---|---|---|']
for method in ['DTL','DTLX']:
    chosen={v:next(x for x in aggregate['timing-scale-aa-g64-n1000-gc-large'] if x['method']==method and x['variant']==v) for v in ['baseline','gc']}
    lines.append('| '+method+' | '+' | '.join(f"{chosen[v]['statuses']} / {chosen[v]['wall_seconds']:.3f}" for v in ['baseline','gc'])+' |')
lines+=['','基準が打切りの場合に完了時間の倍率を作らない。新たに完了した行はその実行のdense調停検算を含めて監査するが、基準の返らない最終出力との一致を主張しない。他の128/256配列や64×5000AA、2000配列の完全MLは元の未完了・未測定範囲のまま。','',
'## Shirokaneでの追加試行とファイル数','',
'GNU13.2.0/Linux/Xeon、CPU1、64種/64配列/1000AA、LG+G4+I、ML/all roots/SPR5/K24、100rounds/10^9評価、各1回、600秒wall上限。Macの120秒/500000評価条件と別cohortとして扱う。',
'192MiB条件でRAM監視exit5が発生したため、入力・モデル・探索条件を維持して256MiBへの変更を事前に追加登録した。失敗とtimeoutを除外しない。','',
'| RAM / モデル | 基準 | 部分木保持 | 選択的平均 | 自動再配分 |','|---|---|---|---|---|']
for name,m in audit['shirokane']['models'].items():
    fields=[f"{x['status']} ({x['wall_seconds']:.2f}s, exit {x['exit_code']})" for x in m['rows']]
    lines.append('| '+name+' | '+' | '.join(fields)+' |')
lines+=['','16枠中6枠が明示的RAM監視失敗、10枠がtimeout。256MiBは8/8が600秒打切りで、完全推論の時間比・最終出力一致は判定できない。192MiBの監視値とwait4由来のpeak値は同じ計測ではないため、返ったpeak値だけで監視失敗を否定しない。',
'GNU nativeは4候補それぞれ75/75。最初の基準buildは69/70で、test内の条件付き`initializer_list`の寿命不備を発見した。所有する`std::array`に直し、縮約再現はabort134→正常0、全候補で再検査した。',
'Linuxの小さいASan診断はschedulerの仮想RAM制限でshadow予約に失敗した。Linux sanitizer成功とは扱わず、成功したASan/UBSanはmacOSのもの。',
'展開・build・実行はnode `TMPDIR`だけで行い終了時に削除した。結果をローカル回収し全checksumを照合した後、この試験の永続領域は`evidence.tar.gz`と`evidence.json`の2ファイル、archive14,579,392bytesへ整理した。別のjob・領域には触れていない。','']
lines+=['','## 正しさと性能解釈','',
'3案すべてのRelease native79/79、各候補の独立reference20/20、組合せ版のDebug-O1 ASan/UBSan79/79を検査した。macOS LSanは無効。',
'適応予算31検査、曖昧文字・重み・末尾block・NNI・枝長/model変更・workspace解放、固定profile/微分のbit照合、保持cacheを有効にした確保失敗復旧も含む。',
'固定仕事のv1/v2診断は保持する。短い調停仕事は起動時間に埋もれたため、v3はv1基準だけを使い0.4秒目標・最大1000passへ校正した。同じpass数を全候補へ適用する。',
'キャッシュ方針はモデル・探索順・停止規則・評価予算を変更しない。推論JSON・樹・traceの科学項目を独立照合し、RAM計画・cache統計・実行時間は別に保存する。',
'最終監査v1は、3試作が追加した`stream_partial_cache_bytes`と`adaptive_cache_reclaimed`が既存memory schemaに未登録であることを検出して停止した。このraw schema不適合を削除・成功扱いにはしない。v2監査では、未知項目が正確にこの2つだけであることと型・RAM境界を検査し、共通項目への射影だけを従来schemaで厳密検査する。追加の未採用理由として保持する。採用修正・基準・実worktreeのraw出力と、常設比較のnative出力は元のschemaで検査する。',
f"通常・診断測定のraw production-schema適合は{audit['checks']['strict_production_run_schema']}件、試作の不適合は{audit['checks']['experimental_raw_production_schema_failure']}件。後者をraw schema成功数へ加算しない。CLIのsuccess状態と、出力形式の適合性は別の検査である。",
'最初のcomplete runnerはPath変換漏れで推論開始前に停止した。空の旧epochとログを保持し、修正後のv2で全枠を新規実行した。',
'部分木保持はRAM予約を増やすため、block幅も変わる。固定blockのkernel結果と実際の自動計画による全体時間を分け、部分木保持だけの因果的な倍率へ置き換えない。','',
'## 常設5手法','',
'既存112入力/20family、DNA JC、各1反復、60秒wall上限、aioi500000評価。全候補の実binaryで全5手法を更新した。',
'同じwall上限は同じ消費時間・CPU・評価数ではない。GeneRaxは今回の共通epoch内だけでexact key/inventory再利用する。','',
'| 実行物 | 手法 | 状態 / 予定 | family平均wall秒 | peak MiB | RF | 再利用 |','|---|---|---|---:|---:|---:|---:|']
for variant in all_names:
    for x in summary['five'][variant]['methods']:
        lines.append(f"| {all_names[variant]} | {x['method']} | {x['statuses']} / {x['runs']} | {x['wall_seconds']:.4f} | {x['process_peak_rss_bytes']/1048576:.2f} | {x['unrooted_rf_normalized']:.6f} | {x['reused']} |")
slots=sum(x['rows'] for x in summary['five_audit'].values());reused=sum(x['reused'] for x in summary['five_audit'].values())
lines+=['',f'6実行物で{slots}/{slots}成功。新規実行{slots-reused}枠、同じ共通epochのGeneRax再利用{reused}枠。再利用した計時日は2026-10-28 JST、同じM2/CPU1/shared host条件で、各候補の実binary・依存物・exact key・出力inventoryを検査した。',
'この常設比較はRAM上限指定なしのDNA JC条件であり、件数拡張時だけの修正効果を測るDNA128MiB試験とは分ける。','',
'各入力1反復なので数%程度の時間差の有意性は主張しない。','',
'## 全測定の分母','',
'warmupも実行・一致照合の分母へ含める。通常計時と計時ON診断を別行で保持する。','',
'| epoch | 全実行の状態 / 予定 | 科学出力一致対応数 | うち正常終了対応数 |','|---|---|---:|---:|']
for name,x in audit['panels'].items():lines.append(f"| {name} | {x['statuses']} / {x['planned']} | {x['exact_pairs']} | {x['complete_pairs']} |")
lines+=['','missing/failed/partial/timeout/unavailable/late-output/cache-errorと全分母は[監査JSON](validation/efficiency-three-20261028/summary.json)に保持する。',
'新しい精度cohort、生物学的優位、2000配列での完全DTL/DTLX ML完走を示すものではない。','',
'[登録・再現手順](../benchmarks/efficiency_three_20261028/README.md)。全raw・source・失敗履歴はデータcheckoutの`benchmarks/results/efficiency-three-20261028/`に保存した。']
(ROOT/'docs/efficiency_three_20261028.md').write_text('\n'.join(lines)+'\n')
block='\n'.join(['<!-- BEGIN EFFICIENCY THREE 20261028 -->','## 追加効率化3案の検証（2026-10-28）','',
'部分木保持・選択的転送先平均・観測利用率によるRAM再配分を個別に検証し、3案の既定採用は見送った。',
'件数だけ増えたinside cacheを拡張予算と扱わない不備を修正。50種/100配列/100DNA sitesの独立確認でDTL約5.5倍、DTLX約2.8倍、出力・探索履歴一致。',
'全体推論、固定評価数prefix、2000×5000AA配列評価、打切り試験を分けて記録した。',
'各候補の実binaryで常設112入力/20family・全5手法を更新し、全inventory/source/科学出力/RSSを独立監査。',
'[結果・母数・限界](efficiency_three_20261028.md) · [監査](validation/efficiency-three-20261028/summary.json)。',
'<!-- END EFFICIENCY THREE 20261028 -->',''])
for name in ['implementation_status.md','five_method_comparison.md']:
    path=ROOT/'docs'/name;old=path.read_text();begin='<!-- BEGIN EFFICIENCY THREE 20261028 -->';end='<!-- END EFFICIENCY THREE 20261028 -->'
    if begin in old:
        first=old.index(begin);last=old.index(end,first)+len(end);old=old[:first]+old[last:].lstrip('\n')
    path.write_text(block+'\n'+old)
print(ROOT/'docs/efficiency_three_20261028.md',flush=True)
