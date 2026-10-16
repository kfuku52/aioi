# 履歴復元・汎用描画の監査（2026-10-15）

既存の隔離worktree上でA2–A4とnwkit N1–N4を点検し、再現した不具合とコード上の
書込み・境界検査の問題を修正した。元のcheckout・過去実行・配布物・原本21ファイル
とSHA-256 manifestを保全した。push・公開は行っていない。

## 修正

| 対象 | 問題と修正 |
|---|---|
| aioi復元 | 有効なstate hashでもrun側の尤度・単位が矛盾して通ることを再現。score/units/ascertainmentを照合し、矛盾・未知の値をexit2で拒否 |
| aioi出力 | リンク切れsymlinkを--forceなしで上書きすることを再現。symlink_statusとhardlink別名照合、ロック取得後・staging後の再検査を追加 |
| aioi transaction | rollback失敗時は元backupを保全して場所を報告。completion後のcleanup失敗で、削除済みbackupを使ったrollbackを開始しない |
| native JSON/文書 | saved runを読込中から32MiBで制限、BOMを含む実バイト列をprovenance hashに使用。nonfinite JSON出力を拒否。formatterのnode index・event kind・X1 resolutionを検査し、未検査添字アクセスを防止 |
| nwkit比較 | panel/treeを明示し、同じIDが別パネルの詳細・座標を混ぜない。nested sceneの拡張幅を比較canvasに引き継ぐ |
| HTML/view | 初期collapseでgeometryを削除せず、ブラウザでexpand/reset可能にする。embedded上位contextのcollapseを無効化。missing-history樹にもviewを適用し、別cladeを指す同じIDは拒否 |
| 文書整合性 | ハッシュ検証・描画・ZIPを同じ読み込み済みバイト列に統一。X1/identityで局所ブロックだけでなくtarget樹全体を検証。構造スカラーのcontainer誤りをValueErrorで拒否 |
| 比較ラッパー | cache-error/output-error/late-output/unavailableを契約のstatusに対応付け、元status/reasonを保存。全パネルを残す。実行identity/status/deadline・参照樹のinventory所属を照合。cache内へのexportを拒否。native exit3はhistory unsupportedとして保持 |

## 実測検証

- 最終Release native **29/29**。履歴の16,176条件は、独立再スコア・最大重み≤総和・
  総和尤度不変を検証。最大再スコア誤差2.13163e-14。
- exact Fraction oracle **1,500/1,500**、最大log誤差8.88178e-15。
- 旧・新・traceの**48条件**でscores/model/search/solver/countersが完全一致。
  **48 Decimal80再スコア・48 fixed-state復元**、最大誤差3.55271e-15。
- ASan/UBSan対象 **4/4**（JSON・復元・generic履歴・DL履歴）。最初のdetect_leaks=1は
  macOS未対応のためテスト開始前に停止し、対応するhalt_on_error=1で実行した。
  リーク検出の成功は主張しない。
- nwkit関連 **487/487**（CLI/旧draw/文書/view/HTML/出力transaction/provenance）。
  Ruff lint/format、mypy272source、maintainability hard limits、配布物のbyte再現性・
  inventory・metadata検証が通過。全repository suiteの実行ではない。
- 254構造スカラー破損、全体変換の遠隔topology破損、view override、外部ファイル変更
  後のsnapshot、重複ID座標、nested canvas幅を検証。既存336履歴も新検証を通過。
- 実ブラウザで初期collapseの20要素を再展開。保存ZIPの全5sourceバイト列・hashを確認。
  PDF全9ページをrenderし視覚確認。検証用loopback server・一時tabは終了。
- ラッパー **6/6**、既存fair protocol **16/16**。PATH=/nonexistentでnative復元成功。
- 新バイナリで**560/560 fresh success**（再利用0）。旧A2–A4と全560の樹バイト列・
  accuracy指標、全336 native科学的recordが完全一致。560 inventory/command/RSS、
  1120独立RF、336 schema/budget、224 GeneRaxモデルも独立監査した。
- 新実行から**336 native履歴available、224 GeneRax履歴missing**を保存し、全112比較
  manifest・560source文書をnwkitで読込・整合性検証した。

## 残る制限と検証範囲

数学・総和尤度・探索アルゴリズムは変更していない。最大部分周辺化derivationであり、
full R MAP・marginal H MAP・posterior supportではない。dated、full inference
checkpoint/completion、posterior履歴は未対応。GeneRax既存計測には履歴がなく、
代替native履歴を捏造していない。

multi-file bundleは停電に対してatomicではない。読者はcompletion inventoryを照合する。
OSによる任意時点のrename/remove失敗、停電、復旧の全組合せをfault injectionした
わけではない。危険なcleanup後rollbackはコードレビューで修正した。既存lockの強制
引継ぎはしない。8,000,000 cellsは総RSS上限ではない。

shared input hashはproducerの記録を比較し、消失した元入力をviewerが再hashする
ことはできない。固定G modeは実際のG topology/length/unitも照合する。Nodeがない/
実行不能ならoptional JSテストは理由付きskipとなるが、本検証はbundled ARM64 Node
を明示して全件実行した。実ブラウザbackendのSVG root keyboard focus自動化は通らず、
coordinate操作で確認した。JS keyboard handlerはNode DOMテストで確認。Print完了や
live外部backend、他OS・全repository suiteは検証していない。

他タスクの既存ホスト負荷は保持したため、測定は速度優越性の証拠ではない。
条件・分母・旧測定日は[5手法readout](five_method_comparison.md)に記載した。
生ログ・previewはtaskの`validation/audit-20261015/`に保全し、主要証拠は
`docs/validation/history-audit-20261015-*`に保存した。
