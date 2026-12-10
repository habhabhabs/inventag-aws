---
title: リリースの手順書
description: main へのプッシュがどのように InvenTag のリリースになるか、リリースワークフローが従うルールとそれぞれを証明するテスト、そしてタグのプッシュが失敗したリリースを完了させる方法。
sidebar_position: 3
---

# リリースの手順書

**対象読者：** `main` にプッシュし、ワークフローが途中で止まったときにリリースを完了させるメンテナー。

**このページでわかること：** どのプッシュでバージョンがリリースされるか、どのバンプになるか、リリースのジョブが何を書き込むか、そしてタグのプッシュが失敗したときの手作業の手順。

リリースワークフローは `.github/workflows/release.yml`（「Automated Release」）です。その設定（トークン、PyPI の Trusted Publishing、ブランチ保護）は `.github/REPOSITORY_CONFIGURATION.md` にあります。

## ルール {#rules}

各ルールには、それを証明するテストを示しています。テストは、ワークフロー自身のシェルコードまたはそれが呼び出すスクリプトを、ローカルの git リポジトリに対して実行します。

GitHub Actions ランナーに対しては未検証です：以下のルール。テストは同じシェルコードをローカルのマシンで実行しています。

| ルール | 起きること | 証明するテスト |
| --- | --- | --- |
| R1 | `main` へのプッシュで新しいバージョンがリリースされるのは、プッシュしたコミットの履歴にある最新のリリースタグ `vX.Y.Z` 以降にアプリケーションが変更された場合だけです。 | `tests/unit/test_release_needed.py::test_docs_only_change_is_not_a_release`, `tests/unit/test_release_needed.py::test_step_docs_only_push_is_no_release_and_says_why` |
| R2 | アプリケーションとは、`inventag/`、`pyproject.toml`、`setup.py`、`setup.cfg`、`MANIFEST.in`、`requirements.txt`、`LICENSE` です。`templates/`、起動スクリプト `inventag_cli.py`、`.github/`、ドキュメント、サイト、テスト、例は含まれません。 | `tests/unit/test_release_needed.py::test_build_and_dependency_files_are_application`, `tests/unit/test_release_needed.py::test_site_markdown_examples_config_and_templates_are_not_application`, `tests/unit/test_release_needed.py::test_the_root_launcher_and_the_templates_folder_are_not_application`, `tests/unit/test_release_needed.py::test_github_actions_only_change_is_not_a_release` |
| R3 | 1 つのリリースは、そのタグ以降のすべてのコミットを対象とします。最後のコミットがドキュメントだけを変更していても、それより前のコードのコミットは数えられます。 | `tests/unit/test_release_needed.py::test_an_earlier_unreleased_code_commit_still_counts` |
| R4 | プッシュしたコミットのメッセージに `[skip release]` または `[skip ci]` があると、コードの変更があってもリリースされません。 | `tests/unit/test_release_needed.py::test_step_skip_release_wins_over_a_code_change` |
| R5 | 読み取るのは、プッシュした（最後の）コミットのメッセージだけです。同じプッシュの前のコミットにある `Release-As` と `[skip release]` の行は無視されます。 | `tests/unit/test_release_needed.py::test_step_reads_only_the_head_commit_for_release_as_and_skip` |
| R6 | リリースは既定でパッチです。プッシュしたコミットのメッセージにある `Release-As: minor` または `Release-As: major` の行でバンプを指定します。 | `tests/unit/test_release_needed.py::test_step_code_push_is_a_patch_release`, `tests/unit/test_release_needed.py::test_step_release_as_line_with_code_sets_the_bump` |
| R7 | マージコミット `Merge pull request #N` は、プルリクエストのラベル `release:patch`、`release:minor`、`release:major` からバンプを決め、ラベルがなければパッチになります。 | `tests/unit/test_release_needed.py::test_step_pr_label_with_code_sets_the_bump` |
| R8 | アプリケーションの変更がない `Release-As` やリリースのラベルでは、何もリリースされません。ログには、その行やラベルが無視されたことが示されます。 | `tests/unit/test_release_needed.py::test_step_release_as_line_without_code_is_no_release`, `tests/unit/test_release_needed.py::test_step_pr_label_without_code_is_no_release` |
| R9 | リリースのジョブ自身の `chore: bump version to vX.Y.Z` コミットと、すでにリリースタグに含まれているコミットでは、決してリリースされません。 | `tests/unit/test_release_needed.py::test_step_bump_commit_is_no_release`, `tests/unit/test_release_needed.py::test_step_commit_inside_a_release_tag_is_no_release` |
| R10 | `patch`、`minor`、`major` を指定した手動実行は、アプリケーションの変更がなくてもリリースします。`publish_existing_tag` を指定した手動実行は、そのタグを PyPI にアップロードするだけです。 | `tests/unit/test_release_needed.py::test_step_manual_run_with_a_bump_forces_a_release`, `tests/unit/test_release_needed.py::test_step_publish_only_run_is_no_release` |
| R11 | 決してリリースしない実行（`[skip release]` または `[skip ci]` を含むコミットのプッシュ、公開のみの実行）には、専用の concurrency グループが割り当てられます。それ以外のすべての実行は、グループ `release-main` を共有します。 | `tests/unit/test_release_runbook.py::test_runs_that_cannot_release_have_their_own_concurrency_group` |
| R12 | 新しいバージョンは、最新の GitHub リリースと `inventag/_version.py` のうち高いほうにバンプを適用したものです。 | `tests/unit/test_release_runbook.py::test_next_version_bumps_the_higher_of_release_and_file` |
| R13 | バンプのコミットには `version.json`、`inventag/_version.py`、`CHANGELOG.md` が含まれます。`## [Unreleased]` の下のメモは `## [vX.Y.Z] - date` の下に移動し、空の `[Unreleased]` はそのまま残ります。 | `tests/unit/test_roll_changelog.py::test_filled_section_is_rolled_with_a_new_empty_unreleased`, `tests/unit/test_roll_changelog.py::test_empty_unreleased_changes_nothing`, `tests/unit/test_roll_changelog.py::test_release_workflow_rolls_the_changelog_into_the_bump_commit` |
| R14 | タグは、バンプのステップがプッシュしたコミットに付けられます。プッシュは最大 5 回試行され、待ち時間は 5、10、15、20 秒です。タグは `git ls-remote` で読み戻されます。失敗した場合、ログには下記の手作業の復旧手順が示されます。 | `tests/unit/test_release_tag.py::test_the_given_commit_wins_over_head`, `tests/unit/test_release_tag.py::test_a_passing_rejection_is_retried_and_the_tag_lands`, `tests/unit/test_release_tag.py::test_a_lasting_rejection_fails_with_the_recovery_named`, `tests/unit/test_release_tag.py::test_tag_step_calls_the_script_with_the_bump_sha` |
| R15 | 同じ名前のタグが別のコミットにある場合、タグのステップは止まり、何も変更しません。 | `tests/unit/test_release_tag.py::test_a_tag_on_another_commit_is_refused_and_left_alone` |
| R16 | PyPI にバージョンが公開されるのは、タグ `vX.Y.Z` がチェックアウトしたコミットを指し、その GitHub リリースが存在する場合だけです。それらがない場合、プッシュによる実行は何も公開せず、手動実行は失敗します。 | `tests/unit/test_release_runbook.py::test_publish_guard_passes_with_the_tag_and_the_release`, `tests/unit/test_release_runbook.py::test_publish_guard_on_a_push_without_the_tag_publishes_nothing`, `tests/unit/test_release_runbook.py::test_publish_guard_on_a_manual_run_without_the_release_fails` |
| R17 | バンプのコミットのプッシュ時に、`[Unreleased]` が空でなければジョブ「Changelog rolled」が失敗します。タグ、リリース、PyPI には触れません。 | `tests/unit/test_roll_changelog.py::test_check_fails_on_notes_left_under_unreleased`, `tests/unit/test_roll_changelog.py::test_release_workflow_runs_the_check_on_the_bump_commit_push_only` |
| R18 | 各リリースの後、ドキュメントのバージョン管理のジョブが、現在のドキュメントのバージョンの翻訳済みラベル（`current.json`）をコミットするため、ラベルはリリースされたバージョンを示します。 | `tests/unit/test_release_runbook.py::test_docs_versioning_commits_the_current_json_labels`, `tests/unit/test_release_runbook.py::test_committed_current_labels_name_a_released_version` |
| R19 | ファイルを添付したリリースの実行の後、Package ワークフローの最後のジョブ `publish-tap` が、リポジトリ変数 `HOMEBREW_TAP_REPO` が示す tap に Homebrew の formula を書き込みます。実行されるのは、添付と formula のインストール（`smoke-homebrew`）が合格した場合だけです。ドライラン、プルリクエスト、`HOMEBREW_TAP_REPO` が空の場合、macOS がオフの場合は省かれます。どのジョブもこれを待たないため、失敗してもリリース、PyPI、添付したファイルはそのままです。 | `tests/unit/test_packaging_workflow.py::test_publish_tap_is_skipped_in_a_dry_run_a_pull_request_and_without_a_tap`, `tests/unit/test_packaging_workflow.py::test_no_job_waits_for_publish_tap_so_a_failure_turns_only_it_red` |
| R20 | formula は GitHub リリースの `SHA256SUMS` ファイルから作成され、そのファイルが実行のものと同じ場合に限ります。 | `tests/unit/test_packaging_workflow.py::test_the_published_sums_must_equal_the_sums_of_the_run` |
| R21 | tap には、`main` に `inventag X.Y.Z` というコミットが 1 つ、`Alex <alex.ng@ollion.com>` によってトレーラーなしで追加されます。同じファイルでもう一度実行しても何もプッシュせず成功で終わるため、再実行しても安全です。tap のバージョンより低いバージョンは拒否されます。 | `tests/unit/test_publish_tap.py::test_the_commit_is_alex_with_the_subject_only_and_no_trailer`, `tests/unit/test_publish_tap.py::test_the_same_file_again_ends_with_success_and_pushes_nothing`, `tests/unit/test_publish_tap.py::test_a_version_lower_than_the_taps_is_refused` |
| R22 | tap の `main` が動いたためにプッシュが拒否された場合は、新しい `main` の上でバージョンのチェックをやり直して、もう一度だけプッシュします。2 回目も拒否されると、ジョブは失敗します。 | `tests/unit/test_publish_tap.py::test_a_push_refused_because_main_moved_is_tried_once_more_on_the_new_main`, `tests/unit/test_publish_tap.py::test_a_second_refused_push_fails_the_run` |
| R23 | シークレット `HOMEBREW_TAP_TOKEN` は、プッシュする 1 つのステップの env にだけあります。git はそれを `GIT_ASKPASS` の応答としてだけ受け取り、URL や引数で受け取ることはありません。 | `tests/unit/test_packaging_workflow.py::test_the_token_is_in_the_env_of_the_push_step_only_and_never_traced`, `tests/unit/test_publish_tap.py::test_the_token_never_reaches_a_git_argument_the_output_or_the_tap` |
| R24 | `publish-tap` が失敗すると、その最後のステップが、バージョンを埋めた形で、formula を手作業で公開するためのコマンドを表示します。 | `tests/unit/test_publish_tap.py::test_the_hand_procedure_is_printed_with_the_version_filled_in` |
| R25 | プルリクエスト以外のすべての実行で、Package ワークフローのジョブ `tap-status` が、`publish-tap` の各条件とその値、成り立つかどうかをログとジョブの概要に一覧にし、最後に「publish-tap will run」か、成り立たない最初の条件を添えた「publish-tap is skipped because: ...」で終わります。シークレットは読まないため、トークンは「not checked」と表示されます。 | `tests/unit/test_packaging_workflow.py::test_tap_status_names_the_first_false_condition`, `tests/unit/test_packaging_workflow.py::test_tap_status_reads_no_secret_checks_nothing_out_and_reads_values_from_env` |

## プッシュする前に {#before-you-push}

- 変更履歴のエントリは、`CHANGELOG.md` の `## [Unreleased]` の下に書きます。リリースがそれを移動します（R13）。
- アプリケーションのコードを含まない変更：すべてのコミットの件名、特に最後のコミットに `[skip release]` を入れます（R4、R5）。
- マイナーまたはメジャーのリリース：プッシュの最後のコミットに `Release-As` の行を入れるか、プルリクエストにラベルを付けます（R5、R6、R7）。プッシュは、実行中のリリースが終わってからにしてください。GitHub Actions に対しては未検証です：実行中のリリースの後ろでキューに入った実行は、より新しくキューに入った実行に置き換えられることがあり、その場合は新しい実行のバンプが使われます。

## 既知の制限 {#known-limits}

- GitHub Actions ランナーに対しては未検証です：バンプのステップが `git pull --rebase` で取り込んだコミットは、タグと PyPI のパッケージには含まれますが、チェックアウトまでのコミットを一覧にするリリースノートには含まれません。そのようなコミットの変更履歴のエントリは `[Unreleased]` の下に残り、その後ジョブ「Changelog rolled」が失敗します（R17）。
- GitHub に対しては未検証です：v1.2.2 のタグの失敗の原因。実行 44499441432 では、バンプのコミットをプッシュした 1 ステップ後に、タグのプッシュが `missing necessary objects` で拒否されました。git がこの応答を返すのは、サーバーがブランチはそのコミットを指していると示しているのに、そのコミットを読み取れない場合です。テスト `tests/unit/test_release_tag.py::test_missing_necessary_objects_is_the_answer_git_gives` がこれをローカルで再現します。

## タグのプッシュが失敗した {#the-tag-push-failed}

ジョブ「Create Release」のステップ「Create Git Tag」が、`Tag vX.Y.Z was not pushed to commit <sha>` という行で終わります。バンプのコミットは `main` にありますが、タグ、GitHub リリース、PyPI の公開はありません。v1.2.2 は 2026 年 11 月 19 日にこの方法で完了させました。

1. ジョブを再実行しないでください。`inventag/_version.py` のバージョンから再びバンプし、次の番号になってしまいます（R12）。
2. タグがないことと、コミットが `main` 上のバンプのコミットであることを確認します。

   ```bash
   git fetch origin
   git ls-remote origin refs/tags/vX.Y.Z          # no output
   git log -1 --format=%s <sha>                    # chore: bump version to vX.Y.Z
   git merge-base --is-ancestor <sha> origin/main && echo "on main"
   ```

3. GitHub のリリースページで、新しいリリースの下書きを作成します。タグ：`vX.Y.Z`（公開時に新しいタグを作成）。ターゲット：コミット `<sha>`。タイトル：`🏷️ InvenTag Release vX.Y.Z`。ノート：失敗した実行のステップ「Generate release notes」のログからコピーします。最新のリリースとしてマークし、公開します。
4. `publish_existing_tag` を `vX.Y.Z` に設定して、**Automated Release** を手動で実行します。公開のジョブがタグとリリースをチェックし（R16）、PyPI にアップロードします。
5. 任意：失敗した実行はソースのアーカイブを添付していません。タグの時点のクローンから：

   ```bash
   git archive --format=tar.gz --prefix=inventag-aws-X.Y.Z/ vX.Y.Z > inventag-aws-X.Y.Z.tar.gz
   gh release upload vX.Y.Z inventag-aws-X.Y.Z.tar.gz
   ```

GitHub に対しては未検証です：リリースページと手動実行の手順。これらは v1.2.2 で使った手順です。

## Homebrew の tap {#the-homebrew-tap}

tap は `habhabhabs/homebrew-inventag` です。Package ワークフローが各リリースの後に更新します（R19 から R25）。Homebrew は、Apple シリコンの Mac と Linux（x86_64 と arm64）に InvenTag をインストールします。Intel Mac はサポートされていません。

1. ジョブ `publish-tap` のログを開きます。最後の行に tap のコミットが示されています。「already published」は、tap に同じファイルがあったことを意味します。
2. tap で、そのコミットの「Tap checks」を確認します。両方のジョブが成功している必要があります。
3. tap のチェックが失敗している場合：tap でそのコミットを revert し、このリポジトリで formula を修正します。

   ```bash
   git clone https://github.com/habhabhabs/homebrew-inventag.git tap && cd tap
   git revert --no-edit <sha>
   git push
   ```

4. `publish-tap` が失敗した場合：リリース、PyPI、添付したファイルは完了しています。最後のステップが表示したコマンドを実行するか、ジョブをもう一度実行します（R21）。
5. `packaging/homebrew-tap/` には、tap の `README.md` と `.github/workflows/ci.yml` があります。そこでの変更は、手作業で tap にコピーします。
6. `publish-tap` が省かれた場合：同じ実行の `tap-status` のジョブの概要を開きます。成り立たない最初の条件が示されています（R25）。

GitHub に対しては未検証です：ジョブ `publish-tap` と `tap-status`。v1.4.0 の後の最初のリリースがその最初の実行です。v1.4.0 は手作業で tap に入れました。

## 各リリースの後に {#after-every-release}

- `main` の `CHANGELOG.md`：`[Unreleased]` が空で、新しいバージョンに見出しがあること（ジョブ「Changelog rolled」が成功、R17）。
- バンプのコミットのドキュメントのデプロイと、ドキュメントのバージョン管理の実行が成功していること。
- 公開中の状況のページが、リリースされたバージョンを説明していること。
- レビュー担当者のメモを、リリースノートと照らしてもう一度読むこと。
- Package の実行のジョブ `publish-tap` が成功し、ジョブが示すコミットについて tap の「Tap checks」が成功していること（R19）。
