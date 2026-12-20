---
title: "例：セキュリティのためのタグ付けレビュー"
description: InvenTag の security-baseline タグポリシーを使い、セキュリティレビューの前に、AWS リソースに Owner、Environment、DataClassification のタグが付いていることをチェックします。
sidebar_position: 6
---

# 例：セキュリティのためのタグ付けレビュー

**目的：** セキュリティレビューやインシデント対応訓練の前に、所有者、環境、データ分類のいずれかがないリソースを見つけます。

**必要なもの：** 読み取り専用の認証情報。

これはタグだけをチェックします。何かの設定がどれだけ安全かは評価せず、合格してもどのフレームワークに準拠したことにもなりません。

## テンプレート {#template}

組み込みの `security-baseline` タグポリシーが必須とするもの：

| タグキー | ルール |
|---|---|
| `Owner` | 任意の値 |
| `Environment` | `prod`、`staging`、`dev`、`test`、`sandbox` のいずれか |
| `DataClassification` | `public`、`internal`、`confidential`、`restricted` のいずれか |

## コマンド {#command}

```bash title="Terminal"
inventag --template standard-bom --template security-baseline \
  --create-excel --create-word --account-regions us-east-1
```

## 出力 {#output}

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
Tag policy 'security-baseline': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
```

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`、`Tag Compliance`

`Tag Compliance` シートの最初の行：

| Account | Region | Service | Type | Resource | ARN | Status | Missing tags | Problems |
|---|---|---|---|---|---|---|---|---|
| 123456789012 | us-east-1 | DYNAMODB | Table | acme-orders | arn:aws:dynamodb:us-east-1:123456789012:table... | Non-compliant | DataClassification |  |
| 123456789012 | us-east-1 | EC2 | Instance | acme-web-1 | arn:aws:ec2:us-east-1:123456789012:instance/i... | Non-compliant | DataClassification |  |
| 123456789012 | us-east-1 | EC2 | Volume | acme-build-cache | arn:aws:ec2:us-east-1:123456789012:volume/vol... | Non-compliant | Owner, Environment, DataClassification |  |
| 123456789012 | global | IAM | Role | acme-orders-api-role | arn:aws:iam::123456789012:role/acme-orders-ap... | Non-compliant | Owner, Environment, DataClassification |  |

所有者のいないリソースを最初に見つけるには、「Missing tags」列を `Owner` でフィルターします。

## 次のステップ {#next-steps}

- 所有者のいないリソースの所有者を決め、インフラのコードでタグを付けます。
- チェックの対象をデータストアだけに絞ります：

```yaml title=".inventag/templates/data-stores.yaml"
format_version: 1
kind: tag-policy
name: data-stores
description: Classification on data stores only
extends: security-baseline
spec:
  scope:
    services: [S3, DYNAMODB, RDS]
```
