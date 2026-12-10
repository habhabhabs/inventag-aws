---
title: 機能の状況と既知の制限
sidebar_label: 機能の状況
description: InvenTag のどの機能が動作し、どれが部分的で、どのフラグがエラーで止まるか。頼る前に知っておくべき制限、コスト、リスク。
sidebar_position: 5
---

# 機能の状況と既知の制限

**対象読者：** InvenTag を実際の業務で使おうとしている人。

**このページでわかること：** どの機能が動作し、どこで足りないか、どのフラグがエラーで止まるか、そしてそれぞれの制限にどう対処するか。

このページはあえて率直に書いています。現在のリリースについて説明しており、各リリースでの変更点は[変更履歴](https://github.com/habhabhabs/inventag-aws/blob/main/CHANGELOG.md)に載っています。以下の各項目は、モックした AWS（moto）に対するオフラインテストまたは実行で裏付けられています。**実際の AWS アカウントに対して実行したテストはありません。** 項目が実際の AWS の動作に依存する場合は、ページにそう書いています。これらのいずれかを修正または変更した場合は、同じプルリクエストでこのページも更新してください。

## テストされている内容 {#what-is-tested}

[テスト](../security/tests.md)のページに、モックした AWS（moto）に対するオフラインテストと、それぞれがチェックする内容の一覧があります。このドキュメントの記述のうち、どのテストでも裏付けられていないものには、「〜に対しては未検証です」という形の注記が付いています。

## 制限のあるフラグ {#flags-with-a-limit}

| フラグ | 実際に起きること |
|---|---|
| `--enable-cost-analysis` | Cost Analysis シートと 4 つの `forgotten_analysis.*` 列を追加します。値は AWS Pricing API による推定で、請求書ではありません。また、Cost Explorer、Pricing、CloudWatch の呼び出しが追加で発生します（[コスト](#costs)を参照）。 |
| `--compliance-standard` | 終了コード 2 で止まります。SOC 2 のような基準はインベントリからはチェックできないためです。代わりにタグポリシーテンプレートを使ってください。 |
| `--create-google-docs`、`--create-google-sheets` | モックした Google クライアントに対してのみテストされています（[検証されていない内容](../guides/google-sheets-and-docs.md#what-is-not-verified)を参照）。 |
| `--create-html` | HTML レポートのレイアウトは 1 種類に固定されており（レポートテンプレートのセクションは Excel と Word にのみ適用されます）、Cost Analysis の表と `--policy` の検出結果はなく、並べ替えやフィルターもありません。Chromium 以外のブラウザーに対しては未検証です：ファイルの見た目と印刷結果。[HTML レポート](../reference/outputs.md#html-report)を参照してください。 |
| `--finops-cost-allocation` | AWS と同じ形の Cost Explorer の応答でテストされていますが、実際の AWS に対してはテストされていません。タグキーに支出が表示されるのは、請求アカウントでコスト配分タグとして有効化した後だけです。また、メンバーアカウントでは支払者アカウントより少なく見える場合があります（未検証）。[コスト配分](../guides/finops-checks.md#cost-allocation-from-cost-explorer)を参照してください。 |
| `--finops-checks` | `FIN-004` は、停止しているインスタンスを停止期間にかかわらず一覧に載せます。インスタンスの一覧には信頼できる停止時刻がないためです。`FIN-005` はターゲットのヘルスを読まないため、ターゲットがすべて異常なロードバランサーも合格になります。`--template` を使うとシートは作成されず、チェックは状態スナップショットに対して実行され、検出結果は `policy_findings_<timestamp>.json` に書き出されます。`--template` を使わない場合、結果は Excel シートにのみ載り、JSON ファイルはありません。[FinOps チェック](../guides/finops-checks.md#what-the-checks-cannot-see)を参照してください。 |
| `--policy`、`--policy-waivers`、`--policy-fail-on`、`--policy-format`、`inventag policy` | モックしたアカウントと手書きのスナップショットでオフラインテストされていますが、実際の AWS に対してはテストされていません。ポリシーはスキャンが行に載せるフィールドを読むため、スキャンが示さないフィールドは判定できません。データが読み取られなかった行は `not_evaluated` となり、合格にはなりません。ポリシーによるスキャンの終了コードは最大で 7 で、終了コード 8 になるのは `inventag policy check` だけです。[`policy` サブコマンド](../reference/cli.md#policy-subcommands)と[ポリシーの検出結果](../reference/outputs.md#policy-findings)を参照してください。 |
| `--enable-production-safety`、`--security-validation`、`--enforce-read-only` | 古いコマンドがそのまま動くように受け付けますが、効果はありません。読み取り専用ガードは常にオンだからです。 |
| `--disable-production-safety` | 終了コード 2 で止まります。読み取り専用ガードはオフにできないためです。 |

```bash title="Terminal"
inventag --create-google-docs
```

```text title="Output"
inventag: error: Google: Google output needs libraries that are not installed (google.auth). Install the Google libraries with: pip install "inventag-aws[google]"
(exit code 2)
```

```bash title="Terminal"
inventag --risk-threshold HIGH
```

```text title="Output"
inventag: error: --risk-threshold: needs --enable-security-analysis, which produces the risk levels it checks.
(exit code 2)
```

```bash title="Terminal"
inventag --compliance-standard soc2
```

```text title="Output"
inventag: error: --compliance-standard: Compliance-standard enforcement is not implemented yet; the option has never changed InvenTag's behaviour. InvenTag does not assess compliance. To check your tags against a built-in baseline, run: inventag --template security-baseline --create-excel
(exit code 2)
```

```bash title="Terminal"
inventag --disable-production-safety
```

```text title="Output"
inventag: error: --disable-production-safety: The read-only guard cannot be disabled from the CLI: InvenTag only needs read access, so non-read AWS calls are always blocked. Remove this option; nothing else is needed. To see which calls are allowed, run: inventag --validate-operations ec2:DescribeInstances
(exit code 2)
```

## InvenTag が見つけるもの、見つけないもの {#what-inventag-finds-and-what-it-does-not}

- **独自の検出コードがあるサービス（46）：** VPC（VPC、サブネット、セキュリティグループ、インターネットゲートウェイと NAT ゲートウェイ、ルートテーブル、ネットワーク ACL、Elastic IP アドレス）、EC2（インスタンス、ボリューム、スナップショット、キーペア）、S3、RDS、Lambda、ELB、ELBv2、IAM、CloudFront、Route 53、KMS、CloudWatch、ECS（クラスターと、各クラスター内のサービス）、EKS、SNS、SQS、DynamoDB、API Gateway、Glue、WorkMail、CloudFormation、ACM、CloudTrail、EventBridge、ElastiCache、Redshift、Redshift Serverless、OpenSearch、EFS、ECR、Step Functions、Kinesis、Firehose、Secrets Manager（名前のみ）、Systems Manager パラメーター（名前のみ）、Auto Scaling グループ、Backup ボールト、Cognito ユーザープール、CodeBuild、CodePipeline、Athena ワークグループ、EMR、MSK、AppSync、Elastic Beanstalk、WAF ウェブ ACL。
- **それ以外のすべて** は、Resource Groups Tagging API が返した場合にのみ表示されるため、ほかのサービスのタグのないリソースは漏れます。`--fallback-display auto`（既定）では、そのようなリソースは、独自の検出コードで結果が得られなかったサービスについてのみ表示されます。`--fallback-display always` ではすべて表示されます。
- **収集しないもの：** シークレットの値、パラメーターの値、オブジェクトの内容、その他のデータ。これらを返す呼び出しは読み取り専用ガードがブロックします。
- **許可された応答に含まれるシークレットの値はマスクされます。** 読み取り呼び出しの中には、設定と並べてシークレットを返すものがあります。シークレットを含みやすいフィールドの値は、レポート、JSON 出力、状態スナップショット、再開用チェックポイント、ログの中で `***REDACTED***` に置き換えられます。対象は、Lambda と App Runner の環境変数、ECS と CodeBuild の環境値、EC2 のユーザーデータ、CloudFormation のパラメーター値、スタックの出力値、スタックセットのテンプレート本文、Glue のジョブ・トリガー・ジョブ実行の引数と接続のプロパティ、EMR on EKS のジョブ引数、WorkSpaces Thin Client のアクティベーションコード、DMS の証明書ウォレット、接続文字列、署名付き・ダウンロード用・アップロード用の URL、Splunk HEC・Grafana・参加用のトークン、そしてパスワード、シークレット、トークン、アクセストークンやリフレッシュトークン、秘密鍵、認証情報のような名前のフィールドです（JSON テキストの中も含みます）。名前はそのまま残ります。
- **ほかのフィールドに含まれるシークレットは見つかりません：** 説明、タグ、そのほかの自由記述のフィールド、AWS が後から追加するフィールドに含まれるシークレットは、そのままレポートにコピーされます。マスクはフィールド名で判断するためです。
- **タグはそのまま表示されます。** `password` のように、タグキーがシークレットのように見える場合も同じです。
- **v1.2.0 より前のバージョンが作成したレポートとスナップショットには、シークレットの値が含まれている可能性があります。** 古い `bom_output/` フォルダーと共有したコピーは、削除するかアクセスを制限してください。
- **グローバルサービス**（IAM、S3 バケットの一覧、CloudFront、Route 53、CloudFront 用の WAF ウェブ ACL、CloudFront が使う ACM 証明書）は、どのリージョンを選んでも、アカウントごとに `us-east-1`（中国では `cn-north-1`、GovCloud では `us-gov-west-1`）から 1 回だけ読み取られます。リージョンの列には `global` と表示されます。S3 バケットは自身のリージョンを保持します。[スキャンを実行する](../guides/run-a-scan.md)を参照してください。
- **リージョン。** `--account-regions` を指定しない場合、InvenTag はアカウントで有効なリージョンを EC2 に問い合わせます。`ec2:DescribeRegions` が失敗した場合は `account:ListRegions` に問い合わせ、それも失敗した場合はパーティションのすべてのリージョンを試し、アクセスチェックに失敗したリージョンを省きます。アクセスチェックに失敗したリージョンは警告を出して省かれ、実行は成功します。

## 実行がうまくいかないとき {#when-a-run-goes-wrong}

- **1 つのアカウントが失敗し、ほかは成功した場合：** 実行は終了コード 0 で終了します。`--fail-on-account-error` を指定した場合は終了コード 5 です。
- **すべてのアカウントが失敗した場合：** `--fail-on-account-error` を指定していても、実行は終了コード 1 で終了し、レポートは作成されません。ただし、アカウントが時間切れになった場合は例外で、見つかったものを載せたレポートが作成されます。
- **アカウントが時間切れになった場合：** 失敗として数えられ、制限時間までに見つかったリソースはレポートに残ります。アカウントを打ち切った時点でまだ待機中の呼び出しは再試行されず、プロセスを生かし続けることもありません。レポートが書き出されると、実行はすぐに終わります。実際の AWS に対しては未検証です：応答しなくなった実際のエンドポイント（テストでは moto の呼び出しを止めています）。
- **リソースが見つからない、またはフィルターですべて除外された場合：** `--template` なしではレポートは作成されず、`--template` ありでは空のレポートが作成されます。`--fail-if-empty` を指定しない限り終了コードは 0 です（指定した場合は 6）。
- **対象となるリソースがないタグポリシー** は、何もチェックしていないにもかかわらず `0 of 0 resources compliant (100.0%)` と報告します。
- **権限のないサービス** は警告を 1 つ出して省かれ、そのリソースは Resource Groups Tagging API が返した場合にのみ表示されます。
- **ほかの理由で失敗した一覧の取得**（再試行後もスロットリングされた場合や、エラーの場合）は、警告となり、スナップショットのカウント（`metadata.tags.coverage_summary`）に数えられます。
- **アカウント内のすべての呼び出しが拒否された場合：** そのアカウントは失敗として数えられず、実行は終了コード 0 で終了します。`--fail-on-account-error` を指定していても、すべての一覧の取得が拒否されたアカウントはスキャン済みとして数えられ、実行は終了コード 0 で終了します。何も読み取れなかったときに CI ジョブを失敗させるには、`--fail-if-empty` を追加してください。
- **IAM アクションの使用が許可されなかった実行** は、実行メモにアカウントごとに 1 行の `Permissions:` 行を出力し、アップロードが拒否された場合はレポートをアップロードする ID についても 1 行出力します。また、`--audit-output` のファイルに `permissions_denied` の一覧を書き出します（[ReadOnlyAccess だけで実行する](../guides/read-only-access.md#run-with-only-readonlyaccess)を参照）。この行には `ec2:DescribeRegions` と `account:ListRegions` は載りません。また、KMS キーを使ったアップロードが失敗した場合は `s3:PutObject` とだけ表示されます。

  実際の AWS に対しては未検証です：KMS キーを使ったアップロードが拒否されたときに S3 が示すアクション。
- **v1.1.4 からアップグレードした後の最初の変更レポート** には、新たに対象になったサービスのリソースが、以前から存在していたにもかかわらず追加として載ります。
- **スキャン中にセッションの期限が切れた場合**、期限切れの前に読み取ったものだけを載せたレポートが残り、`--fail-on-account-error` を指定していても、実行は終了コード 0 で終了します。

  実際の AWS に対しては未検証です：セッションの期限切れ時に AWS が返すエラーコード。

- **スキャン開始時にすでにセッションの期限が切れている場合** は、レポートファイルは作成されず、終了コードは 0 です。
- **Cost Explorer へのアクセスが拒否された、またはスロットリングされた場合：** 実行は請求データなしで続行し、原因を示す警告を 1 つ出力します。AWS のエラーテキストは、`--debug` または `-vv` を指定した場合にのみ表示されます。
- **`--account-processing-timeout` が 1200 秒未満の場合、** Cost Explorer の各呼び出しは、接続と読み取りのそれぞれで、制限時間の 40 分の 1（最低 5 秒）まで待ち、2 回試行します。時間内に応答がない場合もアカウントはスキャンされ、請求データが欠けていることが実行メモに示されます。実際の AWS に対しては未検証です：応答の遅い Cost Explorer がこの範囲内でタイムアウトすること。
- **一覧の取得中に読み取り専用ガードがブロックした呼び出し** があると、その一覧の取得はエラー行を出して省かれ、実行は終了コード 0 で終了します。
- **S3 へのアップロードが失敗した場合**、レポートをローカルに書き出した後、実行全体が終了コード 1 で終了します。
- **レポート形式の作成に失敗した場合**、実行は終了コード 1 で終了し、作成できた形式も含めて S3 には何もアップロードしません。
- **スナップショットを保存できない場合**（またはスナップショットの一覧や変更レポートが失敗した場合）、実行の概要の後のメモに、確認すべきフォルダーとともにそのことが示され、実行は終了コード 0 で終了します。
- **`--template` を使った Google 出力** は省かれ、実行は終了コード 0 で終了します。
- **一部の無効な値は、終了コード 2 ではなく 1 で止まります。** たとえば `--max-concurrent-accounts 0` や `--account-processing-timeout 0` です。1 から 256 の範囲外の `--concurrency` の値は終了コード 2 で止まります。
- **アカウントファイルの `settings` ブロックの値は、対応するコマンドラインフラグより優先されます。** たとえば `max_concurrent_accounts` です。
- **`--s3-bucket` を指定して結果が空だった場合**、`--fail-if-empty` を指定していても、実行は終了コード 1 で終了し、`Nothing to upload to s3://<bucket>/<prefix>/: the run wrote no report file because there are no resources to report.` と表示します。
- **`--account-regions` で入力を誤ったリージョン名** は、有効なリージョンを一覧表示するコマンドとともに 1 回だけ示され、実行は終了コード 0 で終了します。ほかのリージョンが動作した場合は、そのリージョンを除いたレポートが作成され、実行メモにそのことが示されます。
- **アカウントファイル内で同じアカウント ID を持つ 2 つ目のエントリ** は警告を出して除外されるため、そのリージョンはスキャンされません。
- **同じ出力フォルダーを使う 2 つの実行を同時に行うこと** は防止されません。
- **値が誤った `--bom-config` ファイルを指定した `--validate-config-only`** は、警告を 1 つ出力して終了コード 0 で終了します。実際の実行では終了コード 1 で止まります。
- **トップレベルのキー `service_descriptions` がないサービス説明ファイル** は、`--validate-config-only` では警告付きで終了コード 0 となって通過し、実行時にはログにエラーを出して無視され、組み込みの説明が使われます。
- **`inventag --validate-operations` は `apigateway:GetApiKeys` と `ec2:DescribeInstanceAttribute` を ALLOWED と表示します。** それぞれにガードが適用するルール（`blocked when includeValues=true`、`blocked when Attribute=userdata`）が添えられ、終了コードは 0 です。ガードがこれらをブロックするのは、そのパラメーター付きで呼び出された場合だけだからです。

## コスト {#costs}

既定では、検出時にアカウントごとに 1 回、Cost Explorer の `GetCostAndUsage` API を呼び出します。リクエストの対象期間は、当月 1 日の 30 日前から今日までで、請求の検証と支出の列の両方がこれを読み取ります。そのため、この期間にのみ請求があったサービスも請求ありとして数えられます。AWS は Cost Explorer のリクエストごとに課金します。最新の [Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を確認してください。

1 回の実行での Cost Explorer へのリクエスト数：請求の検証（既定でオン）のためにアカウントごとに最大 1 回、`--enable-cost-analysis` を指定した場合はコストの推移のためにアカウントごとにさらに最大 2 回で、いずれもそのアカウント自身の認証情報で読み取ります。両方を使う単一アカウントの実行では最大 3 回、`--no-billing-validation` を指定すると最大 2 回です。スロットリングされたリクエストは合計 10 回まで再試行され、再試行のたびに 1 回のリクエストとして数えられます。AWS はリクエストごとに課金します。Cost Explorer を呼び出すすべての実行は、検出の前に、再試行を含まないこの回数を警告として表示します。たとえば `Cost Explorer: up to 3 request(s) in this run (billing validation: 1; cost trend: 2). AWS charges for each.` です。

- `--no-billing-validation` はこれらの呼び出しを止めます。その場合、レポートには比較に使う請求データがありません。
- `--enable-cost-analysis` は、`--no-billing-validation` を指定していても Cost Explorer を呼び出します。さらに Pricing と CloudWatch の呼び出しも行い、その回数はリソースによって変わります。異なる価格の検索はそれぞれ 1 回だけ行って再利用するため、Pricing の呼び出し回数は、リソースの数ではなく、異なるリソースの種類とサイズの数に応じて増えます。
- コストの推移は、各アカウントの請求をそのアカウントの認証情報で読み取り、実行前の 2 か月分（いずれも月全体）を比較します。応答が 1 ページに収まるアカウントでは最初のリクエストで足ります（実際の AWS に対しては未検証）。2 回目のリクエストで応答の次のページを読み取ります。応答のページがそれより多い場合は、後のページにあるサービスには推移がないことを示す警告が、アカウントごとに 1 つ出ます。リクエストが拒否された、または失敗したアカウントには推移がなく、実行は警告でそのことを示します。
- サービスは請求上の名前で請求の中から探されるため、S3、SQS、SNS にも推移が付き、EC2 の数値には ECR は含まれません。`EC2 - Other`（ボリューム、NAT ゲートウェイ、データ転送）は別の請求上の名前であり、EC2 の数値には含まれません。サービスの数値はアカウントとサービスごとの合計で、Cost Analysis シートに 1 回だけ表示されます。リソースのコストではなく、リソースに配分されることもありません。[Cost Analysis シート](../reference/outputs.md#cost-analysis-sheet)を参照してください。
- v1.5.0 より前は、推移は最初のアカウントの認証情報で 1 つの請求を読み取り、すべてのアカウントのリソースを対象にしていました。結果はリソースごとに 1 件のエントリになっていました（`cost_analysis["cost_trends"]`。どのシートにも表示されませんでした）。そのような実行の数値は、現在の数値とは比較できません。

実際の AWS に対しては未検証です：`--enable-cost-analysis` のコスト推定。

実際の AWS に対しては未検証です：AWS が課金するリクエストの数と、再試行が課金されるかどうか。

InvenTag は、スロットリングされた呼び出しを最大 10 回まで再試行します（standard の再試行モード）。`AWS_RETRY_MODE` と `AWS_MAX_ATTEMPTS` でこれを変更できます。

## パフォーマンスと制限 {#performance-and-limits}

- InvenTag には実際のアカウントでのベンチマーク値がありません。スキャンでは、リージョンとサービスごとに一連の呼び出しを行います。
- moto に対して（プロセス内で動くためネットワークの時間はかかりません）、`scripts/benchmark_scan.py --scale 60` は 1 つのリージョンで 10,948 件のリソースを 2,053 回の API 呼び出しでスキャンしました。内訳は、1,200 回の `s3:GetBucketLocation` 呼び出し（バケットごとに 1 回）、600 回の `lambda:GetFunctionConfiguration` 呼び出し（関数ごとに 1 回）、150 回の Resource Groups Tagging API 呼び出し、その他 103 回の呼び出しです。実際のアカウントで参考になるのは呼び出しの回数です。
- アカウントは既定で同時に 4 つずつスキャンされます（`--max-concurrent-accounts`）。各アカウントには、スキャン開始から 1800 秒が与えられます（`--account-processing-timeout`）。
- 1 回の実行で同時に処理中にできる AWS リクエストは最大 64（`--concurrency`）、1 つのアカウントでは最大 16、1 つのアカウントの 1 つのリージョンの 1 つのサービスでは最大 4 です。スロットリングの応答を受けると、InvenTag はそのサービスとリージョンの上限を下げます。[同時実行](../guides/run-a-scan.md#concurrency)を参照してください。

  実際の AWS に対しては未検証です：並列リクエストによる高速化の度合いと、実際の AWS のレート制限のもとでのリクエスト上限とスロットリング後の一時停止の振る舞い。
- ログの行の順序とタイムスタンプは、実行ごとに異なることがあります。ファイルはスレッドのタイミングに依存しません。
- 一部のアカウントが失敗した場合、完了したアカウントの結果は保存されます。24 時間以内（`--resume-max-age-hours`）に同じコマンドを `--resume` 付きで実行すると、残りのアカウントだけをスキャンできます。
- Excel のシート名は 31 文字で切り詰められ、Excel で使えない文字は `-` になり、重複する名前には ` (2)` が付きます。変更されたシートはそれぞれログに示されます。
- Word の表には、既定でサービスごとに最大 50 件のリソースが表示されます（`max_rows`）。
- 実行でスナップショットを保存すると、InvenTag は `bom_output/state/` 内のスナップショットのうち、30 日より古いもの、または新しい順で 100 件を超えるものを削除します。書き出したばかりのスナップショットと、比較対象のスナップショットは削除されません。制限は `--state-retention-days` と `--state-max-snapshots` で変更でき、`none` を指定するとすべて保持します。
- ネットワーク分析では、EFS ファイルシステムを VPC やサブネットの関連リソースとして数えません。マウントターゲットの取得には `elasticfilesystem:DescribeMountTargets` が必要ですが、読み取り専用ポリシーではこれが付与されないためです。
- サービス属性の付加（BOM 設定の `enable_service_enrichment`）は実行されません。レポートには検出で返されたフィールドが載ります。
- テンプレートのレポートでは、AWS がリソースの `Name` フィールドも `Name` タグも返さない場合、Name 列は空になります。そのリソースは ID 列で識別できます。Lambda 関数、IAM ロール、KMS エイリアスについては、テンプレートのレポートは ID を名前として表示します。
- Intel Mac では、`pip install inventag-aws` によって cryptography ライブラリがコンパイルされます。cryptography はバージョン 50 以降、Intel Mac 向けのビルド済みパッケージを公開していないためです。これには Rust ツールチェーンが必要です。

  Intel Mac に対しては未検証です：`pip install inventag-aws`。

## セキュリティに関する注意 {#security-notes}

- **それでも読み取り専用の IAM ID を使ってください。** ガードは書き込み呼び出しをブロックしますが、IAM（Identity and Access Management）ポリシーは独立した 2 つ目の安全網になります。[読み取り専用アクセスを設定する](../guides/read-only-access.md)を参照してください。
- **デバッグログは既定で墨消しされます。** セッショントークン、キー、署名、上に挙げたシークレットの値はマスクされます。それでもデバッグログは機密として扱ってください。`--debug` または `-vv` を使うと、マスクされるフィールド名の下でマッピングとして、または XML の一覧（`<member>` 項目）として AWS が返したシークレットが、ログファイルに現れることがあります。
- AWS の応答の一部には、`Url` という名前だけのフィールドに URL を含むものがあります。InvenTag はそれらの操作を呼び出さず、そのフィールド名もマスクしません。
- **読み取り専用ガードは操作を名前で判断します。** 新しい AWS SDK で追加された操作は、名前が読み取りのような形で始まっていれば、InvenTag のリリースがそれを名指しするまで許可されます。[セキュリティ](../security/index.md)を参照してください。
- **2 つのライブラリ関数は AWS に書き込むことができます。** 自分の Python コードから呼び出した場合です（CLI はこれらを呼び出しません）。`CredentialManager.setup_cross_account_roles()` は `allow_iam_writes=True` の場合にのみ、S3 ライフサイクルのヘルパーは `allow_bucket_writes=True` の場合にのみ実行されます。CLI の実行では、読み取り専用ガードがどちらもブロックします。
- **自分の Python コードから `CloudBOMGenerator` を使う場合**、読み取り専用ガードはインストールされません。インストールするのは `inventag` コマンドだけです。
- **設定テンプレートでは、出力フォルダーと、スキャンするアカウントとロールを設定できます。** 信頼できるテンプレートだけを使ってください。
- **引き受けたロールのセッションは更新されません。** そのため、セッションより長くかかるアカウントのスキャンでは、途中でトークンの期限が切れます。

  実際の AWS に対しては未検証です：引き受けたロールのセッションの有効期間が 1 時間であること。
- **MFA は AWS プロファイル（`mfa_serial`）を通してのみ機能します。** アカウントファイルの `role_arn` エントリでは使えません。

  実際の MFA デバイスに対しては未検証です：`mfa_serial` を設定した AWS プロファイルによる MFA。

## テストとソフトウェア部品表 {#tests-and-the-software-bill-of-materials}

テストスイートと依存関係のインベントリには、それぞれ専用のページがあります：[テスト](../security/tests.md)と[ソフトウェア部品表](../security/sbom.md)。
