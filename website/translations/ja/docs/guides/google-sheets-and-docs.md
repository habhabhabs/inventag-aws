---
title: Google スプレッドシートと Google ドキュメントへの出力
description: "InvenTag のインベントリを Google スプレッドシートと Google ドキュメントに書き出す：サインイン方法、ファイルを開ける人、自分の Google アカウントでのテスト方法、実際の Google に対して検証されていない内容。"
sidebar_position: 9
---

# Google スプレッドシートと Google ドキュメントへの出力

**対象読者：** Excel や Word のファイルの代わりに、またはそれに加えて、インベントリを Google ドライブに置きたい人。

**このページでわかること：** Google のライブラリのインストール方法、サインイン方法、使うフラグ、ファイルを開ける人、自分の Google アカウントで出力をテストする方法、検証されていない内容。

## 得られるもの {#what-you-get}

- `--create-google-sheets` は、`--create-excel` と同じブック（同じシート、同じ行の順序）を Google スプレッドシートとして書き出します。
- `--create-google-docs` は、`--create-word` と同じレポートを Google ドキュメントとして書き出します。
- InvenTag はまず Excel と Word のレポートを作り、それをコピーします。`--template` を使うと、InvenTag は Google のファイルを書き出しません。その形式を省いたことをログに出し、実行は終了コード 0 で終了します。
- 実行では各ファイルの URL が表示されます。たとえば `Google Sheet: https://docs.google.com/spreadsheets/d/...` と `Google Doc: https://docs.google.com/document/d/...` です。
- `--per-account-reports` を使うと、InvenTag はアカウントごとに 1 組のファイルを作ります。タイトルの末尾には ` - ` とアカウント ID が付き、URL の行は `Google Sheet: [123456789012] https://...` と `Google Doc: [123456789012] https://...` になります。
- 実行でリソースが見つからなかった場合、Google のファイルは作られません。

実際の Google に対しては未検証です：ファイルが Excel や Word のレポートと同じ見た目になることと、URL がこの形式になること。

## Google のアドオンをインストールする {#install-the-google-add-on}

Google への書き出しには、追加の Python パッケージ（Google のサインインと API のライブラリ）がいくつか必要です。ほとんどの人は Google への出力を使わないため、これらのパッケージは既定では InvenTag と一緒にインストールされません。次のコマンドで一度だけ追加します。

```bash title="Terminal"
pip install "inventag-aws[google]"
```

「InvenTag と、その Google アドオンをインストールする」と読んでください。角かっこ内の部分はアドオンの名前です。プレースホルダーではないので、引用符も含めて表示どおりに入力してください（macOS の既定のシェルである zsh では引用符が必要です）。

- **すでに InvenTag がある場合。** 同じコマンドを実行します。pip は InvenTag をそのままにして、Google のパッケージだけを追加します。
- **pipx でインストールした場合。** `pipx install "inventag-aws[google]"` を実行するか、既存の InvenTag にパッケージを追加するために `pipx inject inventag-aws google-api-python-client google-auth google-auth-oauthlib` を実行します。
- **仮想環境を使っている場合。** パッケージが InvenTag と同じ場所に入るように、先に有効化してください。

Excel、Word、そのほかの機能にアドオンは不要です。アドオンなしで Google のフラグを使うと、InvenTag は終了コード 2 で止まり、欠けているパッケージを示して、このコマンドを表示します。

pip と pipx に対しては未検証です：Google のアドオンのインストールコマンド。

## サインインする {#sign-in}

次のいずれかを選びます。

| 方法 | フラグ | 使う場面 |
|---|---|---|
| サービスアカウントのキー | `--google-credentials key.json` | スケジュール実行と CI |
| 自分の Google アカウント | `--google-oauth-client client_secret.json` | ノートパソコンでの実行。ブラウザーが一度開き、トークンは自分だけが読める `~/.config/inventag/google-token.json` に保存されます。 |
| アプリケーションのデフォルト認証情報 | なし | `gcloud auth application-default login` を実行済みの場合 |

認証情報の Google Cloud プロジェクトで、Google Sheets、Google Docs、Google Drive の API を有効にしてください。

InvenTag は AWS をスキャンする前にキーファイルや OAuth クライアントのファイルを読むため、ファイルが誤っていると、実行はすぐに終了コード 2 で止まり、`inventag: error: Google:` で始まるメッセージが表示されます。

スコープは `drive.file` で、InvenTag は自分が作成したファイルにしか触れられません。`--google-folder-id` を使う場合は、既存のフォルダーにファイルを置く必要があるため、Drive の完全なスコープを要求します。

実際の Google に対しては未検証です：ブラウザーでのサインイン、保存されるトークン、アプリケーションのデフォルト認証情報、有効にすべき API、`drive.file` スコープが許可する内容。

## ファイルを開ける人 {#who-can-open-the-files}

ファイルは **非公開** で、作成したアカウントしか開けません。指定しない限り、何も共有されません。

```bash title="Terminal"
inventag --create-google-sheets --create-google-docs \
  --google-credentials key.json \
  --google-share-with you@example.com \
  --google-share-with team@example.com --google-share-role commenter \
  --google-folder-id 1AbCdEfGh \
  --google-title "AWS inventory, May"
```

- `--google-share-with EMAIL` は繰り返し指定できます。`--google-share-role` で、そのすべてに対して `reader`（既定）、`commenter`、`writer` のいずれかを設定します。
- `--google-share-anyone` は、リンクを知っている人なら誰でもファイルを読めるようにします。公開してもよいデータにだけ使ってください。
- サービスアカウントは、作成したものを自身のドライブで所有します。そこにあるファイルは、自分では開けません。サービスアカウントでサインインし、`--google-share-with` も `--google-folder-id` も指定しない場合、InvenTag はこのことを警告します。
- `--create-google-sheets` や `--create-google-docs` なしで `--google-share-with`、`--google-share-role`、`--google-share-anyone`、`--google-folder-id`、`--google-title` を指定すると、終了コード 2 で止まります。

実際の Google に対しては未検証です：新しいファイルが非公開のままであること、共有、サービスアカウントが所有するファイルを開けないこと。

## 認証情報がログに記録されることはありません {#credentials-are-never-logged}

キーファイルのパスは表示されず、Google の秘密鍵、アクセストークン、リフレッシュトークン、クライアントシークレットのように見えるシークレットは、`--debug` を含むすべてのログの行でマスクされます。Google のライブラリからのエラーメッセージは、キーファイルを引用することがあるため、エラーの種類だけに短縮されます。

## 制限 {#limits}

- Google スプレッドシートのセルに入るのは最大 50,000 文字です。InvenTag はそれより長いテキストを 49,000 文字で切ります。スプレッドシートに入るのは最大 1,000 万セル、シートは最大 18,278 列です。

  実際の Google に対しては未検証です：セル、サイズ、列の制限。
- InvenTag は Google を呼び出す前にセルを数えます。レポートが大きすぎる場合は、何も作成せずにそのことを示し、実行は終了コード 1 で終了します。Excel と Word のファイルはそれでも書き出されます。たとえば：`The report has 12,000,000 cells; a Google spreadsheet allows 10,000,000. No spreadsheet was created. Send fewer resources (filters or an account subset) or use the Excel report.`
- InvenTag は大きなシートを複数のリクエストに分けて送信し、各リクエストは最大 2,000 行、約 100 万文字です。
- Google が「429 too many requests」と応答した場合、InvenTag は `Google rate limit reached; waiting 5 seconds` をログに出して再試行します。最後の試行までに、5、10、20、40、60 秒と待ちます。

  実際の Google に対しては未検証です：リクエストのサイズと、429 の際の待ち時間が十分であること。
- ファイルを作成した後に呼び出しが失敗した場合、実行は終了コード 1 で終了し、メッセージに書きかけのファイルの URL が示されます：`The spreadsheet was already created and may be incomplete: <url> (delete it in Google Drive).` Google ドキュメントでも同じです。そのファイルを削除して、もう一度実行してください。
- Word レポートの表には、既定でサービスごとに最大 50 件のリソースが表示され（レポートテンプレートの `max_rows_per_service`、レイアウトファイルの `max_rows`）、Google ドキュメントも同じです。
- セルの値はテキストとして書き込まれるため、`=` で始まるタグの値が数式として実行されることはありません。

実際の Google に対しては未検証です：`=` で始まるテキストがテキストとして保存されること。

## 検証されていない内容 {#what-is-not-verified}

ほとんどのテストは、モックした Google クライアントを使います。Google アカウントが必要なため、**実際の Google API に対する実行は記録していません**。特に、InvenTag が Google ドキュメントの表を埋めるときに計算する位置は、プロジェクトが解釈した Docs API のルールに照らしてチェックしており、実際のサービスに対してはチェックしていません。まず小さなアカウントで試し、ドキュメントのレイアウトの問題は issue で報告してください。上の各セクションのうち Google に依存するものには、検証されていない内容を書いています。

## 自分の Google アカウントで確認する {#check-it-against-your-own-google-account}

リポジトリには、実際の Google でのテストを行うスクリプトがあります。moto（AWS のモック）で架空の環境を作るため、AWS アカウントは不要で、触れるのは Google だけです。InvenTag を `--create-google-sheets` と `--create-google-docs` 付きで実行し、Google からファイルを読み戻して、同じ実行で作った Excel と Word のファイルと比較します。PASS または FAIL の表、2 つの URL、そして `RESULT: PASS` または `RESULT: FAIL` を表示します。合格した場合の終了コードは 0 です。

リポジトリのチェックアウトから実行してください。

1. Google のライブラリと moto をインストールします。

   ```bash title="Terminal"
   pip install "inventag-aws[google]"
   pip install moto
   ```

2. 認証情報の Google Cloud プロジェクトで、Google Sheets API、Google Docs API、Google Drive API を有効にします。いずれかがオフの場合、Google は HTTP 403 を返し、スクリプトが有効にすべき API を示します。
3. 種類が「Desktop app」の OAuth クライアントを作成し、`client_secret.json` としてダウンロードして、次を実行します。

   ```bash title="Terminal"
   python scripts/google_live_test.py --google-oauth-client client_secret.json --large
   ```

   ブラウザーが一度開きます。アプリが「Testing」の状態の場合は、OAuth 同意画面の Test users に自分のアカウントを追加してください。

Google Cloud に対しては未検証です：API の有効化、OAuth クライアントの作成、テストユーザーの追加を行うコンソールの手順。

サービスアカウントのキーを使うには、`--google-credentials key.json` を渡します。サービスアカウントはファイルを自身のドライブで所有するため、開きたい場合は `--share-with you@example.com` を追加してください。

| フラグ | 役割 |
|---|---|
| `--large` | 20,000 行のシートと 300 行のドキュメントの表もテストします。API の呼び出しを数え、再試行を確かめるために「429」の応答を 2 回挿入します。 |
| `--share-with EMAIL` | このアドレスとファイルを（reader として）共有し、そのアドレスと所有者だけが開けることをチェックします。複数指定するには繰り返します。 |
| `--keep` | ファイルをドライブに残します。既定では、スクリプトは最後に、作成したすべてのファイルをドライブのゴミ箱に移します。 |
| `--folder-id ID` | このドライブのフォルダーにも 1 組のファイルを作成します。Drive の完全なスコープが必要です。`--google-oauth-client` を使う場合は、再度確認を求めるように、先に `~/.config/inventag/google-token.json` を削除してください。 |

サインインのフラグを指定しない場合、スクリプトはアプリケーションのデフォルト認証情報を使います。Google は `gcloud` のサインイン用クライアントに対して Drive、Docs、Sheets のスコープをブロックしているため、ここでも自分の OAuth クライアントのファイルが必要です。正確な `gcloud` コマンドは `python scripts/google_live_test.py --help` を実行して確認してください。この方法は検証していません。OAuth クライアントを使ってください。

スクリプトがチェックする内容：

- スプレッドシートとドキュメントが存在し、表示された URL と一致すること。
- シートの名前と順序、行と列、すべてのセルが Excel ファイルと一致すること。
- `=` で始まるテキストが、数式ではなくテキストとして戻ってくること。
- 長いテキスト、アクセント付きのテキスト、CJK のテキスト、空のシートがそのまま残ること。
- ヘッダー行が太字で色付きであり、上の行が固定されていること。
- ドキュメントの見出しと表のすべてのセルが Word ファイルと一致すること。
- 両方のファイルを開けるのが、そのアカウント（と `--share-with` のアドレス）だけであること。

実行した場合は、最後の表を送ってください。実際のアカウントで合格した後にだけ、このページを変更します。

## 次に読む {#where-to-next}

- [スキャンを実行する](./run-a-scan.md)
- [CLI リファレンス](../reference/cli.md#output)
- [レポートテンプレート](../templates/index.md)
