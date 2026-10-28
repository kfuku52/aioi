"""Render the audited versioned delivery without rewriting prior evidence."""
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[2];BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-publication-20261029')
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=read(BASE/'receipt.json');assert r['status']==r['release']==r['scalar']=='pass'
assert all(x['exit_code']==0 for x in r['commands'])
assert all(sha(ROOT/name)==digest for name,digest in r['source'].items())
checks={}
for name,path in [('release_native','release/native-tests.log'),('release_with_reference','release/reference-tests.log'),('scalar_native','scalar/native-tests.log'),('sanitizer_native','safety-tests.log')]:
    text=(BASE/path).read_text();m=re.search(r'100% tests passed, 0 tests failed out of (\d+)',text);assert m;checks[name]=int(m[1])
fa=dict(r['five_audit']);provenance=fa.pop('measurement_provenance');timestamps=sorted(x['provenance']['timestamp'] for x in provenance)
assert fa['rows']==560 and fa['reused']==0 and fa['all_inferences_success'] and r['standing_exact_native_pairs']==336
record=dict(status='pass',version=r['version'],pre_push_main=r['pre_push_main'],validated_local_commit=r['local_validated_commit'],source=r['source'],version_only_files=r['version_only_files'],checks=checks,commands=r['commands'],engine=r['engine'],sanitizer=r['sanitizer'],dna_confirm=r['dna_confirm'],five_audit=fa,five_summary=r['five_summary'],timing=dict(first=timestamps[0],last=timestamps[-1],fresh=560,reused=0,scope='Existing112-input/20-family/all-five cohort,60s wall,500000 aioi evaluations,CPU1,DNA JC,no RAM limit. Equal ceilings do not match consumed time or evaluations.'),standing_exact_native_pairs=336,bundle_files=r['bundle_files'],raw_receipt=dict(path=str(BASE/'receipt.json'),sha256=sha(BASE/'receipt.json')),helper_sources={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'benchmarks/efficiency_three_20261028/publish.py',Path(__file__),ROOT/'benchmarks/large_aa_full_20261023/delivery.py']},publication='Pre-push verification. Remote SHA and hosted CI results are checked after push and retained separately; this record does not claim them in advance.')
out=ROOT/'docs/validation/efficiency-publication-20261029';out.mkdir(parents=True,exist_ok=True);(out/'summary.json').write_text(json.dumps(record,indent=2)+'\n')
lines=['# 0.1.27-dev delivery checks (2026-10-29 JST)','',
'公開前mainは`'+r['pre_push_main']+'`。検証済みlocal commit `27994ede`の件数上限判定修正とGCC test寿命修正を公開する。',
'今回の製品source差分はCMake/CLI/JSON/history/traceの0.1.27-devへの版表記更新だけで、検証済みcommitと版表記を正規化した全native sourceが一致する。仕様0.3.0、schema0.1.0は維持。',
'3つの追加cache prototypeは採用しない。[元の比較・全失敗・打切り・出力形式の制限](efficiency_three_20261028.md)を保持する。','',
'## Delivery checks','',
'既存`benchmarks/large_aa_full_20261023/delivery.py`でReleaseとscalarを検査。既存publication wrapperと同じmacOS用CMake/CTest設定でASan/UBSanを実行した。','',
'| 検査 | 成功/予定 |','|---|---:|']
for name,n in checks.items():lines.append(f'| {name} | {n}/{n} |')
lines+=['','インストール済み実行物で空PATHのversion/help/models/resources/validate/evaluate/inferおよび保存history/document/traceの版契約を確認。原bundleとmanifestの22ファイルは固定mainとbyte一致。',
'ローカルはApple M2 Max/macOS。LeakSanitizerは無効で、Linux LSan成功は主張しない。Linuxのnative/referenceとdetect_leaks=1のsafetyは変更していないpush後のGitHub Actionsで別確認する。','',
'## Versioned inference checks','',
'50種/100配列/100DNA sites、JC、128MiBのDTL・DTLXを最終実行物で各1回実行し、両方正常完了・strict schema・最終dense調停検算を通過。',
'2026-10-28 JSTの固定した修正版出力との科学項目・樹・探索traceが版正規化後に一致。これは版更新の回帰検査で、新しい速度倍率の推定ではない。5.5倍/2.8倍という前日の独立確認を再計時したとは扱わない。','',
'## Fresh five-method comparison','',
'既存112入力/20family、DNA JC、CPU1、各1反復、60秒wall、aioi500000評価、RAM上限指定なし。全5手法を最終0.1.27-dev実行物で新しく比較し、過去timingをimport/reuseしていない。',
'同じwall上限は同じ消費時間・CPU・評価数ではない。wall/RSS/RFはfamily内で平均し、family間を等重みで集計する。この常設比較と128MiB DNA50のcache効果を分け、大きいAA完全推論の速度優位へ外挿しない。','',
'| 手法 | 状態/予定 | family平均wall秒 | peak MiB | normalized RF |','|---|---|---:|---:|---:|']
for x in r['five_summary']['methods']:lines.append(f"| {x['method']} | {x['statuses']} / {x['runs']} | {x['wall_seconds']:.4f} | {x['process_peak_rss_bytes']/1048576:.2f} | {x['unrooted_rf_normalized']:.6f} |")
lines+=['','560/560成功、reuse0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。全560 execution key/inventory/row、1120 RF、336 native JC/schema/final-DTLを独立監査し、前日の修正版との336 native科学出力・樹・traceも版正規化後に一致。',
'全source/binary/依存物SHA、command、状態分母と限界は[検証記録](validation/efficiency-publication-20261029/summary.json)。rawはデータcheckoutの`benchmarks/results/efficiency-publication-20261029/`に保存。',
'この文書はpush前検証であり、remote更新・CI結果は実行後に別途確認する。']
(ROOT/'docs/efficiency_publication_20261029.md').write_text('\n'.join(lines)+'\n')
block='\n'.join(['<!-- BEGIN EFFICIENCY PUBLICATION 20261029 -->','## 件数上限判定修正の公開検査（0.1.27-dev、2026-10-29）','',f"Release native{checks['release_native']}、reference有効{checks['release_with_reference']}、scalar{checks['scalar_native']}、macOS ASan/UBSan{checks['sanitizer_native']}とinstalled空PATH版契約が通過。",'最終実行物で常設全5手法560/560成功・reuse0、前日の修正版と336 native科学出力/樹/trace一致。','', '| 手法 | 成功/予定 | family平均wall秒 |','|---|---:|---:|',*[f"| {x['method']} | {x['statuses']['success']}/{x['runs']} | {x['wall_seconds']:.4f} |" for x in r['five_summary']['methods']],'','[条件・限界・検査](efficiency_publication_20261029.md) · [証拠](validation/efficiency-publication-20261029/summary.json)。Linux CIはpush後に別確認する。','<!-- END EFFICIENCY PUBLICATION 20261029 -->',''])
for name in ['implementation_status.md','five_method_comparison.md']:
    p=ROOT/'docs'/name;old=p.read_text();begin='<!-- BEGIN EFFICIENCY PUBLICATION 20261029 -->';end='<!-- END EFFICIENCY PUBLICATION 20261029 -->'
    if begin in old:
        a=old.index(begin);b=old.index(end,a)+len(end);old=old[:a]+old[b:].lstrip('\n')
    p.write_text(block+'\n'+old)
print(json.dumps(dict(passed=True,checks=checks,five=fa['statuses'],reuse=fa['reused']),indent=2))
