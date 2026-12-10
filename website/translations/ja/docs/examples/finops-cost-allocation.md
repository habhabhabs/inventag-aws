---
title: "例：FinOps のコスト配分タグ"
description: finops-cost-report テンプレートを使い、コスト配分レポートに必要な CostCenter、Owner、Project、Environment のタグがない AWS リソースを見つけます。
sidebar_position: 5
---

# 例：FinOps のコスト配分タグ

**目的：** FinOps（クラウドの財務運用）チームや財務チーム向けに、コスト配分タグが付いていて値が有効かどうかをリソースごとに示すレポートを作成します。

**必要なもの：** 読み取り専用の認証情報。タグが AWS のコストレポートに表示されるのは、AWS Billing and Cost Management コンソールでコスト配分タグとして有効化した後だけです。InvenTag は、どのリソースにそのタグが付いているかを示します。請求は読み取りません。オプションの `--enable-cost-analysis` を使うとコストの推定値が加わります。

AWS に対しては未検証です：タグがコストレポートに表示されるのは、コスト配分タグとして有効化した後だけであること。

実際の AWS に対しては未検証です：`--enable-cost-analysis` のコスト推定。

## テンプレート {#template}

`finops-cost-report`（レポートテンプレート）は、CostCenter、Owner、Project、Environment を列として表示し、`finops-cost-allocation` タグポリシーを有効にします。

| タグキー | `finops-cost-allocation` でのルール |
|---|---|
| `CostCenter` | `CC-` と 4 桁の数字。たとえば `CC-1234` |
| `Owner` | 任意の値 |
| `Project` | 任意の値 |
| `Environment` | `prod`、`staging`、`dev`、`test`、`sandbox` のいずれか |

コストセンターの形式が異なる場合は、ポリシーを調整し、レポートはそのまま使います。

```yaml title=".inventag/templates/our-cost-tags.yaml"
format_version: 1
kind: tag-policy
name: our-cost-tags
description: Our cost centres are five-digit numbers
extends: finops-cost-allocation
spec:
  required_tags:
    - key: CostCenter
      pattern: "[0-9]{5}"
```

## コマンド {#command}

```bash title="Terminal"
inventag --template finops-cost-report --create-excel --create-word --account-regions us-east-1
# with your own policy:
inventag --template finops-cost-report --template our-cost-tags --create-excel
```

## 出力 {#output}

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
Tag policy 'finops-cost-allocation': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
```

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`、`Tag Compliance`

`Tag Compliance` シートの最初の行：

| Account | Region | Service | Type | Resource | ARN | Status | Missing tags | Problems |
|---|---|---|---|---|---|---|---|---|
| 123456789012 | us-east-1 | DYNAMODB | Table | acme-orders | arn:aws:dynamodb:us-east-1:123456789012:table... | Non-compliant | CostCenter, Project |  |
| 123456789012 | us-east-1 | EC2 | Instance | acme-web-1 | arn:aws:ec2:us-east-1:123456789012:instance/i... | Non-compliant | CostCenter, Project |  |
| 123456789012 | us-east-1 | EC2 | Volume | acme-build-cache | arn:aws:ec2:us-east-1:123456789012:volume/vol... | Non-compliant | CostCenter, Owner, Project, Environment |  |
| 123456789012 | global | IAM | Role | acme-orders-api-role | arn:aws:iam::123456789012:role/acme-orders-ap... | Non-compliant | CostCenter, Owner, Project, Environment |  |

![Tag Compliance シート：リソースごとに 1 行で、アカウント、リージョン、サービス、タイプ、リソース、ARN、ステータス、欠けているタグ、問題を表示し、その後にポリシーのルールの表が続きます（サンプルデータ）](../assets/examples/img/finops-tag-compliance-sheet.png)

Word 文書の Tag compliance セクション：

**文書の構成：**

- **Cost Allocation Tag Report**（タイトル）
- Summary
- Tag compliance
  - Required tags
  - Non-compliant resources
- Resources by service
- About this report

文書内の表の例：

| Tag key | Rule | Missing | Invalid value |
|---|---|---|---|
| CostCenter | Matches: CC-[0-9]&#123;4&#125; | 20 | 1 |
| Owner | Any value | 17 | 0 |
| Project | Any value | 21 | 0 |
| Environment | One of: prod, staging, dev, test, sandbox (an... | 17 | 1 |

JSON ファイル：

```json title="tag_compliance_20261112_090000.json (one resource shown)"
{
  "policy": "finops-cost-allocation",
  "description": "Requires CostCenter, Owner, Project and Environment so spend can be allocated.",
  "summary": {
    "checked": 23,
    "compliant": 1,
    "non_compliant": 22,
    "out_of_scope": 14,
    "percent_compliant": 4.3,
    "missing_by_key": {
      "CostCenter": 20,
      "Owner": 17,
      "Project": 21,
      "Environment": 17
    },
    "invalid_by_key": {
      "CostCenter": 1,
      "Owner": 0,
      "Project": 0,
      "Environment": 1
    }
  },
  "non_compliant_resources": [
    {
      "account": "123456789012",
      "service": "S3",
      "resource_type": "Bucket",
      "resource_id": "acme-reports",
      "arn": "arn:aws:s3:::acme-reports",
      "region": "us-east-1",
      "missing": [],
      "invalid": [
        "CostCenter: '1234' does not match CC-[0-9]{4}",
        "Environment: 'Production' is not one of prod, staging, dev, test, sandbox"
      ]
    }
  ]
}
```

[タグコンプライアンスのサンプル JSON をダウンロード](pathname:///inventag-aws/downloads/tag-compliance-sample.json)（9 KB、サンプルデータ）

## 次のステップ {#next-steps}

- Word 文書を予算の責任者に送ります。その Tag compliance セクションに、非準拠のリソースが一覧になっています。
- 毎週進捗を追跡します：[CI/CD で InvenTag を実行する](../guides/run-in-ci.md)。
