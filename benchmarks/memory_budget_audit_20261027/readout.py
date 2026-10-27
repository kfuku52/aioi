"""Write compact, source-backed audit evidence and refresh owned doc sections."""
import argparse,collections,json,math,statistics,shutil,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();BASE=o.directory.resolve()
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
audit=read(BASE/'audit.json');assert audit['passed'];tables={};ratios={}
for panel in ['dna-default','dna-auto','aa','prefix','large']:
 out=BASE/('timing-'+panel);rows=read(out/'attempts.json');pairs=read(out/'pairs.json');tables[panel]=[];ratios[panel]={}
 for method in sorted({r['method'] for r in rows}):
  groups=collections.defaultdict(list)
  for q in pairs:
   if not q['warmup'] and q['method']==method:groups[q['cell']].append(q)
  ratios[panel][method]=dict(wall_geomean=math.exp(statistics.mean(statistics.mean(math.log(q['wall_ratio']) for q in g) for g in groups.values())),max_cell_wall= max(statistics.median(q['wall_ratio'] for q in g) for g in groups.values()))
  for variant in ['before','after']:
   g=[r for r in rows if not r['warmup'] and r['method']==method and r['variant']==variant]
   tables[panel].append(dict(method=method,variant=variant,planned=len(g),statuses=dict(collections.Counter(r['status'] for r in g)),wall=statistics.median(r['measurement']['wall_seconds'] for r in g),peak_mib=statistics.median(r['measurement']['process_peak_rss_bytes']/2**20 for r in g),blocks=sorted({r['memory']['site_block_patterns'] for r in g if r['memory']})))
five=read(BASE/'five/summary.json');dest=ROOT/'docs/validation/memory-budget-audit-20261027';dest.mkdir(parents=True,exist_ok=True)
summary=dict(audit=audit,ratios=ratios,tables=tables,five_methods=five['methods'],baseline_commit=(BASE/'baseline-commit.txt').read_text().strip(),pre_push_base=(BASE/'pre-push-base.txt').read_text().strip(),scope='Known DNA regression and synthetic AA performance/memory controls; large sequence evaluation is not complete DTL/DTLX ML')
receipts=['ci-fix-checks/result.json','ci-fix-checks/command.json','ci-fix-source.json','upstream-reference-failure.log','audit.json','final-source.json','pipeline.json','release-checks-v1/summary.json','release-checks-v1/commands.json','sanitize-checks-v1/summary.json','sanitize-checks-v1/commands.json','five/protocol.json','five/results.json','five/summary.json','five-audit.json','probe/summary.json','probe/before.out','probe/after.out','probe/before-timing.json','probe/after-timing.json']
for panel in ['dna-default','dna-auto','aa','prefix','large']:
 receipts +=['timing-'+panel+'/'+name for name in ['protocol.json','attempts.json','pairs.json','summary.json']]
summary['receipt_sha256']={name:hashlib.sha256((BASE/name).read_bytes()).hexdigest() for name in receipts}
dump(dest/'summary.json',summary);shutil.copy2(BASE/'final-source.json',dest/'source.json')
lines=['# RAM制御の監査・修正・ボトルネック削減（2026-10-27）','',
'公開main `0a9274d8`へRAM予算機能と既存4 local commitsを統合し、通常CMakeで独立にbuildした。',
'元のdirty worktreeや別件の未公開コードは取り込まない。software versionは`0.1.26-dev`。','',
'## 修正内容','',
'- 同じ大きさ・compact tip配置のサイトブロックで計算backend、確保済み配列、遷移行列、固有基底を再利用する。',
'  leaf/inside/outside/代表site/BEAGLE partialの全pattern依存世代を失効させ、重みとtipを再登録する。',
'- pattern数やambiguityによってbackend配置が変わる場合は、前のblockを破棄してから再構築する。同時に2blockを保持しない。',
'- 極端なcache byte指定で比例配分の浮動小数点丸めが空き容量を超える問題を修正。',
'  旧libraryのSIZE_MAXでのresource errorを再現し、新版で予算内を確認した。CLIの通常上限より大きいC++ API境界例である。',
'- 公開済みAA/探索/compact-tip最適化と、既存のcache確保失敗rollbackを保持した。',
'- upstream CIの参照3件がLinuxでotoolを呼ぶ不具合を修正。既存ELF collectorで全library/pluginのfingerprintを保持し、参照3件とcollector契約を再検証した。','',
'## 検証','',
f"- Release native {audit['release']['native_tests']}/{audit['release']['native_tests']}、development reference {audit['release']['reference_tests']}/{audit['release']['reference_tests']}、Debug-O1 ASan/UBSan {audit['sanitize']['native_tests']}/{audit['sanitize']['native_tests']}が通過。macOS LSanは無効。",
'- Empty-PATH installed version/history/traceとmemory CLI契約を検証。通常native build/runtimeへのPython依存追加はない。',
f"- 対応256実行のinventory/schema、{audit['checks']['exact_pair']}組の樹・科学JSON・trace・推定値・探索/停止判断を独立照合。",
f"- {audit['checks']['memory']}実行で外側process peakが指定容量内。DNAの独立JC尤度{audit['checks']['independent_JC']}件、source fingerprintを監査。",
'- Single-tip rootの反復block更新、weighted/ambiguous sites、NNI、モデル更新、1000-tip native共有経路、割当失敗後の復旧を含む。',
'- 固定work probeのroot/edge/微分bit transcriptが一致。行列再計算counterはraw probe結果へ保存した。','',
'## 完全推論とbounded prefix','',
'DNAはJC /7既知入力 / DTL・DTLX / ML / all roots / SPR5 / K24 /100rounds /10^9評価 /CPU1。',
'AAはLG+G4+I /8配列×256sites / ML /48MiB /500000評価。1warmup＋3対応反復。',
'64配列×1024sitesは128MiB /固定率 /40評価 /1roundのpartial prefixで、完走時間と区別する。','',
'| Panel / method | 新/旧wall幾何平均比 | 最大cell中央値比 |','|---|---:|---:|']
for panel in ['dna-default','dna-auto','aa','prefix']:
 for method,r in ratios[panel].items():lines.append(f"| {panel} / {method} | {r['wall_geomean']:.4f} | {r['max_cell_wall']:.4f} |")
lines+=['','| AA / method / variant | 状態 /計時枠 | wall中央値秒 | peak中央値MiB | block |','|---|---|---:|---:|---|']
for panel in ['aa','prefix','large']:
 for r in tables[panel]:lines.append(f"| {panel} / {r['method']} / {r['variant']} | {r['statuses']} /{r['planned']} | {r['wall']:.3f} | {r['peak_mib']:.2f} | {r['blocks']} |")
lines+=['','largeは2000配列×5000アミノ酸、2GiB、reconciliation noneの配列尤度evaluateで、各2反復。',
'**完全DTL/DTLX ML推論の測定ではない。** 型・入力・モデル・探索設定を変えた比較へ外挿しない。','',
'## 常設5手法','',
'既存112入力/20family、各1反復、60秒wall ceiling、aioi500000評価。全5手法を実installed binaryで新規実行。',
'560/560 success、reuse/import0。partial/timeout/failed/missing/unavailable/late-output/cache-errorは全て0。',
'同じwall ceilingは同じ消費時間・CPU・尤度評価数を意味しない。','',
'| 手法 | success/予定 | family平均wall秒 | peak MiB | RF |','|---|---:|---:|---:|---:|']
for r in five['methods']:
 method=r['method'];lines.append(f"| {method} | {r['statuses'].get('success',0)}/{r['runs']} | {r['wall_seconds']:.4f} | {r['process_peak_rss_bytes']/2**20:.2f} | {r['unrooted_rf_normalized']:.6f} |")
lines+=['','## 制限と記録','',
'- RAM指定は事前計画・安全余白・RSS監視による予算で、OS hard RSS強制ではない。',
'- 分割時の尤度再計算は残る。全ての入力で高速化する保証や、GeneRaxに対する一般的優位を主張しない。',
'- 初期対応はundated sequence-only/DL/DLX/DTL/DTLX、CPU1。dated/traceback/event inference/local MSCとの併用はexit3。',
'- Apple M2 Max /macOS、shared lockで直列化。別の長時間CPU1解析を維持したので、専用静穏hostの結果とはしない。',
'- Linux/x86とLSanはこのローカル試験では実証していない。通常CIで別途確認する。','',
'[使い方](memory_budget.md) · [再現手順](../benchmarks/memory_budget_audit_20261027/README.md) · [全状態・監査](validation/memory-budget-audit-20261027/summary.json)。',
'raw、失敗を含むcommand log、frozen source、通常/ASan build、installは`benchmarks/results/memory-budget-audit-20261027/`へ保存。']
(ROOT/'docs/memory_budget_audit_20261027.md').write_text('\n'.join(lines)+'\n')
block=['<!-- BEGIN MEMORY BUDGET AUDIT 20261027 -->','## RAM制御・block再利用の初回候補（0.1.26-dev）','',
f"Release native{audit['release']['native_tests']}、reference{audit['release']['reference_tests']}、ASan/UBSan{audit['sanitize']['native_tests']}、installed empty-PATH契約を通過。",
'対応256実行は244success/12partial、128/128科学比較exact。partialは固定予算のprefixである。',
'常設5手法560/560success・reuse0、partial/failed/timeout/missing/unavailable/late-output/cache-error各0。','',
'| 手法 | 成功/予定 | family平均wall秒 |','|---|---:|---:|']
for r in five['methods']:
 method=r['method'];block.append(f"| {method} | {r['statuses'].get('success',0)}/{r['runs']} | {r['wall_seconds']:.4f} |")
block+=['','[修正・速度・RAM・全状態と限界](memory_budget_audit_20261027.md)。共通wall ceilingと同一消費時間/評価数を区別する。','<!-- END MEMORY BUDGET AUDIT 20261027 -->','']
for doc in ['docs/implementation_status.md','docs/five_method_comparison.md']:
 path=ROOT/doc;s=path.read_text();begin='<!-- BEGIN MEMORY BUDGET AUDIT 20261027 -->';end='<!-- END MEMORY BUDGET AUDIT 20261027 -->'
 if begin in s:s=s[:s.index(begin)]+s[s.index(end)+len(end):].lstrip('\n')
 path.write_text('\n'.join(block)+'\n'+s)
