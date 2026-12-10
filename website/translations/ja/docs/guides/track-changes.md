---
title: 実行間の変更を追跡する
description: InvenTag が各実行のスナップショットを bom_output/state に保存する仕組み、変更レポートの内容、そしてそれに頼る前に知っておくべきこと。
sidebar_position: 6
slug: /architecture/state-management
---

# 実行間の変更を追跡する

**対象読者：** InvenTag をスケジュールに沿って実行し、何が変わったかを知りたい人。

**このページでわかること：** スナップショットの保存場所、変更レポートの内容、そして自分で実行どうしを比較する方法。

## スナップショット {#snapshots}

実行のたびに、見つけたものが出力フォルダーに保存されます。モックした AWS に対して 2 回実行した後の状態（サンプルデータ）：

```text title="bom_output/ after two runs (reports omitted)"
bom_output/changelog_20261112_090100.md
bom_output/state/metadata.json
bom_output/state/state_20261112_090000.json
bom_output/state/state_20261112_090100.json
```

各スナップショットには、その実行で見つかったすべてのリソースが入っています。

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

スナップショットの `metadata` 部分には、スナップショットのバージョン（`1.1`。バージョン `1.0` のファイルも読み込めます）、`accounts_scanned`、`accounts_failed` が記録されます。Lambda の環境変数、パスワード、トークン、秘密鍵など、シークレットを含みやすいフィールドの値は `***REDACTED***` に置き換えられ、名前はそのまま残ります。CloudFormation のスタックの出力、Glue のトリガーの引数、接続文字列、署名付き URL も含む完全な一覧は、[機能の状況](../getting-started/status.md#what-inventag-finds-and-what-it-does-not)にあります。そのような値の変更は報告されません。以前のバージョンのスナップショットにはこれらの値がまだ含まれている可能性があるため、古い `bom_output/` フォルダーは削除するかアクセスを制限してください。アップグレード後の最初の実行では、マスクされた値が変更ありとして表示されます。

履歴を残したい場合は、CI のキャッシュやバケットなどで、実行の間 `state/` フォルダーを保持してください。スナップショットは `--disable-state-management` でオフにできます。`state/partial/` フォルダーには、[`--resume`](./run-a-scan.md#continue-after-a-failed-run) のために保存されたアカウントの結果が入っています。これは履歴の一部ではありません。

## 変更レポート {#the-change-report}

2 回目の実行からは、InvenTag は新しいスナップショットを 1 つ前のものと比較し、出力フォルダーに `changelog_<timestamp>.md` を書き出します。最初の実行には比較対象がないため、変更レポートは書き出されません。

このサンプルでは、2 回の実行の間にバケットが 1 つ追加されました。変更レポートにはそれが載ります。

<details>
<summary>changelog_20261112_090100.md（最初の 30 行）</summary>

```markdown
# Multi-Account Infrastructure Changes

**Generated:** 2026-11-12T09:00:00+00:00

## State Comparison

- **from_state:** 20261112_090000
- **to_state:** 20261112_090100
- **comparison_timestamp:** 2026-11-12T09:00:00+00:00

## Summary

| Metric | Count |
|--------|-------|
| Total Changes | 2 |
| Critical Changes | 0 |
| High Severity | 0 |
| Security Changes | 0 |
| Compliance Changes | 0 |
| Network Changes | 0 |

**Most Impacted Services:**
- S3: 1 changes
- ATHENA: 1 changes

## S3 Service Changes

Changes detected in S3 service resources

### New Bucket 'acme-new-bucket' was created in S3
```

</details>

レポートには概要の表があり、その後に変更のあったサービスごとのセクションが続きます。各変更には、種類（`added` など）、重大度、リソースとその ARN が付きます。

知っておくべきこと：

- 比較するのは、ある実行とその 1 つ前の実行です。自分で選んだもっと古い実行とは比較しません。
- 比較するのは、各実行で見つかったリソースです。現在の実行が見ていない（スキャンしなかったリージョンやサービスの）リソースや、読み取れなかった（拒否された、スロットリングされた、失敗した一覧取得の）リソースは比較されません。State Comparison セクションはそれらを `resources_not_compared` として数え、削除としては表示しません。現在の実行だけがスキャンしたリージョンやサービスでは、そのリソースが追加として表示されるため、両方の実行で同じリージョン、サービス、フィルターを使ってください。
- スナップショットには、その実行で読み取れなかった一覧取得が記録されます（`metadata.tags.units_not_read`：アカウント、サービス、リージョン、取得元、結果。一覧取得が失敗した場合にのみ存在します）。次の変更レポートは、それらの一覧取得のリソースを追加として表示するのではなく、比較から外します。v1.2.2 以前が書き出したスナップショットにはこの一覧がないため、それとの最初の比較は以前と同じように動作します。
- リソースの詳細を読む呼び出し（たとえば S3 バケットのロケーションや Lambda 関数の設定）が 2 回の実行のどちらかで失敗した場合、そのサービスとリージョンのリソースについては、その呼び出しが追加するフィールドは比較されません。変更レポートは、`Details not read, so the fields they add are not compared:` で始まる 1 行でそれらの単位を示します。State Comparison のデータではこれを `details_not_compared` と呼びます。スナップショットは、詳細の呼び出しが失敗した単位を `metadata.tags.details_not_read` に記録します。このキーは、そのような呼び出しが失敗した場合にのみ存在します。
- スナップショットには、それを書き出した InvenTag のバージョンが記録されます（`metadata.tags.inventag_version`）。アップグレード後の最初の変更レポートでは、新しいバージョンが初めて読むフィールドは変更として数えず、除外したフィールドの数を 1 行で示します。その期間にそのようなフィールドに実際の変更があっても、1 回だけは報告されません。
- 変更レポートは属性の変更を決まった順序で並べるため、同じ変更についての 2 つのレポートは同一になります。
- `--no-generate-changelog` はレポートを止めますが、スナップショットは保持します。`--disable-delta-detection` もレポートを止めます。`--disable-state-management` はスナップショットとレポートの両方を止めます。
- 2 回の実行のどちらかで、アカウントをスキャンできなかった場合や時間切れになった場合、そのリソースは比較から外されます。そうしなければ、すべてが追加または削除として表示されてしまうからです。変更レポートは、State Comparison セクション（`accounts_not_compared`）でそのアカウントと理由を示します。理由は「could not scan it」、またはリソースの一部が読み取られた場合は「read it only in part」です。セッションの期限が途中で切れたアカウントや、何も読み取れなかったアカウントも同じです。以前 Tagging API が返したリソースは、今回の実行で Tagging API がそのリージョンを読み取った場合は引き続き比較されます。Tagging API がリージョンに応答しなかった場合、そこではタグは比較されません。
- InvenTag はリストを順序なしとして比較するため、リスト内の項目の並べ替えは変更になりません。ただし、順序が設定の一部である Lambda レイヤー、Auto Scaling の終了ポリシー、CloudFront のキャッシュ動作は例外です。また、検出の経路、コストの数値、`ItemCount`、`ApproximateNumberOfMessages`、EFS のサイズといった使用量のカウンターなど、実行のたびに変わるフィールドも無視します。
- 実行でスナップショットを保存すると、InvenTag は 30 日より古いスナップショットと、新しい順で 100 件を超えるスナップショットを削除します。制限は `--state-retention-days N` と `--state-max-snapshots N` で変更でき、`0` または `none` で制限をオフにできます。書き出したばかりのスナップショットと、比較対象のスナップショットは削除されないため、`--state-max-snapshots 1` では 2 つのファイルが残ります。InvenTag が削除するのは、自分で書き出した `state_<timestamp>.json` ファイルだけです。新しいランナーでのスケジュール実行のジョブには以前のスナップショットがないため、実行の間 `state/` フォルダーを保持してください。

## 2 つのスナップショットを自分で比較する {#compare-two-snapshots-yourself}

各スナップショットは `resources` リストを持つ JSON なので、任意の 2 つのスナップショットを比較できます。

```bash
python3 - <<'EOF'
import json, sys, glob
old, new = sorted(glob.glob("bom_output/state/state_*.json"))[-2:]
ids = lambda f: {r.get("arn") or r.get("id") for r in json.load(open(f))["resources"]}
a, b = ids(old), ids(new)
print("Added:", sorted(b - a))
print("Removed:", sorted(a - b))
EOF
```

2 回の実行の間にバケットを 1 つ追加した後の出力例（サンプルデータ）：

```text title="Output"
Added: ['arn:aws:s3:::acme-new-bucket']
Removed: []
```

## 次のステップ {#next-steps}

- [機能の状況](../getting-started/status.md)
- [CI/CD で InvenTag を実行する](./run-in-ci.md)
