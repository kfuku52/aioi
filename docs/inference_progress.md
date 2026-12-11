# 推定中の進捗ログ

次回以降の推定で、通常の引数に次を追加する。

```sh
aioi infer ... --progress-log run.progress.jsonl --progress-interval 30
tail -f run.progress.jsonl
```

`--progress-log`は任意で、指定しなければ追加ファイルやwriter threadを作らない。
間隔は秒、既定30、許容範囲0.001〜86400。`--progress-interval`単独は入力エラー（exit2）、
`evaluate`への指定は未対応（exit3）。既存ファイルには`--force`が必要で、入力、通常出力、
timing sidecar、それらの一時ファイル、symlinkとの衝突を拒否する。

1行1 JSONの`aioi_inference_progress`、schema_version `0.1.0`を出力する。
開始、探索開始・採用・round境界などの更新、指定間隔の`periodic`、最後の`complete`を
逐次flushする。正常終了以外には`aborted`を残せるが、強制終了時の最終行は保証しない。
fsync、checkpoint、resumeの機能はない。通常のstdout、run JSON、樹、search traceの契約は維持する。

| フィールド | 意味 |
|---|---|
| `record`, `timestamp_utc`, `elapsed_seconds` | 出力連番、UTC時刻、入力検証後のprogress session開始からのwall秒 |
| `event`, `action` | 出力契機と、最後に取得した探索上の更新。periodic行のactionは前回と同じ場合がある |
| `scope`, `stage`, `phase`, `search_id` | analysis/search、探索段階、計算箇所、探索呼び出し番号 |
| `round`, `evaluations` | search scopeではその探索内のラウンド・評価カウンタ。0 roundは初期適合中 |
| `total_evaluations`, `evaluation_cap` | 全探索と課金対象MSC guideの累積評価数、指定した探索上限 |
| `log_sequence`, `log_reconciliation`, `log_likelihood` | 最後に安全に取得した採用済み状態の配列・履歴・合計対数尤度 |
| `log_parameter_prior`, `objective`, `objective_kind` | ペナルティと、探索が実際に最大化する目的関数・その種類 |
| `objective_delta_since_previous`, `log_likelihood_delta_since_previous` | 同じscope/stage/search_idの直前の出力からの改善幅。別探索への切り替えではnull |
| `round_objective_improvement` | その探索の現在ラウンド開始時からの目的関数改善幅。開始前はnull |
| `accepted_moves`, `branch_updates` | 同じscopeの採用move数・枝更新数 |
| `snapshot_age_seconds` | 尤度・探索カウンタを安全に取得してから出力までの秒数 |
| `phase_work` | 現在の1回の走査または枝長最適化パスの進捗。対象外ではnull |
| `search_wall_budget_remaining_seconds` | `--max-wall-seconds`で指定された探索時間枠の残り実秒。指定がない場合や探索終了後はnull |
| `rss_bytes`, `peak_rss_bytes` | 出力時点のプロセスRSSとOSが保持するプロセスpeak RSS。bytes |
| `budget_exhausted`, `stop_reason`, `exit_code` | 停止状態。exit_codeは最終complete以外null、上限停止は6のまま |

`stage`は`dtlx_eta0_boundary`（前段DTL適合）、`dtlx_main`（主DTLX）、
`dtlx_positive_start`、`primary_search`、`sequence_seed`、`sequence_seed_probe`、
`alternate_seed`を区別する。初期化と最終検証・診断・出力はanalysis scopeである。
段階が変わると局所カウンタや目的関数が変わり得る。別初期値探索の現在値は、それまでの
全探索での最良値と一致するとは限らない。最終analysis行は返却された結果と一致する。
最終round数は既存reportの集計規則を保ち、seedだけのroundを単純合算しない。

累積評価数は既存の探索用カウンタで、率trialなどでは実計算前に課金される場合がある。
独立最終検証・conditional root support・率診断は探索予算と別であり、累積へ追加しない。
未取得・非有限の尤度や改善幅はnull。

`phase_work`の`completed`と`total`は現在のパスの件数を示す。`unit`は
`candidate`（NNI・SPR候補）、`root_edge`（根候補）、`branch`（枝長の座標）、
または`prune_entry`（正確な候補総数が得られないSPRで、切断候補として調べるノード）となる。
全域SPRで候補総数が既知の場合、`best_evaluated_candidate`にその走査で最も高い有限の
目的関数、尤度の内訳、1始まりの候補位置を記録する。この値は走査時の評価値であり、
採用済みの状態は行の`objective`で確認できる。
`estimated_remaining_seconds`は現在のパスの残り実秒を示す。通常は直近の実測速度から計算する。
大きな系統樹の全域SPRで候補をまとめて計算する場合は、30秒以上の区間で実測し、5秒以上間隔を空けて観測を追加する。
バッチ間の待ち時間を含めた処理速度を使い、観測された更新間隔から推定値を表示できる期間を決める。
同じ探索内で同じ候補数のNNI走査を繰り返し、配列尤度を一括で計算する場合は、直前に完了した走査の候補位置ごとの所要時間も利用する。
現在までに通過した区間でこの履歴が直近速度からの予測を上回った場合に、現在の速度で補正した残り時間を表示する。
計測量が足りない場合や進捗がしばらく更新されない場合はnullを出す。探索開始点、モデル、
スレッド数に応じた速度は実行中に計測する。SPRの`prune_entry`はノードごとに処理の重さが
異なるため、候補単位より見積もりが変動しやすい。

樹形の改善が続く間は探索回数が増え、追加初期樹やDTLX適合へ移ることもある。
`phase_work`の残り時間はそのパスの終了を指す。探索時間枠の残り秒数にも最終検証や出力の時間は含まれない。

残り時間だけを端末で追うには、`jq`で定期行を表示できる。

```sh
tail -f run.progress.jsonl | jq --unbuffered -r '
  select(.event == "periodic" and .phase_work.estimated_remaining_seconds != null)
  | "\(.stage) / \(.phase)  ~\(.phase_work.estimated_remaining_seconds | ceil)s left"'
```

writer threadは所有するsnapshotだけを読み、モデル、樹、探索変数へアクセスしない。
推定側は評価境界などで最大約100msに1回、採用やround境界では即時にsnapshotを渡す。
長い1評価の途中でも時刻とRSSを定期出力し、尤度とカウンタの古さを
`snapshot_age_seconds`に示す。出力周期はOS schedulingとI/Oの影響を受ける。
短い間隔や大量の境界行には追加のI/O負荷がある。

現在RSSはmacOSのtask_info、Linuxの`/proc/self/statm`で取得する。取得できなければnull。
peakはgetrusageをbytesへ正規化する。cacheのaccounting上限やシステム全体の使用量ではない。
ファイルを開けない場合は推定開始前にエラーとする。開始後の書き込み失敗はstderrへ1回警告し、
以後のログを無効にして推定を続ける。途中で途切れたログを正常終了とは扱わない。

この機能は新binaryで開始した推定に適用する。実行中の旧binaryへの追加はできない。
本機能の検証中は1000種・10000配列の既存full MLと参考runを停止・再起動せず維持した。
その後2026-10-16 16:31 JSTのhost rebootで両runが中断したため、同じ科学条件の新規run
`full-convergence-progress-20261016/`を本機能付きで開始した。旧runからのcheckpoint再開ではない。
