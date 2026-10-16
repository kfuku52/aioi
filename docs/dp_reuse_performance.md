# 候補間・根間のDP再利用（2026-10-16）

NNI/SPR/根候補の生成器が、変更したnodeとその祖先を順序付きfrontierとして提供する。
大規模なlazy DTL evaluatorは、連続した同じ生成器のviewと同一viewでのη再評価に限り、
そのfrontierからinside-planを更新する。数値DPの式、加算順、shape token生成順、数値cacheの
key・eviction・GC頻度、評価予算、近傍順序、採択基準を維持する。

viewは借用で、生成器のnext・move・破棄により失効する。利用者はfrontierを自作できない。
初回、生成器の切替、飛ばしたrevision、任意の公開Tree評価は従来の検査経路を使う。
例外時には認証状態を捨てる。公開Treeのtip変更や不正mappingを差分更新で見逃さない。

根候補は初回だけ全体を向き付け、それ以降は旧根までの経路だけを反転する。
元の隣接順・枝長から復元し、浮動小数の逆演算を使わない。SPRの同型重複排除に使う
shapeも変更祖先だけを同じpostorderで更新する。評価ごとのmemo領域は再利用し、
訪問したownerだけをreturn/unwind時に解放する。数値DP値を新たに保持するcacheではない。
frontierのscratchはnode数に比例して制限し、重複でskipした候補の数に比例して増やさない。

現行full MLは凍結c824のまま継続する。新しいRelease/ASan buildと保存binaryで検証・測定し、
その実行binary・libraryを置き換えない。通常root128/inside64MiB、実MLのroot7168/inside1024MiBを
変更しない。cache計上上限とprocess RSSは異なる。

## 検証と測定

固定1000種/10000配列・JC100・元のquality/rates/mappingの6hashを維持した。
旧c824と新afa66のbinary/core/header/libraryを凍結し、同じC++仕事をそれぞれへlinkした。
Darwin27.0.1(26A434)/M2Max、1worker。各条件3組のserial交互順序、各processでfresh backendの
warmup1回＋measured1回、primary計時OFF。現c824 full ML＋finite samplerは停止・再起動せず継続した。
build/test/oracleは主測定と重ねていない。共有hostの観測であり、完全MLの因果的な速度比ではない。

全8条件48processがsuccess。24組の全score・η・評価数・全numeric cache countersがexact。
以下は3反復の中央値。DP秒はwarmup後の固定仕事1回、process wall/CPU/RSSは入力とwarmupを含む
`/usr/bin/time -l`の全process測定（RSSはwait4の厳密peak）。8GiB目安を省略した行も7168/1024MiB。

| 固定仕事 | DP秒 旧→新 | process wall秒 旧→新 | 対応wall比中央値（新/旧） | process CPU秒 旧→新 | peak RSS MiB 旧→新 |
|---|---:|---:|---:|---:|---:|
| 全19,997根 η=0（128/64MiB） | 16.921→5.418 | 33.989→11.019 | 0.3242 | 33.64→10.77 | 221.41→217.17 |
| 全19,997根 η=0（7168/1024MiB） | 13.400→3.203 | 26.874→6.566 | 0.2423 | 26.82→6.53 | 696.00→693.05 |
| NNI1,024 η=0 | 1.279→1.075 | 2.701→2.266 | 0.8393 | 2.68→2.25 | 409.47→405.11 |
| SPR1,024 η=0 | 1.430→1.062 | 2.995→2.256 | 0.7530 | 2.97→2.23 | 404.27→400.30 |
| 4根 η=.3 | 1.311→1.336 | 2.803→2.824 | 1.0098 | 2.78→2.80 | 578.98→578.53 |
| NNI8 η=.3 | 1.343→1.370 | 2.879→2.890 | 1.0131 | 2.86→2.86 | 594.03→590.61 |
| SPR8 η=.3 | 1.336→1.331 | 2.882→2.883 | 0.9914 | 2.86→2.84 | 597.53→596.50 |
| 2根のη最適化（実grid/Brent） | 12.296→12.473 | 24.749→25.134 | 1.0176 | 24.64→25.05 | 1792.00→1789.67 |

通常cacheの全根wallは旧33.937..34.035秒、新10.961..11.135秒。大容量は旧26.857..27.456秒、
新6.513..6.857秒で、計時のばらつきより大きな短縮を再現した。NNI/SPR η0も短縮した。
固定positive ηの短い列と2根のη最適化では明確な速度改善を確認していない。
全根の候補数や計算式を減らした結果ではなく、同じ数値cache操作の周囲の走査・初期化を削減した結果。

RSSは概ね同じで、大幅な削減は確認できない。通常全根の旧213.39..221.83MiB、新202.17..217.62MiBなど
反復間の変動も残る。backendのworking-memory計上は新しいempty memo scratchにより約.37..43MiB増える。
生成器のfrontier scratchは別にO(nodes)保持する。数値cacheのretained値・bytes・eviction数は不変。
計上bytesは共有owner等を保守的に数えるため、RSSやlive heap量へ読み替えない。

再利用できるnative helperは`AIOI_BUILD_BENCHMARKS=ON`で`aioi_candidate_dp_benchmark`をbuildする。
引数は`DIRECTORY roots|nni|spr COUNT REPEATS ETA|profile ROOT_MIB INSIDE_MIB TIMING0|1`。
入力directoryにはspecies.nwk/gene.nwk/alignment.fasta/mapping.tsv/quality.tsvを置く。
このhelperの初期率はD=.02/T=.01/L=.3、SPR radius5。一般ML推定や収束検査ではない。

```sh
cmake -S . -B build-candidate-dp -DCMAKE_BUILD_TYPE=Release -DAIOI_BUILD_BENCHMARKS=ON
cmake --build build-candidate-dp --target aioi_candidate_dp_benchmark
build-candidate-dp/aioi_candidate_dp_benchmark INPUT_DIRECTORY roots 19997 1 0 128 64 0
```

旧coreにlinkする際は同じ時点の旧header snapshotを使う。生成器のABIは拡張されている。
新buildでoptional CMake targetもcompile/linkを確認した。

## 正確性の検証

Release native33/33、ASan/UBSan33/33（detect_leaks=0）を通過した。LSan通過とは扱わない。
新しいcandidate testは7,843 checks。cache off/tiny/通常/大容量、NNI/SPR/全根、η0/.3/1/再評価、
root cache eviction、skipped view、公開Treeのtip編集・不正late mapping、率clone、degree3 unrooted、
copy/move/破棄後viewを検査し、従来の完全走査経路とscore/数値cache全counterがexact。
別のbatched dense LU8/positive sibling subtree sumsとの独立再計算も確認した。

旧c824の凍結CLI48条件（evaluate/infer × fixed/ML × DL/DTL/DTLX × origin × ascertainment）の
17 field groupsを照合。score/model/search/solver/樹/履歴状態などはexactで、
`parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes`だけ12条件で追加scratch分が増えた。
この1 fieldを別記し、cache eviction数等それ以外の差は許容しない。元の比較器がこの計上値まで
一括一致とした初回失敗も保全した。

独立Decimal80 wire replay48件、保存状態復元48件は通過（最大absolute差3.552713678800501e-15）。
既存replay scriptのbaselineも新版にしてtrace on/offと復元の不変性を検査し、旧新比較は上記の
別48 CLI照合で担保した。小さい4-copy fixtureのDecimal検査を1万配列での全履歴検査とは扱わない。

## 計時内訳（別の診断実行）

1,024候補、warmup1＋measured1のall-generation wall profileを別実行した。
排他的時間で、inclusiveの重複合計を使わない。計時有効なので主表の速度比には使わない。
全5組でもscores/評価数/numeric cache countersが旧新exact。

| 条件 | 生成秒 旧→新 | inside準備秒 旧→新 | inside再帰の排他的秒 旧→新 |
|---|---:|---:|---:|
| roots1,024 η0 通常cache | .33247→.00644 | .60446→.00715 | .63148→.24759 |
| roots1,024 η0 大容量 | .31342→.00559 | .44714→.00726 | .54273→.19756 |
| NNI1,024 η0 大容量 | .00346→.00340 | .47704→.01878 | .56906→.55933 |
| SPR1,024 η0 大容量 | .31622→.01361 | .46807→.01990 | .58328→.50941 |

2根の実ηprofileは各根13評価を維持した。新版の排他的26.182秒中、tree solve13.236秒、
recipient aggregation6.851秒、inside再帰5.890秒。inside準備.00561秒、根生成.00520秒なので、
この条件では全node走査の削減だけで大きく高速化する余地は小さい。
これは固定2根の診断であり、full MLのCPU内訳や収束見通しへ流用しない。

## 大規模の実CLI検証と5手法

同じ6入力、固定率/η、branch optimization off、SPR5/K24、7168/1024MiBで実CLIを旧新各1回照合した。
これはbounded integration検証で、測定反復がないため速度比の主張には使わない。

| scope | 評価数 | 根候補数（試行） | 停止理由 | 最終objective（旧新exact） |
|---|---:|---:|---|---:|
| eta0-fixed-roots-nni-spr | 25000 | 0 | max-evaluations | -527818.975299793994 |
| eta0-all-roots-nni-spr | 45000 | 19997 | max-evaluations | -527818.975299793994 |
| positive-eta-all-roots-prefix | 64 | 64 | max-evaluations | -523947.656636959640 |

全6processはexit6/partialでfeasible。25,000評価はNNI全列とSPR一部、45,000評価は全19,997根・
NNI全列・SPR一部を含む。positive η64評価も、探索結果・樹・trace・17 field groupsが旧新exact。
全6件で`fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums`の独立最終検証を確認した。
現在のMLとは別の固定条件であり、上限停止を完全収束とは扱わない。

実新版でstanding five-methodを更新し、112入力/20family・560/560 success。
aioi336 fresh/GeneRax224 exact reused。全metrics/尤度/探索/樹/traceが旧c824と一致し、
新しいworking-memory byte計上値だけを分けて記録した。全5手法の大規模stress panelは
GeneRax DL/DTL timeout、aioi DL/DTL/DTLX partial、共通0/1を維持し、独立audit2本を通過した。
個別値・母数・suite・正確なcache再利用条件と測定日時は[5手法readout](five_method_comparison.md)を参照。

## 保存証拠

変更前HEAD ff76639。変更後binary SHA-256:
`afa66a207a70413a2e197c854f7cb55e9386485f79250bc2cf87b2ab735bc217`。
[検証集約](validation/dp-reuse-20261016.json)に、binary/core/library/source/header/入力hash、
試験・対応測定・独立監査を記録する。21-file original bundleと元の6入力は全hash不変。
旧binary/core/header、全command/output/resources、failed comparison、source snapshotsは
`/opt/benchmark/user/worktrees/snapshot/validation/full10k-ml-20261015/dp-reuse-20261016/`へ保存した。
primary-protocol/results/summaryとmeasurement-audit.json、native-final.log/sanitize.log、
cli-summary/oracle-summary、large-cli、five-*-exact/auditを区別する。
push・公開・新規remote作成は行っていない。現在のMLのexecutable/core/libraryと親/出力prefixも再検証した。


## 適用範囲と残る仕事

このfrontier更新はtree-elimination backendのspecies nodes>=63かつgene nodes>=127のlazy経路に
適用する。小規模回帰cohortは従来のDP順序を維持する。大規模固定仕事と独立dense LU試験で
新しい経路を別途検証する。

SequenceLikelihoodの候補検査、公開Tree経路、一部の再探索と独立最終検証の全node走査は残す。
全根探索の候補数、正のηのnumerical join/solve、率ごとのbackend構築は減らしていない。
長い偏った樹では変更祖先も長くなるため、balanced入力の改善率を全形状へ一般化しない。
固定候補や上限付きprefixの速さから完全MLのwall速度比や収束時刻を推定しない。
全MLの完全収束・最終推定値による独立再スコアは継続課題である。
