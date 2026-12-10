---
title: "例：CI でタグポリシーを適用する"
description: AWS リソースがタグポリシーに違反したときに CI ジョブを終了コード 3 で失敗させ、InvenTag のレポートはビルドのアーティファクトとして保持します。
sidebar_position: 4
---

# 例：CI でタグポリシーを適用する

**目的：** リソースに必須タグが欠けているか値が誤っているときに失敗し、証跡を保持するパイプラインのステップを作成します。

**必要なもの：** 読み取り専用の AWS 認証情報を持つ CI ランナー。できれば OIDC（OpenID Connect）経由にしてください。[CI/CD で InvenTag を実行する](../guides/run-in-ci.md)を参照してください。

## テンプレート {#template}

組み込みの `ci-pipeline` 設定テンプレートは、Excel と JSON ファイルを書き出し、`finops-cost-allocation` をチェックして、違反があると失敗します。

```yaml title="ci-pipeline (built-in)"
format_version: 1
kind: config
name: ci-pipeline
description: Excel report plus tag-compliance JSON; exits with code 3 on tag policy violations.
spec:
  regions: [us-east-1]
  outputs: [excel]
  output_directory: bom_output
  report_template: standard-bom
  tag_policy: finops-cost-allocation
  fail_on_tag_violations: true
  parallel_processing: false
```

## コマンド {#command}

```bash title="Terminal"
inventag --template ci-pipeline
```

## 出力 {#output}

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/tag_compliance_20261112_090000.json
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
Tag policy 'finops-cost-allocation': 1 of 23 resources compliant (4.3%), 22 non-compliant, 14 out of scope.
Tag policy violations found and fail_on_tag_violations is true (exit code 3).
```

```bash title="Terminal"
echo $?
```

```text title="Output"
3
```

テンプレートが `outputs: [excel]` を指定しているため、書き出されるのは Excel ファイルと JSON ファイルだけです。

```text title="bom_output/"
multi_account_bom_20261112_090000.xlsx
state
tag_compliance_20261112_090000.json
```

GitHub Actions のジョブの概要に、非準拠のリソースを最初の 10 件まで一覧表示するには：

```bash title="Workflow step"
python3 -c "
import json, glob
r = json.load(open(sorted(glob.glob('bom_output/tag_compliance_*.json'))[-1]))
print(f\"{r['summary']['non_compliant']} non-compliant resources\")
for x in r['non_compliant_resources'][:10]:
    print('-', x['service'], x['resource_id'], 'missing:', ', '.join(x['missing']))
" >> "$GITHUB_STEP_SUMMARY"
```

```text title="Job summary"
22 non-compliant resources
- ATHENA primary missing: CostCenter, Owner, Project, Environment
- DYNAMODB acme-orders missing: CostCenter, Project
- EC2 i-855a01aabe3d29d3a missing: CostCenter, Project
- EC2 snap-3585ce88e25ef1196 missing: CostCenter, Owner, Project, Environment
- EC2 vol-680d0e08d01dd52e7 missing: CostCenter, Owner, Project, Environment
- EC2 vol-57d5df4cfc9884b48 missing: CostCenter, Owner, Project, Environment
- EVENTS default missing: CostCenter, Owner, Project, Environment
- IAM acme-orders-api-role missing: CostCenter, Owner, Project, Environment
- LAMBDA acme-orders-api missing: CostCenter, Project
- S3 acme-data-lake missing: Project
```

GitHub Actions ランナーに対しては未検証です：ジョブの概要にこの出力が表示されること。

`acme-reports` にはすべてのタグが付いていますが、2 つの値が誤っています。どれが誤っているかは、JSON ファイルの `invalid` の一覧とブックの Problems 列でわかります。

## GitLab CI/CD {#gitlab-cicd}

同じチェックを、マージリクエストのパイプラインで GitLab CI/CD のジョブとして実行できます。**チェックは現在の AWS を読み取ります。マージリクエストの変更内容は読み取りません。**

まずロールと CI/CD 変数を設定してください：[CI/CD で InvenTag を実行する](../guides/run-in-ci.md#gitlab-cicd)を参照してください。下の 3 つ目の点で説明するとおり、マージリクエストのジョブには 2 つ目のロールが必要です。

GitLab ランナーおよび実際の AWS アカウントに対しては未検証です：このパイプラインは GitLab で実行されたことがありません。YAML と `inventag` のコマンドラインは、ドキュメントのビルド時にチェックされます。ジョブは、gitlab-ci-local 4.77.1 を使い（rsync は代替品）、ダミーのトークンで、モックした AWS に対してローカルで実行しました。

```yaml
# .gitlab-ci.yml
stages:
  - check

tag-policy:
  stage: check
  image: python:3.12
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
  timeout: 1 hour                             # the ID token expires with the job
  id_tokens:
    GITLAB_OIDC_TOKEN:
      aud: sts.amazonaws.com
  variables:
    AWS_DEFAULT_REGION: us-east-1
  script:
    - pip install "inventag-aws==%INVENTAG_VERSION%"   # pin a release
    - export AWS_WEB_IDENTITY_TOKEN_FILE="$(mktemp)"
    - printf '%s' "$GITLAB_OIDC_TOKEN" > "$AWS_WEB_IDENTITY_TOKEN_FILE"
    # Exit code 3 (tag policy violations) fails this job.
    # Exit code 5 (an account could not be scanned) and 6 (no resources found) fail it too.
    - inventag -vv --template ci-pipeline --fail-on-account-error --fail-if-empty
  artifacts:
    when: always                              # keep the reports when the job fails
    paths:
      - bom_output/
    expire_in: 1 week

security-groups:
  stage: check
  image: python:3.12
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
  timeout: 1 hour
  allow_failure:
    exit_codes: 4                             # warn only; delete these two lines to block on exit code 4
  id_tokens:
    GITLAB_OIDC_TOKEN:
      aud: sts.amazonaws.com
  variables:
    AWS_DEFAULT_REGION: us-east-1
  script:
    - pip install "inventag-aws==%INVENTAG_VERSION%"
    - export AWS_WEB_IDENTITY_TOKEN_FILE="$(mktemp)"
    - printf '%s' "$GITLAB_OIDC_TOKEN" > "$AWS_WEB_IDENTITY_TOKEN_FILE"
    - inventag -vv --create-excel --enable-security-analysis --risk-threshold HIGH --fail-on-account-error --fail-if-empty
  artifacts:
    when: always
    paths:
      - bom_output/
    expire_in: 1 week
```

### 終了コードごとの動作 {#what-each-exit-code-does}

このファイルで、InvenTag の各終了コードに対して GitLab が行うこと：

| 終了コード | ジョブ `tag-policy` | ジョブ `security-groups` |
|---|---|---|
| 0 | 成功 | 成功 |
| 3（タグポリシー違反） | GitHub Actions の例と同じく **失敗** します（[GitLab: `script`](https://docs.gitlab.com/ci/yaml/script/)） | 発生しません（このコマンドにはタグポリシーがありません） |
| 4（`HIGH` 以上のセキュリティグループのルール） | 発生しません（`--risk-threshold` がありません） | 「失敗を許容」：ジョブは警告を表示し、パイプラインは続行して成功として数えられます（[GitLab](https://docs.gitlab.com/ci/yaml/#allow_failureexit_codes)） |
| 5（スキャンできなかったアカウントがある：`--fail-on-account-error`）、6（リソースが見つからなかった：`--fail-if-empty`） | 失敗 | 失敗：このコードは `exit_codes` にないため、`allow_failure` は false になります |
| 1、2 | 失敗 | 失敗 |

### 各部分の役割 {#what-each-part-does}

GitLab のすべての例に共通する行（`image`、`timeout`、`id_tokens`、トークンの 2 行、`artifacts`）は、[CI/CD で InvenTag を実行する](../guides/run-in-ci.md#gitlab-cicd)の表で説明しています。この表では、この例に固有の部分を扱います。

| 部分 | 役割 |
|---|---|
| `rules: - if: $CI_PIPELINE_SOURCE == "merge_request_event"` | ジョブはマージリクエストのパイプラインでのみ実行されます（[GitLab](https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/)）。 |
| `inventag --template ci-pipeline --fail-on-account-error --fail-if-empty` | このページのコマンドに、2 つのオプトインのフラグを加えたものです。終了コード 5 と 6 は 3 より優先されるため（順序は 5、6、3、4）、スキャンできなかったアカウントがある実行や、リソースがない実行が「違反なし」と表示されることはありません。到達できたアカウント内でのサービス呼び出しの失敗では 5 にはなりません。ローカルでの実行では、このジョブは終了コード 3 で失敗として終わり、レポートファイルが収集されました。 |
| `allow_failure: exit_codes: 4` | 許容されるのは終了コード 4 だけです。ほかの 0 以外のコードでは、通常どおりジョブが失敗します（[GitLab: `script`](https://docs.gitlab.com/ci/yaml/script/)）。コード 4 でマージリクエストをブロックするには、この 2 行を削除します。`tag-policy` ジョブを警告モードで始めるには、同じように `exit_codes: 3` を付けた `allow_failure:` を与えるか、「次のステップ」にあるとおり `fail_on_tag_violations: false` のままにします（[GitLab](https://docs.gitlab.com/ci/yaml/#allow_failureexit_codes)）。ローカルでの実行では、`security-groups` は警告付きで終了コード 4 で終わりました。 |
| `inventag --create-excel --enable-security-analysis --risk-threshold HIGH ...` | セキュリティグループのルールが `HIGH` 以上のとき、終了コード 4 になります。`--risk-threshold` には `--enable-security-analysis` が必要で、ないと終了コードは 2 になります。`--enable-security-analysis` は `--template` と一緒では何も追加しないため、ここでは `--template` を使っていません（[CLI リファレンス](../reference/cli.md)を参照）。このジョブは有効なすべてのリージョンをスキャンします。 |

検証されていない内容：

- GitLab と AWS に対しては未検証です：GitLab が ID トークンを発行し、`aud` と `sub` に関する信頼ポリシーの条件のもとで、AWS がそのロールに対してトークンを受け入れること。
- GitLab に対しては未検証です：`image`、`timeout`、`expire_in`（gitlab-ci-local はこれらを無視します）。
- GitLab に対しては未検証です：失敗したジョブや失敗が許容されたジョブが、後続のジョブ、パイプラインのステータス、マージリクエストにどう影響するか。

### 知っておくべき 3 つのこと {#three-things-to-know}

1. **チェックは現在の AWS を読み取ります。マージリクエストの変更内容は読み取りません。** コマンドは、テンプレートファイル以外にリポジトリから何も InvenTag に渡しません。各ジョブがアカウントを 1 回スキャンするため、マージリクエストのパイプラインでは 2 回のスキャンが行われます。既定では各実行で Cost Explorer も使い、AWS は Cost Explorer のリクエストごとに課金します。`--no-billing-validation` でこの呼び出しを止められます（[CLI リファレンス](../reference/cli.md)を参照）。
2. **失敗したジョブがマージをブロックするのは、プロジェクトがそれを必須にしている場合だけです。** **Settings > Merge requests > Merge checks > Pipelines must succeed** をオンにしてください。Maintainer または Owner のロールが必要です（[GitLab](https://docs.gitlab.com/user/project/merge_requests/auto_merge/)）。
3. **マージリクエストのパイプラインでは、ID トークンが示すのは `main` ではなくソースブランチです**（[GitLab](https://docs.gitlab.com/ci/secrets/id_token_authentication/)）。信頼ポリシーで `ref:main` だけを許可しているロールは、これらのジョブを拒否します。これらのジョブのために、アップロードのステートメント（`s3:PutObject`）を含まない 2 つ目の読み取り専用ロールを作成してください。この場合の信頼ポリシーは[CI/CD で InvenTag を実行する](../guides/run-in-ci.md#gitlab-cicd)にあります。プロジェクトにブランチをプッシュしてマージリクエストを作成できる人は誰でも、このロールでジョブを実行でき、自分のブランチでジョブのスクリプトを変更することもできます。ロールは読み取り専用なので、その人は InvenTag が読み取れるものを読み取れます。スケジュール実行のジョブのロールを再利用しないでください。
   - 保護された CI/CD 変数がマージリクエストのパイプラインに渡されるのは、ソースブランチとターゲットブランチがどちらも保護されていて、両方が同じプロジェクトにあり、ユーザーがターゲットブランチにマージできる場合だけです。フォークから渡されることはありません（[GitLab](https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/)）。そのため、これらのジョブのために `AWS_ROLE_ARN` を保護しないでください。
   - この例は `AWS_ROLE_ARN` を読み取ります。これは、これらのマージリクエストのジョブだけがあるプロジェクトでは正しい設定です。1 つ目のロールでスケジュール実行のジョブも行うプロジェクトでは、2 つ目のロール用に別の変数名が必要です。その対応付けの方法は、この例では示していません。

## 次のステップ {#next-steps}

- レポートのみのモードで始めます：数値がゼロに近づくまでは `fail_on_tag_violations: false` に設定し、その後オンにします。
- 失敗したアカウントのある実行を、問題なしとして通さないでください：`--fail-on-account-error` は、アカウントをスキャンできなかった場合や時間切れになった場合に終了コード 5 で終了し、`--fail-if-empty` は、リソースが見つからなかった場合に終了コード 6 で終了します。どちらも終了コード 3 より優先されます。
- 独自のルールを使います：[タグをポリシーに照らしてチェックする](../guides/check-tag-compliance.md#write-your-own-policy)。
