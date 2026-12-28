# SoundV RTL の組み込み

[English](README.md) · 日本語

トップは [soundv.sv](soundv.sv) の `soundv`。Goma LM の小面積構成
`small4`、16 KiB RAM、コマンド FIFO、PCM FIFO、48 kHz タイマーを含む。
HDMI、I2S、クロック境界の処理は接続先で用意する。

## 単独ビルド

[ツールと LM の準備](../docs/build.md) に従い、Goma LM の
`e6b08e2d8c3649cf53d6c80e40653d187ee7a7d1` を用意する。
外部RTLはGoma LMだけで、サブモジュールの初期化は不要。次の手順には SoundV の
`rtl/` ディレクトリだけをコピーして使える。パスには空白を含めない。

```sh
export LM=/path/to/LM
bash rtl/files.sh build/rtl
verilator --lint-only --top soundv -f build/rtl/soundv.f
CLOCK_KHZ=27000 bash rtl/export.sh build/rtl
```

- `files.sh` は Verilator 用の絶対パス一覧を生成する。作業場所を移したら再生成する。
  LM 未指定時は `../LM` を優先し、存在しない場合は既存の `../ScreenV/external/LM` を利用できる。
  既定版の LM は [変換スクリプト](lm/zmmul.py) で出力先の `small4/` に差分を生成する。
  [LM #486](https://github.com/adachi6k/LM/pull/486) では SoundV の
  `small4` は `target/small/direct.sv`（LM Small）を優先する。
  トップのパラメータで Zmmul を選び、9K の標準ファイル一覧を使う。
  旧パス `target/local_zmmul/direct.sv` にも対応し、`b5e3e37` では
  従来通り2ファイルを差し替える。
- `export.sh` は slang 付き Yosys と Yosys を使う。生成した
  `build/rtl/soundv.v` はクロック設定済みで、この1ファイルだけをホスト側に追加できる。
  別の LM を含む設計でもモジュール名が衝突しない。生成物の扱いは
  [外部依存とライセンス](../THIRD_PARTY.ja.md) を参照。
- SystemVerilog を直接使う場合はパラメータ `CLOCK_KHZ` に入力クロックの周波数を
  kHz 単位で設定する。既定は `50000`、TangConsole 138K のデモは `27000`。
  48 kHz に間に合うかはファームウェアの処理量にも依存する。

## 接続と起動

全端子は `clk` の立ち上がりに同期する。`rst` は High でリセット。
ホストは書き込みごとに `host_we` を1サイクル有効にし、バイトオフセットを
`host_addr[4:0]`、書き込み値を `host_wdata[31:0]` に与える。
上位アドレスのデコードと読み出しの選択はホスト側で行う。

| オフセット | 方向 | 用途 |
|---|---|---|
| `0x00` | 書込 | bit 0 が 0 で停止、1 で起動。どちらも FIFO、転送位置、fault をクリア |
| `0x04` | 読出 | ホスト側で `status[31:0]` を接続。下位から run、コマンド満杯、playing、fault |
| `0x08` | 書込 | run 中かつ満杯でないときにコマンドを1語投入。深さ4語 |
| `0x0c` | 書込 | 停止中に RAM 内の転送位置を指定。4バイト境界の `0x0000` ～ `0x3ffc` |
| `0x10` | 書込 | 停止中に1語転送し、転送位置を4バイト進める |

停止後、先頭からリトルエンディアンでファームウェアを転送する。
**最後の転送後、起動前に必ずstatusを読む。** bit 3が立っていれば起動せず、
処理段階・転送語数・statusを保存する。CONTROL書き込みでfaultが消えるため、
起動後だけの確認では転送異常を検出できない。正常ならCONTROLに1を書いて起動する。
RAM はリセットで消去されない。ゼロ初期化が必要な領域もホストかファームウェアで初期化する。

現行ゲーム版はCONTROL停止・起動のたびにBSSを初期化する。正常なバンクとコードは保持し、
コマンドなしでは音量224で無音を出力する。PLAY（`0x01000000`）で曲の先頭から演奏する。
他のファームウェアは独自の初期化が必要。再起動と再転送の試験は `make boot-test` で実行する。

PCM FIFO は8フレーム分で、4フレーム蓄積後に再生が始まる。
`sample_valid` が High のサイクルに `sample[15:0]` が左、`sample[31:16]` が右の
符号付き16ビット PCM となる。出力に待ち制御はない。再生中に空になると無音を出し、
fault が立つ。不正な転送やコマンドのあふれでも fault は次の制御書き込みかリセットまで残る。

[公開端子だけを使う試験](../tests/tb_soundv.sv) と
[ScreenV への接続例](../docs/screenv-audio.md) も参照。

## ホストからの復旧

[ホストAPI](../src/soundv_host.h) と [ScreenVでの使用例](../bench/screenv/audio_host.h) を参照。
書き込み元は1つとし、MMIOのアクセス順序を保証する。既存の `sv_try_send` の戻り値は従来どおり。
`sv_send` は停止中なら `SV_STOPPED`、再試行なしで満杯なら `SV_FULL`、
障害なら `SV_FAULT`、再試行を使い切ると `SV_TIMEOUT` を返す。
各待機は最初の読み取りと指定回数の再確認まで。バス自体が応答しない場合は別途タイムアウトが必要。

1. 異常時はCONTROLに書く前に `sv_report` を保存する。例えば4,097語目の書き込み後に
   `sv_start_uploaded` を呼ぶと、段階 `SV_UPLOAD`、語数4097、status `0x8`、結果 `SV_FAULT` を返す。
2. クロックとMMIOが正常なら外部割り込みや基板リセットは不要。転送失敗、PCM欠損、無応答時は
   `sv_load` で停止し、正常なイメージを末尾ゼロ埋めで全転送してから起動する。
   statusだけでは転送内容の正しさは保証できない。
3. ゲーム版は `sv_wait_playing` で無音出力開始を確認してから `sv_send` でPLAYを送る。
   モード指定まで出力しない評価版では先にモードを送る。復旧に一度失敗したら再度記録し、
   CONTROLに0を書いて停止し、呼び出し元にエラーを返す。

`make boot-test` で公開端子を通して各異常と正常イメージによる復旧を検証できる。
