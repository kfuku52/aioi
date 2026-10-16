# 推定本体の辺尤度準備を高速化（2026-10-15）

代表履歴に続き、default traceback offのML推定本体を最適化した。
モデル・目的関数・収束条件・探索候補・短縮リスト・trial上限・独立最終検証は変えない。
変更前のcommit `9ffd98c`、実binary/coreを保存してから調査を始めた。
push・公開は行っていない。

## 実測したボトルネック

固定112入力の各DL/pure-X1/DTLX/MSC suiteから、500 sites・gene数最大・metadata ID順の
1入力を選び、DL/DTL/DTLXの12実行をprofileした。accuracyによる選択ではない。
枝長最適化はrun包括時間の45.0〜79.0%（12実行の中央値64.8%）、辺尤度準備は
19.7〜36.5%（中央値28.2%）。後者は前者の内側であり、足し合わせない。
DTL率/eta fitは1.5〜27.4%。profile hookの負荷を含む割合で、主速度比較には使わない。

20-gene/500-site DLのサンプリングでも、`log`、辺尤度計算、native partialの準備、
small malloc/freeが目立った。辺尤度の準備では、すでに完成した根側messageの4値を
site/categoryごとにheapへコピーし、site間で一定のcategory weightのlogを再計算していた。
枝長最適化は各辺でprofileのvector領域も作り直していた。

## 実装

- `src/sequence/likelihood.cpp`は、不変のmessageを組立て中だけ直接参照する。
  返すprofileのinside/outside/coefficients等は独立した所有データであり、backendの
  pointerを保存しない。full再計算経路は元の経路計算を維持する。
- `prepare_mixture`はcategoryごとの同じlibm `log(weight)`を一度だけ計算する。
  その後の加算・最大値・exp・summation順は元のまま。近似やfast-mathは導入しない。
- `SequenceLikelihood::prepare_edge_likelihood`で既存profileを上書きし、vector容量を
  再利用する。元のreturning APIは独立snapshotを返すwrapperとして維持した。
  `src/search/nni.cpp`の枝長最適化は一つのowned profileを各辺・sweepで再利用する。
  profile評価trial、Newton/Brent、境界試行、BEAGLE全体検証・採否は変更しない。
- full経路での上書きは古いmixture cacheを消去する。異なるbackend/category layoutへの
  buffer再利用、モデル更新・reroot/SPR/rollback、snapshotの独立性を検証する。

既存public methodの名前・signature、CLI、saved-run schema、error分類を保った。
既存の`set_substitution`がcategory数変更を拒否する契約も維持した。

実装commitは `c65b1873f4573b25c902959e105ddd3d3c9f8f8a`、変更後binary SHA-256は
`6358fb8615cebeba2b679d8184b28724c380506b588922623e2f002755ac15ac`。
変更前は `e35bd568c6dc04fb542fc3e63124d9c4935170d325d29e77ec4ef962a5b75e05`。

## 検証と途中案の扱い

最終Release native **30/30**。model test内の**86,493 checks**を含み、既存10,000
SPR/root/length/rollback操作でcached/full profileの値・係数・scaleをbit比較する。
追加テストはbuffer再利用時の全profile field、full/cached backend切替、category layoutの
縮小、保存snapshotの独立性、zero-weight/zero-probability mixtureを検証する。
ASan/UBSan対象**6/6**（復元・SPR stream・timing・timing CLI・model・analysis CLI）。
これは全sanitizer suiteの完遂ではない。LeakSanitizerはmacOS未対応で主張しない。

48条件の旧・新・trace CLIで、scores/model/search/solver/counter/parameter diagnosticsが
完全一致。48 Decimal80 wire再スコアと48 fixed-state復元も通過し、最大差は
3.552713678800501e-15。exact Fraction history/channel oracleは1500/1500、
最大log差8.881784197001252e-15。native build/runtimeにPython/Rust/nwkitを加えていない。

最初のpointer/logだけの4条件・各3組の開発測定では推定全体が約3〜7%短縮し、
科学的状態は一致した。最終速度評価はその測定を流用しない。
追加の全体postorder reserve案は、尤度を変えなかったがcache容量見積を24 bytes変えた。
既存の厳密比較を緩めず、この小さな案を撤回した。
初回の追加testはcategory数変更を既存setterに要求してunsupported契約に達したため、
同じ辺のsnapshotを使い、別backend間のlayout再利用を試す形へ修正した。
途中案のfull sanitizer実行は本タスクのprocess treeだけを停止し、最終ソースの対象6件を
再実行した。過去の他タスクの実行は変更・停止しない。
保存旧binaryのlibrary inventory照合には、実際の既存RPATHと同じlibへのtask-local linkを
用意した。binaryやlibrary byte列は変更せず、両版の全非system依存hashを記録した。

## 主測定の条件

`benchmarks/generax/inference_speed.py`で、既存112入力/20 familyからmetadata順の
最初の500-site入力を各family一つずつ固定する。全20入力にDL/DTL/DTLXを実行する。
同じDNA JC/NJ開始、初期率、origin/ascertainment、seed0、1 worker、SPR5、
共通wall上限60秒・aioi総trial上限500000。実際の全commandを保存する。
これは新cohortのaccuracy・生物学的優越性の実験ではない。

各入力・model・版に1 warmup、その後5組のbefore/after順を交替した直列測定。
主測定600プロセス、warmup120。opt-in profileはoffであり、process起動・入力・fit・
全探索・独立最終検証・診断・出力を含むwall/CPUと正確なwait4 peak RSSを測る。
実行前後にbinary/library hashを照合する。全statusを保持し、欠損・timeout・partialを
successへ変更しない。推定樹byte、探索trace byte、17科学的fieldを毎組照合する。

既存の別タスクの長時間ジョブを保全しているため無負荷ホストではない。
本タスクのbuild/test/profileは主測定と重ねない。family内の3model×5組をまとめ、
20 familyを等しく重み付けする。family bootstrap 5000回、seed2026101503の
探索的95%区間を付ける。全規模・全OS・全DNAモデルでの性能保証ではない。

## 確定した効果と5手法比較

主測定**600/600 success**、warmup**120/120 success**。partial/failed/timeout/missingは0。
**全300組で17科学的field・推定樹byte・探索trace byteが完全一致**した。
family geometric after/before wall比は**0.927329**、すなわち**7.27%時間短縮**。
探索的95% family bootstrap区間は0.922228〜0.932336（6.77〜7.78%短縮）。
対応wall比のmedianは0.925716、CPU比のmedianは0.928286。
同じ実評価数・停止状態・探索結果での計算量削減であり、探索予算を減らした結果ではない。

| model | 対応組 | 旧wall中央値 ms | 新wall中央値 ms | 対応比geometric mean | 時間短縮 |
|---|---:|---:|---:|---:|---:|
| aioi DL | 100 | 203.684 | 184.230 | 0.917737 | 8.23% |
| aioi DTL | 100 | 242.343 | 222.578 | 0.922203 | 7.78% |
| aioi DTLX | 100 | 621.456 | 576.568 | 0.942228 | 5.78% |

表の時間列は各版の100実行median、比は対応組のgeometric meanであり、時間列同士の
比ではない。peak RSSのafter/before比はmedian1.003、範囲0.909〜1.054。
一貫したmemory改善は確認していない。profile領域はその枝長最適化callの間保持する。
1000種/10000geneの完遂、他OS、GTR/HKYでの速度改善、全状況の速度保証は未検証。
GTR/Gamma/I・reroot/SPR等の数値回帰は上記native model testsの対象である。

独立監査は720出力のschema・command・trial上限・objective構成・科学的hash・
tree/trace hash・正確なpeak RSSを検証した。入力112件の原本hash inventoryを再照合し、
metadata選択・全非system library/binary hash・family集計とbootstrap区間も再計算した。

記録suite `benchmarks/generax/fair_inference_speed_20261015_suite.json`を使い、
同じ112入力・20 family・全5手法を新しいepochで実行した。
GeneRax DL/DTL、aioi DL/DTL/DTLXは**560/560 fresh success、再利用0**。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorはすべて0。
全560推定樹byte・accuracy指標、および全336 native科学的record・固定状態・探索traceが
前回と完全一致した。独立監査は560 inventory/command/RSS、1120 RF、336 schema/budget、
224 GeneRax model、5 family平均を検証した。

5手法の新時間は2026-10-15の観測で、旧時間をimportしていない。共通wall60秒と
native trial500000は、ツール間で等しい実消費時間・評価回数を意味しない。
速度効果の根拠は上記600件の交替測定であり、過去readoutとの単純な時間比ではない。
GeneRax履歴出力とaioi tracebackは測定時offのまま。生のjoint尤度をツール間の順位に
使わず、新cohortのaccuracy優越性は主張しない。[最新5手法readout](five_method_comparison.md)。

最終binary/source**62 hash**と原本bundle**21 SHA-256**を再照合した。
空の環境、`PATH=/nonexistent`でJC+G4/DTLX MLの80-search-trial試験がfeasibleな
exit6 budget_exhaustedを返した。Python/Rust/nwkit/compilerをruntimeで呼ばない。
このbounded smokeを全ML収束と呼ばない。最初のsmokeのrate-file path誤りは入力exit2で
拒否されたため、正しい保存fixture pathで別prefixへ再実行し、途中出力も保持した。

## 再現

```sh
PYTHONPATH=/path/to/dev/dependencies python benchmarks/generax/inference_speed.py \
  --source benchmarks/results/fair-history-speed-20261015 \
  --before /path/to/frozen/aioi-before --after build-dl-traceback-native/aioi \
  --directory /fresh/paired/evidence --repetitions 5
```

実測は `benchmarks/results/inference-speed-paired-20261015/` にprotocol・全出力・全測定を
保存する。初期案、失敗/中止した試験、sampling、旧core/binaryもtaskの
`validation/inference-speed-20261015/`に保持する。

証拠:
[主測定protocol](validation/inference-speed-20261015-paired-protocol.json)、
[主測定summary](validation/inference-speed-20261015-paired-summary.json)、
[全測定](validation/inference-speed-20261015-paired-results.json)、
[独立paired監査](validation/inference-speed-20261015-paired-audit.json)、
[source/binary](validation/inference-speed-20261015-source-freeze.json)、
[初期12 profile](validation/inference-speed-20261015-baseline-profiles.json)、
[Release](validation/inference-speed-20261015-native.log)、
[sanitizer](validation/inference-speed-20261015-sanitize.log)、
[48 CLI](validation/inference-speed-20261015-cli.json)、
[exact](validation/inference-speed-20261015-exact-final.json)、
[5手法独立監査](validation/inference-speed-20261015-five-method.json)、
[全560/336出力一致](validation/inference-speed-20261015-five-equality.json)、
[原本保全/runtime](validation/inference-speed-20261015-preservation-runtime.json)、
[他タスクの負荷](validation/inference-speed-20261015-concurrent-host-jobs.txt)。
main checkouts・以前の隔離worktree commit・測定・原本・配布物を保全した。
