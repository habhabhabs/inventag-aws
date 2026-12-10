---
title: FinOps チェック
description: スキャンで見つかったリソースに対する、AWS の追加呼び出しなしの 6 つの固定の FinOps チェックと、Cost Explorer からサービス、リンクされたアカウント、コスト配分タグ別に先月の支出を読み取るオプトインの機能。
sidebar_position: 10
---

# FinOps チェック

**対象読者：** クラウドの支出を管理していて、手元のインベントリから確認すべきリソースの一覧を作りたい人。

**読むとできること：** 6 つの FinOps チェックを実行し、`FinOps` シートを読み、チェックで見えないものを把握する。

## チェックを実行する {#run-the-checks}

```bash
inventag --create-excel --finops-checks
```

このフラグは既定でオフです。指定すると、InvenTag はスキャンで見つかったリソースに対して 6 つの固定のチェックを実行し、Excel レポートの最後のシートとして `FinOps` という名前のシートを追加します。

- チェックが読むのは、スキャンですでに得た行だけです。AWS の追加の呼び出しも追加の権限も必要ありません。読み取り専用ガードが目にする呼び出しは、フラグの有無にかかわらず同じです。
- チェックはアカウント内の何も変更しません。
- 検出結果は終了コードを変えません。`fail` の結果がある実行も、それがない場合と同じように終了します。
- フラグを指定しない場合、チェックは実行されません。レポートに `FinOps` シートはなく、ほかのシートとコンソールのテキストはフラグを指定した場合と同じです。

## 6 つのチェック {#the-six-checks}

| チェック ID | リソース | 結果が `fail` になる条件 |
|---|---|---|
| `FIN-001` | EBS ボリューム | ボリュームの `State` が `available`（アタッチなし） |
| `FIN-002` | Elastic IP アドレス | アドレスに `AssociationId` がない |
| `FIN-003` | スキャンしたアカウントが所有する EBS スナップショット | スナップショットの `StartTime` が実行開始の 90 日より前 |
| `FIN-004` | EC2 インスタンス | インスタンスの状態が `stopped` |
| `FIN-005` | ロードバランサー | 同じアカウントとリージョンのどのターゲットグループもそれを指していない（`ELBV2` シート）、またはインスタンスを 1 つも登録していない（Classic Load Balancer、`ELB` シート） |
| `FIN-006` | 組み込みの `finops-cost-allocation` タグポリシーの対象となるすべてのリソース | そのポリシーのキー `CostCenter`、`Owner`、`Project`、`Environment` のいずれかがない |

`FIN-003` の 90 日は固定で、変更するオプションはありません。

`FIN-006` は `finops-cost-allocation` タグポリシーと同じチェックを使いますが（[タグをポリシーに照らしてチェックする](check-tag-compliance.md)を参照）、見るのはキーがないことだけです。ポリシーが許可しない値を持つキーは、`FIN-006` の検出結果にはなりません。タグキーは大文字と小文字を区別するため、`owner` は `Owner` として数えられません。Cost Explorer からだけ得た行（取得元 `billing`）はチェックしません。

## 結果 {#results}

各チェックは、リソースごとに 3 つの結果のいずれかを返します。

- `fail`：チェックが表に書かれた状態を観察しました。リソースは一覧に載ります。
- `not_evaluated`：チェックに必要なデータがありません。リソースは理由とともに一覧に載ります。
- `pass`：リソースは数えられますが、一覧には載りません。

データの欠落が合格になることはありません。理由は次のとおりです。

| 理由 | 意味 |
|---|---|
| `identity_only` | リソースは Resource Groups Tagging API からしかわかっていないため、チェックが読むフィールドが行にありません。 |
| `field_missing` | チェックが読むフィールドが行にありません。`FIN-003` では、実行に開始時刻がない場合も含みます。 |
| `tags_not_read` | `FIN-006` のみ：キーがなく、この実行でそのリージョンの Tagging API の一覧取得が失敗しました。グローバルなリソースでは、そのアカウントの Tagging API の一覧取得がどれか失敗していれば該当します。 |
| `listing_not_read` | チェックに必要な一覧取得が、この実行で失敗しました。その一覧取得を必要とする各チェックは、その一覧取得とリージョンについて 1 行ずつを得ます。`ec2` の一覧取得が 1 つ失敗すると、4 行（`FIN-001`、`FIN-003`、`FIN-004`、`FIN-006`）になります。 |

## FinOps シート {#the-finops-sheet}

シートの最初の行には「These are observations from the inventory. A resource listed here may be intended.」（これはインベントリからの観察です。ここに載っているリソースは意図的なものかもしれません）と書かれています。

続いて一覧に載る結果が、次の列で並びます：`Check ID`、`Check`、`Result`、`Reason`、`Account`、`Region`、`Service`、`Resource Type`、`Resource ID`、`Name`、`Observed`。行はチェック ID、アカウント、リージョン、リソース ID の順に並べ替えられます。`Observed` にはチェックが見たものが書かれます。たとえば「no attachment」、「started 2026-05-02」、「state stopped」、「missing: CostCenter, Owner」です。API の応答からそれ以外のものがシートにコピーされることはありません。

一覧に載る結果の後には、チェックごとに 1 行で、`Fail`、`Not evaluated`、`Pass` の件数を示す表が続きます。

ドキュメントのジェネレーターがモックした AWS アカウントから作成したサンプル：

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`、`FinOps`

`FinOps` シート：

> These are observations from the inventory. A ...  

| Check ID | Check | Result | Reason | Account | Region | Service | Resource Type | Resource ID | Name | Observed |
|---|---|---|---|---|---|---|---|---|---|---|
| FIN-001 | EBS volume with no attachment | fail |  | 123456789012 | us-east-1 | EC2 | Volume | vol-57d5df4cfc9884b48 | acme-build-cache | no attachment |
| FIN-006 | Cost allocation tag key missing | fail |  | 123456789012 | global | IAM | Role | acme-orders-api-role |  | missing: CostCenter, Owner, Project, Environment |
| FIN-006 | Cost allocation tag key missing | fail |  | 123456789012 | us-east-1 | VPC | NetworkAcl | acl-3118daa9d5cc099a7 |  | missing: CostCenter, Owner, Project, Environment |
| FIN-006 | Cost allocation tag key missing | fail |  | 123456789012 | us-east-1 | S3 | Bucket | acme-data-lake | acme-data-lake | missing: Project |
| FIN-006 | Cost allocation tag key missing | fail |  | 123456789012 | us-east-1 | S3 | Bucket | acme-inventory-reports | acme-inventory-reports | missing: CostCenter, Owner, Project, Environment |
| FIN-006 | Cost allocation tag key missing | fail |  | 123456789012 | us-east-1 | S3 | Bucket | acme-new-bucket | acme-new-bucket | missing: CostCenter, Owner, Project, Environment |

`--per-account-reports` を使うと、各アカウントのレポートにはそのアカウントの結果だけが載ります。

`--template` を使うと、`FinOps` シートは書き出されません。チェックは、付属の `finops-checks` ポリシーセットとして、実行の状態スナップショットに対して実行され、検出結果は出力ディレクトリの `policy_findings_<timestamp>.json` に書き出され、コンソールにテキストの概要が表示されます。`--policy-fail-on` を指定しない場合、終了コードは変わりません。`--disable-state-management` も指定した場合はスナップショットがないため、FinOps の検出結果が書き出されなかったことが警告で示されます。

これらの検出結果は、同じ 6 つのチェックをポリシーとして書いた、付属のポリシーセット `finops-checks` によるものです。そこから 2 つのことが言えます。

- `--template` なしの実行の `FinOps` シートは、v1.4.3 が書き出したものとバイト単位で同じです（テストで、v1.4.3 から作ったゴールデンファイルと比較しています）。`--template` と `inventag policy check --set finops-checks` が使うポリシーエンジンは、ポリシー言語の明文化されたルールに従うため、いくつかの場合にシートとは異なる答えになります。テストで見つかったのは 5 つです：そのアカウントの Tagging API の一覧取得が失敗したときのグローバルなリソース（`FIN-006`）、Tagging API の一覧取得が失敗したリージョンで、すべてのキーがそろっているリソース（`FIN-006`）、失敗した Classic の `elb` の一覧取得で、エンジンはこれを `elbv2` の一覧取得のロードバランサーにも数えます（`FIN-005`）、ID しかわからないターゲットグループ（`FIN-005`）、そして ARN がなく `elbv2` の一覧取得が失敗したロードバランサーの理由の順序（`FIN-005`）です。これらのテストの範囲外については未検証です：そのほかの違い。
- `--policy-fail-on` はこれらの検出結果にも適用されます。`--finops-checks`、`--template`、`--policy`、`--policy-fail-on SEVERITY` を一緒に指定すると、その重大度以上で失敗した `FIN-` の検出結果は終了コード 7 になります。付属のチェックの重大度は `low` です。検出結果が終了コードを変えないというルールは、`--policy-fail-on` を指定しない場合に成り立ちます。

## `finops_checks` の結果 {#the-finops_checks-result}

コマンドラインは、結果を `FinOps` シートとしてだけ書き出します。Python では、`CloudBOMGenerator.generate_multi_account_bom()` がキー `finops_checks` の下にそれを返し、`json` 出力形式で書き出した JSON レポートの `metadata` にも同じキーがあります。キーの内容：

- `schema_version`：`1`。
- `summary`：チェックごとに 1 つのエントリで、`policy`（チェック ID）、`check`、`fail`、`not_evaluated`、`pass` を持ちます。
- `findings`：一覧に載る結果で、`policy`、`result`、`reason`、`account`、`region`、`service`、`resource_type`、`resource`、`name`、`message`（`Observed` のテキスト）を持ちます。

フラグを指定しない場合、このキーはありません。

## Cost Explorer からのコスト配分 {#cost-allocation-from-cost-explorer}

`--finops-cost-allocation` は 2 つ目のフラグで、既定でオフであり、`--finops-checks` と `--enable-cost-analysis` からは独立しています。各アカウントについて、そのアカウント自身の認証情報で Cost Explorer から先月の支出を読み取り、Excel レポートの最後のシートとして `FinOps costs` という名前のシートを追加します。

```bash
inventag --create-excel --finops-cost-allocation
```

### リクエスト {#requests}

アカウントごとに、次の順序で行います。

| リクエスト | 回数 |
|---|---|
| `CostCenter`、`Owner`、`Project`、`Environment`（組み込みの `finops-cost-allocation` タグポリシーのキー）に対する `ListCostAllocationTags` | 1 |
| サービス別にグループ化した `GetCostAndUsage` | 1 |
| リンクされたアカウント別にグループ化した `GetCostAndUsage` | 1 |
| それらのキーのうち、コスト配分タグとして有効なものごとにグループ化した `GetCostAndUsage` | 0 から 4 |

つまり、アカウントごとに最大 7 回のリクエストです。`ListCostAllocationTags` が有効でないと示したキーや、一覧に載せなかったキーは問い合わせません。その表には「not active as a cost allocation tag」または「not found as a cost allocation tag」と表示されます。`ListCostAllocationTags` 自体が失敗した場合は、4 つのキーすべてを問い合わせます。

応答の次のページ（`NextPageToken`）は、もう 1 回のリクエストになります。これは同じ 7 回の中から使われ、グループ化ごとに最大 3 回です。それより多くのページが必要な表は「incomplete」とマークされます。

`GetCostAndUsage` のリクエストが拒否またはスロットリングされた後は、InvenTag はそのアカウントについて Cost Explorer へのリクエストをそれ以上行いません。まだ読み取っていない表には同じステータスが付き、実行メモには、それ以上のリクエストを行わなかったことが示されます。

検出の前に、実行はリクエストの最大数を示す警告の行を 1 つ表示します。たとえば：`Cost Explorer: up to 7 request(s) in this run (billing validation: 0; cost trend: 0; cost allocation: 7). AWS charges for each.` 読み取り専用ガードの監査（`--audit-output`）が、この機能のリクエストをこの行の数より多く数えることはありません。

SDK はスロットリングされたリクエストを再試行し、再試行のたびに 1 回のリクエストとして数えられます。AWS は Cost Explorer のリクエストごとに課金します：[Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を参照してください。実際の AWS に対しては未検証です：これらのリクエスト（再試行と `ListCostAllocationTags` を含む）に対して AWS が課金する内容。

### FinOps costs シート {#the-finops-costs-sheet}

シートは注記で始まります：金額は Cost Explorer が返したとおりで、アカウントごとにそのアカウント自身の認証情報で読み取った直近の 1 か月まるごとのものであり、個々のリソースのコストではありません。続いて、アカウント、グループ化、値ごとに 1 行で、`Account`、`Grouping`、`Value`、`Amount`、`Currency`、`Metric`、`Period start`、`Period end`、`Status` の列が並びます。

- 期間は、実行を開始した月の前の暦月です。`Period end` は実行した月の 1 日です。
- メトリクスは `UnblendedCost` です。金額は AWS が返したテキストで、InvenTag は加算、除算、丸めを行いません。
- タグのグループ化で、値 `(no value)` は、そのタグキーを持たない支出です。
- 読み取れなかった表には、そのステータスを示す 1 行があります。たとえば「not read: access denied」です。実行メモにもそれが示され、拒否されたリクエストには `Permissions:` の行が付きます。スキャンの結果と終了コードは、フラグがない場合と同じです。
- 読み取れたものの支出がない表には、ステータス「no spend returned」の 1 行があります。

`--per-account-reports` を使うと、各アカウントのレポートにはそのアカウントの表だけが入ります。`--template` を使うとリクエストは行われず、InvenTag は警告を表示して、`FinOps costs` シートを書き出しません。

### `finops_costs` キー、スナップショット、変更レポート {#the-finops_costs-key-the-snapshot-and-the-change-report}

- Python では、`CloudBOMGenerator.generate_multi_account_bom()` の結果と JSON レポートの `metadata` に、キー `finops_costs` があります：`schema_version`、`metric`、そしてアカウントごとの期間、リクエスト数、各タグキーのステータス、表です。
- 状態スナップショットには `metadata.tags.cost_allocation` が入ります。中身は表だけです（サービス、リンクされたアカウント、タグの値ごとの合計。リソース ID はありません）。スナップショットは引き続き所有者だけが読めます（モード 0600）。`--no-cost-in-snapshot` を指定すると、数値はスナップショットに入りません。シートはそれでも書き出されます。`--finops-cost-allocation` なしでは、このフラグは何も変えず、警告でそのことが示されます。
- 管理（支払者）アカウントから読み取ると、リンクされたアカウントの表には、組織のすべてのメンバーアカウントがその支出とともに載ることがあり、この実行でスキャンしなかったアカウントも含まれます。また、タグの表には、AWS が返したとおりのタグの値（たとえば `Owner` の名前やメールアドレス）が入ります。これらはシート、スナップショット、変更レポートに入ります。スナップショットに入れないようにするには `--no-cost-in-snapshot` を使ってください。実際の AWS に対しては未検証です：支払者アカウントの応答に含まれる内容。
- この実行でコスト配分を読み取った場合、変更レポートに「Cost, previous run to this run」のブロックが加わります。2 つのスナップショットが異なる月を含む場合は、前回の実行と今回の実行の各値を並べて示します。そうでない場合は、比較がない理由を 1 行で示します：前回のスナップショットに数値がない、両方の実行が同じ月を読み取った、または `--no-cost-in-snapshot` が指定された、のいずれかです。

### 必要なものと、検証されていない内容 {#what-it-needs-and-what-is-not-verified}

このフラグには `ce:GetCostAndUsage` と `ce:ListCostAllocationTags` が必要です。どちらもリポジトリのポリシーに含まれています（[IAM 権限](../reference/iam-permissions.md)を参照）。

実際の AWS に対しては未検証です：

- タグキーに支出が表示されるのは、請求（支払者）アカウントでコスト配分タグとして有効化した後だけであること。
- 組織のメンバーアカウントでは支払者アカウントより少なく見える場合があり、メンバーアカウントからは `ListCostAllocationTags` が応答しない場合があること。
- 応答がテストで使う形になっていること。テストでは、botocore のサービスモデルに照らしてチェックした、Cost Explorer と同じ形の応答を使っています。

## `--enable-cost-analysis` のコストの推移 {#the-cost-trend-of---enable-cost-analysis}

`--enable-cost-analysis` は `--finops-checks` と `--finops-cost-allocation` から独立しています。AWS Pricing API による推定に加え、Cost Explorer から直近 2 か月分（いずれも 1 か月まるごと）の各サービスの請求額を読み取り、`Cost Analysis` シートに表を追加します。列は [Cost Analysis シート](../reference/outputs.md#cost-analysis-sheet)にあります。

- **アカウントごとに、そのアカウント自身の認証情報で。** 複数のアカウントのスキャンでは、各アカウントの請求を読み取ります。v1.5.0 より前は、最初のアカウントの認証情報で 1 つの請求を読み取り、各サービスの数値をそのサービスのリソースに分けていました。
- **Cost Explorer へのリクエストはアカウントごとに最大 2 回**で、サービスの数には左右されません。2 か月分を読む 1 回と、応答の次のページがある場合だけの 2 回目です。これは、請求の検証のためのアカウントごとに最大 1 回に加えてのものです。スロットリングされたリクエストは合計 10 回まで再試行され、再試行のたびに 1 回のリクエストとして数えられます。AWS はリクエストごとに課金します。[Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を参照してください。検出の前に表示される回数の行には、この分が `cost trend: N` として示されます。
- **アカウントとサービスごとに 1 行で、リソースごとにはなりません。** 数値は、そのアカウントでのそのサービスの請求額の合計です。リソースのコストではなく、リソースに配分されることもありません。
- **サービスは請求上の名前で探します。** S3、SQS、SNS にも推移が付き、EC2 の数値には `Amazon EC2 Container Registry (ECR)` など、請求上の名前に「EC2」を含むほかのサービスは含まれなくなりました。サービスの数値は、`Billing names counted` 列に示した請求上の名前の合計です。`EC2 - Other`（ボリューム、NAT ゲートウェイ、データ転送）は別の請求上の名前であり、EC2 の行には含まれません。
- **月は月と比較します。** 実行前の 1 か月まるごとの 2 か月のうち、前の月と後の月を比較し、途中までの月と 1 か月まるごとの月を比べることはありません。
- **失敗したリクエストは警告 1 つになります。** 拒否されたリクエストには `Permissions:` の行が残ります。ほかの理由で失敗したリクエストは、そのアカウントについて警告を 1 つ出し、そのアカウントには推移がなくなります。

以前のリリースからの移行：Python の結果の `cost_analysis["cost_trends"]` のエントリには、もう `resource_id` がありません。アカウントとサービスごとに 1 つのエントリがあり、代わりに `account_id`、`billing_names`、`resource_count`、`previous_month`、`current_month`、`unit` を持ちます。複数アカウントの実行の数値、EC2 の数値、そして推移を持つようになったサービスが変わります。

実際の AWS に対しては未検証です：実際のアカウントの請求、支払者アカウントとメンバーアカウントのそれぞれに見える内容、応答が 1 ページに収まるかどうか。

## チェックで見えないもの {#what-the-checks-cannot-see}

- `FIN-004` は期間を示しません。インスタンスの一覧には信頼できる停止時刻がないため、停止しているインスタンスは停止期間にかかわらず一覧に載ります。
- `FIN-005` はターゲットのヘルスを読みません。ターゲットがすべて異常なロードバランサーも合格になります。ターゲットのヘルスを読むには、新しい AWS 呼び出しが必要になります。
- ここに載っているリソースは意図的なものかもしれません。たとえば、意図して停止したインスタンスや、保持ルールで残しているスナップショットです。
- チェックは金額を示しません。
- 実際の AWS に対しては未検証です：すべての種類のアカウントで、一覧取得が各チェックに必要なフィールドを持っていること。
