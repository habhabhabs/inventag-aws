---
title: テスト
description: InvenTag のテスト方法。テストスイートが対象とする範囲、証明できないこと、実行方法、CI で実行する Python のバージョン。
sidebar_position: 2
---

# テスト

**対象読者：** InvenTag をどこまで信頼できるかを判断したい人と、コードを変更する人。

**このページでわかること：** テストが対象とする範囲としない範囲、そして自分でテストを実行する方法。

## 何がどこで実行されるか {#what-runs-and-where}

テストスイートには 2,300 を超えるテストと、9 つのベンチマークがあります。実際の AWS を呼び出すものはありません。AWS を必要とするテストは、メモリ内で AWS を模倣する [moto](https://github.com/getmoto/moto) か、モックしたクライアントを、偽の認証情報で使います。テストはオフラインで実行され、費用はかかりません。9 つのパフォーマンスベンチマークは通常の実行から外されており、要求したときにだけ実行されます。

CI は、`main` または `develop` へのプッシュのたびと、`main` へのプルリクエストのたびに、Python 3.11、3.12、3.13、3.14、3.15 でテストスイートを実行し、さらに lint、統合、基本的なセキュリティのジョブを実行します。

GitHub Actions ランナーに対しては未検証です：CI のジョブ。これらはワークフローファイルから読み取ったものです。

**実際の AWS アカウントに対して実行するテストはありません。** 結果が実際の AWS の動作に依存する場合は、[機能の状況](../getting-started/status.md)にそう書いています。

## 各機能のテスト {#what-each-feature-is-tested-with}

各行は、モックした AWS（moto）、Google の行についてはモックした Google クライアントに対して、オフラインでチェックされています。ARN とタグについては、moto の Resource Groups Tagging API を基準にしています。

| 機能 | テスト |
|---|---|
| 1 つまたは複数のアカウントのリソース、レポートと実行の概要に名前が示される失敗したアカウント | `tests/integration/test_status_validation.py`、`tests/unit/test_cli_security.py` |
| Excel と Word のレポート、安定したシートと行の順序、タグの列 | `tests/integration/test_status_validation.py`、`tests/test_bom_converter.py` |
| レポートテンプレート、タグポリシーのチェック、終了コード 3 | `tests/integration/test_status_validation.py`、`tests/unit/templating/` |
| すべての経路でのフィルター（`--account-regions`、`--account-services`、`--account-tags`） | `tests/integration/test_status_validation.py`、`tests/unit/test_global_services.py` |
| サービスごとの実際の ARN とタグの照合、重複なし | `tests/unit/test_arn_and_tags.py` |
| `eu-west-1` のみ、すべてのリージョン、`us-east-1` を含む一覧の場合のグローバルサービス | `tests/unit/test_global_services.py` |
| ネットワークとセキュリティのシート、`--risk-threshold`（終了コード 4） | `tests/integration/test_status_validation.py` |
| `--enable-cost-analysis` とそのシート | `tests/integration/test_status_validation.py` |
| `--per-account-reports`、`--accounts-prompt`、`--credential-timeout`、`--disable-account-logging` | `tests/integration/test_status_validation.py` |
| `--bom-config` の警告、AWS を呼び出さない `--validate-config-only`、拒否されたサービスごとに 1 つの警告 | `tests/integration/test_status_validation.py` |
| 実行間の変更レポート、スナップショット | `tests/integration/test_status_validation.py`、`tests/unit/test_changelog_generator.py` |
| 読み取り専用ガード、監査、`--validate-operations`、S3 へのアップロード、非公開のファイル | `tests/unit/test_cli_security.py`、`tests/unit/test_security_read_only_guard.py` |
| Google のシークレットを含むシークレットの墨消し | `tests/unit/test_security_redaction.py`、`tests/unit/test_google_output.py` |
| Google スプレッドシートとドキュメントへの出力（モックした Google クライアント） | `tests/unit/test_google_output.py` |
| すべてのレポート、スナップショット、チェックポイント、ログでのシークレットの値のマスク（仕込んだ 10 個のシークレット） | `tests/unit/test_integration_secrets_end_to_end.py` |
| `--resume`、保持期間、リージョンのフォールバック、アカウントごとの制限時間 | `tests/unit/test_integration_wiring.py` |
| すべての一覧取得のオペレーションが 2 ページ目を読むこと、すべての行が取得元の API を示すこと | `tests/unit/test_integration_two_pages.py`、`tests/unit/test_integration_row_sources.py` |
| ネットワーク分析とセキュリティ分析のエンドツーエンド | `tests/unit/test_integration_analysis_end_to_end.py` |

モックした AWS のもとでは、検出は ECS、CodeBuild、EC2 のユーザーデータ、Glue の接続の値を読み取らないため、この 4 つについては、テストが示すのは漏れていないことだけです。

## 自分でテストを実行する {#run-the-tests-yourself}

```bash title="Terminal"
git clone https://github.com/habhabhabs/inventag-aws.git
cd inventag-aws
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

ベンチマークは `pytest -m performance` で実行します。完全な開発環境のセットアップは[InvenTag にコントリビュートする](../development/CONTRIBUTING.md)を参照してください。

## そのほかにチェックしているもの {#what-else-is-checked}

- **ドキュメントサイト** は CI でビルドされます。リンク切れがあるとビルドは失敗し、ビルドしたページに対してアクセシビリティのチェックが実行されます。

  GitHub Actions ランナーに対しては未検証です：ドキュメントのビルドとそのチェック。これらはワークフローファイルから読み取ったものです。
- **依存関係** は既知の脆弱性についてスキャンされます。[セキュリティ](./index.md#how-dependencies-are-checked)と[ソフトウェア部品表](./sbom.md)を参照してください。
