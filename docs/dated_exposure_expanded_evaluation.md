# dated・枝長拡張：72独立ファミリー、8/16/32種での検証

2026-10-14、凍結した `build-dated/aioi` で主測定 **3,528実行**と年代順序誤差の追加 **144実行**を完了した。主測定は success156 / partial3211 / failed149 / timeout12、追加は success6 / partial133 / failed5。late・missingはいずれも0。大半は予算内のpartialであり、モデルの完全なML収束や一般的な優位性を示す実験ではない。

今回の結果では、datedの一律な精度向上を認める根拠は得られなかった。正しい入力の16種DTLXは、従来undatedとの29対応組で無根RFが平均 **+0.02021** 悪化した（探索的95%区間 [0.00796,0.03511]、勝ち/同点/負け=0/22/7）。残り3組のdated RFを最良の0に置いても、この固定32ファミリーの平均差は **+0.01591以上**。一方、8種DTLの根正解はdated20/27出力（母数32）に対してundated18/32であり、根について改善例はある。これを全モデル・全規模に一般化しない。

枝長拡張は8種で少数のRF改善例があるが、16種ではDLの平均差−0.00361、DTL +0.00538、DTLX +0.00389となり、根正解率も一律には上がらない。32種DTLXではdatedの返却は **3/8**（partial3、failed2、timeout3）。主測定の最大RSSは **537.05 MiB**。既定のconstant undatedを置き換える根拠は確立していない。

## 母数、予算、生成条件

- 8種32、16種32、32種8、計**72独立ファミリー**。8/16種は生成DL/DTL/DTLX/MSCごとに8、32種は各2。各ファミリーの種樹・遺伝子史を独立に生成した。コピー数は4–52。非空の生成結果をコピー数や精度で選別せず、全滅した再抽選も記録した。
- 8/16種64ファミリーには正しい入力・若い年代・古い年代・種間置換速度差・枝長推定誤差・複合誤差の6条件を対応させた。32種は正しい入力だけの検証。**392入力は392独立反復ではない**。追加16ファミリーも主測定の再使用であり、独立数は増えない。
- 全入力でdated/constant undated/scaled undated × DL/DTL/DTLXの9設定を実行。JC300、同じ真の遺伝子樹・配列・対応表・NJ初期木、ML、NNI、全根を候補にする設定、40 rounds/K4、sequence seed/root-eta profile/support off、1 worker。
- 共通上限は**20秒のコマンド全体wall、6,000 counted evaluations**（探索5,971、最終・診断29を予約）。実消費時間・尤度評価数を一致させた比較ではない。出力の実カウントは1,367–5,999、3,367出力中1,239実行では最終estimatorの適合trial数0。DTLXは段階間でestimatorを作り直すため、このカウンタだけで先行するη=0境界段階も未適合だったとは言えない。partialの全根・全探索の完走や、全率のML適合を主張しない。
- 生成種樹はランダムな合流トポロジー・待ち時間、crown1、stem.5。DL/DTL/DTLXはstem上端から1コピー、DTLXのX1 eta=.3、MSCは独立Kingman population=.35。生成はstem上端の点origin、推定はdatedで一様branch-time、undatedで一様species-branch。**originの違いがあり、dated/undated差を年代情報だけの因果効果に分解できない**。
- 遺伝子分子枝長は独立乱数でJC配列を生成した。種間速度差は提供する種phylogramにlognormal sigma1、枝長誤差はsigma.65を掛ける実験であり、遺伝子配列からの年代・時計推定を検証していない。samplingは1。
- 区間は5,000回のファミリー対応bootstrapによる探索的95%区間で、多重比較補正なし。対応が1組だけの区間はNA。失敗・timeout・late・missingの樹を補完せず、全母数での最良/最悪RF・根精度範囲を別に示す。条件間の繰り返しを独立標本に数えない。

凍結protocolと全条件表は [protocol](validation/dated-expanded-protocol.json)、[詳細表](dated_exposure_expanded_tables.md)、生の入力・コマンド・出力・CSVは `benchmarks/results/dated-exposure-expanded-v1/`。再現用コマンドと正確な再利用条件は [benchmark README](../benchmarks/generax/README.md#expanded-dated--species-branch-exposure-validation) にある。

## 正しい入力でのRF・根・速度・メモリ

RFは正規化した無根RF（小さいほどよい）。根は「正解数/返却数」、返却は「返却数/適格ファミリー数」。全27設定行を示す。時間・RSSは**失敗・timeoutを含む全試行の中央値**で、素早い数値停止を速度改善として扱わない。S/P/F/Tはsuccess/partial/failed/timeout。根付きRFはCSVとanalysis.jsonにも保存し、全出力を独立検算した。

| 種数 | 設定 | S/P/F/T | 返却/母数 | 無根RF | 根正解/返却 | wall中央値 s | RSS中央値 MiB |
|---:|---|---|---:|---:|---:|---:|---:|
| 8 | dated_DL | 5/27/0/0 | 32/32 | 0.04222 | 20/32 | 2.3717 | 50.51 |
| 8 | dated_DTL | 2/25/5/0 | 27/32 | 0.04534 | 20/27 | 3.1099 | 53.81 |
| 8 | dated_DTLX | 1/24/7/0 | 25/32 | 0.04533 | 17/25 | 6.1893 | 62.51 |
| 8 | undated_DL | 5/27/0/0 | 32/32 | 0.04503 | 23/32 | 0.0311 | 4.27 |
| 8 | undated_DTL | 3/29/0/0 | 32/32 | 0.03849 | 18/32 | 0.0371 | 4.34 |
| 8 | undated_DTLX | 1/31/0/0 | 32/32 | 0.03849 | 18/32 | 0.0453 | 4.75 |
| 8 | scaled_DL | 5/27/0/0 | 32/32 | 0.03982 | 21/32 | 0.0301 | 4.30 |
| 8 | scaled_DTL | 3/29/0/0 | 32/32 | 0.03565 | 20/32 | 0.0366 | 4.34 |
| 8 | scaled_DTLX | 1/31/0/0 | 32/32 | 0.03305 | 20/32 | 0.0459 | 4.71 |
| 16 | dated_DL | 0/31/1/0 | 31/32 | 0.06609 | 20/31 | 7.1929 | 124.23 |
| 16 | dated_DTL | 0/28/4/0 | 28/32 | 0.05780 | 19/28 | 8.9267 | 126.88 |
| 16 | dated_DTLX | 0/29/3/0 | 29/32 | 0.06111 | 20/29 | 6.6658 | 122.20 |
| 16 | undated_DL | 0/32/0/0 | 32/32 | 0.05767 | 22/32 | 0.0525 | 6.65 |
| 16 | undated_DTL | 0/32/0/0 | 32/32 | 0.04039 | 20/32 | 0.0664 | 6.62 |
| 16 | undated_DTLX | 0/32/0/0 | 32/32 | 0.03947 | 20/32 | 0.0564 | 6.78 |
| 16 | scaled_DL | 0/32/0/0 | 32/32 | 0.05406 | 22/32 | 0.0519 | 6.62 |
| 16 | scaled_DTL | 0/32/0/0 | 32/32 | 0.04577 | 20/32 | 0.0668 | 6.58 |
| 16 | scaled_DTLX | 0/32/0/0 | 32/32 | 0.04336 | 20/32 | 0.0562 | 6.76 |
| 32 | dated_DL | 1/4/1/2 | 5/8 | 0.05259 | 3/5 | 17.3446 | 188.22 |
| 32 | dated_DTL | 1/4/0/3 | 5/8 | 0.05259 | 3/5 | 18.0341 | 192.15 |
| 32 | dated_DTLX | 0/3/2/3 | 3/8 | 0.06466 | 2/3 | 18.9578 | 372.05 |
| 32 | undated_DL | 1/7/0/0 | 8/8 | 0.04515 | 4/8 | 0.0669 | 9.94 |
| 32 | undated_DTL | 1/7/0/0 | 8/8 | 0.04084 | 5/8 | 0.0832 | 9.97 |
| 32 | undated_DTLX | 0/8/0/0 | 8/8 | 0.03653 | 5/8 | 0.0899 | 10.57 |
| 32 | scaled_DL | 1/7/0/0 | 8/8 | 0.05296 | 4/8 | 0.0675 | 10.02 |
| 32 | scaled_DTL | 1/7/0/0 | 8/8 | 0.04865 | 5/8 | 0.0895 | 10.30 |
| 32 | scaled_DTLX | 0/8/0/0 | 8/8 | 0.04865 | 5/8 | 0.0950 | 10.62 |

16種の返却出力は全設定で全件partial。特にdated DTLXの正しい入力29出力中、適合trial0が25、eta0が26である。16種DTLXの短めの時間を、同量の適合・探索を完了した結果として比較しない。8/16/32種の返却対応組でのdated/undated時間比や全success対応組の値・母数は詳細表とJSONに保持している。32種は8ファミリーで、規模に伴う一般的な計算量や最大ターゲット受理を認定しない。

![コマンド全体の時間と最大RSSの規模別比較](validation/dated-expanded-figures/scaling.png)

![無根RFと欠測樹の最良・最悪範囲](validation/dated-expanded-figures/accuracy-coverage.png)

![根精度と欠測樹の最良・最悪範囲](validation/dated-expanded-figures/root-coverage.png)

## 悪化する入力条件

若い年代は内部ageをpower1.6、古い年代はpower.65に変換し、crown1/tips0を保つ。若い年代の16種dated DTLでは25/32対応組中2組のRFが悪化、平均差+0.00615、探索的区間[0,0.01538]。同条件のdated DTLXは25/32対応組中1組が悪化、平均差+0.00308、区間[0,0.00923]。8種では返却対応組のRF変化は0であり、年代誤差に対する一般的な安全域は得られていない。

種間置換速度差で8種scaled DTLXのRFは32/32対応組の平均で+0.0078125（区間[0,0.020833]）、悪化2・同点30。根の平均差は−0.03125（区間[−0.15625,0.0625]）で、根の悪化・改善が混在する。16種でも枝長推定誤差でscaled DLは2例、scaled DTLは1例のRF悪化、scaled DTL/DTLXでは根の悪化例がある。全条件で改善例と変化なしを残し、誤差が必ず悪化を生むとはしない。

代表的な実測例（同じ配列・初期木・母数内の対応比較）:

| 入力誤差 | ファミリー | 設定 | 無根RF 正しい入力→誤差 | 根 正しい入力→誤差 |
|---|---|---|---|---|
| 若い年代 | DTLX-s16-02 | dated_DTL | 0→0.076923 | 誤り→誤り |
| 若い年代 | MSC-s16-00 | dated_DTL | 0→0.076923 | 誤り→誤り |
| 種間速度差 | DTL-s8-01 | scaled_DTLX | 0→0.166667 | 正解→正解 |
| 種間速度差 | DTL-s8-06 | scaled_DTLX | 0→0.083333 | 正解→誤り |
| 種間速度差 | MSC-s8-06 | scaled_DTLX | 0.2→0.2 | 正解→誤り |
| 系統別年代誤差 | MSC-s16-00 | dated_DTL | 0→0.076923 | 誤り→誤り |

悪化例の全38行（複数条件で同じファミリーを含む）と元出力パスは [cross audit](validation/dated-expanded-cross-audit.json) に保存。選別した再計算で主測定を置き換えていない。

追加の系統別年代誤差は、2026-10-14 12:11 JSTにmetadataだけで各種数/生成regimeの先頭2を登録した。内部nodeのolder-childからの正のage差にlognormal sigma.8を掛け、祖先順序を保ってcrownを正規化した。13/16入力で、互いに祖先・子孫でないnodeの年代順が合計76組逆転した。16種dated DTLは8対応組で改善1・同点6・悪化1、平均差0、区間[−0.02885,0.02885]。dated DL/DTLXには改善例があり、8種dated DTLXは4返却対応組で根正解1増。追加パネルも一般的頑健性を示すには不足する。年代誤差は時間的許容性・枝の滞在時間・origin体積を同時に変える。[追加の全表](dated_chronology_evaluation.md)、[事前登録](validation/dated-expanded-chronology-registration.json)。

![誤差による対応付きRF差と探索的区間](validation/dated-expanded-figures/RF-sensitivity.png)

![誤差による対応付き根精度差と探索的区間](validation/dated-expanded-figures/root-sensitivity.png)

## 数値停止と時間刻みの限界

主測定の数値停止149件は、insideの非有限/負値143、最終score検証失敗6。これらとtimeout12はいずれもdatedで発生した。各停止が適合・診断のどのtrialで起きたかは全件について確定していない。

独立の固定木・固定率テストでは、8種balanced入力、D=.1/T=100/L=.2、eta=.05でinside負値を再現した。設定step .005/.0025/.00125はいずれもexit4、.0001/.00005ではsuccess。duplication100、loss100の単軸ケースはこの入力ではsuccessだった。これは極端な率領域の数値テストであり、生物学的な速度差の境界推定ではない。

| 固定T=100のstep | status | wall s | peak RSS MiB | reported time samples | final grid log差 |
|---:|---|---:|---:|---:|---:|
| 0.005 | failed | 0.1417 | 33.64 | — | — |
| 0.0025 | failed | 0.1428 | 32.23 | — | — |
| 0.00125 | failed | 0.1411 | 35.06 | — | — |
| 0.0001 | success | 1.1252 | 210.11 | 15006 | -3.626315248084211e-09 |
| 5e-05 | success | 2.1773 | 416.12 | 30005 | -2.269402443744184e-10 |

細かい2設定の返却joint差は2.27e−10。step.0001と.00005のfinal grid差はそれぞれ3.63e−9、2.27e−10であった。RSSはコマンド全体の最大、time samplesはJSONに記録されたbackendの格子数であり、全実行中の格子の最大値を意味しない。単一入力・1測定なので汎用的な速度倍率や全率域の正値性は認定しない。[生のprobe要約・inventory検算](validation/dated-expanded-cross-audit.json)。

現在の実刻み上限は `min(configured_step, .025/(D+T+L)_internal)`。T=100の例ではhazard ceilingが約0.000249となり、設定だけを.005から.0025へ半分にしても格子は同一である。内部hazard≥10では既定の最終「半刻み」も同じ格子になりうる。今回の主測定で返却されたdated出力では、この同一ceiling域は0件だったが、固定duplication100/loss100ではfinal差0が同一格子由来である。このチェックを厳密なODE誤差保証として扱わない。主測定は既定stepを保持し、細刻みprobeで失敗行を置換していない。

## 検算、保存、既存五手法

- 主測定3,528件すべての実行key・コマンド・output inventory・RSS、3,367出力すべてのschema/実モデル/予算/単調trace、根付きRF・無根RF・根partitionを検査。追加144件/139出力も同様に通過。[主監査](validation/dated-expanded-verification.json)、[追加監査](validation/dated-expanded-chronology-verification.json)。
- 独立DendroPyとのRF・根判定一致は全3,506返却出力。固定最終scoreの再計算は事前のmetadata順で主54・追加36の**90標本**、最大joint差9.09e−13。全出力の独立ODE score検算ではない。
- 未使用入力の不変性は主1,688対応組、追加のundated/scaled対主baseline96組でtree/rates/eta/score一致。scaledの重み1,176+48出力を入力枝長から独立検算した。
- 生成器は72のlabel/mapping、392のultrametric入力、記録された25転送の同時性を検査。20,000回ずつのYule/Kingman解析極限は期待値と5標準誤差以内（実際のz最大1.19）。全multi-species DTL正規化やjoint DTL+MSCの完全検証ではない。[生成監査](validation/dated-expanded-sampler-audit.json)。
- 主測定の記録時刻範囲は2026-10-14 **11:42:04–13:57:11 JST**。2,359件保存後の中断で1未完了ディレクトリを隔離し、既存2,359件を同一key/inventoryで再使用して残りを完了した。中断した試行は別途保持し、成功扱いも期限timeoutへの振り替えもしていない。[中断記録](validation/dated-expanded-interruption.json)。1反復で負荷/熱状態の一致や測定分散は保証しない。
- 実測binary SHA-256 `4dbbe69b7749a2ca54cffeb39e317b84bba821ebc97e1b595901adbcbd200f6d`。native source39ファイルと実測binary/libraryは元freezeと一致し、実バイトも保存した。[provenance](validation/dated-expanded-provenance.json)、[artifact freeze](validation/dated-expanded-artifact-freeze.json)。この検証ではC++実装・binaryを変更/再buildしていない。既存Release23/23、ASan/UBSan/reference27/27は同じ実装の保存済み証拠である。
- 原本bundle21 manifestとZIP22 memberを再確認し、manifest自身もZIP bytesに一致。[原本検証](validation/dated-expanded-preserved-spec.json)。過去の4ファミリーpilotとhistorical runsを保持した。
- **既存五手法は別の固定112入力/20独立familyとして維持**。実binaryを明示して`fair_compare.py --aioi build-dated/aioi --report-only`を実行し、同一key/verified inventoryの560件を再使用、全560 success。GeneRax DL/DTLとaioi DL/DTL/DTLXを全入力で保持した。これは新しい72ファミリーcohortへのGeneRax追加実行を意味しない。[五手法表](five_method_comparison.md)、[全560件監査](validation/dated-expanded-five-method-verification.json)。

標準設定での追加検証が明らかにした制約は、予算内の未収束、datedの数値停止/返却率、時間関数のメモリ・計算費用、種phylogramを時間proxyにした際の速度差への感度である。イベント履歴復元、posterior、rho誤差、時間推定、1000/10000ターゲット受理、全パラメータ域の数値保証を主張しない。公開・remote作成・pushは行っていない。
