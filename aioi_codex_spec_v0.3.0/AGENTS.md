# aioi 実装作業のガードレール

このファイルは新規リポジトリ向けの案。既存AGENTS.mdがある場合は上書きせず、指示階層と既存内容を尊重して統合する。

正本は`AIOI_SPEC.md` v0.3.0。固定要件、確率モデル、schema、実装milestoneを無断変更しない。

- 正式名称・配布名・標準CLIは小文字のaioi。接尾辞や旧名aliasを標準生成せず、新しい略語展開を作らない。
- namespaceはaioi、includeはinclude/aioi/、固有CMakeオプションはAIOI_、run JSONのsoftware_nameはaioi。RQ-21・T-B08で一致を検証する。
- 単一species tree＋単一initial gene tree＋単一alignmentで動かす。
- species treeは変更しない。外部gene tree samplesを必須にしない。
- CPU-only。C++20 + CMakeの独立パッケージ。CLI・解析・I/O・resumeはC++で完結させる。
- nwkitとの接続・サブコマンド・プラグイン・依存を実装しない。Pythonラッパー／バインディング・wheelやRust実装も作らない。
- 内部aioi_coreとネイティブaioiを同じCMakeプロジェクトで構築する。BEAGLEの内部C++アダプターは可。
- 通常ビルドとCLI runtimeにPython/Rust/nwkitを要求しない。ビルド済みCLIの実行にコンパイラを要求しない。
- Python oracle・仕様書検査は開発専用。通常ビルドから分離するが、数学的検証を省略しない。
- GeneGalleon等の固有アダプターや別リポジトリの変更は本依頼に含めない。
- 既存GPL/AGPL製品コードのコピー・翻訳・組込みをしない。
- X1は原因非限定のdiscordanceであり、ILSそのものではない。
- 未正規化score、Viterbi最大値、近傍候補の再正規化をsummed likelihoodと偽らない。
- raw Bとchannel-applied Fを分離する。数学oracleと実DTLとの照合を必須とする。
- BUSCOは検出確率のproxy。C=S+D。欠測を自動lossにしない。
- 時間、coalescent units、置換数の枝長を混ぜない。
- 対応していないモデル・モードを黙って別のものへ置換しない。
- 学術的引用、dependency license、採用commitを記録する。
- exact/approximate、normalization tested/untested、partial/completeを区別する。
- cache更新はfull recomputationと、site streamingは非streamingと照合する。
- C++資源はRAIIで管理する。sanitizerとT-B01〜08の独立build/runtime試験を実行し、未試験を合格扱いしない。
- 毎段階で実際にbuild/testし、`docs/implementation_status.md`へ証拠を残す。
- 既存ファイル、ユーザー未コミット変更、既存出力を破壊しない。
- 無許可のpush、release公開、package登録、外部通信を行わない。
