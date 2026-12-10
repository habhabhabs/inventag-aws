---
title: "例：独自の列"
description: InvenTag の Excel レポートにどの列とタグの列をどの順序で載せるかを選び、フィルターできる 1 つのシートにまとめます。
sidebar_position: 8
---

# 例：独自の列

**目的：** チームが実際に読む列だけを、好きな順序で 1 つのシートに並べます。

**必要なもの：** 読み取り専用の認証情報。

## テンプレート {#template}

```yaml title=".inventag/templates/team-sheet.yaml"
format_version: 1
kind: report
name: team-sheet
description: One sheet, our columns
extends: standard-bom
spec:
  title: Platform team inventory
  columns:
    - { field: source_account_id, header: Account }
    - { field: service, header: Service }
    - { field: resource_type, header: Type }
    - { field: resource_name, header: Name }
    - { field: region, header: Region }
    - { field: raw_data.VolumeType, header: Volume type }
  tag_columns: [Owner, CostCenter, Environment]
  excel:
    layout: single-sheet
    single_sheet_name: Inventory
```

- `columns` は継承した一覧を完全に置き換えるため、必要な列をすべて書いてください。
- `tag_columns` は、`columns` の後に、タグキーごとに 1 列を追加します。見つかったすべてのタグには `all` を、タグの列が不要なら `none` を使います。
- `raw_data.<Name>` は、AWS API の応答から値を直接読み取ります。その値を持たないリソースでは空になります。名前を調べるには、`excel.include_all_fields: true` で 1 回実行してください。
- `source`、`sources`、`detail_level` は、各行の取得元を示します。[フィールドの一覧](../templates/reference.md#resource-fields-you-can-use-as-columns)を参照してください。

## コマンド {#command}

```bash title="Terminal"
inventag templates validate team-sheet
inventag --template team-sheet --create-excel --account-regions us-east-1
```

## 出力 {#output}

```text title="Output"
OK    ~/acme-infra/.inventag/templates/team-sheet.yaml (report 'team-sheet')
```

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
```

**シート：** `Summary`、`Inventory`

`Inventory` シートの最初の行：

| Account | Service | Type | Name | Region | Volume type | Tag: Owner | Tag: CostCenter | Tag: Environment |
|---|---|---|---|---|---|---|---|---|
| 123456789012 | EC2 | Volume |  | us-east-1 | gp2 |  |  |  |
| 123456789012 | EC2 | Volume | acme-build-cache | us-east-1 | gp3 |  |  |  |
| 123456789012 | S3 | Bucket | acme-app-logs | us-east-1 |  | platform | CC-1001 | prod |
| 123456789012 | S3 | Bucket | acme-data-lake | us-east-1 |  | data | CC-2002 | prod |
| 123456789012 | S3 | Bucket | acme-reports | us-east-1 |  | finance | 1234 | Production |
| 123456789012 | S3 | Bucket | acme-scratch | us-east-1 |  |  |  |  |

![team-sheet テンプレートで選んだ列を持つ Inventory シート：Account、Service、Type、Name、Region、Volume type と 3 つのタグの列（サンプルデータ）](../assets/examples/img/team-sheet-inventory.png)

ヘッダー行は固定され、フィルターボタンが付いています。

## タグのマッピングとサービスの説明 {#tag-mappings-and-service-descriptions}

`--tag-mappings` と `--service-descriptions` は、既定のブックに列を追加します。`--template` を使う場合は、その列を書くまで何も追加されません。`columns` の下に `- field: <column name>`（マッピングファイルの名前、または `service_description`）を追加するか、`excel.include_all_fields: true` を設定してください。`tag_columns` が示すのはタグの生の値だけです。InvenTag は、欠けている列を名指しする警告をログに出します。レイアウトファイル（`--excel-template` または `--word-template`）を使う場合は、マッピングした列を `extra_fields` の下に書きます。[設定ファイル](../reference/configuration-files.md#tag-mappings)を参照してください。

## 次のステップ {#next-steps}

- 列に使えるすべてのフィールド：[テンプレートリファレンス](../templates/reference.md#resource-fields-you-can-use-as-columns)。
