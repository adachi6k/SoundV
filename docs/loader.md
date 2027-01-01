# SoundV 138K のファームウェア転送

> 以下は16 KiB専用のER2ローダー。32 KiBの標準イメージは転送できない。標準音源には[ホストポート](../rtl/README.ja.md)で8,192語を転送する。 新規導入は[標準音源ガイド](standard.md)を参照。

FPGA を一度構成した後、PC から SoundV の 16 KiB RAM に RV32I_Zmmul の生バイナリを転送する。音源の切り替え時には CPU を停止し、新しいコードの先頭から起動する。前の演奏状態は失われる。RAM を二重化していないため無停止での切り替えはできない。

## 準備

[演奏版のビルド環境](recital.md)に加え、LM の MIT ライセンスの `target/fpga_common/jtag/GW_JTAG.sv` と `gowin_jtag_shim.sv` を使用する。既定の LM は `make lm` で用意する `build/goma-lm`。基板ファイルの指定は [show 版](console138k.md#診断版の再現手順)と同じ。外部ソースは読み取り専用で参照する。

```sh
export CONSOLE_BOARD=/path/to/ScreenV/fpga/console138k
make loader-test
make loader-138k
(cd build/loader && sha256sum -c SHA256SUMS)
```

対象は GW5AST-LV138PG484AC1/I0、版 C。Gowin Programmer の SRAM Program で `build/loader/soundv-console138k-C.fs` を一度転送する。Flash は不要。起動時の RAM は空で、音声は無音。HDMI ポート 0 に接続した画面の LOAD FIRMWARE 行で待機する。電源を切るとビットストリームと RAM の両方が失われる。

## PC からの操作

Windows の Python 3.12 と FTDI D2XX を使用する。追加の Python パッケージは不要。Programmer と OpenOCD を閉じ、FTDI のチャンネル A のシリアル番号を指定する。PowerShell で SoundV ルートから実行する。

```powershell
$serial = '<FTDI channel A serial>'
$tool = 'bench/loader/soundv_load.py'
python $tool --serial $serial
python $tool --serial $serial build/screen/combo.bin --command 1
python $tool --serial $serial --command 4
python $tool --serial $serial build/music/music.bin --recital
```

最初の Python コマンドで状態を照会する。次に複合音源をロードして PCM を再生し、RAM はそのまま FM に切り替え、最後に演奏版へ入れ替える。複合音源はコマンドを待つ。1 は PCM、2 は PSG、4 は FM、7 は MIX、8 は ADPCM。コマンドはファームウェアが解釈する。ファイルとコマンドを省略すると照会だけを行う。

`--recital` は既存の演奏版専用の曲名と鍵盤表示を有効にする。一般のバイナリはこの指定を外す。任意の曲に対応した鍵盤データや新しい文字の転送には未対応。画面の左右メーターは実際の PCM に追従する。

## ロード契約

- 信頼できる開発機器で使用する。JTAG ポートから実行コードを書き換えられる。ユーザー認証はない。
- エントリは 0x80000000。リトルエンディアンの生バイナリを 1～16,384 バイト受け付ける。スタック、データ、BSS もこの RAM 内に収める。例は `bench/start.S` と `bench/link.ld`。ELF は objcopy でバイナリ化する。
- PC 側は IDCODE、構成状態、SoundV の識別子を確認する。通常の転送は 128 ワードごとに受信数を照合する。最後のワードはゼロでパディングし、送信済みバイト列の CRC32 を検査する。これは転送の検査であり、RAM の読み戻し検査ではない。
- 再転送は停止からやり直す。CRC エラーでは起動しない。転送が切れた場合は同じコマンドを再実行する。前の内容への自動復帰はない。

## 通信仕様

Gowin の USER2（IR 0x43）を使用。LM の DMI 実装で使われる TDI 立ち下がり取り込みと 1 ビットの位置補正を使用し、専用の 41 クロック DR スキャンを送る。下位ビットからデータ 32 ビット、操作 8 ビット、末尾に 0 を 1 ビット。TCK はツールで 500 kHz に設定。1 スキャンの間は入力を保持し、通知トグルを 27 MHz 域で同期する。返答は 2 回の一致を確認する。STA の TCK は 20 MHz 制約で、クロック間は非同期。ホストの転送速度を上げる場合は CDC と CRC 計算の待ち時間を再評価する。

| 操作 | データ | 動作 |
|---|---|---|
| 0x00 | 0 | 照会 |
| 0x51 | 0x53564C31 | 停止、転送開始、エラー解除 |
| 0x52 | 32 ビット | ロードポートへ書き込み |
| 0x53 | CRC32 | 検査後に残りの RAM をゼロクリア |
| 0x54 | 0 または 1 | 通常表示または演奏版表示を選択して起動 |
| 0x55 | 32 ビット | コマンド FIFO への投入要求 |

返答のビット 39～24 は 0x5356、23～11 は書き込みワード数（クリア分を含む）、10～8 は状態、7～4 は表示モード、3～0 は SoundV の異常・再生中・コマンド満杯・実行中。コマンドの実行完了を返す仕組みはない。ScreenV の OpenOCD 向け DMI とは別のプロトコルであり、同一 TAP を同時使用しない。

## 2026-12-28 の測定

Tang Console 138K C、Gowin V1.9.11.03 Education。ローダー版の SHA256 は `bdb18f58887eeb9c508dfa5413c22c76f8838e8d7b8fa5f6e6e0edc140b159d7`。基板の SRAM への構成転送は 1 回。STATUS 0x00026230、USERCODE 0x844B を確認した。

| 構成 | Logic | Register | BSRAM | DSP | PLL |
|---|---:|---:|---:|---:|---:|
| 演奏版 | 9,416 | 4,150 | 11 | 4.5 | 3 |
| ローダー版 | 8,084 | 4,543 | 11 | 4.5 | 3 |

映像込みの配置配線結果。起動用の LUT ROM の削除、画面変更、JTAG の追加を合わせた差であり、ローダー単体の面積ではない。最小 setup +1.202 ns、hold +0.192 ns。V22 の PR1014 警告は継続。

| PC からの操作 | 転送量 | CRC32 | 初回の経過秒 |
|---|---:|---|---:|
| combo.bin とコマンド 1 | 2,032 B | 533432DE | 0.80 |
| コマンド 4 のみ | 0 B のコード | ― | 0.58 |
| music.bin と演奏表示 | 4,372 B | 3AC100AA | 1.04 |

Windows 側でプロセス起動から終了までを測定した。FTDI の初期化、確認待ち 0.2 秒などを含む。全操作で USERCODE は 0x844B、終了時の音源状態は 0x5（実行中かつ再生中、異常なし）。実機試験のバイナリは `build/screen/combo.bin` と `build/music/music.bin`。最初の同時収録は Windows カメラの起動中で入力を開けなかった。

`make loader-test` は Icarus Verilog でスキャン長、CRC 異常と起動禁止、末尾クリア、再起動、コマンド、16 KiB 境界と書き過ぎを試験する。Python 側は MPSSE パケット、ファイル形式、模擬転送を検査する。実機の CRC 異常注入試験は行っていない。

### HDMI 音声の再試験

Windows カメラは閉じず、USB Digital Audio から 48 kHz、PCM16、2 ch で録音した。演奏版から複合音源へ再転送し、コマンド 1 の後に 4 を送り、再び演奏版へ戻した。所要時間は順に 1.00 秒、0.82 秒、1.19 秒。最後の状態照会でも USERCODE 0x844B、mode 1、flags 0x5。

- `build/loader/combo/live.wav` は 5 秒。FM へ切り替えた後の 240,000 組を収録。左右平均のスペクトルを C 参照版と照合し、1 秒ずつ 5 区間のコサイン類似度はすべて小数 3 桁で 1.000。
- `build/loader/recital/live.wav` は 46 秒。左右平均を参照演奏に合わせて、メヌエット 54 区間とラグ 31 区間のスペクトルを 0.5 秒ずつ比較した。類似度中央値はともに小数 3 桁で 1.000。録音の左右差 RMS は 0.7 で、ステレオ分離は未確認。映像は今回のローダー版では収録していない。

```sh
python3 bench/loader/check_combo.py
python3 bench/music/capture_check.py build/loader/recital --audio-only
```
