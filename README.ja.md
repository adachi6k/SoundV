# SoundV

[English](README.md) · [v0.2.0 一式 (ZIP)](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv-v0.2.0.zip) · [デモ動画](docs/audio/demo.mp4?raw=true) · [音声のみ](docs/audio/demo.mp3?raw=true) · [FPGAへの接続](#fpgaへの接続) · [Apache-2.0](LICENSE)

<img align="right" width="124" src="docs/images/soundv-mascot.png" alt="ヘッドホンを着けたGoma">

**SoundVはFPGA向けのプログラマブルなゲーム音源です。** 戦闘が始まったら次の小節で曲を切り替え、勝利のジングルが終わったら元の曲の続きに戻れます。ゲーム側が短いコマンドを送ると、内蔵のRISC-Vプロセッサが演奏と効果音をリアルタイムに合成します。

**48 kHz・符号付き16 bitステレオ・共有RAM 32 KiB・27 MHzでの動作例**

https://github.com/user-attachments/assets/72c28f70-0826-4307-b350-363586c2e837

**21秒のデモです。プレーヤーのミュートを解除してお聴きください。**

[ミキサー表示付き動画](docs/audio/demo.mp4?raw=true) · [MP3](docs/audio/demo.mp3?raw=true) · [曲とイベントの解説](docs/standard-demo.md)

**2.7秒**で地下に入り、直後の効果音が左右に反響します。**8.9秒**で地上へ戻り、**9.6秒**でボスの爆発音が鳴ります。

**7.125秒**でリード・ベース・ドラムだけになり、**12秒**で小節に合わせて街の曲に切り替わります。**14.4秒**からジングルが入り、**15.9秒**で街の曲に復帰します。音声はC参照版で合成し、画面はそのミキサーの状態を表示しています。

## 標準音源でできること

| 機能 | 能力と動作 |
|---|---|
| メロディーと伴奏 | 6声すべてで位相変調を使い、ステレオ波形テーブル、音量包絡、デチューンした補助音2つを組み合わせます。 |
| リズム | 24 kHzのPCMドラム4種。キック、スネア、ハイハット、クラッシュ。 |
| 効果音 | 20音色、優先度付き4系統。連射中にも警告音を鳴らせます。 |
| 曲とシーン | 曲・シーン・ジングルで最大8枠を共有。全体で8行のパターンを最大58種、演奏順の指定を合計256個まで使えます。 |
| 演奏制御 | 即時・次拍・次小節での切り替え、6声とドラム2組の個別オン／オフ、フェード、ジングルからの復帰。BGMの一時停止中も効果音が続きます。 |
| 空間表現 | 地上と地下を演奏中に切り替えられます。地下では曲と効果音が左に64 ms、右に85.3 ms遅れて反響します。 |

デモの2曲とジングルは56パターンに収まります。同期切り替えの予約は1件です。[コマンド仕様](docs/d2-commands.md)・[合成処理](docs/d2.md)・[楽曲データの上限](docs/d2-multi.md)

## PCで試聴する

リトルエンディアンのUbuntu 24.04を想定しています。作業パスに空白を含めないでください。試聴にFPGAや外部RTLは不要です。

```sh
sudo apt-get update
sudo apt-get install -y git build-essential python3
git clone https://github.com/adachi6k/SoundV.git
cd SoundV
make demo
```

**`build/standard/mix.wav`** が効果音込み、同じフォルダの `bgm.wav` が音楽のみです。引数なしの `make` でも生成できます。[動画とMP3の再生成手順](docs/standard-demo.md#recreate-the-monitor-and-listening-copies)も用意しています。

## FPGAへの接続

![ホストから共有RAM・Small DSP・PCM出力まで](docs/images/soundv.svg)

[SoundV v0.2.0 一式 (ZIP)](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv-v0.2.0.zip)には、単一ファイルのRTL、標準音源、ホスト用Cヘッダー、接続資料が入っています。RTLは [`soundv.sv`](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv.sv) だけを合成します。CPU停止中に [`soundv.bin`](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv.bin) をホストから転送し、CPUを起動してください。検査・配布用の [`soundv.elf`](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/soundv.elf) と [SHA256SUMS](https://github.com/adachi6k/SoundV/releases/download/v0.2.0/SHA256SUMS) も[リリースページ](https://github.com/adachi6k/SoundV/releases/tag/v0.2.0)から取得できます。

**v0.1.xからの移行**にはFPGAの再合成とホスト側の更新が必要です。[移行ガイド](docs/migration.md)でRAM容量とコマンドの変更点を確認してください。

既定は[Goma LM v0.2.1](https://github.com/adachi6k/goma-lm/tree/v0.2.1/target/small)の2ポート**Small DSP**です。外部RTL依存はこのCPUだけです。32 KiBにコード・状態・25,624バイトのバンク・スタックを収めます。独自ファームウェア向けの[CPU・RAM設定](rtl/README.ja.md)もあります。

以下はソースから音源を再生成する場合の手順です。

```sh
sudo apt-get install -y verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
make lm
make standard-image
make standard-example-test
```

1. [分割ソース](rtl/README.ja.md)か下記の単一ファイルを選びます。27 MHzなら `soundv #(.CLOCK_KHZ(27000))` とします。実際の入力周波数をkHzで指定してください。既定値は50000です。
2. 配布には[`build/standard/soundv.elf`](docs/image.md)を使います。CPU停止中に **`build/standard/soundv.bin`** をホストポートから転送し、CPUを起動します。同じハードウェア構成に対応する音源と曲はFPGAの再合成なしで交換できます。
3. [C API](src/soundv.h)から `SV_OP_PLAY` を送ります。[最小接続例](examples/minimal/README.ja.md)で転送、再生、シーン選択、再送、異常時の復旧を確認できます。
4. `sample_valid` ごとに下位16 bitの左音声と上位16 bitの右音声を受け取ります。出力を待たせる機能はありません。I²SやHDMIなどへの接続とクロック境界の処理は利用側で用意します。

### 単一ファイル版

上記の準備後、Ubuntu 24.04 x86-64でMorty 0.9.0を使います。

```sh
sudo apt-get install -y curl
mkdir -p build
curl -fL https://github.com/pulp-platform/morty/releases/download/v0.9.0/morty-ubuntu.22.04-x86_64.tar.gz -o build/morty.tar.gz
echo 'fc4665d329ec18b106825dfbb1d0ccf600d1d052508ba33cec89709448fbb32b  build/morty.tar.gz' | sha256sum -c -
tar -xzf build/morty.tar.gz -C build morty
export MORTY="$PWD/build/morty"
make package standard-package-example-test
```

合成にはCPUを含む **`build/release/soundv.sv`** だけを追加します。内部名には接頭辞が付きます。音源の転送は別途必要です。[標準音源の統合手順](docs/standard.md)

## ゲームに合わせた音源の選択（将来構想）

同じFPGA構成でも、CPUとRAMに適合する音源ファームは停止中に入れ替えられます。演奏中の曲・楽器・[地上と地下の切り替え](docs/d2-commands.md#room-control)は標準音源だけで行えます。将来はFMの発音数、サンプル楽器、空間表現など、ゲームごとに重視する機能を選べる専用ファームを検討しています。[用途別ファームの計画](docs/roadmap.md#profiles)は構想段階で、交換中は再生が途切れます。

## 性能と面積

27 MHzのRTLシミュレーションで、21秒のデモ全編 **1,008,000ステレオフレーム** がC参照版と一致しました。FIFO待ちを除く平均は **392.046クロック** で、1フレームの予算562.5クロックの約70%です。最大は1,210クロックで、通常再生時のアンダーランは0件でした。

デモ用バンクを使った[12,000フレームの負荷試験](docs/standard.md#what-is-measured)で、待ちを除いた平均は**454.163**、最大1,304、予算超過は最長連続3フレームでした。通常再生で読み出し直前のFIFO残量は**8段中最低5段**、警告音の書き込みからPCM出力までは191.222 µsでした。

[GW5AST-138 Rev Cの配置配線](bench/gowin/README.md)では計測回路込みで**5,374 Logic、20 BSRAM、4 DSP**です。27 MHzで解析対象のSetup・Hold違反は0件です。一般配線クロックの警告と外部I/Oタイミングは組み込み先で確認してください。音声の測定値はRTLシミュレーションによるものです。

## 検証

上記のツールを導入後、リポジトリ直下で実行します。GNU Make 4.3、GCC 13、Python 3.12、RISC-V GCC 13.2、Verilator 5.020で検証しています。

```sh
sudo apt-get install -y iverilog ffmpeg
make check demo
make d2-preview-test
make release-test package-test standard-package-example-test
```

デモ全編と両曲のループ境界をRTLで比較するには `make standard-long-test` を使います。[回帰試験](docs/regression.md)・[設計方針](docs/vision.ja.md)・[依存先と素材](THIRD_PARTY.md)・[開発計画](docs/roadmap.md)
