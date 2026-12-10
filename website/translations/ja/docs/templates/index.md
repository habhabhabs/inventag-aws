---
title: テンプレート
description: 一覧表示、コピー、調整、検証ができる小さな YAML テンプレートで、InvenTag のレポートレイアウト、タグポリシー、実行設定を再利用します。
sidebar_position: 1
---

# テンプレート

**対象読者：** InvenTag を何度も実行し、毎回同じレポートレイアウト、同じタグのルール、同じスキャン設定を使いたい人。

**このページを読むと：** 組み込みテンプレートを選んで `--template` で使い、独自のテンプレートを作るべきときを判断できるようになります。

## テンプレートとは {#what-a-template-is}

テンプレートは、実行の一部をどう行うかを InvenTag に伝える短い YAML ファイルです。種類は 3 つあります。

| 種類 | 制御するもの | 組み込みの例 |
|---|---|---|
| `report` | Excel ブックと Word 文書の見た目：タイトル、色、列、どのシートとセクションを入れるか | `standard-bom`、`executive-summary` |
| `tag-policy` | すべてのリソースが持つべきタグと、許可される値 | `finops-cost-allocation`、`security-baseline` |
| `config` | 何をスキャンし何を作成するか：アカウント、リージョン、出力ファイル、使うレポートとタグポリシー | `single-account`、`org-multi-account`、`ci-pipeline` |

InvenTag には 8 つの[組み込みテンプレート](./catalogue.md)があります。どれでもプロジェクトにコピーして[調整](./adapt-a-template.md)できます。

## テンプレートを使う {#use-a-template}

通常の実行に `--template` を追加します。名前かファイルパスを指定できます。

```bash
inventag --template executive-summary --create-word
inventag --template ./my-templates/acme-bom.yaml --create-excel
```

`--template` を繰り返すと、種類ごとに 1 つずつテンプレートを組み合わせられます。

```bash
inventag --template standard-bom --template security-baseline --create-excel
```

設定が重なったときにどれが優先されるかは、いくつかのルールで決まります。

1. **入力したフラグが優先されます。** 設定テンプレートが `outputs: [excel]` と指定していても、`--create-word` を入力すると Word ファイルだけが作成されます。入力した `--create-excel` や `--create-word` は `outputs` を完全に置き換えます。
2. **コマンドラインのテンプレートは、別のテンプレート内の参照より優先されます。** `--template security-baseline` は、`finops-cost-report` が指定するタグポリシーを置き換えます。
3. **レポートテンプレートがない場合、InvenTag は `standard-bom` を使います。**

`--template` を使わない実行では、元のレポートレイアウトが使われます。

アカウントがスキャンされなかった場合や一部しかスキャンされなかった場合、テンプレートで作成したレポートは、`Summary` シートと Word 文書の末尾に、そのアカウントと理由を示す「Run notes」を載せます。`summary_sheet: false` のテンプレートでも、メモがある場合は `Summary` シートが作られます。メモがない場合、ファイルは以前と同じです。

`--template` を使うと、Excel と Word は 1 つずつ書き出されます。ある形式を書き出せなくても、もう一方は止まりません。ログには失敗した形式が示され、書き出されたファイルの「Run notes」にはもう一方の形式が書き出されなかったことが示され、実行は終了コード 1 で終了します。

`--tag-mappings` と `--service-descriptions` は、その元のレイアウトに列を追加します。`--template` を使う場合、レポートには一覧にした列だけが表示されるため、それらの列は `columns` の下に書くまで表示されません。たとえば `- field: service_description` です。InvenTag は、欠けている列を名指しする警告をログに出します。[フィールドの一覧](./reference.md#resource-fields-you-can-use-as-columns)を参照してください。

## タグポリシーがレポートに追加するもの {#what-a-tag-policy-adds-to-your-reports}

タグポリシーが有効な場合、InvenTag は対象となるすべてのリソースをチェックし、次のものを追加します。

- ブックの **Tag Compliance** シート。リソースごとに 1 行で、欠けているものや誤っているものを示します。
- Word 文書の **Tag compliance** セクション。
- スクリプトや CI で使える `tag_compliance_<timestamp>.json` ファイル。
- ターミナルへの 1 行の概要。

`--template finops-cost-report` を使ったオフライン実行の出力例（サンプルデータ）：

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
Tag policy 'finops-cost-allocation': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
```

設定テンプレートで `fail_on_tag_violations: true` を設定すると、ポリシーに違反するものがあったときに InvenTag を終了コード 3 で終了させられます。組み込みの `ci-pipeline` テンプレートはこれを行います。

2 つのオプトインのフラグには、それぞれ専用の終了コードがあります。`--fail-on-account-error` は、アカウントをスキャンできなかった場合や時間切れになった場合に終了コード 5 で終了し、`--fail-if-empty` は、リソースが見つからなかった場合に終了コード 6 で終了します。どちらも終了コード 3 より優先されます。レポートはそれでも書き出されます。

## InvenTag がテンプレートを探す場所 {#where-inventag-looks-for-templates}

名前を指定すると、InvenTag は次のフォルダーを順にチェックし、最初に一致したものを使います。

1. 環境変数 `INVENTAG_TEMPLATE_PATH` の各フォルダー（Linux と macOS では `:`、Windows では `;` でフォルダーを区切ります）。
2. InvenTag を実行するフォルダー（プロジェクト）の `.inventag/templates/`。
3. `~/.config/inventag/templates/`（または `$XDG_CONFIG_HOME/inventag/templates/`）。
4. 組み込みテンプレート。

Windows に対しては未検証です：`INVENTAG_TEMPLATE_PATH` の区切り文字 `;`。

そのため、`.inventag/templates/standard-bom.yaml` というファイルは、そのプロジェクトでは組み込みの `standard-bom` を置き換えます。それでも `extends: standard-bom` で元のテンプレートをもとに作ることはできます。何がどこから見つかったかを確認するには、`inventag templates list` を実行してください。

## 安全を考慮した設計 {#safe-by-design}

テンプレートはただのデータです。

- InvenTag は安全な YAML ローダーでテンプレートを読み込みます。`!!python/object` のような、Python オブジェクトを作る YAML タグは拒否されます。
- テンプレートはコードの実行、式の評価、インターネットからの取得を行えません。
- テンプレート内のファイル参照（`extends`、`tag_policy`、`report_template`、`logo`）は、テンプレートのフォルダーの中にとどまる相対パスでなければなりません。
- 設定テンプレートにアクセスキーを含めることはできません。`profile_name` または `role_arn` を使ってください。
- `=` で始まる AWS の値は、テキストとして Excel に書き込まれるため、タグの値がスプレッドシートの数式になることはありません。

## 次のステップ {#next-steps}

- [組み込みテンプレート](./catalogue.md)：それぞれが作成するもの。
- [テンプレートを調整する](./adapt-a-template.md)：コピー、編集、検証、実行。
- [テンプレートリファレンス](./reference.md)：すべてのフィールド。
- [使用例](../examples/index.md)：テンプレートを使った完全なレシピ。
