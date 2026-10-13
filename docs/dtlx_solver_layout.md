# 反復ソルバと転送先平均集約の高速化

2026-10-13。旧版は凍結した `build-root-stream/aioi`（b9018cf）、新版は `build-solver-layout/aioi`。モデル、加算順序、候補順、評価課金、収束判定、独立dense最終検証を維持する。

## 実装と検証

固定種樹の内部forkをpostorder／元の左右順で連続配列に保持する。転送先平均のsubtree／ancestor走査と反復solveの親子参照をこの配置へ切り替えた。既存のlong-double集約、桁落ち時の正の明示和、weighted Neumann tailと残差判定、128反復後のLU fallbackは変更していない。
backendごとにnext iterate、recipient means、join両側のmeansを保持し、毎回全要素を上書きする。返すInsideは呼び出し側が所有し、共有numeric状態やwarm startは導入しない。immutable配置のみ率世代間で共有する。追加容量をworking_memory_bytesへ計上し、既存のrate-cacheメモリ制限にも反映する。
opt-in timingにはrecipient aggregation／linear solve／iterative solve／residual check／dense solveと、総反復数、反復からのfallback、残差拒否、明示recipient和の行数・項数を追加した。dense solveにはcertificateのLU solveも含む。inclusive時間は重なり、合算しない。

Release／数学参照 **30/30**、ASan／UBSan native **17/17**（benchmark/reference off、macOS leak detection off）。追加 **22,085 checks**でdense oracle、ゼロ、極端に偏った質量、保持した返却値、交互の呼び出し／率、時間のexclusive partitionを確認した。native test/reference/benchmark-off buildはPythonを探索せず、空環境・PATH=/nonexistentの80試行auto-DTLXは期待する終了6。
追加12組／24 CLI実行はDL／DTL／DTLX、JC／GTR+G4、rooted／unrooted、conditional root JSONが一致した。初回の人工的な2^-300分布はdenseとの差6.12e-10が追加testの2e-10閾値を超えたため、通常のtight oracle testは2^-30分布と1e-120の偏りを用いる。元の2^-300分布も独立auditで旧／新coreを比較し、288 joinsの全inside bit checksumが一致、denseとの差最大6.12e-10／log-scale差6.97e-10も旧版と同一と確認した。製品の許容誤差は緩めていない。初回ログを保存する。

## 同じ評価回数

seed2026121701の16独立family／104入力。pure-X1 4、DTLX 8、MSC 4、既知η0/.15/.3/.6、100/500sites、同じNJ開始。metadataだけによるコピー数／観測種数の採用規則、CPU1 worker、旧新を交互に直列実行。MSCにはη真値を割り当てない。
探索59971＋診断最大28＋独立最終検証1、計60000の上限。208実行は176 success／32 partial。**104/104組で科学的状態、推定値、尤度、木bytes、trace bytesが完全一致**した。
resource項目 `parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes` は104組で異なる。新しい作業配列の正しい容量計上による差であり、raw JSONは保持し、この1項目だけを科学的一致の比較から除外した。凍結したstrict比較の失敗と、SHAを記録した独立analysis amendmentを保存する。他の診断・探索項目は比較に残す。

新版／旧版の時間比は中央値 **0.951724**（約4.8%短縮）、family幾何平均 **0.926656**、探索的95%区間 **[0.901310,0.952021]**。このコホートでは平均の速度改善を確認した。全規模・全入力での一様な高速化とは主張しない。

## 同じ2秒予算

104入力×2反復×2版、416 portfolios。同じ計数上限 [256,1024,4096,16384,65536,262144] を順に再試行し、起動・初期化・fit・探索・最終検証・診断・出力・中断を課金する。時間内に完全出力した検証済み結果の最高objectiveを採用し、真の木は選択に使わない。416/416返却、記録overrun0。native time-limit／resumeではない。

| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |
|---|---:|---:|---:|
| η MAE（12 known-η families） | 0.232010 | 0.230762 | [-0.008523,0.004779] |
| 正規化unrooted RF（16 families） | 0.063417 | 0.061056 | [-0.006525,0.000000] |
| 全portfolio peak RSS MiB | 7.495911 | 7.807312 | [0.169617,0.472168] |
| wall秒 | 0.762235 | 0.723154 | [-0.059081,-0.020931] |

5000回の対応付きfamily bootstrap。η／site／反復を独立標本として数えない。ηとRFの区間は0を含み、精度優位は確定しない。起動後すぐ収束する入力は2秒を使い切らない。平均peak RSSは約0.31MiB増えており、今回の再利用はメモリ削減ではない。

## 規模別の結果

実CLIはJC100sites、固定D=.02/T=.01/L=.3、固定η=.3、branch-off、root all、32探索試行＋独立dense検証1。完了した結果はすべて終了6の部分解析であり、η推定や全探索収束を意味しない。9/9返却組で科学状態／木／trace一致。

| balanced条件 | 旧wall秒 | 新wall秒 | 旧peak MiB | 新peak MiB | 各版status |
|---|---:|---:|---:|---:|---|
| 50種・100葉 | 0.0350 | 0.0328 | 8.016 | 8.125 | partial |
| 50種・500葉 | 0.1514 | 0.1485 | 20.312 | 20.641 | partial |
| 50種・1000葉 | 0.2467 | 0.2302 | 33.891 | 34.250 | partial |
| 100種・100葉 | 0.1076 | 0.1009 | 11.984 | 12.281 | partial |
| 500種・100葉 | 2.6335 | 2.5873 | 59.422 | 59.484 | partial |
| 1000種・100葉 | 12.0628 | 12.0093 | 189.625 | 189.766 | partial |
| 1000種・1000葉 | 60.0039 | 60.0044 | 196.688 | 196.844 | timeout |

全11条件×2版は18 partial／2 input failures／2 timeouts。50種100/500葉ladderと8種1000葉balancedも全行をanalysis JSONに保持した。深い1000葉ladderの2 failureは既存Newick depth512制限（終了2）。1000種100葉は返却できたが、旧版も同じ条件で返却するため、新しい規模上限の達成とは扱わない。
種数が葉数を超える追加scaleは、明示したbalanced gene JC生成・modulo7 mappingを用い、他は凍結native generatorを用いる。各旧新版に同じ全input bytesを渡す。開発中のnative generator条件違反と追加quality列名の誤りは修正し、途中のsource/data/測定を別directoryへ保存した。同じseed・同じ104科学入力を再生成して全主測定を取り直し、予備結果を採用していない。

同一kernel sourceを凍結旧core／新coreへリンクした6組は、全score bit checksum、評価数、join数、最終世代のsolve種別・最大反復数が一致した。1 warmup＋3反復（1000種は1反復）、固定率、0/.3/.6/.3のηで根を再評価する。開始時のdense certificate再計算も内部時間に含む。

| kernel 種／葉 | 旧内部中央値秒 | 新内部中央値秒 |
|---|---:|---:|
| 50／100 | 0.035960 | 0.035050 |
| 100／100 | 0.156150 | 0.158597 |
| 500／100 | 0.401583 | 0.337405 |
| 1000／100 | 1.685076 | 1.643579 |
| 50／500 | 0.074222 | 0.070051 |
| 50／1000 | 0.076568 | 0.073266 |

## 次の優先順位

主測定とは別のcomplete CLI opt-in profileでは、1000種100葉のrun 11.865秒中 **10.220秒（約86.1%）が独立最終検証**、searchは0.387秒だった。500種100葉もrun2.558秒中2.258秒（約88.3%）が最終検証。50種1000葉はrun0.237秒中0.149秒（約62.9%）。これらはfixed-rate／32試行の観測であり、ML全探索やtimeout実行全体の割合に外挿しない。
1000種16葉kernelの細分profileと全iteration／recipient fallback countersも別保存した。速い経路だけを改善しても独立dense verifierが残るため、**次は独立最終検証の高速化を先に進め、その後に根候補間の方向別inside再利用を検討する**。検証を省略したり、最適化側のcacheをそのまま検証結果に採用したりしない。dense certificateのO(S²)収納／O(S³)factorizationと明示recipient和・dense solveの費用は残る。
1000種1000葉の時間内返却、1000葉全探索収束、1000種10000葉、native期限／メモリ上限／resumeは未達。

## 再現と保存

固定回帰112入力／20familyの5手法は560/560 success。GeneRax224件は完全一致キーで再利用、aioi336件は実際の新binaryで新規測定し、旧版と科学状態／木／traceが一致した（上述のresource bytes1項目を除く）。RFはGeneRax DL／DTL、aioi DL／DTL／DTLXの順に .1300／.0981／.1336／.1046／.0866、平均wall秒は .1847／.1917／.2941／.2949／.9069。新たな全手法heldout優位の証拠ではなく、共通60秒上限の固定回帰比較である。GeneRaxの記録日時／負荷条件は保持する。
cache再実行は560/560再利用、追加inference0、全キー／精度／時刻測定値／RSSが一致。以前の表は `benchmarks/results/fair-before-solver-layout/`、新しい表は `benchmarks/results/fair-solver-layout/` に保持した。
独立auditはschema／予算／trace2299、RF1248、RSS2376（中断含む）、portfolio最大416、大規模prefix18、source170／binary11／input446／original23 SHAを確認。5手法はRF1120／native schema336／GeneRax契約224／全inventory560。元21manifest／22ZIP membersがbyte一致。過去study/report19627ファイルと過去five-cache14000ファイルのSHAが維持され、新study19878ファイルのinventoryを保存した。

主測定中にbuild／test／auditを重ねない。以前のbuild／cohort／cacheは上書きしない。

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/solver_layout_study.py setup benchmarks/results/NEW-SOLVER-LAYOUT
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/solver_layout_study.py run benchmarks/results/NEW-SOLVER-LAYOUT
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" docs/validation/solver_layout_analyze.py benchmarks/results/NEW-SOLVER-LAYOUT
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/solver_layout_verify.py benchmarks/results/NEW-SOLVER-LAYOUT
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/solver_layout_profile.py benchmarks/results/NEW-SOLVER-LAYOUT
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" docs/validation/solver_layout_cli_profile.py benchmarks/results/NEW-SOLVER-LAYOUT
python3 benchmarks/generax/fair_compare.py --aioi build-solver-layout/aioi
```

raw/source snapshot/commands/stdout/stderr/tree/trace/profilesは `benchmarks/results/solver-layout-heldout/`。compact証拠は `docs/validation/solver-layout-*`、5手法は[共通比較](five_method_comparison.md)。publication／remote creation／pushは行わない。
