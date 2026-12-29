# SoundV

[English](README.md) · 日本語

小規模FPGA向けのプログラマブル音源です。Goma LM 上の固定小数点プログラムで
PCM、PSG、FM、ADPCMやエフェクトを処理します。ホストから16 KiBのRAMへ
ファームウェアを転送すれば、FPGAを再合成せずに音源を交換できます。

| 目的 | 手順 |
|---|---|
| PCで試聴 | [CとPythonでWAV生成](#pcで試聴する) |
| game.binを組み込む | [最小RTLとCで左右PCMを取得](examples/minimal/README.ja.md) |
| 独自ファームウェアを開発 | [音源CPUのメモリマップと生成ループ](examples/minimal/README.ja.md#独自ファームウェア) |
| 回帰試験 | [PR用・リリース前試験](docs/regression.md) |

## 音源仕様

| 項目 | SoundV |
|---|---|
| 出力 | 48 kHz ステレオ、左右各16ビット符号付きPCM |
| プロセッサ | Goma LM RV32I_Zmmul |
| メモリ | 16 KiBをファームウェア、波形データ、状態、スタックで共有 |
| PCM | 8声。評価時は正弦波テーブルを共有 |
| PSG・FM | 矩形波3声、ノイズ1系統、2オペレータFM 2声 |
| ADPCM・エフェクト | 独自4ビット復号、1次ローパス、ゲイン変調 |

[評価用ファームウェア](src/synth.c) では上記の音源とエフェクトを同時に処理します。
発音数はファームウェア、データ、動作クロックによって変わります。

## ブロック図

```mermaid
flowchart LR
    host["Host CPU / loader"]
    subgraph sv["SoundV"]
        ram["16 KiB RAM"]
        cmd["Command FIFO<br/>4 words"]
        cpu["Goma LM<br/>RV32I_Zmmul"]
        pcm["Stereo PCM FIFO<br/>8 frames"]
        timer["48 kHz timer"]
        ram <--> cpu
        cmd --> cpu
        cpu --> pcm
        timer --> pcm
    end
    host -->|Firmware| ram
    host -->|Commands| cmd
    pcm -->|PCM + valid| out["External HDMI / I²S"]
```

ホストはCPU停止中にファームウェアを転送します。再生中はCPUがコマンドを読み、
ソフトウェアで合成・ミックスした音声をPCM FIFOに書き込みます。
タイマーが出力タイミングを制御します。端子とレジスタは [RTLガイド](rtl/README.ja.md) を参照してください。

## レンダリング性能

| 処理内容 | 平均サイクル/フレーム | 観測最大値 | 50 MHz換算の平均負荷 |
|---|---:|---:|---:|
| PCM 8声 | 323.00 | 323 | 31.0% |
| PCM＋PSG＋FM | 495.62 | 505 | 47.6% |
| 全音源＋エフェクト | 585.33 | 597 | 56.2% |

表は [Goma LM v0.1.0のLM Small](https://github.com/adachi6k/goma-lm/tree/v0.1.0/target/small) を使用した結果です。
`make audio-test` でタイマー待ちを除き、Verilator上で各構成1,023区間を計測しました。
負荷は48 kHz、50 MHzを仮定した計算値です。27 MHzでの予算は
**562.5サイクル/フレーム**で、全音源同時処理の平均を下回ります。
実機デモは [ゲーム用ファームウェア](src/game_audio.c) を使い、
27 MHzのRTL試験で35,552フレームがC参照版と一致しました。

## 実機デモ

[![TangConsole 138K C のHDMI出力。Starfall Pass の峠で剣士が結晶を集める画面](docs/images/starfall-pass.png)](docs/quest.md)

[Starfall Pass](docs/quest.md) の実機キャプチャ。ScreenV が描画とゲーム進行、SoundV がBGMと効果音を担当します。

**既知の問題**　HDMIキャプチャ時にノイズが繰り返し報告されています。
発生箇所は未特定です。また、録音はほぼモノラルです。
[測定結果と切り分け手順（英語）](docs/hdmi-capture.md) を参照してください。

## PCで試聴する

Ubuntu 24.04、GNU Make 4.3、GCC 13、Python 3.12 で検証しています。
この手順はFPGAやLM、ScreenVのチェックアウトを必要としません。

```sh
sudo apt-get update
sudo apt-get install -y build-essential python3
make check
make game-demo
```

**`build/game/demo.wav`** を再生してください。18.9秒のステレオ音声で、
剣の効果音、音色変更、フェード、峠から港への曲の切替を順に試せます。
このWAVはホストCによる生成音です。制御の順序は [demo.c](bench/game/demo.c) で変更できます。
`make check` はミキサー、複合音源、ゲーム制御、バンク形式をテストします。

## FPGA に組み込む

**SoundV本体の外部RTL依存はGoma LM v0.1.0だけです。** 公式のLM Smallを直接使用します。 LMのサブモジュール初期化は不要です。
比較用ベンチマークや実機デモの依存関係は [用途別の一覧](THIRD_PARTY.ja.md) を参照してください。

[LM とツールの準備](docs/build.md) 後、次のコマンドで [SoundV 本体](rtl/README.ja.md) を試験し、
27 MHz 向けの単一ファイル `build/rtl/soundv.v` を生成できます。

```sh
make lm
make rtl-test
make rtl-export CLOCK_KHZ=27000
```

起動前のfault確認と異常時の復旧手順は [ホストからの復旧](rtl/README.ja.md#ホストからの復旧) を参照してください。

## ファームウェアを作る

```sh
sudo apt-get install -y gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf iverilog
make game
make loader-test
```

`build/game/game.bin` は RV32I_Zmmul 用の14,144バイトのイメージです。
[音源コード](src/game_audio.c) と [楽曲・音色・効果音のバンク](bench/game/bank.c) を
別々にビルドして結合します。実機転送は自動では行いません。

正常なゲームイメージがRAMにある場合、CONTROLに0、1の順で書くと、
バンクを保持したままBSSを初期化し、音量224で無音起動します。
PLAY（`0x01000000`）で曲の先頭から発音します。`SV_STOP` はBGMのみを停止します。
LMとVerilatorがあれば `make boot-test` で27 MHzの公開端子を検証できます。

| やりたいこと | 手順・成果 |
|---|---|
| ゲームからBGMや効果音を制御する | [Phase 1 のコマンド仕様](docs/game-audio.md)・[C API](src/game_audio.h) |
| TangConsole 138K C で音源を交換する | [JTAG ローダー](docs/loader.md) |
| ScreenV と組み合わせる | [Phase 2 の実機デモ Starfall Pass](docs/quest.md)・[協調シミュレーション](docs/screenv-audio.md) |
| 楽曲を試聴する | [蒼天の稜線](docs/ridge.md)・[FM Recital](docs/recital.md) |
| RTL、性能、面積を再測定する | [ツールとビルド手順](docs/build.md)・[測定条件](docs/architecture.md)・[小面積版](docs/compact-lm.md) |

## 単体配布用ZIP

RTL・ファームウェア用ツールと `unzip` を導入し、変更のないGitチェックアウトで
`make package` を実行すると、現在のコミットから `build/soundv-27mhz.zip` を生成します。
[同梱手順書](docs/standalone.md) に従い、展開先で `make check` を実行してください。
Make、GCC、Verilatorだけで試験できます。LMやScreenVの取得は不要です。

## 実証範囲

TangConsole 138K C で画面と音声のHDMI出力、再合成なしの音源交換、
ゲーム操作とBGM・効果音の連動を確認しました。録音経路での左右分離は未確認です。
実機版は外部のScreenV配布版とGowinのツールに依存します。

GW1N向けの周辺込み合成は Goma LM v0.1.0、27 MHz 設定で元の SystemVerilog が
**4,046 LUT**、配布用 `soundv.v` が **4,353 LUT** です。いずれも RAM16SDP4 は73個、
SP は8個、MULT18X18 は4個です。50 MHz 設定の元 RTL は4,242 LUTです。
`make export-area` で[27 MHz の比較](docs/regression.md#source-and-exported-verilog-area)を再現できます。
138K実機結果は従来の試作版によるものです。
暫定目標の2,000 LUTには未達です。
Tang Nano 9K、専用RTLとの面積効率比較、P拡張は[長期課題](docs/roadmap.md)です。

## リポジトリの構成

- `rtl/` に合成用の音源本体と LM 接続部があります。
- `src/` に音源ファームウェアとホストAPI、`tests/` に回帰試験を置いています。
- `bench/` に評価環境、デモとボード用ツール、`docs/` に[仕様](docs/specification.md)と実測記録があります。
- `build/` はローカルの生成物と実機収録の保存先です。Gitには含めません。

SoundV のライセンスは [Apache-2.0](LICENSE) です。依存するRTLや楽譜の出典と
実機版の配布上の注意は [THIRD_PARTY.ja.md](THIRD_PARTY.ja.md) を参照してください。
