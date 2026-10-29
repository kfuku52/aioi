"""Final publication report; keep initial-candidate timing distinct and immutable."""
import argparse,collections,hashlib,json,math,statistics,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();BASE=o.directory.resolve();FINAL=BASE/'uniform-tail'
def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
audit=read(FINAL/'audit.json');assert audit['passed'];probe_dir=audit.get('probe_directory','probe');rows=read(FINAL/'timing-aa/attempts.json');pairs=read(FINAL/'timing-aa/pairs.json');five=read(FINAL/'five/summary.json')
stats=[];ratios={}
for method in ['DTL','DTLX']:
 q=[q for q in pairs if q['method']==method and not q['warmup']];ratios[method]=math.exp(statistics.mean(math.log(x['wall_ratio']) for x in q))
 for variant in ['before','after']:
  g=[r for r in rows if r['method']==method and r['variant']==variant and not r['warmup']]
  stats.append(dict(method=method,variant=variant,planned=len(g),statuses=dict(collections.Counter(r['status'] for r in g)),wall=statistics.median(r['measurement']['wall_seconds'] for r in g),peak_mib=statistics.median(r['measurement']['process_peak_rss_bytes']/2**20 for r in g),blocks=sorted({r['memory']['site_block_patterns'] for r in g})))
dest=ROOT/'docs/validation/memory-budget-uniform-tail-20261027';dest.mkdir(parents=True,exist_ok=True)
receipts=['audit.json','final-source.json','release-checks-v1/commands.json','sanitize-checks-v1/commands.json','timing-aa/protocol.json','timing-aa/attempts.json','timing-aa/pairs.json','timing-aa/summary.json','five/protocol.json','five/results.json','five/summary.json','five-audit.json','probe/summary.json','probe/before.out','probe/after.out','probe/before-timing.json','probe/after-timing.json']
receipts=[name.replace('probe/',probe_dir+'/') for name in receipts]
summary=dict(audit=audit,ratios=ratios,AA=stats,five_methods=five['methods'],baseline_commit=(BASE/'baseline-commit.txt').read_text().strip(),pre_push_base=(BASE/'pre-push-base.txt').read_text().strip(),first_candidate_summary_sha256=sha(ROOT/'docs/validation/memory-budget-audit-20261027/summary.json'),receipts={name:sha(FINAL/name) for name in receipts})
summary['timing_output_write_windows']=read(BASE/'timing-dates.json')
summary['auxiliary_probe_repair']=read(BASE/'probe-repair.json')
(dest/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');shutil.copy2(FINAL/'final-source.json',dest/'source.json')
lines=['# RAM制御・均等なサイト分割の最終検証（2026-10-27〜28）','',
'公開main `0a9274d8`へRAM予算機能、既存4 local commits、検証したworkspace再利用とCI修正を統合した。',
'最終ordinary CMake installed binaryは`'+audit['installed']['executable_sha256']+'`、version`0.1.26-dev`。','',
'## 最終修正','',
'- 同じblock形状でbackend、配列、モデル/枝長依存の遷移行列・固有基底を再利用し、pattern依存の全cache世代を更新する。',
'- 256 patternsを192+64に分けると毎回再構築になる。RAMに収まる同じ2blockの128+128へ均等化し、再利用を可能にした。',
'  block数は増やさず、割り切れない場合は元の幅を維持する。素数pattern数でも極小blockへ縮小しない。',
'- 巨大なC++ cache上限で丸め値が空き容量を超える不具合を修正し、旧libraryの反例と新libraryの成功を保存した。',
'- Linux参照試験がmacOS専用otoolを呼ぶ既存CI不具合も修正。Python由来のloader上書きをnative子processから外し、',
'  実行時と同じ環境で既存ELF collectorが全library/pluginのhashを検証する。ワークフローや数値検証範囲は削減しない。','',
'## 完全DTL/DTLX推論','',
'AA8配列×256sites、LG+G4+I、ML、48MiB、all roots、SPR5/K24、100rounds/500000評価、CPU1、seed0。',
'初回と同じ登録入力で、各1warmup＋3対応計時反復を**全て新規実行**。16/16success、全8組で樹・科学JSON・trace・推定値・探索/停止判断がexact。',
'既存baseline binary/sourceを固定し、同じhost・collector・条件で交互順を反転して比較した。','',
'| 手法 / 設定 | wall中央値秒 | peak中央値MiB | blocks | success/計時枠 |','|---|---:|---:|---|---:|']
for r in stats:lines.append(f"| {r['method']} / {r['variant']} | {r['wall']:.3f} | {r['peak_mib']:.2f} | {r['blocks']} | {r['statuses'].get('success',0)}/{r['planned']} |")
lines+=['',f"対応wall比の幾何平均（新/旧）はDTL **{ratios['DTL']:.4f}**、DTLX **{ratios['DTLX']:.4f}**。",
'この合成AA条件の結果であり、全入力での高速化や生物学的精度の改善を意味しない。',
'RSS見積もりの小さい差で初回候補が128/192を選んだ影響を保持したうえで、均等化後を別epochで測定した。','',
'## 最終buildと独立監査','',
f"Release native{audit['release']['native_tests']}/{audit['release']['native_tests']}、development reference{audit['release']['reference_tests']}/{audit['release']['reference_tests']}、",
f"Debug-O1 ASan/UBSan{audit['sanitize']['native_tests']}/{audit['sanitize']['native_tests']}が通過。macOS LSanは無効。",
'Installed empty-PATH version/history/trace/memory契約、allocation fault/recovery、1152 edge/derivative比較、',
'1000-tip native共有経路、モデル変更、weighted/ambiguous sites、single-tip root、計画overflowとprime/tail形状を検証。',
f"独立監査で最終AA inventory/schema16、memory16、exact pair8、source{audit['checks']['source_files']}、原本bundle22ファイルを確認。",
'固定work probeは全root/edge/微分bitが一致し、native行列再計算16128→126、BEAGLE行列504→126。',
'最終probeの初回はSDK未指定の補助compileが標準headerを見つけられず失敗した。全logを保持し、',
'CMakeで記録した同じSDKを明示して新しいprobe-sdk epochで再実行した。本体のbuild/test失敗ではない。',
'必要なpartial計算数と枝経路workは同じである。固定workの削減倍率を推論全体へ外挿しない。','',
'## 最終実行物の常設5手法','',
'既存112入力/20family・各1反復、全5手法を最終installed executableで新規実行し、560/560success・reuse/import0。',
'partial/failed/timeout/missing/unavailable/late-output/cache-errorは全て0。独立key/inventory/resources/RF/JC/schema/final-DTL監査を通過。',
'60秒wall ceiling、aioi500000評価。共通wall ceilingは同じ消費時間・CPU・尤度評価数を意味しない。','',
'| 手法 | success/予定 | family平均wall秒 | peak MiB | RF |','|---|---:|---:|---:|---:|']
for r in five['methods']:lines.append(f"| {r['method']} | {r['statuses'].get('success',0)}/{r['runs']} | {r['wall_seconds']:.4f} | {r['process_peak_rss_bytes']/2**20:.2f} | {r['unrooted_rf_normalized']:.6f} |")
lines+=['','## 初回の広い検証と限界','',
'[初回候補の256実行](memory_budget_audit_20261027.md)は244success/12partial、128/128科学比較exact。',
'DNAの7入力/DTL・DTLX・通常/2GiB、AAのML、64配列×1024AAの固定評価prefix、2000配列×5000AAの配列evaluateを含む。',
'初回source・全raw・監査を保持し、これらの時刻や実行物を最終候補の再測定へ付け替えていない。',
'均等化の影響があるAA条件と、最終build/配布/全5手法を新規検証した。','',
'RAM指定は安全余白を伴う計画・RSS監視であり、OS hard RSS強制ではない。undated sequence-only/DL/DLX/DTL/DTLX、CPU1が初期対応。',
'dated/traceback/event inference/local MSCとの併用はexit3。分割時の再計算、入力maskと全site枝profileの保持は残る。',
'2000配列×5000AAの実測は完全DTL/DTLX ML完走を示さない。GeneRaxに対する一般的速度優位や最大規模保証は主張しない。',
'Apple M2 Max/macOS、shared lockで直列実行。別の長時間CPU1解析を維持したので、静穏専用hostの結果ではない。',
'Linux/x86/LSanはローカルでは未検証。GitHub Actionsで別途確認する。','',
'[使い方](memory_budget.md) · [再現手順](../benchmarks/memory_budget_audit_20261027/README.md) · [集計・全状態・hash](validation/memory-budget-uniform-tail-20261027/summary.json)。',
'最終rawとbuild/installは`benchmarks/results/memory-budget-audit-20261027/uniform-tail/`に保存する。']
(ROOT/'docs/memory_budget_uniform_tail_20261027.md').write_text('\n'.join(lines)+'\n')
block=['<!-- BEGIN MEMORY BUDGET FINAL 20261027 -->','## RAM予算・workspace再利用・均等な末尾block（0.1.26-dev）','',
f"Release native{audit['release']['native_tests']}、reference{audit['release']['reference_tests']}、ASan/UBSan{audit['sanitize']['native_tests']}、installed empty-PATH契約が通過。",
f"最終AAのDTL/DTLX完全推論16/16success・8/8科学比較exact。対応wall比はDTL{ratios['DTL']:.4f} / DTLX{ratios['DTLX']:.4f}。",
'最終実行物の常設560/560success・reuse0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。','',
'| 手法 | 成功/予定 | family平均wall秒 |','|---|---:|---:|']
for r in five['methods']:block.append(f"| {r['method']} | {r['statuses'].get('success',0)}/{r['runs']} | {r['wall_seconds']:.4f} |")
block+=['','[修正・比較・RAM・全状態と限界](memory_budget_uniform_tail_20261027.md)。共通wall ceilingと同一消費時間/評価数を区別する。','<!-- END MEMORY BUDGET FINAL 20261027 -->','']
for doc in ['docs/implementation_status.md','docs/five_method_comparison.md']:
 path=ROOT/doc;s=path.read_text();begin='<!-- BEGIN MEMORY BUDGET FINAL 20261027 -->';end='<!-- END MEMORY BUDGET FINAL 20261027 -->'
 if begin in s:s=s[:s.index(begin)]+s[s.index(end)+len(end):].lstrip('\n')
 path.write_text('\n'.join(block)+'\n'+s)
p=ROOT/'docs/memory_budget.md';s=p.read_text().replace('(memory_budget_audit_20261027.md)','(memory_budget_uniform_tail_20261027.md)');p.write_text(s)
