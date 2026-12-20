---
title: 出力ファイル
description: InvenTag が書き出すすべてのファイル（Excel と Word のレポート、タグコンプライアンスの JSON、スナップショット、変更レポート）の名前、場所、内容。
sidebar_position: 4
---

# 出力ファイル

**対象読者：** InvenTag の出力をスクリプトで処理する人や、レポートをほかの人に説明する人。

**このページでわかること：** InvenTag が書き出すすべてのファイルの名前、場所、内容。

すべては出力フォルダーに置かれます。`--output-directory` や設定テンプレートの `output_directory` を設定しない限り、出力フォルダーは `bom_output/` です。InvenTag がほかに書き込む場所は、指定したファイル（`--log-file`、`--audit-output`、`templates init --output`）、`--s3-bucket` を使った場合の S3 バケット、そして Google のオプションを使った場合の Google ドライブと、`--google-oauth-client` を使った場合のサインインのトークンのファイル `~/.config/inventag/google-token.json` だけです。

出力ファイルは自分のユーザーだけが読み書きできる状態で作成され、新しい出力フォルダーも自分のユーザーだけのものになります。

Windows に対しては未検証です：ファイルとフォルダーが自分のユーザーだけのものになること。

このページのサンプルは、モックした AWS に対するオフライン実行によるものです（サンプルデータ）。

## ファイルの一覧 {#file-list}

| ファイル | 書き出される条件 | 内容 |
|---|---|---|
| `multi_account_bom_<timestamp>.xlsx` | `--create-excel`、または出力のフラグなし | Excel レポート |
| `multi_account_bom_<timestamp>.docx` | `--create-word` | Word レポート |
| `multi_account_bom_<timestamp>.html` | `--create-html` | HTML レポート。[HTML レポート](#html-report)を参照してください。 |
| `<account-id>_bom_<timestamp>.xlsx`、`.docx`、`.html` | `--per-account-reports`。`multi_account_bom_*` のファイルの代わり | リソースのあるアカウントごとに 1 つのレポート |
| `tag_compliance_<timestamp>.json` | タグポリシーが有効な場合 | タグのチェックの結果 |
| `state/state_<timestamp>.json` | `--disable-state-management` でない限り、すべての実行 | 見つかったすべてのリソースのスナップショット。シークレットの値はマスクされます。`metadata.tags.coverage_summary` は、アカウントごとに、一覧取得の呼び出しがどう終わったか（`ok`、`empty`、`denied`、`throttled`、`error`、`timeout`、そして `--account-services` が除外したサービスの `out_of_scope`）を数えます。`metadata.tags.units_not_read` は、読み取られなかった一覧取得を示し（失敗したものがある場合のみ）、`metadata.tags.inventag_version` は、スナップショットを書き出した InvenTag のバージョンを示します。30 日より古いスナップショットと、新しい順で 100 件を超えるスナップショットは削除されます（`--state-retention-days`、`--state-max-snapshots`）。 |
| `state/metadata.json` | スナップショットがある場合 | スナップショットの索引：時刻、アカウント、リージョン、リソースの数、チェックサム |
| `policy_findings_<timestamp>.json` | `--policy`（`--policy-format` の既定）、`--template` と一緒の `--finops-checks`、または `inventag policy check --format json` | スナップショットに対してポリシーをチェックした結果。[ポリシーの検出結果](#policy-findings)を参照してください。 |
| `policy_findings_<timestamp>.sarif`、`.xml`、`.md` | `--policy-format sarif`、`junit`、`markdown`、または `inventag policy check` の `--format` での同じ語 | 同じ結果を、SARIF 2.1.0、JUnit XML、Markdown で。`junit` は `.xml` を、`markdown` は `.md` を書き出します。 |
| `changelog_<timestamp>.md` | `--no-generate-changelog` または `--disable-delta-detection` でない限り、2 回目以降の実行 | 前回のスナップショット以降に追加、削除、変更されたもの。[変更を追跡する](../guides/track-changes.md)を参照してください。 |
| `--audit-output` で指定したファイル | 要求した場合 | 実行で呼び出したすべての AWS オペレーション |
| `state/partial/<key>/<account-id>.json` | 一部のアカウントが失敗した実行 | 完了したアカウントの結果。`--resume` で再利用され、完全な実行の後に削除されます |

`<timestamp>` は `YYYYMMDD_HHMMSS` です。レポート、Word、変更レポート、タグコンプライアンスの名前には、コンピューターのローカル時刻が使われます。スナップショットと S3 のフォルダーには UTC が使われます。`policy_findings_` ファイルの `<timestamp>` は、チェックしたスナップショットに保存された時刻（UTC）で、チェックした時刻ではありません。

既定のブックには API のフィールドごとに `raw_data.*` 列があるため、シートは横に長くなることがあります。スナップショットはインデント付きの JSON で、すべてのリソースの `raw_data` 全体を保持するため、大きくなることがあります。`raw_data.*` 列を省くオプションやスナップショットを圧縮するオプションは現在ありません。どちらも後のリリースで提供する予定です。

## Excel レポート {#excel-report}

**テンプレートを使わない場合**、ブックには次のものがあります。

- **Summary：** Service、Resource Count、Percentage と、合計。
- **サービスごとに 1 つのシート**（たとえば `EC2`、`S3`、`VPC`）。サービス名順に並び、平坦化した `raw_data.*` と `tags.*` の列を含め、そのリソースで見つかったすべてのフィールドが載ります。ID をキーとするマップの API のフィールドは、1 つの JSON のセルになります。行はタイプ、名前、ID の順に並べ替えられます。すべての行には、`source` 列（`service-api`、`tagging-api`、`billing`：その行を返した API）、`sources` 列（そのすべてを `+` でつないだもの）、`detail_level` 列（サービス自身の API による行は `full`、それ以外は `identity`）があります。
- **Network Analysis** と **Security Analysis** のシート。`--enable-network-analysis` または `--enable-security-analysis` を指定した場合のみ。
- **Cost Analysis** シート。`--enable-cost-analysis` を指定した場合のみ：AWS Pricing API による推定月額コスト（請求書ではありません）と、Cost Explorer によるアカウントとサービスごとの請求額の表。[Cost Analysis シート](#cost-analysis-sheet)を参照してください。
- **FinOps** シート（最後のシート）。`--finops-checks` を指定した場合のみ：[FinOps シートと `finops_checks` キー](#finops-sheet-and-the-finops_checks-key)を参照してください。

Lambda の環境変数、CloudFormation のスタックの出力、Glue のトリガーの引数、接続文字列、署名付き URL など、シークレットを含みやすいフィールドの値は、すべてのレポート、スナップショット、ログで `***REDACTED***` と表示されます。フィールド名はそのまま残ります。[機能の状況](../getting-started/status.md#what-inventag-finds-and-what-it-does-not)を参照してください。

**レポートテンプレートを使う場合**、レイアウトはテンプレートに従います。

- **Summary：** タイトル、作成時刻、アカウントとリージョンの数、Service / Resources / Share の表、そしてタグポリシーがある場合はコンプライアンスの件数。
- **リソースのシート：** サービスごとに 1 つ、または `layout: single-sheet` の場合は 1 つのシート。ヘッダー行は既定で書式が設定され、固定され、フィルターできます。
- **Tag Compliance**（タグポリシーがある場合）：対象となるリソースごとに 1 行、続いて欠けている件数と無効な件数を示すルールの表。

シート名は Excel のルールに従います：最大 31 文字で、`[ ] : * ? / \` は使えません。重複する名前には番号が付きます。`=` で始まるセルの値はテキストとして保存され、数式になることはありません。行はサービス、タイプ、名前、ID の順に並べ替えられます。

実際のファイルから作った各レイアウトのプレビューは、[組み込みテンプレート](../templates/catalogue.md)にあります。

## FinOps シートと `finops_checks` キー {#finops-sheet-and-the-finops_checks-key}

`--finops-checks` を使うと、既定のブックの最後に `FinOps` シートが加わります。最初の行は注記で、続いて一覧に載る結果が、`Check ID`、`Check`、`Result`、`Reason`、`Account`、`Region`、`Service`、`Resource Type`、`Resource ID`、`Name`、`Observed` の列で、チェック ID、アカウント、リージョン、リソース ID の順に並びます。その後に、チェックごとの件数（`Fail`、`Not evaluated`、`Pass`）の表が続きます。`--template` を使うと、`FinOps` シートは書き出されません。

コマンドラインは、これらの結果の JSON ファイルを書き出しません。Python では、`CloudBOMGenerator.generate_multi_account_bom()` の結果にキー `finops_checks` があり、`json` 出力形式で書き出した JSON レポートの `metadata` にもあります。フラグを指定しない場合、このキーはありません。フィールドは[FinOps チェック](../guides/finops-checks.md#the-finops_checks-result)に一覧があります。

## FinOps costs シートと `finops_costs` キー {#finops-costs-sheet-and-the-finops_costs-key}

`--finops-cost-allocation` を使うと、既定のブックの最後に `FinOps costs` シートが加わります（両方のフラグがオンの場合は `FinOps` シートの後）。注記に続いて、アカウント、グループ化、値ごとに 1 行で、`Account`、`Grouping`、`Value`、`Amount`、`Currency`、`Metric`、`Period start`、`Period end`、`Status` の列が並びます。`CloudBOMGenerator.generate_multi_account_bom()` の結果と JSON レポートの `metadata` にはキー `finops_costs` があり、スナップショットには `metadata.tags.cost_allocation` があります（`--no-cost-in-snapshot` でない限り、表のみ）。[FinOps チェック](../guides/finops-checks.md#cost-allocation-from-cost-explorer)を参照してください。

## Cost Analysis シート {#cost-analysis-sheet}

`--enable-cost-analysis` を使うと、既定のブックに `Cost Analysis` シートが加わります。最初の行には、数値が AWS Pricing API による推定で、請求書ではないことが書かれます。表は次の順序で続きます：`Summary`、サービス別の推定月額コスト、最も高額なリソース（上位 50）、コストの推移、忘れられている可能性のあるリソース、推奨事項。`Summary` の後の表は、行がない場合は省かれます。

コストの推移の表のタイトルは「Billed cost by account and service, last two full months (Cost Explorer; a service total, not a resource's cost)」です。そのアカウント自身の Cost Explorer の請求から、アカウントとサービスごとに 1 行で、次の列があります。

| 列 | 内容 |
|---|---|
| `Account` | リソースのアカウント ID |
| `Service` | レポートでのサービス名。たとえば `EC2` や `S3` |
| `Resources` | そのアカウントのそのサービスのリソースがレポートにいくつあるか |
| `Earlier month` | 実行前の 2 か月（いずれも月全体）のうち前の月。`YYYY-MM` の形式 |
| `Billed (USD)`（1 つ目） | その月にそのサービスに対して Cost Explorer が請求した額 |
| `Later month` | 後の月。`YYYY-MM` の形式 |
| `Billed (USD)`（2 つ目） | 後の月にそのサービスに対して Cost Explorer が請求した額 |
| `Change %` | 前の月から後の月への変化。小数点以下 1 桁に丸めます。請求がゼロの月からは、後の月に請求があれば 100、なければ 0 |
| `Direction` | `increasing` か `decreasing`、または増減が 5% 未満の場合は `stable` |
| `Billing names counted` | その行で合計した Cost Explorer のサービス名。カンマ区切り |

金額の列には、Cost Explorer が返した単位が表示されます。すべての行が同じ単位なら `Billed (USD)`、そうでなければ `Billed (unit as returned)` となり、各セルの末尾にその単位が付きます。行はアカウント内のサービスの合計であり、1 つのリソースのコストではなく、リソースに配分されることもありません。サービスの数値は、その行に示した請求上の名前の合計です。`EC2 - Other`（ボリューム、NAT ゲートウェイ、データ転送）は別の請求上の名前であり、EC2 の行には含まれません。`Amazon EC2 Container Registry (ECR)` も含まれません。推移のリクエストが拒否された、または失敗したアカウントや、セッションのないアカウントには行がなく、実行は警告でそのことを示します。月は、実行前の 2 か月（いずれも月全体）です。

Python では、同じ行が `CloudBOMGenerator.generate_multi_account_bom()` の結果の `cost_analysis["cost_trends"]` にあります。各エントリには、`account_id`、`service`、`billing_names`、`resource_count`、`previous_month`、`current_month`、`previous_monthly_cost`、`current_monthly_cost`、`cost_change_percentage`、`trend_direction`、`alert_triggered`、`unit` があります。v1.5.0 より前は、どのシートにも推移は表示されず、`cost_trends` の各エントリはリソース（`resource_id`）を示し、サービスの合計をそのリソースの数で割った値を持っていました。それらのエントリはなくなりました。`cost_trends` から `resource_id` を読むコードは、代わりにアカウントとサービスごとに 1 つのエントリを読む必要があります。[FinOps チェック](../guides/finops-checks.md#the-cost-trend-of---enable-cost-analysis)を参照してください。

実際の AWS に対しては未検証です：実際のアカウントが返す請求。管理（支払者）アカウントとメンバーアカウントのそれぞれに見える内容を含みます。

## ポリシーの検出結果 {#policy-findings}

`inventag policy check`、`--policy`、そして `--template` と一緒の `--finops-checks` は、状態スナップショットに対してポリシーをチェックした結果を、出力ディレクトリ（`inventag policy check` では `--output-directory` のフォルダー）に `policy_findings_<timestamp>.<extension>` という名前のファイルで書き出します。

| 拡張子 | 形式 | 書き出される指定 |
|---|---|---|
| `.json` | 完全な結果 | `json` |
| `.sarif` | コードスキャンツール向けの SARIF 2.1.0 | `sarif` |
| `.xml` | ポリシーごとに 1 つのテストケースを持つ JUnit XML | `junit` |
| `.md` | ポリシーごとに最大 50 行の Markdown の表 | `markdown` |

スキャンは、`--policy-format` で別の指定がない限り `.json` を書き出します。`inventag policy check` は画面にテキストを表示し、`--format` で指定しない限りファイルは書き出しません。終了コード 1 または 2 で終了する場合は何も書き出しません。Linux と macOS では、スキャンでも `inventag policy check` でも、ファイルは所有者だけが読み書きできます（モード 0600）。InvenTag がそのために作成するフォルダーはモード 0700 で、既存のフォルダーはモードを保ちます。

JSON ファイルには、次のトップレベルのキーがあります：`schema_version`、`inventag_version`、`now`、`snapshot`、`baseline`、`policies`、`summary`、`findings`、`not_evaluated_units`、`not_evaluated_policies`、`unused_waivers`。キーは並べ替えられ、ファイルは改行で終わります。ホスト名、ユーザー名、絶対パス、実行時の時刻は含まないため、同じスナップショットとポリシーからは同じバイト列が得られます。その JSON Schema は InvenTag にパッケージされており（`inventag/policy/outputs/schemas/policy-findings-1.json`）、`$id` はウェブのアドレスではなく、`urn:inventag:schema:policy-findings:1` という名前です。

- `findings` には、結果が `fail`、`waived`、`not_evaluated` の各行が載ります。`pass` と、ポリシーが選ばない行（`out_of_scope`）は、`summary` と各ポリシーの `counts` に数えられますが、一覧には載りません。
- `not_evaluated` の検出結果には `reason` があります：`identity_only`、`field_missing`、`tags_not_read`、`listing_not_read`、`not_comparable`、`not_convertible`、`value_too_long`。データの欠落が合格になることはありません。
- `not_evaluated_units` には、スキャンで読み取られず、ポリシーが必要としたはずの一覧取得が載ります。`unused_waivers` には、何にも一致しなかった例外（waiver）が、`why`（`no match`、`expired`、`unknown policy`、`superseded`）とともに載ります。
- `summary.exit_code` は、`inventag policy check` では 0、7、8 のいずれかです。スキャンでは、スキャンが終了するコード：0、3、4、5、6、7 のいずれかで（5、6、3、4 は 7 より優先されます）、テキストの最後の行も同じことを示します。
- リソースのフィールドの値は `--show-values` を指定した場合にのみ表示され、マスクされた値はマスクされたままです。SARIF と JUnit が値を含むことはありません。

テキストと Markdown の形式では、最後の行が終了コードの意味を示します。たとえば `Exit code 7: at least one finding failed at severity high or higher.` です。しきい値がない場合は `Exit code 0: findings are reported; no threshold was set.` となります。[終了コード](./cli.md#exit-codes)を参照してください。

`--policy` を使ったスキャンでは、最後の行はスキャンが終了するコードを示します：`--policy-fail-on` 以上で失敗した検出結果があれば 7 です（スキャンが 8 で終了することはなく、8 になるのは `inventag policy check` だけです）。3、4、5、6 はその意味を保ち、当てはまる場合は優先されます。その場合、行は次のいずれかになります。

- `Exit code 3: the template's tag policy found violations (fail_on_tag_violations); this code comes before the policy check's code.`
- `Exit code 4: a security group rule is at or above --risk-threshold; this code comes before the policy check's code.`
- `Exit code 5: an account could not be scanned (--fail-on-account-error); this code comes before the policy check's code.`
- `Exit code 6: no resources were found (--fail-if-empty); this code comes before the policy check's code.`

未検証です：GitHub のコードスキャンが SARIF ファイルをどう表示するか、GitLab が JUnit ファイルをどう表示するか。テストでは、ファイルをゴールデンファイルと比較し、SARIF ファイルは完全な SARIF のスキーマではなく、InvenTag にパッケージされた短いスキーマと比較しています。

## Word レポート {#word-report}

**テンプレートを使わない場合：** タイトル、エグゼクティブサマリー、サービスの表、そしてサービスごとに最大 50 件のリソースを 6 列（Name、Id、Type、Region、Tags、Service）で載せます。そのサービスのどのリソースにも名前がない場合、列は Id、Type、Region、Tags、Service、Source Account Name です。

**レポートテンプレートを使う場合：** `word.sections` に一覧にしたセクション。表にはページごとに繰り返されるヘッダー行があり、スクリーンリーダー向けにヘッダーとしてマークされています。ロゴがある場合は代替テキストが付きます。

## HTML レポート {#html-report}

`--create-html` は、レポートを 1 つの静的な HTML ファイル `multi_account_bom_<timestamp>.html` として、出力フォルダーに書き出します。拡張子を除いたファイル名は、その実行の Excel と Word のファイルと同じです。`--per-account-reports` を使うと、各アカウントに専用の `<account-id>_bom_<timestamp>.html` ができます。ファイルはウェブブラウザーで開きます。

```bash
inventag --create-excel --create-html
```

- `--create-html` だけを指定すると、HTML ファイルだけを書き出します。`--create-excel` や `--create-word` と一緒に指定すると、それらのレポートに加えて HTML ファイルが書き出されます。
- `--create-html` なしの実行では HTML ファイルは書き出されず、動作は変わりません。
- 実行でリソースが見つからなかった場合、Excel と Word のレポートと同じく、HTML ファイルは書き出されません。
- `--s3-bucket` を使うと、HTML ファイルもほかのレポートと一緒にアップロードされます。InvenTag はアップロード時にコンテンツタイプを設定しません。実際の AWS に対しては未検証です：ブラウザーが S3 のオブジェクトを表示せずにダウンロードすること。

**ファイルの内容**（この順序）：

- **目次：** セクションへのリンク。各サービスとそのリソースの数も載ります。
- **概要：** レポート内のアカウントとリージョン、リソースとサービスの数、ファイルを書き出した時刻、実行メモ、サービス別のリソース（合計付き）、リージョン別のリソース。
- **サービス別のリソース：** サービスごとに 1 つの閉じたセクション。セクションを開くと、そのリソースが表示されます。表の行は既定の Excel レポートのそのサービスのシートと同じで、列は 7 つです：Resource（名前と ID）、Type、Region、Account、State、Created、Tags（最初の 3 つのタグと、残りの数）。各列には、決まったフィールドの一覧のうち値を持つ最初のものが表示され、リソースにそのどれもない場合は空になります。各リソースの下では、**All fields** を開くと、そのシートのリソースの行のうち値を持つすべてのフィールドが、列の見出しとともに（`raw_data.*` と `tags.*` の列を含め）シートの列の順序で表示されます。空のフィールドが省かれるのは HTML ファイルだけで、Excel レポートは変わりません。シークレットの値は、Excel レポートと同じく `***REDACTED***` としてマスクされます。
- **タグコンプライアンス：** タグポリシーの概要。実行でチェックした場合（たとえばタグポリシーテンプレートを使った場合）のみ。
- **ネットワーク分析** と **セキュリティ分析：** VPC の表とセキュリティグループの表。`--enable-network-analysis` または `--enable-security-analysis` を指定した場合のみ。
- **FinOps** と **FinOps costs：** Excel のシートと同じ表。`--finops-checks` または `--finops-cost-allocation` を指定した場合のみ。検出結果の表では、シートの `Check ID` と `Check` の列が 1 つの `Check` 列になります（たとえば `FIN-001: Stopped instance`）。
- **カバレッジとエラー：** アカウント、各アカウントで一覧取得の呼び出しがどう終わったか（`ok`、`empty`、`denied`、そのほかの結果）、拒否された権限。アカウントの表の `Read in part` 列は、アカウントがスキャンの終わりより前に止まった場合や、その中の一覧取得が読み取られなかった場合に `Yes` になります。これは、「Not read in account」の実行メモが示すアカウントと同じです。

ファイル内のどの表も 10 列を超えません。それより多くなる表（たとえば、多くのキーを持つ拒否された権限の表）は、セルごとに 1 行として、Row、Field、Value の列で書き出されます。

ファイルには、`--enable-cost-analysis` の Cost Analysis の表と、`--policy` の検出結果（それらは `policy_findings_<timestamp>.json` にあります）は含まれません。並べ替え、フィルター、グラフはありません。

**レポートテンプレートを使う場合：** `--template` を使っても、HTML ファイルは上で説明したレイアウトになります。テンプレートのセクションは Excel と Word のレポートにだけ適用され、実行ではそのことを示す警告が 1 つ表示されます。`--word-template` または `--excel-template` を使うと、HTML ファイルはそのテンプレートの文書のタイトル、会社名、ロゴを使います（Word のテンプレートが優先）。ロゴは PNG または JPEG のファイルでなければならず、ファイルに埋め込まれます。`--create-html` だけと一緒に `--excel-template` を指定すると、Excel レポートが書き出されないため、終了コード 2 で止まります。

**ファイルの安全性：**

- アカウントからのすべての値（名前、タグ、設定）はエスケープされるため、タグの値の中のマークアップはテキストとして表示され、実行されることはありません。テキストの方向を変える文字と制御文字は取り除かれるため、値が逆向きや並べ替えた形で表示されることはありません。
- ファイルには JavaScript がなく、ファイルの外からは何も読み込みません。ほかのサイトからのスクリプト、スタイルシート、フォント、画像はありません。リンクは同じファイル内のセクションへのものだけです。画像はテンプレートのロゴだけで、`data:` URI として埋め込まれています。
- ファイルには次の Content-Security-Policy が付いており、ブラウザーにそれ以外のものを読み込まないよう指示します：`default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'`。
- ファイルは完全に書き出されるか、まったく書き出されないかのどちらかで、ほかのレポートと同じく、自分のユーザーだけが読み書きできます。
- このフラグによって、実行がリソースの値をログに書き込むことはありません。

:::warning HTML ファイルは非公開に

HTML ファイルには、AWS アカウントのデータ（リソースの名前、ID、タグ、設定）が含まれています。Excel レポートと同じように扱ってください。ウェブサイトで公開したり、Excel ファイルより広く共有したりしないでください。

:::

幅が 768 ピクセル以下の画面では、各リソースは表の行ではなく、ラベルと値のブロックとして表示されます。ファイルには印刷用のスタイルがあり、目次を隠し、すべてのセクションとすべての **All fields** の一覧を開いた状態で印刷し、表のリソースの行をページの境目で分割しないようブラウザーに求めます。すべての一覧が開いた状態で印刷されるため、大きなレポートは多くのページになります（モックした 174 件のリソースで A4 で 173 ページ）。

レイアウトは、モックしたデータを使い、Chromium（Playwright によるヘッドレス）で目視で確認しました：幅 1440 ピクセルと 390 ピクセル、そして PDF への印刷です。ほかのブラウザー（Firefox、Safari、Edge）や実際のスマートフォンに対しては未検証です：ファイルの見た目と印刷結果。

以下のサンプルは、モックした AWS に対するオフライン実行によるものです（サンプルデータ）。

```html title="multi_account_bom_20261112_090000.html (first lines)"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src &#x27;none&#x27;; style-src &#x27;unsafe-inline&#x27;; img-src data:; base-uri &#x27;none&#x27;; form-action &#x27;none&#x27;">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AWS Resource Inventory - BOM Report</title>
```

```text title="multi_account_bom_20261112_090000.html (outline)"
AWS Resource Inventory - BOM Report
  Contents
  Summary
      table: Resources by service
      table: Resources by region
  Resources by service
    ATHENA (1) (closed section)
      table: ATHENA resources
    DYNAMODB (1) (closed section)
      table: DYNAMODB resources
    EC2 (4) (closed section)
      table: EC2 resources
    EVENTS (1) (closed section)
      table: EVENTS resources
    IAM (1) (closed section)
      table: IAM resources
    KMS (14) (closed section)
      table: KMS resources
    LAMBDA (1) (closed section)
      table: LAMBDA resources
    S3 (6) (closed section)
      table: S3 resources
    VPC (10) (closed section)
      table: VPC resources
  Coverage and errors
      table: Accounts
      table: Listings by outcome
```

## タグコンプライアンスの JSON {#tag-compliance-json}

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

## スナップショット {#snapshots}

```text title="bom_output/ after two runs (reports omitted)"
bom_output/changelog_20261112_090100.md
bom_output/state/metadata.json
bom_output/state/state_20261112_090000.json
bom_output/state/state_20261112_090100.json
```

```json title="state/state_<timestamp>.json (structure)"
{
  "top_level_keys": [
    "compliance_data",
    "metadata",
    "network_analysis",
    "resources",
    "security_analysis"
  ],
  "one_resource": {
    "service": "S3",
    "resource_type": "Bucket",
    "resource_id": "acme-app-logs",
    "arn": "arn:aws:s3:::acme-app-logs",
    "region": "us-east-1",
    "tags": {
      "Environment": "prod",
      "Owner": "platform",
      "CostCenter": "CC-1001",
      "Project": "storefront",
      "DataClassification": "internal"
    },
    "source_account_id": "123456789012"
  }
}
```

## 監査の JSON {#audit-json}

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
  "total_calls": 93,
  "allowed_calls": 93,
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

## S3 のオブジェクト {#s3-objects}

`--s3-bucket acme-inventory-reports --s3-key-prefix bom-reports/` を使うと、各実行はその実行にちなんだ名前のフォルダーの下にファイルを置きます。

```text title="Objects in s3://acme-inventory-reports"
bom-reports/20261112_090000/multi_account_bom_20261112_090000.xlsx
```

## ターミナルへの出力 {#terminal-output}

`--verbose` を指定しない場合、実行は警告、エラー、書き出したファイルを表示します。テンプレートを使う場合、各ファイルは `Wrote <path>` として表示され、ポリシーが有効な場合はその後に 1 行のタグポリシーの概要が続きます。テンプレートを使わない場合、既定のレポートは `Data exported to <path>` として表示され、`--create-html` を使うと HTML ファイルにも専用の `Data exported to <path>` の行があります。`--policy` を使うと、ポリシーの概要は常に表示されます。`Policy findings: <path>` の行は INFO レベルでログに記録され、`--verbose` を指定した場合にのみ表示されます。オプションをまったく付けない場合、`inventag` はヘルプページを表示して終了コード 2 で終了します。

## 終了コード {#exit-codes}

[コマンドラインリファレンス](./cli.md#exit-codes)を参照してください。
