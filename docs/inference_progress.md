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
未取得・非有限の尤度や改善幅はnull。ラウンドが続いていても収束時刻の予測にはならない。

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
