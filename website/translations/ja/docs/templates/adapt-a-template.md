---
title: テンプレートを調整する
description: InvenTag のテンプレートをプロジェクトにコピーし、必要な部分だけを変更し、templates validate でチェックして、実行で使います。
sidebar_position: 3
---

# テンプレートを調整する

**対象読者：** 組み込みテンプレートは気に入っているが、独自のタイトル、色、列、タグのルールを使いたい人。

**このページを読むと：** `init`、編集、`validate`、実行の 4 つのステップで独自のテンプレートを作成できるようになります。

以下の出力は、モックした AWS に対するオフライン実行によるものです（サンプルデータ）。プロジェクトのフォルダーは `~/acme-infra/` として示しています。

## 1. テンプレートをプロジェクトにコピーする {#1-copy-the-template-into-your-project}

プロジェクトのフォルダーで次を実行します。

```bash
inventag templates init standard-bom --output .inventag/templates/acme-bom.yaml --extend
```

```text title="Output"
Created .inventag/templates/acme-bom.yaml (kind: report, name: acme-bom).
Next: edit it, then run 'inventag templates validate .inventag/templates/acme-bom.yaml'.
```

選択肢は 2 つあります。

- **`--extend`**（上で使ったもの）は、`standard-bom` からすべてを継承する短いファイルを書き出します。変更したいものだけを追加すればよく、組み込みテンプレートの改善もそのまま受け取れます。
- **`--extend` なし** では、すべてのコメント付きの完全なコピーが得られます。すべての設定を見て、自分で管理したい場合に使います。

テンプレートの名前はファイル名から決まります（`acme-bom.yaml` は `acme-bom` になります）。別の名前にするには `--name` を、既存のファイルを置き換えるには `--force` を使います。

ファイルは `.inventag/templates/` にあるため、このプロジェクトからは名前で参照できるようになりました。

## 2. 編集する {#2-edit-it}

新しいファイルは次のようになっています。

```yaml title=".inventag/templates/acme-bom.yaml"
# Inherits everything from 'standard-bom'. Add only what you want to change.
# See: inventag templates show standard-bom --resolved
format_version: 1
kind: report
name: acme-bom
description: "Adapted from standard-bom"
extends: standard-bom
spec: {}
```

`spec: {}` を変更内容に置き換えます。次の版では、すべてを 1 つのシートに載せ、緑のヘッダーを使い、3 つのタグの列を表示します。

```yaml
format_version: 1
kind: report
name: acme-bom
description: "Acme's inventory layout"
extends: standard-bom
spec:
  title: Acme Cloud Inventory
  company_name: Acme Ltd
  colors:
    header_fill: "0B5D1E"
  tag_columns: [Owner, CostCenter, Environment]
  excel:
    layout: single-sheet
```

継承の仕組み：

- **マッピングはマージされます。** `excel.layout` を設定しても、`standard-bom` のほかの `excel` の設定はすべて保たれます。
- **リストは置き換えられます。** `columns` を設定すると、自分のリストが継承したリストを置き換えます。残したいエントリはコピーしてください。
- **`null` は値を既定値に戻します。** たとえば `tag_policy: null` です。
- **タグポリシーは `required_tags` をキーごとにマージします。** 子のポリシーは、残りを繰り返さずに、1 つのタグを変更したり、タグを追加したり、`remove: true` でタグを除外したりできます。

継承後の最終的な結果を見るには、`inventag templates show acme-bom --resolved` を実行します。

## 3. 検証する {#3-validate-it}

```bash
inventag templates validate acme-bom
```

ファイルパスを指定することもできます。たとえば `inventag templates validate ./acme-bom.yaml` です。ドットかスラッシュを含む参照は、パスとして読み取られます。

誤りがある場合は、ファイル、行、ヒントが示されます。ここでは `layout` という語が `layuot` と誤って入力されています。

```text title="Output"
ERROR ~/acme-infra/.inventag/templates/acme-bom.yaml:13: spec.excel.layuot: unknown field 'layuot'; did you mean 'layout'? Allowed here: autofilter, freeze_header, include_all_fields, layout, max_column_width, single_sheet_name, summary_sheet, tag_compliance_sheet
(exit code 1)
```

修正した後：

```text title="Output"
OK    ~/acme-infra/.inventag/templates/acme-bom.yaml (report 'acme-bom')
```

`validate` は、すべてのファイルが有効な場合は 0、そうでない場合は 1 で終了するため、CI で実行できます。参照しているテンプレート（たとえば `tag_policy`）が存在し、正しい種類であることもチェックします。

テンプレートが一覧に表示されるようになりました。

```bash title="Terminal"
inventag templates list --kind report
```

```text title="Output"
NAME                KIND    SOURCE   DESCRIPTION
acme-bom            report  project  Acme's inventory layout
board-report        report  project  Branded summary for the leadership team
executive-summary   report  builtin  Short Word report with totals and tag compliance; Excel has one filterable sheet.
finops-cost-report  report  builtin  Standard layout with cost-allocation tag columns, checked against finops-cost-allocation.
network-review      report  project  Every field, for a network review
standard-bom        report  builtin  Summary plus one sheet per service, with readable columns and every tag as a column.
team-sheet          report  project  One sheet, our columns

Search order (first match wins):
  1. project  ~/acme-infra/.inventag/templates
  2. user     ~/.config/inventag/templates  (not created)
  3. builtin  ~/inventag-aws/inventag/templating/builtin
```

サンプルのプロジェクトには、このドキュメントで使うほかのテンプレートも入っています。

## 4. 使う {#4-use-it}

```bash
inventag --template acme-bom --create-excel --account-regions us-east-1
```

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
```

**シート：** `Summary`、`Resources`

`Resources` シートの最初の行：

| Account | Region | Service | Type | Name | ID | ARN | Tag: Owner | Tag: CostCenter | Tag: Environment |
|---|---|---|---|---|---|---|---|---|---|
| 123456789012 | us-east-1 | S3 | Bucket | acme-app-logs | acme-app-logs | arn:aws:s3:::acme-app-logs | platform | CC-1001 | prod |
| 123456789012 | us-east-1 | S3 | Bucket | acme-data-lake | acme-data-lake | arn:aws:s3:::acme-data-lake | data | CC-2002 | prod |
| 123456789012 | us-east-1 | S3 | Bucket | acme-reports | acme-reports | arn:aws:s3:::acme-reports | finance | 1234 | Production |
| 123456789012 | us-east-1 | S3 | Bucket | acme-scratch | acme-scratch | arn:aws:s3:::acme-scratch |  |  |  |

テンプレートで設定したとおり、ヘッダー行は緑です。

## チームでテンプレートを共有する {#share-templates-with-your-team}

- **1 つのプロジェクト：** `.inventag/templates/` をプロジェクトのリポジトリにコミットします。
- **自分のマシンのすべてのプロジェクト：** テンプレートを `~/.config/inventag/templates/` に置きます。
- **共有フォルダーや CI のイメージ：** `INVENTAG_TEMPLATE_PATH=/opt/acme/inventag-templates` を設定します。

2 つのフォルダーに同じ名前のテンプレートがある場合は、[探す順序](./index.md#where-inventag-looks-for-templates)で先にあるものが優先されます。`inventag templates list --all` を使うと、隠れたものも表示されます。

## 次のステップ {#next-steps}

- [テンプレートリファレンス](./reference.md)：設定できるすべてのフィールド。
- [経営層向け Word レポートにブランドを入れる](../examples/branded-executive-report.md)：ロゴを追加します。
