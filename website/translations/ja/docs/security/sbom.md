---
title: ソフトウェア部品表
description: InvenTag のソフトウェア部品表（SBOM）に載っている内容、その生成方法、インストールする依存関係のチェック方法。
sidebar_position: 3
---

# ソフトウェア部品表

**対象読者：** InvenTag が何で構成されているかを知る必要があるセキュリティと調達のレビュー担当者。

**このページでわかること：** どの SBOM ファイルがあり、どう作られるか、リリースのファイルの確認方法、そして自分のインストールの SBOM の作り方。

## ドキュメントのビルドが生成するもの {#what-the-documentation-build-generates}

ドキュメントサイトをデプロイするたびに、ビルドはリポジトリとその依存関係の SBOM ファイルを生成し、サイトとともに公開します。

| ファイル | 載っている内容 | 形式 |
|---|---|---|
| リポジトリの SBOM | Syft がリポジトリで見つけたすべてのもの | Syft JSON、CycloneDX JSON、SPDX JSON |
| Python（`requirements.txt` から） | InvenTag が宣言している最低バージョン | CycloneDX JSON と XML |
| Python（新規インストールから） | 実際にインストールされたバージョン | CycloneDX JSON と `pip freeze` の一覧 |
| ドキュメントのウェブサイト | このサイトのビルドに使う Node.js のパッケージ | CycloneDX JSON |

GitHub Actions ランナーに対しては未検証です：ドキュメントのビルドが公開する SBOM ファイル。このページはワークフローファイルから読み取ったものです。

同じビルドが、このセクションに概要ページ **Software Bill of Materials (SBOM)** を追加します。そのため、公開サイトには表示されますが、ローカルのビルドには表示されません。

Python の依存関係は厳密な固定ではなく最低バージョンで宣言されているため、ビルド当日に実際のインストールで何が入るかを示すのは、インストールされたバージョンのファイルです。

## リリースに含まれるもの {#what-a-release-carries}

各リリースには、実行ファイルのアーカイブ、`.deb` と `.rpm` のパッケージというパッケージ版があります。リリースワークフローは、それらについて以下のファイルを作成します。パッケージ版については[InvenTag をインストールする](../getting-started/installation.md#choose-how-to-install)を参照してください。

| ファイル | 内容 |
|---|---|
| `inventag-<version>-<os>-<cpu>.tar.gz`、`inventag_<version>_<cpu>.deb`、`inventag-<version>-1.<cpu>.rpm` | パッケージ版 |
| それぞれのファイルに 1 つずつの `.cdx.json` ファイル（たとえば `inventag_<version>_amd64.deb.cdx.json`） | そのファイルの SBOM：Python のパッケージと C のライブラリを、名前、バージョン、ライセンスとともに載せています |
| `inventag-<version>-<os>-<cpu>.THIRD-PARTY-LICENSES.txt` | 通知ファイル：同梱している各コンポーネントのライセンス文 |
| `inventag-<version>-<os>-<cpu>.components.json` | SBOM と通知ファイルの作成元となるコンポーネントの一覧 |
| `inventag-<version>-linux-<cpu>.build-image.txt` | Linux のビルドシステムの記録：そのリリースと、ビルドが同梱するライブラリのバージョン |
| `SHA256SUMS` | リリースのほかのすべてのファイルの SHA-256 チェックサム |

SBOM ファイルは CycloneDX 形式のバージョン 1.5 で、JSON です。ワークフローはビルドからこれらを書き出すため、`requirements.txt` が許すものではなく、ファイルに実際に含まれているものが載ります。

CycloneDX のスキーマに対しては未検証です：SBOM ファイルがバリデーターに合格すること。

GitHub に対しては未検証です：リリースにこれらのファイルが含まれること。これまでのテスト実行ではリリースに何も添付しておらず、これらのファイルを伴う最初のリリース実行はまだ行われていません。

### リリースのファイルを確認する {#check-a-release-file}

リリースワークフローは、プロジェクト独自の鍵を使わずにファイルに署名します。`SHA256SUMS` を GitHub の `actions/attest` ステップに渡し、そのステップがワークフローの名前でビルド証明を書き込みます。GitHub CLI でファイルを確認するには：

```bash title="Terminal"
gh attestation verify inventag_%INVENTAG_VERSION%_amd64.deb \
  --repo habhabhabs/inventag-aws \
  --signer-workflow habhabhabs/inventag-aws/.github/workflows/package.yml
```

`--repo` はリポジトリを指定します。`--signer-workflow` を付けると、別のワークフローファイルが証明を作成した場合にチェックが失敗します。

チェックサムの確認方法は、[ダウンロードを確認する](../getting-started/installation.md#check-the-download)を参照してください。

GitHub に対しては未検証です：リリースのファイルに対してこれらのフラグを付けた `gh attestation verify`。フラグは `gh attestation verify --help` から読み取ったものです。テスト実行では証明を作成しません。実際の最初の証明は最初のリリース実行で作成され、その実行はまだ行われていません。

### パッケージ版のライセンス {#licenses-in-the-packaged-builds}

InvenTag は MIT ライセンスです。パッケージ版には、ほかのプロジェクトのファイルも含まれています。通知ファイルに、それらがライセンス文とともに載っています。

実行ファイルのアーカイブ、`.deb`、`.rpm` には、GNU Lesser General Public License（LGPL）バージョン 2.1 のライブラリである GNU libiconv が含まれています。Homebrew の formula は同じアーカイブをインストールするため、これも含まれます。libiconv のコードは lxml の拡張モジュールの中にあります。InvenTag は Word ファイルを書き出すために lxml を必要とします。lxml プロジェクトがそれらのモジュールをビルドし、libiconv をリンクしています。アーカイブ、`.deb`、`.rpm` では、InvenTag は lxml のファイルを変更せずに同梱しています。ビルドは各ファイルを、ロックファイルの wheel 内のファイルとバイト単位で比較します。

- pip、pipx、uv でのインストールでは、InvenTag のファイルに libiconv は含まれません。インストーラーが lxml 自身の wheel を Python Package Index からダウンロードします。
- 通知ファイルは `THIRD-PARTY-LICENSES.txt` です。アーカイブでは `inventag/THIRD-PARTY-LICENSES.txt`、`.deb` と `.rpm` では `/usr/share/doc/inventag/THIRD-PARTY-LICENSES.txt` と `/opt/inventag/THIRD-PARTY-LICENSES.txt` です。リリースにも、システムごとに独立したファイルとして載っています。LGPL 2.1 の全文を含みます。
- ライブラリのソースは、通知ファイルが示すアドレスにあります。このリリースでは、libiconv 1.18 が <https://www.gnu.org/software/libiconv/> と <https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.18.tar.gz> に、lxml 6.2.1 が <https://github.com/lxml/lxml> にあります。リリースワークフローは、ファイルに署名する前に libiconv の 2 つのアドレスにリクエストを送り、どちらかが応答しなければ止まります。
- InvenTag は、ソースを送付する旨の書面による申し出は行いません。アドレスが機能しない場合は、<https://github.com/habhabhabs/inventag-aws/issues> で issue を作成してください。
- lxml のモジュールは、インストールディレクトリ内の別個のファイルです。同じバージョンの lxml を自分でビルドしたものに置き換えることができます。フォルダーは、アーカイブでは `inventag/_internal/lxml/`、`.deb` と `.rpm` では `/opt/inventag/_internal/lxml/` です。macOS では、モジュールを置き換えた後に署名し直してください：`codesign -s - --force <file>`。

自分でビルドした lxml に対しては未検証です：自分でビルドしたモジュールが同梱のモジュールの代わりに動作すること。

Homebrew でのインストールに対しては未検証です：Homebrew が lxml のファイルを変更しないこと。

GNU のサーバーに対しては未検証です：libiconv の 2 つのアドレスが応答し続けること。ワークフローはテスト実行の当日に両方を取得しました。

このセクションは法的な助言ではありません。

## 自分のインストールの SBOM を作る {#produce-an-sbom-for-your-own-installation}

```bash title="Terminal"
pip install inventag-aws cyclonedx-bom
cyclonedx-py environment --output-format json --output-file inventag-sbom.json
```

インストールする cyclonedx-bom のリリースに対しては未検証です：cyclonedx-py の環境のオプション。

InvenTag をインストールした仮想環境で実行してください。そうすれば、ファイルには実際に実行するものが正確に載ります。

## 脆弱性に目を配る {#keep-an-eye-on-vulnerabilities}

定期実行のワークフローが、依存関係を既知の脆弱性についてスキャンします。何が実行され、何でビルドが失敗するかは[依存関係のチェック方法](./index.md#how-dependencies-are-checked)を、何かが侵害されたと思う場合は[サプライチェーンのインシデントの後に](./index.md#after-a-supply-chain-incident)を読んでください。
