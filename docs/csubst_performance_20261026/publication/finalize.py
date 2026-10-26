from pathlib import Path
import collections, datetime, hashlib, itertools, json, platform, re, shutil, statistics, struct

OUT = Path(__file__).resolve().parent
SRC = OUT / 'source'
DEST = SRC / 'docs/csubst_performance_20261026/publication'

def read(path):
    return json.loads(path.read_text())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

assert 'Required check failed: standing-five' in (OUT / 'validation.log').read_text()
assert 'All remaining publication checks passed' in (OUT / 'remaining.log').read_text()
assert not DEST.exists(), 'Keep previous publication receipts'
commands = read(OUT / 'commands.json')
assert [(c['name'],c['exit_code']) for c in commands if c['exit_code']] == [('standing-five',1)]
assert commands[-1]['name']=='standing-five-audit' and commands[-1]['exit_code']==0
repair=read(OUT/'fixture-repair.json')
assert repair['inference_runs_before_repair']==0 and not repair['product_source_or_binary_changed']
manifest = read(OUT / 'validation-source-manifest.json')
assert all(sha(SRC / p) == h for p, h in manifest['files'].items())
assert sha(OUT / 'validate.py') == manifest['validate_py_sha256']
# CMake changes Mach-O LC_RPATH at install time; executable hashes differ by design.
# Verify every initialized code/data section and zero-fill layout instead.
def macho_sections(path):
    data=path.read_bytes()
    assert struct.unpack_from('<I',data)[0]==0xfeedfacf
    count=struct.unpack_from('<I',data,16)[0];offset=32;sections={};rpaths=[]
    for _ in range(count):
        kind,size=struct.unpack_from('<II',data,offset)
        if kind==0x19:
            n=struct.unpack_from('<I',data,offset+64)[0]
            for j in range(n):
                start=offset+72+j*80
                section=data[start:start+16].split(b'\0')[0].decode()
                segment=data[start+16:start+32].split(b'\0')[0].decode()
                length=struct.unpack_from('<Q',data,start+40)[0]
                address=struct.unpack_from('<Q',data,start+32)[0]
                pos=struct.unpack_from('<I',data,start+48)[0]
                flags=struct.unpack_from('<I',data,start+64)[0]
                zerofill=flags&0xff in [1,0xc,0x12]
                assert zerofill or pos+length<=len(data)
                sections[segment+'.'+section]=dict(bytes=length,address=address,flags=flags,
                    sha256=None if zerofill else hashlib.sha256(data[pos:pos+length]).hexdigest())
        if kind==0x8000001c:
            pos=struct.unpack_from('<I',data,offset+8)[0]
            rpaths.append(data[offset+pos:offset+size].split(b'\0')[0].decode())
        offset+=size
    return sections,rpaths
built_sections,built_rpaths=macho_sections(OUT/'build/aioi')
installed_sections,installed_rpaths=macho_sections(OUT/'install/bin/aioi')
assert built_sections==installed_sections
assert str(OUT/'build/lib') in built_rpaths
assert '@executable_path/../lib' in installed_rpaths
assert str(OUT/'build/lib') not in installed_rpaths
assert (OUT / 'installed-version.log').read_text().startswith('aioi 0.1.16-dev ')
DEST.mkdir()
dump(DEST/'installed-identity.json',dict(build_sha256=sha(OUT/'build/aioi'),installed_sha256=sha(OUT/'install/bin/aioi'),all_code_data_sections_identical=True,sections=built_sections,build_rpaths=built_rpaths,installed_rpaths=installed_rpaths,install_script_sha256=sha(OUT/'build/cmake_install.cmake')))

counts = {}
for name in ['native-tests', 'reference-tests', 'sanitize-tests']:
    text = (OUT / (name + '.log')).read_text()
    match = re.search(r'100% tests passed, 0 tests failed out of (\d+)', text)
    assert match, name
    counts[name] = int(match[1])
    shutil.copyfile(OUT / (name + '.log'), DEST / (name + '.log'))
for name in ['installed-version', 'installed-version-contract']:
    shutil.copyfile(OUT / (name + '.log'), DEST / (name + '.log'))

profiles = []
for row in read(OUT / 'exact-profiles.json'):
    assert row['exact']
    a = OUT / (row['model'] + '-' + row['shape'] + '-before.log')
    b = OUT / (row['model'] + '-' + row['shape'] + '-after.log')
    assert a.read_bytes() == b.read_bytes()
    detail = json.loads(a.read_text().splitlines()[-1])
    profiles.append(dict(row, values=detail['count'], digest=detail['digest']))
dump(DEST / 'exact-profiles.json', dict(comparisons=len(profiles),
    values=sum(p['values'] for p in profiles), all_ieee_transcripts_equal=True, profiles=profiles))

pairs = read(OUT / 'paired-aa.json')
paired = []
for tips in [16, 64]:
    rows = [p for p in pairs if p['tips'] == tips]
    assert len(rows) == 5
    ratios = [p['wall_ratio'] for p in rows]
    # Exhaustive 5^5 repeat bootstrap. Describes shared-host timing, not families.
    boot = sorted(statistics.median(s) for s in itertools.product(ratios, repeat=5))
    paired.append(dict(tips=tips, sites=rows[0]['sites'], pairs=5,
        before_median=statistics.median(p['values']['before']['seconds'][0] for p in rows),
        after_median=statistics.median(p['values']['after']['seconds'][0] for p in rows),
        ratio_median=statistics.median(ratios), repeat_95_ci=[boot[78], boot[3046]], ratios=ratios))
dump(DEST / 'paired-aa.json', dict(raw_pairs=pairs, summary=paired,
    scope='Fixed work, one excluded identical warmup round per process, five alternating process pairs per size. Inner wall only.'))

five = read(OUT / 'five/summary.json')
rows = read(OUT / 'five/results.json')
audit = read(OUT / 'five-audit.json')
assert audit['status'] == 'verified'
assert len(rows) == 560 and five['datasets'] == 112 and five['families'] == 20
assert len({(r['dataset'], r['method'], r['repetition']) for r in rows}) == 560
assert not any(r['reused'] for r in rows)
statuses = collections.Counter({name:0 for name in ['success','partial','failed','timeout','missing','unavailable','late-output','cache-error']})
statuses.update(r['status'] for r in rows)
for name in ['protocol.json', 'summary.json', 'comparison.md']:
    shutil.copyfile(OUT / 'five' / name, DEST / ('five-' + name))
shutil.copyfile(OUT / 'five-audit.json', DEST / 'five-audit.json')
for name in ['plan.json', 'validation-source-manifest.json', 'bundle-check.json', 'commands.json', 'reviewed-product.patch', 'validate.py', 'finalize.py', 'fixture-repair.json', 'remaining.py', 'validation.log', 'remaining.log', 'standing-five.log']:
    shutil.copyfile(OUT / name, DEST / name)
flags = {}
for name, build in [('before', 'before-build'), ('after', 'build')]:
    path = OUT / build / 'CMakeFiles/aioi_core.dir/flags.make'
    flags[name] = path.read_text()
    flags[name + '_sha256'] = sha(path)
assert re.search(r'^CXX_FLAGS = (.*)$', flags['before'], re.M)[1] == re.search(r'^CXX_FLAGS = (.*)$', flags['after'], re.M)[1]
dump(DEST / 'core-flags.json', flags)
receipt = dict(status='passed', recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    pre_push_sha=read(OUT / 'plan.json')['pre_push_sha'], version='0.1.16-dev',
    platform=platform.platform(), scope='Portable/ARM AA contractions only; published x86 rows, leaf specialization, caches and public interfaces preserved.',
    counts=counts, native_and_reference_repeated=False,
    first_failure=dict(stage='standing-five',before_inference=True,reason=repair['failure'],repair_sha256=sha(OUT/'fixture-repair.json'),rerun='standing-five-retry1',product_unchanged=True),
    source_manifest_sha256=sha(OUT / 'validation-source-manifest.json'),
    finalizer_sha256=sha(Path(__file__)),
    installed_identity_sha256=sha(DEST/'installed-identity.json'),
    binaries={name:sha(OUT / path) for name,path in [('before','before-build/aioi'),('after','build/aioi'),('installed','install/bin/aioi')]},
    libraries={name:sha(OUT / path) for name,path in [('before','before-build/libaioi_core.a'),('after','build/libaioi_core.a')]},
    exact_profile_comparisons=len(profiles), exact_profile_values=sum(p['values'] for p in profiles), paired_aa=paired,
    five=dict(planned=len(rows),statuses=dict(statuses),reused=0,inputs=five['datasets'],families=five['families'],common_pairs=five['common_pairs']),
    limits=['macOS arm64 only; Linux CI pending at publication', 'ASan/UBSan full suite; leak detection disabled on macOS',
            'Five-method standing inputs one repetition, common 60-second ceiling; not matched consumed time or evaluations',
            'Publication AA timings are fixed-work profiles, not a new whole-inference AA cohort',
            'Original study results below use their own frozen source hashes and must not be attributed to this later base'],
    raw_log_inventory={c['name']+'.log':dict(sha256=sha(OUT/(c['name']+'.log')),bytes=(OUT/(c['name']+'.log')).stat().st_size) for c in commands})
dump(DEST / 'receipt.json', receipt)

table = ['| Method | Success/planned | Common RF | Family-mean wall s | Peak MiB |',
         '|---|---:|---:|---:|---:|']
for m in five['methods']:
    table.append(f"| {m['method']} | {m['statuses'].get('success',0)}/{m['runs']} | {m['unrooted_rf_normalized']:.5f} | {m['wall_seconds']:.5f} | {m['process_peak_rss_bytes']/2**20:.2f} |")
table = '\n'.join(table)
perf = '\n'.join(f"| LG+G4+I {p['tips']}/{p['sites']} | {p['before_median']:.4f} | {p['after_median']:.4f} | {p['ratio_median']:.4f} [{p['repeat_95_ci'][0]:.4f}, {p['repeat_95_ci'][1]:.4f}] |" for p in paired)
section = f'''## 公開版への移植：0.1.16-dev

公開済み main `{receipt['pre_push_sha']}` を比較基準に、今回の2箇所だけを移植した。
公開版のx86専用行カーネル・観測leaf処理・キャッシュ・public APIを保持し、20状態のARM／汎用経路へ限定した。
未コミット作業を含む元実験のsourceとは別の検証epochである。製品各出力のversionも0.1.16-devへ揃えた。

Release native {counts['native-tests']}/{counts['native-tests']}、追加reference {counts['reference-tests']}/{counts['reference-tests']}、
Debug-O1 ASan/UBSan {counts['sanitize-tests']}/{counts['sanitize-tests']}が通過した。Macのleak検出はoff。
install後のCLI/JSON/trace/history version契約、元bundle21ファイルのhashも通過した。
install時のMach-O RPATH変更によりbinary hashは別だが、全code/data sectionとzero-fill layoutは一致した（[照合](csubst_performance_20261026/publication/installed-identity.json)）。
8モデル×2樹形の全profile {receipt['exact_profile_values']:,}値が比較基準とbit一致した。
公開版2条件・各5対応組の固定work量確認は以下（時間中央値同士の比ではない）。

| 条件 tips/sites | before秒中央値 | after秒中央値 | 対応inner wall比 [repeat95%] |
|---|---:|---:|---:|
{perf}

64/1024は1反復の遅延を含み、repeat95%区間が1をまたぐ。追加5組だけからこの条件の確実な短縮は主張しない。
1 processにつき同じwarmupを1 round除外。C++20/AppleClang21/arm64/Releaseのflagsは両coreで一致。
この追加確認は局所profile workloadであり、下記の旧snapshotに対するAA実推論7.3–8.7%を最新公開baseの実推論短縮率とみなさない。
共有M2 Maxホストには別の長時間計算があり、専用CPU/idle hostは主張しない。Linuxは公開時点で未実行。

実際の公開候補binary SHA256 `{receipt['binaries']['after']}` で常設全5手法を新規実行した。
{statuses.get('success',0)}/560成功、112共通入力/20家族、再利用0。全status：`{dict(statuses)}`。
partial/failed/timeout/missing/unavailable/late-output/cache-errorは記録内の該当件数で扱い、欠損を成功へ置換しない。
各入力1反復、CPU1、60秒whole-command上限、native総評価500000/100rounds/K24/SPR5/seed0。
family内平均の後に20家族を等重みで集計。共通上限は同じ消費時間・CPU・評価回数ではない。
この1反復表はツール間の速度優越性を示さず、生のjoint likelihoodでも順位付けしない。

{table}

[公開検証receipt](csubst_performance_20261026/publication/receipt.json)・
[全5手法readout](csubst_performance_20261026/publication/five-comparison.md)・
[protocolと実binary/library hashes](csubst_performance_20261026/publication/five-protocol.json)・
[独立key/inventory/RF/schema監査](csubst_performance_20261026/publication/five-audit.json)。
最初の5手法起動は入力symlinkの相対path検証で測定開始前に失敗した。
同じ1065検証assetをhash一致で実ファイル配置へ直し、この段階だけ再実行した。
製品source/binary・入力内容・選択・上限は不変。元の失敗logと[fixture補修記録](csubst_performance_20261026/publication/fixture-repair.json)を保持し、native/reference/sanitizerの成功検査は再実行していない。
raw証拠は `.validation/csubst-push-20261026/` に保存した。

'''
p = SRC / 'docs/csubst_performance_20261026.md'
text = p.read_text(); split = text.index('## 調査と変更の範囲')
p.write_text(text[:split] + section + '## 元の凍結workspace実験\n\n以下の測定は元のsource/binary hashesに対応する履歴であり、公開移植後の測定と区別する。\n\n' + text[split:])

for name in ['implementation_status.md', 'five_method_comparison.md']:
    p = SRC / 'docs' / name; text=p.read_text()
    begin='<!-- BEGIN CSUBST PERFORMANCE 20261026 -->\n'
    i=text.index(begin)+len(begin)
    original=text[i:text.index('<!-- END CSUBST PERFORMANCE 20261026 -->',i)]
    if name=='implementation_status.md':
        new=f'''## Portable AA publication,0.1.16-dev (2026-10-26)

Ported only the selected fixed20-state propagation/projection loops to published
main {receipt['pre_push_sha'][:12]}, preserving its x86 kernels, leaf specialization,
caches and APIs. Release native {counts['native-tests']}/{counts['native-tests']}, additional development-only
references {counts['reference-tests']}/{counts['reference-tests']}, full Debug-O1 ASan/UBSan {counts['sanitize-tests']}/{counts['sanitize-tests']} and the installed
CLI/JSON/trace/history version contract pass on macOS arm64. Leak detection is off;
Linux remains a CI check. All21 original-bundle hashes match. The first standing
launch failed before inference on symlink path validation; exact input copies
repair the fixture, and only that stage is retried. Its failure log is retained.
Sixteen complete-profile comparisons ({receipt['exact_profile_values']:,} values) are bit-identical
to the published-base control. Two prespecified AA sizes each have five new paired
process measurements; the detailed report preserves every ratio and limitation.
The actual publication binary refreshes all560 standing all-five rows with reuse0;
statuses are {dict(statuses)}. [Publication evidence](csubst_performance_20261026/publication/receipt.json)
and [report](csubst_performance_20261026.md) distinguish this epoch from the original
worktree experiment retained below. No original whole-inference speed percentage
is reassigned to this later base.

'''
    else:
        new=f'''## CSUBST publication refresh,0.1.16-dev (2026-10-26)

Published-base control {receipt['pre_push_sha'][:12]}; actual new binary SHA256
`{receipt['binaries']['after']}`. All560 planned rows are fresh (reuse/import0),
112 inputs/20 families, common pairs {five['common_pairs']}/112, statuses `{dict(statuses)}`.
Every method is retained. Partial/failed/timeout/missing/unavailable/late-output/
cache-error rows are counted separately, never imputed as success.
CPU1,60s whole-command ceiling,native total cap500000/100rounds/K24/SPR5/seed0,
one repetition per input; first average within family, then equally over20 families.
A matched ceiling does not match consumed wall/CPU time or evaluations. These
one-repeat measurements do not establish inter-tool speed superiority; raw joint
likelihood is not used for ranking.

{table}

[Fresh readout](csubst_performance_20261026/publication/five-comparison.md) ·
[Protocol/hashes](csubst_performance_20261026/publication/five-protocol.json) ·
[Independent RF/schema/inventory audit](csubst_performance_20261026/publication/five-audit.json).
The original source epoch and its paired AA/JC inference controls remain below;
their7.3–8.7% AA gains are not measurements of this later publication base.

'''
    text=text[:i]+new+'### Original frozen-workspace study (separate historical epoch)\n\n'+original+text[i+len(original):]
    p.write_text(text)
dump(OUT / 'publication-finalized.json', dict(status='passed', receipt_sha256=sha(DEST/'receipt.json'), files=len(list(DEST.iterdir()))))
print(json.dumps(dict(status='passed',counts=counts,paired_aa=paired,five=dict(statuses)),indent=2))
