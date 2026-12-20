---
title: よくある問題を解決する
description: InvenTag でよく遭遇するエラー（認証情報、権限、リージョン、スロットリング、テンプレート、設定ファイル）を、実際のメッセージとその解決方法とともに。
sidebar_position: 8
---

# よくある問題を解決する

**対象読者：** 何かがうまくいかず、最短で解決したい人。

**このページを読むと：** 表示されたメッセージを見分け、その原因を解決できるようになります。

以下のメッセージは、オフライン実行による実際の InvenTag の出力です（サンプルデータ）。期限切れのトークンのように、AWS のエラーをオフラインで発生させられない場合は、AWS のエラー応答をそのままシミュレートし、InvenTag がそれをどう報告したかを記録しました。それらのブロックには「simulated AWS error response」と記しています。

各ステップを見るには `--verbose` を、すべての AWS 呼び出しを見るには `--debug`（または `-vv`）を追加してください。デバッグログはシークレットをマスクしますが、機密として扱ってください。

## スキャンが開始されなかった {#no-scan-started}

### `inventag` だけを実行するとヘルプページが表示される {#inventag-alone-prints-the-help-page}

```text title="Output"
inventag: error: no option was given, so no scan was started. For the scan that a bare 'inventag' ran before v1.5.0, run: inventag --create-excel
```

v1.5.0 以降、オプションなしの `inventag` はヘルプページを表示して終了コード 2 で終了します。オプションを追加してください。以前 `inventag` が実行していたスキャンを行うには、`inventag --create-excel` を実行します。

## 認証情報 {#credentials}

### 認証情報が見つからない {#no-credentials-found}

```text title="Output"
inventag.cli.main - ERROR - ❌ No AWS credentials found!
inventag.cli.main - ERROR -    Solutions:
inventag.cli.main - ERROR -    1. Run 'aws configure' to set up credentials
inventag.cli.main - ERROR -    2. Set AWS environment variables:
inventag.cli.main - ERROR -       export AWS_ACCESS_KEY_ID=your-key
inventag.cli.main - ERROR -       export AWS_SECRET_ACCESS_KEY=your-secret
inventag.cli.main - ERROR -    3. Use IAM roles if running on EC2/ECS/Lambda
inventag.cli.main - ERROR -    4. Use --accounts-prompt for interactive setup
inventag.cli.main - ERROR -    5. If you use AWS SSO, run 'aws sso login --profile <name>' and set AWS_PROFILE=<name>, or name the profile in an accounts file
inventag - ERROR - ❌ Cannot proceed with invalid AWS credentials
inventag - ERROR - 💡 Use --accounts-prompt for interactive credential setup
inventag - ERROR - 💡 Or use --skip-credential-validation to bypass this check
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

**解決方法：** サインインします。たとえば `aws sso login --profile my-readonly` と `export AWS_PROFILE=my-readonly` を実行し、`aws sts get-caller-identity` で確認します。

AWS CLI に対しては未検証です：この解決方法のコマンド。

### 認証情報の期限切れまたは無効 {#expired-or-invalid-credentials}

```text title="Output (simulated AWS error response)"
inventag.cli.main - ERROR - ❌ AWS credential validation failed!
inventag.cli.main - ERROR -    Issue: Invalid or expired security token
inventag.cli.main - ERROR -    Solutions:
inventag.cli.main - ERROR -    1. Run 'aws configure' to set up credentials
inventag.cli.main - ERROR -    2. Check if your access keys are correct
inventag.cli.main - ERROR -    3. If using temporary credentials, they may have expired
inventag.cli.main - ERROR -    4. If using AWS SSO, run 'aws sso login'
inventag.cli.main - ERROR -
inventag.cli.main - ERROR - 💡 Quick diagnostic commands:
inventag.cli.main - ERROR -    aws configure list          # Show current config
inventag.cli.main - ERROR -    aws sts get-caller-identity # Test credentials
inventag.cli.main - ERROR -    aws configure               # Set up new credentials
inventag - ERROR - ❌ Cannot proceed with invalid AWS credentials
inventag - ERROR - 💡 Use --accounts-prompt for interactive credential setup
inventag - ERROR - 💡 Or use --skip-credential-validation to bypass this check
```

```bash title="Terminal"
echo $?
```

```text title="Output (simulated AWS error response)"
1
```

**解決方法：** もう一度サインインする（`aws sso login --profile <name>`）か、一時的なキーを更新します。アクセスキーを使っている場合は、`aws configure list` で確認してください。

AWS CLI に対しては未検証です：この解決方法のコマンド。

ログインの期限が切れた IAM Identity Center（SSO）のプロファイルでは、実行は終了コード 1 で止まり、`aws sso login --profile <name>` を示すメッセージが表示されます。トレースバックは表示されません。

AWS IAM Identity Center に対しては未検証です：トークンの期限切れ時のメッセージ。

### ロールを引き受けられない {#a-role-cannot-be-assumed}

**表示される内容：** ログに次の内容があり、レポートにはそのアカウントがありません。

```text
inventag.core.cloud_bom_generator.CloudBOMGenerator - ERROR - Failed to establish context for account 999999999999: Role assumption failed for account 999999999999: An error occurred (AccessDenied) when calling the AssumeRole operation: ...
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Skipping account 999999999999 due to invalid session
```

ほかのアカウントが成功した場合、InvenTag はそれらのレポートを書き出し、**終了コード 0 で終了**します。`--fail-on-account-error` を指定した場合は終了コード 5 です。`Summary` シートと Word レポートには、そのアカウントを示す「Run notes」セクションがあり、ログの最後には次の一覧が表示されます。

```text
1 of 2 account(s) finished and were saved. Run the same command with --resume within 24 hours to scan only the other 1.
1 account(s) were not scanned, or only partly. The report does not include them:
  - 222222222222 (Dev): Context establishment failed: Role assumption failed for account 222222222222: ...
```

すべてのアカウントが失敗した場合は、終了コード 1 で終了し、レポートは書き出されません：`Resource discovery failed for all 1 configured account(s); no report was generated`。（シミュレートした AWS のエラーを使ったオフライン実行のメッセージのテキストです。）

**解決方法：** ロールの ARN を確認し、ロールの信頼ポリシーが自分の ID を許可していることを確認します。InvenTag は、別のアカウントに属する認証情報でそのアカウントをスキャンすることはないため、ロールが機能するまでそのアカウントは省かれます。その後、同じコマンドを `--resume` 付きで実行すると、欠けているアカウントだけをスキャンします。

### ターミナルなしで、MFA コードが必要なプロファイルを使う {#a-profile-that-needs-an-mfa-code-without-a-terminal}

プロファイル（既定のもの、またはアカウントファイルで指定したもの）に `mfa_serial` があり、InvenTag がターミナルなし（CI のジョブ、パイプ、スケジュールされたタスク）で実行される場合、実行はコードを待たずに、メッセージを出してすぐに止まります。既定の認証情報の場合：

```text
❌ Profile 'mfa1' needs an MFA code, and there is no terminal to type it.
   Run InvenTag in a terminal, or get temporary credentials first and set AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY and AWS_SESSION_TOKEN:
   aws sts get-session-token --serial-number <MFA device ARN> --token-code <code>
```

アカウントファイルのエントリの場合、そのアカウントは `Profile 'mfa1' for account 123456789012 needs an MFA code, and there is no terminal to type it in. ...` で失敗し、ほかのアカウントはスキャンされます。使えるアカウントがない場合は終了コード 1 です。`--validate-credentials` も同じようにチェックします。ターミナルがある場合は、以前と同じようにコードを尋ねられます。実際の AWS に対しては未検証です：実際の MFA デバイス。

**解決方法：** InvenTag をターミナルで実行するか、`aws sts get-session-token` による一時的な認証情報を使ってください。

### アカウントファイルなしのロール名 {#a-role-name-without-an-accounts-file}

```text title="Output"
inventag.cli.main - ERROR - --cross-account-role was given a role name without --accounts-file. Pass a full role ARN (arn:aws:iam::<account-id>:role/<name>), or list the target account IDs in --accounts-file.
```

```bash title="Terminal"
echo $?
```

```text title="Output"
2
```

**解決方法：** 完全なロールの ARN を渡すか、アカウント ID を書いた `--accounts-file` を追加してください。

## 権限 {#permissions}

### Cost Explorer へのアクセスが拒否された {#cost-explorer-access-denied}

InvenTag は請求データなしで続行し、実行は成功するため、問題を見落としやすくなります。既定の実行では原因を示す警告が 1 つ表示され、`--debug` を付けると AWS のエラーテキストが加わります。

```text title="Output (simulated AWS error response)"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
[AWS Account 123456789012 (moto)] inventag.discovery.inventory - WARNING - Cost Explorer was denied (AccessDeniedException), so billing data is missing and billing checks are skipped. Allow ce:GetCostAndUsage for this role.
Data exported to bom_output/multi_account_bom_20261112_090000.xlsx
inventag - WARNING - Notes about this run:
inventag - WARNING -   - Permissions: 1 action(s) were not allowed for account 123456789012: ce:GetCostAndUsage. Effect: billing checks are skipped. All of them are in the AWS managed policy ReadOnlyAccess.
```

```bash title="Terminal"
echo $?
```

```text title="Output (simulated AWS error response)"
0
```

```bash title="Terminal"
# the same run with --debug, lines that mention AccessDeniedException
```

```text title="Output (simulated AWS error response)"
[AWS Account 123456789012 (moto)] inventag.discovery.inventory - WARNING - Cost Explorer was denied (AccessDeniedException), so billing data is missing and billing checks are skipped. Allow ce:GetCostAndUsage for this role.
[AWS Account 123456789012 (moto)] inventag.discovery.inventory - DEBUG - Cost Explorer detail: An error occurred (AccessDeniedException) when calling the GetCostAndUsage operation: User: arn:aws:sts::123456789012:assumed-role/InvenTagReadOnly/session is not authorized to perform: ce:GetCostAndUsage
[AWS Account 123456789012 (moto)] inventag.discovery.comprehensive_discovery - DEBUG - Cost Explorer detail: An error occurred (AccessDeniedException) when calling the GetCostAndUsage operation: User: arn:aws:sts::123456789012:assumed-role/InvenTagReadOnly/session is not authorized to perform: ce:GetCostAndUsage
```

実行メモの `Permissions:` の行に、拒否されたアクションが示されます。[実行メモに Permissions の行がある](#the-run-notes-have-a-permissions-line)を参照してください。

**解決方法：** ポリシーに `ce:GetCostAndUsage` を追加するか、請求データが欠けることを受け入れてください。

### サービスや列が空になっている {#a-service-or-column-is-empty}

**原因：** ID に、そのサービスの `List*`、`Describe*`、`Get*` の権限がありません。一覧取得の呼び出しの場合、InvenTag はそのサービスについて警告を 1 つログに出し、そのリソースなしで続行します。

```text
No permission for sqs (list_queues in us-east-1: AccessDenied). Resources of sqs are skipped; add the read permission to see them.
```

リソースの 1 つの詳細（バケットのロケーション、関数の設定）を埋める呼び出しの場合、検出はリソースを保持してその詳細を空のままにし、レポートの「Run notes」でそのことを示します。

```text
Details of 5 resource(s) in account 111111111111 could not be read, so those rows have some fields missing: lambda GetFunctionConfiguration in us-east-1 (throttled, 2); s3 GetBucketLocation in us-east-1 (denied, 3).
```

AWS のエラーはデバッグレベルでログに記録されます。確認するには、同じ ID で対応する AWS CLI の呼び出しを実行してください。

**解決方法：** InvenTag が行うすべての呼び出しを含む `config/defaults/iam-policy-read-only.json` のポリシーを使ってください。[IAM 権限](../reference/iam-permissions.md)を参照してください。

### 実行メモに Permissions の行がある {#the-run-notes-have-a-permissions-line}

**表示される内容：** 実行メモに `Permissions:` で始まる行があります。実行後のコンソールと、Excel レポートの「Run notes」に表示されます。IAM アクションの使用が許可されなかったアカウントごとに 1 行です。何も拒否されなかった実行では、この行は表示されません。次は、5 つのアクションが欠けたポリシーでのオフライン実行の行です（サンプルデータ）。

```text
Permissions: 5 action(s) were not allowed for account 123456789012: ce:GetCostAndUsage, lambda:GetFunctionConfiguration, pricing:GetProducts, s3:GetBucketLocation, tag:GetResources. Effect: some rows lack details; tags from the Tagging API are missing; billing checks are skipped; cost estimates are missing. All of them are in the AWS managed policy ReadOnlyAccess.
```

この行は、各アクションを並べ替えて示します。`Effect:` の後には、レポートに何が欠けているかが書かれます。最後の文は、AWS 管理ポリシー `ReadOnlyAccess` がそれらのアクションを含むかどうかを示します。InvenTag が知っている IAM アクションのない呼び出しは、API の名前で示され、`(IAM action not known to InvenTag)` が付きます。

**原因：** ID がそれらのアクションを使えない可能性があります。InvenTag にわかるのは、AWS が呼び出しを拒否したことだけです。拒否したのが ID のポリシーか、サービスコントロールポリシーか、アクセス許可の境界かは区別できません。

実際の AWS に対しては未検証です：示されるアクションが InvenTag 自身の表のものであることと、サービスコントロールポリシーやアクセス許可の境界による拒否もアクションとして示されること。

**解決方法：** 示されたアクションをポリシーに追加するか、`Effect` のテキストが示すものがレポートに欠けることを受け入れてください。同じ一覧が、`--audit-output` のファイルのキー `permissions_denied` にあります。[ReadOnlyAccess だけで実行する](./read-only-access.md#run-with-only-readonlyaccess)を参照してください。

### 読み取り専用ガードにブロックされた {#blocked-by-the-read-only-guard}

**表示される内容：** ログに `Read-only guard blocked <service>:<Operation>` があり、`Blocked AWS operation <service>:<Operation>` で始まるエラーが表示されます。

**原因：** 読み取りではない呼び出し、またはシークレットや顧客のデータを返す読み取り（たとえば `cloudformation:GetTemplate` や `ssm:GetParameter`）が、ガードに到達しました。通常の実行では起きないはずです。起きた場合、InvenTag はブロックしたオペレーションを示し、それが InvenTag の欠陥であることを述べるエラーの行を 1 つログに出し（スキャン中にブロックした場合はレポートの「Run notes」にも示されます）、実行は終了コード 0 で終了します。オペレーションの名前を添えて issue を作成してください。[読み取り専用ガードがブロックするもの](./read-only-access.md#what-the-read-only-guard-blocks)を参照してください。

**解決方法：** `inventag --validate-operations <service>:<Operation>` でどのオペレーションだったかを確認してください。ガードをオフにすることはできません。

## リージョン {#regions}

### アカウントでリージョンが有効になっていない {#a-region-is-not-enabled-for-the-account}

```text title="Output (simulated AWS error response)"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Region ap-east-1 test failed: An error occurred (AuthFailure) when calling the DescribeRegions operation: AWS was not able to validate the provided access credentials
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Data exported to bom_output/multi_account_bom_20261112_090000.xlsx
inventag - WARNING - Notes about this run:
inventag - WARNING -   - Regions skipped in account 123456789012 because the region check (ec2:DescribeRegions) was denied or failed there: ap-east-1.
```

```bash title="Terminal"
echo $?
```

```text title="Output (simulated AWS error response)"
0
```

実行は、使えるリージョンで続行します。

**解決方法：** `--account-regions` からそのリージョンを削除するか、AWS コンソール（Account settings、AWS Regions）でアカウントに対してそのリージョンを有効にしてください。

実際の AWS に対しては未検証です：リージョンを有効にするコンソールのパス。

### リージョン名の入力ミス {#a-region-name-is-misspelled}

`--account-regions` の `us-east-9` のように、リージョンのチェックに失敗し、インストールされている boto3 も知らないリージョン名は、有効なリージョンを一覧表示するコマンドとともに 1 回だけ示されます。

```text
Region 'us-east-9' could not be checked and the installed boto3 does not know it: check its spelling in --account-regions or in the accounts file, or, if it is a new AWS region, upgrade boto3. To list the regions of your account, run: aws ec2 describe-regions --query 'Regions[].RegionName' --output text
```

実行は終了コード 0 で終了します。ほかのリージョンが使える場合はそれらがスキャンされ、「Run notes」には `Regions not scanned in account 123456789012 because their region check failed and the installed boto3 does not know them (a misspelled name, or a region newer than boto3): us-east-9.` と示されます。boto3 が知らなくても AWS が応答するリージョンはスキャンされます。

**解決方法：** リージョン名を修正してください。

### 別のパーティションのリージョン {#a-region-of-another-partition}

商用パーティションの認証情報で `--account-regions` に中国（`cn-`）や GovCloud（`us-gov-`）のリージョンを指定した場合（またはその逆）、それが 1 回だけ示されます。

```text
Region 'cn-north-1' is in the aws-cn partition, but the credentials of account 123456789012 are for the aws partition, so it cannot be scanned with them; scan it with credentials of that partition.
```

そのリージョンはそれでも試され、実行は終了コード 0 で終了します。アカウントのチェック（`sts:GetCallerIdentity`）には、スキャンするパーティションの STS エンドポイントが使われます。実際の AWS に対しては未検証です：GovCloud と中国の認証情報。

**解決方法：** そのリージョンは、そのパーティションの認証情報を使った別の実行でスキャンしてください。

### リージョンの一覧を読み取れない {#the-list-of-regions-cannot-be-read}

`ec2:DescribeRegions` が失敗した場合、InvenTag は `account:ListRegions` に問い合わせ、その後パーティションのすべてのリージョンを試します。

```text
ec2:DescribeRegions failed (An error occurred (UnauthorizedOperation) when calling the DescribeRegions operation: ...); trying account:ListRegions instead.
account:ListRegions failed (An error occurred (AccessDeniedException) when calling the ListRegions operation: ...).
Could not read the account's enabled regions. Trying all 34 regions of the aws partition known to botocore; regions the account has not enabled will fail the access check and be skipped. Use --account-regions to choose.
```

各リージョンのアクセスチェックも `ec2:DescribeRegions` を使います。すべてのリージョンでこれが拒否された場合、InvenTag はどのリージョンが使えるかを判断できません。

```text
ec2:DescribeRegions is denied in every region, so region access cannot be checked; scanning all 34 regions.
```

リージョンの数は、インストールされている AWS SDK（botocore）によるもので、そのバージョンによって変わります。

**解決方法：** `ec2:DescribeRegions` を許可するか、`--account-regions` でリージョンを指定してください。

## スロットリング {#throttling}

一度に多くのリクエストが届くと、AWS はそれらを遅らせます。AWS SDK（ソフトウェア開発キット）は自動的に、合計 10 回まで再試行します。それでも一覧取得が失敗した場合、InvenTag はそのサービスとリージョンについて警告をログに出し、そこにあるリソースがレポートから欠ける可能性があります。

```text
sqs list_queues in us-east-1 failed (ThrottlingException); its resources there may be incomplete.
```

**解決方法：** 一度に送るリクエストを減らす（`--concurrency 16`）、同時にスキャンするアカウントを減らす（`--max-concurrent-accounts 2`）、スキャンするリージョンを減らす、または大きなアカウントにより多くの時間を与える（`--account-processing-timeout 3600`）。

InvenTag は、スロットリングの応答を受けると、そのサービスとリージョンについて自身の上限も下げます。[同時実行](./run-a-scan.md#when-aws-throttles)を参照してください。

実際の AWS に対しては未検証です：一度に扱うリクエスト、アカウント、リージョンを減らすとスロットリングが減ること。

## 制限時間と部分的な結果 {#time-limits-and-partial-results}

### アカウントが時間切れになる {#an-account-runs-out-of-time}

```text
Resource discovery failed for account 123456789012: timed out after 60 seconds (--account-processing-timeout); the 1302 resource(s) found before the limit are in the report, other resources of this account may be missing (45 service/region listing(s) did not finish)
```

そのアカウントは失敗として数えられますが、制限時間までに見つかったリソースはレポートに載り、「Run notes」にはそのアカウントが示されます。ほかのアカウントは保持されます。どのアカウントも完了しなかった場合でも、InvenTag はレポートを書き出し、`No account finished within its time limit (--account-processing-timeout)` をログに出して、終了コード 1 で終了します。（制限時間 60 秒のオフライン実行のメッセージのテキストです。）

`--concurrency` のもとで空きを待っているリクエストも、制限時間に数えられます。

**解決方法：** `--account-processing-timeout`（既定 1800）を引き上げる、スキャンするリージョンやサービスを減らす、または同時にスキャンするアカウントを減らします。同じコマンドを `--resume` 付きで実行すると、完了しなかったアカウントだけをスキャンします。

### 応答の遅い Cost Explorer {#a-slow-cost-explorer}

`--account-processing-timeout` が 1200 秒未満の場合、Cost Explorer の各呼び出しは、接続と読み取りのそれぞれで、制限時間の 40 分の 1（最低 5 秒）まで待ち、2 回試行します。時間内に応答がない場合もアカウントはスキャンされ、そのリソースはレポートに載ります。「Run notes」には次のように示されます。

```text
Cost Explorer did not answer in time for account 123456789012, so its billing checks were skipped and services that only billing shows are not listed for it.
```

**解決方法：** Cost Explorer を一切呼び出さないように `--no-billing-validation` を追加するか、`--account-processing-timeout` を 1200 以上に設定してください。

### Ctrl-C または SIGTERM で実行を止めた {#the-run-is-stopped-with-ctrl-c-or-sigterm}

Ctrl-C と SIGTERM は、何が書き出されたかを示す行をそれぞれ 1 行表示します。

```text
Stopped by the user (Ctrl-C). No report was written.
Terminated (SIGTERM). No report was written.
```

シグナルの後は新しい AWS リクエストは開始されず、空きを待っているリクエストはすぐに終わります。レポートファイルがすでに書き出されていた場合、行は代わりに `1 report file(s) already written stay in <output folder>.` になります。Ctrl-C は終了コード 1 で終了します。SIGTERM は、行を表示した後にシグナルによってプロセスを終了させます。

### 保存済みの結果が再利用されない {#saved-results-are-not-reused}

| メッセージ | 意味 |
|---|---|
| `1 account(s) have saved results from an earlier run of this command that did not finish. They are scanned again; add --resume to reuse them.` | 保存済みの結果がありますが、`--resume` を指定していません。 |
| `123456789012: reusing results scanned 2026-11-14 06:13 UTC (--resume)` | 保存済みの結果が再利用されています。レポートのメモには、そのアカウントとスキャン時刻が一覧になります。 |
| `inventag: error: --resume: needs state management ...` | 状態管理がオフです。`--disable-state-management` と一緒に `--resume` を使うと、終了コード 2 で止まります。 |

InvenTag が保存済みの結果を再利用するのは、コマンドのアカウント、リージョン、サービス、フィルターが同じで、結果が `--resume-max-age-hours`（既定 24、最大 168）以内のものである場合だけです。そうでなければ、そのアカウントを再びスキャンします。

## テンプレートと設定ファイル {#templates-and-configuration-files}

### 無効なテンプレート {#invalid-template}

```text title="Output"
inventag - ERROR - Template problem:
inventag - ERROR -   bad.yaml:5: spec.colors.header_fill: must be a six-digit hex colour such as 1F3A5F (got 'blue')
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

**解決方法：** 示された行のフィールドを修正してください。スキャンせずにチェックするには、`inventag templates validate <file>` を実行します。

### 不明なテンプレート名 {#unknown-template-name}

```text title="Output"
inventag - ERROR - Template problem:
inventag - ERROR -   no template named 'acme-bomm'. Run 'inventag templates list' to see what is available (searched: ~/acme-infra/.inventag/templates, ~/.config/inventag/templates, ~/inventag-aws/inventag/templating/builtin)
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

**解決方法：** `inventag templates list` で綴りを確認してください。プロジェクトのテンプレートは、実行するフォルダーの `.inventag/templates/` になければなりません。

### 無効なアカウントファイル {#invalid-accounts-file}

```text title="Output"
inventag - WARNING -    - Account 1: no credentials given; InvenTag will assume the --cross-account-role role (default InvenTagCrossAccountRole) in this account, or use the default credentials only if they belong to this account
inventag - ERROR - ❌ Accounts configuration is invalid:
inventag - ERROR -    - Account 1: 'account_id' must be a non-empty string
inventag - ERROR - ❌ Some configuration files have validation errors
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

**解決方法：** アカウント ID を引用符で囲み（`account_id: "123456789012"`）、各アカウントに `profile_name`、`role_arn`、またはアクセスキーを指定してください。

ファイル自体が誤っていることもあります。次のいずれも終了コード 1 で止まります。

| メッセージに含まれる内容 | 原因 |
|---|---|
| `the file is empty` | ファイルに内容がありません。 |
| `duplicate key 'accounts'` | キーが 2 回書かれています。メッセージには行が示されます。たとえば `accounts file accounts.yaml:3: duplicate key 'accounts'` です。 |
| `the top level must be a mapping of key: value pairs, but the file holds a list` | ファイルがリストで始まっています。リストを `accounts:` の下に置いてください。 |
| `unsupported file type '.txt'. Use .json, .yaml or .yml` | ファイル名の拡張子が異なります。 |
| `the file is ... bytes; the maximum is 1048576 bytes` | ファイルが 1 MiB より大きくなっています。 |
| `Accounts file not found` | パスが誤っています。 |

`secret_access_key` や `session_token` を含むファイルをほかのユーザーが読める場合、InvenTag は警告します：`<file> contains secret access keys and other users can read it (mode 0644). Run: chmod 600 <file>.`

### テンプレートに関するそのほかのメッセージ {#other-template-messages}

| メッセージに含まれる内容 | 解決方法 |
|---|---|
| `did you mean '...'?` | 示された行の綴りを修正します。 |
| `Put account IDs in quotes` | `account_id: "012345678901"` と書きます。 |
| `must stay inside the template's folder` | 参照するファイルをテンプレートの隣か、そのサブフォルダーに移します。 |
| `templates must not contain credentials` | アクセスキーを削除し、`profile_name` か `role_arn` を使います。 |
| `--template given two report templates` | テンプレートは種類ごとに 1 つまでにします。 |

## 実行を止めるフラグ {#flags-that-stop-the-run}

一部のオプションは、何かをスキャンする前に、`inventag: error: ...` というメッセージとともに終了コード 2 で実行を止めます。

- `--compliance-standard` は、まだ実装されていないことを示します。
- `--disable-production-safety` は、読み取り専用ガードを無効にできないことを示します。
- 一緒には使えないオプション：

```text
inventag: error: --accounts-file and --accounts-prompt: give one of them, not both.
inventag: error: --cross-account-role: a full role ARN names one account and cannot be combined with --accounts-file or --accounts-prompt. Give a role name to use in every account, or put role_arn in the accounts file.
inventag: error: --s3-kms-key-id: needs --s3-encryption aws:kms.
inventag: error: --resume: needs state management (saved results live in the state folder); remove --disable-state-management.
```

範囲外の値は終了コード 1 で止まり、そのオプションを示します：`--max-concurrent-accounts must be a positive integer`、`--account-processing-timeout must be at least 60 seconds`、`--resume-max-age-hours must be above 0 and at most 168`。`--state-retention-days` や `--state-max-snapshots` に数値でない値を指定すると、終了コード 2 で止まります：`expected a whole number or 'none'`。

1 から 256 の整数ではない `--concurrency` の値は、終了コード 2 で止まります：`inventag: error: argument --concurrency: must be a whole number from 1 to 256, not '0'`。

`--audit-output`、`--log-file`、`--output-directory` に書き込めないパスを指定すると、AWS を呼び出す前の開始時点で、そのオプションを示すメッセージとともに終了コード 1 で実行が止まります。

[機能の状況](../getting-started/status.md)を参照してください。

## 終了コード 3 {#exit-code-3}

InvenTag のエラーではありません。タグポリシーが違反を見つけ、設定テンプレートに `fail_on_tag_violations: true` があります。どのリソースかは、Tag Compliance シートか JSON ファイルで確認してください。

## 終了コード 4、5、6 {#exit-codes-4-5-and-6}

これらは要求した場合にのみ使われます。

- **4：** インターネットに開いたセキュリティグループのルールが `--risk-threshold` 以上です。ログにルールが一覧になります。[ネットワーク分析とセキュリティ分析](./network-and-security-analysis.md#fail-a-pipeline-on-risky-rules)を参照してください。
- **5：** `--fail-on-account-error` が設定されていて、アカウントをスキャンできなかった、または時間切れになりました。ログには `N account(s) failed and --fail-on-account-error is set (exit code 5)` と表示されます。
- **6：** `--fail-if-empty` が設定されていて、報告するものがありません。ログには `No resources in the report and --fail-if-empty is set (exit code 6)` と表示されます。

レポートが先に書き出されます。複数が当てはまる場合は、5、6、3、4 の順に優先されます。[CI/CD で InvenTag を実行する](./run-in-ci.md#exit-codes)を参照してください。

## レポートがおかしい {#reports-look-wrong}

| 表示される内容 | 原因と解決方法 |
|---|---|
| `raw_data.*` 列のある非常に横に長いシート | それが既定のレイアウトです。`--template standard-bom` を使ってください。 |
| タグのマッピングの列がない | タグのマッピングは既定のブックにだけ列を追加します。`--template` を使う場合は `tag_columns` を使ってください。[設定ファイル](../reference/configuration-files.md#tag-mappings)を参照してください。 |
| 独自のサービスの説明が無視される | 自分のエントリは組み込みの説明を置き換えます。ファイルにエントリのないサービスは組み込みのテキストのままです。[設定ファイル](../reference/configuration-files.md#service-descriptions)を参照してください。 |
| ネットワークやセキュリティのシートがない | `--enable-network-analysis` または `--enable-security-analysis` を追加し、スキャンで VPC やセキュリティグループが見つかったことを確認してください。`--template` と一緒ではこれらのフラグは何も追加しません。[ネットワーク分析とセキュリティ分析](./network-and-security-analysis.md)を参照してください。 |
| IAM、S3、CloudFront、Route 53 のリソースがない | `--account-services` か `--account-tags` が除外したか、ID に権限がありません（ログでサービスごとの警告を探してください）。リージョンの一覧は関係ありません。グローバルサービスは常にホームリージョン（`us-east-1`、中国では `cn-north-1`、GovCloud では `us-gov-west-1`）から読み取られます。 |
| リソースにタグが表示されない、または 2 回表示される | `--debug` で実行し、ARN 列を AWS コンソールの ARN と比べてください。不一致は、サービスとリソースタイプを添えて issue で報告してください。 |
| レポートファイルがなく、終了コードが 0 | スキャンで何も見つからなかったか、`--account-services` か `--account-tags` がすべてを除外しました。ログで `No resources to report` を確認してください。`--template` を使う場合、InvenTag は代わりにリソースを 1 件も載せないレポートを書き出します。 |
| レポートにアカウントがない | 認証情報やロールが失敗したか、時間切れになりました。`Summary` シートの「Run notes」に示されます。[ロールを引き受けられない](#a-role-cannot-be-assumed)と[アカウントが時間切れになる](#an-account-runs-out-of-time)を参照してください。 |
| 変更レポートがない | 最初の実行では書き出されません。状態管理と差分検出がオンである必要もあります。[実行間の変更を追跡する](./track-changes.md)を参照してください。 |
| `Skipped unreadable snapshot 20261113_222847: Snapshot ... is corrupt or truncated (...). The file was not changed or deleted` | 最新のスナップショットが壊れているため、InvenTag はその 1 つ前のものと比較します。ファイルは `state/` に残ります。不要なら削除してください。 |
| `Account 222222222222 left out of the comparison: the previous run could not scan it` | 2 回の実行のどちらかで、そのアカウントをスキャンできませんでした。変更レポートは、それを `accounts_not_compared` の下に示します。 |
| `Excel sheet name 'x' is not allowed or is already used; the sheet is called 'y'` | Excel では、シート名に一部の文字を使えず（それらは `-` になります）、名前は一意で 31 文字以内でなければなりません。レポートはそれでも完全です。 |
| `Nothing to upload to s3://<bucket>/<prefix>/: the run wrote no report file because there are no resources to report.` | `--s3-bucket` が指定されましたが、スキャンでリソースが見つからなかったか、フィルターですべて除外されたため、ファイルは書き出されませんでした。実行は終了コード 1 で終了します。上の「レポートファイルがない」の行でスキャンを確認してください。 |
| `Reports written; the state snapshot or the change report had a problem (see the notes below)` | 状態スナップショットやその一覧を保存できなかったか、変更レポートが失敗しました。概要の後のメモに、問題と確認すべきフォルダーが示されます。実行は終了コード 0 で終了します。 |
| `--template` を使うと、レポート形式が 1 つ欠ける | 書き出せない形式があっても、ほかの形式は止まりません。ログには失敗した形式が示され、書き出されたファイルの「Run notes」にもそれが示され、実行は終了コード 1 で終了します。 |
| ほかのユーザーが `bom_output/` を開けない | 出力ファイルは、InvenTag を実行したユーザーだけが読めます。意図して共有してください。 |

Microsoft Excel に対しては未検証です：シート名のルール。

## 無視してよいメッセージ {#noise-you-can-ignore}

エラーのように見えても、レポートに何の影響もないメッセージがあります。

| メッセージ | 無視してよい理由 |
|---|---|
| ``Failed to render template vpc_vpc: 'cidr_block'``（`--service-descriptions` 使用時） | VPC の説明のテンプレートが、リソースにないフィールドを求めています。レポートには影響しません。 |
| `Cross-account role not usable for account ... trying default credentials` | InvenTag はそのアカウントでロールを引き受けられず、既定の認証情報を試しました。その認証情報を使うのは、それがそのアカウントに属する場合だけで、そうでなければそのアカウントは省かれます。アカウントごとに 1 回、`--verbose` を指定した場合にのみログに記録されます。 |

## インストールの問題 {#install-problems}

[InvenTag をインストールする](../getting-started/installation.md#fix-install-problems)を参照してください。

## それでも解決しない場合 {#still-stuck}

実行したコマンド、バージョン（`inventag --version`）、メッセージを添えて [issue](https://github.com/habhabhabs/inventag-aws/issues) を作成してください。共有したくないアカウント ID や名前は削除してください。認証情報は決して貼り付けないでください。
