# Repository Guidelines

## Documentation language

Use English as the primary language for new documentation. Keep the default `README.md` in English. Optional Japanese translations use `README.ja.md` and link back to the English original.

## Project Structure

Keep synthesizable SoundV RTL and its build inputs in `rtl/` independent of `bench/`. Run `make rtl-test` after RTL changes.

SoundV contains a C reference mixer in `src/`, host tests in `tests/`, and measurement fixtures in `bench/`.

Follow the chosen toolchain’s standard layout. If it has no preferred structure, use `src/` for application code, `tests/` for automated tests, and `assets/` for runtime resources. Keep test-only data in `tests/fixtures/` so it stays separate from shipped assets.

## Build, Test, and Development Commands

Maintain a root `README.md` with the required tool versions and exact commands to install dependencies, build, run locally, and execute the test suite. Verify the instructions from a clean checkout.

In a Git checkout, run `git status --short` to review changed and untracked files. Run `git diff --cached --check` before committing to catch whitespace errors in staged changes.

## Coding Style and Naming

Use the language’s standard formatter and its default indentation. For Markdown, use two spaces for nested lists and backticks for commands and paths. Choose descriptive module names that reflect their purpose. Document any formatter or linter commands alongside the build instructions.

## Testing Guidelines

Use C assertions for the reference tests. Use the selected framework’s test discovery conventions. Name tests after the behavior they verify, such as `rejects_empty_input`. For bug fixes, add a regression test and confirm it fails before the fix and passes afterward.

## Commits and Pull Requests

No Git history is available here to establish a commit convention. Use short, imperative subjects such as `Add local setup instructions`. Keep each commit focused on one change.

Describe the problem, summarize the change, and list the checks you ran and their results. Link related issues when available. Include screenshots for visible interface changes.

## SoundV 開発方針

- 独立した OSS として面積を最優先する。目標と測定条件は `docs/specification.md` と `docs/architecture.md` に従う。
- LM と ScreenV は読み取り専用の参照先とする。変更は影響、CI・性能回帰の検証方法を先に提案し、承認後に行う。生成物は SoundV の `build/` に限定する。
- C11 参照版を正解として維持する。変更時は `make test` と `make bench`、RTL 構成変更時は `make synth` も実行する。手順は README を参照する。
- 実機、RTL シミュレーション、合成、静的解析、推定、未測定を区別し、版、入力、測定範囲を残す。命令拡張はプロファイルと追加面積で判断する。
- HDMI Audio と I2S は独立させる。同一ビットストリームでファームウェアを交換できる構造を保つ。外部コードは取り込み前に個別のライセンスを確認する。

## 公開準備と検証

- 現在の優先範囲は SoundV 単体の再現性と配布準備。LM の PR 対応は別スレッド、9K 移植、専用 RTL 比較、P 拡張は長期課題として扱う。
- 外部リポジトリのない環境でも `make check game-demo` を維持する。ファームウェアとローダーは `make game loader-test`、追加の RTL 試験は [ビルドガイド](docs/build.md) を参照する。
- `build/` には再生成できない実機録画もある。クリーンビルドの確認には別の作業ディレクトリを使う。外部依存を変えた場合は `THIRD_PARTY.md` も更新する。
