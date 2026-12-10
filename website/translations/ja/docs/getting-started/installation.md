---
title: InvenTag をインストールする
description: InvenTag のインストール方法（pipx、スタンドアロンアーカイブ、.deb または .rpm パッケージ、Homebrew、pip）を選び、AWS 認証情報を接続して、すべてが動作することを確認します。
sidebar_position: 2
---

# InvenTag をインストールする

**対象読者：** ノートパソコン、サーバー、CI ランナーに InvenTag をセットアップする人。

**このページを読むと：** インストール方法を選び、InvenTag のインストール、アップグレード、削除を行い、InvenTag が AWS アカウントにアクセスできることを確認できるようになります。

## 必要なもの {#what-you-need}

- **Python 3.11 以降**（pipx、pip、ソースからのインストールの場合）。Python 3.10 は 2026 年 10 月にセキュリティ修正の提供が終了しました。[Python のリリース状況](https://devguide.python.org/versions/)を参照してください。バージョンは `python3 --version` で確認できます。スタンドアロンアーカイブ、`.deb`、`.rpm` は独自の Python を同梱しているため、マシンに Python は必要ありません。
- 読み取り専用の ID の **AWS 認証情報**。[AWS コマンドラインインターフェイス（AWS CLI）](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)は必須ではありませんが、認証情報を設定するいちばん簡単な方法です。

## インストール方法を選ぶ {#choose-how-to-install}

| 方法 | 使う場面 | マシンに必要なもの | システム |
|---|---|---|---|
| [pipx](#install-with-pipx-recommended)（第一候補） | Python 3.11 以降があり、インストールとアップグレードをそれぞれ 1 つのコマンドで行いたい場合。 | Python 3.11 以降と pipx | Python のあるすべてのシステム |
| [スタンドアロンアーカイブ](#install-the-standalone-archive)（`.tar.gz`） | マシンに Python がない場合、またはパッケージマネージャーを必要としないコピーが欲しい場合。 | なし | Linux x86_64 と arm64（glibc 2.34 以降）。macOS arm64（Apple シリコン）。 |
| [`.deb` パッケージ](#install-the-deb-package) | Debian、Ubuntu など `dpkg` を使うシステム。 | なし | Linux x86_64 と arm64（glibc 2.34 以降） |
| [`.rpm` パッケージ](#install-the-rpm-package) | Fedora、RHEL 系、Amazon Linux。 | なし | Linux x86_64 と arm64（glibc 2.34 以降） |
| [Homebrew](#install-with-homebrew) | Homebrew を使う macOS または Linux。 | Homebrew | macOS arm64（Apple シリコン）。Linux x86_64 と arm64。Intel Mac は対象外。 |
| [仮想環境での pip](#install-with-pip-in-a-virtual-environment) | プロジェクトの環境に InvenTag を入れたい場合。 | Python 3.11 以降 | Python のあるすべてのシステム |
| [ソースから](#install-from-source) | 未リリースの最新コードが欲しい場合、または InvenTag を変更する場合。 | Python 3.11 以降と Git | Python のあるすべてのシステム |

### パッケージ版ごとの対応システム {#systems-that-each-packaged-build-supports}

- Linux 向けの実行ファイル、`.deb`、`.rpm` には glibc 2.34 以降が必要です。下の表の Linux システムはこの条件を満たしています。RHEL、AlmaLinux、Rocky Linux 8、Debian 11、Ubuntu 20.04、Amazon Linux 2 などの古いシステムでは、Python 3.11 以降があれば pipx を使ってください。
- Intel Mac はサポートされておらず、ビルドの予定もありません。InvenTag が必要とするライブラリ（cryptography、バージョン 50 以降）が、Intel Mac 向けのビルド済みパッケージを公開していないためです。
- macOS 向けの実行ファイルは Apple シリコン（arm64）専用です。ビルド記録には、そのファイルに macOS 11.0 以降が必要と記載されています。
- Alpine など musl を使うシステムは、実行ファイルではサポートされていません。pipx を使ってください。
- Windows 向けのパッケージ版はありません。

Intel Mac に対しては未検証です：`pipx install inventag-aws`（このライブラリのコンパイルが必要で、Rust ツールチェーンが要ります）。

glibc が 2.34 より古いシステムに対しては未検証です：実行ファイル、`.deb`、`.rpm`。

Alpine など musl のシステムに対しては未検証です：実行ファイル。pipx を使ってください。

Windows に対しては未検証です：すべてのインストール方法。

macOS 11.0 の Mac に対しては未検証です：実行ファイル。この数値はビルド記録によるもので、そのバージョンでの実行によるものではありません。

### テストした内容 {#what-was-tested}

リリースワークフローは各形式をビルドし、クリーンなシステムにインストールします。ジョブの種類ごとに次のことを行います。

- **Linux x86_64：** パッケージをインストールするかアーカイブを展開し、`inventag --version` と `inventag selftest` を実行し、man ページのファイルを読み、補完ファイルを読み込み、シミュレートした AWS をスキャンし、パッケージを削除して、パッケージのファイルが残っていないことを確認します。
- **Linux arm64：** Debian 12 に `.deb` を、Rocky Linux 9 に `.rpm` をインストールし、`inventag --version` と `inventag selftest` を実行し、パッケージを削除して、`inventag` が PATH からなくなったことを確認します。man ページ、補完ファイル、スキャンはチェックせず、パッケージのファイルが残っていないことも確認しません。
- **macOS arm64：** アーカイブを一時フォルダーに展開し、`inventag --version` と `inventag selftest` を実行し、man ページのファイルを読み、bash と zsh の補完ファイルの構文を `bash -n` と `zsh -n` でチェックし（読み込みは行わず、fish のファイルはチェックしません）、シミュレートした AWS をスキャンして、一時フォルダーを削除します。
- **Ubuntu 24.04 での pipx：** タグからビルドした wheel をインストールし、`inventag --version` と `inventag selftest` を実行し、削除して、`inventag` が PATH からなくなったことを確認します。

次のシステムで合格しました。

| システム | 形式 | CPU |
|---|---|---|
| Ubuntu 22.04 | `.deb` | x86_64 |
| Ubuntu 24.04 | `.deb` | x86_64 |
| Debian 12 | `.deb` とアーカイブ | x86_64 |
| Debian 12 | `.deb`（インストール、バージョン、selftest、削除） | arm64 |
| Fedora（テスト当日の最新リリース） | `.rpm` | x86_64 |
| Rocky Linux 9 | `.rpm` とアーカイブ | x86_64 |
| Rocky Linux 9 | `.rpm`（インストール、バージョン、selftest、削除） | arm64 |
| AlmaLinux 9（ビルドシステム、glibc 2.34） | `.rpm` | x86_64 |
| Amazon Linux 2023 | `.rpm` | x86_64 |
| GitHub ランナー上の macOS 15 | アーカイブ | arm64 |
| Ubuntu 24.04 | pipx、タグからビルドした wheel（インストール、バージョン、selftest、削除） | x86_64 |

実際の AWS に対しては未検証です：パッケージ版からのスキャン。スモークテストはシミュレートした AWS をスキャンします。

クリーンな Linux arm64 システムに対しては未検証です：アーカイブ。ビルド時にそのアーカイブで `inventag selftest` を実行しましたが、ほかのテストでは展開していません。

GitHub に対しては未検証です：リリースにこのページのファイルが添付されること。これまでのテスト実行ではリリースに何も添付しておらず、これらのファイルを伴う最初のリリース実行はまだ行われていません。

## pipx でインストールする（推奨） {#install-with-pipx-recommended}

[pipx](https://pipx.pypa.io/) は、InvenTag を専用の隠れた環境にインストールし、`inventag` コマンドを PATH に置きます。何かを有効化する必要はありません。Python Package Index でのパッケージ名は [`inventag-aws`](https://pypi.org/project/inventag-aws/) です。まず pipx をインストールしてください。方法はシステムが推奨するものを使います。pipx のドキュメントを参照してください。

```bash title="Terminal"
pipx install inventag-aws
inventag --version
inventag selftest
```

`inventag selftest` は、この InvenTag のコピーが動作することをオフラインでチェックします。AWS の呼び出しもネットワーク接続も行わず、認証情報も不要です。終了コード 0 はすべてのチェックに合格したこと、終了コード 1 はチェックが失敗したことを意味します。

[uv](https://docs.astral.sh/uv/) を使う場合、コマンドは `uv tool install inventag-aws` です。

- **アップグレード：** `pipx upgrade inventag-aws`。特定のリリースをインストールするには、バージョンを固定します：`pipx install inventag-aws==%INVENTAG_VERSION%`。
- **アンインストール：** `pipx uninstall inventag-aws`。プログラムは削除されますが、`bom_output/` 内のレポートとスナップショットは削除されません。
- **補完：** `inventag completion bash`、`inventag completion zsh`、`inventag completion fish` で補完スクリプトを出力します。[シェル補完](#shell-completion)を参照してください。
- **man ページ：** この方法ではインストールされません。`inventag --help` を使ってください。

pipx に対しては未検証です：アップグレードとバージョン固定のコマンド。

uv に対しては未検証です：`uv tool install inventag-aws` で動作する `inventag` と `inventag selftest` が得られること、およびアップグレードとアンインストールのコマンド。

## スタンドアロンアーカイブをインストールする {#install-the-standalone-archive}

アーカイブには `inventag` というディレクトリが 1 つ入っています。その中に、プログラム、専用の Python、ライブラリがあります。リリースにはシステムごとに 1 つのアーカイブがあります。

- `inventag-%INVENTAG_VERSION%-linux-x86_64.tar.gz`
- `inventag-%INVENTAG_VERSION%-linux-arm64.tar.gz`
- `inventag-%INVENTAG_VERSION%-darwin-arm64.tar.gz`（macOS、Apple シリコン）

CPU を確認するには `uname -m` を実行します。Linux では `x86_64` または `aarch64` と表示されます。`aarch64` の場合は arm64 のアーカイブを使ってください。アーカイブと `SHA256SUMS` は、[リリースページ](https://github.com/habhabhabs/inventag-aws/releases)から、または GitHub CLI でダウンロードします。

```bash title="Terminal"
gh release download v%INVENTAG_VERSION% --repo habhabhabs/inventag-aws \
  --pattern 'inventag-%INVENTAG_VERSION%-linux-x86_64.tar.gz' --pattern SHA256SUMS
```

展開する前に[ダウンロードを確認](#check-the-download)してください。そのうえで、Linux では次のようにします。

```bash title="Terminal"
sudo tar -xzf inventag-%INVENTAG_VERSION%-linux-x86_64.tar.gz -C /opt
sudo ln -s /opt/inventag/inventag /usr/local/bin/inventag
inventag --version
inventag selftest
```

macOS では、選んだフォルダーにアーカイブを展開し、パスを指定してプログラムを実行します。テストではこの方法で行い、PATH へのリンクは作成していません。

```bash title="Terminal"
mkdir -p "$HOME/inventag-install"
tar -xzf inventag-%INVENTAG_VERSION%-darwin-arm64.tar.gz -C "$HOME/inventag-install"
"$HOME/inventag-install/inventag/inventag" --version
```

macOS 向けの実行ファイルは Apple の公証を受けていません。ブラウザーでダウンロードしたファイルは、macOS にブロックされることがあります。

GitHub ランナー以外の macOS に対しては未検証です：ブラウザーでダウンロードしたアーカイブに対する Gatekeeper の動作。

- **アップグレード：** 古いディレクトリを削除してから、同じ場所に新しいアーカイブを展開します。
- **アンインストール（Linux）：** `sudo rm -rf /opt/inventag` と `sudo rm /usr/local/bin/inventag`。macOS では、展開したフォルダーを削除します。
- **補完：** ディレクトリの `share/completions/` にスクリプトがあります：`inventag.bash`、`_inventag`（zsh）、`inventag.fish`。[シェル補完](#shell-completion)を参照してください。
- **man ページ：** ディレクトリの `share/man/man1/inventag.1` にあります。`man /opt/inventag/share/man/man1/inventag.1` で読めます。

すべてのシステムの man ツールに対しては未検証です：`man` でページが表示されること。テストではページのファイルを読み、ヘッダーと名前の行をチェックしました。

同じ場所に古い InvenTag があるシステムに対しては未検証です：アップグレードの手順。

## .deb パッケージをインストールする {#install-the-deb-package}

`.deb` は、Debian、Ubuntu など `dpkg` を使うシステムで使います。ファイル名は、x86_64 では `inventag_%INVENTAG_VERSION%_amd64.deb`、arm64 では `inventag_%INVENTAG_VERSION%_arm64.deb` です。ファイルをダウンロードして[確認](#check-the-download)してから、次を実行します。

```bash title="Terminal"
sudo dpkg -i inventag_%INVENTAG_VERSION%_amd64.deb
inventag --version
inventag selftest
```

パッケージは、プログラムを `/opt/inventag/` に、リンクを `/usr/bin/inventag` に置きます。また、man ページ、補完ファイル、ライセンスファイル（`/usr/share/doc/inventag/`）もインストールします。パッケージにインストールスクリプトはありません。

- **アップグレード：** 新しい `.deb` を `sudo dpkg -i` でインストールします。
- **アンインストール：** `sudo dpkg -r inventag`。x86_64 では、パッケージのファイルが残っていないことをテストで確認しました。arm64 では、`inventag` が PATH からなくなったことだけを確認しました。
- **補完：** パッケージが bash、zsh、fish 用のファイルをインストールします。[シェル補完](#shell-completion)を参照してください。
- **man ページ：** `man inventag`。ファイルは `/usr/share/man/man1/inventag.1.gz` です。

古い InvenTag パッケージがあるシステムに対しては未検証です：アップグレード。

すべてのシステムの man ツールに対しては未検証です：`man inventag` でページが表示されること。テストではページのファイルを読み、ヘッダーと名前の行をチェックしました。

## .rpm パッケージをインストールする {#install-the-rpm-package}

`.rpm` は、Fedora、RHEL 系、Amazon Linux で使います。ファイル名は、x86_64 では `inventag-%INVENTAG_VERSION%-1.x86_64.rpm`、arm64 では `inventag-%INVENTAG_VERSION%-1.aarch64.rpm` です。ファイルをダウンロードして[確認](#check-the-download)してから、次を実行します。

```bash title="Terminal"
sudo dnf install ./inventag-%INVENTAG_VERSION%-1.x86_64.rpm
inventag --version
inventag selftest
```

パッケージは、プログラムを `/opt/inventag/` に、リンクを `/usr/bin/inventag` に置きます。また、man ページ、補完ファイル、ライセンスファイル（`/usr/share/doc/inventag/`）もインストールします。

- **アップグレード：** 新しい `.rpm` を `sudo dnf install` でインストールします。
- **アンインストール：** `sudo dnf remove inventag`。x86_64 では、パッケージのファイルが残っていないことをテストで確認しました。arm64 では、`inventag` が PATH からなくなったことだけを確認しました。
- **補完：** パッケージが bash、zsh、fish 用のファイルをインストールします。[シェル補完](#shell-completion)を参照してください。
- **man ページ：** `man inventag`。ファイルは `/usr/share/man/man1/inventag.1.gz` です。

古い InvenTag パッケージがあるシステムに対しては未検証です：アップグレード。

すべてのシステムの man ツールに対しては未検証です：`man inventag` でページが表示されること。テストではページのファイルを読み、ヘッダーと名前の行をチェックしました。

## Homebrew でインストールする {#install-with-homebrew}

Homebrew は、Apple シリコンの Mac と Linux（x86_64 と arm64）に InvenTag をインストールします。Intel Mac ではメッセージを出して止まります。その場合は `pipx` を使ってください（Intel Mac では Rust ツールチェーンが必要です）。

```bash title="Terminal"
brew install habhabhabs/inventag/inventag
inventag --version
inventag selftest
```

tap はリポジトリ `habhabhabs/homebrew-inventag` です。その formula は、リリースのアーカイブにある実行ファイル、man ページ、bash・zsh・fish 用の補完ファイルをインストールします。formula は、`scripts/packaging/render_formula.py` がリリースの `SHA256SUMS` を使って `packaging/homebrew-tap/Formula/inventag.rb` から作成します。リリースのたびに、リリースワークフローが新しい formula を tap に書き込みます。

Mac では、Homebrew は最新の Command Line Tools を必要とします。古いためにインストールが拒否された場合は、ソフトウェアアップデートで更新するか、`sudo rm -rf /Library/Developer/CommandLineTools` を実行してから `sudo xcode-select --install` を実行してください。

- **アップグレード：** `brew upgrade inventag`。
- **アンインストール：** `brew uninstall inventag`。

macOS 27 の Apple シリコンの Mac 1 台で、v1.4.0 について確認しました：`brew install habhabhabs/inventag/inventag` は動作し、`inventag --version` は 1.4.0 と表示し、`inventag selftest` は 8 つのチェックに合格しました。

その 1 台以外の Mac に対しては未検証です：Homebrew でのインストールと Gatekeeper の動作。

GitHub ランナー以外の Linux に対しては未検証です：Homebrew でのインストール。

Homebrew に対しては未検証です：`brew upgrade inventag`。アップグレードはまだ一度も実行されていません。`brew uninstall inventag` は GitHub ランナーでのみ実行されています。

Intel Mac に対しては未検証です：Intel Mac でのインストール時に表示されるメッセージ。

GitHub に対しては未検証です：リリースワークフローが tap を更新すること。v1.4.0 の後の最初のリリースが、そのステップの最初の実行になります。

## 仮想環境で pip を使ってインストールする {#install-with-pip-in-a-virtual-environment}

InvenTag に仮想環境は必須ではありません。仮想環境を使うと、InvenTag の依存関係（boto3、openpyxl など）をほかの Python ツールから切り離せます。最近の多くのシステム（Debian、Ubuntu、Homebrew の Python）では、システムの Python への `pip install` が「externally-managed-environment」エラーで拒否されます。そうしたシステムで使える方法は、仮想環境か [pipx](#install-with-pipx-recommended) の 2 つです。

```bash title="Terminal"
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install inventag-aws
inventag --help
```

Debian、Ubuntu、Homebrew に対しては未検証です：externally-managed-environment エラーと、それを回避する 2 つの方法。

これで、このドキュメントで使う `inventag` コマンドが使えるようになります。レポートテンプレートはパッケージに含まれています。

- **アップグレード：** `pip install --upgrade inventag-aws`。特定のリリースをインストールするには、バージョンを固定します：`pip install inventag-aws==%INVENTAG_VERSION%`。
- **アンインストール：** `pip uninstall inventag-aws`。
- **補完と man ページ：** [pipx](#install-with-pipx-recommended) と同じです。

pip に対しては未検証です：アップグレード、バージョン固定、アンインストールのコマンド。

## ソースからインストールする {#install-from-source}

未リリースの最新コードが欲しい場合や、InvenTag を変更する予定がある場合に使います。

```bash title="Terminal"
git clone https://github.com/habhabhabs/inventag-aws.git
cd inventag-aws
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
inventag --help
```

`pip install -e .` は `requirements.txt` の依存関係と、ソースのチェックアウトを実行する `inventag` コマンドをインストールします。そのため、コードの変更は再インストールなしで反映されます。`pip install -r requirements.txt` の後に `python inventag_cli.py --help` を直接実行することもできます。

リポジトリのルートには、`inventag.sh` と `inventag.bat` という 2 つの起動スクリプトもあります。代わりに `inventag` コマンドを使ってください。起動スクリプトはインストールされるパッケージには含まれず、テストでも実行していません。

最新のコードではなく、特定のリリースをソースから使うには、そのタグをチェックアウトします。たとえば `git checkout v%INVENTAG_VERSION%` です。すべてのリリースは[リリースページ](https://github.com/habhabhabs/inventag-aws/releases)に一覧があります。

## シェル補完 {#shell-completion}

`inventag completion bash`、`inventag completion zsh`、`inventag completion fish` で補完スクリプトを出力します。このコマンドは自身のオプションだけを読み、AWS の呼び出しもネットワーク接続も行いません。不明なシェル名を指定すると終了コード 2 で止まります。

```bash title="Terminal"
source <(inventag completion bash)                                    # bash, this session
inventag completion zsh > "${fpath[1]}/_inventag"                     # zsh
inventag completion fish > ~/.config/fish/completions/inventag.fish  # fish
```

`.deb` と `.rpm` は、3 つのスクリプトを自動でインストールします。

| シェル | `.deb` | `.rpm` |
|---|---|---|
| bash | `/usr/share/bash-completion/completions/inventag` | `/usr/share/bash-completion/completions/inventag` |
| zsh | `/usr/share/zsh/vendor-completions/_inventag` | `/usr/share/zsh/site-functions/_inventag` |
| fish | `/usr/share/fish/vendor_completions.d/inventag.fish` | `/usr/share/fish/vendor_completions.d/inventag.fish` |

それぞれのシェルの設定に対しては未検証です：新しいシェルがこれらのファイルを自動で読み込むこと。テストでは bash、zsh、fish で各ファイルを手動で読み込みました。Rocky Linux 9、AlmaLinux 9、Amazon Linux 2023 では fish のファイルを読み込んでいません。

## ダウンロードを確認する {#check-the-download}

各リリースは、すべてのファイルを `SHA256SUMS` に載せています。チェックサムはファイルが欠けていないことを示しますが、誰が作成したかは示しません。それを示すのはビルド証明（attestation）です。

Linux では、ファイルと `SHA256SUMS` を 1 つのフォルダーに置いて、次を実行します。

```bash title="Terminal"
sha256sum --check --ignore-missing SHA256SUMS
```

macOS では、ファイルのチェックサムを表示し、`SHA256SUMS` の行と目で比べます。

```bash title="Terminal"
shasum -a 256 inventag-%INVENTAG_VERSION%-darwin-arm64.tar.gz
grep darwin-arm64.tar.gz SHA256SUMS
```

リリースワークフローは、プロジェクト独自の鍵を使わずにファイルに署名します。`SHA256SUMS` を GitHub の `actions/attest` ステップに渡し、そのステップがワークフローの名前でビルド証明を書き込みます。ファイルを確認するには、GitHub CLI を使います。

```bash title="Terminal"
gh attestation verify inventag_%INVENTAG_VERSION%_amd64.deb \
  --repo habhabhabs/inventag-aws \
  --signer-workflow habhabhabs/inventag-aws/.github/workflows/package.yml
```

`--repo` はリポジトリを指定します。`--signer-workflow` を付けると、別のワークフローファイルが証明を作成した場合にチェックが失敗します。

GitHub に対しては未検証です：リリースのファイルに対してこれらのフラグを付けた `gh attestation verify`。フラグは `gh attestation verify --help` から読み取ったものです。テスト実行では証明を作成しません。実際の最初の証明は最初のリリース実行で作成され、その実行はまだ行われていません。

各 `.tar.gz`、`.deb`、`.rpm` には SBOM もあり、ファイル名に `.cdx.json` を付けた名前になっています。[ソフトウェア部品表](../security/sbom.md)を参照してください。

## パッケージ版のライセンス {#licenses-in-packaged-builds}

InvenTag は MIT ライセンスです。実行ファイルのアーカイブ、`.deb`、`.rpm` には、GNU Lesser General Public License（LGPL）バージョン 2.1 のライブラリである GNU libiconv が含まれています。Homebrew の formula は同じアーカイブをインストールするため、これも含まれます。libiconv のコードは lxml の拡張モジュールの中にあります。InvenTag は Word ファイルを書き出すために lxml を必要とします。lxml プロジェクトがそれらのモジュールをビルドし、libiconv をリンクしています。アーカイブ、`.deb`、`.rpm` では、InvenTag は lxml のファイルを変更せずに同梱しています。

- pip、pipx、uv でのインストールでは、InvenTag のファイルに libiconv は含まれません。インストーラーが lxml 自身の wheel を Python Package Index からダウンロードします。
- 通知ファイルは `THIRD-PARTY-LICENSES.txt` です。同梱している各コンポーネント、そのライセンス、ライセンス文を載せています。LGPL 2.1 の全文も含みます。リリースにはシステムごとに 1 つの通知ファイルがあり、名前は `inventag-%INVENTAG_VERSION%-<os>-<cpu>.THIRD-PARTY-LICENSES.txt` です。同じファイルがパッケージの中にもあります。
  - アーカイブ：`inventag/THIRD-PARTY-LICENSES.txt`
  - `.deb` と `.rpm`：`/usr/share/doc/inventag/THIRD-PARTY-LICENSES.txt` と `/opt/inventag/THIRD-PARTY-LICENSES.txt`
- 通知ファイルには、libiconv のバージョンとソースの場所が載っています。このリリースでは、lxml 6.2.1 の中の libiconv 1.18 です。
  - libiconv：<https://www.gnu.org/software/libiconv/> と <https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.18.tar.gz>
  - lxml：<https://github.com/lxml/lxml>
- InvenTag は、ソースを送付する旨の書面による申し出は行いません。上のアドレスがソースです。アドレスが機能しない場合は、<https://github.com/habhabhabs/inventag-aws/issues> で issue を作成してください。
- lxml のモジュールは、インストールディレクトリ内の別個のファイルです。同じバージョンの lxml を自分でビルドしたものに置き換えることができます。フォルダーは、アーカイブでは `inventag/_internal/lxml/`、`.deb` と `.rpm` では `/opt/inventag/_internal/lxml/` です。macOS では、モジュールを置き換えた後に署名し直してください：`codesign -s - --force <file>`。

自分でビルドした lxml に対しては未検証です：自分でビルドしたモジュールが同梱のモジュールの代わりに動作すること。

Homebrew でのインストールに対しては未検証です：Homebrew が lxml のファイルを変更しないこと。

確認済みの Apple シリコンの Mac 1 台以外の Mac に対しては未検証です：Homebrew でのインストールと Gatekeeper の動作。

このページは法的な助言ではありません。

## AWS 認証情報を接続する {#connect-your-aws-credentials}

InvenTag は標準の AWS 認証情報チェーンを使うため、次のどの方法でも動作します。

IAM Identity Center を使う場合（推奨）：

```bash title="Terminal"
aws sso login --profile my-readonly
export AWS_PROFILE=my-readonly
```

長期のアクセスキーを使う場合（できれば避けてください）：

```bash title="Terminal"
aws configure
```

AWS CLI に対しては未検証です：このセクションのサインインのコマンド。

ディスクに保存したアクセスキーよりも、IAM Identity Center や引き受けたロールのような短期の認証情報を優先してください。

## 動作を確認する {#check-that-it-works}

```bash title="Terminal"
inventag --validate-credentials --verbose
```

終了コード 0 は、InvenTag がサインインできたことを意味します。`--verbose` を付けると各ステップも表示されます。モックした AWS に対するオフライン実行（サンプルデータ）の出力例：

```text title="Output"
inventag.cli.main - INFO - 🔐 Validating AWS credentials...
inventag.cli.main - INFO - ✅ AWS credentials are valid!
inventag.cli.main - INFO - Using default AWS credentials
inventag.cli.main - INFO - Validating credentials for all accounts...
inventag.cli.main - INFO - Validating credentials for account: AWS Account 123456789012 (moto)
inventag.core.credential_manager.CredentialManager - INFO - Validating credentials for account 123456789012
inventag.core.credential_manager.CredentialManager - INFO - Successfully validated credentials for account 123456789012
inventag.cli.main - INFO - ✓ All account credentials are valid
```

```bash title="Terminal"
echo $?
```

```text title="Output"
0
```

認証情報がない場合や、セキュリティトークンが無効または期限切れの場合は、InvenTag がその理由と対処法を示します。[よくある問題を解決する](../guides/troubleshooting.md#credentials)を参照してください。

## InvenTag に読み取り専用の権限を与える {#give-inventag-read-only-permissions}

最初の実際のスキャンの前に、ID に読み取り専用のポリシーを付与してください：[読み取り専用アクセスを設定する](../guides/read-only-access.md)。

## v1.1.x からアップグレードする {#upgrade-from-v11x}

`pip install --upgrade inventag-aws` の後に気づく点：

- **シークレットの値がマスクされます。** Lambda の環境変数など、シークレットを含みやすいフィールドの値は、レポート、スナップショット、ログの中で `***REDACTED***` になります。アップグレード後の最初の実行では、それらのリソースが 1 回だけ変更ありとして報告されます。以前のバージョンのレポートとスナップショットには、そのような値がまだ含まれている可能性があります。削除するかアクセスを制限してください。
- **新しい列。** すべてのサービスのシートに `source`、`sources`、`detail_level` の列があります。[出力ファイル](../reference/outputs.md)を参照してください。
- **サービスと API 呼び出しが増えました。** InvenTag が一覧にするサービスが 22 増え、シート、行、呼び出しが増えます。リポジトリのポリシーには 17 の新しい読み取りアクションがあります（`cloudtrail:LookupEvents` はもう載っていません。v1.4.3 からは、`--finops-cost-allocation` だけが使う `ce:ListCostAllocationTags` も含まれます）。これらがない場合、拒否された一覧の取得はそれぞれ警告となり、それらのリソースはタグ付けされていれば以前と同じく Tagging API で見つかります。アップグレード後の最初の変更レポートでは、新たに一覧にしたサービスのリソースが、以前から存在していたにもかかわらず追加として表示されます。[IAM 権限](../reference/iam-permissions.md)を参照してください。
- **ファイルのチェックが厳しくなりました。** 空の設定ファイル、2 回書かれたキー、型が誤った `--bom-config` の値があると、実行は終了コード 1 で止まります。
- **矛盾するオプションは終了コード 2 で止まります。** たとえば、`--accounts-file` と `--accounts-prompt` の併用や、`--s3-encryption aws:kms` なしの `--s3-kms-key-id` です。
- **制限時間はアカウントごとで**、そのスキャンの開始時から数えます。時間切れになったアカウントは、見つけたリソースを保持し、失敗として数えられます。
- **既定の終了コードは同じです。** 終了コード 5 と 6 は新しく、`--fail-on-account-error` と `--fail-if-empty` を指定した場合にのみ使われます。書き出せないレポート形式があると、終了コード 1 で終了します。
- **サービス名とシート名は変わりません。** v1.1.4 が Tagging API だけで見つけていたリソースは、サービス名とシートを維持します（たとえば `ELASTICFILESYSTEM`、`STATES`、`COGNITO-IDP`、`ELASTICMAPREDUCE`、`KAFKA`、`ES`）。それらの行にはサービス API の詳細が載るようになり、Secrets Manager のシークレットと MSK クラスターの ID 列には、ARN の最後の部分ではなく名前が入ります。

すべての変更点は[変更履歴](https://github.com/habhabhabs/inventag-aws/blob/main/CHANGELOG.md)にあります。

## 開発用にインストールする {#install-for-development}

```bash title="Terminal"
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

完全なテストスイートについては[コントリビュートガイド](../development/CONTRIBUTING.md)で説明しています。

## インストールの問題を解決する {#fix-install-problems}

| 表示される内容 | 対処 |
|---|---|
| `Error: No suitable Python interpreter found.` または `InvenTag requires Python 3.11 or later` | Python 3.11 以降をインストールし、`python3 --version` が動作することを確認します。 |
| `inventag: command not found` | `pip install inventag-aws` を実行した仮想環境を有効化するか、`python -m pip show inventag-aws` を実行してインストールされていることを確認します。アーカイブを使う場合は、`/opt/inventag/inventag` から PATH 上のフォルダーへのリンクを作成するか、フルパスでプログラムを実行します。 |
| `ModuleNotFoundError` | 仮想環境を有効化し、`pip install -r requirements.txt` をもう一度実行します。 |
| `inventag selftest` が失敗する | InvenTag をもう一度インストールするか、リリースをもう一度ダウンロードして、`inventag selftest` を再度実行します。それでも失敗する場合は、<https://github.com/habhabhabs/inventag-aws/issues> で issue を作成し、出力を添えてください。 |
| `No AWS credentials found!` | `aws sso login` または `aws configure` を実行するか、`AWS_PROFILE` を設定します。 |

AWS CLI に対しては未検証です：「対処」列のコマンド。

## 次のステップ {#next-step}

[クイックスタート](./quick-start.md)
