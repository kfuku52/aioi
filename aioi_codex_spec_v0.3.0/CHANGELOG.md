# aioi実装指示書 — 変更履歴

## 仕様 v0.3.0 — 2026-10-09（Asia/Tokyo）

### ユーザーによる確定

ツール名を**aioi**とする。名称・配布名・標準実行名を小文字の`aioi`へ統一し、C++の単独パッケージ・nwkit非連携の方針を維持する。

### 更新内容

1. 旧名TRUSSと標準バイナリ名`truss-phylo`を現行の実装指示から撤去し、`aioi`へ変更。提案のみだったTRUSALも採用しない。英語の略語展開は新たに定義しない。
2. 仕様の正本を`AIOI_SPEC.md`へ変更し、Codex依頼文、AGENTS案、README、CLI例、配布パスを同期。
3. 内部targetを`aioi_core`、namespace/includeを`aioi`/`include/aioi/`、固有CMakeオプションを`AIOI_`へ変更。
4. schemaの`$id`を`urn:aioi:schema:run:0.1.0`、`software_name`を`aioi`に変更。名称に関する説明以外の構造・科学的定義は維持し、schema_versionは`0.1.0`のまま。
5. 旧名を対象とした`NAME_CHECK.md`を現行パッケージから外し、ユーザー指定名称の契約を記す`NAME_POLICY.md`へ置換。同名検索を今回改めて実行したとの主張はしない。
6. 名称の一貫性をRQ-21・T-B08へ追加し、既存マイルストーンM0〜M7と独立C++の制約は維持。
7. 検査スクリプト・レポートを同期し、旧名の出現は変更履歴・出自記録に限定。ファイルのチェックサムを再生成。

### 変更していない範囲

§3〜§10と付録Aの科学モデル・数式は、ソフトウェア名の置換を除き前版と同一。BUSCO等による検出確率、lossとの区別、DNA/AA/codon・ASRV、2樹＋単一ファミリー入力、CPUのみの計算方針を維持する。合成データは同一bytes、独立X1 oracleは説明と検査名以外を変更していない。

### 本版の検証と制限

検査結果は`package_validation.json`、`revision_validation.json`、`reference/verification_result.json`へ記録する。X1数学oracleと文書・fixtureの検証は、実DTL、C++製品、配布バイナリ、最大規模・速度優位の検証ではない。T-B01〜08は実装後の受け入れ条件であり、この改訂で実行済みになったものではない。

以下は旧版の履歴であり、旧名称・コマンドに関する記述は現在の実装指示ではない。現行指示は本版と`AIOI_SPEC.md`に従う。

## 仕様 v0.2.0 — 2026-10-09（Asia/Tokyo）

### ユーザーによる確定

C++の単独パッケージとする。nwkitとの接続は行わない。

### 更新内容

1. C++20 + CMakeの独立ソースツリー・内部計算ライブラリ・ネイティブCLI・リリースを固定。CLIから入出力、探索、reconciliation、resumeまでC++で完結させる。
2. nwkitサブコマンド・プラグイン・依存・アダプター、Pythonラッパー／バインディング・wheel、Rust版を本実装の対象外とした。nwkit連携を将来マイルストーンにも含めない。
3. 汎用CLI／ファイル契約は維持するが、GeneGalleon等への依存・固有アダプター・別リポジトリ変更を含めない。初版M7の「GeneGalleon用CLI契約」を独立配布と汎用CLI契約へ改めた。
4. 通常のCMakeビルド・ネイティブCTest・インストールと、開発用Python oracleを分離。Python/Rust/nwkitのないビルドと、コンパイラもない環境での配布物実行を受け入れ条件に加えた。
5. ネイティブ依存物・BEAGLE CPUプラグインの解決、異なるprefixからの実行、コンテナbuild/runtime分離、依存・checksum記録を具体化した。
6. C++のRAII・sanitizer検査を明示し、T-B01〜07の独立パッケージ試験を追加した。
7. 仕様本体、Codex依頼文、AGENTS案、README、マイルストーン、パッケージ検査を同期した。

### 変更していない範囲

- 正式名称と標準実行名`truss-phylo`。
- 単一種樹・単一初期遺伝子樹・単一ファミリーの入力方針。
- 配列＋DTL＋X1＋不完全検出のモデル。BUSCO完全性と直接検出確率の意味。
- §3〜§10と付録Aの数式・科学的定義、DNA/AA/codonとASRVの要件。
- JSON Schema、合成入力fixture、X1参照プログラムのアルゴリズム。
- CPU速度・最大規模は検証目標であり、実測済み保証ではない点。

開発用Python oracleを残すことは、製品実装をPythonへ戻すことを意味しない。独立CLIでもBEAGLE等のネイティブ依存物は利用可能であり、完全static linkを義務化しない。

### この改訂時の検証

X1の厳密有理数参照試験を再実行し、4,280の樹形・パラメータ組合せで合格した。fixture・schema・文書整合性の14項目も検査し、合格した。結果は`reference/verification_result.json`と`package_validation.json`に記録する。これらは完成したTRUSS C++バイナリ、実DTL、最大規模性能、配布先環境の試験ではない。T-B01〜07はCodexによる実装後の試験条件である。

仕様版0.2.0は文書の版であり、ソフトウェアreleaseや出力schemaを自動的に0.2.0へ変更する指示ではない。初版の命名・外部出典確認記録は保存し、本改訂で新たなWeb確認を行ったものとして扱わない。

## 仕様 v0.1.0 — 2026-10-09

最初のCodex実装仕様書。科学モデル、X1参照定義、入力例、schema案と数学oracleを収録。
