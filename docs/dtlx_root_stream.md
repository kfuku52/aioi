# 根候補の逐次生成・一致・時間予算・メモリ

2026-10-13。旧版は凍結した `build-inside-reuse/aioi`、新版は `build-root-stream/aioi`。モデル・候補順・Node ID・枝長演算・最適化・評価課金を維持する。

## 実装と検証

`RootCandidates` は入力から無向辺配置を固定し、1本の候補treeと作業stackを再利用する。旧版と同じa<bの辺順、親子順、根隣接枝の加算と二分を保つ。改善した根だけをコピーして保持する。入力を後から変更しても生成中の配置は変わらない。
有効なCLI入力のgene labelは一意なので、各辺の根のbipartitionも一意。根ごとのcanonical文字列を保存する必要がない。重複ラベルを持つnative開発APIでは旧版の厳密な文字列dedupを保つため、その場合は線形メモリを保証しない。既存のvector版root_candidatesは独立比較用に残す。
探索の全root scan、候補refinement、stall後再走査、unrooted初期化、追加開始のtopology key、conditional root supportを切り替えた。conditional supportは尤度を一度評価し、出力時に同順で根を再生成する。出力自体が全root Newickを含むため、そのJSONサイズは依然O(G²)。NNI/SPR候補の全保持も変更していない。

最終Release/数学参照29/29、ASan/UBSan native16/16（benchmark/reference off）。追加706,119 checks、18,471 ordered roots、2000 move/root/SPR/reparse列で旧版とNode配列・枝長・順序が一致。1000葉のprefixで未訪問の根を生成しないことを確認。最初のauto型宣言のコンパイルエラーは修正しログを保存。
追加24 CLI実行/12組ではDL/DTL/DTLX、JC/GTR+G4、rooted/unrootedの同条件ML結果とconditional-root JSONが完全一致。native test/reference/benchmark-off buildはPythonを探索せず、空環境・PATH=/nonexistentの80試行DTLX smokeは期待する終了6。元の21manifest/22ZIPはbyte一致。

## 同評価回数

正しさ検証後にsource/binary/libraryを固定し、seed2026121601の新しい16独立family/104入力を生成した。pure-X1 4、DTLX 8、MSC 4、η=0/.15/.3/.6、100/500sites。同じ入力とNJ開始、CPU1 worker、旧新交替の直列測定。MSCにη真値を割り当てない。
60000の計数上限は探索59971、独立dense最終検証1、パラメータ診断最大28。208実行は156success/52partial。104組すべてでmodel・推定値・score・search・科学的診断・tree bytes・trace bytesが完全一致した。
時間比の中央値（新版/旧版）は0.984627、family幾何平均比は0.994065、95%区間[0.976163, 1.020304]。小規模の一様な速度優位は確認できない。

## 同じ2秒予算

104入力×2反復×2版、416 portfolios/2120 children。同じ[256,1024,4096,16384,65536,262144]計数上限を順に試す。起動・初期化・fit・探索・最終検証・診断・出力・再起動・中断を課金し、時間内に完全出力した検証済み状態の最高objectiveだけを採用。真の木を選択に使わない。20ms cleanup reserve、416/416返却、記録overrun0。native time-limit/resumeではない。

| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |
|---|---:|---:|---:|
| η MAE（12 known-η families） | 0.258330 | 0.254438 | [-0.013814, 0.002137] |
| 正規化unrooted RF（16 families） | 0.090845 | 0.090101 | [-0.002232, 0.000000] |
| 全portfolio peak RSS MiB | 8.145142 | 7.925415 | [-0.340759, -0.100464] |
| wall 秒 | 0.821701 | 0.812124 | [-0.014197, -0.005184] |

5000回の対応付きfamily bootstrap。η/site/反復を独立標本として数えない。ηの区間は0をまたぎ、RFの区間も0を含むため、精度優位を確定しない。

## 100／500／1000葉のメモリ

以下は50種、同じJC100sites・quality・固定D=.02/T=.01/L=.3・η=.3、branch-off、root all、32探索試行+1独立dense検証のCLI prefix。全完了結果は終了6の部分解析で、推定収束ではない。6組とも科学状態・tree・traceが完全一致し、root_candidates=32を確認した。

| 条件 | 旧peak MiB | 新peak MiB | 旧wall秒 | 新wall秒 |
|---|---:|---:|---:|---:|
| s50-g100-balanced | 11.594 | 8.109 | 0.038864 | 0.035318 |
| s50-g100-ladder | 12.125 | 8.219 | 0.044569 | 0.041691 |
| s50-g500-balanced | 111.219 | 20.422 | 0.234836 | 0.155809 |
| s50-g500-ladder | 114.281 | 23.594 | 0.226618 | 0.134100 |
| s50-g1000-balanced | 398.594 | 34.375 | 0.560251 | 0.239655 |
| s8-g1000-balanced | 394.547 | 30.047 | 0.369199 | 0.052005 |

50種/1000葉balancedでは398.594→34.375MiB（約91.4%低減）、0.560→0.240秒。8種/1000葉は394.547→30.047MiB。全root tree保持の削減が効いた。深い1000ladderは両版とも既存512Newick depth制限で終了2。native generation kernelのみその制限を迂回し、CLI受け入れとは区別する。

候補生成単体はcommon native core上でvector版/逐次版を比較し、100/500/1000葉×balanced/ladder×先頭32/全根の12組で全Node checksum/訪問数が一致した。1warmup+3samplesを含むprocess peakを記録するため、allocator保持・断片化による差があり、単一回の理論メモリ量とは区別する。

| generation all roots | 旧peak MiB | 新peak MiB | 内部時間比 新/旧 |
|---|---:|---:|---:|
| g100-balanced-all | 5.844 | 1.969 | 0.1843 |
| g100-ladder-all | 6.000 | 2.000 | 0.1663 |
| g500-balanced-all | 104.594 | 2.391 | 0.2084 |
| g500-ladder-all | 103.391 | 2.328 | 0.1556 |
| g1000-balanced-all | 394.016 | 2.812 | 0.1968 |
| g1000-ladder-all | 593.984 | 2.688 | 0.1271 |

![memory](figures/root_stream_memory.png)

## 1000種のタイムアウト原因

1000種/1000葉balancedの同条件root-onlyは両版60秒timeout。ピークは旧502.750MiB、新196.484MiB。メモリ低減は達成したが、検証済み出力の返却は達成していない。

主測定とは別に、旧/新fixed-root-onlyと新ML-normalを各60秒実行し、1/20/50秒時点に2秒/5msのmacOS sampleを採取した。9サンプルすべて取得でき、3実行ともtimeout。samplingの干渉があるため、この時間を通常測定と比較しない。
- fixed-root-onlyの20/50秒は両版とも search_joint の root_score → UndatedDtl::evaluate → Impl::solve/recipient_means。候補生成を終え、根別reconciliationの線形反復と転送先平均集約で仕事が続いている。
- ML-normalの20/50秒は run_analysis → score_tree → evaluate_legacy → Lu::solve およびrecipient_means。ソースのfinal_dtl(optimized=false)と対応し、独立dense最終検証で長くなる。全過程の時間割合やLU certificateだけが支配するとは断定しない。
次の拡張課題は、root間のreconciliation再計算、recipient平均の集約、独立最終検証の費用。サンプルだけで未観測のphaseを完了済みとせず、独立性・数値証明を保って改善する必要がある。1000種/10000配列の受入、1000葉の全探索収束、時間/メモリ上限・resumeは未達。

## 5手法表と保存

固定回帰112入力を新版で再評価し、GeneRax224件は完全一致キーで再利用。aioi336件は500000上限で新規実行し、旧版とmodel/score/search/診断/tree/traceが完全一致した。5手法560/560成功。時間表は記録済みGeneRax測定を含むため参考値。新しい未使用cohortでの全手法優位を主張しない。最新値は[共通比較](five_method_comparison.md)。
独立監査はnative schema/予算/trace2260、DendroPy RF1248、process RSS2368（中断も含む）、portfolio最大値416、大規模prefix契約12、source164/binary10/input428/original23 SHAを確認。5手法は別にRF1120/schema336/GeneRax224/保存結果560を確認した。

再現（凍結source/binary/inputsを維持し、主測定中にbuild/test/auditを重ねない）:

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/root_stream_study.py setup benchmarks/results/NEW-ROOT-STREAM
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/root_stream_study.py run benchmarks/results/NEW-ROOT-STREAM
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/root_stream_study.py analyze benchmarks/results/NEW-ROOT-STREAM
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/root_stream_verify.py benchmarks/results/NEW-ROOT-STREAM
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/root_timeout_probe.py benchmarks/results/NEW-ROOT-STREAM
python3 benchmarks/generax/fair_compare.py --aioi build-root-stream/aioi
```

raw/source snapshot/全status/command/stdout/stderr/tree/trace/stackは `benchmarks/results/root-stream-heldout/`、5手法は `benchmarks/results/fair-root-stream/`。compact protocol/analysis/verificationは `docs/validation/root-stream-*.json`。過去cohort/build/sourceは上書きせず、publication/remote creation/pushは行わない。
