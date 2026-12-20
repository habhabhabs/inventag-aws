---
title: IAM 権限
description: InvenTag が使う AWS IAM 権限、それぞれが必要な理由、費用がかかるもの、追加の権限が必要な機能。
sidebar_position: 3
---

# IAM 権限

**対象読者：** InvenTag 用の IAM ポリシーをレビューまたは作成する人。

**このページを読むと：** InvenTag が必要とするものを過不足なく付与し、レビュー担当者に各権限を説明できるようになります。

手順を追ったセットアップについては、[読み取り専用アクセスを設定する](../guides/read-only-access.md)を参照してください。

## すべての実行に必要なもの {#what-every-run-needs}

| 権限 | 理由 | 備考 |
|---|---|---|
| `sts:GetCallerIdentity` | 認証情報がどのアカウントに属するかを調べます | AWS はすべての ID にこれを許可しているため、付与する必要はありません。 |
| `ec2:DescribeRegions` | 有効なリージョンを一覧にし、スキャンする各リージョンをチェックします | このチェックは、`--account-regions` を指定していてもすべてのリージョンで実行されます。チェックに失敗したリージョンは警告を出して省かれます。すべてのリージョンでこの呼び出しが拒否された場合は、すべてのリージョンがスキャンされます。 |
| `account:ListRegions` | `ec2:DescribeRegions` が失敗した場合に有効なリージョンを一覧にします | `ec2:DescribeRegions` が動作する場合は呼び出されません。 |
| `tag:GetResources` | タグ付けされたリソースを見つけます（Resource Groups Tagging API） | IAM のプレフィックスは `resourcegroupstaggingapi` ではなく `tag` です。 |
| `ce:GetCostAndUsage` | 支出のあるサービスを見つけます | **AWS はリクエストごとに課金します。** [Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を参照してください。1 回の実行での Cost Explorer へのリクエスト数：請求の検証（既定でオン）のためにアカウントごとに最大 1 回、`--enable-cost-analysis` を指定した場合はコストの推移のためにアカウントごとにさらに最大 2 回で、いずれもそのアカウント自身の認証情報を使います。両方を使う単一アカウントの実行では最大 3 回、`--no-billing-validation` を指定すると最大 2 回です。スロットリングされたリクエストは合計 10 回まで再試行され、再試行のたびに 1 回のリクエストとして数えられます。AWS はリクエストごとに課金します。拒否された場合、検出は請求データなしで続行します。`--no-billing-validation` は呼び出しを止め、その場合はこの権限を省けます。 |
| レポートに載せたい各サービスの `List*`、`Describe*`、`Get*` | サービスごとの検出 | たとえば `s3:ListAllMyBuckets`、`s3:GetBucketTagging`、`lambda:ListFunctions`、`dynamodb:ListTables`。AWS 管理ポリシー `ReadOnlyAccess` がこれらを含みます。 |

実際の AWS に対しては未検証です：`GetCallerIdentity` に権限が不要であること、Tagging API の IAM のプレフィックスが `tag` であること、`ReadOnlyAccess` が List、Describe、Get のアクションを含むこと。

実際の AWS に対しては未検証です：AWS が課金するリクエストの数と、再試行が課金されるかどうか。

## 一部の機能に必要なもの {#what-some-features-need}

| 機能 | 追加の権限 |
|---|---|
| ロールを通じたほかのアカウントのスキャン | それらのロールに対する `sts:AssumeRole` と、各アカウントでの、自分の ID を許可する信頼ポリシー |
| `--enable-cost-analysis` | `pricing:GetProducts` と `cloudwatch:GetMetricStatistics`（どちらもリポジトリのポリシーに含まれます）。また、コストの推移のために、アカウントごとにそのアカウント自身の認証情報で最大 2 回の `ce:GetCostAndUsage` リクエストを行います。 |
| `--finops-cost-allocation` | `ce:ListCostAllocationTags`（リポジトリのポリシーに含まれます）と `ce:GetCostAndUsage`。Cost Explorer へのリクエストはアカウントごとに最大 7 回で、いずれもそのアカウント自身の認証情報を使います。 |
| `--s3-bucket` | そのバケットに対する `s3:PutObject`（`aws:kms` を使う場合は、さらにそのキーに対する `kms:GenerateDataKey`） |

実際の AWS に対しては未検証です：ロールの引き受け、コスト分析、アップロードに必要な追加の権限がこれらだけであること。

プロジェクトがテストに使う暫定の一覧によれば、AWS 管理ポリシー `ReadOnlyAccess` はリポジトリのポリシーのすべてのアクションを含みますが、`sts:AssumeRole`、`s3:PutObject`、`kms:GenerateDataKey` は含みません。プロジェクトが AWS のポリシーそのもののコピーを得るまで、この一覧は暫定です。実際の AWS に対しては未検証です：この一覧が現在 `ReadOnlyAccess` が許可する内容であること。[ReadOnlyAccess だけで実行する](../guides/read-only-access.md#run-with-only-readonlyaccess)を参照してください。

`--finops-checks` に追加の権限は不要です。チェックはスキャンですでに得た行を読み、AWS を呼び出しません。

`--policy` と `inventag policy` に追加の権限は不要です。ポリシーファイルと状態スナップショットを読むだけで、AWS を呼び出しません。テストでは、ネットワークを遮断した状態でポリシーエンジンと `inventag policy check` を実行しています。`inventag policy` に認証情報は不要です。`--policy` を付けたスキャンに必要なのは、通常のスキャンと同じ権限です。

## アクションが拒否されたとき {#when-an-action-is-refused}

実行で IAM アクションの使用が許可されなかった場合、実行メモにはアカウントごとに 1 行の `Permissions:` 行が入ります。この行は各アクションを名指しし、レポートに何が欠けているかを示します。`--audit-output` のファイルには、同じ一覧がキー `permissions_denied` に入ります。何も拒否されなかった実行では、新たに表示・書き出しされるものはありません。フィールドとサンプルは[ReadOnlyAccess だけで実行する](../guides/read-only-access.md#the-permissions-line-and-permissions_denied)にあります。

## InvenTag が決して必要としないもの {#what-inventag-never-needs}

レポートをアップロードする場合のレポート用バケットへの `s3:PutObject` を除き、書き込み、作成、削除、タグ付けのアクションは一切必要ありません。レビュー担当者が InvenTag のポリシーにほかのものを見つけたら、削除してください。いずれにしても、InvenTag の読み取り専用ガードはそのような呼び出しをブロックします。コード内の 2 つのライブラリ関数は、自分の Python コードから呼び出した場合に AWS に書き込むことができます（CLI はこれらを呼び出しません）。[機能の状況](../getting-started/status.md#security-notes)を参照してください。

## リポジトリのポリシー {#the-policy-in-the-repository}

`config/defaults/iam-policy-read-only.json` は、コード内（`inventag/security/iam_policy.py`）の 123 の読み取りアクションの明示的な一覧から生成されるため、InvenTag が呼び出すものと一致します。`tag:GetResources`、`ce:GetCostAndUsage`、`pricing:GetProducts`、`lambda:GetFunctionConfiguration` を含みます。2 つ目のステートメントは、`apigateway:GET` を `/restapis`、`/domainnames`、`/usageplans` に対してだけ許可するため、API キーの値は読み取れません。

実際の AWS に対しては未検証です：この 3 つのパスに対する `apigateway:GET` が API キーの値を返さないこと。

v1.2.0 では、新しいサービスとリージョンのフォールバックのために次の 17 のアクションを追加しました：`account:ListRegions`、`appsync:ListGraphqlApis`、`athena:ListWorkGroups`、`autoscaling:DescribeAutoScalingGroups`、`backup:ListBackupVaults`、`cognito-idp:ListUserPools`、`ec2:DescribeNetworkInterfaces`、`ecr:DescribeRepositories`、`elasticbeanstalk:DescribeApplications`、`elasticbeanstalk:DescribeEnvironments`、`elasticfilesystem:DescribeFileSystems`、`elasticmapreduce:ListClusters`、`es:ListDomainNames`、`firehose:ListDeliveryStreams`、`kafka:ListClustersV2`、`redshift-serverless:ListNamespaces`、`redshift-serverless:ListWorkgroups`。また、`inventag` コマンドが呼び出さない `cloudtrail:LookupEvents` を削除しました。

その `OptionalS3ReportUpload` ステートメントは `s3:PutObject` を許可しますが、サーバー側暗号化を伴う場合に限ります。`YOUR-REPORTS-BUCKET-NAME` を自分のバケット名に置き換えるか、`--s3-bucket` を使わない場合はステートメントを削除してください。別の `--s3-key-prefix` を使う場合は、リソースも変更してください。

実際の AWS に対しては未検証です：このステートメントがサーバー側暗号化を伴うアップロードだけを許可すること。

## ポリシーをチェックする {#check-a-policy}

```bash
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::123456789012:role/InvenTagReadOnly \
  --action-names tag:GetResources ce:GetCostAndUsage s3:PutObject \
  --query "EvaluationResults[].[EvalActionName,EvalDecision]" --output table
```

最初の 2 つは `allowed` になるはずです。`s3:PutObject` が許可されるのは、`OptionalS3ReportUpload` ステートメントを自分のバケット名で残した場合だけです。

実際の AWS に対しては未検証です：このポリシーに対する `aws iam simulate-principal-policy` の出力。
