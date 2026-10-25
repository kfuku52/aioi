# 案11: root eta profile の共通 inside 演算再利用

判定: 今回は追加採用を保留。大部分は既実装であり、本体に存在する未コミットの cherry 最適化と重なる。

## 既存経路

- `profile_root_eta_impl` は同一の木・固定 D/T/L backend・固定 sequence 項を保ち eta だけを変更する。sequence を毎 trial 再評価していない。
- `UndatedDtl::evaluate_optimized` は形状 token と eta bit により F を再利用し、leaf は eta 非依存 token、raw B は入力 operand token を鍵に別 cache へ保持する。
- 同じ CandidateTreeView revision の eta 反復では frontier が空になり、木の再構築を省く。大きい種モデルの lazy 再帰では cached F を見つけた時点で子孫探索を省略する。
- `RootInsideReuse` は root scan の間だけ、eta・節点・除外側を鍵とした有向 inside を保持する。scope 終了・トポロジ変更・率 generation 変更の境界が明確。
- cherry は X1 対象の internal child を持たないため eta 非依存。HEAD は inside cache >64MiB の実験条件でこの再利用を有効化する。既存 dirty 差分では `n>=63` も有効化済み。今回はその作業を取り込まない。

## 追加で可能な案

`profile_root_eta_impl` は初期 grid で eta=0,1 を評価した後、`maximize_bounded` が同じ両端をもう一度評価する。profile scope 内で両端の JointScore を保持すれば、その2回の実 backend 呼出しを省く余地がある。予算と評価順の契約を保つには logical evaluations と progress_poll は従来通り実行する。

ただし backend cache のアクセス・eviction 順と計測 counter が変わり、後段の浮動小数 provenance が変わり得る。既存の root F cache で大部分が既に hit する場合は効果が小さい。したがって今回の低リスク候補生成改善より優先度が低い。

全 F を eta 多項式係数として保持する案は、葉以外の F が eta に依存し raw join が双線形なので係数次数・中間項が木の大きさとともに増え、単なる同じ B の一回計算へ置き換えられない。多項式次数、scaled counts、メモリ上限、独立 exact oracle の別設計が必要。

## 検証と測定

追加試作を行うなら `inside_reuse_correctness`, `directional_root_correctness`, `candidate_dp_correctness`, `rate_reuse_correctness` と root eta profile の budget/trace/eta/objective 完全一致が必要。無cache・既定cache・極小cache・eta=0/1・repeated mappings・root変更・新率 generation を含める。同一 Release binary と入力で root eta profile kernel/実推論を直列交互反復し、whole-command wall/RSSと logical evaluations を比較する。現在は本体変更・build・性能測定なし。
