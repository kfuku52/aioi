"""Record the measured decision without changing the active native implementation."""
from pathlib import Path
import shutil
import statistics
from run import ROOT,HERE,BASE,f
D=ROOT/'docs/validation/recurrence-fastpaths-20261027'
a=f.read(D/'audit.json');assert a['status']=='audit-passed'
assert not a['eligible_for_adoption'],'Passing candidate must be adopted and live-source verification recorded first'
fixed=[f.read(D/('abcd4-'+s+'-summary.json')) for s in ['pilot','confirmation']]
cli=[f.read(D/('final-cli-long-'+s+'-summary.json')) for s in ['pilot','confirmation']]
five=f.read(D/'five-summary.json')
individual='| 専用経路 | 固定計算 wall比：初回 / 確認 | 対象条件の短縮 |\n|---|---:|---:|\n'
for key,label in [('a','T=0で転送先集計を省略'),('b','η=0で単項の再コピー・再正規化を省略'),('d','全終端ρ=1で生物学的絶滅確率を再利用')]:
    x,y=[f.read(D/(key+'-'+s+'-summary.json'))['target_wall_ratio'] for s in ['pilot','confirmation']]
    individual+=f'| {label} | {x:.6f} / {y:.6f} | {100*(1-y):.2f}% |\n'
final_table='| 全体比較の入力 | 手法 | 確認wall秒 基準→試作 | wall比 初回 / 確認 | 確認peak MiB 基準→試作 | 一致測定ペア 初回 / 確認 |\n|---|---|---:|---:|---:|---:|\n'
rows=f.read(BASE/'final-cli-long-confirmation/attempts.json')
for x,y in zip(cli[0]['cells'],cli[1]['cells']):
    rr=[r for r in rows if not r['warmup'] and r['dataset']==y['dataset'] and r['method']==y['method']]
    def median(v,key):return statistics.median(r['measurement'][key] for r in rr if r['variant']==v)
    walls=[median(v,'wall_seconds') for v in ['baseline','abcd4']];rss=[median(v,'process_peak_rss_bytes')/1048576 for v in ['baseline','abcd4']]
    final_table+=f"| {y['dataset']} | {y['method']} | {walls[0]:.4f} → {walls[1]:.4f} | {x['wall_seconds_ratio']:.4f} / {y['wall_seconds_ratio']:.4f} | {rss[0]:.2f} → {rss[1]:.2f} | {x['exact']}/{x['pairs']} / {y['exact']}/{y['pairs']} |\n"
five_table='| 手法 | 成功/予定 | normalized unrooted RF | family平均wall秒 | family平均peak MiB |\n|---|---:|---:|---:|---:|\n'
for r in five['methods']:
    five_table+=f"| {r['method']} | {r['statuses'].get('success',0)}/{r['runs']} | {r['unrooted_rf_normalized']:.6f} | {r['wall_seconds']:.4f} | {r['process_peak_rss_bytes']/1048576:.2f} |\n"
failed=[]
for p in sorted(D.glob('*-summary.json')):
    s=f.read(p)
    if s.get('gate') is False:failed.append(p.name.removesuffix('-summary.json'))
ratios=[s['aggregate_wall_ratio'] for s in cli]
report=f'''# 調停再帰の専用経路と複数右辺の高速化検証（2026-10-27）

**4案を隔離したC++20実装へ組み込み検証したが、既定コードへの採用は見送った。**
最終通常Releaseバイナリの完了推論15条件で、対応wall比の幾何平均は
初回 **{ratios[0]:.6f}**、独立確認 **{ratios[1]:.6f}**（試作/基準）。
両系列で3%以上の改善、各条件のwall増加5%以内、RSS増加10%以内を満たす採用基準を通過しなかった。
完了推論gateは初回{cli[0]['gate']}、確認{cli[1]['gate']}。初回AA・DLはwall比1.054699で5%退行上限も超えた。
固定した部分処理では改善するが、配列計算・探索・最適化を含む全体で採用基準を両系列とも満たすには至らなかった。
現行製品へ未検証の高速化を入れず、試作差分・再現スクリプト・全試行を保存した。
これは凍結した未コミット作業状態との比較であり、公開版間の比較ではない。

## 実装と別チャットとの範囲

Aは正確にT=0の最適化joinだけで転送先平均を省く。T微分と独立dense参照は維持する。
Bは正確にη=0の単項をmoveし、raw BとFの所有者・token発行順・cache key・作業量counterを保つ。
小さな正ηを0へ丸めない。Dは未対応配列の種も含む**全終端のρが正確に1**のときだけ、
同じ境界条件の絶滅確率を再利用する。部分検出と独立dense計算は省略しない。

Cは構造化tree solverの独立右辺を最大8本まとめる。各laneの演算順、元double右辺を使う
残差、norm、tolerance、受理/棄却を保つ。X1では独立raw joinのみを最大5個の一時領域へ
先行計算し、cache副作用・LRU・tokenは元の順に処理する。依存する外側joinは先行しない。
owned RHS版は失敗時に元の値を復元して元と同じsolver chainへ渡す。
scalar経路を別に保ち、batch workspaceはdeep-copy可能な遅延所有者とし未使用時の確保を避けた。

「aioi DTLXの高速化は可能？」のη試行の木構造検査省略、cache検索方式、cache容量比較は扱わない。
同チャットが所有するcache割当失敗の修正は今回の基準にも含まれる。
以前の転送先平均cache試作も今回の4案に混ぜていない。
公開API/出力schema/モデル/探索順/停止条件/資源既定値は変更しない。

## 部分処理の比較

20条件を8〜1000種、balanced/comb、root/NNI/SPR、cold/warm、η=0/正、T=0/正、
ρ=1/部分検出/1直前で登録した。pass数はbaselineだけから約0.25秒目標・最大20000で校正し固定。
1000種セルは128配列の固定計算であり、1万配列のML収束試験ではない。
1 warmup＋7 AB/BA交替測定ペアを使用。A/B/Dの専用実装はいずれも独立2系列の固定計算gateを通った。

{individual}

上の短縮は対象セルの固定再帰/初期化であり、MLコマンド全体の改善率ではない。
4案の最終組合せは固定20条件で初回target wall比{fixed[0]['target_wall_ratio']:.6f}、
確認{fixed[1]['target_wall_ratio']:.6f}、gateはそれぞれ{fixed[0]['gate']}/{fixed[1]['gate']}。
最初のCカーネルは予約済みscalar出力を対照とし、独立厳密照合に通った後だけ計時した。
C1 fair pilotとC2 owned版は別executionで、後者の6セル内部時間比は
{', '.join(f'{v["inner_ratio"]:.3f}' for v in f.read(D/'c-owned-fair-summary.json')['cells'].values())}。
owned版の50種4右辺balancedではほぼ改善せず、1000種ではprocess RSSが約13〜14%増えた。
これらは過去の試作kernelの結果で、最終v4 binaryの時間として再利用していない。
C追加効果の32種16配列派生入力はperformance controlのみ。新しいaccuracy cohortではない。

## 完了推論の最終比較

既存DNA4familyとAA8/LG+G4+Iの各DL/DTL/DTLX、合計15条件を固定。
元の7ペア測定で短いコマンドの雑音が見られたため、**baseline時間だけ**で事前に決めた
追加規則に従い、0.25秒未満の6セルは35測定ペア、それ以外9セルは7ペアとした。
入力/手法/3%改善・5%退行・10%RSS基準は変更せず、独立2系列を実行した。
各系列1warmup付き576/576プロセス成功、科学的出力・木・trace・評価数など全288/288ペア一致。
外れ値を削除せず、旧epochの失敗も保持した。

{final_table}

wall比は対応比の中央値。wall秒とRSSの旧/新は各版の別々の中央値。
比較から除く項目はarguments、実時間/RSS、事前登録した3種類のcache容量計上値だけ。
cache hit/entry/eviction、探索・最適化作業量、科学値の差は許容していない。
元JSONと容量値は保存し、各runの最終dense照合も維持した。
failed/partial/timeout/missing/unavailable/late-output/cache-error/not-runは最終2系列ですべて0。
旧ABD完了CLIはwall比0.973203、Cの初回追加効果は3手法平均0.996590（DTLX単独0.976433）で
3%改善基準に届かなかった。後続改訂の失敗を含む全gate不通過seriesは
`{', '.join(failed)}`。条件を選び直して成功扱いにしていない。

## 正しさとビルド

最終v4は通常CMake Release buildを使用し、**native＋reference CTest85/85**、
ASan/UBSan native **73/73**通過（Debug -O1、detect_leaks=0、error時停止）。新境界テストはT=0/1e-12、η=0/最小正値/正値/1、
ρ=1/1直前/部分検出、未観測の種、cache容量0/小/通常、率変更、root再利用、T微分を含む。
複数右辺はsigned/extreme/nonfinite、near-critical、1/4/8右辺、4段階toleranceについて
scalarとの返却bit・残差受理・入力非変更・失敗復元・copy/move所有権を照合した。
最終実装は78,132double-bit transcriptと1008小規模独立dense照合が基準と完全一致。
最初のC1 strict corpusも1,559,858 recordsの完全一致後に計時した。

初回Releaseの82/85から、未使用batch metadataによるscalar retained bytes増加を遅延確保で修正。
隔離sourceへの原本bundle複製漏れを補い、T=0微分のテストをbaselineでも誤差が出る
1次片側差分から、2つの刻み幅の2次片側差分へ修正した。残差基準は緩めていない。
追加copyテストの無条件受理仮定による失敗も保存し、そのuniform RHSを全scalar/batch比較へ追加した。
全失敗logと旧source/testを保持する。ダウンロード原本22ファイルのhashは不変。
製品にPython/Rust/nwkit依存を追加していない。

## 常設5手法の更新

最終v4の実バイナリで112入力/20family/全5手法を新規実行し、560/560成功、共通組112、
reuse/import0。partial/failed/timeout/missing/unavailable/late-output/cache-errorはすべて0。
各入力1反復、seed0、ML/JC、1thread、共通whole-command wall上限60秒、
native総評価500000、100rounds/K24/SPR5。family内平均後に20familyを等重み集計した。
同じwall上限は同じ消費時間・CPU・評価数を意味しない。これは未採用試作の回帰証拠であり、
現行既定コードの性能表への置換でも、新規データへの精度向上の証明でもない。

{five_table}

独立auditでexecution key/inventory/resource receipt、1120RF、224GeneRax契約、
336native schema/ML/JC/最終DTLを再検証した。過去の計時を混ぜていない。
共有M2 Max/macOS arm64/Release/C++20でbuild/test/timingを共通2ロックにより直列化した。
別の1000種10000配列推論約1CPUを保持しており無負荷hostではない。
Linux/x86、最大規模10000配列のML完遂、配布物install/relocationは今回新規実証していない。

[監査](validation/recurrence-fastpaths-20261027/audit.json) ·
[全体初回](validation/recurrence-fastpaths-20261027/final-cli-long-pilot-summary.json) ·
[全体確認](validation/recurrence-fastpaths-20261027/final-cli-long-confirmation-summary.json) ·
[試作差分](validation/recurrence-fastpaths-20261027/prototype.patch) ·
[常設5手法監査](validation/recurrence-fastpaths-20261027/five-audit.json) ·
[再現スクリプト](../benchmarks/recurrence_fastpaths_20261027/README.md)。
'''
(ROOT/'docs/recurrence_fastpaths_20261027.md').write_text(report)
def append(path,text):
    marker='RECURRENCE FASTPATHS 20261027';p=ROOT/path
    assert '<!-- BEGIN '+marker+' -->' not in p.read_text(),'Already recorded; update only the owned section'
    with p.open('a') as out:out.write('\n<!-- BEGIN '+marker+' -->\n'+text+'\n<!-- END '+marker+' -->\n')
append('docs/implementation_status.md',f'''## 調停再帰4案の実装・検証（2026-10-27、未採用）

正確なT=0/η=0/全ρ=1の専用経路と、独立raw joinの複数右辺solverを隔離実装。
最終通常Releaseのnative＋reference85/85、ASan/UBSan73/73、bit transcript78132と
小規模dense1008が基準と一致した。完了推論15条件の独立2系列は各576/576成功・288/288ペア一致。
全体wall比{ratios[0]:.6f}/{ratios[1]:.6f}で採用gateを通過せず、既定製品ソースへ採用しない。
常設112入力/20family/全5手法は最終試作binaryで560/560成功、reuse/import0。
原本bundle22hash不変。最大10000配列ML完遂・Linux/x86・install検証は今回未実施。
[全結果・失敗・限界](recurrence_fastpaths_20261027.md) · [監査](validation/recurrence-fastpaths-20261027/audit.json)。''')
append('docs/five_method_comparison.md','''## 調停再帰4案の最終隔離試作（2026-10-27、未採用）

112入力/20family/all-five、1反復/seed0/ML/JC/1thread、共通60秒whole-command上限、
native500000評価/100rounds/K24/SPR5。最終通常Release試作で560/560成功、共通組112、
reuse/import0。failed/partial/timeout/missing/unavailable/late-output/cache-errorは全0。
全体速度の採用gateを通過しなかった未採用試作の回帰表であり、既定版の速度表を置き換えない。
family内平均後に20familyを等重み集計。同じwall上限は同じ消費時間や評価数ではない。

'''+five_table+'''
[結果・全体性能](recurrence_fastpaths_20261027.md) ·
[実行protocol](validation/recurrence-fastpaths-20261027/five-protocol.json) ·
[独立監査](validation/recurrence-fastpaths-20261027/five-audit.json)。''')
print('Report and scoped append-only documentation saved',flush=True)
