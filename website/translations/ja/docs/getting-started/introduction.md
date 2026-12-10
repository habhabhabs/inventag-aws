---
title: InvenTag とは
description: InvenTag が 1 回の実行で行うこと（AWS リソースの検出、タグのチェック、Excel と Word のレポート作成）、書き出すもの、そして InvenTag ではないもの。
sidebar_position: 1
---

# InvenTag とは

**対象読者：** InvenTag が自分の仕事に合うかどうかを判断したい人。

**このページでわかること：** 1 回の実行で何が行われるか、何が変更されるか（ディスク上のファイルだけ）、そしてどこに限界があるか。

## 3 つの問いに 1 つのレポートで答える {#three-questions-one-report}

InvenTag は AWS アカウントについて 3 つの問いに答えます。

1. **何があるか？** アカウントとリージョンをまたいだリソースの一覧です。
2. **正しくタグ付けされているか？** レポート内のタグの列です。[タグポリシーテンプレート](../templates/index.md)を使えば、必須タグと許可された値のチェックも行えます。
3. **前回から何が変わったか？** 実行のたびにスナップショットを保存するので、実行どうしを比較できます。[実行間の変更を追跡する](../guides/track-changes.md)を参照してください。

答えは部品表（BOM）です。Excel ブック、Word 文書、またはその両方として作成されます。

## 実行の流れ {#how-a-run-works}

```text
your AWS credentials
        |
        v
  1. find resources   --> List/Describe/Get calls per service,
        |                 the Resource Groups Tagging API, Cost Explorer
        v
  2. tidy             --> service names, IDs, tags
        |
        v
  3. check tags       --> only when a tag policy is active
        |
        v
  4. write files      --> bom_output/*.xlsx, *.docx, state/ snapshot
```

1. **認証情報。** InvenTag は通常の AWS 認証情報チェーン（プロファイル、環境変数、IAM Identity Center（SSO）セッション、IAM ロール）を使います。ほかのアカウントのロールを引き受けることもできます。

   AWS IAM Identity Center に対しては未検証です：実際の SSO セッションでのサインインと、トークンの期限切れ時のメッセージ。
2. **検出。** アカウントとリージョンごとに、読み取り専用の AWS アプリケーションプログラミングインターフェイス（API）を呼び出します。既定では、支出のあるサービスを見つけるために Cost Explorer の `GetCostAndUsage` も呼び出します。AWS は Cost Explorer API のリクエストに課金します。`--no-billing-validation` でこの呼び出しをオフにできます。最新の [Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を確認してください。
3. **処理。** サービス名と ID を標準化し、タグを収集します。
4. **出力。** 出力フォルダー（既定では `bom_output/`）にファイルを、`bom_output/state/` にスナップショットを書き出します。

## 何が変更されるか {#what-it-changes}

ディスク上のファイルです。`inventag` コマンドは AWS アカウントから読み取るだけです。唯一の例外は、`--s3-bucket` を指定した場合に限り、自身のレポートファイルを自分の S3 バケットにアップロードすることです。Google のオプションを使うと、Google ドライブにもファイルを作成します。

**読み取り専用ガード** が、送信前にすべての AWS 呼び出しをチェックします。読み取り（`List`、`Describe`、`Get` など）ではない呼び出しはブロックされます。シークレットの値の読み取りや S3 オブジェクトのダウンロードのように、シークレットやファイルの内容を返す読み取りもブロックされます。ガードをオフにすることはできません。

それでも、InvenTag には読み取り専用の IAM ID を与えてください。独立した安全網は 1 つより 2 つのほうが確実です。[読み取り専用アクセスを設定する](../guides/read-only-access.md)を参照してください。

## InvenTag ではないもの {#what-it-is-not}

- **コンプライアンスツールではありません。** InvenTag は、インベントリやタグの付与率といった証跡を集めることはできます。SOC 2、PCI DSS、HIPAA、GDPR などのフレームワークへの準拠を評価したり証明したりはしません。
- **コスト管理ツールではありません。** リソースとタグを一覧にするだけで、請求額は追跡しません。オプションの `--enable-cost-analysis` フラグを使うと、AWS Pricing API による推定月額コストを載せた Cost Analysis シートが追加されます。これはあくまで推定値で、請求書ではありません。
- **AWS とは提携していません。**
- **完全ではありません。** 独自の検出コードがあるのは 46 の AWS サービスで、すべてのサービスではありません。また、実際の AWS アカウントに対してテストされたことは一度もありません。制限は[機能の状況](./status.md)に一覧があります。

## 次のステップ {#next-steps}

- [InvenTag をインストールする](./installation.md)
- [クイックスタート](./quick-start.md)
