---
title: CI/CD で InvenTag を実行する
description: 短期の OIDC 認証情報を使い、GitHub Actions または GitLab CI/CD でスケジュールに沿って InvenTag を実行し、レポートをアーティファクトとして保持し、タグポリシー違反があればジョブを失敗させます。
sidebar_position: 7
---

# CI/CD で InvenTag を実行する

**対象読者：** スケジュールに沿ってインベントリを作りたい人、またはリソースが正しくタグ付けされていないときに失敗するパイプラインが欲しい人。

**このページを読むと：** 短期の認証情報で InvenTag を実行してレポートを保持する、GitHub Actions のワークフローまたは GitLab CI/CD のパイプラインをセットアップできるようになります。

## 構成要素 {#the-pieces}

1. **キーを保存しない認証情報。** OpenID Connect（OIDC）を使います。CI システムがジョブの身元を証明し、AWS が一時的なロールのセッションを与えます。リポジトリのシークレットにアクセスキーを置く必要はありません。
2. リージョン、出力、タグポリシーを指定した **設定テンプレート**。組み込みの `ci-pipeline` テンプレートが出発点として適しています。
3. `bom_output/` を保持するための **アーティファクト**。

## 1. GitHub に読み取り専用ロールを引き受けさせる {#1-let-github-assume-a-read-only-role}

AWS で、GitHub を OIDC の ID プロバイダー（`token.actions.githubusercontent.com`）として追加し、[読み取り専用アクセスを設定する](./read-only-access.md)の読み取り専用ポリシーを持つロールを作成します。信頼ポリシーは、自分のリポジトリとブランチに限定してください。AWS のガイド [Use IAM roles to connect GitHub Actions to actions in AWS](https://aws.amazon.com/blogs/security/use-iam-roles-to-connect-github-actions-to-actions-in-aws/) に手順があります。

## 2. 設定テンプレートをリポジトリに追加する {#2-add-a-config-template-to-your-repository}

```bash
inventag templates init ci-pipeline --output .inventag/templates/nightly.yaml
```

リージョンとタグポリシーを設定し、ファイルをコミットします。

## 3. ワークフローを追加する {#3-add-the-workflow}

```yaml
# .github/workflows/inventory.yml
name: AWS inventory
on:
  schedule:
    - cron: "17 2 * * 1-5"   # 02:17 UTC on weekdays
  workflow_dispatch:

permissions:
  contents: read
  id-token: write            # needed for OIDC

jobs:
  inventory:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.12"
      - run: pip install "inventag-aws==%INVENTAG_VERSION%"   # pin a release
      - uses: aws-actions/configure-aws-credentials@e1253824e5c10ff9df46874f81ed3ec929e19cfd # v6.3.0
        with:
          role-to-assume: arn:aws:iam::123456789012:role/InvenTagGitHubReadOnly
          aws-region: us-east-1
      - name: Run InvenTag
        run: inventag -vv --template nightly --fail-on-account-error --fail-if-empty
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()          # keep the reports even when the tag check fails
        with:
          name: inventory
          path: bom_output/
          retention-days: 30
```

GitHub Actions ランナーに対しては未検証です：このワークフローは GitHub で実行されたことがありません。YAML と `inventag` のコマンドラインは、ドキュメントのビルド時にチェックされます。

各アクションは、完全なコミットの SHA で固定し、バージョンをコメントに書いてください。そうすれば、タグが悪意のあるコードに付け替えられても守られます。上の 4 つの SHA は、コメントに書いたタグのコミットです。バージョンを更新するときは SHA も更新してください。

GitHub に対しては未検証です：コミットの SHA で固定すると、タグが付け替えられたときに守られること。

InvenTag はリポジトリのフォルダーから実行されるため、`.inventag/templates/nightly.yaml` は名前で見つかります。

終了コードの 2 つのフラグがない場合、アカウントをスキャンできなかったときや何も見つからなかったときでも、ジョブは成功します。`--fail-on-account-error` は前者の場合に終了コード 5 で、`--fail-if-empty` は後者の場合に終了コード 6 でジョブを失敗させます。レポートはそれでも書き出されるため、アーティファクトのステップで保持できます。

## GitLab CI/CD {#gitlab-cicd}

このセクションは、上の GitHub Actions の手順の GitLab 版です。ステップ 2 の設定テンプレートは同じです。例は GitLab.com 向けに書いています。[セルフマネージドのインスタンス](#on-a-self-managed-instance)では、いくつかの変更が必要です。

### GitLab に読み取り専用ロールを引き受けさせる {#let-gitlab-assume-a-read-only-role}

GitLab と AWS に対しては未検証です：GitLab が ID トークンを発行し、`aud` と `sub` に関する信頼ポリシーの条件のもとで、AWS がそのロールに対してトークンを受け入れること。

**ステップ 1：IAM で GitLab を OIDC の ID プロバイダーとして追加する。** IAM コンソールで **Identity providers > Add provider** を開き、OpenID Connect を選びます（[AWS: create an OIDC identity provider](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)）。

| フィールド | 値 |
|---|---|
| Provider URL | GitLab.com では `https://gitlab.com`。セルフマネージドのインスタンスでは、自分のインスタンスのアドレス（たとえば `https://gitlab.example.com`）。AWS は `https://` で始まる URL を必要とします。GitLab は、このアドレスが公開されてアクセスできる必要があるとしています（[GitLab: OpenID Connect in AWS](https://docs.gitlab.com/ci/cloud_services/aws/)）。 |
| Audience | `sts.amazonaws.com`。パイプラインの `id_tokens` の下の `aud` と同じテキストでなければなりません。 |
| Thumbprint | 入力は不要です。IAM が取得し、AWS はまずプロバイダーの証明書を、自身の信頼するルート CA の一覧に照らしてチェックします（[AWS: `create-open-id-connect-provider`](https://docs.aws.amazon.com/cli/latest/reference/iam/create-open-id-connect-provider.html)）。 |

プロバイダーは、URL と AWS アカウントごとに 1 つ追加できます。同じ URL で 2 回目の「追加」を行うと失敗します。アカウントがすでに `gitlab.com` を信頼している場合は、既存のプロバイダーにオーディエンスを追加してください。

**ステップ 2：信頼ポリシーを持つロールを作成する。** このプロバイダー用のロールを作成します。下の信頼ポリシーは、GitLab.com の 1 つのプロジェクトの 1 つのブランチがロールを引き受けることを許可します。これは、`main` で実行されるスケジュール実行の例の場合です。

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/gitlab.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "gitlab.com:aud": "sts.amazonaws.com",
          "gitlab.com:sub": "project_path:mygroup/myproject:ref_type:branch:ref:main",
          "gitlab.com:project_id": "67890"
        }
      }
    }
  ]
}
```

次の値を置き換えます。

| 値 | 置き換える値 |
|---|---|
| `123456789012` | ID プロバイダーとロールを持つ AWS アカウント ID。プロバイダーとロールは同じアカウントになければなりません。 |
| `gitlab.com`（4 か所） | GitLab.com ではそのままにします。セルフマネージドのインスタンスでは、`https://` を除いたインスタンスのホスト名を使います。 |
| `sts.amazonaws.com` | ステップ 1 と `id_tokens` の下で別のオーディエンスを選んだ場合を除き、そのままにします。 |
| `mygroup/myproject` | プロジェクトの完全なパス：グループ、サブグループ、プロジェクト。 |
| `main` | スケジュールが実行されるブランチ。 |
| `67890` | プロジェクト ID。この行は GitLab.com でのみ機能します。セルフマネージドや Dedicated のインスタンスでは、AWS がサポートするのは `sub` と `aud` のクレームだけなので、そこではこの行を削除してください。 |

`sub` クレームの形式は、既定では `project_path:{group}/{project}:ref_type:{type}:ref:{branch_name}` です。プロジェクトは projects API でこの形式を変更でき、その場合は上の値と一致しなくなります（[GitLab: ID token authentication](https://docs.gitlab.com/ci/secrets/id_token_authentication/)）。削除されたプロジェクトのパスは、ほかの人が再び作成できるため、`project_id` のような安定した ID に対する条件が推奨されます（[AWS: IAM condition keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html)）。

条件でワイルドカードを使うには `StringLike` が必要です。`StringEquals` では、AWS は呼び出しを拒否します。

**バリエーション：任意の保護されたブランチ（GitLab.com）。** `Condition` ブロックを置き換えます。

```json
{
  "StringEquals": {
    "gitlab.com:aud": "sts.amazonaws.com",
    "gitlab.com:project_id": "67890",
    "gitlab.com:ref_protected": "true"
  },
  "StringLike": {
    "gitlab.com:sub": "project_path:mygroup/myproject:ref_type:branch:ref:*"
  }
}
```

AWS に対しては未検証です：`ref_protected` について AWS が比較する正確なテキストが `"true"` であること。`ref_protected` と `pipeline_source` は GitLab.com でのみ使える条件キーです。

**バリエーション：保護されたタグ（GitLab.com）。** 同じブロックで、`sub` の行を `ref_type:tag:ref:*`（または `ref_type:tag:ref:v*`）にします。

**バリエーション：マージリクエストのパイプライン。** マージリクエストのパイプラインのトークンはソースブランチを示すため、ロールはプロジェクトのすべてのブランチを受け入れる必要があります。

```json
{
  "StringEquals": {
    "gitlab.com:aud": "sts.amazonaws.com",
    "gitlab.com:project_id": "67890"
  },
  "StringLike": {
    "gitlab.com:sub": "project_path:mygroup/myproject:ref_type:branch:ref:*"
  }
}
```

GitLab に対しては未検証です：マージリクエストのパイプラインでの正確な `sub` のテキスト。

このバリエーションでは、プロジェクトにブランチをプッシュしてマージリクエストを作成できる人は誰でも、このロールでジョブを実行でき、自分のブランチでジョブのスクリプトを変更することもできます。ロールは読み取り専用なので、その人は InvenTag が読み取れるものを読み取れます。このバリエーションには別のロールを使ってください。スケジュール実行のジョブのロールを再利用せず、`s3:PutObject` も与えないでください。[タグポリシーの例](../examples/tag-policy-in-ci.md#gitlab-cicd)を参照してください。

**ステップ 3：読み取り専用ポリシーをアタッチする。** [読み取り専用アクセスを設定する](./read-only-access.md)のポリシーをアタッチします：方法 2 の `config/defaults/iam-policy-read-only.json`、または方法 1（`ReadOnlyAccess` と 3 つのアクション）です。

- アップロードの例では、ステートメント `OptionalS3ReportUpload` を残し、`YOUR-REPORTS-BUCKET-NAME` を自分のバケット名に置き換えます。そのリソースは `bom-reports/*` で終わるため、キーのプレフィックスは `bom-reports/`（既定）にするか、リソースを変更してください。`aws:kms` を使う場合は、そのキーに対する `kms:GenerateDataKey` も許可します（[IAM 権限](../reference/iam-permissions.md)）。[スケジュールに沿ってレポートを S3 にアップロードする](../examples/scheduled-s3-upload.md)を参照してください。ほかの例では、このステートメントを削除してください。
- 複数のアカウントの例では、ロールには各アカウントの `InvenTagReadOnly` ロールに対する `sts:AssumeRole` も必要で、それらの各ロールはこのロールを信頼します。リポジトリのポリシーファイルには `sts:AssumeRole` のステートメントがありません。[読み取り専用アクセスを設定する](./read-only-access.md)と[複数のアカウントをスキャンする](./scan-multiple-accounts.md)を参照してください。

InvenTag は読み取り専用のままです。ロールもパイプラインも、アカウントを何かに準拠させるものではありません。

#### セルフマネージドのインスタンスでは {#on-a-self-managed-instance}

セルフマネージドの GitLab インスタンスに対しては未検証です：この段落。プロバイダーの URL と条件キーには、インスタンスのホスト名を使います。そこでは AWS がサポートするのは `sub` と `aud` のクレームだけなので、`project_id` の行は削除します。そこには AWS の `ref_protected` キーがないため、各ブランチを名前で固定してください。AWS がインターネットからインスタンスにアクセスできる必要があります。GitLab は、公開されていないインスタンスのための回避策を説明しており、それを高度なものとしています（[GitLab: configure a non-public GitLab instance](https://docs.gitlab.com/ci/cloud_services/aws/)）。ランナーはコンテナイメージを実行できる必要があります。

### CI/CD 変数を追加する {#add-the-cicd-variable}

GitLab のプロジェクトで **Settings > CI/CD > Variables > Add variable** を開きます（Maintainer ロール）。キーには `AWS_ROLE_ARN` を使い、値にはロールの ARN を指定します。たとえば `arn:aws:iam::123456789012:role/InvenTagGitLabReadOnly` です。GitLab は変数を環境変数としてジョブに渡します（[GitLab: CI/CD variables](https://docs.gitlab.com/ci/variables/)）。

- スケジュール実行の例では、**Protect variable** にチェックを入れ、ブランチを保護します。そうすると、変数は保護されたブランチやタグのパイプラインにだけ届きます。
- マージリクエストの例では、変数を保護しないでください。保護された変数は、ソースブランチとターゲットブランチがどちらも保護されていない限り、マージリクエストのパイプラインには渡されません（[GitLab: merge request pipelines](https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/)）。2 つのロールを使う場合は、その例の 2 つのジョブで 2 つ目の変数名を使ってください。
- GitLab 18.3 以降、GitLab は新しい変数を既定で **Masked** にします。マスクする値は、スペースを含まない 8 文字以上の 1 行でなければなりません。ロールの ARN はシークレットではありません。GitLab が値のマスクを拒否する場合は **Visible** を選んでください。GitLab に対しては未検証です：GitLab がロールの ARN をマスクする値として受け付けること。
- アップロードの例には、さらに 2 つの変数 `INVENTAG_REPORTS_BUCKET` と `INVENTAG_KMS_KEY_ID` が必要です。どちらもシークレットではありません。

### パイプラインを追加する {#add-the-pipeline}

このジョブは毎晩 InvenTag を実行し、レポートをジョブのアーティファクトとして保持します。ステップ 2 の `.inventag/templates/nightly.yaml` が必要です。このファイルを `.gitlab-ci.yml` としてリポジトリのルートに追加してください。ファイルにすでに `stages` がある場合は、その一覧にステージ名を追加してください。

GitLab ランナーおよび実際の AWS アカウントに対しては未検証です：このパイプラインは GitLab で実行されたことがありません。YAML と `inventag` のコマンドラインは、ドキュメントのビルド時にチェックされます。ジョブは、gitlab-ci-local 4.77.1 を使い（rsync は代替品）、ダミーのトークンで、モックした AWS に対してローカルで実行しました。

```yaml
# .gitlab-ci.yml
stages:
  - inventory

inventory:
  stage: inventory
  image: python:3.12
  rules:
    - if: $CI_PIPELINE_SOURCE == "schedule"   # the pipeline schedule
    - if: $CI_PIPELINE_SOURCE == "web"        # "New pipeline" in the GitLab UI
  timeout: 2 hours                            # the ID token expires with the job
  id_tokens:
    GITLAB_OIDC_TOKEN:
      aud: sts.amazonaws.com
  variables:
    AWS_DEFAULT_REGION: us-east-1
    PIP_CACHE_DIR: "$CI_PROJECT_DIR/.cache/pip"
  cache:
    key: pip
    paths:
      - .cache/pip
  script:
    - pip install "inventag-aws==%INVENTAG_VERSION%"   # pin a release
    - export AWS_WEB_IDENTITY_TOKEN_FILE="$(mktemp)"
    - printf '%s' "$GITLAB_OIDC_TOKEN" > "$AWS_WEB_IDENTITY_TOKEN_FILE"
    - inventag -vv --template nightly --fail-on-account-error --fail-if-empty
  artifacts:
    when: always                              # keep the reports even when the tag check fails
    paths:
      - bom_output/
    expire_in: 30 days
```

各部分の役割：

| 部分 | 役割 |
|---|---|
| `stages:` と `stage:` | ステージを宣言し、ジョブをそこに置きます。`stage` のないジョブは `test` に入ります（[GitLab: `stages`](https://docs.gitlab.com/ci/yaml/#stages)）。 |
| `image: python:3.12` | ジョブは `<image-name>:<tag>` の形式で指定したこのコンテナイメージの中で実行されます。InvenTag には Python 3.11 以降が必要で、GitHub の例は 3.12 を使います（[GitLab: `image`](https://docs.gitlab.com/ci/yaml/#image)）。 |
| `schedule` と `web` を含む `rules:` | ジョブが追加されるのは、スケジュール実行のパイプラインと、GitLab の UI の **New pipeline** で開始したパイプラインだけです。それ以外のすべてのパイプライン（プッシュ、マージリクエスト）では、どのルールにも一致せず、ジョブは追加されません（[GitLab: job rules](https://docs.gitlab.com/ci/jobs/job_rules/)）。 |
| `timeout: 2 hours` | その時間が経つとジョブを止めます（[GitLab: `timeout`](https://docs.gitlab.com/ci/yaml/#timeout)）。ID トークンの有効期間も決めます。GitLab は、ジョブのタイムアウトが設定されていればトークンの有効期限をそれに合わせ、設定されていなければ 5 分にします（[GitLab: ID token authentication](https://docs.gitlab.com/ci/secrets/id_token_authentication/)）。InvenTag は 1 回の実行の中でトークンを複数回交換するため（モックした AWS に対してローカルで確認）、`timeout` は必ず設定してください。GitLab.com の GitLab ホステッドランナーは、すべてのジョブを 3 時間で止めます（[GitLab: hosted runners](https://docs.gitlab.com/ci/runners/hosted_runners/)）。 |
| `id_tokens:` | GitLab がこのジョブのために、`aud` にオーディエンスを持つ OIDC の ID トークン（JSON ウェブトークン）を作ります。スクリプトはそれを `$GITLAB_OIDC_TOKEN` として読みます。Free、Premium、Ultimate の各ティアで、GitLab.com、Self-Managed、Dedicated で使えます（[GitLab: `id_tokens`](https://docs.gitlab.com/ci/yaml/#id_tokens)）。 |
| `AWS_DEFAULT_REGION` | AWS SDK がサインインの呼び出しに使うリージョン。この変数を設定してください。Python 用の AWS SDK である botocore は `AWS_REGION` を読まないため、`AWS_REGION` だけでは足りません（ローカルで確認）。 |
| `pip install "inventag-aws==..."` | バージョンを固定した InvenTag のリリースをインストールします。 |
| `AWS_WEB_IDENTITY_TOKEN_FILE` を含む 2 行 | トークンをプロジェクトのフォルダーの外にある新しい非公開のファイルに書き込み、その場所を AWS SDK に伝えます。`AWS_ROLE_ARN`（CI/CD 変数）があれば、SDK は自分でトークンを一時的な認証情報と交換します（[AWS: assume role credentials](https://docs.aws.amazon.com/sdkref/latest/guide/feature-assume-role-credentials.html)）。AWS CLI もアクセスキーも不要です。アーティファクトもキャッシュもプロジェクトのフォルダー内のパスしか扱わないため、プロジェクトのフォルダーの外のファイルがアーティファクトやキャッシュのエントリになることはありません（[GitLab: `artifacts:paths`](https://docs.gitlab.com/ci/yaml/#artifactspaths)、[GitLab: caching](https://docs.gitlab.com/ci/caching/)）。モックした AWS に対してローカルで確認：ファイルのモードは 600 で、SDK はトークンでサインインします。 |
| `PIP_CACHE_DIR` と `cache:` | ジョブの間で pip のダウンロードのキャッシュを保持します。GitLab はプロジェクトのフォルダー内のパスしかキャッシュしないため、キャッシュはその中になければなりません（[GitLab: caching examples](https://docs.gitlab.com/ci/caching/examples/)）。任意：これらの行がなくてもジョブは動作します。 |
| `inventag --template nightly --fail-on-account-error --fail-if-empty` | GitHub のワークフローと同じコマンドです。タグポリシーが違反を見つけ、テンプレートが `fail_on_tag_violations: true` を指定している場合は終了コード 3、アカウントをスキャンできなかった場合は 5、リソースが見つからなかった場合は 6 です。0 以外の終了コードはジョブを失敗させます（[GitLab: `script`](https://docs.gitlab.com/ci/yaml/script/)）。ローカル（rsync は代替品）では、ジョブは終了コード 3 で終わり、4 つのレポートファイルが収集されました。 |
| `artifacts:` | `bom_output/` をジョブのアーティファクトとしてアップロードします。`when: always` があると、GitLab はジョブが失敗したときにもアップロードし、なければジョブが成功したときだけアップロードします。`always` はタイムアウトしたジョブには適用されません。`expire_in` は GitLab が保持する期間を指定します。GitLab は、`expire_in` にかかわらず、ref の最新のパイプラインのアーティファクトを保持します（プロジェクトの既定の設定）（[GitLab: `artifacts:when`](https://docs.gitlab.com/ci/yaml/#artifactswhen)、[GitLab: `artifacts:expire_in`](https://docs.gitlab.com/ci/yaml/#artifactsexpire_in)、[GitLab: job artifacts](https://docs.gitlab.com/ci/jobs/job_artifacts/)）。`expire_in: 30 days` は GitHub のワークフローの `retention-days: 30` に対応します。InvenTag は、終了コード 3、4、5 で終了する前にレポートを書き出します。 |
| ロールの ARN | YAML にはありません。前のステップの CI/CD 変数 `AWS_ROLE_ARN` です。 |

この例のさらに 2 つの部分は検証されていません。

- GitLab に対しては未検証です：`image`、`timeout`、`expire_in`、`cache`（gitlab-ci-local はこれらを無視します）。
- GitLab のパイプラインのスケジュールに対しては未検証です：ローカルでの実行では、パイプラインのソースを手動で設定しました。

### スケジュールを設定する {#schedule-it}

スケジュールはファイルの中にはありません。GitLab で作成します：**Build > Pipeline schedules > New schedule** を開き、cron のパターン（たとえば `17 2 * * 1-5`）とターゲットブランチを入力して保存します。Developer 以上のロールが必要です。パイプラインはスケジュールの所有者の権限で実行されます（[GitLab: pipeline schedules](https://docs.gitlab.com/ci/pipelines/schedules/)）。ジョブを手動で実行するには、GitLab の UI で **New pipeline** を選ぶか、スケジュールの **Run** を選びます。

GitLab に対しては未検証です：パイプラインのスケジュールが cron のパターンに使うタイムゾーン。

### GitHub Actions との違い {#what-differs-from-github-actions}

GitHub の列は、上の GitHub のワークフローが示す内容だけを説明しています。

| 項目 | GitHub Actions | GitLab CI/CD |
|---|---|---|
| ファイル | `.github/workflows/inventory.yml` | リポジトリのルートの `.gitlab-ci.yml` |
| スケジュール | ファイル内の `on: schedule: - cron:` | ファイルにはありません。GitLab の UI のパイプラインのスケジュール（**Build > Pipeline schedules**）と、スケジュール実行のパイプラインにジョブを入れる `rules` の行 |
| 手動実行 | `workflow_dispatch` | UI の **New pipeline**（`$CI_PIPELINE_SOURCE == "web"`）、またはスケジュールの **Run** |
| OIDC トークンの要求 | `permissions: id-token: write` | ジョブの `id_tokens:`。オーディエンスは `aud` に指定 |
| AWS の認証情報の取得 | アクション `aws-actions/configure-aws-credentials` | アクションは不要です。2 行のスクリプトがトークンをファイルに書き込み、InvenTag 内の AWS SDK がそれを交換します（`AWS_ROLE_ARN`、`AWS_WEB_IDENTITY_TOKEN_FILE`） |
| ロールの ARN | YAML 内（`role-to-assume`） | CI/CD 変数 `AWS_ROLE_ARN`。YAML にはありません |
| リージョン | `aws-region: us-east-1` | `AWS_DEFAULT_REGION: us-east-1`。`AWS_REGION` だけでは足りません |
| AWS の ID プロバイダー | `token.actions.githubusercontent.com` | `gitlab.com`、または自分のインスタンスのホスト |
| 信頼ポリシーが固定するもの | リポジトリとブランチ | `sub` クレーム：プロジェクトのパス、ref の種類、ref の名前。GitLab.com ではプロジェクト ID も |
| トークンの有効期間 | このページでは示していません | ジョブの `timeout`。ジョブが設定していなければ 5 分。`timeout` は必ず設定してください |
| Python | `python-version: "3.12"` を指定した `actions/setup-python` | `image: python:3.12` |
| 固定 | 各アクションを完全なコミットの SHA で | イメージをマイナーバージョンのタグで。イメージのダイジェスト（`<image-name>@<digest>`）がより厳密な形式ですが、例では使っていません（[GitLab: `image`](https://docs.gitlab.com/ci/yaml/#image)） |
| レポートの保持 | `if: always()` と `retention-days: 30` を指定した `actions/upload-artifact` | `when: always` と `expire_in: 30 days` を指定した `artifacts:`。ジョブがタイムアウトした場合はアップロードされません。アーティファクトには `bom_output/state/` も含まれます |
| 終了コードの許容 | このページでは示していません | ジョブの `allow_failure: exit_codes:`（[GitLab: `allow_failure:exit_codes`](https://docs.gitlab.com/ci/yaml/#allow_failureexit_codes)） |
| 最長のジョブ | このページでは示していません | GitLab.com の GitLab ホステッドランナーで 3 時間（[GitLab: hosted runners](https://docs.gitlab.com/ci/runners/hosted_runners/)） |
| マージリクエストやプルリクエストでの実行 | このページでは示していません | トークンはソースブランチを示し、保護された変数は GitLab の条件のもとでのみ渡されます。[タグポリシーの例](../examples/tag-policy-in-ci.md#gitlab-cicd)を参照してください |
| ジョブの概要 | `$GITHUB_STEP_SUMMARY`（[タグポリシーの例](../examples/tag-policy-in-ci.md)） | これらの例では使っていません |

## 違反があったときに起きること {#what-happens-on-a-violation}

`fail_on_tag_violations: true` の場合、InvenTag はまずすべてのレポートを書き出し、その後終了コード 3 で終了します。ジョブは失敗しますが、アーティファクトには Excel ファイルと、すべての非準拠のリソースを載せた `tag_compliance_<timestamp>.json` が残ります。

オフライン実行での `inventag --template ci-pipeline` の出力例（サンプルデータ）：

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

## 終了コード {#exit-codes}

| 終了コード | 意味 |
|---|---|
| 0 | レポートを書き出し、タグ違反なし（または失敗したポリシーなし）。終了コード 5 と 6 のフラグを指定しない限り、アカウントが失敗した場合や何も見つからなかった場合も 0 です |
| 1 | エラー：無効なテンプレートや設定ファイル、認証情報、すべてのアカウントの失敗、書き出せなかったレポート形式、S3 へのアップロードの失敗 |
| 2 | 無効または矛盾するオプション。たとえば `--accounts-file` と `--accounts-prompt` の併用や、`--compliance-standard`（未実装）。何もスキャンされません |
| 3 | レポートを書き出し、タグポリシー違反あり（`fail_on_tag_violations: true`） |
| 4 | レポートを書き出し、インターネットに開いたセキュリティグループのルールが `--risk-threshold` 以上 |
| 5 | レポートを書き出したが、アカウントをスキャンできなかった、または時間切れになった（`--fail-on-account-error`） |
| 6 | 報告するリソースがない（`--fail-if-empty`） |

複数が当てはまる場合は、5、6、3、4 の順に優先されます。アカウントが欠けていると、タグやリスクの結果の裏付けとなるデータが不完全になるためです。終了コード 3、4、5 ではレポートが書き出されます。終了コード 6 の場合、`--template` を使う実行はリソースを 1 件も載せないレポートを書き出し、使わない実行はファイルを書き出しません。

## 安全に保つ {#keep-it-safe}

- CI/CD での実行では `-vv` を使ってください。デバッグ出力には、アカウント ID、ARN、IP アドレス、タグの値、AWS SDK のリクエストとレスポンスの本文全体が含まれます。シークレットはマスクされます。既知のギャップは[機能の状況](../getting-started/status.md#security-notes)に一覧があります。公開リポジトリではジョブのログも公開されるため、そこでは `-v` を使ってください。それ以外の場所では、ジョブのログを読める人を制限し、デバッグログをアーティファクトとしてアップロードしないでください。
- アーティファクトの代わりに（またはそれに加えて）S3 にレポートを保持するには、`--s3-bucket` を追加し、そのバケットへの `s3:PutObject` を付与します。[スケジュールに沿ってレポートを S3 にアップロードする](../examples/scheduled-s3-upload.md)を参照してください。
- ロールは読み取り専用にし、それを必要とするリポジトリとブランチに範囲を限定してください。
- GitLab CI/CD では、パイプラインを実行するブランチを保護し、ロールの信頼ポリシーをそのブランチに限定し、ロールの ARN は CI/CD 変数に置いてください。[GitLab CI/CD](#gitlab-cicd) を参照してください。
- InvenTag は最新のバージョンではなく、特定のリリース（`inventag-aws==%INVENTAG_VERSION%`）に固定してください。アップグレードすると決めたときに番号を上げます。

## 次のステップ {#next-steps}

- [例：CI でタグポリシーを適用する](../examples/tag-policy-in-ci.md)
- [実行間の変更を追跡する](./track-changes.md)
