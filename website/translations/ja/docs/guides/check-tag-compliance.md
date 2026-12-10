---
title: タグをポリシーに照らしてチェックする
description: InvenTag のタグポリシーテンプレートを使い、AWS リソースに必須タグが許可された値で付いていることをチェックし、結果を読みます。
sidebar_position: 4
slug: /architecture/tag-compliance
---

# タグをポリシーに照らしてチェックする

**対象読者：** タグ付けの標準を管理していて、どのリソースが違反しているかを知りたい人。

**このページを読むと：** タグのチェックを実行し、結果を読み、独自のポリシーを書けるようになります。

## チェックを実行する {#run-a-check}

組み込みのポリシーか、独自のポリシーを選びます。

```bash
inventag --template finops-cost-allocation --create-excel --account-regions us-east-1
```

InvenTag は通常どおりスキャンし、その後、対象となるすべてのリソースをチェックします。`--template finops-cost-report` を使ったオフライン実行の出力例（サンプルデータ）：

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
Tag policy 'finops-cost-allocation': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
```

## 結果を読む {#read-the-results}

| 場所 | 得られるもの |
|---|---|
| Excel の **Tag Compliance** シート | 対象となるリソースごとに 1 行：アカウント、リージョン、サービス、タイプ、リソース、ARN、ステータス、欠けているタグ、そのほかの問題。非準拠の行が先に並びます。表の下には、各ルールについて、それを満たさないリソースや誤った値を持つリソースの数が載ります。 |
| Excel の **Summary** シート | 件数：チェック済み、準拠、非準拠、対象外、割合。 |
| Word の **Tag compliance** セクション | 同じ件数、ルール、非準拠のリソースの表（既定で最大 100 行）。 |
| `tag_compliance_<timestamp>.json` | スクリプトや CI 向けの、ルールごとの件数とすべての非準拠のリソース。 |

対象となるリソースがない場合、概要は `0 of 0 resources compliant (100.0%)` となります。何もチェックされていません。

リソースは、すべての必須タグを持ち、すべての値がそれぞれのルールを満たすとき **準拠** です。問題は具体的に示されます。たとえば：

- `CostCenter: '1234' does not match CC-[0-9]{4}`（形式の誤り）
- `Environment: 'Production' is not one of prod, staging, dev, test, sandbox`
- `Owner: found 'owner' instead (tag keys are case-sensitive)`

同じサンプルの Tag Compliance シート：

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`、`Tag Compliance`

`Tag Compliance` シートの最初の行：

| Account | Region | Service | Type | Resource | ARN | Status | Missing tags | Problems |
|---|---|---|---|---|---|---|---|---|
| 123456789012 | us-east-1 | DYNAMODB | Table | acme-orders | arn:aws:dynamodb:us-east-1:123456789012:table... | Non-compliant | CostCenter, Project |  |
| 123456789012 | us-east-1 | EC2 | Instance | acme-web-1 | arn:aws:ec2:us-east-1:123456789012:instance/i... | Non-compliant | CostCenter, Project |  |
| 123456789012 | us-east-1 | EC2 | Volume | acme-build-cache | arn:aws:ec2:us-east-1:123456789012:volume/vol... | Non-compliant | CostCenter, Owner, Project, Environment |  |
| 123456789012 | global | IAM | Role | acme-orders-api-role | arn:aws:iam::123456789012:role/acme-orders-ap... | Non-compliant | CostCenter, Owner, Project, Environment |  |

Word のセクション：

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

JSON ファイルの `summary` 部分：

```json title="summary"
{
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
}
```

**対象外** のリソースは数えられますが、チェックはされません。ポリシーの `scope` がそれらを除外しているためです。たとえば、タグを付けられない KMS エイリアスです。

AWS に対しては未検証です：KMS エイリアスにタグを付けられないこと。

**数値を信頼する前に知っておくべきこと：** InvenTag は Resource Groups Tagging API からのタグを ARN でリソースに照合し、ARN が異なる場合はサービス、リージョン、リソース ID で照合します。moto を使ったオフラインテストで、独自の検出コードがあるすべてのサービスについてこれをチェックしています。実際の AWS の応答は異なる可能性があるため、ポリシーの結果に頼る前に、ARN 列のいくつかの行をコンソールと比べてください。

## 独自のポリシーを書く {#write-your-own-policy}

組み込みのポリシーから始め、異なる部分だけを変更します。

```bash
inventag templates init finops-cost-allocation --output .inventag/templates/our-tags.yaml --extend
```

```yaml
format_version: 1
kind: tag-policy
name: our-tags
description: Our cost-allocation tags
extends: finops-cost-allocation
spec:
  required_tags:
    - key: Environment                 # replaces the inherited rule
      allowed_values: [production, staging, development]
    - key: Project                     # drops an inherited tag
      remove: true
    - key: DataClassification          # adds a new one
      allowed_values: [public, internal, confidential]
  scope:
    services: [EC2, S3, RDS, LAMBDA]   # only check these services
```

タグごとのルール：

- `allowed_values`：値はこれらのいずれかでなければなりません。`case_sensitive: true` を設定しない限り、大文字と小文字は区別されません。
- `pattern`：値全体がこの正規表現に一致しなければなりません。
- どちらもない場合：タグが存在すれば、値は何でもかまいません。

1 つのタグには `allowed_values` か `pattern` のどちらか一方を使い、両方は使わないでください。すべてのフィールドは[テンプレートリファレンス](../templates/reference.md)にあります。

## 違反があればパイプラインを失敗させる {#fail-a-pipeline-on-violations}

`fail_on_tag_violations: true` を指定した設定テンプレートを追加します。InvenTag はそれでもすべてのレポートを書き出し、その後終了コード 3 で終了します。`--fail-on-account-error` や `--fail-if-empty` も指定していて、そのどちらかが当てはまる場合は、データが不完全なため、終了コードは代わりに 5 または 6 になります。[CI でタグポリシーを適用する](../examples/tag-policy-in-ci.md)を参照してください。

## 以前のチェッカースクリプト {#the-older-checker-script}

`scripts/legacy/tag_compliance_checker.py --config policy.yaml` はテンプレートより前からあるもので、独自のオプションを持ちます（`--help` で一覧表示されます）。チェックするのは必須のタグキーが存在することだけです。ポリシーファイルの `allowed_values`、`pattern`、そのほかのフィールドは適用しません。警告をログに出し、それらのフィールドをレポートの `summary.ignored_policy_fields` に一覧にします。キーが `aws:` で始まるタグは AWS が作成するものなので無視します。そのため、`aws:` のタグしかないリソースはタグなしとして数えられ、`aws:` で始まる必須のタグキーはエラーになります。それ以上のことは、このドキュメントでは扱いません。タグポリシーテンプレートを使ってください。

`scripts/legacy/` のレガシースクリプトは、読み取り専用ガードのもとで実行され、所有者だけが読めるファイルを書き出します。`aws_resource_inventory.py --s3-bucket` は SSE-S3 の暗号化でアップロードします。タグチェッカーのアップロードも暗号化されます。どちらのアップロードも、指定したバケットに対してのみ許可され、ほかのバケットへの書き込みは読み取り専用ガードがブロックします。

## 次のステップ {#next-steps}

- [組み込みのタグポリシー](../templates/catalogue.md#tag-policy-templates)
- [例：FinOps のコスト配分タグ](../examples/finops-cost-allocation.md)
