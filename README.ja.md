# SoundV

[English](README.md) · 日本語

小規模FPGA向けのプログラマブル音源です。Goma LM 上の固定小数点プログラムで
PCM、PSG、FM、ADPCMやエフェクトを処理します。ホストから16 KiBのRAMへ
ファームウェアを転送すれば、FPGAを再合成せずに音源を交換できます。

[![TangConsole 138K C のHDMI出力。Starfall Pass の峠で剣士が結晶を集める画面](docs/images/starfall-pass.png)](docs/quest.md)

[Starfall Pass](docs/quest.md) の実機キャプチャ。ScreenV が描画とゲーム進行、SoundV がBGMと効果音を担当します。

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

[LM とツールの準備](docs/build.md) 後、次のコマンドで [SoundV 本体](rtl/README.ja.md) を試験し、
27 MHz 向けの単一ファイル `build/rtl/soundv.v` を生成できます。

```sh
make rtl-test
make rtl-export CLOCK_KHZ=27000
```

## ファームウェアを作る

```sh
sudo apt-get install -y gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf iverilog
make game
make loader-test
```

`build/game/game.bin` は RV32I_Zmmul 用の14,144バイトのイメージです。
[音源コード](src/game_audio.c) と [楽曲・音色・効果音のバンク](bench/game/bank.c) を
別々にビルドして結合します。実機転送は自動では行いません。

| やりたいこと | 手順・成果 |
|---|---|
| ゲームからBGMや効果音を制御する | [Phase 1 のコマンド仕様](docs/game-audio.md)・[C API](src/game_audio.h) |
| TangConsole 138K C で音源を交換する | [JTAG ローダー](docs/loader.md) |
| ScreenV と組み合わせる | [Phase 2 の実機デモ Starfall Pass](docs/quest.md)・[協調シミュレーション](docs/screenv-audio.md) |
| 楽曲を試聴する | [蒼天の稜線](docs/ridge.md)・[FM Recital](docs/recital.md) |
| RTL、性能、面積を再測定する | [ツールとビルド手順](docs/build.md)・[測定条件](docs/architecture.md)・[小面積版](docs/compact-lm.md) |

## 実証範囲

TangConsole 138K C で画面と音声のHDMI出力、再合成なしの音源交換、
ゲーム操作とBGM・効果音の連動を確認しました。録音経路での左右分離は未確認です。
実機版は外部のScreenV配布版とGowinのツールに依存します。

GW1N向けの合成では周辺込み試作版が4,098 LUTで、暫定目標の2,000 LUTには未達です。
Tang Nano 9K、専用RTLとの面積効率比較、P拡張は[長期課題](docs/roadmap.md)です。

## リポジトリの構成

- `rtl/` に合成用の音源本体と LM 接続部があります。
- `src/` に音源ファームウェアとホストAPI、`tests/` に回帰試験を置いています。
- `bench/` に評価環境、デモとボード用ツール、`docs/` に[仕様](docs/specification.md)と実測記録があります。
- `build/` はローカルの生成物と実機収録の保存先です。Gitには含めません。

SoundV のライセンスは [Apache-2.0](LICENSE) です。依存するRTLや楽譜の出典と
実機版の配布上の注意は [THIRD_PARTY.md](THIRD_PARTY.md) を参照してください。
