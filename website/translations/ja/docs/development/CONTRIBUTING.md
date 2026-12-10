---
title: InvenTag にコントリビュートする
description: InvenTag の開発環境をセットアップし、テストと linter を実行し、ドキュメントサイトをビルドして、プルリクエストを作成します。
sidebar_position: 1
---

# InvenTag にコントリビュートする

**対象読者：** バグの修正、機能の追加、ドキュメントの改善をしたい人。

**このページを読むと：** コードをセットアップし、プロジェクトが使うチェックを実行して、レビューしやすいプルリクエストを作成できるようになります。

## 始める前に {#before-you-start}

1. 既存の [issue](https://github.com/habhabhabs/inventag-aws/issues) を探します。なければ issue を作成し、変更内容を説明してください。
2. 大きな変更の場合は、多くのコードを書く前にメンテナーの返信を待ってください。

## セットアップ {#set-up}

```bash
git clone https://github.com/habhabhabs/inventag-aws.git
cd inventag-aws
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt   # includes moto
pip install -e .          # optional: gives you the `inventag` command
git checkout -b fix/short-description
```

ブランチのプレフィックス：`feat/`、`fix/`、`docs/`、`refactor/`、`test/`。

## チェックを実行する {#run-the-checks}

```bash
black --check scripts/ inventag/
flake8 scripts/ inventag/ --count --select=E9,F63,F7,F82 --show-source --statistics
python -m pytest -q
```

CI は同じ `black --check` と `flake8` のコマンドを実行し、続いて Python 3.11、3.12、3.13、3.14、3.15 でテストを実行します。完全なテストスイート（`python -m pytest -q`）は数分かかり、`main` で合格し（9 つのパフォーマンスベンチマークは除外）、AWS アカウントは不要です。テストは moto か、偽の認証情報を使うモックしたクライアントを使います。変更を加えても合格の状態を保つ必要があります。ベンチマークは要求に応じてのみ実行してください：`python -m pytest -m performance`。依存関係を変更したときは `pip-audit -r requirements.txt` を実行してください。CI は新しいアドバイザリがあると失敗します。

GitHub Actions ランナーに対しては未検証です：CI のジョブ。これらはワークフローファイルから読み取ったものです。

**誤って実際の AWS アカウントに対してテストを実行しないでください。** `AWS_PROFILE` と実際のキーを解除するか、moto を使ってください。

## テンプレートに取り組む {#work-on-templates}

- 組み込みテンプレートは `inventag/templating/builtin/` にあります。それぞれに、それをレンダリングするテストが `tests/integration/templating/` に必要です。
- テンプレートの形式は `inventag/templating/schema.py` の 1 か所で記述されています。変更した後は、ドキュメントのリファレンスを再生成してください：`python -m inventag.templating.reference --write`。忘れるとユニットテストが失敗します。
- ドキュメントのページの出力例は、moto に対して実際の CLI を実行する `scripts/docs/generate_example_outputs.py` によるものです。動作を変更した後は、`pip install pillow` と `python scripts/docs/generate_example_outputs.py` を実行し、結果をコミットしてください。`--check` でページが古くなっていないかがわかります。画像には LibreOffice（`soffice`）と `pdftoppm` が必要です。

## ドキュメントに取り組む {#work-on-the-docs}

ドキュメントは `docs/` にある Markdown ファイルで、`website/` から Docusaurus で公開しています。

```bash
cd website
npm ci
npm run build          # fails on broken links and missing SEO metadata
npm run check:links    # checks links in the built site
npm run start          # local preview at http://localhost:3000/inventag-aws/
```

執筆のルール：

- すべてのページは、フロントマターに一意の `title` と `description` を持ち、`#` の見出しをちょうど 1 つ持ちます。
- ページの冒頭で、誰のためのページか、読者が何をできるようになるかを書きます。
- 短い文、能動態、平易な言葉で書きます。専門用語は説明します。
- すべてのコマンド、フラグ、出力はコードと一致させます。書く前に実行し、出力例にはサンプルデータであることを明記します。
- 根拠のない数値、最上級の表現、コンプライアンスや認証の主張は書きません。
- 見出しは順序どおりに、表にはヘッダー行を、画像には代替テキストを付け、絵文字や色だけで意味を伝えないようにします。

サイドバーは、フォルダーと各フォルダーの `_category_.json` から生成されます。

## コミットしてプルリクエストを作成する {#commit-and-open-a-pull-request}

[Conventional Commits](https://www.conventionalcommits.org/) を使います。

```text
feat(templates): add landscape option for Word reports
fix(discovery): include EC2 instances in comprehensive discovery
docs: explain tag policy scopes
```

プルリクエストには、何を変更したか、どのようにテストしたか、どのドキュメントを更新したかを書いてください。機能を修正または追加したときは、[機能の状況](../getting-started/status.md)を更新してください。

## 次のステップ {#next-steps}

- [コードの全体構成](./architecture.md)
- [セキュリティ](../security/index.md)
