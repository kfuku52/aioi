# aioi Codex実装依頼パッケージ v0.3.0

**ソフトウェア名・配布名・標準コマンド：`aioi`**

## 確定した実装方針

**C++20 + CMakeの独立パッケージとして実装し、nwkitとの接続は行いません。** CLI・計算コア・入力出力・checkpoint/resumeをC++で完結させます。Pythonラッパー／バインディング、nwkitサブコマンド・プラグイン、wheel、Rust版、他ツール固有のアダプターは作りません。

本版では名称と識別子をaioiへ統一しました。コマンドへ接尾辞を付けず、旧名aliasや新しい英語の正式展開は追加しません。統計モデル、X1、BUSCOを用いる観測過程、DNA/AA/codon・ASRV、CPU性能・最大規模の目標は前版から維持します。

内部targetは`aioi_core`、C++ namespaceは`aioi`、固有CMakeオプションは`AIOI_`、run JSONの`software_name`は`aioi`とします。schemaは名称識別子・説明だけを変更し、構造版は`0.1.0`のままです。文書の版`0.3.0`は完成したソフトウェアの版ではありません。

## Codexへの渡し方

このディレクトリ全体をCodexが読める作業場所へ配置し、`CODEX_PROMPT.md`の依頼文を渡してください。正本は`AIOI_SPEC.md`です。`AGENTS.md`は新規リポジトリ向けの案であり、既存の同名ファイルを無断上書きしません。

この一式は**仕様書・実装依頼文・小規模数学oracle・合成入力例**であり、完成したaioi本体や実行バイナリではありません。CLI・CMakeの例は実装後に満たすべき契約です。

## 内容

| ファイル | 役割 |
|---|---|
| `AIOI_SPEC.md` | 全仕様。固定要件、確率モデル、入力・出力、探索、数値計算、受け入れ試験、段階的実装。 |
| `CODEX_PROMPT.md` | Codexへ渡す実装依頼文。 |
| `AGENTS.md` | 実装時のガードレール案。 |
| `CHANGELOG.md` | 名称変更と過去版の設計変更の履歴。 |
| `NAME_POLICY.md` | aioiの名前・内部識別子の契約。新しい命名調査の報告ではない。 |
| `examples/` | 2本の樹、AA/DNA/codon配列、対応表、品質表。合成データ。 |
| `schemas/run.schema.json` | 最低限のrun出力構造を定める設計用JSON Schema。 |
| `reference/verify_x1_channel.py` | X1生成核の正規化・逆再帰を検証する独立数学oracle。 |
| `reference/verification_result.json` | 本版で再実行した1〜6葉のexact rational test結果。 |
| `reference/validate_package.py` | 文書の名称・仕様・合成入力・schemaの整合性検査。 |
| `package_validation.json` | パッケージ整合性検査の結果。 |
| `revision_validation.json` | 科学モデル・fixture・参照アルゴリズムを前版から維持したことの機械的比較結果。 |
| `manifest_sha256.json` | 自己ファイルを除く同梱ファイルのSHA-256。 |

## 開発専用の参照検証

通常のCMakeビルド・製品実行にPython・Rust・nwkitは不要とする仕様です。同梱Pythonプログラムは数学・文書の検証専用であり、製品のruntimeや通常ビルドへ組み込みません。

```bash
python3 reference/verify_x1_channel.py --max-leaves 6 --output reference/verification_result.json
python3 reference/validate_package.py
```

1本目はPython標準ライブラリのみを使います。2本目は開発環境に`jsonschema`が必要です。通常の製品ビルドでは`AIOI_ENABLE_REFERENCE_TESTS=OFF`とし、数学oracleは独立した開発CIで引き続き検証します。

X1参照試験は、1〜6葉×4つのη（24条件、4,280の樹形・パラメータ組合せ）を厳密有理数で比較します。使用する双線形演算はDTLエンジンではありません。実DTLとの統合、推定の生物学的妥当性、最大規模の処理性能は、この一式では検証していません。

`package_validation.json`も、完成したC++バイナリのbuild/runtime・速度を検証した結果ではありません。T-B01〜08はCodexによる実装後に必要な受け入れ条件です。
