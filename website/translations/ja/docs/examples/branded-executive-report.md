---
title: "例：ブランドを入れた経営層向け Word レポート"
description: InvenTag のレポートテンプレートを使い、経営層向けに、自社のロゴ、色、タグコンプライアンスの概要を入れた短い横向きの Word レポートを作成します。
sidebar_position: 7
---

# 例：ブランドを入れた経営層向け Word レポート

**目的：** 経営層向けに、自社のロゴと色を使った短い Word 文書を作成します。リソースごとの表は入れず、合計、サービス、タグコンプライアンスを載せます。

**必要なもの：** 読み取り専用の認証情報と、PNG、JPEG、GIF、BMP のいずれかの形式のロゴ。InvenTag は SVG のロゴを埋め込めません。

## テンプレート {#template}

ロゴはテンプレートと同じフォルダーかそのサブフォルダーに置きます。

```text title="Project layout"
.inventag/templates/
  board-report.yaml
  brand/
    acme-logo.png
```

```yaml title=".inventag/templates/board-report.yaml"
format_version: 1
kind: report
name: board-report
description: Branded summary for the leadership team
extends: executive-summary
spec:
  title: Cloud Estate Summary
  subtitle: Quarterly review
  company_name: Acme Ltd
  logo: brand/acme-logo.png
  logo_alt_text: Acme Ltd logo        # read by screen readers
  colors:
    header_fill: "4B2E83"             # 10.4:1 contrast with white text
  tag_policy: security-baseline
  word:
    orientation: landscape
```

## コマンド {#command}

```bash title="Terminal"
inventag templates validate board-report
inventag --template board-report --create-word --account-regions us-east-1
```

## 出力 {#output}

```text title="Output"
OK    ~/acme-infra/.inventag/templates/board-report.yaml (report 'board-report')
```

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.docx
Tag policy 'security-baseline': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
```

**文書の構成：**

- **Cloud Estate Summary**（タイトル）
- Summary
- Resources by service
- Tag compliance
  - Required tags
  - Non-compliant resources
- About this report

文書内の表の例：

| Tag key | Rule | Missing | Invalid value |
|---|---|---|---|
| Owner | Any value | 17 | 0 |
| Environment | One of: prod, staging, dev, test, sandbox (an... | 17 | 1 |
| DataClassification | One of: public, internal, confidential, restr... | 22 | 0 |

![ブランドを入れた横向きの Word レポートの 1 ページ目：紫の正方形のロゴ、タイトル Cloud Estate Summary、Quarterly review、Prepared for Acme Ltd、概要の一覧（サンプルデータ）](../assets/examples/img/board-report-word-page1.png)

[サンプルの Word レポートをダウンロード](pathname:///inventag-aws/downloads/board-report-sample.docx)（38 KB、サンプルデータ）

ロゴがない場合や、Word が対応していない画像の場合は、スキャンの前に実行が止まります。

```text title="Output"
inventag - ERROR - Template problem:
inventag - ERROR -   ~/acme-infra/.inventag/templates/board-report.yaml:10: spec.logo: logo file not found: ~/acme-infra/.inventag/templates/brand/acme-logo.png
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

## 次のステップ {#next-steps}

- 色は読みやすく保ちます。ヘッダーの色は、ヘッダーのテキストに対するコントラスト比が 4.5:1 以上になるものを選んでください。

  WCAG に対しては未検証です：4.5:1 のコントラストのしきい値。

- 完全なインベントリを Excel ファイルとして追加します：`inventag --template board-report --create-word --create-excel`。
