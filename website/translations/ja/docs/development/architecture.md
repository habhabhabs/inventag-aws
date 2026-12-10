---
title: コードの全体構成
description: コントリビューター向けの InvenTag の Python パッケージの地図。CLI、複数アカウントのオーケストレーション、検出、処理、テンプレート、レポート作成、状態。
sidebar_position: 2
slug: /architecture/core-module-integration
---

# コードの全体構成

**対象読者：** コードの中で迷わないようにしたいコントリビューター。

**このページでわかること：** 実行中にどのモジュールが何をするか、そして変更をどこから始めればよいか。

## 1 回の実行の流れ {#the-path-of-one-run}

```text
inventag_cli.py
  -> inventag/cli/main.py              parse flags, validate, set up logging
       -> templating/runner.py         only with --template: load templates,
                                       apply a config template to the flags
  -> core/cloud_bom_generator.py       CloudBOMGenerator
       1. sessions per account         profiles, keys or sts:AssumeRole
       2. discovery per account        discovery/inventory.py and friends
       3. consolidation                one list of resource dictionaries
       4. documents                    reporting/bom_processor.py, then
                                       reporting/converter.py (default) or
                                       templating/render_excel.py and
                                       render_word.py (with --template)
       5. state                        state/ snapshots and changelog
```

## パッケージ {#packages}

| パッケージ | 役割 | 最初に見るファイル |
|---|---|---|
| `inventag/cli/` | フラグ、設定の検証、ログ | `main.py`、`config_validator.py` |
| `inventag/core/` | 複数アカウントのオーケストレーションと認証情報 | `cloud_bom_generator.py` |
| `inventag/discovery/` | リソースの検出：サービスごとの API 呼び出し、Tagging API、Cost Explorer | `inventory.py`、`comprehensive_discovery.py` |
| `inventag/reporting/` | リソースの正規化と、既定の Excel と Word のファイルの書き出し | `bom_processor.py`、`converter.py` |
| `inventag/templating/` | テンプレートの読み込み、検証、継承、タグポリシーのチェック、テンプレートに基づく Excel と Word の出力 | `schema.py`、`registry.py`、`runner.py` |
| `inventag/state/` | スナップショット、差分、変更レポート | `state_manager.py` |
| `inventag/compliance/` | タグのチェックと安全性のためのライブラリのクラス。タグポリシーの経路は `checker.py` を使い、ほかのクラスは CLI から使われません | `checker.py` |
| `inventag/security/` | 読み取り専用ガード、IAM ポリシーの一覧、ログの墨消し、安全な出力ファイル | `read_only_guard.py`、`iam_policy.py` |

## 共有モジュール {#shared-modules}

以下はそれぞれ、そのテーマを決める唯一の場所です。動作の変更はコピーではなく、ここで行ってください。

| モジュール | 決めること |
|---|---|
| `inventag/exit_codes.py` | 終了コード（0 から 6） |
| `inventag/security/secret_values.py` | どのフィールドの値がシークレットで、`***REDACTED***` になるか |
| `inventag/discovery/regions.py` | 実行でスキャンするリージョンと、各パーティションのホームリージョン |
| `inventag/discovery/aws_clients.py` | AWS クライアントの再試行の設定 |
| `inventag/discovery/coverage.py` | サービスとリージョンごとに、各一覧取得の呼び出しがどう終わったか |
| `inventag/reporting/settings_loader.py` | 設定ファイルの読み込みとチェックの方法 |
| `inventag/reporting/safe_save.py` | レポートを一時ファイルに書き出し、所定の場所に移すこと |
| `inventag/state/partial_results.py` | `--resume` のための、完了したアカウントの保存と再利用 |

## リソースの辞書 {#the-resource-dictionary}

検出から出力までの間は、リソースごとに 1 つのプレーンな辞書がやり取りされます。テンプレートとレポートが頼りにするフィールドは、[テンプレートリファレンス](../templates/reference.md#resource-fields-you-can-use-as-columns)に一覧があります。これらは安定させてください。1 つでも名前を変えると、利用者のテンプレートが壊れます。

## テンプレートの組み込み方 {#how-templates-hook-in}

`templating/runner.py` は、`CloudBOMGenerator` のサブクラスである `TemplatedCloudBOMGenerator` を定義しています。これは文書を作るステップだけを置き換えます。検出、認証情報、状態を含む実行の残りの部分は変わりません。`--template` を使わない場合は、元のクラスが使われます。

## 修正する価値のある既知のギャップ {#known-gaps-worth-fixing}

利用者から見た制限は[機能の状況](../getting-started/status.md)にあります。以下はコード側のギャップです。どれも最初のコントリビューションに適しています。

- `discovery/arn_utils.py` は、ARN を組み立てて比較する唯一の場所です（`build_arn`、`normalize_arn`、`ResourceArnIndex`）。`inventory.py` と `comprehensive_discovery.py` の両方がこれを使います。Resource Groups Tagging API からのタグは、正規化した ARN で照合し、次にサービス、リージョン、ID で照合します。
- グローバルサービス（IAM、S3 の一覧、CloudFront、Route 53、CloudFront 用の WAF、CloudFront の ACM 証明書）は、アカウントごとにパーティションのホームリージョンから 1 回実行され、リージョン `global` を持ちます。
- `discovery/inventory.py` には、14 のリージョンの静的な一覧がまだあります。これは、ライブラリの呼び出し側がリージョンを渡さない場合にのみ使われます。
- `--enable-cost-analysis` は、`--no-billing-validation` を指定していても Cost Explorer を呼び出します。
- 1 つのアカウントが失敗しても、`--fail-on-account-error`（終了コード 5）を指定しない限り、終了コードは変わりません。
- ネットワーク分析とセキュリティ分析は 1 回の実行の中で 2 回（BOM プロセッサーとコンバーターで）実行されるため、その AWS 呼び出しも 2 回行われます。
- 次のモジュールは CLI から呼び出されません：`reporting/template_framework.py`、`branding_system.py`、`word_builder.py`、`excel_builder.py`、`document_generator.py`、`configuration_manager.py`、および `discovery/enhanced_readonly_discovery.py`。`reporting/template_framework.py` と `reporting/document_generator.py` は CLI の起動時にインポートされます。
- 後のリリースで削除する予定のもの：モジュール `reporting/configuration_manager.py`、`reporting/branding_system.py`、`reporting/excel_branding_applicator.py`、`reporting/word_branding_applicator.py`、`reporting/template_framework.py`、`discovery/enhanced_readonly_discovery.py`。`configuration_manager.py` だけが使う `jsonschema` の依存関係。そして、パッケージ内のどこからも呼び出されない次の関数：`StateManager.get_state_comparison_data`、`export_state`、`validate_state_integrity`、`get_storage_stats`、`cli/main.py` の `get_all_aws_regions`、`CloudBOMGenerator.from_interactive_prompt`。

以前の設計メモはリポジトリから削除されました。このサイトのページを使ってください。
