---
title: セキュリティ
description: InvenTag の脆弱性の報告方法、使うべき Python のバージョン、依存関係のチェック方法、サプライチェーンのインシデント後にすること。
sidebar_position: 1
---

# セキュリティ

**対象読者：** セキュリティレビューの担当者と、本番アカウントに対して InvenTag を実行する人。

**このページでわかること：** 問題の報告方法、InvenTag の依存関係のチェック方法、そして何か問題が起きたときに被害を抑える方法。

## 脆弱性を報告する {#report-a-vulnerability}

公開の issue には、攻撃手法の詳細を書かないでください。

このリポジトリには、まだ `SECURITY.md` ファイルも GitHub の非公開の脆弱性報告の設定もありません（2026 年 11 月に確認）。それが整うまでは、技術的な詳細を含めずに「Security contact request」というタイトルで [issue](https://github.com/habhabhabs/inventag-aws/issues) を作成し、メンテナーに非公開の連絡手段を尋ねてください。

## InvenTag がアカウントに対して行うこと {#what-inventag-does-with-your-accounts}

- **指定したアップロード 1 つを除き、読み取りだけを行います。** 唯一の例外は、`--s3-bucket` を指定した場合に限り、自身のレポートファイルを自分の S3 バケットにアップロードすることです。読み取り専用ガードが、送信前にすべての AWS 呼び出しをチェックします。読み取り以外のものと、`secretsmanager:GetSecretValue`、`s3:GetObject`、`cloudformation:GetTemplate`、`ec2:GetLaunchTemplateData` のようにシークレットやデータを返す読み取りをブロックします。また、パラメーターがシークレットを求めている場合（`includeValue` を付けた API キー、`userData` に対する `ec2:DescribeInstanceAttribute`、`withSecret` を付けた `datazone:GetConnection`）は、許可されたオペレーションもブロックします。署名付き URL の中でも同様です。さらに、AWS を呼び出さずに署名される署名付き URL とデータベースの認証トークンもチェックします。署名付き URL、ファイルや文書の本文、コマンドの出力、シークレットを含む保存済みの定義を渡す読み取り（たとえば `ssm:GetDocument`、`ssm:GetCommandInvocation`、API Gateway のエクスポート、Data Pipeline の定義、サポートと Connect の添付ファイル）と、ID を作成する `cognito-identity:GetId` もブロックします。`sts:GetWebIdentityToken`、`sts:GetScopedCredentials`、`stepfunctions:GetActivityTask`、Lake Formation の 4 つの `GetTemporary...Credentials` 呼び出し、`payment-cryptography:GetParametersForImport` と `GetParametersForExport` もブロックします。これらは名前が読み取りのような形で始まりますが、トークン、認証情報、鍵素材を発行したり、キューからタスクを取り出したりするものです。拒否リストのすべてのエントリは、AWS SDK のオペレーションの一覧に照らしてチェックされています。ガードは常にオンです。また、トークン、認証情報、署名付き URL、セッションを発行するオペレーションと、`quicksight:GetSessionEmbedUrl`、`gameliftstreams:GetStreamUrl`、`polly:GetVoice`、`opensearchmemory:GetMemory` のように顧客のコンテンツを返すオペレーションも、名前でブロックします。ガードはオペレーションを名前で判断します。新しい AWS SDK で追加されたオペレーションは、名前が読み取りのような形で始まっていれば、InvenTag のリリースがそれを名指しするまで許可されます。
- **サインインは引き続き機能します。** ガードは、AWS SDK が IAM Identity Center（SSO）、ウェブ ID、`aws login` のトークンを認証情報と交換することを許可します。許可するのは、署名なしの次の 4 つの呼び出しだけです：`sso:GetRoleCredentials`、`sso-oidc:CreateToken`、`sts:AssumeRoleWithWebIdentity`、`signin:CreateOAuth2Token`。署名付きのクライアントが同じ呼び出しを行うとブロックされます。

  AWS IAM Identity Center に対しては未検証です：実際の SDK が送信するサインインの呼び出し。
- **許可された応答に含まれるシークレットの値をマスクします。** Lambda の環境変数、EC2 のユーザーデータ、CloudFormation のパラメーター値など、シークレットを含みやすいフィールドの値は、レポート、スナップショット、ログの中で `***REDACTED***` になります。これには、VPN トンネルの事前共有キー（`PreSharedKey`）、IVS の `passphrase` の値、CodePipeline の Webhook のシークレットトークン（`SecretToken`）、そしてタスク、コールバック、デバイス、ウェブ ID のトークンなど、文書化されたそのほかのトークンが含まれます。名前はそのまま残ります。[機能の状況](../getting-started/status.md#what-inventag-finds-and-what-it-does-not)を参照してください。
- **利用データを送信しません。** InvenTag にテレメトリはありません。コマンドラインツールが通信するのは AWS と、Google のオプションを使った場合の Google だけです。Python ライブラリのオプションの CI ヘルパーは、Slack、Microsoft Teams、Prometheus Pushgateway に送信できますが、送信先は自分で設定したアドレスだけです。
- **ファイルは非公開です。** レポート、スナップショット、ログは、自分のユーザーだけが読める状態で作成されます。

  Windows に対しては未検証です：ファイルを自分のユーザーだけが読めること。
- **ログはシークレットを隠します。** セッショントークン、キー、リクエストの署名、上のマスクされる値は、`--debug` や `-vv` を指定しても隠されます。既知の例外が 2 つあります：`--debug` または `-vv` を使うと、マスクされるフィールド名の下でマッピングとして、または XML の一覧（`<member>` 項目）として AWS が返したシークレットが、ログファイルに現れることがあります。[機能の状況](../getting-started/status.md#security-notes)を参照してください。

実行で何が行われたかは `--audit-output audit.json` で、ガードが何を許可するかは `--validate-operations` で確認できます。

```text title="Output"
ALLOWED  ec2:DescribeInstances (read-only prefix)
ALLOWED  s3:GetBucketTagging (read-only prefix)
BLOCKED  s3:PutObject (operation is not on the read-only allowlist)
BLOCKED  secretsmanager:GetSecretValue (operation returns secrets, signed URLs or customer data)
```

```bash title="Terminal"
echo $?
```

```text title="Output"
1
```

## サポートされている Python のバージョンを使う {#use-a-supported-python-version}

Python 3.11 以降を使ってください。Python 3.10 以前は、もうセキュリティ修正を受けられません。3.10 は 2026 年 10 月にサポートが終了しました（[Python のリリース状況](https://devguide.python.org/versions/)）。

## 依存関係のチェック方法 {#how-dependencies-are-checked}

| 対象 | 現在の `main` ブランチでの方法 |
|---|---|
| Python の依存関係 | `requirements.txt` に、厳密な固定ではなく最低バージョン（`>=`）で載せています。セキュリティ上の下限にはそれぞれ、回避するアドバイザリを明記しています。新しくインストールすると、条件に合う最新のリリースが入ります。 |
| 開発ツール | `requirements-dev.txt` に、テストと lint のツールは厳密な固定（`==`）で、その依存関係は最低バージョンで載せています。 |
| ウェブサイト | `website/package-lock.json` で固定しています。 |
| CI での依存関係のチェック | CI のワークフローは `pip-audit -r requirements.txt` を実行し、検出があると失敗します。Bandit と `npm audit` も実行しますが、それらの検出では失敗しません。 |
| 定期スキャン | 別のワークフローが、`main` と `develop` へのプッシュ、`main` へのプルリクエスト、毎週（日曜日 02:00 UTC）に実行されます。Bandit、Safety、pip-audit、`npm audit`、detect-secrets を実行します。検出は報告されますが、そのワークフローは失敗しません。 |
| ソフトウェア部品表 | ドキュメントのビルドで、Python とウェブサイトの依存関係の SBOM ファイルを生成します。 |

GitHub Actions ランナーに対しては未検証です：CI、定期実行、ドキュメントのワークフローが行うこと。この表はワークフローファイルから読み取ったものです。

自分のインストールをチェックするには：

```bash
pip install pip-audit
pip-audit -r requirements.txt
```

テンプレート機能は新しい依存関係を追加しません。InvenTag がすでに必要とする PyYAML、openpyxl、python-docx を使います。

## 問題が起きたときの影響を抑える {#reduce-the-impact-if-something-goes-wrong}

InvenTag は AWS アカウントを読み取るため、ツールそのものよりも、与える認証情報のほうが重要です。

- **読み取り専用、最小権限。** InvenTag には読み取りの権限だけを与えてください：[読み取り専用アクセスを設定する](../guides/read-only-access.md)。
- **短期の認証情報。** ディスクや CI のシークレットに置いたアクセスキーではなく、IAM Identity Center や引き受けたロールを使ってください。GitHub Actions では OIDC を使ってください。
- **ログは非公開に。** ログの中のシークレットはマスクされますが、ログはそれでもアカウントの内容を表しています。
- **実行するものを固定する。** InvenTag はリリースのタグをチェックアウトし、GitHub Actions はコミットの SHA で固定してください。

## サプライチェーンのインシデントの後に {#after-a-supply-chain-incident}

依存関係、CI のアクション、InvenTag を実行するマシンが侵害された可能性がある場合：

1. InvenTag が使った認証情報を **失効させてローテーション** します。アクセスキーを削除し、有効なロールのセッションを取り消し、SSO のセッションからサインアウトします。
2. **AWS CloudTrail を確認** し、その ID からの呼び出しのうち、InvenTag が行わないもの、特に `List`、`Describe`、`Get` 以外のものを探します。
3. **IAM ポリシーが読み取り専用のままであることを確認** し、余分なものを取り除きます。
4. クリーンな仮想環境から **環境を再構築** します：`pip install -r requirements.txt` を実行してから、`pip-audit` を実行します。
5. **古いレポートは機密として扱います。** リソースとタグの一覧が載っています。

## テンプレートはコードではなくデータ {#templates-are-data-not-code}

テンプレートは安全な YAML ローダーで読み込まれ、コードの実行や URL の取得はできず、自身のフォルダー内のファイルしか参照できず、アクセスキーを含めることもできません。詳細：[テンプレート](../templates/index.md#safe-by-design)。
