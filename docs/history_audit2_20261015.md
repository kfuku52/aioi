# 履歴復元・汎用描画の追加監査（2026-10-15）

[前回監査](history_audit_20261015.md)に続き、数値境界、独立再スコア、実際の
ファイル操作障害、同時書込み、表示の意味、深いXMLを検証し、再現した問題を修正した。
既存の隔離worktreeで作業し、元checkout、過去の測定・履歴・配布物、原本とmanifestを
保全した。push・公開は行っていない。

## 確認した問題と修正

| 対象 | 再現と修正 |
|---|---|
| 独立再スコア | 有限なDLのD=.99999、DTLのT=.99999で総和尤度は成功するが、履歴の独立検証が反復回数上限でexit4になる。転送がない場合は独立の三角系・安定した消滅確率式で解き、転送がある場合は独立に組み立てた平均系を部分pivot消去し、正の収縮witnessを検証する。backendのfactorization・保存scoreは使用しない。重み付き残差を絶対誤差へ換算する |
| 微小な観測確率 | D/T/L=0、単一系統、detection=1e-14、at-least-one条件で、厳密には確率1なのにlog尤度が+0.000799597430194865になる。純粋な観測過程では生存確率を直接合成し、1−Eの桁落ちを避ける。総和尤度とgeneric/A1独立再スコアでlog0を確認 |
| 精度を証明できない正規化 | 非自明な過程でZ<1e-10の場合、推定誤差がZの1e-8を超えると数値エラーexit4で拒否する。全パラメータ領域の精度保証ではない。detection=0の条件付き過程は未定義として拒否する |
| 固定状態の公開API | 不正なTreeを添字アクセス前に検証する。root・binary構造・連結性等の既存検査を適用し、invalid-rootテストを追加 |
| X1表示 | X1の強調がD/S/Tイベント記号・凡例まで紫にしてしまう。branchのlineだけを強調し、イベントの意味と色を保持する |
| 表示座標 | 下位clade選択時に保持された上位contextのイベント座標が消え、collapse後に隠れたイベント座標が残る。描画されたイベントと座標の対応を修正 |
| recPhyloXML | 深さ1050の有効なXMLはimportできるがexportでRecursionErrorになる。通常は既存ElementTreeの出力を維持し、深い場合だけ明示stackでserializeする。global recursion limitは変更しない |

微小な正規化の修正は誤った境界値を意図的に変える。すべての入力で尤度が不変という
主張はしない。通常の48 CLI条件と下記の固定112入力では科学的出力が完全一致した。
独立再スコアの収縮witness修正自体は、総和尤度・探索式を変更していない。

## 実測検証

- 最終Release **30/30 native CTests**、対象ASan/UBSan **5/5**。対象はJSON、
  履歴復元、Darwin障害注入、generic履歴、DL履歴。LeakSanitizerはこのmacOSで
  未対応のため、リーク検出を主張しない。
- 既存の**16,176 positive条件**（12,664 X1 block、17,228 transfer event）に加え、
  異なる種樹形・不均一/ゼロdetection・D/T/L・X1端点を含む**300条件**を追加。
  seed2026101502、追加条件の最大再スコア差9.23706e-14。near-criticalの上記2条件は
  旧版exit4、新版exit0。純観測のdetection=1e-6/1e-14/1e-20とゼロ条件も検証。
- 独立exact Fraction oracle **1,500/1,500**、最大log差8.881784197001252e-15。
- 旧版・新版・traceの**48 CLI条件**でscores/model/search/solver/countersが完全一致。
  **48 Decimal80 wire再スコア・48 fixed-state復元**も成功、最大差3.552713678800501e-15。
  これには予算枯渇exit6も含み、成功へ付け替えていない。
- **実際のrename/unlink/unlinkat障害**をtest専用Darwin dylibで注入した。install失敗では
  旧5ファイル全hashを復元。rollback失敗では元events backupのバイト列と場所を保持・報告。
  old backupを一つ削除した後のcleanup失敗では完成した新bundleを保持し、exit5で報告。
  dylibはproductにリンクしない。Release・sanitizerの両方で通過。
- **20回の二者同時書込み**で20 success/20 resource refusal、全20 completion inventory
  とhashを確認し、所有lockの残留なし。別のCTest実行を同一fixtureで誤って重ねた結果は
  破棄し、最終Release・sanitizerを順次実行した。試験harnessのMODULEはdyldで読めず、
  SHAREDへ修正してから上記障害注入を検証した。
- nwkit対象**492 passed、skipなし**。文書/view/scene/XML/export/HTML/CLI/旧draw/
  provenance/output transactionを検証。Ruff lint/format、mypy **273 source**、
  maintainability **3,878 functions**のhard limits、配布物のinventory/metadata/
  direct対sdistのbyte再現性が通過。既存build/dist/direct-distは先に保全した。
- 深いXMLはtree/reconciliation recordの完全一致とopaque metadataのexpanded namespace・
  属性・text/tailを検証。1100-copy comb Newickも2199 nodeでimportでき、欠損lengthはnull。
  実際のX1履歴からSVG/PNGを作成し、branch・イベント・凡例の色を視覚確認した。
- 最終binary・**59 source hash**、原本**21 SHA-256**を再照合。空の環境で
  `PATH=/nonexistent`でもnative履歴復元exit0。Python/Rust/nwkitのruntime依存なし。

## 5手法の回帰確認

新suite `benchmarks/generax/fair_history_audit2_20261015_suite.json`を記録し、同じ
112入力・20 family、1反復、共通wall上限60秒、aioi総評価上限500000で実行した。
実binary SHA-256は `1697581208d286c883d142e2d0c512ce03214898bb0c3445c1a799072a74caaf`、
native source freezeはcommit `056821d9e6ebd95b18631da29c0b5110d0954079`。

GeneRax DL/DTL、aioi DL/DTL/DTLXの**560/560 fresh success、再利用0**。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorはすべて0。
独立監査は560 inventory/command/RSS、1120 RF、336 native schema/budget、
224 GeneRax model、5 family平均を検証した。

前回監査の全**560樹バイト列・accuracy指標**、全**336 native科学的record・固定状態**が
完全一致。別工程で**336 native履歴available、224 GeneRax履歴missing**を保存した。
GeneRaxは計測時に履歴出力を無効化しており、224推定樹を保持した。全112 manifest・
560 sourceを最終nwkitで読込、source-byte hash・shared context・文書/viewを検証した。

実測の時間・分母・条件は[5手法readout](five_method_comparison.md)に記録した。
実消費時間・評価回数は一致させていない。他タスクの既存長時間ジョブを保全したため、
無負荷環境や速度優越性は主張しない。本タスクのbuild/testは推定時間計測と重ねていない。
前回readoutは `validation/history-prior-audit1-five-method-comparison.md` に保全した。

## 残る制限

一般の非常に小さい非自明な条件付き正規化は、補数方程式による高精度solverを実装せず、
精度不足を明示して拒否する。Z<1e-10のguardは全領域の精度定理ではない。
Apple ARM64のlong doubleは53-bitであり、native高精度計算を主張しない。

ファイル障害注入はDarwinの選択したEIOだけで、任意の障害・停電・他OSの全組合せを
保証しない。multi-file transactionは停電に対してatomicではなく、completion inventory
の照合が必要。8,000,000 cellsは総RSSの上限ではない。

深いopaque XMLのexpanded構造を検証したが、任意の未知schemaやtext内のlexical QName
の意味まで保証しない。nwkitは対象suiteであり、全repository/live optional backend/他OSを
網羅していない。今回新しいPDF・browser印刷検証は行っていない。

代表履歴は最大部分周辺化derivationで、full R MAP・marginal H MAP・posteriorではない。
dated履歴、posterior、full inference checkpoint/resumeは未対応のまま明示する。

## 保存した証拠

[source freeze](validation/history-audit2-20261015-source-freeze.json)、
[Release](validation/history-audit2-20261015-native.log)、
[sanitizer](validation/history-audit2-20261015-sanitize.log)、
[exact](validation/history-audit2-20261015-exact.json)、
[CLI](validation/history-audit2-20261015-cli.json)、
[微小正規化](validation/history-audit2-20261015-normalization.json)、
[near-critical/同時書込み](validation/history-audit2-20261015-critical-concurrent.json)、
[原本保全/native runtime](validation/history-audit2-20261015-preservation-runtime.json)、
[5手法独立監査](validation/history-audit2-20261015-five-method.json)、
[科学的出力一致/履歴](validation/history-audit2-20261015-all-history.json)、
[viewer全manifest](validation/history-audit2-20261015-viewer.json)、
[nwkit試験](validation/history-audit2-20261015-nwkit.log)、
[maintainability](validation/history-audit2-20261015-maintainability.log)、
[配布物](validation/history-audit2-20261015-distribution.log)。
失敗した途中試験・preview・個々の履歴もtaskの`validation/audit2-20261015/`に保持した。
