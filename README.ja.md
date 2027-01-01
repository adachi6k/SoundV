# SoundV

[English](README.md) · [IP v0.1.1 を取得](https://github.com/adachi6k/SoundV/releases/download/v0.1.1/soundv.sv) · [試聴](#pcで試聴する) · [RTL](#fpgaに組み込む) · [性能](#性能と面積) · [Apache-2.0](LICENSE)

<img align="right" width="132" src="docs/images/soundv-mascot.png" alt="オレンジのヘッドホンを着けたGoma LMのマスコット">

**SoundV は小規模FPGA向けのプログラマブル音源です。**
SystemVerilogで記述したコアがRISC-Vファームウェアを実行します。
FPGAを再合成せずに、PCMミックス、PSG、FM合成やエフェクトを組み替えられます。

**実験的プロジェクトです。** [設計目標と専用音源RTLとの比較](docs/vision.ja.md)を参照してください。

**48 kHz ステレオ · 16ビットPCM · 16 / 32 KiB RAM**

![ホストからRAMとコマンドFIFOを介してGoma LMを制御し、PCM FIFOから48 kHzでステレオ出力](docs/images/soundv.svg)

## PCで試聴する

https://github.com/user-attachments/assets/563a53b8-faaa-49ed-b3a1-88c0894f3acd

**再生時にミュートを解除してください。** 18.9秒 · [動画をダウンロード（MP4）](docs/audio/demo.mp4?raw=true) · [音声のみ（MP3）](docs/audio/demo.mp3?raw=true)

音声はC参照版で生成し、発音データと左右のPCMピークをPC上で映像化しました。
ScreenVやFPGAは不要です。

Make、Cコンパイラ、Python 3 があれば、リポジトリ直下で次を実行できます。

```sh
make game-demo
```

**`build/game/demo.wav`** を再生してください。3秒で剣の効果音が鳴り、4.5秒でリードが
ギターに変わります。8.7秒で峠から街の曲に切り替わります。
18.9秒の音声はPC上のC参照版で生成します。FPGAやLMは不要です。
[demo.c](bench/game/demo.c) で再生順を変更できます。

<details>
<summary>MP4とMP3を再生成する（Ubuntu 24.04）</summary>

```sh
sudo apt-get install -y build-essential python3 python3-numpy python3-pil fonts-dejavu-core ffmpeg
make video-preview audio-preview
```

出力は `build/game/` の `demo.mp4`、`monitor.png`、`demo.mp3` です。
`video-preview` は発音情報を毎秒30回記録し、通常のデモとPCMが一致することを確認してから映像化します。

</details>

<details>
<summary>Ubuntu 24.04 でのソース取得とツールの準備</summary>

```sh
sudo apt-get update
sudo apt-get install -y git build-essential python3
git clone https://github.com/adachi6k/SoundV.git
cd SoundV
make check game-demo
```

GCC 13、GNU Make 4.3、Python 3.12 で確認しました。
RTLツールには空白を含まないパスを使い、以降のコマンドはSoundV直下で実行してください。

</details>

## FPGAに組み込む

外部RTL依存は [Goma LM v0.2.1](https://github.com/adachi6k/goma-lm/tree/v0.2.1/target/small) だけです。
公式のSmallのファイル一覧を使います。サブモジュールの初期化、ScreenV、ボード用ツールは不要です。

**Gowinでv0.1.0から更新する場合**は、単一ファイル全体を差し替えるかLMの取得先を更新し、再合成してください。
**現行ソースの既定は2ポートのSmall DSPです。** 同じRAMで命令フェッチとデータアクセスを並行できます。
RAMは既定で16 KiBです。32 KiBではRTLに `RAM_KIB=32`、Cホストに `-DSV_RAM_KIB=32` を指定します。[容量の設定](rtl/README.ja.md#ram容量)を参照してください。
1ポートのSmallは `SMALL_DSP=0` で選べます。[CPU構成](rtl/README.ja.md#cpu構成)の切替にはソースからのビルドが必要です。配布済みのv0.1.1にはこの設定はありません。

Goma LM v0.1.1では、書き込み直後に古い値を読む問題を防ぐため[レジスタファイルに `rw_check` を追加](docs/regression.md#gowin-synthesis)しました。ホストAPIとファームウェア形式は変わりません。

### リリース版を1ファイルで組み込む

[**soundv.sv**（v0.1.1）](https://github.com/adachi6k/SoundV/releases/download/v0.1.1/soundv.sv) を取得し、[リリースノート](https://github.com/adachi6k/SoundV/releases/tag/v0.1.1)のSHA-256と照合します。
この1ファイルを追加して `soundv` をインスタンス化し、ファームウェアを別途転送します。
配布版にはLM Smallが含まれます。ソース版の `rtl/soundv.sv` はLMのファイル一覧が必要です。両版を同時に登録すると定義が重複します。

Mortyが内部モジュール名とパッケージ名に `soundv_` を付けるため、ホスト側でもLMを使えます。
単一ファイル版は「ホストとオーディオ出力を接続する」の手順2から進めてください。
以下の手順では手元のソースから `build/release/soundv.sv` を生成します。配布品を再現するにはv0.1.1タグを使用します。

Ubuntu 24.04 x86-64で自分で生成する場合は、上記のホスト用ツールに加えて
[Morty 0.9.0](https://github.com/pulp-platform/morty/releases/tag/v0.9.0) を次の手順で使います。

```sh
sudo apt-get install -y curl verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
mkdir -p build
curl -fL https://github.com/pulp-platform/morty/releases/download/v0.9.0/morty-ubuntu.22.04-x86_64.tar.gz -o build/morty.tar.gz
echo 'fc4665d329ec18b106825dfbb1d0ccf600d1d052508ba33cec89709448fbb32b  build/morty.tar.gz' | sha256sum -c -
tar -xzf build/morty.tar.gz -C build morty
make package-test MORTY=./build/morty
```

Mortyが `PATH` にあれば `make package` で生成とlintができます。
`make package-test` では50 MHzでの公開端子、27 MHzでのゲーム起動と復旧、元のLM Smallとの同時読み込みを確認します。

### 左右の最初のサンプルを確認する

上記のホスト用ツールに加えて次のツールを導入し、[最小接続例](examples/minimal/README.ja.md)を実行します。

```sh
sudo apt-get install -y verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
make lm
make example-test
```

`make lm` は公開版LMを取得し、[固定したコミット](rtl/lm.env)と照合します。
`make example-test` はファームウェアをビルドし、27 MHzのシミュレーションでホストから転送します。
最初の非ゼロフレームの期待値は **`First PCM L=-814 R=-730`** です。再起動と異常復旧も試験します。

### ホストとオーディオ出力を接続する

1. `make lm` の後に `make rtl-test` で公開端子を試験し、**`build/rtl/soundv.f`** の[ソース一覧と設定](rtl/README.ja.md)をプロジェクトに追加します。
2. 入力クロックをkHz単位の整数（48～65,536）で `soundv` の `CLOCK_KHZ` に指定します。[接続例](examples/minimal/top.sv)では `27000` とし、ホスト側の32バイトの窓を `0x10000200` に配置します。
3. `sample_valid` が立つたびに `sample` の下位16ビットを左、上位16ビットを右として同時に受け取ります。左右とも符号付きです。受け取りを待たせる機能はありません。I²SやHDMIへの出力とクロック境界の処理は接続先で用意します。

## ファームウェアを作る

`make game` は[音源エンジン](src/game_audio.c)と[楽曲・音色・効果音のバンク](bench/game/bank.c)を
組み合わせ、14,144バイトの **`build/game/game.bin`** を生成します。

[ホストCの例](examples/minimal/player.c)はCPUを停止してイメージを転送し、
残りのRAMをゼロで埋め、異常がないことを確認して起動します。
初期音量は224で、`SV_PLAY | 0`（`0x01000000`）を送るまで無音です。
`SV_STOP` はBGMだけを停止します。CONTROLに0、1の順で書くと、
バンクを保持したまま演奏状態と効果音を初期化して再起動します。

- [ゲーム用の6命令と引数](docs/game-audio.md#ホストからの制御)
- [RISC-V ELF32からの音源RAM復元と世代・容量・CRC検査](docs/image.md)（`make lm`, `make images` と `make image-test`）
- [ホストAPI](src/soundv_host.h)と[異常時の復旧](rtl/README.ja.md#ホストからの復旧)
- [独自ファームウェアの開発](examples/minimal/README.ja.md#独自ファームウェア)

### 32 KiB Small DSP用のD2音源

FFmpegを用意して `make d2-preview` を実行すると、[PC試聴用WAV・参照PCM・バンク容量とハッシュ](docs/d2-preview.md)を生成できます。

`make lm` と `make d2-test` で[D2音源](docs/d2.md)を検証できます。
`make d2-audit` で[PCM一致・ループ負荷・FIFO残量・効果音遅延](docs/d2-audit.md)を測定します。
`make d2-matrix` でIndexed Loadと命令の並べ替えの効果を個別に測定できます。
再生制御とFIFO満杯時の扱いは[D2コマンドAPI](docs/d2-commands.md)を参照してください。
FM 6声、PCMドラム4種、優先度付き効果音4系統、左右で戻り量が異なるディレイを備えます。
標準の検査用バンクにはテスト信号を収録しています。手元のD2バンクは
`make d2 D2_BANK=/path/to/input.bank` で組み込めます。
`make d2-multi-test` で[複数曲の切り替えとパターン共有](docs/d2-multi.md)を検証できます。
`make d2-scene-test` で[拍・小節同期、ジングル、レイヤーとフェード](docs/d2-commands.md#clock-and-replacement-rules)を検証できます。
以下の音源仕様は従来のゲームデモ用です。

## 音源仕様

標準のゲーム音源は16 KiBのRAMをコード、サンプル、状態、スタックで共有します。
音源の種類と発音数はファームウェアで決まります。[評価用ファームウェア](src/synth.c)では以下を同時に処理します。

| 音源 | 評価用の構成 |
|---|---|
| PCM | 8声で正弦波テーブルを共有 |
| PSG | 矩形波3声とノイズ1系統 |
| FM | 2オペレータ方式で2声 |
| ADPCM | 独自4ビットデコーダ |
| エフェクト | 1次ローパスフィルタとゲイン変調 |

再生中はLMがホストからの命令を読み、合成した音声をPCM FIFOに書き込みます。
タイマーが48 kHzでFIFOから取り出します。端子とレジスタは[RTLガイド](rtl/README.ja.md)を参照してください。

## 性能と面積

**27 MHzのゲーム用音源**では、[両曲のループ境界を通過するRTL試験](docs/regression.md#full-game-loops-at-27-mhz-7)で
**5,072,893フレーム**がC参照版と一致し、欠損は0件でした。再生開始後のFIFO残量は最小で8フレーム中4フレームです。

**50 MHzの評価用音源**はゲーム用とは別のファームウェアです。
全音源とエフェクトの同時処理は27 MHzの予算（562.5サイクル/フレーム）を平均で超えます。

| 処理内容 | 平均サイクル/フレーム | 最大 | 50 MHz換算の負荷 |
|---|---:|---:|---:|
| PCM 8声 | 323.00 | 323 | 31.0% |
| PCM＋PSG＋FM | 495.62 | 505 | 47.6% |
| 全音源＋エフェクト | 585.33 | 597 | 56.2% |

`make audio-test` でタイマー待ちを除き、Verilator上で各構成1,023区間を計測しました。
負荷は48 kHz出力時の平均処理量から計算しています。

**GW5AST-138 Rev C** では、D2用の32 KiB Small DSPを含む4構成を27 MHzで比較しました。
[配置配線結果と統合手順](bench/gowin/README.md)に制約・警告と配布用ZIPの検査方法をまとめています。

**GW1N向け合成**にはCPUとSoundVの周辺回路を含みます。

| 版 | タイマー設定 | LUT1–4 | FF | ALU | MULT18X18 | RAM16SDP4 | SP |
|---|---|---:|---:|---:|---:|---:|---:|
| v0.1.1 | 27 MHz | 4,046 | 1,867 | 441 | 4 | 73 | 8 |
| v0.1.1 | 50 MHz | 4,242 | 1,866 | 439 | 4 | 73 | 8 |

分割ソースと単一ファイルで同じ結果です。
周波数はタイマーの設定値です。このGW1N向け合成では配置配線、タイミング、実機再生は未検証です。
[合成結果](docs/regression.md#gw1n-synthesis)を再現するには、27 MHzは `make audio-area CLOCK_KHZ=27000`、
50 MHzは `make audio-area` を使います。暫定目標の2,000 LUT、Tang Nano 9K対応、
専用PCM回路との比較、P拡張は[今後の課題](docs/roadmap.md)です。

**組み込み実績**　TangConsole 138K C上で、ScreenV（非公開）の旧試作版に組み込み、Starfall PassのBGMと効果音を再生しました。[HDMI録音のノイズと測定結果](docs/hdmi-capture.md)も記録しています。

## 検証

ホスト用とシミュレーション用のツールを準備した後で実行します。

```sh
sudo apt-get install -y iverilog
make lm
make release-test
```

C参照版、ファームウェア、ローダー、単体RTL、起動と復旧、ホスト接続例を検証します。
個別試験は `make check`、`make loader-test`、`make boot-test`、`make game-test` です。
長時間再生と合成後RAMの試験は[回帰試験ガイド](docs/regression.md)に記載しています。

## リポジトリの構成

- `rtl/` に合成用の音源本体と LM 接続部があります。
- `src/` に音源ファームウェアとホストAPI、`tests/` に回帰試験を置いています。
- `bench/` に評価環境、デモとボード用ツール、`docs/` に[仕様](docs/specification.md)と実測記録があります。
- `build/` はローカルの生成物と実機収録の保存先です。Gitには含めません。

SoundV のライセンスは [Apache-2.0](LICENSE) です。
[外部依存と素材の出典（英語）](THIRD_PARTY.md)と[評価・ボード用の追加依存（英語）](bench/README.md)を参照してください。
