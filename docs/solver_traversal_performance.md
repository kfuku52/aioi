# Structured solverの走査と作業領域（2026-10-16）

前回のowned RHS/paired recipient版759dda57（local commit2b31e14）を基準に、
残っていたstructured tree solveを最適化した。予備的な実入力2根ηprofileでは、
tree solveが排他的11.73秒を占め、recipient集計を最適化した後も最大の数値コストだった。
現在のfull MLは凍結c824のまま継続し、停止・再起動・library差替えは行わない。
自動継続はユーザーの依頼により削除済みで、今回の手動作業から再作成しない。

## 実装と数値契約

- 種樹の接続・二分岐・係数・process certificateの検査は元のchecked postorderで実行する。
  構築後はleaf IDとpostorderのinternal fork（id/left/right）だけを保持する。
  constructor専用のorder/child配列を破棄し、繰り返しRHS処理のleaf判定と参照を減らす。
- 独立なleaf rowを先に処理し、内部rowは元のpostorder/preorder依存順を保つ。
  各rowの加算・乗算・除算の順序を変えず、左右の部分木和の加算順も維持する。
  finite判定とnorm/residualのmaxはrowをまたぐ和ではなく、全rowを同じ条件で検査する。
- factorization終了後に不変の`1+sibling_gain`を同じlong double精度で一度だけ丸めて保持し、
  RHSごとの同じ加算を省く。係数の逆数近似や浮動小数点の再結合は導入しない。
- solution pass後に使わないnode-source/left-sourceをsubtree/incomparableの作業領域へ転用する。
  返却doubleをコピーし、positive sibling sumsを新しく求める。消去中のincoming値を
  残差検査へ流用しない。元RHSのsnapshot、失敗時の復元、Neumann/LU fallbackとtoleranceを維持する。
- 次のRHSでは全leaf/internal rowを上書きし、root境界を明示的にゼロへ戻す。
  warm start、scoreの近似、候補/採否/停止条件の変更はない。

## 検証範囲

通常native buildにPython/Rust/nwkitは不要。別のRelease（reference OFF、benchmark ON）と
ASan/UBSan（reference OFF、benchmark OFF、detect_leaks=0）で確認し、LSanの成功とは呼ばない。
凍結した独立legacy solver、dense LU、positive sums、率grid、lazy DP、根/NNI/SPR、JSON/progress
の既存試験を使う。追加のworkspace試験はbalanced/ladderの複数サイズを最大1000種まで、
通常/反転node ID、符号付き/極小/極大/非有限RHS、厳しい残差条件、失敗後の再試行を検査する。

最初の1000種ladder fixtureは既存Newick深さ512の制限に触れたため、native Treeのparent/childを
直接構築する形に修正した。parserの制限を緩めず、nativeの深い樹の検証とCLIの入力許容を区別する。
その失敗log/sourceをv1へ保全した。v2は不変係数加算の移動前、v3が最終検証・実測対象である。

## 測定条件と証拠

同じ固定1000種/10000遺伝子・JC100/quality/ratesの6入力hashを使う。8条件を各3組、旧新serial交互、
各processはfresh backendのwarmup1＋measured1。primaryはprofiling OFFとし、build/test/oracleを
重ねない。現c824 full MLとfinite samplerが継続する共有hostであることを記録する。
Darwin27.0.1(26A434)/Apple M2Max、arm64/1worker、Release -O3 -DNDEBUGを使う。
BEAGLEは既存の615c85312953c7febffc0d79b213d060e5302412を固定し、旧新版の実library hashも保存する。
process wall/CPUとwait4 peak RSSは入力とwarmupを含み、warmup後のDP時間と区別する。
主測定の対象はreconciliation候補DP・実ηprofile・入力検査である。配列尤度・枝長・DTL率の
推定を含む完全MLの速度は未測定で、両新版は同じproducer-certified viewを使う。
全サイズの実CLIは上限付きintegrationであり、完全収束や反復した速度測定とは呼ばない。

原本21ファイル、前版binary/core/header/library、実行中c824とそのlibraryを保存する。
新しい数値cacheは追加しない。root128/inside64MiBの既定値、大容量7168/1024MiB、rate-backend
accounting上限は維持し、これらをRSS上限と呼ばない。solverのretained bytes減少とprocess RSSの
変化を区別し、完全MLの速度比・最終RSS・収束時刻を固定仕事から外挿しない。

raw root:
`/opt/benchmark/user/worktrees/snapshot/validation/full10k-ml-20261015/solver-traversal-20261016/`。
beforeは凍結759dda57、after-v1/v2は中間、after-v3/v3が最終source/core/binaryと測定の保存先。
baseline旧coreでhelperを再compileする場合はbefore-headers/includeを使い、現行headerと混ぜない。
build-solver-traversal-native/build-solver-traversal-sanitizeで検証した。

実行コマンド（cmake/ctestは
`/opt/benchmark/user/worktrees/snapshot/venv/lib/python3.14/site-packages/cmake/data/bin/`
の実体を使用。以下は短縮表記）：

```sh
cmake -S . -B build-solver-traversal-native -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412 -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DBUILD_TESTING=ON
cmake --build build-solver-traversal-native -j 4
ctest --test-dir build-solver-traversal-native --output-on-failure
cmake -S . -B build-solver-traversal-sanitize -DCMAKE_BUILD_TYPE=RelWithDebInfo -DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412 -DAIOI_BUILD_BENCHMARKS=OFF -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON -DBUILD_TESTING=ON
cmake --build build-solver-traversal-sanitize -j 4
ASAN_OPTIONS=detect_leaks=0 ctest --test-dir build-solver-traversal-sanitize --output-on-failure
```

実ログはv3/build.log・native.log・sanitize-build.log・sanitize.log、CLI/oracleはv3/correctness.pyと
cli-summary/oracle-summary、主測定はv3/primary.py/protocol/results/summary、別計時はprofile、
上限付きintegrationはlarge_cli、独立再構成はaudit.py/measurement-auditへ保存する。
5手法の完全な実コマンドはv3/five-standing-command.json・five-scale-command.jsonにあり、
`benchmarks/generax/fair_compare.py --aioi <after-v3/aioi> --suite <今回suite> --directory <保存先> --cache <既存cache> --no-import`
を実行した。新規suiteはfair_solver_traversal_20261016_suite.jsonと同scale版である。

5手法はGeneRax DL/DTLとaioi DL/DTL/DTLXを全入力で測る。exact execution keyと全output inventoryを
確認したGeneRaxの旧測定だけを再利用し、nativeは実新版を使う。全status/母数/上限/測定日を
[比較readout](five_method_comparison.md)へ記録する。共有wall上限は同じ実消費時間や評価回数ではない。
完全MLの完了と実際の最終樹/率/η/qualityによる独立再スコアは別の継続課題である。

## 最終版の実測と試験結果

最終binary SHA-256: `ed7472df0639af44a667147c45752fe25119bd780e90a4ebc8a3f4deb629e363`。
Release40/40（通常native35＋研究benchmark5）、ASan/UBSan35/35、旧新48 CLIの816 field groupsと
48 Decimal80 replay/48保存状態復元を通過。独立wire誤差の最大は3.552713678800501e-15。
workspace試験7226 checks、665実残差failureの元RHS bits復元と再試行も通過した。

各3反復の中央値。DPはwarmup後の1回、process wall/CPU/RSSは入力とwarmupを含む。
対応wall比は各組の新/旧比の中央値であり、個別の時間中央値の比とは異なり得る。

| 固定仕事 | DP秒 旧→新 | process wall秒 旧→新 | 対応wall比 | process CPU秒 旧→新 | peak RSS MiB 旧→新 |
|---|---:|---:|---:|---:|---:|
| roots2-eta-profile-8g | 10.771→9.868 | 21.402→19.863 | 0.9281 | 21.36→19.83 | 1791.95→1790.42 |
| roots64-positive-8g | 1.192→1.100 | 2.494→2.342 | 0.9401 | 2.47→2.32 | 594.02→591.77 |
| nni256-positive-8g | 2.442→2.285 | 5.021→4.715 | 0.9382 | 5.00→4.70 | 1078.84→1079.86 |
| spr256-positive-8g | 2.411→2.235 | 4.944→4.593 | 0.9314 | 4.93→4.57 | 1082.14→1081.72 |
| roots64-positive-default | 15.286→14.076 | 30.595→28.090 | 0.9212 | 30.58→28.06 | 509.53→507.28 |
| roots-all-eta0-8g | 2.811→2.667 | 5.784→5.468 | 0.9475 | 5.75→5.44 | 694.78→693.89 |
| nni1024-eta0-8g | 0.955→0.896 | 1.999→1.889 | 0.9391 | 1.98→1.87 | 407.77→402.12 |
| spr1024-eta0-8g | 0.932→0.877 | 1.984→1.847 | 0.9313 | 1.96→1.83 | 403.27→395.70 |

この測定では全24対応組でwallが短縮した。2根ηprofileの旧21.292..23.839秒/新19.853..20.174秒は
旧1回のばらつきが大きい。NNI256 η=.3は旧4.992..5.063秒/新4.681..4.750秒、
SPR256 η=.3は旧4.930..5.151秒/新4.572..4.605秒。各3組・単一合成入力/共有hostの結果であり、
普遍的な速度倍率や完全MLの短縮率には一般化しない。RSS中央値は約1MiB増〜約8MiB減で、
solverの48,448bytes削減をそのままprocess RSS差の原因と断定しない。

全48process success/24組でscore/η/評価数/numeric-cache値がexact。独立auditはcommand/input/helper/
core/library、time -l peak RSS/CPU、phase排他的分割と既存counterの一致を再構成した。

| 別計時の条件 | tree solve秒 旧→新 | recipient秒 旧→新 | inside再帰秒 旧→新 |
|---|---:|---:|---:|
| roots η=profile | 11.791→10.473 | 4.122→4.111 | 5.114→4.910 |
| nni η=0.3 | 2.708→2.381 | 0.939→0.932 | 1.146→1.122 |
| spr η=0.3 | 2.694→2.429 | 0.908→0.946 | 1.112→1.124 |
| roots η=0 | 0.385→0.389 | 0.116→0.115 | 0.188→0.181 |

この内訳は計時ONの別実行でありprimary速度比へ混ぜない。全4組で既存timing countersもexact。
1000種/1999nodes・128 solvesのallocation診断では双方128 allocation/2046976 bytes、checksum
10360012523844502915が一致。solver retained working bytesは304712→256264（48448 bytes、15.90%減）。
solverの割当削減は前段で済んでおり、今回さらに3分の1へ減ったとは呼ばない。constructorの一時
layoutやprocess RSSとは別の値である。backend accounting減少量も各固定仕事で48448 bytesを確認する。

全サイズ6 CLIはすべてfeasible/exit6 partial/max-evaluationsで、旧新の尤度/樹/探索traceがexact。
全件fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sumsの独立最終検証を通過した。
standing560/560 success（336 fresh native/224 exact GeneRax reuse）、scale2 timeout/3 partialを保持。
48 CLI、standing336 native、scale3 nativeでは許容候補として別記したrate-cache peak byte計上値も
全件一致しており、このfieldの差を理由に科学出力の差を除外した事例はない。
独立five-method監査も通過した。完全MLの収束、一般的なaccuracyや全推定の速度倍率は未確認。

[集約証拠](validation/solver-traversal-20261016.json)と[全5手法のreadout](five_method_comparison.md)を参照。
