# 推定精度の12案と採否（2026-10-25）

最新の配布検証は、数値コードを保持した0.1.10-devの
[CI追補証拠](ci_repair_evidence.json)と[五手法表](ci_repair_five_method_comparison.md)を参照。

基準は公開済みmain `2814e62`、0.1.6-dev。各案を別々のサブエージェントが
評価した。既存の未コミット変更は別checkoutに保全し、この検討では変更しない。
`assessments/` は各サブエージェントの初期評価時点の記録であり、追加実験後の採否と
検証結果は本書にまとめる。
採用したコードと回帰試験のcommitは `48f9a532236ca8247cd82edd5002bd27f0d92cb8`。
[事前規則](protocol.md)で、真の樹形への近さ、尤度最適化、数値的正しさ、完了率を
区別する。尤度が高いことだけを推定精度の向上とは呼ばない。

| 案 | 独立評価の要点 | 判断 |
|---|---|---|
| [01 隣接するNNI枝も再適合](assessments/01.md) | 局所尤度には利得があるが、新規familyでDTLのRFが悪化 | 採用しない |
| [02 樹形・率・枝長の交互収束](assessments/02.md) | 停止前の再適合と旧候補の再採点は実装済み | 不具合未確認、変更しない |
| [03 根とηの候補別プロファイル](assessments/03.md) | 固定ηでは候補を逃す余地。ただし過去にRF改善・悪化双方 | 費用と一般化の証拠が不足、変更しない |
| [04 複数開始点と再探索](assessments/04.md) | 未公開実験は小規模で改善、大規模では悪化・完了率低下も | 既定変更しない |
| [05 progressive SPR](assessments/05.md) | 過去のDTL/DTLX RF利得なし。DL改善例は尤度低下 | 採用しない |
| [06 置換モデルの境界丸め](assessments/06.md) | 自分で生成したHKY/GTR推定値を範囲外として拒否 | 再現した推定失敗を修正、採用 |
| [07 検出確率とlossの交絡](assessments/07.md) | 通常の観測モデルは仕様と整合。自由ρ推定は識別問題 | モデル変更しない。dated極小ρは別の未実証候補 |
| [08 率の境界とゼロ率脱出](assessments/08.md) | dated率の同型丸めは解析的に存在。実推論失敗は未再現 | 未検証修正や率floorは採用しない |
| [09 枝尤度の数値安定性](assessments/09.md) | 通常域の不整合なし。極短枝は別の数値研究候補 | 一般RF改善の証拠がなく変更しない |
| [10 η端点・多峰性探索](assessments/10.md) | 0/1端点と予算保全は実装済み。多峰反例未確認 | 変更しない |
| [11 打切り時の最良候補保全](assessments/11.md) | モデル・score復元と検証枠は実装・試験済み | 新たな不具合未確認 |
| [12 尤度cache無効化](assessments/12.md) | Q・枝・η・率・例外復旧の主要対策は収録済み | 新たな誤尤度未確認 |

HKY/GTRの修正は内部座標からの復号だけを宣言済み範囲へ丸める。
モデル、尤度式、既定探索、利用者の範囲外入力の拒否は維持する。
既知のGTR+G4/DTLX入力は修正前exit2、修正後exit0で、検証済み有限scoreを返す。
HKYのtransition-only fixtureも修正前に失敗し、修正後は上限100での適合、
次の推定器への状態引継ぎ、独立pruning、範囲外入力の拒否を通る。
これは有効な推定を得られる範囲の改善であり、一般的なRF改善の証拠ではない。

NNI局所probeは336組中266改善、30悪化、40同値。親木を2pass適合した群でも
121改善を得たが、局所適合の反復順序・追加評価数が異なる。最大独立pruning差は
4.55e-13。製品探索の改善や速度向上の主張には使わない。
実験した枝集合は `direct[id] || direct[parent]` で、移動するsubtreeが内部節点なら
その子枝も追加する。厳密にNNI近傍5枝だけを追加する別規則の成否までは評価していない。

新規20family・112入力と、過去とbyte同一のstanding112入力・20familyを明示登録した。
GeneRax DL/DTL、aioi DL/DTL/DTLXを全入力で比較し、失敗・部分結果・timeoutを保持する。
新規familyのeta/サイト条件は同じfamily内の反復であり、112独立familyとは数えない。
60秒の共通上限は消費時間や評価数の一致ではない。別の長時間推論が実行中のため、
wall/RSSは記述値として扱い、速度優位を主張しない。

## 新規familyでのNNI案の確認

全560枠を基準版・実験版それぞれで比較し、両版とも560 success。
GeneRaxの224枠だけは、同じ2026-10-25の基準実行のexact keyと完全inventoryを再確認して
再利用した。native336枠は実験版でも新規実行。既存の古いタイミングは再利用していない。

| 手法 | 基準RF↓ | 実験版RF↓ | 実験版−基準 |
|---|---:|---:|---:|
| GeneRax DL | .107531 | .107531 | 0 |
| GeneRax DTL | .041065 | .041065 | 0 |
| aioi DL | .111138 | .111138 | 0 |
| aioi DTL | .043478 | .049247 | +.005769 |
| aioi DTLX | .038381 | .038381 | 0 |

RFは20familyを等重みとした正規化無根RF。各手法112/112入力を保持している。
今回の規則は事前の「ほかのnativeモデルの平均RFを悪化させない」条件を満たさないため、
本体へ入れない。局所尤度probeの266改善を樹形精度の改善として読み替えない。

## 単独修正時点の0.1.7-dev・既存5手法回帰

0.1.7-devの実際のReleaseバイナリで560/560 success、再利用0。
各手法112/112入力・20family、partial/timeout/failed/missing/late/unavailableはすべて0。
RFは以前の公開版0.1.6-devの集計と同値であり、一般的なRF精度の向上は確認していない。

| 手法 | 平均RF↓ | 平均wall秒 | 平均peak RSS MiB |
|---|---:|---:|---:|
| GeneRax DL | .129993 | .274448 | 11.2980 |
| GeneRax DTL | .098071 | .279517 | 11.3397 |
| aioi DL | .133551 | .418134 | 6.8447 |
| aioi DTL | .104577 | .413673 | 6.8553 |
| aioi DTLX | .086614 | 1.263088 | 8.2408 |

すべてfamily等重み。wall/RSSは各入力1回の記述値で、速度やメモリ優位を主張しない。
共通60秒、nativeは最大500000評価、JC/ML/SPR5/K24/seed0/100round/1worker。
新規family比較と最終回帰の計1680枠に、欠落や失敗の行はない。

## 単独修正時点の配布検証

| 検証 | 結果 |
|---|---|
| 修正前の公開基準、Release native | 55/55 pass |
| 修正後のRelease native | 57/57 pass |
| 開発用数学参照を含むRelease | 70/70 pass |
| 全コア・BEAGLEのDebug ASan/UBSan | 57/57 pass |
| インストール後の版・JSON・history・trace契約 | pass |
| 原本bundleのmanifest所載ハッシュ | 21/21一致 |

Mac上のASanはleak detectionをOFF、container-overflow・halt-on-errorをONにした。
UBSanもhalt-on-errorで、core、BEAGLE本体、CPU pluginの実際のcompile flagsを確認した。
Linuxでのleak検証を実行したという意味ではない。通常buildと製品実行にPython/Rust/nwkitを
追加していない。独立コードレビューもHKY/GTRの範囲外入力拒否が維持されることを確認した。

実際のReleaseバイナリSHA-256:
`cac46d520710503ae3c96abebb8644d37863a732a071e31444d2741899af0c69`。
生データ・全command・出力inventory・失敗した初回実験compileは
`benchmarks/results/accuracy12-20261025/` と `benchmarks/results/accuracy12-20261025-v1/`
に保持する。[再現手順](../../benchmarks/accuracy_12_20261025/README.md)。

単独修正時点の[独立監査・command・数値証拠](standalone_evidence.json)はすべてpass。
1680 exact key・完全inventory・command、3360件の独立RF照合、native1008件の
schema/予算/trace/独立DNA pruningと別プロセスでの最終固定状態replayを確認した。
これらはチェック件数であり、生物学的な独立family数を増やすものではない。
最大誤差は独立DNA pruning1.73e-11、fresh-state1.82e-12、最終dense調停1.14e-13。
公開済み0.1.6-devと比べたstanding native336組は、model/search/木のbyte/版以外のtraceが
全組一致し、score差0だった。一般RF改善の主張にはしない。

既知GTR+G4と同入力のHKYで、修正後の独立pruning差はそれぞれ2.28e-13、5.69e-13、
最終固定状態replay差はいずれも0。インストール済みCLIの版・出力契約は、
PATHを空にしてPython/loader overrideを除いた環境でもpassした。

NNI案で変化したのはMSC control `msc-03` の500サイト・DTLの1入力。
尤度は+.697225上がったが、RFは+.230769悪化し、評価数も+90572だった。
DL/DTLXは全112入力でRFが同じだった。

## 並行main更新の共通検証

単独修正の検証後、公開された `3d825c9` と樹形候補生成の `0ac8c26` を通常mergeで
保全した。人からチャット間調整の許可を得て、速度担当の採用3案 `dd4601c6` と
RAM担当の採用4案 `61153d1` を同じsourceへまとめた。各担当の単独測定は履歴として
保持し、統合版0.1.9-devを実際に構築して共通検証した。今回の精度採用分は上記の
HKY/GTR修正だけで、実験NNI枝追加は含めていない。

最初の統合版はnative58/59で、CLI compile definitionの版更新漏れにより
`version_contract` だけが失敗した。この試行は `integrated-release-v9/` に保存した。
CMakeのCLI版を `PROJECT_VERSION` から生成するよう修正し、数値コードを変えず
`integrated-release-v9-r2/` と `integrated-safety-v9-r2/` へ再実行した。
ソースscope照合は元の樹形候補kernelの保持、各採用commitの製品差分、
原仕様21 SHA、schemaと依存lockの不変を確認した。

配布検証の各段階で固定pre-push main `0ac8c26f4b2db20b79852f0f8eee50ebf7823f6f`
からorigin/mainが進んだ場合は、その先の検証を止める。最終の成績と数値監査は
統合版の実際のバイナリに対して記録する。単独修正の成績を統合版の成績として扱わない。

## 統合版0.1.9-devの最終結果

[共通検証の機械可読証拠](integrated_evidence.json)と
[実バイナリの五手法詳細表](integrated_five_method_comparison.md)を保存した。
Release native59/59、数学参照を含む72/72、assert有効Debug-O1の
全core・BEAGLE・CPU plugin ASan/UBSan59/59がpass。
インストール後の版・JSON・history・trace契約と空PATH実行もpassした。
macOSのleak detectionはOFFで、Linuxの結果とは区別する。

五手法は各112入力・20family、合計560/560 success、再利用0。
partial/failed/timeout/missing/late/unavailableはすべて0で、共通組112。
RFはGeneRax DL .129993、GeneRax DTL .098071、aioi DL .133551、
aioi DTL .104577、aioi DTLX .086614。family等重みである。
独立560 key/inventory、RF1120件、native336件のschema・予算・trace・
独立DNA pruning・固定状態replayがpassした。最大誤差は独立pruning1.73e-11、
fresh-state1.82e-12、最終dense調停1.14e-13。

単独修正版との560組は全RFが一致し、native336組のobjectiveと評価回数も差0。
GTR+G4とHKYの回復は最終版でもexit0、独立pruning差2.28e-13/5.69e-13、
fresh-state差0だった。一般的なRF改善の主張は追加しない。

速度の最終17条件は272実行記録・17割当probeの独立監査を通り、
全条件の退行上限と3案それぞれの改善条件を満たした。RAMは18条件216実行、
測定90組とwarmup18組の出力が一致し、指定RSS/CPU gateを通過した。
例として最終版の1000葉DTLX勾配は201.531→8.141 MiB、10,000配列の
パターン圧縮は352.375→243.281 MiBだった。これらはkernelの結果であり、
一般的な推論全体の高速化やRAM削減とは呼ばない。比較元と他案の統合範囲は
証拠に記録し、単独RAM版の古い測定値で置き換えない。

最終Release SHA-256は
`322bf7703808e2e2efd341ae8a10e2ec7ef00da435046898b1f1bdab7cb5aacc`。
製品数値sourceは `659e750` から不変で、配布前に全source manifestを再照合した。
初回版契約失敗とbenchmark用archiveの初回不足は別試行として保存している。

## CI追補0.1.10-dev

0.1.9-devのホストCIは通常macOS・Ubuntu・数学参照が成功し、Linux安全性は
57/58件が通過した。GTR回帰だけが未最適化Debugで60.07秒のprocess timeoutに達した。
[元のCI結果](ci_0.1.9_result.json)と[失敗抜粋](ci_0.1.9_failure_excerpt.log)を保持した。
全CTestは2479.39秒で、sanitizerの不正アクセス報告はなかった。

安全性jobのDebug CXX flagsを `-g -O1` とした。assert、ASan/UBSan、Linux leak検査、
全test、GTRの60秒制限、jobの45分制限、runner・権限・eventsは保持した。
YAMLを解析し、このflagを除く旧構造との完全一致を確認した。独立レビューもclear。
推論src全33ファイルは版文字列の置換後に0.1.9-devと一致し、header・testも不変である。

実際の0.1.10-devはMac Release59/59、数学参照込み72/72、full Debug-O1
ASan/UBSan59/59とinstalled空PATH契約を通過した。GTR回帰は同じ制限内で7.30秒。
新しい実バイナリの全五手法は560/560 success、再利用0、各112入力・20family、
partial/failed/timeout/missing/late/unavailable各0。独立RF1120、native336の
DNA pruning・最終固定状態replay、GTR/HKY回復もpassした。
単独修正版との全560 RFとnative336 objective・評価数は差0である。

速度17条件・RAM18条件は0.1.9-devの実測として保持し、今回の新測定とは区別する。
0.1.10-devのRelease SHA-256は
`b60bf1cf46912faab2d332f7dcc8adfa4f4c3d09ad91b493bd9e015e2b2a37e9`。
[追補のcommand・source証拠・制限](ci_repair_evidence.json)。公開後のホストCIは
当該commitの実行結果として別途確認する。
