"""Render the rejected experiment and append scoped evidence to shared docs."""
from pathlib import Path
import shutil

from run import ROOT, HERE, f

BASE=ROOT/'benchmarks/results/recipient-means-cache-20261027'
EVIDENCE=ROOT/'docs/validation/recipient-means-cache-20261027'
audit=f.read(EVIDENCE/'audit.json')
assert audit['status']=='audit-passed' and not audit['adopted']
pilot=f.read(EVIDENCE/'pilot-summary.json');confirm=f.read(EVIDENCE/'confirmation-summary.json')
five=f.read(BASE/'five/summary.json');transfer=f.read(EVIDENCE/'transfer-cli-summary.json')
profile=f.read(EVIDENCE/'profile-summary.json')
primary_table='| 固定計算条件 | 初回 wall比 | 確認 wall比 | 確認 peak MiB 旧→試作 |\n|---|---:|---:|---:|\n'
for name,row in confirm['cells'].items():
    a,b=[row[v]['process_peak_rss_bytes']/1048576 for v in ['baseline','candidate']]
    primary_table+=f"| {name} | {pilot['cells'][name]['wall_seconds_ratio']:.4f} | {row['wall_seconds_ratio']:.4f} | {a:.2f} → {b:.2f} |\n"
five_table='| 手法 | 成功/予定 | normalized unrooted RF | family平均wall秒 | peak MiB |\n|---|---:|---:|---:|---:|\n'
for row in five['methods']:
    five_table+=f"| {row['method']} | {row['statuses'].get('success',0)}/{row['runs']} | {row['unrooted_rf_normalized']:.6f} | {row['wall_seconds']:.4f} | {row['process_peak_rss_bytes']/1048576:.2f} |\n"
transfer_table='| 保存入力 | モデル | wall比 | 一致ペア |\n|---|---|---:|---:|\n'
for r in transfer['cells']:
    transfer_table+=f"| {r['dataset']} | {r['method']} | {r['wall_seconds_ratio']:.4f} | {r['exact']}/{r['pairs']} |\n"
report=f'''# 転送先平均キャッシュの検証（2026-10-27）

**DTLの一般的な高速化としては採用しない。** 8つの正の転送率DTL条件の対応wall比の
幾何平均は初回{pilot['primary_DTL_wall_ratio']:.6f}、独立確認{confirm['primary_DTL_wall_ratio']:.6f}。
約1%の短縮にとどまり、事前の3%改善基準を両系列で満たさなかった。
1000種/1000配列では確認wallが4.24%増え、ピークRSSは46.36→78.02 MiB。
実験は凍結した未コミット作業状態と隔離した試作の比較で、公開版間の比較ではない。
製品ソースへ試作を採用せず、再現スクリプト・差分・全測定を保存した。

## 別チャットとの分担と実装

「aioi DTLXの高速化は可能？」で実施中のη試行の木構造確認省略、キャッシュ検索方式、
キャッシュ容量比較は扱わない。こちらは`UndatedDtl::CachedInside`に、その正規化済み
数値から計算した転送先平均を遅延保存する変更だけを試した。
raw Bとチャネル適用済みFは別所有者、率世代間は非共有とした。
通常のscalar/paired集計の加算順を保ち、残差計算の別スケールの和は流用しない。
sidecarのvector・制御ブロックまで事前に容量計上する。公開Inside形式・モデル・独立dense検証・
探索順・停止基準は変更しない。prototypeの変更はheaderと`undated.cpp`の2ファイル。

それぞれ別のsource/build/result directoryを使用し、build/test/timingは既存の
`performance_round2_20261023/run_serial.py`による共通2ロックで直列化した。
共有M2 Max/macOS27.0.1/arm64、同じApple Clang Release/C++20、1 thread。
既存の別1000種/10000配列推論（約1 CPU）は停止せず保持した。無負荷ホストとは呼ばない。

## 固定計算の対応比較

10条件をmetadataで事前選択し、基準profileだけから反復数を0.4秒目標・最大1000 passに校正。
同じpass数を凍結し、各条件1 warmup＋7 measured pairs、AB/BA交替で2系列を測定した。
各系列160/160プロセス成功、全80/80ペアのscoreが完全一致。失敗・partial・timeout・missing・
late-output・not-runは0。論理join数とsubtree hit数も全ペアで一致した。
これは配列計算を含まない固定率D=.02/T=.01/L=.3（DL T=0）の調停処理で、ML収束時間ではない。
DTLX対照はη=.3固定。主系列にη最適化は含めない。

{primary_table}

比は試作/基準の対応比の中央値。RSS旧/新は各版の別々の中央値で、対応RSS比そのものとは区別する。
8 DTL条件はsynthetic performance cellsであり独立な生物学的familyとしてCIを付けない。
外れ値を除外せず全反復を保存した。小規模条件は0.1秒程度で、OS雑音も残る。

## なぜ効果が限られたか

DTLでは既存のFキャッシュが共通部分木のjoin自体を既に省いている。
1000種/1000配列・4根の別profileはjoin1005件が旧/試作で同じで、転送先集計呼出しは
2061→2052と9回しか減らなかった。保存対象の大半は追加で使われず、保存コストが残る。
同条件のretained cacheは40,738,608→67,096,412 bytes、追い出し0→161件。
小cache条件でも格納entryと追い出しは変わるが、今回の論理join数増加は観測していない。

DTLX50種/100配列では、X1のraw B再結合で同じoperandを再利用する機会が多く、集計呼出しは
1890→702。確認wallは11.23%短縮した。ただしこの1つの固定η条件の改善であり、
全DTLXや大規模DTLXの完了推論へ外挿しない。GeneRaxの再利用方式がaioiのDTLにも
同じ効果を与える、という仮説は今回の範囲では支持されなかった。
profileは別の計時ON診断20/20プロセスであり、主測定の時間比へ混ぜていない。

## 完了CLIと検証

既存6条件の配列側controlは96/96プロセス成功、全48/48ペアで科学出力・木・trace・
探索/optimizer/cacheの作業量が一致した。wall比幾何平均は0.997929でspeed gate未達。
このcontrolはnone/DLモデルであり、DTLの効果の証拠としては用いない。
別途、既存standing内のfamily ID先頭2件・生成η=.3・100sitesをmetadataだけで選び、
DL/DTL/DTLXを各1warmup＋3反復で比較した。新規accuracy cohortではない。

{transfer_table}

transfer CLIは48/48成功、全24/24ペアで科学出力・木・trace・評価数が一致。
比較から除いたのはarguments、runtime秒/RSSと、追加保存で必ず変わる3種のcache容量計上値だけ。
元JSON・容量値は保持し、hit/entry/eviction/fit/searchなど他の項目は比較に残した。
最終dense照合は各runで維持した。
補助CLI harnessの初回は同名`run` moduleのimport先が衝突し、推論開始前に失敗した。
import順序を修正して全予定枠を実行し、初回logも保存した。測定行の失敗0とこの準備失敗を区別する。

隔離Release buildで通常のCTest entrypointは**78/78通過**。
新しいPython runtime依存は製品に加えていない。原本bundleの全22ファイルhashは不変。
今回はASan/UBSan、Linux/x86、全数学reference suite、最大規模ML収束、install/relocationを
新規実証していない。未採用prototypeであり性能優越性・新規精度改善を主張しない。

## 常設5手法

実prototype binaryで112入力/20family・全5手法を新規計時し、560/560成功、共通組112。
reuse/import0、partial/failed/timeout/missing/unavailable/late-output/cache-errorは全0。
各入力1反復、seed0、ML/JC、1 worker、共通60秒whole-command上限、native総評価500000、
100rounds/K24/SPR5。family内平均後、20familyを等重み集計する。
同じwall上限は、同じ消費時間・CPU・評価回数ではない。この表は未採用試作の回帰証拠であり、
現行既定コードの速度表への置き換えではない。過去のtimingを混ぜていない。

{five_table}

独立auditは全execution key/inventory/resource receipt、1120RF、224GeneRax契約、
336native schema/default ML/独立JC/最終dense照合を確認した。

## 再現と証拠

[プロトコルと再現手順](../benchmarks/recipient_means_cache_20261027/README.md) ·
[独立監査](validation/recipient-means-cache-20261027/audit.json) ·
[確認系列](validation/recipient-means-cache-20261027/confirmation-summary.json) ·
[5手法監査](validation/recipient-means-cache-20261027/five-audit.json) ·
[native CTest](validation/recipient-means-cache-20261027/native-ctest.log) ·
[隔離した試作差分](validation/recipient-means-cache-20261027/candidate.patch)。
全raw evidenceは`benchmarks/results/recipient-means-cache-20261027/`に保存。
主測定・診断・全CLI・5手法の各protocolにengine/library/input/command/environmentを記録した。
push・公開・branch変更は行っていない。
'''
(ROOT/'docs/recipient_means_cache_20261027.md').write_text(report)

def section(path,tag,body):
    path=ROOT/path;text=path.read_text();start=f'<!-- BEGIN {tag} -->';end=f'<!-- END {tag} -->'
    fragment=start+'\n'+body.rstrip()+'\n'+end+'\n\n'
    if start in text:
        a=text.index(start);b=text.index(end,a)+len(end)
        text=text[:a]+fragment.rstrip()+text[b:]
    else:text=fragment+text
    path.write_text(text)

section('docs/implementation_status.md','RECIPIENT MEANS CACHE 20261027',f'''## 転送先平均キャッシュの試作検証（2026-10-27、未採用）

M6の隔離実験。公開Inside形式・尤度・探索契約を保って数値ownerに転送先平均を遅延保存した。
DTL固定8条件のwall比幾何平均は初回{pilot['primary_DTL_wall_ratio']:.6f}、独立確認{confirm['primary_DTL_wall_ratio']:.6f}で3%改善基準未達。
1000種では4.24%遅延・RSS46.36→78.02MiB。DTLX50種/100配列固定η対照は11.23%短縮。
製品への採用なし。別チャットのη共通処理/キャッシュ検索変更は含まない。
固定320/320、6条件CLI96/96、DL/DTL/DTLX補助CLI48/48成功、全ペアの科学出力一致。
Release native78/78、全5手法560/560（112入力/20family、reuse0、失敗/部分/timeout/欠損0）、独立監査通過。
原本22ファイル不変。新規sanitizer/reference全体/Linux/最大規模ML/install試験は未実施。
[全条件・採否・限界](recipient_means_cache_20261027.md) · [監査](validation/recipient-means-cache-20261027/audit.json)。''')
section('docs/five_method_comparison.md','RECIPIENT MEANS CACHE 20261027','''## 転送先平均キャッシュの隔離試作（2026-10-27、未採用）

これは未採用prototypeの回帰比較であり、既定コードの最新速度への置き換えではない。
112入力/20family・全5手法560/560成功、共通組112、reuse/import0。
partial/failed/timeout/missing/unavailable/late-output/cache-errorは全0。
各入力1反復、ML/JC、seed0、1thread、共通60秒上限、native評価500000/100rounds/K24/SPR5。
family内平均後に20familyを等重み集計。同じwall上限は同じ消費時間・CPU・評価回数ではない。

'''+five_table+'''
固定DTLの独立確認では約1%短縮にとどまり、1000種で時間/RSSが増えたため採用しない。
[全条件・全ペア・採否](recipient_means_cache_20261027.md) ·
[実行protocol](validation/recipient-means-cache-20261027/five-protocol.json) ·
[独立監査](validation/recipient-means-cache-20261027/five-audit.json)。''')
shutil.copy2(BASE/'five/summary.json',EVIDENCE/'five-summary.json')
print('Rejected prototype evidence and scoped documentation updated')
