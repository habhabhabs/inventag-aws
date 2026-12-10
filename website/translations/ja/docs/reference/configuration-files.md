---
title: 設定ファイル
description: InvenTag が読み込むファイル形式（アカウントファイル、タグのマッピング、サービスの説明）と、ローダーが実際に受け付けるフィールド。
sidebar_position: 2
slug: /user-guides/configuration-examples
---

# 設定ファイル

**対象読者：** InvenTag の設定ファイルを手で書いたりチェックしたりする人。

**このページを読むと：** ローダーが受け付けるアカウントファイル、タグのマッピングのファイル、サービスの説明のファイルを書けるようになります。

テンプレート（レポートレイアウト、タグポリシー、実行設定）については、[テンプレートリファレンス](../templates/reference.md)を参照してください。設定テンプレートは、アクセスキーを含められないことと、各アカウントに `profile_name` か `role_arn` が必要なことを除き、アカウントファイルにできることをすべて行えます。検証もより厳密なので、新しくセットアップする場合は設定テンプレートを使ってください。

どのファイルも YAML（`.yaml`、`.yml`）または JSON（`.json`）で書けます。スキャンせずにチェックするには：

```bash
inventag --accounts-file accounts.yaml --tag-mappings tags.yaml \
  --validate-config-only --skip-credential-validation
```

これはファイルを読むだけで、AWS を呼び出しません。

InvenTag はこれらのファイルを UTF-8 として読み込みます。バイトオーダーマークの有無は問いません。空のファイル、2 回書かれたキー、トップレベルがマッピングでないファイルがあると、実行はファイル名を示すメッセージとともに終了コード 1 で止まります。

## アカウントファイル {#accounts-file}

`--accounts-file` で使います。

```yaml
accounts:
  - account_id: "123456789012"         # required, in quotes
    account_name: Production           # optional, shown in reports
    role_arn: arn:aws:iam::123456789012:role/InvenTagReadOnly
    external_id: optional-external-id  # only if the trust policy needs it
    regions: [us-east-1, eu-west-1]    # optional; empty = every enabled region
    services: []                       # optional; empty = all services
  - account_id: "210987654321"
    account_name: Development
    profile_name: dev-readonly         # an AWS CLI profile instead of a role
settings:                              # optional
  max_concurrent_accounts: 4
  account_processing_timeout: 1800     # seconds, at least 60
  output_directory: bom_output
```

アカウントには、認証情報の取得方法を 1 つ指定できます。何も指定しないアカウントでは、現在の認証情報がそのアカウントに属していればそれを使い、そうでなければ InvenTag はそのアカウントでロール `InvenTagCrossAccountRole`（または `--cross-account-role` で指定した名前）を引き受けようとします。

| フィールド | 用途 |
|---|---|
| `profile_name` | AWS CLI のプロファイル。たとえば IAM Identity Center のプロファイルです。 |
| `role_arn` | InvenTag が現在の認証情報から引き受けるロール。 |
| `access_key_id` と `secret_access_key`（およびオプションの `session_token`） | ファイルに書いたキー。避けてください。ファイルを読める人は誰でもキーを手に入れられます。そのようなファイルをほかのユーザーが読める場合、InvenTag は警告します。 |

`settings` の値は、対応するコマンドラインフラグより優先されます。

`settings` ブロックが受け付けるのは、`max_concurrent_accounts`、`account_processing_timeout`、`output_directory` だけです。それ以外のキー（たとえば `concurrency`）は、そのキーを名指しする警告を出して無視されます。ファイルで `--concurrency` を設定するには、[設定テンプレート](../templates/reference.md)のフィールド `spec.concurrency` を使うか、フラグを入力してください。

同じアカウント ID を持つ 2 つ目のエントリと、InvenTag が知らないキー（たとえば `profil_name`）は、それぞれ名指しの警告を出し、`--validate-config-only` でも表示されます。ファイルはそれでも受け付けられます。

すべてのアカウントで同じロール名を使うには、`role_arn` を省き、コマンドに `--cross-account-role InvenTagReadOnly` を追加します。

壊れたアカウントファイルがあると、スキャンの前に実行が止まります。たとえば、引用符で囲んでいないアカウント ID の場合（サンプルデータ）：

```text title="Output"
inventag - WARNING -    - Account 1: no credentials given; InvenTag will assume the --cross-account-role role (default InvenTagCrossAccountRole) in this account, or use the default credentials only if they belong to this account
inventag - ERROR - ❌ Accounts configuration is invalid:
inventag - ERROR -    - Account 1: 'account_id' must be a non-empty string
inventag - ERROR - ❌ Some configuration files have validation errors
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

すぐに使える例は、リポジトリの [`examples/`](https://github.com/habhabhabs/inventag-aws/tree/main/examples) フォルダーにあります。たとえば `accounts_cross_account_roles.json` や `accounts_with_profiles.json` です。

## タグのマッピング {#tag-mappings}

`--tag-mappings` で使います。各エントリは、レポートに名前付きの列を 1 つ追加します。列にはタグの値が表示され、リソースにそのタグがない場合は既定値が表示されます。

```yaml
tag_mappings:
  - tag: CostCenter          # required: the tag key
    name: Cost Center        # required: the column name
    default_value: Unknown   # optional: shown when the tag is missing
    description: Budget that pays for the resource
    required: false
    case_sensitive: false
```

この列は既定のブック（`--template` なし）に表示されます。`--template` を使うと表示されず、警告でそのことが示されます。代わりにレポートテンプレートの `tag_columns` を使ってください。レイアウトファイル（`--excel-template`、`--word-template`）を使う場合は、列の名前を `extra_fields` に追加します。

トップレベルのキー `tag_mappings` に、エントリの **リスト** を指定します。InvenTag は、各タグキーをトップレベルのキーとし、`column_name` の値を持たせる古いレイアウトも受け付けます。

## サービスの説明 {#service-descriptions}

`--service-descriptions` で使います。レポートに `service_description` 列を追加します。ファイルがない場合、InvenTag は組み込みの説明を書き込みます。たとえば `Amazon EC2 Instance (i-0abc1234def567890) in us-east-1` です。

```yaml
service_descriptions:
  DYNAMODB:
    default:
      description: Application data table
  EC2:
    Volume:
      description: Block storage
      template: volume_text       # optional: a text with variables
templates:
  volume_text:
    template: "Disk {resource_id} in {region}"
```

トップレベルのキー `service_descriptions` は必須です。各サービスの下で、リソースタイプ（または `default`）ごとに `description` が必要です。InvenTag は、検証時にも実行の開始時にもこれをチェックしません。キーのないファイルは、ログにエラーを出して無視され、組み込みの説明が使われます。

**自分で書いたエントリは、すべてのサービスで組み込みの説明を置き換えます。** `template` を持つエントリは `templates` の下で定義したそのテンプレートを使い、持たないエントリは `description` を書かれたとおりに使います（例では、DynamoDB のテーブルに `Application data table`）。テンプレートでは `{resource_id}`、`{resource_type}`、`{service}`、`{region}`、`{account_id}` を使えます。ファイルにエントリのないサービスは、組み込みのテキストのままです。

テンプレートを埋められない場合、InvenTag は `Failed to render template vpc_vpc: 'cidr_block'` のような警告をログに出し、組み込みの代替テキストを使います。自分のファイル内のテンプレートの場合は、そのエントリの `description` を使います。

## BOM 処理の設定 {#bom-processing-configuration}

`--bom-config` で使います。キーが BOM 処理の設定のフィールドである、YAML または JSON のマッピングです。たとえば：

```yaml
enable_network_analysis: false
enable_parallel_processing: true
max_worker_threads: 4
```

不明なキーは、そのキーを名指しする警告を出して無視されるため、キーの入力ミスがないかログを確認してください。型が誤った値があると、実行はそのキーを示して終了コード 1 で止まります。たとえば、`enable_network_analysis: true` は `--enable-network-analysis` と同じシートを追加します。このファイルは高度な調整のためのもので、ほとんどの人には必要ありません。

## 次のステップ {#next-steps}

- [テンプレートリファレンス](../templates/reference.md)
- [複数のアカウントをスキャンする](../guides/scan-multiple-accounts.md)
