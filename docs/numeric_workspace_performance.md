# 数値solverとrecipient集計のworkspace再利用（2026-10-16）

前段のDP frontier版7d2b66e/afa66を基準に、正のηで残っていた数値計算を最適化した。
固定2根の実ηprofileの前回診断では、排他的26.182秒のうちtree solve13.236秒、recipient
aggregation6.851秒、inside再帰5.890秒で、DP準備/根生成は各.006秒未満だった。
現在のfull ML c824を停止・再起動・差替えせず、別Release/ASan buildで検証する。

## 変更

- leaf/joinが作った右辺の所有権をsolverへ移し、同じbufferを解として返す。
  追加の右辺copyと結果のallocation/zero fillを省く。
- postorder後に使わないtotal-source scratchへ元の右辺を正確に連続コピーで退避する。
  数値エラーや例外時はRAIIで元のbufferを復元し、Neumann/LU fallbackへ同じ右辺を渡す。
  const入力の従来APIも維持する。次のsolveは全scratchを上書きし、warm startにしない。
- scalar solverのpostorder/preorderと返却doubleからの独立subtree/positive sibling集計・残差検査は
  元の順序で残す。各rowの式/演算順、最大残差/toleranceと最終uncached dense LU verifierを維持する。
- 大規模optimized joinの左右2入力のrecipient meansを隣接laneで同時集計し、immutableな種樹
  layoutを共有して走査する。各laneの加算・引算・除算・cancellation判定とpositive例外和は
  元のscalar順を保つ。初期化/小規模/legacy policy/referenceは従来のsingle-input経路を保つ。
  作業領域はbackendが所有して毎回上書きし、Contextのfork/countを借りる。
- 旧recipient call counterは入力数を保持し、新しいdtl_recipient_paired_callsで共有kernelの
  呼出数を別記する。logical calls=aggregation scopes+paired callsをnative試験で検査する。
  inclusiveは重複し得るので排他的時間で診断する。
- optimized recipient集計は、各親が必ず上書きする非root ancestor/incomparable scratchを
  毎回ゼロ化せずroot boundaryを明示的にゼロとする。meanも全rowへ結果かゼロを直接書く。
  cancellation判定、正の例外和、初期化・小規模の加算順と独立reference実装は変えない。

追加のretained数値cacheやmatrix係数の逆数近似、収束条件の緩和は入れない。
新しいAPIは失敗時の元RHS保持を契約とし、fallbackの生物学的モデルを変えない。

## 正確性と資源の診断

Release40/40（通常native35＋研究benchmark5）、最終ASan/UBSan35/35を通過した。
ASAN_OPTIONS=detect_leaks=0。macOSでLSanを通したとは扱わない。
7d2b66eのsolverをtests/reference/へ独立に凍結し、balancedは最大1000種、ladderは最大128種の
複数サイズ、ゼロ/負ゼロ、
符号付き/極小/極大RHS、反復、厳しい残差条件、非有限入力、不正toleranceを照合した。
新試験3,367 checks、306実残差failureで元RHSのbits復元を確認し、再試行の解もbit exact。
元のnative試験の独立dense LU/positive aggregation、率grid/境界、full lazy DP/根/NNI/SPR、
rate backend/traceback/JSON/progress等も通過した。

旧新48 CLI条件は17 field groupsを照合し、working-memory byte計上値だけを別記した。
48独立Decimal80 wire replay/48保存状態復元も通過（新binaryのtrace on/offを照合し、旧新は
別CLI照合で検査）。小さいwire fixtureを1万配列での全履歴検証とは呼ばない。
paired workspaceは71,151 checksで旧scalarのbits/例外counterと一致し、別のpositive oracleとも
照合。balanced最大1000種/ladder最大128種の複数サイズ、ゼロ/負ゼロ/極小/疎なmass、同じ入力2lane、反復と不正alias/
layoutを検査した。solverの作業領域は不変だが、paired集計はO(species nodes)のscratchを追加する。

別のallocation診断は1000種/1999nodes、同じ128 RHS solvesを計数した。
C++ global newを計数する開発用helperであり、診断の時間/RSSをprimary比較には使わない。
旧384 allocation/6,140,928 bytes、新128 allocation/2,046,976 bytes。
checksum10360012523844502915、solver working304,712 bytesは一致した。
元RHS作成を含む1 solveあたり3 allocation→1で、作業領域を追加する結果ではない。
process RSSや全推定の割当回数が3分の1になるとの主張ではない。

## 保存した初期案

最初の版991b858はallocation削減と残差走査の融合を試し、同じ8条件/3組の全数値が一致したが、
新/旧wall比中央値はηprofile1.0353、正η64根1.0340、NNI2561.0080、SPR2561.1089、
通常cache64根1.0807、η0全根1.0213などで、速度改善にならず採用しなかった。
全結果・binary/core/sourceをnumeric-workspace-20261016直下へ残す。
その後のpaired版c793c0bは単発のphase診断で改善したが、旧testの「1入力=1kernel scope」前提に
合わなかったため、入力数を変えずpaired counterを追加した最終版で再検証する。
数学的な不一致を許容した修正ではなく、初回の失敗logもv2/に保存する。

## 対応測定と5手法

同じ1000種/10000配列・JC100/quality/ratesの6hash、旧afa66と新759dda57のcore/header/libraryを凍結。
Darwin27.0.1(26A434)/M2Max/1worker。各条件3組を旧新serial交互に実行し、各processはfresh backendの
warmup1回＋measured1回。全48process success、24組でscore/η/評価数/出力された11 numeric-cache値がexact。
primary計時OFF、build/test/oracleは重ねない。c824 full ML＋finite samplerは停止・再起動せず継続。
共有host・単一のbalanced入力で、完全MLの速度比や一般的な生物学的精度の主張ではない。

以下は各3反復の中央値。DP秒はwarmup後の1回、process wall/CPU/RSSは入力とwarmupを含む
`time -l`全process値、RSSはwait4の厳密peak。通常はroot128/inside64MiB、大容量は7168/1024MiB。
対応比は各組で求めた新/旧wall比の中央値であり、時間の各中央値の比とは一致しない場合がある。

| 固定仕事 | DP秒 旧→新 | process wall秒 旧→新 | 対応wall比（新/旧） | process CPU秒 旧→新 | peak RSS MiB 旧→新 |
|---|---:|---:|---:|---:|---:|
| 2根の実η最適化 | 11.760→11.190 | 23.623→22.584 | 0.9560 | 23.59→22.53 | 1789.70→1786.62 |
| 64根 η=.3 大容量 | 1.312→1.194 | 2.734→2.505 | 0.9177 | 2.72→2.49 | 592.98→596.92 |
| NNI256 η=.3 大容量 | 2.683→2.429 | 5.530→4.967 | 0.8981 | 5.51→4.95 | 1079.31→1075.62 |
| SPR256 η=.3 大容量 | 2.622→2.435 | 5.383→4.956 | 0.9206 | 5.36→4.93 | 1080.89→1082.19 |
| 64根 η=.3 通常 | 17.021→15.672 | 33.867→31.158 | 0.9167 | 33.78→31.13 | 509.08→505.28 |
| 全19,997根 η0 大容量 | 3.376→3.119 | 6.842→6.431 | 0.8990 | 6.76→6.38 | 693.23→694.09 |
| NNI1,024 η0 大容量 | 1.124→1.024 | 2.363→2.157 | 0.9181 | 2.34→2.14 | 407.36→407.98 |
| SPR1,024 η0 大容量 | 1.108→0.993 | 2.332→2.112 | 0.9108 | 2.31→2.09 | 400.64→401.55 |

正ηのNNI256は旧5.498..5.554秒/新4.925..4.998秒、SPR256は旧5.362..5.461/新4.947..4.978秒で、
全3組とも短縮した。64根の通常/大容量でも全3組で短縮した。ηprofileは対応比中央値.9560だが、
新21.870..24.109秒/旧23.540..23.644秒と揺れ、1組は逆転した。ηprofileの安定した速度倍率は
この3反復だけでは確定しない。η0 controlも改善したが、全根はbefore/after双方のばらつきがある。

全8条件のbackend working-memory計上値はpaired scratchにより各96,496bytes（約94.23KiB）増えた。
これは追加の数値cacheではなくO(species nodes)の作業領域。rate-backendのaccountingにも含める。
小規模backendにもunique_ptr分の8bytesが増え、3 retired-entry peakが24bytes増える条件がある。
元のroot/inside cache上限とretired rate-backend4MiB accounting上限は維持し、RSS上限とは呼ばない。
RSS中央値は概ね同等で、64根大容量など数MiB増の条件もある。owned scratch増加とallocator/同時負荷等
を区別し、RSS差のすべてをscratchで説明したり、リーク解消や大幅なRSS削減と主張したりしない。

## 別実行の計時内訳とcounter監査

warmup1＋measured1のall-generation排他的wall時間。計時有効のためprimary速度比には使わない。
全4組でscore/評価数/numeric-cache値に加え、旧版に存在したtiming countersがすべてexact。
新paired-call counterをlogical input数と実kernel scopesに照合し、全phase排他的時間の分割も監査した。

| 条件 | recipient集計 秒 旧→新 | tree solve 秒 旧→新 | inside再帰 秒 旧→新 |
|---|---:|---:|---:|
| 2根 実ηprofile | 6.318→4.108 | 12.036→11.871 | 5.153→5.121 |
| NNI256 η=.3 | 1.480→0.929 | 2.813→2.696 | 1.120→1.133 |
| SPR256 η=.3 | 1.421→0.940 | 2.779→2.709 | 1.112→1.150 |
| 根1,024 η0 | 0.178→0.119 | 0.390→0.389 | 0.198→0.194 |

recipient集計は約34..37%短縮した。tree solveは小さな差にとどまり、RHS allocation削減をそのまま
solver速度倍率とは呼ばない。正ηで最大の残る数値コストはtree solve。full MLのCPU割合ではない。
M2Maxの実objectにfadd.2dを確認した。portable C++の独立laneが自動vectorizeされ、横方向の和はない。

## 実CLIと5手法

同じ6入力、固定率/η、branch optimization off/SPR5/K24、大容量cacheで、旧新各1回を照合した。
反復した速度比較ではなくintegration検証。全6実行はfeasible/exit6/partialでmax-evaluations停止。

| 固定条件 | 評価数 | 根候補数（試行） | objective（旧新exact） |
|---|---:|---:|---:|
| eta0-fixed-roots-nni-spr | 25000 | 0 | -527818.975299793994 |
| eta0-all-roots-nni-spr | 45000 | 19997 | -527818.975299793994 |
| positive-eta-all-roots-prefix | 64 | 64 | -523947.656636959640 |

全17 field groups/樹/探索traceがexact。全6件でfresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums
による独立最終検証を確認した。現在のMLとは別条件で、上限停止を完全収束とは呼ばない。

実最終binaryでstanding five-methodを更新。112入力/20family、560/560 success、aioi336 fresh/
GeneRax224 exact reused。全accuracy/尤度/探索/樹/trace/counterが旧afa66と一致し、workspace byte
計上値だけを別記した。大規模panelはGeneRax DL/DTL timeout、aioi DL/DTL/DTLX partial、共通0/1。
両panelの独立inventory/RSS/command/schema/budget/RF監査を通過した。
全5手法の個別値・母数・限界・正確な再利用条件と測定日付は[readout](five_method_comparison.md)を参照。

## 保存証拠と再現

最終binary SHA-256:
`759dda57b666f7cdc531a1bcf9e77f18bb9a6706e41698c43313959381857b56`。
[集約証拠](validation/numeric-workspace-20261016.json)へsource/core/binary/library/header/入力hashと
実測・検証を記録する。raw rootは
`/opt/benchmark/user/worktrees/snapshot/validation/full10k-ml-20261015/numeric-workspace-20261016/`。
beforeはafa66、afterは不採用の初版、after-v2は計時counter修正前、after-v3/v3が採用版の凍結source/
実行証拠。原本21file/元6入力/実行中c824と旧binary/core/libraryはhash不変。動作中のMLを止めない。

採用版の実build/testはbuild-numeric-workspace-native（Release、reference OFF、benchmark ON）と
build-numeric-workspace-sanitize（RelWithDebInfo、reference OFF、ASan/UBSan ON）で行った。
BEAGLEは既存615c85312953c7febffc0d79b213d060e5302412を使う。primaryは
v3/primary.py/protocol/results/summary、profileとlarge-cli、five-*-exact/audit、measurement-auditを区別する。
固定仕事のCMake helper引数は[前段の再現手順](dp_reuse_performance.md)と同じ。凍結旧coreには
同時点の旧headersを使う。TimingSessionのcounter配列も増えており、新headerと旧coreを混ぜない。


## 限界と継続中のML

同じ1000種・10000配列の合成balanced入力に対する固定仕事と上限付きintegrationを使う。
性能を別の樹形、完全MLのwall/RSSや収束時刻へ一般化しない。現在のfull MLは元c824と元libraryで
継続し、今回のbinaryはその進行中実行へ適用しない。最終MLの完全収束と実際の推定状態による
独立再スコアは継続課題である。root7168/inside1024MiBはcache accountingでRSS上限ではない。
通常root128/inside64MiBも維持する。既存作業/原本/履歴を保存し、push・公開・新規remoteは行わない。
