# 詳細ビルド手順と評価コマンド

[SoundV の概要](../README.ja.md) に戻る。以下はすべてリポジトリ直下で実行する。

## 再現手順

Ubuntu 24.04 相当で使用した版は GNU Make 4.3、GCC/G++ 13.3、Python 3.12、RISC-V GCC 13.2、binutils 2.42、Verilator 5.020、clang-format 18。基本テストには Python の追加パッケージは不要。演奏版と実機録音の解析には NumPy を使用する。

```sh
sudo apt-get update
sudo apt-get install build-essential git python3 gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf verilator clang-format iverilog libpng-dev
make test
make all
./build/8.host
clang-format --dry-run --Werror src/*.[ch] tests/*.c bench/main.c bench/fixture.h bench/pcm/vectors.c bench/screenv/*.{c,cpp,h}
```

ホスト版は 128 フレームのチェックサムを表示する。8ch の期待値は `20e5e6e1`。RV32IM ELF は測定専用。既存の LM は `LM` 環境変数、`../LM`、`../ScreenV/external/LM` の順で参照する。単独で入手する場合は次を実行する。パスには空白を使わない。

```sh
export LM="$PWD/build/LM"
git clone https://github.com/adachi6k/goma-lm.git "$LM"
git -C "$LM" checkout --detach 588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b
make rtl-test
```

ここまでで音源単体の準備は完了。`make audio-test`、`make game-test`、`make audio-area` も同じ LM で動作する。
公開版は標準LSUとレジスタファイルを使う。以下のCPU単体比較や9K固有の構成は、
従来の開発版 LM `e6b08e2` を別途用意した場合の手順。公開版には該当するボードファイルがない。
`make bench` と `make synth` は開発版のPULPデバッグ型定義も使用する。
[固定版の回帰試験](regression.md) も参照。

[単体 RTL](../rtl/README.ja.md) のファイル一覧は `make rtl` で生成する。
`make rtl-test` は Verilator でホストからの転送、起動、PCM 出力、FIFO 満杯と停止を試験する。
下記の Yosys を準備すると `make rtl-export CLOCK_KHZ=27000` で Verilog を出力できる。

別の既存ツリーも `export LM=/path/to/LM` で指定可能。コンパイラを変更するときは新しい作業ツリーを使う。測定スクリプトは GCC 13.2 の命令列とスタック使用量ファイル名を想定する。

合成は slang 付き Yosys 0.54+15 (cd71f190c) で RTLIL を生成し、DSP 推論付き Yosys 0.70+post (0c11ea098) でマッピングする。両方が導入済みなら `SLANG_YOSYS` に前者を指定し後者を PATH に置く。未導入の Linux x64 環境での入手例は次の通り。

```sh
sudo apt-get install curl cmake ninja-build lld clang libfl-dev bison flex libreadline-dev gawk tcl-dev libffi-dev pkg-config zlib1g-dev libboost-system-dev libboost-filesystem-dev
mkdir -p build
curl -fL https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2025-06-15/oss-cad-suite-linux-x64-20250615.tgz | tar xz -C build
export SLANG_YOSYS="$PWD/build/oss-cad-suite/bin/yosys"
git clone https://github.com/YosysHQ/yosys.git build/yosys
git -C build/yosys checkout --detach 0c11ea098
git -C build/yosys submodule update --init --recursive
(cd build/yosys && cmake --preset release && cmake --build build-rel --config Release --parallel 4)
cmake --install build/yosys/build-rel --config Release --prefix "$PWD/build/tools"
export PATH="$PWD/build/tools/bin:$PATH"
make synth
```

ログは `build/elab.log`、`build/synth.log`。クリーンなソースからの検証には導入済みのツールと LM を使用した。[Yosys ビルド手順](https://github.com/YosysHQ/yosys#building-from-source)も参照。上記のネットワーク経由の新規インストールは未検証。

SoundV の新規コードは [Apache-2.0](../LICENSE)。外部依存は各配布元の条件に従う。

## 構成比較

LM は上記の e6b08e2 を使用する。専用 PCM 回路のテストには Icarus Verilog 12.0 を使用した。各コマンドはルートから順に実行する。

```sh
make compare
make pcm
make -j3 area
```

- `compare` は OBI、固定遅延直結、Zmmul 試験版の順で同じ ELF を実行し、出力・位相と命令例外を検証する。標準出力の各表の単位は [評価記録](architecture.md) を参照。
- `pcm` は LM から独立した専用回路の C 照合と 1/2 DSP 版の合成を行う。ホスト C、Icarus Verilog、Python、DSP 対応 Yosys を使う。
- `area` は 5 通りの合成を行い、LUT、FF、ALU、MULT18X18、RAM16SDP4 を集計する。メモリが少ない場合は `make area` で直列実行できる。各ログは `build/{raw,direct,zmmul,hier}/synth.log` と初回構成の `build/synth.log` に残る。
- Zmmul 試験用のソースは `build/zmmul/` に生成する。LM 側の設定やファイルは変更しない。`compare` と `area` はこの生成先を共有するため同時に起動しない。

## LM 小面積版

[構成と測定結果](compact-lm.md) を参照。前述の LM、コンパイラ、シミュレータ、合成環境を使う。WB の負荷試験には Python 3.10 以降と rv32i_zmmul 対応 GCC が必要。次の各行は順に実行する。

```sh
make test-small4
make small4
make -j2 compact-test
make -j2 compact-area
```

最初の 2 行は推奨構成だけの機能検証と合成。後の 2 行は基準を含む 8 構成の検証と合成比較。結果は `build/<構成>/profile.txt` と `build/<構成>/synth.log`。合成済みの一覧は `python3 bench/area.py compact` で再表示できる。生成した派生ソースは検証専用。1 クロック固定応答の前提と縮小版 CSR の制約を確認すること。

## 16 レジスタ版の比較

[RV32E の面積・速度と P 拡張の調査](rv32e.md)。同じ LM とツール群を使用する。RV32E と ILP32E を扱える GCC、binutils が必要。次の 2 行は順に実行する。

```sh
make -j2 embedded-area
make embedded-test
```

前者は small4 と small4e の CPU 全体を合成する。後者は両版の PCM、書き戻し、例外を検査する。16 本版の ELF は `build/rv32e/`、結果は `build/small4e/profile.txt`。プロファイル末尾列は最初の関数到達後のスタック書込回数。

## 複合音源と ScreenV デモ

[動作、コマンド、実測結果](screenv-audio.md)。上記のツールと初期化済みの ScreenV `2d9af31`、LM `e6b08e2`、V9968_Cartridge `df8a0f1` を使う。既存の ScreenV は読み取り専用。新規取得する場合だけ次を実行する。

```sh
export SCREENV="$PWD/build/ScreenV"
git clone https://github.com/adachi6k/ScreenV.git "$SCREENV"
git -C "$SCREENV" checkout --detach 2d9af3156a7806634bb8776a07ba855e3b665bb7
git -C "$SCREENV" submodule update --init external/LM external/V9968_Cartridge
git -C "$SCREENV/external/LM" submodule update --init vendor/pulp-platform/riscv-dbg
```

既存の兄弟ディレクトリを使う場合は取得を省略し、SoundV ルートから実行する。

```sh
export SCREENV="$(realpath "${SCREENV:-../ScreenV}")"
export LM="$SCREENV/external/LM"
make test
make audio-test
make screen-test
make audio-area
```

- `make audio-test` は small4 の単体試験。LM と Verilator を使う。試聴用の `build/screen/preview.wav` はホスト C で生成した 4.9 秒の診断音。最初は小音量で再生する。
- `make screen-test` は CPU 2 個の協調シミュレーション。画面は `build/screen/frames/`、実際の FIFO 出力は `build/screen/screenv.wav`、トレースは `build/screen/run.log` に残る。映像 3 フレーム分の短い試験。
- `make audio-area` は前述の 2 種類の Yosys を使用。ScreenV を除いた SoundV 本体を合成する。測定ログは `build/screen/synth.log`。

## Tang Console 138K の HDMI 音源デモ

実機で 5 音源を確認した [show 版の再現手順](console138k.md#診断版の再現手順)は、下の `make console138k-test` の後に ScreenV 配布版の基板ファイルを使う。`make console138k` と `make console138k-sram` は実機で映像が出なかった OSER10 版を対象とする。実機録音でのステレオ分離は未確認。

上記の ScreenV と LM の初期化に加え、GHDL 6.0.0-dev（OSS CAD Suite）、Icarus Verilog、Yosys と slang、Gowin V1.9.11.03 Education の GW5AST-138C デバイスとシミュレーションライブラリを使用。Gowin のインストール先が異なる場合は下記を調整する。

```sh
export GHDL="$HOME/oss-cad-suite/bin/ghdl"
export GW_SH=/opt/gowin_edu/IDE/bin/gw_sh
export GW5A_SIM=/opt/gowin_edu/IDE/simlib/gw5a/prim_sim.v
make console138k-test
make console138k
```

[端子、試験内容、実機での確認手順](console138k.md)。ブラウザで `build/console138k/preview.html` を開くと約 10 秒のプレビューを再生できる。138K C 用の出力は `build/console138k/soundv-console138k-C.fs`。`make hdmi` は別機種の Tang Nano 9K 用なので注意。

## FM Recital

`make recital` でメヌエットとメイプル・リーフ・ラグの冒頭各 16 小節を編曲した 42 秒の試聴版を生成する。NumPy が必要。`build/music/recital.html` を開くと曲の選択、鍵盤表示、ループ再生ができる。[138K の合成手順、楽譜の出典、試験結果](recital.md)を参照。

## 138K での動的ロード

[SoundV JTAG ローダー](loader.md)はビットストリームを一度転送すると、再合成なしで複合音源と演奏版を切り替えられる。`make loader-test` で通信試験、`make loader-138k` で基板用イメージを生成する。PC 側のツールは `bench/loader/soundv_load.py`。Windows の FTDI D2XX ドライバを使用する。

## オリジナル曲「蒼天の稜線」

`make ridge` で 96 秒のステレオ WAV、オフライン試聴ページ、音源ファームウェアを生成する。試聴は `build/ridge/skyline-ridge.html`。NumPy が必要。[曲の構成・138K での演奏・実測値](ridge.md)を参照。

## ゲーム用の実機構成

[Starfall Pass](quest.md) の `make quest-inputs` は上記の HDL ツールと
NumPy、patch、外部の ScreenV 配布版を必要とする。ローダーとゲームの入力を生成し、
`make quest-test` で両 CPU をシミュレーションできる。
`make quest-138k` は準備済みのローダー入力と配布版から Gowin の配置配線まで実行する。
単体ビルドの CI はボード用ツールや外部リポジトリに依存する処理を行わない。
