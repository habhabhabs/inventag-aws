---
title: 読み取り専用アクセスを設定する
description: IAM Identity Center または IAM ロールで、InvenTag に最小権限で読み取り専用の AWS ID を与え、何も変更できないことを確認します。
sidebar_position: 2
slug: /user-guides/production-safety
---

# 読み取り専用アクセスを設定する

**対象読者：** InvenTag が使う AWS の ID を作成する人。

**このページを読むと：** InvenTag 用の読み取り専用の ID を作成し、それがリソースを変更できないことを確認できるようになります。

## これが重要な理由 {#why-this-matters}

InvenTag に必要なのは読み取りのアクセスだけで、`--s3-bucket` でレポートをアップロードする場合はそれに加えて `s3:PutObject` が必要です。InvenTag には独自の読み取り専用ガードがあり、読み取りではない AWS 呼び出しを送信前にすべてブロックします。IAM ポリシーは独立した 2 つ目の安全網です。万一バグがガードをすり抜けても、AWS がその呼び出しを拒否します。InvenTag には必要以上のものを与えないでください。

実際の AWS に対しては未検証です：ガードをすり抜けた呼び出しを読み取り専用の IAM ポリシーが拒否すること。

## 方法 1：AWS 管理の ReadOnlyAccess と 3 つの追加（最も簡単） {#option-1-aws-managed-readonlyaccess-plus-three-extras-simplest}

1. AWS 管理ポリシー `ReadOnlyAccess` をアタッチします。
2. `ReadOnlyAccess` が含まない可能性のある呼び出しのために、次のインラインポリシーを追加します。

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvenTagExtras",
      "Effect": "Allow",
      "Action": [
        "tag:GetResources",
        "ce:GetCostAndUsage",
        "ec2:DescribeRegions"
      ],
      "Resource": "*"
    }
  ]
}
```

| アクション | InvenTag が必要とする理由 |
|---|---|
| `tag:GetResources` | Resource Groups Tagging API を通じて、タグ付けされたリソースを見つけます（IAM のプレフィックスは `tag` です）。 |
| `ce:GetCostAndUsage` | 支出のあるサービスを見つけます。 |
| `ec2:DescribeRegions` | アカウントで有効なリージョンを一覧にします。 |

AWS は Cost Explorer のリクエストごとに課金します：[Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を参照してください。

InvenTag は `account:ListRegions` も呼び出しますが、有効なリージョンを読み取るために、`ec2:DescribeRegions` が失敗した場合にだけ呼び出します。このフォールバックが必要なら追加してください。

`pricing:GetProducts` は `--enable-cost-analysis` を使う場合にだけ追加し（これは `ReadOnlyAccess` が含む `cloudwatch:GetMetricStatistics` も呼び出します）、`--s3-bucket` を使う場合はレポート用バケットへの `s3:PutObject` を追加します。

`--finops-cost-allocation` を使う場合は `ce:ListCostAllocationTags` を追加してください。実際の AWS に対しては未検証です：`ReadOnlyAccess` がこれを含むかどうか。

`ReadOnlyAccess` だけで実行するには、[ReadOnlyAccess だけで実行する](#run-with-only-readonlyaccess)を参照してください。

`ReadOnlyAccess` は範囲が広く、S3 のオブジェクトの一覧や、InvenTag が決して見ない一部の設定などのデータも読み取れます。組織にとって広すぎる場合は、方法 2 を使ってください。

AWS に対しては未検証です：管理ポリシー `ReadOnlyAccess` が現在許可する内容と、これらの呼び出しのうちどれを含むか。

## 方法 2：リポジトリにある、より狭いポリシー {#option-2-the-narrower-policy-in-the-repository}

`config/defaults/iam-policy-read-only.json` には、`tag:GetResources`、`ce:GetCostAndUsage`、`pricing:GetProducts` を含む 123 の具体的な読み取りアクションと、API のメタデータのみ（API キーは対象外）に対する `apigateway:GET` が載っています。コードが使うのと同じ一覧から生成されているため、InvenTag が呼び出すものと一致します。InvenTag が独自の呼び出しで一覧にするサービスのアクションと、[ネットワーク分析とセキュリティ分析](./network-and-security-analysis.md#permissions)のための `ec2:DescribeRouteTables` と `ec2:DescribeNetworkInterfaces` を含みます。古いバージョンのファイルをコピーしていた場合は、もう一度コピーしてください。アクションが欠けていても実行は止まりませんが、そのサービスや詳細が欠けます。

実際の AWS に対しては未検証です：`apigateway:GET` のステートメントにより、API キーの値を読み取れないこと。

その `OptionalS3ReportUpload` ステートメントは、`--s3-bucket` のために、サーバー側暗号化を伴う `s3:PutObject` を許可します。`YOUR-REPORTS-BUCKET-NAME` を自分のバケットに置き換えるか、レポートをアップロードしない場合はステートメントを削除してください。

実際の AWS に対しては未検証です：このステートメントがサーバー側暗号化を伴うアップロードだけを許可すること。

一覧取得のアクションが欠けている場合、InvenTag はそのサービスについて警告を 1 つログに出し、そのリソースなしで続行します。

```text
No permission for sqs (list_queues in us-east-1: AccessDenied). Resources of sqs are skipped; add the read permission to see them.
```

リソースの詳細のためのアクションが欠けている場合、検出は続行し、その詳細を空のままにします。

## ReadOnlyAccess だけで実行する {#run-with-only-readonlyaccess}

ID に AWS 管理ポリシー `ReadOnlyAccess` だけをアタッチし、ほかに何も追加しないこともできます。このセクションでは、何が動作し何が動作しないか、そして AWS がアクションを拒否したときに InvenTag が何を表示するかを説明します。

このセクションのポリシーの一覧は暫定（PROVISIONAL）です。プロジェクトは、AWS のリファレンスページ（ポリシーのバージョン v192、2026 年 11 月 13 日）から手で書き起こした `ReadOnlyAccess` のアクションの一覧に対して InvenTag をテストしています。プロジェクトが AWS のポリシーそのもののコピーを得るまで、この一覧は暫定です。実際の AWS に対しては未検証です：この一覧が現在 `ReadOnlyAccess` が許可する内容であることと、`ReadOnlyAccess` だけをアタッチしたスキャン。

### 動作するもの {#what-works}

暫定の一覧によれば、`ReadOnlyAccess` は `config/defaults/iam-policy-read-only.json` の 123 の読み取りアクションのすべてと、`apigateway:GET` を含みます。これには `tag:GetResources`、`ce:GetCostAndUsage`、`ec2:DescribeRegions` が含まれるため、方法 1 の 3 つの追加は必須ではなく保険です。

テストでは、これらのアクションだけを持つ 1 つのアカウントのスキャンは終了コード 0 で終了します。AWS が拒否する呼び出しはありません。ログに `No permission for` の警告はなく、テストで作成したすべてのリソースがレポートに載ります。これは `--create-excel --create-word` の場合にも、`--enable-network-analysis`、`--enable-security-analysis`、`--enable-cost-analysis`、請求の検証を加えた場合にも成り立ちます。

### ReadOnlyAccess が含まない 3 つのアクション {#three-actions-that-readonlyaccess-does-not-include}

| アクション | 必要になる場面（これのみ） | ない場合に起きること |
|---|---|---|
| `sts:AssumeRole` | ロールを通じたほかのアカウントのスキャン（`role_arn` または `--cross-account-role`） | そのアカウントが失敗します。InvenTag はほかのアカウントをスキャンします。実行は終了コード 0 で終了し、`--fail-on-account-error` を指定した場合は終了コード 5 です。 |
| `s3:PutObject` | `--s3-bucket` によるレポートのアップロード | アップロードが失敗し、レポートはローカルの出力フォルダーに残ります。実行は終了コード 1 で終了します。 |
| `kms:GenerateDataKey` | `--s3-encryption aws:kms` と KMS キーによるレポートのアップロード | テストしていません。 |

実際の AWS に対しては未検証です：`kms:GenerateDataKey` が拒否されるとアップロードが止まることと、そのとき S3 が示すアクション。シミュレートした AWS のもとでは、失敗したアップロードは `s3:PutObject` とだけ示されます。

### 呼び出しを拒否しうるほかのもの {#what-else-can-refuse-a-call}

`ReadOnlyAccess` を持つ ID でも拒否されることがあります。InvenTag が互いに区別できない原因は次のとおりです。

- サービスコントロールポリシーまたはアクセス許可の境界
- リソースのポリシー（たとえば KMS キーポリシーやバケットポリシー）
- アカウントで有効になっていないリージョンやサービス
- `ReadOnlyAccess` の新しいバージョン（AWS はこのポリシーを変更します）

実際の AWS に対しては未検証です：これらの原因と、そのうちどれを AWS がアクセス拒否として報告するか。

方法 2 のリポジトリのポリシーが、権限が最も少ない選択肢です。`ReadOnlyAccess` は InvenTag に必要な範囲より広く、たとえば `s3:Get*` を含みます。ポリシーが何を許可していても、オブジェクトの内容やシークレットを返す呼び出しは読み取り専用ガードが拒否します。

### アクションが拒否されたとき {#when-an-action-is-refused}

アクションが拒否されても、実行は止まりません。実行は次のように動作します。

| 拒否されたもの | 実行の動作 |
|---|---|
| 1 つのアカウントの `sts:AssumeRole` | そのアカウントが理由とともに失敗します。ほかのアカウントはスキャンされます。 |
| `ec2:DescribeRegions` | InvenTag は `account:ListRegions` に問い合わせます。それも失敗した場合は、すべてのリージョンをスキャンします。 |
| サービスの一覧取得 | そのサービスについて警告が 1 つ出ます。実行メモには `Not read` と示されます。次の変更レポートは、その一覧取得を除外します。 |
| リソースの詳細の呼び出し | 行は残り、詳細は空になります。実行メモにリソースの数が示されます。 |
| `tag:GetResources` | 警告が 1 つ出ます。スキャンはサービスの一覧取得で続行します。 |
| `ce:GetCostAndUsage` | 警告が 1 つ出ます。請求のチェックは省かれます。 |
| `--enable-cost-analysis` での `pricing:GetProducts` | 警告が 1 つ出ます。コストの推定値が欠けます。 |
| `--s3-bucket` での `s3:PutObject` | アップロードが失敗します。終了コード 1。 |

`sts:GetCallerIdentity` だけが許可されている場合、実行は完了します。レポートもスナップショットも書き出さず、ログには `No resources to report: nothing could be read` と表示されます。終了コードは 0 です。`--fail-on-account-error` を指定していても、すべての一覧取得が拒否されたアカウントはスキャン済みとして数えられ、実行は終了コード 0 で終了します。何も読み取れなかったときに CI ジョブを失敗させるには、`--fail-if-empty` を追加してください。

### Permissions の行と permissions_denied {#the-permissions-line-and-permissions_denied}

実行で IAM アクションの使用が許可されなかった場合、実行メモにはアカウントごとに 1 行が入ります。この行はコンソールと、Excel レポートの「Run notes」に表示されます。各アクションを名指しし、レポートに何が欠けているかと、`ReadOnlyAccess` がそのアクションを含むかどうかを示します。何も拒否されなかった実行では、この行は表示されません。次は、引き受けられないロールについての行です（オフライン実行のサンプル）。

```text
Permissions: 1 action(s) were not allowed for account 222222222222: sts:AssumeRole. Effect: the account was not scanned. sts:AssumeRole is not in ReadOnlyAccess; it is needed only for scanning other accounts through a role.
```

この行は InvenTag 自身の言葉で書かれ、AWS のエラーのテキストは含みません。InvenTag が IAM アクションを知らない呼び出しは API の名前で示され、`(IAM action not known to InvenTag)` という語が付きます。

`--s3-bucket` によるレポートのアップロードには、スキャンしたアカウントの認証情報ではなく、既定の認証情報が使われます。S3 がそれを拒否した場合、行にはアカウントは示されず、レポートをアップロードする ID が示されます（テストのサンプル）。

```text
Permissions: 1 action(s) were not allowed for the identity that uploads the reports (the default credentials): s3:PutObject. Effect: the reports were not uploaded. s3:PutObject is not in ReadOnlyAccess; it is needed only for uploading the reports (--s3-bucket).
```

`--audit-output` を使うと、ファイルにはキー `permissions_denied` も入ります。このキーは何かが拒否された場合にのみ存在します。各エントリには次のフィールドがあります。

```json
{
  "permissions_denied": [
    {
      "account": "123456789012",
      "action": "s3:GetBucketLocation",
      "service": "s3",
      "operation": "GetBucketLocation",
      "regions": ["us-east-1"],
      "kind": "detail"
    }
  ]
}
```

| フィールド | 意味 |
|---|---|
| `account` | アカウント ID。種類が `upload` の場合は空です。アップロードには、スキャンしたアカウントのものではなく既定の認証情報が使われるためです。 |
| `action` | IAM アクション。InvenTag が知らない場合は `null`。 |
| `service`、`operation` | 拒否された呼び出しの AWS API の名前。 |
| `regions` | 呼び出しが拒否されたリージョン。種類が `role` のように、リージョンのないエントリでは空です。 |
| `kind` | `role`、`listing`、`detail`、`tagging`、`billing`、`pricing`、`analysis`、`upload` のいずれか。 |

一覧はアカウントとアクションの順に並べ替えられます。InvenTag は、これを作るために AWS の追加の呼び出しは行いません。実際の AWS に対しては未検証です：示されるアクションが InvenTag の表のものであることと、サービスコントロールポリシーやアクセス許可の境界による拒否もアクションとして示されること。

この行には `ec2:DescribeRegions` と `account:ListRegions` は載りません。[機能の状況](../getting-started/status.md#when-a-run-goes-wrong)を参照してください。

## 読み取り専用ガードがブロックするもの {#what-the-read-only-guard-blocks}

InvenTag は、プロセス内のすべての AWS 呼び出しを送信前にチェックします。許可するのは、名前が `List`、`Describe`、`Get`、`Head`、`Lookup`、`Search`、`BatchGet` で始まるオペレーションと、ほかのアカウントにアクセスするための `sts:AssumeRole` だけです。オフにすることはできません。

読み取りのように見えても、シークレットや顧客のデータを返すオペレーションがあります。ガードはそれらもブロックするため、範囲の広いポリシーでも InvenTag を通じてそれらが漏れることはありません。例：`secretsmanager:GetSecretValue`、`ssm:GetParameter`、`s3:GetObject`、`dynamodb:GetItem`、`lambda:GetFunction`（コードのダウンロードリンクを返します）、`cloudformation:GetTemplate`、`ec2:GetLaunchTemplateData`、`glue:GetConnection`、Athena のクエリ結果。値を伴う API キーと、ユーザーデータに対する `ec2:DescribeInstanceAttribute` もブロックし、署名付き URL とデータベースの認証トークンも同じルールでチェックします。ガードはオペレーションを名前で判断します。新しい AWS SDK で追加されたオペレーションは、名前が読み取りのような形で始まっていれば、InvenTag のリリースがそれを名指しするまで許可されます。名前は `inventag --validate-operations <service>:<Operation>` で確認できます。答えがパラメーターに依存する場合はルールが示されます：`apigateway:GetApiKeys` は `ALLOWED` と `blocked when includeValues=true` を、`ec2:DescribeInstanceAttribute` は `ALLOWED` と `blocked when Attribute=userdata` を示します。ガードがこれらをブロックするのは、そのパラメーター付きで呼び出された場合だけです。

IAM Identity Center（SSO）とウェブ ID のプロファイルは、ガードのもとで動作します。ガードは、サインインのステップがトークンを認証情報と交換することだけを許可し、それ以外は許可しません。

AWS IAM Identity Center に対しては未検証です：実際の SSO またはウェブ ID のプロファイルでのサインイン。

Python ライブラリの 2 つの関数は、自分のコードから呼び出した場合に AWS に書き込むことができます。`inventag` コマンドはこれらを決して呼び出さず、コマンドの実行ではガードがこれらをブロックします。`CredentialManager.setup_cross_account_roles()` は IAM ロールを作成し、`allow_iam_writes=True` の場合にのみ実行されます。S3 ライフサイクルのヘルパーはバケットのルールを変更し、`allow_bucket_writes=True` の場合にのみ実行されます。

## IAM Identity Center（SSO）を使う場合 {#with-iam-identity-center-sso}

ポリシーを含む許可セットを作成し、スキャンしたいすべてのアカウントに割り当てます。

```bash
aws sso-admin create-permission-set \
  --instance-arn arn:aws:sso:::instance/ssoins-EXAMPLE \
  --name InvenTagReadOnly \
  --description "Read-only access for InvenTag"

aws sso-admin attach-managed-policy-to-permission-set \
  --instance-arn arn:aws:sso:::instance/ssoins-EXAMPLE \
  --permission-set-arn arn:aws:sso:::permissionSet/ssoins-EXAMPLE/ps-EXAMPLE \
  --managed-policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess

aws sso-admin put-inline-policy-to-permission-set \
  --instance-arn arn:aws:sso:::instance/ssoins-EXAMPLE \
  --permission-set-arn arn:aws:sso:::permissionSet/ssoins-EXAMPLE/ps-EXAMPLE \
  --inline-policy file://inventag-extras.json
```

実際の AWS に対しては未検証です：`aws sso-admin` コマンドと、それが作成する許可セット。

AWS に対しては未検証です：管理ポリシー `ReadOnlyAccess` が現在許可する内容と、これらの呼び出しのうちどれを含むか。

その後、`aws sso login --profile <profile>` でサインインし、`AWS_PROFILE=<profile>` で InvenTag を実行します。

AWS CLI に対しては未検証です：このセクションのサインインのコマンド。

## 各アカウントの IAM ロールを使う場合 {#with-an-iam-role-in-each-account}

多数のアカウントをスキャンする場合は、すべてのアカウントに同じ名前のロール（たとえば `InvenTagReadOnly`）を作成します。ポリシーをアタッチし、スキャンに使う ID だけがそれを引き受けられるようにします。そのための信頼ポリシーは次のようになります。

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::999999999999:role/InvenTagScanner" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

`999999999999:role/InvenTagScanner` を、InvenTag を実行する ID に置き換えてください。スキャンに使う ID 自体に必要なのは、それらのロールに対する `sts:AssumeRole` だけです。

実際の AWS に対しては未検証です：スキャンには信頼ポリシーと `sts:AssumeRole` だけで足りること。

## 書き込めないことを確認する {#check-that-it-cannot-write}

IAM ポリシーシミュレーターを使って、書き込みが拒否されることを確認します。

```bash title="Terminal"
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::123456789012:role/InvenTagReadOnly \
  --action-names s3:PutObject ec2:TerminateInstances \
  --query "EvaluationResults[].[EvalActionName,EvalDecision]" --output table
```

どちらも `implicitDeny` または `explicitDeny` と表示されるはずです。

実際の AWS に対しては未検証です：この 2 つのアクションに対するポリシーシミュレーターの結果。

InvenTag のガードに、どのオペレーションを許可するかを尋ねることもできます（オフライン実行の出力例）。

```text title="Output"
ALLOWED  ec2:DescribeInstances (read-only prefix)
ALLOWED  s3:GetBucketTagging (read-only prefix)
BLOCKED  s3:PutObject (operation is not on the read-only allowlist)
BLOCKED  secretsmanager:GetSecretValue (operation returns secrets, signed URLs or customer data)
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

実際の実行で何が呼び出されたかを見るには、`--audit-output audit.json` を追加します。オフライン実行からの抜粋（サンプルデータ）：

```json title="audit.json (first operations shown)"
{
  "read_only_enforced": true,
  "started_at": "2026-11-12T09:00:00+00:00",
  "generated_at": "2026-11-12T09:00:00+00:00",
  "allowed_prefixes": [
    "List",
    "Describe",
    "Get",
    "Head",
    "Lookup",
    "Search",
    "BatchGet"
  ],
  "total_calls": 96,
  "allowed_calls": 96,
  "blocked_calls": 0,
  "operations": [
    {
      "service": "acm",
      "operation": "ListCertificates",
      "allowed": true,
      "count": 1
    },
    {
      "service": "apigateway",
      "operation": "GetRestApis",
      "allowed": true,
      "count": 1
    },
    {
      "service": "appsync",
      "operation": "ListGraphqlApis",
      "allowed": true,
      "count": 1
    },
    {
      "service": "athena",
      "operation": "ListWorkGroups",
      "allowed": true,
      "count": 1
    },
    {
      "service": "autoscaling",
      "operation": "DescribeAutoScalingGroups",
      "allowed": true,
      "count": 1
    },
    {
      "service": "backup",
      "operation": "ListBackupVaults",
      "allowed": true,
      "count": 1
    },
    "..."
  ],
  "blocked": []
}
```

## セキュリティインシデントの後に {#after-a-security-incident}

認証情報や依存関係が侵害された疑いがある場合は、InvenTag が使った認証情報をローテーションまたは失効させ、その ID からの予期しない呼び出しがないか AWS CloudTrail を確認し、ID を読み取り専用のままにしてください。詳しくは[セキュリティ](../security/index.md)のページを参照してください。

## 次のステップ {#next-steps}

- [IAM 権限リファレンス](../reference/iam-permissions.md)
- [複数のアカウントをスキャンする](./scan-multiple-accounts.md)
