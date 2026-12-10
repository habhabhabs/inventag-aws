---
title: "例：スケジュールに沿ってレポートを S3 にアップロードする"
description: スケジュールに沿った実行のたびに、InvenTag の暗号化された Excel レポートを S3 バケットにアップロードし、実行中のすべての AWS 呼び出しの監査記録も残します。
sidebar_position: 9
---

# 例：スケジュールに沿ってレポートを S3 にアップロードする

**目的：** スケジュールに沿った実行のたびに、レポートを暗号化して S3 バケットに置き、実行中のすべての AWS 呼び出しの記録も残します。

**必要なもの：**

- レポート用のバケット。たとえば `acme-inventory-reports`。
- InvenTag を実行する ID に対する、そのバケットへの `s3:PutObject`。`config/defaults/iam-policy-read-only.json` の `OptionalS3ReportUpload` ステートメントがこれを付与し、暗号化されたアップロードだけを許可します。そのリソースは `arn:aws:s3:::YOUR-REPORTS-BUCKET-NAME/bom-reports/*` です。バケット名を置き換えてください。また、対象は `bom-reports/` で始まるキーだけであることに注意してください。これは `--s3-key-prefix` の既定値でもあります。別のプレフィックスを使う場合は、リソースを変更してください。

  実際の AWS に対しては未検証です：このステートメントがサーバー側暗号化を伴うアップロードだけを許可すること。

- スケジューラー：cron、CI のスケジュールなど。

## コマンド {#command}

```bash title="Terminal"
inventag --template standard-bom --create-excel --account-regions us-east-1 \
  --s3-bucket acme-inventory-reports --s3-key-prefix bom-reports/ \
  --audit-output audit.json
```

- `--s3-bucket` は、実行で書き出したすべてのレポートをアップロードします。アップロードにはサーバー側暗号化が使われます（既定は `AES256`。KMS キーを使うには `--s3-encryption aws:kms` と `--s3-kms-key-id` を指定します）。`--s3-kms-key-id` は `--s3-encryption aws:kms` と一緒の場合にのみ機能し、それがないと実行は終了コード 2 で止まります。`aws:kms` でキー ID を指定しない場合、S3 は AWS マネージドキー `aws/s3` を使います。

  AWS に対しては未検証です：`aws:kms` でキー ID を指定しない場合に S3 が AWS マネージドキー `aws/s3` を使うこと。

- 各ファイルは `<prefix><UTC timestamp>/<file name>` に置かれるため、実行どうしで上書きされることはありません。タグコンプライアンスの JSON ファイルがある場合は、それもアップロードされます。
- アップロードが失敗すると、実行は終了コード 1 で終了するため、スケジューラーが気づけます。レポートはディスクに残っています。
- S3 がアップロードに対して `PermanentRedirect` エラーを返した場合（バケットが InvenTag の使ったリージョンとは別のリージョンにある場合）、ログのエラーテキストにヒントが付きます：`AWS_DEFAULT_REGION` をバケットのリージョンに設定して、もう一度実行してください。

  実際の AWS に対しては未検証です：別のリージョンにあるバケットに対して S3 が返す応答。

- `--audit-output` は、実行で呼び出したすべての AWS オペレーションの JSON の一覧を書き出します。S3 を使うかどうかにかかわらず機能します。

## 出力 {#output}

モックした AWS に対するオフライン実行の結果（サンプルデータ）：

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
```

バケットに届いたもの：

```text title="Objects in s3://acme-inventory-reports"
bom-reports/20261112_090000/multi_account_bom_20261112_090000.xlsx
```

監査ファイル（抜粋）：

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

`blocked_calls` は 0 で、InvenTag がブロックした呼び出しはありません。レポートのアップロード（`PutObject`）を除き、実行では読み取りの呼び出しだけが行われました。

## スケジュールを設定する {#schedule-it}

cron で、平日の毎日 02:17 に実行する場合：

```text title="crontab -e"
17 2 * * 1-5  cd /opt/inventag-aws && .venv/bin/python inventag_cli.py --template standard-bom --create-excel --s3-bucket acme-inventory-reports --s3-key-prefix bom-reports/ >> /var/log/inventag.log 2>&1
```

cron に対しては未検証です：スケジュールの行。パス `/opt/inventag-aws` は例です。

GitHub Actions では、[CI/CD で InvenTag を実行する](../guides/run-in-ci.md)の実行ステップに `--s3-bucket` のオプションを追加します。

### GitLab CI/CD {#gitlab-cicd}

GitLab ランナーおよび実際の AWS アカウントに対しては未検証です：このパイプラインは GitLab で実行されたことがありません。YAML と `inventag` のコマンドラインは、ドキュメントのビルド時にチェックされます。ジョブは、gitlab-ci-local 4.77.1 を使い（rsync は代替品）、ダミーのトークンで、モックした AWS に対してローカルで実行しました。

このジョブは、パイプラインのスケジュールで上のコマンドを実行し、レポートをバケットにアップロードして、ジョブのアーティファクトとしてもコピーを保持します。使う前に次を行ってください。

- [CI/CD で InvenTag を実行する](../guides/run-in-ci.md#gitlab-cicd)の説明に沿って、GitLab がサインインするロールと CI/CD 変数 `AWS_ROLE_ARN` を作成します。パイプラインのスケジュールの作成方法も同じセクションで説明しています。
- CI/CD 変数をさらに 2 つ追加します：`INVENTAG_REPORTS_BUCKET`（バケット名）と `INVENTAG_KMS_KEY_ID`（KMS キー ID）。どちらもシークレットではありません。
- `config/defaults/iam-policy-read-only.json` の `OptionalS3ReportUpload` ステートメントを、`YOUR-REPORTS-BUCKET-NAME` を自分のバケット名に置き換えてロールに付与します。そのリソースは `arn:aws:s3:::YOUR-REPORTS-BUCKET-NAME/bom-reports/*` なので、`--s3-key-prefix bom-reports/` をそのまま使うか、リソースを変更してください。`aws:kms` を使う場合、ロールにはそのキーに対する `kms:GenerateDataKey` も必要です（[IAM 権限](../reference/iam-permissions.md)）。

```yaml
# .gitlab-ci.yml
stages:
  - inventory

inventory-to-s3:
  stage: inventory
  image: python:3.12
  rules:
    - if: $CI_PIPELINE_SOURCE == "schedule"
    - if: $CI_PIPELINE_SOURCE == "web"
  timeout: 2 hours                            # the ID token expires with the job
  id_tokens:
    GITLAB_OIDC_TOKEN:
      aud: sts.amazonaws.com
  variables:
    AWS_DEFAULT_REGION: us-east-1
  script:
    - pip install "inventag-aws==%INVENTAG_VERSION%"   # pin a release
    - export AWS_WEB_IDENTITY_TOKEN_FILE="$(mktemp)"
    - printf '%s' "$GITLAB_OIDC_TOKEN" > "$AWS_WEB_IDENTITY_TOKEN_FILE"
    # --s3-kms-key-id works only together with --s3-encryption aws:kms.
    # Without KMS, delete that line: uploads then use AES256.
    - |
      inventag -vv --template standard-bom --create-excel --account-regions us-east-1 \
        --s3-bucket "$INVENTAG_REPORTS_BUCKET" --s3-key-prefix bom-reports/ \
        --s3-encryption aws:kms --s3-kms-key-id "$INVENTAG_KMS_KEY_ID" \
        --audit-output bom_output/audit.json \
        --fail-on-account-error --fail-if-empty
  artifacts:
    when: always                              # a copy in GitLab, also when the upload fails
    paths:
      - bom_output/
    expire_in: 1 week
```

GitLab のすべての例に共通する行は、[CI/CD で InvenTag を実行する](../guides/run-in-ci.md#gitlab-cicd)で説明しています。この表では、この例に固有の部分を扱います。

| 部分 | 役割 |
|---|---|
| `- \|` と、行末の `\` | 5 行にわたって書かれた 1 つのシェルコマンド（[GitLab: script](https://docs.gitlab.com/ci/yaml/script/)）。 |
| `--s3-bucket "$INVENTAG_REPORTS_BUCKET" --s3-key-prefix bom-reports/` | 実行のすべてのレポートを `<prefix><UTC timestamp>/<file name>` にアップロードします。バケット名は CI/CD 変数から取得します。`bom-reports/` は既定値でもありますが、公開しているポリシーが `s3:PutObject` を `YOUR-REPORTS-BUCKET-NAME/bom-reports/*` に対してのみ許可しているため、明示しています。アップロードが失敗すると、実行は終了コード 1 で終了し、ジョブは失敗します（[GitLab: script](https://docs.gitlab.com/ci/yaml/script/)）。 |
| `--s3-encryption aws:kms --s3-kms-key-id "$INVENTAG_KMS_KEY_ID"` | このページの KMS のルールです：`--s3-kms-key-id` は `--s3-encryption aws:kms` と一緒の場合にのみ機能し、それがないと実行は終了コード 2 で止まります。`aws:kms` でキー ID を指定しない場合、S3 は AWS マネージドキー `aws/s3` を使います。KMS を使わない場合はこの行を削除してください。その場合、アップロードには `AES256` が使われます。ロールには、そのキーに対する `kms:GenerateDataKey` が必要です。 |
| `--fail-on-account-error --fail-if-empty` | アカウントをスキャンできなかった場合は終了コード 5、リソースが見つからなかった場合は終了コード 6 です。0 以外の終了コードはジョブを失敗させます（[GitLab: script](https://docs.gitlab.com/ci/yaml/script/)）。 |
| `--audit-output bom_output/audit.json` | 実行の AWS オペレーションの一覧をアーティファクトのフォルダーに書き出します。 |
| `artifacts:` と `expire_in: 1 week` | アップロードが失敗した場合も含め、GitLab に 2 つ目のコピーを残します（[`when`](https://docs.gitlab.com/ci/yaml/#artifactswhen)、[`expire_in`](https://docs.gitlab.com/ci/yaml/#artifactsexpire_in)）。省略できます。 |

ローカルでの実行で確認できなかった部分：

- GitLab と AWS に対しては未検証です：GitLab が ID トークンを発行し、`aud` と `sub` に関する信頼ポリシーの条件のもとで、AWS がそのロールに対してトークンを受け入れること。
- GitLab に対しては未検証です：`image`、`timeout`、`expire_in`（gitlab-ci-local はこれらを無視します）。
- GitLab のパイプラインのスケジュールに対しては未検証です：ローカルでの実行では、パイプラインのソースを手動で設定しました。
- AWS に対しては未検証です：実際のバケットとキーを使ったアップロードのための S3 と KMS の権限。
- AWS に対しては未検証です：`aws:kms` でキー ID を指定しない場合に S3 が AWS マネージドキー `aws/s3` を使うこと。

## 次のステップ {#next-steps}

- 古いレポートを一定期間後に削除したい場合は、バケットに S3 ライフサイクルルールを追加します。InvenTag はバケットのライフサイクルルールを変更しません。
- 履歴を残したい場合は、実行の間で `state/` フォルダーを保持します：[実行間の変更を追跡する](../guides/track-changes.md)。
