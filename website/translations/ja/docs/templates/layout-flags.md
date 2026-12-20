---
title: 1 つのレポートのレイアウトファイル
description: YAML または JSON のテンプレートファイルで、Word と Excel の BOM レポートのタイトル、セクション、シート、列、ヘッダーとフッターを変更します。
sidebar_position: 5
---

# 1 つのレポートのレイアウトファイル

このページでは、`--word-template` と `--excel-template` のフラグについて説明します。各フラグは、1 つのレポート形式のための 1 つのレイアウトファイルを受け取ります。`--template` で選ぶ名前付きのテンプレートについては、[テンプレート](./index.md)を参照してください。

レポートテンプレートは YAML または JSON のファイルです。テンプレートは、Word レポートや Excel レポートの構造を制御します。ファイルは `--word-template` または `--excel-template` で CLI に渡します。

テンプレートを指定しない場合、InvenTag は組み込みの既定のテンプレートを使います。その場合、レポートはテンプレートのないバージョンと同じ構造になります。

## テンプレートで変更できるもの {#what-a-template-can-change}

| 項目 | Word レポート | Excel レポート |
|---|---|---|
| タイトルとサブタイトル | 文書のタイトルのセクション | ブックのプロパティと、概要の表の上のオプションの行 |
| 会社名 | `{{ company_name }}` の値 | `{{ company_name }}` の値と、ブックの作成者のプロパティ |
| ロゴ | タイトルの上の PNG または JPEG のファイル | 使用できません |
| セクションまたはシート | どのセクションを入れるか、その順序 | どのシートを入れるか、その順序 |
| 列 | どの列を入れるか、その順序、見出し、幅 | どの列を入れるか、その順序、見出し、幅 |
| サービス | リソースの表にどのサービスを入れるか、その順序 | どのサービスにシートを作るか、その順序 |
| ヘッダーとフッター | ページのヘッダー、ページのフッター、ページ番号 | 各シートの印刷用ヘッダーと印刷用フッター |
| ヘッダー行の色 | 使用できません | ヘッダー行の塗りつぶしの色 |
| 自由記述のテキスト | 変数を使った見出しと段落 | 使用できません |

## テンプレートを作る {#make-a-template}

1. 既定のテンプレートをファイルに出力します。

   ```bash
   inventag --print-default-template word > my_word_template.yaml
   inventag --print-default-template excel > my_excel_template.json
   ```

2. ファイルを編集します。[キーのリファレンス](#key-reference)を参照してください。

3. ファイルを検証します。このコマンドは AWS を呼び出しません。

   ```bash
   inventag --validate-templates \
     --word-template my_word_template.yaml \
     --excel-template my_excel_template.json
   ```

   ファイルが有効であれば、CLI はファイルごとに `OK` の行を 1 行表示し、終了コード `0` で終了します。

4. 実行でファイルを使います。

   ```bash
   inventag --create-word --create-excel \
     --word-template my_word_template.yaml \
     --excel-template my_excel_template.json
   ```

CLI は、どちらの形式でもファイル名の拡張子 `.yaml`、`.yml`、`.json` を受け付けます。既定のテンプレートのファイルはリポジトリにもあります：`templates/default_word_template.yaml` と `templates/default_excel_template.json` です。

## テンプレートのフラグ {#template-flags}

| フラグ | 機能 |
|---|---|
| `--word-template PATH` | Word レポートのテンプレート。このフラグには `--create-word` が必要です。 |
| `--excel-template PATH` | Excel レポートのテンプレート。このフラグには `--create-excel` が必要です。ないと CLI は終了コード `2` で止まります。 |
| `--print-default-template word` または `--print-default-template excel` | 既定のテンプレートを出力し、終了コード `0` で終了します。 |
| `--validate-templates` | `--word-template` と `--excel-template` のファイルを検証して終了します。AWS は呼び出しません。 |

## 最小限の例 {#minimal-examples}

この Word テンプレートは、タイトル、サービスごとに 1 つのリソースの表、そして概要の表を作ります。

```yaml title="my_word_template.yaml"
template_version: "2.0"
format_type: word
document:
  title: "{{ company_name }} Cloud Inventory"
  subtitle: "Accounts: {{ account_ids }}"
branding:
  company_name: Example Corp
header_footer:
  header_text: "{{ company_name }} - Internal"
  footer_text: "Generated {{ generated_date }}"
  include_page_numbers: true
sections:
  - id: title
    content_type: title
  - id: inventory
    content_type: resources
    title: Resources
    service_title: "{{ service }} ({{ service_resource_count }})"
    columns:
      - field: name
        heading: Resource name
        width: 2.5
      - field: region
      - field: tags.Owner
        heading: Owner
  - id: summary
    content_type: service_summary
    title: "Summary of {{ total_resources }} resources"
```

この Excel テンプレートは、すべてのリソースを載せた 1 つのシートと、その後に概要のシートを作ります。

```json title="my_excel_template.json"
{
  "template_version": "2.0",
  "format_type": "excel",
  "document": {"title": "{{ company_name }} inventory"},
  "branding": {"company_name": "Example Corp", "header_color": "1F4E78"},
  "sections": [
    {
      "id": "all_resources",
      "content_type": "resources",
      "group_by_service": false,
      "sheet_name": "All resources",
      "columns": [
        {"field": "service", "heading": "Service", "width": 14},
        {"field": "name", "heading": "Name"},
        {"field": "region", "heading": "Region"},
        {"field": "tags.Owner", "heading": "Owner"}
      ]
    },
    {
      "id": "summary",
      "content_type": "service_summary",
      "sheet_name": "Summary",
      "show_title": true
    }
  ]
}
```

## 変数 {#variables}

テキストの値の中に、変数を `{{ name }}` の形で書きます。InvenTag は、レポートを書き出すときに変数をその値に置き換えます。

| 変数 | 値 |
|---|---|
| `{{ company_name }}` | `branding.company_name` の値。 |
| `{{ document_title }}` | 置き換え後の `document.title` の値。 |
| `{{ document_subtitle }}` | 置き換え後の `document.subtitle` の値。 |
| `{{ generated_at }}` | UTC での作成日時。形式は `YYYY-MM-DD HH:MM:SS`。 |
| `{{ generated_date }}` | UTC での作成日。形式は `YYYY-MM-DD`。 |
| `{{ account_ids }}` | レポート内のアカウント ID を並べ替え、カンマと空白で区切ったもの。 |
| `{{ account_count }}` | レポート内の異なるアカウント ID の数。 |
| `{{ total_resources }}` | レポート内のリソースの数。 |
| `{{ service_count }}` | レポート内の異なるサービスの数。 |
| `{{ region_count }}` | レポート内の異なるリージョンの数。 |

次の変数は、Word の `resources` セクションの `service_title` と `truncation_note` でのみ有効です。

| 変数 | 値 |
|---|---|
| `{{ service }}` | 現在の表のサービス名。 |
| `{{ service_resource_count }}` | 現在のサービスのリソースの数。 |
| `{{ shown_resource_count }}` | 現在の表の行数。 |

`variables` の下に独自の変数を定義できます。

```yaml
variables:
  classification: Internal
header_footer:
  footer_text: "Classification: {{ classification }}"
```

変数のルール：

- 変数名に使えるのは、英字、数字、アンダースコアだけです。
- 独自の変数の名前は小文字の英字で始まり、小文字の英字、数字、アンダースコアだけを使います。
- 組み込みの変数の名前を独自の変数に使うことはできません。
- 変数の値はプレーンテキストです。値に別の変数を含めることはできません。
- `document.title` と `document.subtitle` では、`{{ document_title }}` と `{{ document_subtitle }}` を使えません。
- 変数を使えるキー：`document.title`、`document.subtitle`、`header_footer.header_text`、`header_footer.footer_text`、そしてセクションのキー `title`、`paragraphs`、`service_title`、`truncation_note`。
- 列の見出し、シート名、`branding.company_name` では変数を使えません。
- InvenTag は、式、フィルター、条件、ループ、ファイルのインクルードをサポートしません。たとえば、`{{ company_name | upper }}` はエラーです。
- InvenTag は、リソースのデータの中の変数は置き換えません。`{{ company_name }}` というテキストを含むリソース名は、レポートでもそのままです。

## キーのリファレンス {#key-reference}

`tests/unit/test_template_system.py` のテストが、このリファレンスに `inventag/reporting/report_template.py` のスキーマの各キーが含まれていることを確認しています。

### トップレベルのキー {#top-level-keys}

| キー | 型 | 形式 | 既定値 | 説明 |
|---|---|---|---|---|
| `template_version` | 文字列 | Word と Excel | 必須 | スキーマのバージョン。`"2.0"` でなければなりません。 |
| `format_type` | 文字列 | Word と Excel | 必須 | `word` または `excel`。 |
| `name` | 文字列 | Word と Excel | 空 | テンプレートの名前。レポートには表示されません。 |
| `description` | 文字列 | Word と Excel | 空 | 説明。レポートには表示されません。 |
| `document` | マッピング | Word と Excel | 下記を参照 | タイトルとサブタイトル。 |
| `branding` | マッピング | Word と Excel | 下記を参照 | 会社名、ロゴ、色。 |
| `variables` | マッピング | Word と Excel | 空 | 独自の変数：名前からテキストへの対応。 |
| `extra_fields` | リスト | Word と Excel | 空 | `columns` で使える追加のリソースのフィールド名。たとえば、タグのマッピングによる列です。 |
| `header_footer` | マッピング | Word と Excel | 下記を参照 | ヘッダーとフッターのテキスト。 |
| `sections` | リスト | Word と Excel | 必須 | セクション（Word）またはシート（Excel）。レポートでの順序どおり。 |

### `document` {#document}

| キー | 型 | 形式 | 既定値 | 説明 |
|---|---|---|---|---|
| `title` | 文字列 | Word と Excel | 空 | Word：`title` セクションのテキスト。Excel：ブックのタイトルのプロパティ。 |
| `subtitle` | 文字列 | Word と Excel | 空 | Word：タイトルの下の行。Excel：ブックの件名のプロパティ。 |

### `branding` {#branding}

| キー | 型 | 形式 | 既定値 | 説明 |
|---|---|---|---|---|
| `company_name` | 文字列 | Word と Excel | 空 | `{{ company_name }}` の値。Excel：ブックの作成者のプロパティにもなります。 |
| `logo_path` | 文字列 | Word | なし | タイトルの上に表示する PNG または JPEG のファイル。パスはテンプレートファイルからの相対パスで、そのディレクトリの中にとどまらなければなりません。 |
| `logo_width_inches` | 数値 | Word | `1.5` | ロゴの幅。0.25 から 7。 |
| `header_color` | 文字列 | Excel | `366092` | ヘッダー行の塗りつぶしの色。6 桁の 16 進数。 |

### `header_footer` {#header_footer}

| キー | 型 | 形式 | 既定値 | 説明 |
|---|---|---|---|---|
| `header_text` | 文字列 | Word と Excel | 空 | Word：ページのヘッダー。Excel：各シートの印刷用ヘッダー。最大 255 文字。 |
| `footer_text` | 文字列 | Word と Excel | 空 | Word：ページのフッター。Excel：各シートの印刷用フッター。最大 255 文字。 |
| `include_page_numbers` | 真偽値 | Word | `false` | ページのフッターに `Page <number>` を追加します。 |

Excel の印刷用ヘッダーと印刷用フッターは、ページレイアウト表示と印刷したときにだけ表示されます。

Microsoft Excel に対しては未検証です：印刷用ヘッダーとフッターがページレイアウト表示と印刷したときにだけ表示されること。

### `sections` {#sections}

`sections` の各エントリはマッピングです。`content_type` キーで、セクションが何を表示するかを選びます。

| `content_type` | 形式 | 機能 |
|---|---|---|
| `title` | Word | 文書のタイトル、サブタイトル、ロゴ。 |
| `text` | Word | オプションの見出しと、段落のリスト。 |
| `service_summary` | Word と Excel | サービスごとに 1 行：名前、リソースの数、割合。Word では表、Excel ではシート。 |
| `resources` | Word と Excel | リソースの表。Word：サービスごとに 1 つの表。Excel：サービスごとに 1 つのシート、またはすべてのリソースで 1 つのシート。 |
| `network_analysis` | Excel | ネットワーク分析のシート。InvenTag はネットワーク分析のデータがある場合にのみ書き出します。 |
| `security_analysis` | Excel | セキュリティ分析のシート。InvenTag はセキュリティ分析のデータがある場合にのみ書き出します。 |
| `cost_analysis` | Excel | コスト分析のシート。InvenTag はコスト分析のデータがある場合（--enable-cost-analysis）にのみ書き出します。 |

セクションのキー：

| キー | 型 | 形式 | セクションの種類 | 既定値 | 説明 |
|---|---|---|---|---|---|
| `id` | 文字列 | Word と Excel | すべて | 必須 | セクションの一意の名前：小文字の英字、数字、アンダースコア。 |
| `content_type` | 文字列 | Word と Excel | すべて | 必須 | セクションが表示するもの。 |
| `enabled` | 真偽値 | Word と Excel | すべて | `true` | セクションを省くには `false` に設定します。 |
| `title` | 文字列 | Word | `text`、`service_summary`、`resources` | 空 | セクションの見出しのテキスト。 |
| `level` | 整数 | Word | `text`、`service_summary`、`resources` | `1` | 見出しのレベル。1 から 3。サービスの見出しは次のレベルを使います。 |
| `page_break_before` | 真偽値 | Word | すべて | `false` | セクションを新しいページから始めます。 |
| `paragraphs` | リスト | Word | `text` | 空のリスト | `text` セクションの段落。 |
| `columns` | `auto` またはリスト | Word と Excel | `service_summary`、`resources` | `auto` | `auto`、または列のリスト。[列](#columns)を参照してください。 |
| `table_style` | 文字列 | Word | `service_summary`、`resources` | `service_summary` では `Light Grid Accent 1`、`resources` では `Light List Accent 1` | Word の表のスタイル。 |
| `services` | リスト | Word と Excel | `resources` | すべてのサービス | これらのサービスだけを、この順序で表示します。比較では、大文字と小文字、空白、プレフィックス `Amazon` と `AWS` を無視します。 |
| `service_title` | 文字列 | Word | `resources` | `{{ service }} Resources ({{ service_resource_count }})` | 各サービスの表の見出し。 |
| `max_rows` | 整数 | Word | `resources` | `50` | 各サービスの表の最大行数。1 から 100000。 |
| `max_columns` | 整数 | Word | `resources` | `6` | `columns` が `auto` の場合の最大列数。1 から 100。 |
| `truncation_note` | 文字列 | Word | `resources` | `Note: Showing first {{ shown_resource_count }} of {{ service_resource_count }} {{ service }} resources.` | すべてのリソースを表示しない表の下の段落。InvenTag は、一覧にないリソースの数と、Excel レポートにはそのすべてが載っていることを示す 2 つ目の段落を追加します。 |
| `page_break_after_service` | 真偽値 | Word | `resources` | `true` | 各サービスの表の後で新しいページを始めます。 |
| `sheet_name` | 文字列 | Excel | `service_summary`、`resources` | `service_summary` では `Summary` | シート名。1 から 31 文字。`group_by_service: false` の `resources` セクションでは必須です。 |
| `group_by_service` | 真偽値 | Excel | `resources` | `true` | `true`：サービスごとに 1 つのシート。`false`：すべてのリソースで 1 つのシート。 |
| `show_title` | 真偽値 | Excel | `service_summary` | `false` | 表の上に文書のタイトルとサブタイトルを書きます。 |

注意：

- Word 文書は、リストの順序でセクションを表示します。
- ブックは、リストの順序でシートを表示します。
- `group_by_service: true` では、各シートにそのサービスの名前が付きます。Excel が名前を受け付けない場合、InvenTag は名前を変更します：Excel で使えない文字は `-` になり、31 文字を超える名前は切り詰められ、`History` は `History (2)` になります。変更した各シートはログに示されます。
- Word の `resources` セクションは、`services` を指定しない限り、サービスを名前順に並べます。
- `table_style` に有効な値は、既定の Word 文書の表のスタイルです。たとえば `Table Grid`、`Light List Accent 1`、`Light Grid Accent 1`、`Medium Shading 1 Accent 1` です。

### 列 {#columns}

`columns` キーは `auto` かリストです。リストの各エントリは、フィールド名か、次のキーを持つマッピングです。

| キー | 型 | 形式 | 既定値 | 説明 |
|---|---|---|---|---|
| `field` | 文字列 | Word と Excel | 必須 | 表示するフィールド。 |
| `heading` | 文字列 | Word と Excel | 下記を参照 | 列の見出し。 |
| `width` | 数値 | Word と Excel | 自動 | 列の幅。Word：インチで 0.2 から 10。Excel：文字数で 1 から 255。 |

既定の見出し：

- Word：フィールド名の区切りを空白にし、各語の先頭を大文字にしたもの。たとえば、`source_account_id` は `Source Account Id` になります。
- Excel：フィールド名。

`auto` の機能：

- Word の `resources` セクション：サービスごとに最大 `max_columns` 個のフィールド。サービスにそれらがあれば、最初のフィールドは `name`、`id`、`type`、`region`、`compliance_status`、`tags` です。
- Excel の `resources` セクション：シート上のリソースのすべてのフィールド。
- `service_summary` セクション：`service`、`resource_count`、`percentage`。

`service_summary` セクションのフィールド：`service`、`resource_count`、`percentage`。

`resources` セクションのフィールド：

| グループ | フィールド |
|---|---|
| 識別情報 | `service`、`type`、`id`、`name`、`arn` |
| アカウントと場所 | `account_id`、`source_account_id`、`source_account_name`、`account_name`、`region`、`availability_zone` |
| リソースの詳細 | `status`、`state`、`creation_date`、`created_time`、`launch_time`、`size`、`instance_type`、`storage_type`、`engine`、`engine_version`、`allocated_storage`、`storage_encrypted`、`multi_az`、`publicly_accessible`、`vpc_id`、`vpc_name`、`subnet_id`、`subnet_name`、`security_groups`、`security_group_ids` |
| ネットワーク | `vpc_cidr_block`、`vpc_total_ips`、`vpc_utilization_percentage`、`subnet_cidr_block`、`subnet_total_ips`、`subnet_utilization_percentage`、`subnet_is_public`、`subnet_availability_zone` |
| セキュリティ | `security_risk_level`、`security_group_count`、`max_security_risk`、`inbound_rules_count`、`outbound_rules_count`、`associated_resources_count`、`has_permissive_rules`、`permissive_rules` |
| コスト | `estimated_monthly_cost`、`cost_breakdown`、`pricing_model`、`confidence_level`、`cost_optimization_opportunities`、`monthly_spend`、`service_monthly_spend`、`billing_validated` |
| 検出とコンプライアンス | `compliance_status`、`compliance_score`、`discovery_timestamp`、`consolidation_timestamp`、`total_accounts_in_consolidation`、`discovered_at`、`discovered_via`、`priority`、`tagged`、`tags`、`service_description`、`resource_id`、`resource_name`、`resource_type` |
| 1 つのタグ | `tags.<key>`。たとえば `tags.Owner` |
| API の 1 つの生の属性 | `raw_data.<key>`。たとえば `raw_data.InstanceType` |
| 独自のフィールド | `extra_fields` の各名前。取得元のフィールド `source`、`sources`、`detail_level` は上の一覧にはありません。列として使うには `extra_fields` の下に追加してください。 |

リソースにフィールドがない場合、セルは空になります。`tags` フィールドは、リソースのすべてのタグを 1 つのセルに表示します。

## 検証のエラー {#validation-errors}

CLI は、最初の AWS 呼び出しの前に各テンプレートを検証します。テンプレートが有効でない場合、CLI は問題ごとに 1 行を標準エラーに出力し、終了コード `1` で止まります。各行の形式は次のとおりです。

```text
inventag: error: <file>: <key path>: <reason>
```

例：

```text
inventag: error: my_word_template.yaml: colour: unknown key. Allowed keys: template_version, format_type, name, description, document, branding, variables, extra_fields, header_footer, sections
inventag: error: my_word_template.yaml: sections[1].columns[2].field: unknown column 'owner_name'. Use a known field (for example service, type, id, name, region, account_id, tags), a tags.<key> field, or add the name to extra_fields
```

| 問題 | 理由の冒頭 |
|---|---|
| スキーマにないキー | `unknown key. Allowed keys: ...` |
| もう一方のレポート形式のキー | `this key is not valid in a Word template` または `this key is not valid in an Excel template` |
| 型が誤った値 | `must be a string, but the value is integer` |
| 必須のキーがない | `missing key` |
| 存在しないセクションの種類 | `unknown section type 'cover_page' for a Word template. Allowed values: ...` |
| 存在しない列 | `unknown column 'owner_name'` |
| 存在しない変数 | `unknown variable 'owner'. Allowed variables: ...` |
| 式、フィルター、入れ子の中かっこ | `malformed placeholder` |
| 同じ `id` を持つ 2 つのセクション | `duplicate id 'summary'` |
| 誤った形式のテンプレート | `the file is a template for Excel reports, but this flag needs a template for Word reports` |
| `template_version: "1.0"` の古いテンプレート | `unsupported version '1.0'` |
| テンプレートのディレクトリの外に出るロゴのパス | `the path must stay in the directory of the template file` |
| YAML でも JSON でもないファイル | `YAML syntax error at line ...` または `JSON syntax error at line ...` |
| 1 つのマッピングで 2 回書かれたキー | `duplicate key 'name'` |
| 異なる拡張子のファイル | `unsupported file type` |
| 大きすぎるファイル | `The maximum is 262144 bytes` |

テンプレートのフラグの終了コード：

| 終了コード | 条件 |
|---|---|
| `0` | `--validate-templates` が問題を見つけなかった、または `--print-default-template` がテンプレートを出力した。 |
| `1` | テンプレートファイルが有効でない。 |
| `2` | 使い方の誤り。たとえば、`--create-word` なしの `--word-template` や、テンプレートのフラグなしの `--validate-templates`。 |

## 制限 {#limits}

| 項目 | 制限 |
|---|---|
| テンプレートファイルのサイズ | 262144 バイト（256 KiB） |
| テキストの値 | 2000 文字 |
| ヘッダーとフッターのテキスト | 255 文字 |
| セクション | 50 |
| 1 つのセクションの列 | 100 |
| 1 つの `text` セクションの段落 | 100 |
| 独自の変数 | 50 |
| `extra_fields` のエントリ | 200 |
| ロゴのファイルサイズ | 5242880 バイト（5 MiB） |
| ロゴのファイルの種類 | `.png`、`.jpg`、`.jpeg` |
| Excel のシート名 | 31 文字。`[ ] : * ? / \` は使えません |

そのほかの制限：

- テンプレートでは、Word レポートのフォント、見出しの色、ページのサイズは変更できません。
- テンプレートでは、ネットワーク分析のシートとセキュリティ分析のシートの列は変更できません。
- テンプレートでは、Excel レポートに目次、グラフ、ロゴを追加できません。
- Word の表のスタイルは、既定の Word 文書のスタイルでなければなりません。
- `scripts/legacy/` のレガシースクリプトには、テンプレートのフラグはありません。
- 古い設定の例にある設定キー `templates`、`document_templates`、`default_template` には効果がありません。テンプレートを選べるのは `--word-template` と `--excel-template` だけです。これらのキーのいずれかを含むレイアウトファイルは、「unknown key」のエラーで拒否されます。
- `template_version: "1.0"` のテンプレートファイルは有効ではありません。v1.0.0 より前のアルファ版にはそのようなファイルが付属していましたが、CLI はそれを読み込んでいませんでした。

## テンプレートファイルの安全性 {#safety-of-template-files}

- InvenTag は YAML を `yaml.safe_load` で読み込みます。YAML ファイルがコードを実行することはできません。
- InvenTag は式を評価しません。置き換えるのは、[変数](#variables)の表にある名前だけです。
- InvenTag は、AWS からのリソースのデータの中の変数は置き換えません。
- テンプレートは別のファイルをインクルードできません。ファイルへの参照は `branding.logo_path` だけで、そのファイルはテンプレートのディレクトリになければなりません。
- InvenTag は、レポートを書き出す前に、Lambda の環境変数、EC2 のユーザーデータ、CloudFormation のパラメーター値など、シークレットを含みやすいフィールドの値を `***REDACTED***` に置き換えます。自由記述のフィールドに含まれるシークレットは認識されません。
- Excel のビルダーは各値をテキストとして保存します。`=` で始まる値が数式として実行されることはありません。
