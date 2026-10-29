# aioiベンチマークのinode削減案（計画のみ、2026-10-27）

圧縮・原本除去・移動・ジョブ変更をこの計画のためには実施しない。現在の科学評価を優先し、実行中・待機中・未検証・参照関係未解決の領域は対象外とする。原本除去は、検証済みの具体的な対象一覧に対する別のユーザー承認を必要とする。

## 担当と現在の依存

このスレッドの担当は`/opt/benchmark/compute/benchmark_work/`下の次の2 rootだけである。

- `aioi-real-yeast-20261027-v1`：実データ200家族の新しい7手法比較。
- `aioi-rf-power-20261027-v1`：直前の120家族シミュレーションと、現在も使うソース・バイナリ・開発Python環境。

`aioi-optimizer*`等の他rootについて、このスレッドは所有者・参照状況・削除可否を判断しない。

実データarray130663385は200タスク全てexit0、最終終了は17:52:03.883 JST。逐次照合130663450は、本計測終了後のI/O改善のためこのスレッドが18:06:37.986 JSTに取消した。後段検証130666091が実行中であり、独立再計算・図のQAは未完了。したがって現時点では両rootの科学データをpack/削除対象に確定しない。

現在の依存は`run/protocol.json`のtools・dataset・pipeline・engine/library・入力hashで記録される。旧rootの`dev/`、`generax-build/`、`deps/`、`repo/benchmarks/generax/`、`repo/benchmarks/results/rf-power-20261027-v1/release/`と`protocol.json`は現行評価が参照するため、raw出力と分離して展開維持する。

原JobSpecを再作成したものではない実行記録、元qstatのsubmit_cmd snapshot、qacct、script hashは`job-coordination-provenance.json`に記録した。提出時に`-wd`は使っておらず、元記録を書き換えてcwdを補わない。確認した明示的なscript/tools/protocol pathにKenji HGT領域への参照はないが、OS全アクセスをtraceしたという主張ではない。

## 完了後の厳密な候補

rootは上記`/opt/benchmark/compute/benchmark_work/`の直下を意味する。配下全体への再帰的な一括削除は候補にしない。

| 候補path | 条件・扱い |
|---|---|
| `aioi-real-yeast-20261027-v1/run/execution/confirmation/runs/` | 本計測の生出力。347600 regular fileをinventoryから確認済み。全memberを保存するcold archiveの主候補 |
| `aioi-real-yeast-20261027-v1/run/execution/confirmation/heldout-safe-unquote-v1/` | train/test採点の全原本。7000 foldの固定枝長検証と独立評価の完了後のみ候補 |
| `aioi-real-yeast-20261027-v1/run/execution/pilot/runs/`と`heldout/`、`heldout-safe-unquote-v1/` | 元の失敗採点も履歴として含める。完了後、別archiveに保存可能 |
| `aioi-rf-power-20261027-v1/repo/benchmarks/results/rf-power-20261027-v1/confirmation/execution/runs/` | 旧シミュレーションの生出力。旧DCS再抽出などの絶対path依存があるため、再検証時は元pathへの復元を必須にする |

`inputs/`内のreceipt・実際のfamilies/mapping設定、`results.json`、protocol、selection、input/output manifests、summary、parsed結果、CSV/TSV、allocation、原提出・会計記録、source/engine receiptsは初段では展開維持する。注釈・統計TSVはDB化しない。rawのannotation/metadata fileも、必要出力を省く目的で捨てない。

実データ`runs/`だけで347600 fileとそのdirectory分を減らせる下限がある。採点bodyも含めれば、依頼元のconfirmation638972 inodeという途中集計から、概ね50–60万entryの削減候補と見込むが、最終値ではない。旧rootは依頼元のresults219050 inodeを上限にして、対象pathのmanifestから候補分だけを確定する。全体再走査は不要。

## 完了ゲートと実施順序

1. 対象pathを読む実行中・待機中ジョブがなく、本スレッドの集計、独立検証、図QA、原本依存readerの確認が完了すること。
2. 既存のTAR.GZ運用を優先して、familyまたはrun単位のraw archiveと、相対path・型・サイズ・SHA-256・link先を持つ全member manifestを作る。現在の`analysis-artifacts.tar.gz`は要約中心であり、全raw出力の代替とはみなさない。
3. archive自体のhashを記録し、全memberを読んで元inventoryと照合する。欠落・余分・重複path・path traversalを拒否する。可能なら別保存先にも同じhashのcopyを置く。
4. 復元先のinode余裕を確認する。一括復元でquotaを倍消費することを避け、全memberのstream復元/hash照合と、代表familyの実ファイル復元・既存parserによる再計算を行う。現行sealed実験のreaderやprotocolはarchive対応のために差し替えない。再検証時は元の絶対pathへbyte一致で復元してから既存コードを実行する。全体再検証には全必要rawの復元容量が要るため、その余裕がない場合は原本除去の承認ゲートを通さない。
5. 展開維持するsummary/manifest/実行記録と、具体的な除去候補一覧・削減数・復元証拠を提示し、**原本除去の実施承認を別途得る**。ZIP/TARを作るだけではinodeは減らない。renameで置き場を変えただけの状態を削減と報告しない。
6. 承認後に限定pathの検証済みraw memberだけを除去する。rollbackは元の相対構造・元path・内容hashへ復元し、inventory/readerを再検証する。archiveとmanifestは原本除去後も保持する。

## 今後の新しい実験

- qsubには実際のtask rootを`-wd`で指定し、受理時のsubmit argv・scheduler cwd・script hashを保存する。既存JobSpecは改変しない。
- rawをnode-local scratchへ出し、完了後にfamily単位のarchiveをHOMEへ保存する方式を検討する。全手法で同じ出力filesystemにそろえ、旧HOME出力の時間と混ぜない新suiteにする。scratchはジョブ終了で消えるため、archive・全member照合・転送完了が必須。
- metadata readerをarchive対応するなら版付きschemaにし、旧path形式のreader/復元互換性を保持する。共有NFS上で全workerが1つのSQLiteへ同時書込みする方式は避け、familyごとのmetadataを最後に集約する。注釈・統計TSVは展開維持する。
- 同じfamilies/mapping設定を反復ごとに複製する構成や、不要なdebug/checkpoint出力を新runで見直す。公式に抑制可能な出力だけを対象にし、必要なreconciliation・数値・全statusを維持した同一性検証を先に行う。既存結果の実行keyやinventoryを後から書き換えない。

この文書は削除・pack実行の承認ではない。

現行2実験は「確定後にpack、再検証時は元pathへ復元」を採用候補とし、archive-aware readerの実装は今後の新規runに限る別案として扱う。

## 科学側の最終引継ぎ（2026-10-27）

real-yeastの最終postprocessing130666091は18:22:37 JSTにexit0で終了した。
全推定15400件、7000 foldの厳密採点検査（6991 pass、丸め差9件を保持）、
独立検証、200家族への丸め感度分析、図6枚の目視、リンク・保存hash照合が完了した。
独立証跡と最終reportはremote `run/analysis/`へ同期済み。
追加の生出力解析・同rootへの新規ジョブは予定していない。
この科学タスクで圧縮・削除は行わず、別スレッドが圧縮実務を所有する。

科学側から生出力bodyとして引き渡せる厳密な範囲は、上記2 root内の次だけである。

- real root `run/execution/confirmation/runs/`
- real root `run/execution/confirmation/heldout-safe-unquote-v1/`
- real root `run/execution/pilot/runs/`
- real root `run/execution/pilot/heldout/`（元の失敗記録も保存する）
- real root `run/execution/pilot/heldout-safe-unquote-v1/`
- RF root `repo/benchmarks/results/rf-power-20261027-v1/confirmation/execution/runs/`

全入力・`inputs/`・source・release/build・共有ライブラリ・dev環境・protocol・
command/key/output inventoryを含むreceipt集約JSON・allocation・summary/CSV・
parsed科学出力・図・検証証跡は展開維持する。
現在の図生成と報告の配布には上記raw bodyの直接読取りは残っていない。
ただし現行full verifierはraw inventoryを全件読むため、再検証時は上記bodyを
**元の絶対pathへbyte一致で復元**する必要がある。
これは科学側の利用終了連絡であり、対象manifestの全件照合・復元試験・
原本除去の承認など、前節のゲートを代替しない。
