---
title: スキャン対象と出力を選ぶ
description: InvenTag の実行で、アカウント、リージョン、出力ファイルを選び、ログを残し、レポートの書き出し先を選びます。
sidebar_position: 1
slug: /user-guides/cli-user-guide
---

# スキャン対象と出力を選ぶ

**対象読者：** InvenTag を一度実行したことがあり、何をスキャンし何を書き出すかを制御したい人。

**このページを読むと：** 実行で対象とするアカウント、リージョン、出力ファイル、ログを選べるようになります。すべてのフラグについては [CLI リファレンス](../reference/cli.md)を参照してください。

`inventag` コマンドは Linux、macOS、Windows で同じように動作します。

Windows と macOS に対しては未検証です：`inventag` コマンドが Linux と同じように動作すること。

## アカウントを選ぶ {#choose-the-accounts}

| スキャンしたいもの | 使うもの |
|---|---|
| 現在の認証情報のアカウント | 追加の指定は不要 |
| ロールを通じたほかの 1 つのアカウント | `--cross-account-role arn:aws:iam::123456789012:role/InvenTagReadOnly`（完全なロールの ARN） |
| 複数のアカウント | `--accounts-file accounts.yaml` または設定テンプレート：[複数のアカウントをスキャンする](./scan-multiple-accounts.md) |
| 複数のアカウントで、それぞれ同じロール名 | `--accounts-file accounts.yaml --cross-account-role InvenTagReadOnly` |
| 尋ねられたときに入力するアカウント | `--accounts-prompt` |

`--accounts-file` と `--accounts-prompt` はどちらか一方だけを指定してください。`--cross-account-role` に指定した完全なロールの ARN は 1 つのアカウントを指すため、どちらとも併用できません。どちらの誤りも、終了コード 2 で実行を止めます。

## リージョンを選ぶ {#choose-the-regions}

```bash
inventag --account-regions us-east-1,eu-west-1 --create-excel
```

`--account-regions` を指定しない場合、InvenTag はアカウントで有効なリージョンを EC2 に問い合わせ、そのすべてをスキャンします。漏れはありませんが時間がかかります。`ec2:DescribeRegions` が失敗した場合は `account:ListRegions` に問い合わせます。それも失敗した場合は、警告をログに出し、AWS SDK が知っているパーティションのすべてのリージョンを試します。アカウントで有効になっていないリージョンはアクセスチェックに失敗し、省かれます。リージョンを自分で選ぶには `--account-regions` を使ってください。

実際の AWS に対しては未検証です：有効になっていないリージョンに対して AWS が返すエラー。

アクセスチェックに失敗したリージョンは、警告を出して省かれます。ID に `ec2:DescribeRegions` がないためにすべてのリージョンでチェックが失敗した場合、InvenTag はどのリージョンが使えるかを判断できず、すべてをスキャンします。

### グローバルサービス {#global-services}

一覧にホームリージョンを加える必要はありません。どのリージョンを選んでも、InvenTag はアカウントごとに、パーティションのホームリージョンからグローバルサービスを 1 回だけ読み取ります。ホームリージョンは、標準のパーティションでは `us-east-1`、中国では `cn-north-1`、GovCloud では `us-gov-west-1` です。グローバルサービスとは、IAM、S3 バケットの一覧、CloudFront、Route 53、CloudFront が使う ACM 証明書です。ホームリージョンが一覧に含まれていても、2 回読み取られることはありません。

- `--account-services` と `--account-tags` は、ほかのリソースと同じようにこれらにも適用されます。`--account-services ec2` では、IAM のリソースは読み取られません。
- IAM、CloudFront、Route 53 のリソースは、リージョンの列に `global` と表示されます。S3 バケットは自身のリージョン（たとえば `eu-west-1`）を表示します。
- これらのタグは、AWS がグローバルリソースのタグを保持しているホームリージョンの Resource Groups Tagging API から取得します。

  実際の AWS に対しては未検証です：AWS がグローバルリソースのタグをホームリージョンに保持していること。
- オフラインテストでは、`eu-west-1` のみ、すべてのリージョン、`us-east-1` を含む一覧を扱っています。実際の AWS の応答はテストしていません。

### サービス {#services}

InvenTag には 46 の AWS サービス向けの独自の読み取り専用の一覧取得の呼び出しがあります。ほかのサービスのリソースは、Resource Groups Tagging API が返した場合にのみ表示されます。[機能の状況](../getting-started/status.md)を参照してください。

### スロットリングと失敗した呼び出し {#throttling-and-failed-calls}

InvenTag は、スロットリングされた呼び出しを合計 10 回まで再試行します（AWS SDK の「standard」再試行モード）。`AWS_RETRY_MODE` や `AWS_MAX_ATTEMPTS` を設定した場合は、その値が使われます。それでも失敗した一覧取得は、そのサービスとリージョンについての警告としてログに記録されます：`<service> <operation> in <region> failed (<error>); its resources there may be incomplete.` 状態スナップショットは、各アカウントの一覧取得がどう終わったかを `metadata.tags.coverage_summary` に数えます。拒否された権限は、そのサービスについて 1 回だけログに記録されます。

実際の AWS に対しては未検証です：AWS がどのように呼び出しをスロットリングし、SDK の再試行がそれにどう対処するか。

## 制限時間と並列のアカウント {#time-limit-and-parallel-accounts}

InvenTag は同時に最大 4 つのアカウントをスキャンします。これは `--max-concurrent-accounts`（最低 1）で変更でき、`--disable-parallel-processing` を使うと 1 アカウントずつスキャンします。アカウント内のリクエストについては、[同時実行](#concurrency)を参照してください。

各アカウントには、そのアカウントのスキャン開始から数えて `--account-processing-timeout` 秒（既定 1800、最低 60）が与えられます。タグ、詳細、請求をまだ読み取れるように、検出は少し早め、300 秒か制限時間の 20% のどちらか小さいほうだけ前に止まります。

時間切れになったアカウントは失敗として報告され、ほかのアカウントは保持されます。制限時間までに見つかったリソースはレポートに残り、レポートのメモにはそのアカウントが不完全であることが示されます。`--account-processing-timeout 60` を指定したオフライン実行のログの行（サンプルデータ）：

```text
Resource discovery failed for account 123456789012: timed out after 60 seconds (--account-processing-timeout); the 1302 resource(s) found before the limit are in the report, other resources of this account may be missing (45 service/region listing(s) did not finish)
```

どのアカウントも完了しなかった場合でも、InvenTag は見つかったものでレポートを書き出し、`No account finished within its time limit` をログに出して、終了コード 1 で終了します。

## 同時実行 {#concurrency}

InvenTag は複数のスレッドから同時に AWS リクエストを送信します。その数は 3 つの設定で制御します。

| 設定 | 既定 | 制限するもの |
|---|---|---|
| `--concurrency N` | 64 | 実行全体で同時に処理中にできる AWS リクエストの最大数。 |
| `--max-concurrent-accounts N` | 4 | 同時にスキャンするアカウント。 |
| `--disable-parallel-processing` | オフ | アカウントを 1 つずつ順にスキャンします。アカウント内のスレッドは変わりません。 |

`--concurrency` には 1 から 256 の整数を指定します。この範囲外の値や整数でない値を指定すると、何かをスキャンする前に、終了コード 2 で実行が止まります。設定テンプレートでのフィールドは `spec.concurrency` です。入力したフラグはテンプレートより優先されます。

```bash title="Terminal"
inventag --concurrency 16 --create-excel
```

`--concurrency 1` では、InvenTag は実行全体で一度に 1 つのリクエストを送信します。

さらに 2 つの上限は固定されており、変更できません。

- 1 つのアカウントで同時に処理中にできるリクエストは最大 16 です。
- 1 つのアカウントの 1 つのリージョンの 1 つのサービスで同時に処理中にできるリクエストは最大 4 です。

各アカウントには、詳細の呼び出しのためのスレッドも 8 つあります。詳細の呼び出しは、1 つのリソースの 1 つの詳細（たとえば S3 バケットのロケーションや Lambda 関数の設定）を読み取ります。InvenTag は `--concurrency 1` の場合と同じ呼び出しを行います。変わるのは時間的な順序だけです。

空きを待っているリクエストも `--account-processing-timeout` の時間に数えられます。

### AWS がスロットリングしたとき {#when-aws-throttles}

AWS がリクエストにスロットリングのエラーで応答した場合、InvenTag はそのアカウントのそのサービスとリージョンの上限を下げます。上限を半分にしますが、1 未満にはしません。そのサービスとリージョンについては、0.5 から 1 秒の間、新しいリクエストを開始しません。スロットリングのエラーのない応答が 10 回続くと、上限を 4 まで 1 ずつ上げます。AWS SDK は、[スロットリングと失敗した呼び出し](#throttling-and-failed-calls)で説明したとおり、引き続き standard モードでリクエストを再試行します。InvenTag 独自の再試行のループはありません。

実際の AWS に対しては未検証です：実際の AWS のレート制限のもとでのリクエスト上限と一時停止の振る舞い。

### タイミングに依存しないもの {#what-does-not-depend-on-timing}

同じ AWS の応答に対して、`--concurrency 1` の実行と `--concurrency 64` の実行は、同じファイルを書き出し、同じ呼び出しを行います。行と分析のシートは、アカウントが終わる順序にかかわらず、アカウントの順序に従います。ログの行の順序とタイムスタンプは、実行ごとに異なることがあります。

### 実行を止める {#stop-a-run}

Ctrl-C と SIGTERM は、待機中のすべてのリクエストを即座に止め、新しいリクエストは開始されません。メッセージと終了ステータスは v1.3.1 と同じです。[トラブルシューティング](./troubleshooting.md#the-run-is-stopped-with-ctrl-c-or-sigterm)を参照してください。

### 速度 {#speed}

同時に送るリクエストを増やすと、実行が短くなることがあります。実際の AWS に対しては未検証です：高速化の度合い。ベンチマークスクリプト `scripts/benchmark_scan.py` は、リクエストごとに一定の遅延を持つシミュレートした AWS を実行します。その結果は、実際のアカウントでの速度を約束するものではありません。

## 失敗した実行の後に続ける {#continue-after-a-failed-run}

一部のアカウントが失敗した場合、InvenTag は完了したアカウントを `bom_output/state/partial/` に保存します。原因を修正してから、同じコマンドを `--resume` 付きで実行してください。InvenTag は欠けているアカウントだけをスキャンします。

```bash
inventag --accounts-file accounts.yaml --create-excel --resume
```

InvenTag が保存済みの結果を再利用するのは、コマンドが同じアカウント、リージョン、サービス、フィルターを使っていて、結果が `--resume-max-age-hours`（既定 24、最大 168）より古くない場合だけです。状態管理が必要なため、`--disable-state-management` と一緒に `--resume` を使うと終了コード 2 で止まります。ログには `123456789012: reusing results scanned 2026-11-14 06:13 UTC (--resume)` と表示され、レポートのメモには再利用した各アカウントがスキャン時刻とともに一覧になります。コンソールは、再利用したアカウントをこのログの行で 1 回だけ示します。`--resume` を指定しない場合は、保存済みの結果があり、再びスキャンすることが警告で示されます。すべてのアカウントが完了した実行の後、InvenTag は保存済みの結果を削除します。セッションの期限が途中で切れたアカウントは保存されないため、`--resume` はそのアカウントを再びスキャンします。

## 出力ファイルを選ぶ {#choose-the-output-files}

| フラグ | 書き出すもの |
|---|---|
| `--create-excel` | `multi_account_bom_<timestamp>.xlsx` |
| `--create-word` | `multi_account_bom_<timestamp>.docx` |
| `--template <name>` | 同じファイルを、[レポートテンプレート](../templates/index.md)のレイアウトで |
| `--output-directory reports` | すべてを `bom_output/` ではなく `reports/` に書き出します |

出力のフラグを指定しない場合、InvenTag は Excel だけを書き出します。`--verbose` を付けると、`No output formats specified. Defaulting to Excel format.` という 1 行をログに出します。スキャンでリソースが見つからない場合や、フィルターですべて除外された場合、InvenTag はファイルを書き出さず、`No resources to report (none found, or the filters removed all of them).` をログに出します。`--account-services` や `--account-tags` を使った場合、メッセージはそのフィルターを示します。たとえば `No resources to report: none found with --account-services EC2 (from the command line or the accounts file). No report file was written; run without that filter to see every resource.` です。いずれの場合も終了コードは 0 です。`--template` を使う場合は、リソースを 1 件も載せないレポートを書き出します。ファイルもアップロードするには `--s3-bucket` を追加します：[スケジュールに沿ってレポートを S3 にアップロードする](../examples/scheduled-s3-upload.md)を参照してください。`--s3-bucket` を指定してリソースがない場合、実行は `Nothing to upload to s3://<bucket>/<prefix>/: the run wrote no report file because there are no resources to report.` と表示し、終了コード 1 で終了します。

`--template standard-bom --create-excel --create-word --account-regions us-east-1` を指定した実行の出力例（オフライン、サンプルデータ）：

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Wrote bom_output/multi_account_bom_20261112_090000.docx
Wrote bom_output/multi_account_bom_20261112_090000.xlsx
```

## 複数の設定を 1 つのファイルにまとめる {#combine-several-settings-in-one-file}

いつも同じ設定で実行する場合は、入力する代わりに[設定テンプレート](../templates/catalogue.md#config-templates)にまとめてください。

```bash
inventag templates init single-account --output .inventag/templates/my-scan.yaml
# edit regions and outputs, then:
inventag --template my-scan
```

入力したフラグは、それでもテンプレートより優先されます。

## 何が起きているかを見る {#see-what-is-happening}

| フラグ | 表示するもの |
|---|---|
| （なし） | 警告、エラー、ファイルの書き出し先。個々の呼び出しの AWS の権限エラーは表示されません。 |
| `--verbose` または `-v` | 実行の各ステップ |
| `-vv` | デバッグ出力。`--debug` と同じです |
| `--log-file run.log` | 詳細なログをファイルにも書き出します |
| `--debug` または `-d` | すべての AWS リクエスト。シークレットはマスクされますが、ログは機密として扱ってください。`-vv` と同じです。 |
| `--audit-output audit.json` | 実行で呼び出したすべての AWS オペレーションの JSON の一覧 |

CI/CD での実行では `-vv` を使ってください。デバッグ出力には、アカウント ID、ARN、IP アドレス、タグの値、AWS SDK のリクエストとレスポンスの本文全体が含まれます。シークレットはマスクされます。既知のギャップは[機能の状況](../getting-started/status.md#security-notes)に一覧があります。公開リポジトリではジョブのログも公開されるため、そこでは `-v` を使ってください。それ以外の場所では、ジョブのログを読める人を制限し、デバッグログをアーティファクトとしてアップロードしないでください。

## スキャンせずに設定ファイルを検証する {#validate-configuration-files-without-scanning}

```bash title="Terminal"
inventag --accounts-file accounts.yaml --validate-config-only --skip-credential-validation
inventag templates validate my-scan
```

終了コード 0 は、ファイルが有効であることを意味します。`--skip-credential-validation` を付けると、最初のコマンドは AWS を呼び出しません。壊れたアカウントファイルの場合は次のようになります（サンプルデータ）。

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

## 終了コード {#exit-codes}

InvenTag は、アカウントが失敗した場合や何も見つからなかった場合でも、終了コード 0 で終了します。2 つのオプトインのフラグでこれを変えられます。終了コード 5 の場合も、レポートは書き出されます。

| フラグ | 終了コード | 条件 |
|---|---|---|
| `--fail-on-account-error` | 5 | アカウントをスキャンできなかった、または時間切れになった |
| `--fail-if-empty` | 6 | 報告するリソースがない |

終了コード 6 の場合、`--template` を使う実行はリソースを 1 件も載せないレポートを書き出し、使わない実行はファイルを書き出しません。

完全な一覧は[CI/CD で InvenTag を実行する](./run-in-ci.md#exit-codes)にあります。

## 次のステップ {#next-steps}

- [複数のアカウントをスキャンする](./scan-multiple-accounts.md)
- [タグをポリシーに照らしてチェックする](./check-tag-compliance.md)
- [CLI リファレンス](../reference/cli.md)
