---
title: "クイックスタート：最初のレポートを作成する"
sidebar_label: クイックスタート
description: InvenTag で 1 つの AWS アカウントと 1 つのリージョンをスキャンし、作成された Excel と Word の部品表レポートを開くまでを、10 分ほどで行います。
sidebar_position: 3
---

# クイックスタート：最初のレポートを作成する

**対象読者：** [InvenTag をインストール](./installation.md)済みで、読み取り専用の AWS 認証情報を持っている人。

**このページを読むと：** 1 つのアカウントをスキャンし、Excel と Word のレポートを開き、テンプレートでより見やすいレイアウトを選べるようになります。

このページの出力例はすべて、モックした AWS に対するオフライン実行（サンプルデータ）によるものです。アカウント `123456789012` と `acme-*` のリソースは架空のものです。

## 1. どのアカウントにいるかを確認する {#1-check-which-account-you-are-in}

```bash title="Terminal"
aws sts get-caller-identity
```

InvenTag は、この認証情報が属するアカウントをスキャンします。

AWS CLI に対しては未検証です：`aws sts get-caller-identity` が出力する内容。

## 2. 1 つのリージョンをスキャンする {#2-scan-one-region}

小さく始めましょう。1 つのリージョンなら速く、費用もかかりません。

このコマンドは読み取りだけを行います。アカウントを変更しうる呼び出しは、組み込みのガードがブロックします（[読み取り専用アクセスを設定する](../guides/read-only-access.md)）。既定では Cost Explorer へのリクエストも送信し、これは AWS から課金されます。省略するには `--no-billing-validation` を追加してください（[実行にかかる費用](#what-a-run-costs)）。

```bash title="Terminal"
inventag --create-excel --create-word --account-regions us-east-1
```

- `--create-excel` と `--create-word` で、書き出すファイルを選びます。どちらも指定しない場合は Excel だけが作成されます。オプションをまったく付けずに `inventag` を実行すると、ヘルプページを表示して終了コード 2 で終了します。
- `--account-regions` は、スキャンをカンマ区切りで指定したリージョンに限定します。指定しない場合、InvenTag はアカウントで有効なすべてのリージョンをスキャンするため、時間がかかります。IAM、S3 バケットの一覧、CloudFront、Route 53 は、どのリージョンを指定しても常に `us-east-1` から 1 回だけ読み取られます。

最後に、ファイルの保存先が表示されます。

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Word document saved: bom_output/multi_account_bom_20261112_090000.docx
Data exported to bom_output/multi_account_bom_20261112_090000.xlsx
```

各ステップを表示するには `--verbose` を追加します。

## 3. レポートを開く {#3-open-the-reports}

Excel ブックには **Summary** シートと、サービスごとに 1 つのシートがあります。テンプレートを使わない場合、各サービスのシートには InvenTag が見つけたすべてのフィールドが並ぶため、シートは横に長くなります。

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`

`S3` シートの最初の行：

| service | type | id | name | arn | account_id | source_account_id | source_account_name | ... |
|---|---|---|---|---|---|---|---|---|
| S3 | Bucket | acme-app-logs | acme-app-logs | arn:aws:s3:::acme-app-logs |  | 123456789012 | AWS Account 123456789012 (moto) | ... |
| S3 | Bucket | acme-data-lake | acme-data-lake | arn:aws:s3:::acme-data-lake |  | 123456789012 | AWS Account 123456789012 (moto) | ... |
| S3 | Bucket | acme-reports | acme-reports | arn:aws:s3:::acme-reports |  | 123456789012 | AWS Account 123456789012 (moto) | ... |

このシートには 33 列あり、最初の 8 列を示しています。

Word 文書には、概要、サービスの表、サービスごとに最大 50 件のリソースが載ります。

**文書の構成：**

- **AWS Resource Inventory - BOM Report**（タイトル）
- Executive Summary
  - Service Summary
- Detailed Resource Inventory
  - ATHENA Resources (1)
  - DYNAMODB Resources (1)
  - EC2 Resources (4)
  - EVENTS Resources (1)
  - IAM Resources (1)
  - KMS Resources (14)
  - LAMBDA Resources (1)
  - S3 Resources (4)
  - VPC Resources (10)
- Report Information

文書内の表の例：

| Service | Resource Count | Percentage |
|---|---|---|
| ATHENA | 1 | 2.7% |
| DYNAMODB | 1 | 2.7% |
| EC2 | 4 | 10.8% |
| EVENTS | 1 | 2.7% |

（全 9 行のうち 4 行を表示）

InvenTag は、実行のスナップショットも `bom_output/state/` に保存します。

## 4. テンプレートでレイアウトを選ぶ {#4-choose-a-layout-with-a-template}

[レポートテンプレート](../templates/index.md)を使うと、読みやすい列名、タグごとに 1 列、固定されたヘッダー行、フィルターボタンが得られます。

```bash title="Terminal"
inventag --template standard-bom --create-excel --create-word --account-regions us-east-1
```

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
```

結果の見た目は[組み込みテンプレート](../templates/catalogue.md#standard-bom)で確認できます。

## 5. タグをチェックする {#5-check-your-tags}

タグポリシーを追加すると、タグが欠けているリソースがわかります。

```bash title="Terminal"
inventag --template finops-cost-report --create-excel --create-word --account-regions us-east-1
```

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
Tag policy 'finops-cost-allocation': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
```

ブックに **Tag Compliance** シートが加わり、リソースごとに欠けているものが一覧になります。詳しくは[タグをポリシーに照らしてチェックする](../guides/check-tag-compliance.md)を参照してください。

## 実行にかかる費用 {#what-a-run-costs}

Cost Explorer の `GetCostAndUsage` 呼び出しはリクエストごとに課金され、既定の実行ではアカウントごとに 1 回呼び出します。最新の [Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を確認してください。Cost Explorer を一切呼び出さないようにするには、`--no-billing-validation` を追加します。

## 次のステップ {#next-steps}

- [機能の状況](./status.md)：フラグに頼る前に読んでください。
- [スキャン対象と出力を選ぶ](../guides/run-a-scan.md)
- [使用例](../examples/index.md)：コピーしてそのまま使えるレシピ。
