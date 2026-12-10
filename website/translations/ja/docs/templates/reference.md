---
title: テンプレートリファレンス
description: InvenTag のテンプレート（レポート、タグポリシー、設定）のすべてのフィールドと、その型、既定値、役割。
sidebar_position: 4
---

# テンプレートリファレンス

**対象読者：** テンプレートを書いたりレビューしたりしていて、フィールドの正確な名前、型、既定値が必要な人。

**このページを読むと：** 推測に頼らずにどんなテンプレートでも書き、検証のエラーを自信を持って読めるようになります。

## ファイルの構成 {#file-layout}

すべてのテンプレートは、同じトップレベルのフィールドを持つ YAML ファイルです。

```yaml
format_version: 1          # optional; 1 is the only version
kind: report               # report | tag-policy | config
name: acme-bom             # lower-case letters, digits and hyphens
description: One sentence shown by 'templates list'
extends: standard-bom      # optional: a template name or a relative path
spec:                      # the settings for this kind
  title: Acme Cloud Inventory
```

- ファイルの拡張子は `.yaml` または `.yml` で、最大 256 KiB の UTF-8 テキストでなければなりません。パスで渡すファイルは JSON（`.json`）でもかまいません。たとえば `--template ./my.json` です。検索フォルダーで名前によって見つかるテンプレートは `.yaml` または `.yml` でなければならず、`templates init` は `.yaml` を書き出します。
- ファイル名は `name` と一致させてください（`acme-bom.yaml` は `name: acme-bom` を持ちます）。名前による検索ではファイル名を使います。
- 不明なフィールドはエラーになるため、入力ミスが見過ごされることはありません。
- 重複したキーはエラーになります。
- YAML がテキストとして扱うように、アカウント ID と 16 進数の色は引用符で囲んでください（`"012345678901"`、`"1F3A5F"`）。

## ほかのファイルへの参照 {#references-to-other-files}

`extends`、`tag_policy`、`report_template`、`logo` は、ほかのファイルを指すことができます。

- **名前**（`standard-bom`）は[検索フォルダー](./index.md#where-inventag-looks-for-templates)で探されます。
- **相対パス**（`./policies/strict.yaml`）は、それを含むテンプレートからの相対パスで、そのテンプレートのフォルダーの中にとどまらなければなりません。フォルダーの外に出る `..`、絶対パス、`~`、URL は拒否されます。

## フィールドリファレンス {#field-reference}

英語版のこのセクションはコードから生成されている（`python -m inventag.templating.reference --write`）ため、常にバリデーターが受け付ける内容と一致しています。

### すべてのテンプレートにあるフィールド {#fields-in-every-template}

| フィールド | 型 | 既定値 | 役割 |
|---|---|---|---|
| `format_version` | 整数（最小 1、最大 1） | `1` | テンプレートの形式のバージョン。現在あるのは `1` だけです。 |
| `kind` | `report`、`tag-policy`、`config` のいずれか | 必須 | テンプレートが制御するもの：`report`、`tag-policy`、`config`。 |
| `name` | テンプレート名 | 必須 | 小文字の英字、数字、ハイフン。ファイル名と一致させてください（`my-report.yaml` は `name: my-report` を持ちます）。 |
| `description` | テキスト | 空 | `templates list` が表示する 1 文。 |
| `extends` | テンプレート名または相対パス | 未設定 | 継承元のテンプレート。名前または相対パスで指定します。同じ種類でなければなりません。 |
| `spec` | マッピング | 必須 | この種類の設定（下記を参照）。 |

### レポートテンプレート（`kind: report`） {#report-templates-kind-report}

| フィールド | 型 | 既定値 | 役割 |
|---|---|---|---|
| `spec.title` | テキスト | `AWS Resource Inventory` | レポートのタイトル。Word の表紙と Excel の概要シートに使われます。 |
| `spec.subtitle` | テキスト | 空 | タイトルの下に置くオプションの行。 |
| `spec.company_name` | テキスト | 空 | Word の表紙と Excel の Summary シートに表示する組織名。ファイルのプロパティには保存されません。 |
| `spec.colors` | マッピング | 下記を参照 | ヘッダーの色。6 桁の 16 進数の値（`#` の有無は問いません）。 |
| `spec.logo` | 相対ファイルパス | 未設定 | Word の表紙に表示する画像（PNG、JPEG、GIF、BMP）。パスはテンプレートファイルからの相対パスで、そのフォルダーの中にとどまらなければなりません。 |
| `spec.logo_alt_text` | テキスト | 空 | ロゴの代替テキストで、スクリーンリーダーが読み上げます。既定は `<company_name> logo`、`company_name` がない場合は `Logo` です。 |
| `spec.columns` | マッピングのリスト | 組み込みの `standard-bom` を参照 | リソースの表の列（順序どおり）。 |
| `spec.tag_columns` | `all`、`none`、またはタグキーのリスト | `all` | `columns` の後に追加する、タグキーごとに 1 列の追加の列。タグキーのリスト、その表のリソースで見つかったすべてのタグキーを表す `all`、または `none` のいずれかです。 |
| `spec.tag_policy` | テンプレート名または相対パス | 未設定 | チェックするタグポリシー。名前または相対パスで指定します。コマンドラインでタグポリシーを指定した `--template` が最も優先され、次に設定テンプレートの `tag_policy` が優先されます。 |
| `spec.excel` | マッピング | 下記を参照 | Excel ブックのレイアウト。 |
| `spec.word` | マッピング | 下記を参照 | Word 文書のレイアウト。 |
| `spec.colors.header_fill` | 16 進数の色 | `1F3A5F` | 表のヘッダー行の背景色。 |
| `spec.colors.header_text` | 16 進数の色 | `FFFFFF` | 表のヘッダー行のテキストの色。 |
| `spec.columns[].field` | テキスト | 必須 | 表示するリソースのフィールド。入れ子の値にはドットを使います：`tags.Owner` は `Owner` タグ、`raw_data.InstanceType` は AWS API の応答の値です。 |
| `spec.columns[].header` | テキスト | 未設定 | 列の見出し。既定は、フィールド名を平易な言葉にしたものです（`resource_name` は `Resource name` になります）。 |
| `spec.columns[].width` | 整数（最小 4、最大 120） | 未設定 | Excel の列の幅（文字数）。Word の表では無視されます。既定は、内容に合う幅で、`excel.max_column_width` が上限です。 |
| `spec.excel.summary_sheet` | true または false | `true` | サービスごとのリソースの数を載せた Summary シートを追加します。 |
| `spec.excel.layout` | `per-service`、`single-sheet` のいずれか | `per-service` | `per-service` は各サービスを専用のシートに置きます。`single-sheet` はすべてのリソースを、Service 列のある 1 つのシートに置きます。 |
| `spec.excel.single_sheet_name` | テキスト | `Resources` | `layout` が `single-sheet` の場合のシート名。 |
| `spec.excel.include_all_fields` | true または false | `false` | 一覧にした列の後に、リソースで見つかったそのほかのすべてのフィールドも追加します。監査に便利ですが、シートは横に長くなります。 |
| `spec.excel.freeze_header` | true または false | `true` | スクロールしてもヘッダー行が見えるようにします。 |
| `spec.excel.autofilter` | true または false | `true` | ヘッダー行にフィルターボタンを追加します。 |
| `spec.excel.max_column_width` | 整数（最小 10、最大 120） | `50` | 自動の列の幅の上限（文字数）。 |
| `spec.excel.tag_compliance_sheet` | true または false | `true` | タグポリシーが有効な場合に Tag Compliance シートを追加します。 |
| `spec.word.orientation` | `portrait`、`landscape` のいずれか | `portrait` | ページの向き。 |
| `spec.word.sections` | `cover`、`summary`、`service-summary`、`tag-compliance`、`service-tables`、`about` の値のリスト | `["cover", "summary", "service-summary", "tag-compliance", "service-tables", "about"]` | 含めるセクション（順序どおり）。`cover`、`summary`、`service-summary`、`tag-compliance`、`service-tables`、`about` から選びます。タグポリシーが有効でない場合、`tag-compliance` は省かれます。 |
| `spec.word.columns` | マッピングのリスト | 未設定 | サービスごとの表の列。既定は `columns` の最初の `max_columns` 個のエントリです。タグの列は追加されません。 |
| `spec.word.max_columns` | 整数（最小 1、最大 12） | `6` | `word.columns` が設定されていない場合に使う `columns` の数。Word の表は 6、7 列を超えると読みにくくなります。 |
| `spec.word.max_rows_per_service` | 整数（最小 1、最大 10000） | `50` | サービスの表ごとに表示する行数。省いた行数が注記で示されます。 |
| `spec.word.max_noncompliant_rows` | 整数（最小 1、最大 10000） | `100` | 非準拠のリソースの表に表示する行数。 |
| `spec.word.columns[].field` | テキスト | 必須 | 表示するリソースのフィールド。入れ子の値にはドットを使います：`tags.Owner` は `Owner` タグ、`raw_data.InstanceType` は AWS API の応答の値です。 |
| `spec.word.columns[].header` | テキスト | 未設定 | 列の見出し。既定は、フィールド名を平易な言葉にしたものです（`resource_name` は `Resource name` になります）。 |
| `spec.word.columns[].width` | 整数（最小 4、最大 120） | 未設定 | Excel の列の幅（文字数）。Word の表では無視されます。既定は、内容に合う幅で、`excel.max_column_width` が上限です。 |

### タグポリシーテンプレート（`kind: tag-policy`） {#tag-policy-templates-kind-tag-policy}

| フィールド | 型 | 既定値 | 役割 |
|---|---|---|---|
| `spec.required_tags` | マッピングのリスト | 必須 | 対象となるリソースが持つべきタグ。テンプレートが別のテンプレートを `extends` する場合、エントリは `key` ごとにマージされます。同じキーは置き換えられ、新しいキーは追加され、`remove: true` は 1 つを除外します。 |
| `spec.scope` | マッピング | 下記を参照 | ポリシーを適用するリソース。範囲外のリソースは数えられますが、チェックはされません。 |
| `spec.required_tags[].key` | テキスト | 必須 | タグキー。AWS のタグキーは大文字と小文字を区別するため、`costcenter` は `CostCenter` を満たしません。 |
| `spec.required_tags[].description` | テキスト | 空 | タグが存在する理由。ポリシーファイルを読む人のためのもので、レポートには表示されません。 |
| `spec.required_tags[].allowed_values` | テキストのリスト | 未設定 | 設定した場合、タグの値はこれらのいずれかでなければなりません。 |
| `spec.required_tags[].case_sensitive` | true または false | `false` | `allowed_values` を大文字と小文字を区別して比較します。 |
| `spec.required_tags[].pattern` | 正規表現 | 未設定 | 設定した場合、タグの値全体がこの正規表現（Python の構文）に一致しなければなりません。 |
| `spec.required_tags[].remove` | true または false | `false` | 別のテンプレートを `extends` するテンプレートで、継承した一覧からこのタグを除外します。 |
| `spec.scope.services` | テキストのリスト | `[]` | これらのサービス（レポートに表示される名前。たとえば `EC2`、`S3`）だけをチェックします。空の場合はすべてのサービスです。 |
| `spec.scope.resource_types` | テキストのリスト | `[]` | これらのリソースタイプ（たとえば `Bucket`、`Instance`）だけをチェックします。空の場合はすべてのタイプです。 |
| `spec.scope.exclude_resource_types` | テキストのリスト | `[]` | これらのリソースタイプは決してチェックしません。たとえば、タグを付けられないタイプです。 |
| `spec.scope.filters` | マッピングのリスト | `[]` | これらのエントリが選ぶリソースだけをチェックします。ポリシーの `filters` として（`and`、`or`、`not` を使った `type: value` のエントリで）書きます。除外されたリソースは範囲外です。判断できないリソース（たとえば、タグが読み取られなかった場合のタグのフィルター）は評価されなかったものとして数えられ、チェックはされません。空の場合はフィルターなしです。 |

### 設定テンプレート（`kind: config`） {#config-templates-kind-config}

| フィールド | 型 | 既定値 | 役割 |
|---|---|---|---|
| `spec.accounts` | マッピングのリスト | 未設定 | スキャンするアカウント。省略すると、現在の AWS 認証情報のアカウントをスキャンします。各アカウントには `profile_name` か `role_arn` が必要です。 |
| `spec.regions` | テキストのリスト | 未設定 | スキャンするリージョン（`--account-regions`）。省略すると、有効なすべてのリージョンをスキャンします。 |
| `spec.services` | テキストのリスト | 未設定 | 含めるサービス（`--account-services`）。これらのサービスだけがスキャンされ、報告されます。 |
| `spec.outputs` | `excel`、`word` の値のリスト | `["excel"]` | 作成するファイル（`--create-excel`、`--create-word`）。 |
| `spec.output_directory` | テキスト | `bom_output` | レポートのフォルダー（`--output-directory`）。 |
| `spec.report_template` | テンプレート名または相対パス | `standard-bom` | 使うレポートテンプレート。名前または相対パスで指定します。 |
| `spec.tag_policy` | テンプレート名または相対パス | 未設定 | チェックするタグポリシー。名前または相対パスで指定します。 |
| `spec.fail_on_tag_violations` | true または false | `false` | 対象となるリソースがタグポリシーに違反している場合、レポートを書き出した後に終了コード 3 で終了します。`tag_policy` が必要です。 |
| `spec.max_concurrent_accounts` | 整数（最小 1、最大 64） | `4` | 同時にスキャンするアカウントの数（`--max-concurrent-accounts`）。 |
| `spec.concurrency` | 整数（最小 1、最大 256） | `64` | 実行全体で同時に処理中にできる AWS リクエストの最大数（`--concurrency`）。1 では一度に 1 つのリクエストを送信します。 |
| `spec.account_processing_timeout` | 整数（最小 60） | `1800` | アカウントごとの許容秒数（`--account-processing-timeout`）。 |
| `spec.parallel_processing` | true または false | `true` | アカウントを並列にスキャンします。`false` は `--disable-parallel-processing` と同じです。 |
| `spec.accounts[].account_id` | テキスト | 必須 | 12 桁の AWS アカウント ID。YAML が先頭のゼロを保つように引用符で囲みます。 |
| `spec.accounts[].account_name` | テキスト | 空 | アカウントのわかりやすい名前。アカウントが失敗したときに Run notes に表示され、列で一覧にできる `source_account_name` フィールドになります。既定の列には表示されません。 |
| `spec.accounts[].profile_name` | テキスト | 未設定 | このアカウントに使う AWS CLI のプロファイル。 |
| `spec.accounts[].role_arn` | テキスト | 未設定 | このアカウントで引き受ける IAM ロール（完全な ARN）。 |
| `spec.accounts[].external_id` | テキスト | 未設定 | ロールの信頼ポリシーが必要とする外部 ID。 |
| `spec.accounts[].regions` | テキストのリスト | 未設定 | このアカウントでスキャンするリージョン。`spec.regions` より優先されます。 |
| `spec.accounts[].services` | テキストのリスト | 未設定 | このアカウントでスキャンするサービス。 |

## 列に使えるリソースのフィールド {#resource-fields-you-can-use-as-columns}

列の `field` は、各リソースから値を読み取ります。通常の実行で得られるリソースには、次のフィールドがあります。

| フィールド | 内容 |
|---|---|
| `service` | レポートに表示されるサービス名。たとえば `S3`、`EC2`、`VPC` |
| `resource_type` | たとえば `Bucket`、`Volume`、`Subnet` |
| `resource_name` | リソースに名前がある場合はその名前 |
| `resource_id` | リソースの ID |
| `arn` | わかっている場合は Amazon リソースネーム |
| `region` | リージョンのコード |
| `source_account_id` | リソースが見つかったアカウント |
| `source_account_name` | そのアカウントに付けた `account_name` |
| `tags` | すべてのタグ。`Key=Value, Key=Value` の形式で書かれます |
| `tags.<Key>` | 1 つのタグの値。たとえば `tags.Owner` |
| `tagged` | `Yes` または `No` |
| `discovered_via` | リソースを見つけた API |
| `source` | 行の取得元：`service-api`、`tagging-api`、`billing` |
| `sources` | リソースを報告したすべての取得元を `+` でつないだもの。たとえば `service-api+tagging-api` |
| `detail_level` | サービス自身の API がリソースを記述した場合は `full`、ID（ARN とタグ）しかわからない場合は `identity` |
| `raw_data.<Name>` | AWS API の応答の値。たとえば `raw_data.VolumeType` |

InvenTag は、レポートを書き出す前に、シークレットを含みやすいフィールドの値を `***REDACTED***` に置き換えます。たとえば、Lambda の環境変数の値、EC2 のユーザーデータ、CloudFormation のパラメーター値、Glue の接続のパスワードです。名前はそのまま残るため、変数が存在することはわかります。説明やタグなど、InvenTag の一覧にないフィールドに含まれるシークレットは認識されません。

欠けている値は空のままになります。リソースが持つすべてのフィールドを見るには、`excel.include_all_fields: true` を設定し、追加の列を確認してください。

## 検証のメッセージ {#validation-messages}

`inventag templates validate <file>` と、`--template` を使うすべての実行は、問題を次の形式で表示します。

```text
<file>:<line>: <field>: <what is wrong>
```

たとえば、`header_fill: blue` を持つテンプレートを実行で使った場合：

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

そして、テンプレート名の綴りを誤った場合：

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

テンプレートが別のテンプレートを `extends` する場合、問題はそれを含むファイルについて報告されます。

## 終了コード {#exit-codes}

| コマンド | コード | 意味 |
|---|---|---|
| `templates validate` | 0 | すべてのファイルが有効です |
| `templates validate` | 1 | 少なくとも 1 つのファイルに問題があります |
| `templates init` | 1 | 出力ファイルがすでに存在する（`--force` を使ってください）か、テンプレートが無効です |
| `templates init` | 2 | 出力の名前や拡張子が許可されていません |
| `inventag --template ...` | 1 | テンプレートが無効か、実行が失敗しました |
| `inventag --template ...` | 3 | レポートは書き出されましたが、リソースがタグポリシーに違反しており、`fail_on_tag_violations` が `true` です |
| `inventag --template ...` | 5 | レポートは書き出されましたが、アカウントをスキャンできなかった、または時間切れになり、`--fail-on-account-error` が指定されていました |
| `inventag --template ...` | 6 | リソースが見つからず、`--fail-if-empty` が指定されていました |
