---
title: コマンドラインリファレンス
description: InvenTag のすべてのコマンドとフラグについて、現在のリリースでの動作と既定値を、inventag --help と照らして確認したもの。
sidebar_position: 1
---

# コマンドラインリファレンス

**対象読者：** フラグの正確な名前や動作を知る必要がある人。

**このページを読むと：** InvenTag のどんなコマンドラインでも組み立てられ、現在どのフラグが動作するかを把握できるようになります。

このページは、このバージョンのドキュメントが説明するリリースの `inventag --help` と一致しています。インストールしたリリースのフラグを見るには、`inventag --help` を実行してください。**状況** 列は、モックした AWS に対するオフラインテストが示す内容です。「未テスト」は、その行の内容を扱うテストがまだないことを意味します。「モックした Google のみ」は、テストがモックした Google クライアントを使うことを意味します。詳細は[機能の状況](../getting-started/status.md)にあります。

## コマンド {#commands}

```text
inventag [flags]                       run a scan and write reports
inventag --version                     print the version and exit
inventag templates list [--kind K] [--all]
inventag templates show NAME|PATH [--resolved]
inventag templates init NAME|PATH --output FILE|FOLDER [--name NAME] [--extend] [--force]
inventag templates validate NAME|PATH [NAME|PATH ...]
inventag selftest                      check this copy of InvenTag, offline
inventag completion bash|zsh|fish      print a shell completion script
inventag policy validate PATH [PATH ...]
inventag policy list [--policies PATH ...] [--set NAME] [--shipped]
inventag policy schema [FIELD] [--json]
inventag policy test [DIR]
inventag policy check --snapshot FILE [--policies PATH ...] [--set NAME] [--fail-on SEVERITY]
inventag policy explain POLICY --snapshot FILE [--policies PATH ...] [--set NAME]
inventag policy lock [PATH] [--check]
```

`inventag` コマンドは Linux、macOS、Windows で同じように動作します。

Windows と macOS に対しては未検証です：`inventag` コマンドが Linux と同じように動作すること。

`templates`、`selftest`、`completion`、`policy` は、プログラム名の直後の語でなければなりません。

## オプションなしで実行する {#run-without-options}

オプションなしの `inventag` は、ヘルプページ（`inventag --help` と同じテキスト）とエラーの行を 1 行表示し、終了コード 2 で終了します。スキャンは開始せず、AWS も呼び出しません。`--create-excel` を追加してください：`inventag --create-excel` は、v1.5.0 より前に `inventag` が実行していたスキャンを行います。

## テンプレート {#templates}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--template NAME\|PATH` | なし | 動作します | テンプレートを使います。レポート、タグポリシー、設定のテンプレートを 1 つずつ使うには繰り返します。[テンプレート](../templates/index.md)を参照してください。 |

### `templates` サブコマンド {#templates-subcommands}

| コマンド | 役割 |
|---|---|
| `templates list` | テンプレートを種類、取得元、説明とともに一覧にし、探したフォルダーも示します。`--kind report\|tag-policy\|config` で絞り込みます。`--all` を付けると、同じ名前のテンプレートに隠されたものも表示します。 |
| `templates show NAME` | ファイルを表示します。`--resolved` を付けると、`extends` と既定値を反映した結果を表示します。 |
| `templates init NAME --output PATH` | テンプレートをプロジェクトにコピーします。`--extend` は継承する短いファイルを書き出し、`--name` は名前を設定し、`--force` は上書きします。 |
| `templates validate NAME\|PATH ...` | ファイルと、それが参照するテンプレートをチェックします。すべてが有効なら終了コード 0、そうでなければ 1 です。 |

### `selftest` と `completion` {#selftest-and-completion}

| コマンド | 役割 |
|---|---|
| `selftest` | この InvenTag のコピーが動作することをチェックします：パッケージ、組み込みテンプレート、AWS のサービスのデータ、読み取り専用ガード、そして一時フォルダーに書き出して削除する Excel と Word のファイル。AWS の呼び出しもネットワーク接続も行わず、認証情報も不要です。終了コード 0：すべてのチェックに合格。終了コード 1：チェックが失敗（ほかのチェックは引き続き実行されます）。終了コード 2：不明な引数。 |
| `completion bash\|zsh\|fish` | シェル補完のスクリプトを標準出力に出力します。コマンドのオプションを読むだけで、AWS の呼び出しもネットワーク接続も行いません。終了コード 0。シェルがない、または不明な場合：使い方の行と終了コード 2。 |

補完スクリプトのインストールについては、[シェル補完](../getting-started/installation.md#shell-completion)を参照してください。行は次のとおりです。

```text
source <(inventag completion bash)
inventag completion zsh > "${fpath[1]}/_inventag"
inventag completion fish > ~/.config/fish/completions/inventag.fish
```

## アカウント {#accounts}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--accounts-file FILE` | なし | 動作します | JSON または YAML のファイルからアカウントを読み込みます。[設定ファイル](./configuration-files.md#accounts-file)を参照してください。`--accounts-file` と `--accounts-prompt` はどちらか一方だけを指定してください（両方では終了コード 2）。 |
| `--accounts-prompt` | オフ | 動作します | アカウントと認証情報を対話的に尋ねます。 |
| `--cross-account-role ARN\|NAME` | なし | 動作します | 完全なロールの ARN は直接引き受けられます。`--accounts-file` または `--accounts-prompt` と一緒では終了コード 2 で止まります。ロール名は、`--accounts-file` の各アカウント ID と組み合わされます。`--accounts-file` なしでロール名を指定すると終了コード 2 で止まります。 |

## 出力 {#output}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--create-excel` | ほかの出力のフラグがなければオン | 動作します | `multi_account_bom_<timestamp>.xlsx` を書き出します。 |
| `--create-word` | オフ | 動作します | `multi_account_bom_<timestamp>.docx` を書き出します。 |
| `--create-html` | オフ | 動作します | `multi_account_bom_<timestamp>.html` を書き出します：JavaScript を含まず、外部から何も読み込まない 1 つの静的なファイルです。単独で使うと、HTML ファイルだけを書き出します。ファイルにはリソースのデータが含まれるため、Excel ファイルと同じように非公開にしてください。[HTML レポート](./outputs.md#html-report)を参照してください。 |
| `--create-google-docs` | オフ | モックした Google のみ | Word レポートを Google ドキュメントとして作成します。Google のアドオン（`pip install "inventag-aws[google]"`）が必要です。[Google スプレッドシートと Google ドキュメント](../guides/google-sheets-and-docs.md)を参照してください。 |
| `--create-google-sheets` | オフ | モックした Google のみ | Excel レポートを Google スプレッドシートとして作成します。 |
| `--google-credentials FILE` | なし | モックした Google のみ | サービスアカウントのキーファイル。ない場合は、アプリケーションのデフォルト認証情報が使われます。 |
| `--google-oauth-client FILE` | なし | モックした Google のみ | OAuth クライアントのファイル。ブラウザーでサインインします。 |
| `--google-folder-id ID` | なし | モックした Google のみ | ファイルを置くドライブのフォルダー。 |
| `--google-share-with EMAIL` | なし | モックした Google のみ | このアドレスと共有します。複数指定するには繰り返します。 |
| `--google-share-role ROLE` | `reader` | モックした Google のみ | `reader`、`commenter`、`writer` のいずれか。 |
| `--google-share-anyone` | オフ | モックした Google のみ | リンクを知っている人なら誰でも読めます。指定しない場合、ファイルは非公開です。 |
| `--google-title TITLE` | 日付付きの名前 | モックした Google のみ | Google のファイルのタイトル。 |
| `--output-directory DIR` | `bom_output` | 動作します | すべての出力ファイルのフォルダー。 |
| `--per-account-reports` | オフ | 動作します | 1 つの統合レポートの代わりに、アカウントごとに 1 つの `<account-id>_bom_<timestamp>` ファイルを作ります。 |

実際の Google に対しては未検証です：この表の Google のフラグが作成、共有、表示するもの。

## スキャン対象 {#what-to-scan}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--account-regions LIST` | 有効なすべてのリージョン | 動作します | カンマ区切りのリージョンのコード。たとえば `us-east-1,eu-west-1`。IAM、S3 バケットの一覧、CloudFront、Route 53 は常に `us-east-1` から 1 回だけ読み取られるため、一覧に含める必要はありません。 |
| `--account-services LIST` | すべて | 動作します | カンマ区切りのサービス名で、Service 列と照合します。たとえば `EC2,S3`。これらのサービスだけがスキャンされ、レポートに残ります。 |
| `--account-tags JSON` | なし | 動作します | タグのフィルター。たとえば `'{"Environment":"prod"}'`。そのタグを持つリソースだけが残ります。 |
| `--fallback-display auto\|always\|never` | `auto` | 動作します | Resource Groups Tagging API でしか見つからなかったリソースを表示するかどうか。`auto` は、独自の検出コードで結果が得られなかったサービスについてのみ表示します。 |
| `--hide-fallback-resources` | オフ | 動作します | `--fallback-display never` と同じです。非推奨です。 |

## 分析 {#analysis}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--finops-cost-allocation` | オフ | 動作します | 各アカウントについて、そのアカウント自身の認証情報で、Cost Explorer から先月の支出を読み取ります：サービス別、リンクされたアカウント別、組み込みの `finops-cost-allocation` ポリシーの有効なコスト配分タグキーごと。最後のシートとして `FinOps costs` シートを追加します。Cost Explorer へのリクエストはアカウントごとに最大 7 回で、SDK の再試行で増え、AWS はリクエストごとに課金します。`ce:ListCostAllocationTags` が必要です。`--template` と一緒では何も追加しません。[FinOps チェック](../guides/finops-checks.md#cost-allocation-from-cost-explorer)を参照してください。 |
| `--no-cost-in-snapshot` | オフ | 動作します | `--finops-cost-allocation` と一緒に使い、コストの数値を状態スナップショットに入れません。シートはそれでも書き出されます。それなしでは、警告が出て効果はありません。 |
| `--finops-checks` | オフ | 動作します | スキャンで見つかったリソースに対して 6 つの FinOps チェック（`FIN-001` から `FIN-006`）を実行し、Excel レポートの最後のシートとして `FinOps` シートを追加します。AWS の追加の呼び出しも追加の権限も不要で、その検出結果は終了コードを変えません。ただし 1 つ例外があります：`--template`、`--policy`、`--policy-fail-on SEVERITY` を使うと、FinOps チェックは自分のポリシーと一緒にチェックされるため、その重大度以上で失敗した `FIN-` の検出結果は終了コード 7 になります。`--template` を使うとシートは追加されず、チェックは実行の状態スナップショットに対して実行され、検出結果は `policy_findings_<timestamp>.json` に書き出されます。さらに `--disable-state-management` も指定した場合は、FinOps の検出結果が書き出されなかったことが警告で示されます。[FinOps チェック](../guides/finops-checks.md)を参照してください。 |
| `--enable-network-analysis` | オフ | 動作します | VPC が見つかった場合に、Excel レポートに `Network Analysis` シートを追加します。`--template` と一緒では何も追加しません。[ネットワーク分析とセキュリティ分析](../guides/network-and-security-analysis.md)を参照してください。 |
| `--enable-security-analysis` | オフ | 動作します | セキュリティグループが見つかった場合に、Excel レポートに `Security Analysis` シートを追加します。`--template` と一緒では何も追加しません。 |
| `--enable-cost-analysis` | オフ | 動作します | 既定のブックに Cost Analysis シート（と 4 つの `forgotten_analysis.*` 列）を追加します。Cost Explorer、Pricing、CloudWatch の呼び出しを行います。`--no-billing-validation` はこれとは独立しており、これらを止めません。1 回の実行での Cost Explorer へのリクエスト数：請求の検証（既定でオン）のためにアカウントごとに最大 1 回、コストの推移のためにアカウントごとに最大 2 回で、いずれもそのアカウント自身の認証情報で読み取ります。両方を使う単一アカウントの実行では最大 3 回、`--no-billing-validation` を指定すると最大 2 回です。スロットリングされたリクエストは合計 10 回まで再試行され、再試行のたびに 1 回のリクエストとして数えられます。AWS はリクエストごとに課金します。実行は検出の前に、リクエストの最大数を警告として表示します。`pricing:GetProducts` と `cloudwatch:GetMetricStatistics` が必要です。コストは AWS Pricing API による推定で、請求書ではありません。コストの推移の表は、Cost Explorer からの請求額を、アカウントとサービスごとに 1 行で示します。[出力ファイル](./outputs.md#cost-analysis-sheet)と[FinOps チェック](../guides/finops-checks.md#the-cost-trend-of---enable-cost-analysis)を参照してください。 |
| `--billing-validation`、`--no-billing-validation` | オン | 動作します | 検出時に Cost Explorer を使い、支出のあるサービスを見つけます。AWS は Cost Explorer のリクエストごとに課金します。[Cost Explorer の料金](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)を参照してください。`--no-billing-validation` はこれらの呼び出しを止めます。`--enable-cost-analysis` はこれとは独立しており、それでも Cost Explorer を呼び出します。 |

実際の AWS に対しては未検証です：`--enable-cost-analysis` に必要な追加の権限がこの 2 つだけであることと、推定値が AWS の価格と一致すること。

実際の AWS に対しては未検証です：AWS が課金するリクエストの数と、再試行が課金されるかどうか。

## ポリシー {#policies}

ポリシーは、リソースがどうあるべきかを記述したファイルです。InvenTag はそれを読んで報告します。ポリシーがアカウント内の何かを変更することはありません。以下のフラグは、スキャンの後に、実行の状態スナップショットに対してポリシーをチェックします。`inventag policy` コマンドは、スキャンせずに保存済みのスナップショットをチェックします（[`policy` サブコマンド](#policy-subcommands)を参照）。

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--policy PATH` | なし | 動作します | ポリシーファイル、ポリシーセット、またはフォルダー。繰り返し指定できます。スキャンの後、実行の状態スナップショットに対してポリシーがチェックされ、概要（各ポリシーの件数、重大度ごとの失敗数、最初の 10 件の検出結果。`-v` ではすべての検出結果を表示し、ファイルには常にすべてが入ります）が表示され、出力ディレクトリに `policy_findings_<timestamp>.json` が書き出されます。概要は常に表示されます。`Policy findings: <path>` の行は INFO レベルでログに記録されるため、`--verbose` を指定した場合にのみ表示されます。`--template` と一緒でも動作します。チェックは状態スナップショットに対して実行され、テンプレートを使う実行もそれを書き出します。無効なポリシーがあると、AWS を呼び出す前に終了コード 1 で実行が止まります。`--disable-state-management` と一緒では終了コード 2 で止まります。 |
| `--policy-waivers FILE` | なし | 動作します | `--policy` のための例外（waiver）のファイル。`--policy` なしでは終了コード 2。 |
| `--policy-fail-on SEVERITY` | なし | 動作します | `info`、`low`、`medium`、`high`、`critical` のいずれか。その重大度以上で失敗した検出結果があると終了コード 7。終了コード 5、6、3、4 が優先されます。`--policy` なしでは終了コード 2。スキャンには終了コード 8 のためのフラグはありません。 |
| `--policy-format LIST` | `json` | 動作します | 書き出すファイル（カンマ区切り）：`json`、`sarif`、`junit`、`markdown`。不明な形式では終了コード 2。`--policy` なしでは終了コード 2。[ポリシーの検出結果](./outputs.md#policy-findings)を参照してください。 |

### `policy` サブコマンド {#policy-subcommands}

`inventag policy` は、保存済みの状態スナップショット（`state/state_<timestamp>.json`）とポリシーファイルを読み込みます。AWS を呼び出さず、認証情報も不要です。`inventag policy COMMAND --help` で、1 つのコマンドのオプションを表示します。

| コマンド | 役割 |
|---|---|
| `policy validate PATH ...` | 何も評価せずに、ポリシー、ポリシーセット、例外のファイルとフォルダーをチェックします。ファイルごとに `OK` の行を 1 行表示するか、各問題を `error: FILE:LINE: FIELD: PROBLEM` として表示します。`--now DATE`（`YYYY-MM-DD`、既定は UTC での今日）は、例外の期限切れを判断する日付です。一致に非常に長い時間がかかりうる正規表現（長さが変わる繰り返しのグループや、間に固定の内容がない 2 つの繰り返し）は問題になります。[ポリシーファイル](./policy-files.md)を参照してください。終了コード 0：問題なし。終了コード 1：問題あり。終了コード 2：パスが指定されていない。 |
| `policy list` | ポリシーを一覧にします：ID、重大度、バージョン、12 文字のダイジェスト、ファイル。`--policies PATH ...` でファイルやフォルダーを指定します（既定は `.inventag/policies`）。`--set NAME` は 1 つのセットのメンバーを一覧にします：指定したパスにあるセット、なければ付属のセットです。`--shipped` は InvenTag に付属するセットと、それぞれのポリシーの数を一覧にします（`--set` と一緒では終了コード 2）。終了コード 0、または読めないファイルや不明なセットでは 1。 |
| `policy schema [FIELD]` | ポリシーファイルのフィールドとそのルールを表示します。フィールド名を指定すると、そのフィールドのヘルプを表示します。`--json` はエディター用の JSON Schema を表示します（`policy validate` より緩いため、最終的な判断には `validate` を使ってください）。終了コード 0、または不明なフィールドでは 1。 |
| `policy test [DIR]` | ポリシーのフォルダー（既定は `.inventag/policies`）の下の `tests/<policy name>/*.yaml` のフィクスチャーを実行し、それぞれについて `PASS` または `FAIL` の行を 1 行表示し、最後に件数を表示します。フィクスチャーのないポリシーには警告が出ます。終了コード 0：すべての期待が成り立つ。終了コード 1：フィクスチャーが失敗した、または有効でない。 |
| `policy check --snapshot FILE` | スナップショットに対してポリシーを評価し、報告します。`--policies PATH ...`（既定は `.inventag/policies`）、`--set NAME`（そのセットのみ：指定したパスにあるセット、なければ付属のセット）、`--waivers FILE`、`--baseline FILE`（ベースラインのチェックのための古いスナップショット）、`--now DATE`、`--show-values`（チェックに失敗した値を表示します。マスクされた値はマスクされたままです）、`--locked`（`policy.lock` と異なるポリシーファイルを拒否します）。`--format LIST` はカンマ区切りで、`text`（既定。画面に表示し、ファイルは作りません）、`json`、`sarif`、`junit`、`markdown`（ファイル。`--output-directory` に書き出し、既定は現在のフォルダー）。`--fail-on SEVERITY` は、その重大度以上で失敗した検出結果があると終了コード 7 にします。`--fail-on-not-evaluated` は、評価できなかったものがあると終了コード 8 にします。この 2 つがない場合、コマンドは報告して終了コード 0 で終了します。終了コード：0、1（ファイルが有効でない、または読めない。何も書き出されません）、2（無効なオプション。何も書き出されません）、7、8（8 が 7 より優先されます）。 |
| `policy explain POLICY --snapshot FILE` | 1 つのポリシーが各行をどう判断したかを示します：結果、判断に効いた各チェック、そしてポリシーの各部分とその判定を示す `trace:`。`--resource ARN` で 1 つのリソースに限定します。`--policies`、`--set`、`--baseline`、`--now`、`--show-values` は `check` と同じです。終了コード 0、または 1。 |
| `policy lock [PATH]` | ポリシーのフォルダー（既定は `.inventag/policies`）に `policy.lock` を書き出します：各ポリシー、セット、例外のファイルの SHA-256 ダイジェストです。`--check` は、ロックが最新であることだけをチェックします。終了コード 0、または 1。 |

実際の AWS に対しては未検証です：実際のアカウントが作成したスナップショット。テストでは、モックしたアカウントから作ったスナップショットと、手書きの行から作ったスナップショットを使っています。

## 設定ファイル {#configuration-files}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--tag-mappings FILE` | なし | 動作します | マッピングごとに名前付きの列を 1 つ追加します。[設定ファイル](./configuration-files.md#tag-mappings)を参照してください。 |
| `--service-descriptions FILE` | なし | 動作します | `service_description` 列を追加します。自分のエントリは組み込みの説明を置き換えます。[設定ファイル](./configuration-files.md#service-descriptions)を参照してください。 |
| `--bom-config FILE` | なし | 動作します | YAML または JSON のファイルから、BOM 処理の設定のフィールドを設定します。それ以外のキーは、名指しの警告を出して無視されます。型が誤った値は、そのキーを示して終了コード 1 で止まります。 |
| `--validate-config` | オフ | 動作します | 設定を読み込んでチェックし、終了します。 |
| `--validate-config-only` | オフ | 動作します | `--accounts-file`、`--tag-mappings`、`--service-descriptions` をチェックし、終了します。`--bom-config` は読みません。AWS は呼び出しません。 |

## レポートのレイアウトファイル {#report-layout-files}

これらのフラグは、YAML または JSON のファイルで、既定の Excel と Word のレポートのレイアウトを変更します。[1 つのレポートのレイアウトファイル](../templates/layout-flags.md)を参照してください。

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--word-template PATH` | なし | 動作します | Word レポートのレイアウトファイル。`--create-word` が必要で、ないと終了コード 2 で実行が止まります。 |
| `--excel-template PATH` | なし | 動作します | Excel レポートのレイアウトファイル。`--create-word` だけ、または `--create-html` だけと一緒では、終了コード 2 で実行が止まります。 |
| `--print-default-template word\|excel` | なし | 動作します | その形式の既定のレイアウトファイルを表示し、終了コード 0 で終了します。 |
| `--validate-templates` | オフ | 動作します | `--word-template` と `--excel-template` で指定したファイルをチェックし、終了します。AWS は呼び出しません。どちらのフラグもない場合は終了コード 2。 |

## 並列処理 {#parallel-processing}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--max-concurrent-accounts N` | `4` | 動作します | 同時にスキャンするアカウントの数（最低 1）。 |
| `--concurrency N` | `64` | 動作します | 実行全体で同時に処理中にできる AWS リクエストの最大数（1 から 256）。1 では一度に 1 つのリクエストを送信します。1 から 256 の範囲外の値や、整数でない値では終了コード 2。設定テンプレートでは `spec.concurrency`。[同時実行](../guides/run-a-scan.md#concurrency)を参照してください。 |
| `--account-processing-timeout SECONDS` | `1800` | 動作します | アカウントごとの許容時間で、そのスキャンの開始から数えます（最低 60）。時間切れになったアカウントは失敗として数えられ、見つかったリソースはレポートに残ります。 |
| `--disable-parallel-processing` | オフ | 動作します | アカウントを 1 つずつスキャンします。アカウント内のスレッドは変わりません。 |
| `--resume` | オフ | 動作します | 同じコマンド（同じアカウント、リージョン、サービス、フィルター）による以前の実行が完了しなかった場合に、その実行で完了したアカウントの保存済みの結果を再利用し、残りだけをスキャンします。`--disable-state-management` と一緒では終了コード 2。 |
| `--resume-max-age-hours HOURS` | `24` | 動作します | `--resume` と一緒に使い、この時間以内の保存済みの結果だけを再利用します（最大 168）。 |

## 状態と変更の追跡 {#state-and-change-tracking}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--enable-state-management` | オン | 動作します | `<output>/state/` にスナップショットを保存します。 |
| `--disable-state-management` | オフ | 動作します | スナップショットも変更レポートも保存しません。 |
| `--enable-delta-detection` / `--disable-delta-detection` | オン | 動作します | 新しいスナップショットを前回のものと比較します。`--disable-delta-detection` では変更レポートは書き出されません。 |
| `--generate-changelog`、`--no-generate-changelog` | オン | 動作します | 2 回目の実行から `changelog_<timestamp>.md` を書き出します。`--no-generate-changelog` で止めます。 |
| `--state-retention-days N` | `30` | 動作します | 実行で新しいスナップショットを保存するときに、N 日より古い状態スナップショットを削除します。`0` または `none` では、何日経ったスナップショットも保持します。 |
| `--state-max-snapshots N` | `100` | 動作します | 新しい順で N 個の状態スナップショットだけを保持します。`0` または `none` では、すべてのスナップショットを保持します。 |

## オプトインの終了コード {#opt-in-exit-codes}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--fail-on-account-error` | オフ | 動作します | アカウントをスキャンできなかった場合や時間切れになった場合に、終了コード 5 で終了します。レポートはそれでも書き出されます。このフラグがない場合、そのような実行は、すべてのアカウントが失敗しない限り終了コード 0 で終了します。 |
| `--fail-if-empty` | オフ | 動作します | リソースが見つからなかった場合や、フィルターですべて除外された場合に、終了コード 6 で終了します。 |

複数が当てはまる場合は、5、6、3、4 の順に優先されます。終了コード 7（`--policy-fail-on` 使用時）になるのは、それらのどれも当てはまらない場合だけです。終了コード 3、4、5、7 ではレポートが書き出されます。終了コード 6 の場合、`--template` を使う実行はリソースを 1 件も載せないレポートを書き出し、使わない実行はファイルを書き出しません。

## ログ {#logging}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--verbose`、`-v` | オフ | 動作します | 各ステップ（INFO）を表示します。2 回指定する（`-vv`）とデバッグ出力になり、`--debug` と同じです。 |
| `--debug`、`-d` | オフ | 動作します | デバッグ出力とすべての AWS リクエストを表示します。`-vv` と同じです。シークレットはマスクされますが、出力は機密として扱ってください。 |
| `--log-file FILE` | なし | 動作します | ログをこのファイルにも書き出します：ターミナルと同じ行に、関数名と行番号が付きます。さらに詳しくするには `-v` または `-vv` を追加します。 |
| `--disable-account-logging` | オフ | 動作します | ログの行の先頭にアカウントを付けません。 |

CI/CD での実行では `-vv` を使ってください。デバッグ出力には、アカウント ID、ARN、IP アドレス、タグの値、AWS SDK のリクエストとレスポンスの本文全体が含まれます。シークレットはマスクされます。既知のギャップは[機能の状況](../getting-started/status.md#security-notes)に一覧があります。公開リポジトリではジョブのログも公開されるため、そこでは `-v` を使ってください。それ以外の場所では、ジョブのログを読める人を制限し、デバッグログをアーティファクトとしてアップロードしないでください。

## 認証情報 {#credentials}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--validate-credentials` | オフ | 動作します | スキャンと同じ方法で（別のアカウントの認証情報のないエントリにはクロスアカウントのロールを使って）各アカウントの認証情報をチェックし、終了します（すべて使えれば 0、そうでなければ 1）。 |
| `--credential-timeout SECONDS` | `30` | 動作します | AssumeRole を含む、サインインと認証情報のチェックのタイムアウト。 |
| `--skip-credential-validation` | オフ | 動作します | 実行の開始時の認証情報のチェックを省きます。 |

## 読み取り専用ガードと監査 {#read-only-guard-and-audit}

読み取り専用ガードは常にオンです。読み取りではないすべての AWS 呼び出しと、シークレットやデータを返す読み取りをブロックします。

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--audit-output FILE` | なし | 動作します | 実行で呼び出したすべての AWS オペレーション（許可されたものとブロックされたもの）の JSON の一覧を書き出します。実行で IAM アクションの使用が許可されなかった場合、ファイルには `permissions_denied` の一覧も入ります：[ReadOnlyAccess だけで実行する](../guides/read-only-access.md#run-with-only-readonlyaccess)を参照してください。 |
| `--validate-operations SERVICE:OPERATION ...` | なし | 動作します | オペレーションをガードに照らしてチェックし、終了します（すべて許可されれば 0、そうでなければ 1）。 |
| `--enforce-read-only`、`--security-validation`、`--enable-production-safety` | オン | 効果なし | 古いコマンドがそのまま動くように残しています。ガードは常にオンです。 |
| `--disable-production-safety` | オフ | 終了コード 2 で止まる | ガードはオフにできません。 |
| `--compliance-standard ...` | なし | 終了コード 2 で止まる | 未実装です：基準はインベントリからはチェックできません。タグポリシーテンプレートを使ってください。 |
| `--risk-threshold LEVEL` | なし | 動作します | `--enable-security-analysis` と一緒に使い、セキュリティグループのルールが `LOW`、`MEDIUM`、`HIGH`、`CRITICAL` 以上であれば終了コード 4。`--enable-security-analysis` なしでは終了コード 2。 |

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

終了コード 2 で止まるフラグが表示する内容（最初のサンプルは Google のライブラリがないマシンでのものです）：

```bash title="Terminal"
inventag --create-google-docs
```

```text title="Output"
inventag: error: Google: Google output needs libraries that are not installed (google.auth). Install the Google libraries with: pip install "inventag-aws[google]"
(exit code 2)
```

```bash title="Terminal"
inventag --risk-threshold HIGH
```

```text title="Output"
inventag: error: --risk-threshold: needs --enable-security-analysis, which produces the risk levels it checks.
(exit code 2)
```

```bash title="Terminal"
inventag --compliance-standard soc2
```

```text title="Output"
inventag: error: --compliance-standard: Compliance-standard enforcement is not implemented yet; the option has never changed InvenTag's behaviour. InvenTag does not assess compliance. To check your tags against a built-in baseline, run: inventag --template security-baseline --create-excel
(exit code 2)
```

```bash title="Terminal"
inventag --disable-production-safety
```

```text title="Output"
inventag: error: --disable-production-safety: The read-only guard cannot be disabled from the CLI: InvenTag only needs read access, so non-read AWS calls are always blocked. Remove this option; nothing else is needed. To see which calls are allowed, run: inventag --validate-operations ec2:DescribeInstances
(exit code 2)
```

## S3 へのアップロード {#s3-upload}

| フラグ | 既定値 | 状況 | 役割 |
|---|---|---|---|
| `--s3-bucket BUCKET` | なし | 動作します | 実行で書き出したすべてのファイル（Excel、Word、タグコンプライアンスの JSON）をこのバケットにアップロードします。アップロードが失敗すると、実行は終了コード 1 で終了します。`s3:PutObject` が必要です。 |
| `--s3-key-prefix PREFIX` | `bom-reports/` | 動作します | バケット内のフォルダー（キーのプレフィックス）。ファイルは `<prefix><UTC timestamp>/` の下に置かれます。 |
| `--s3-encryption AES256\|aws:kms` | `AES256` | 動作します | アップロードのサーバー側暗号化。 |
| `--s3-kms-key-id KEY` | なし | 動作します | `aws:kms` 用の KMS キー。ない場合、S3 は AWS マネージドキー `aws/s3` を使います。`--s3-encryption aws:kms` が必要で、ないと終了コード 2。 |

実際の AWS に対しては未検証です：アップロードに必要なのが `s3:PutObject`（`aws:kms` では加えて `kms:GenerateDataKey`）だけであること。

AWS に対しては未検証です：`aws:kms` でキー ID を指定しない場合に S3 が AWS マネージドキー `aws/s3` を使うこと。

[スケジュールに沿ってレポートを S3 にアップロードする](../examples/scheduled-s3-upload.md)を参照してください。

## 終了コード {#exit-codes}

| コード | 意味 |
|---|---|
| 0 | 成功。`--fail-on-account-error` や `--fail-if-empty` を指定しない限り、一部のアカウントが失敗してもほかが成功した場合や、リソースが見つからなかった場合も 0 です。[機能の状況](../getting-started/status.md#when-a-run-goes-wrong)を参照してください。 |
| 1 | エラー：無効な引数、設定、テンプレート、範囲外の数値（たとえば `--max-concurrent-accounts 0`）、認証情報の失敗、すべてのアカウントの失敗（スキャンできなかった、または時間切れ）、S3 へのアップロードの失敗、書き出せなかったレポート形式 |
| 2 | 無効なコマンドライン：不明な、形式が誤った、または矛盾するオプション、1 から 256 の範囲外の `--concurrency` の値、未実装のフラグ、誤った Google のオプション、必要なレポートなしのレイアウトファイルのフラグ、`--accounts-file` なしのロール名、またはオプションが 1 つもない場合（`inventag` だけではヘルプページを表示します） |
| 3 | レポートは書き出されたが、`fail_on_tag_violations: true` の設定テンプレートがタグポリシー違反を見つけた |
| 4 | レポートは書き出されたが、`--risk-threshold` がそのレベル以上のセキュリティグループのルールを見つけた |
| 5 | レポートは書き出されたが、アカウントをスキャンできなかった、または時間切れになり、`--fail-on-account-error` が指定されていた |
| 6 | 報告するリソースがなく、`--fail-if-empty` が指定されていた |
| 7 | 指定した重大度以上でポリシーの検出結果が失敗した：スキャンでの `--policy-fail-on`、または `inventag policy check` の `--fail-on`。スキャンでは、5、6、3、4 が当てはまらない場合にのみ 7 になります。検出結果のファイルは書き出されます。 |
| 8 | `--fail-on-not-evaluated` を指定した `inventag policy check` のみ：評価できなかったものがあった。8 は 7 より優先されます。スキャンが 8 で終了することはありません。検出結果のファイルは書き出されます。 |
