# SoundV RTL の組み込み

[English](README.md) · 日本語

トップは [soundv.sv](soundv.sv) の `soundv`。Goma LM、16 / 32 KiB RAM、コマンド FIFO、PCM FIFO、48 kHz タイマーを含む。
HDMI、I2S、クロック境界の処理は接続先で用意する。

[標準音源](../docs/standard.md)は既定の2ポートSmall DSP・32 KiBで動作する。
`make standard-example-test` で[最小接続例](../examples/minimal/README.ja.md)を検証する。
小容量の独自プログラムには16 KiBも選択できる。

## リリース版の組み込み

[単一ファイル版](../README.md#single-file-release)は `SYNTHESIS` を定義して
インクルードを展開し、LM Smallを同梱する。SoundV用には配布版の `soundv.sv` だけを追加する。
トップ名は `soundv`、内部モジュール名とパッケージ名の接頭辞は `soundv_`。
以下のファイル一覧はソースから組み込む場合だけ使う。

## 単独ビルド

[ツールの準備](../docs/build.md) 後、`make lm` または下記の `setup.sh` で
Goma LM v0.2.1 を `build/goma-lm` に取得し、[固定SHA](lm.env) を確認する。
既存のチェックアウトを使うなら `LM` に絶対パスを指定する。版が違う場合は変更せず停止する。
ScreenV、サブモジュール、LMソースの書き換えは不要。空白のないパスに `rtl/` だけをコピーしても使える。

旧版の `build/goma-lm` は未使用のパスへ退避してから再取得し、ファイル一覧と配布ファイルを再生成する。
Gowinではレジスタファイルの `rw_check` を保持する。[Yosysでの処理](../docs/regression.md#gw1n-synthesis)は面積測定用。

```sh
bash rtl/setup.sh
bash rtl/files.sh build/rtl
verilator --lint-only --top soundv -f build/rtl/soundv.f
```

- `files.sh` は Verilator 用の絶対パス一覧を生成する。作業場所を移したら再生成する。
  公式の `target/small/rtl.f` に従い、1サイクルRAM用のLM Smallと2R1Wレジスタファイルを使う。
- `build/rtl/soundv.f` の順に SystemVerilog を登録し、`SYNTHESIS` の定義と
  LM の `src/` インクルードパスを設定する。ホスト側の LM との名前の重複に注意する。
- [接続例](../examples/minimal/top.sv) に従い、パラメータ `CLOCK_KHZ` に入力クロックの周波数を
  kHz 単位で設定する。既定は `50000`、TangConsole 138K のデモは `27000`。
  16ビットタイマーの設定範囲は48～65,536 kHz。100 MHzのホストでは別の低速クロックを供給し、クロック境界を処理する。
  タイミングと音源の処理能力は個別に検証する。27 MHzの予算は平均562.5サイクル/フレーム。再生中はアンダーランを監視する。

## CPU構成

| SoundVの設定 | 公式トップ | RAM | 命令 |
| --- | --- | --- | --- |
| `SMALL_DSP=1`（既定） | `core_dual #(.DSP(1))` | 命令・データ独立 | RV32I_Zmmul、Zba、Zicond、下記の草案命令 |
| `SMALL_DSP=0` | `core` | 1ポート共有 | RV32I_Zmmul |

[Small DSP](https://github.com/adachi6k/goma-lm/blob/v0.2.1/target/small/dsp.md) は
Zilx草案0.9のRV32全8命令（LXH、LXW、LXHU、LXSB、LXSH、LXSW、LXSBU、LXSHU）と
P草案0.61のうち5命令（PADD.H、PMULH.H、PSRLI.H、SATI、PACK）に対応する。
乗算器はZmmulと共用する。SATIで飽和するとxsatがセットされ、xcsrからも参照できる。
試作時の符号化を使ったバイナリは再ビルドする。従来のゲーム音源は両構成で動作する。

## RAM容量

| `RAM_KIB` | CPUのバイトアドレス | 最終転送オフセット | ワード数 | Cホスト |
| --- | --- | --- | ---: | --- |
| 16 | `0x80000000`～`0x80003fff` | `0x3ffc` | 4,096 | `-DSV_RAM_KIB=16` |
| 32（既定） | `0x80000000`～`0x80007fff` | `0x7ffc` | 8,192 | 既定 |

27 MHzの2ポートSmall DSPで32 KiBを使う場合は `soundv #(.CLOCK_KHZ(27000), .RAM_KIB(32))` とする。
両ポートは同じRAMを参照し、要求の次のクロックに応答する。動作中はCPUが使用し、停止中はフェッチを止めてホストがデータポートを使う。
リセットはRAMを保持してCPUを停止し、転送位置を先頭に戻す。末尾を超える書き込みは先頭に折り返さずFAULTを立てる。

容量は合成時に決まり、STATUSからは取得できない。Cホストも同じ容量でビルドする。
容量変更時はFPGAを再合成する。[標準ELF](../docs/image.md)から検査・抽出したイメージはゼロ埋めを含む8,192ワードを全転送する。[旧ER2ローダー](../docs/loader.md)は16 KiB専用。

2ポートでは範囲外の命令フェッチでFAULTを立てる。先読みを含め、フェッチと同一ワードへの
書き込みが同時に発生した場合は書き込み全体を抑止し、FAULTを立てる。コードと書き込み領域を分離すること。
ホスト端子、タイマー、FIFOの形式は共通。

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
| `0x0c` | 書込 | 停止中に RAM 内の転送位置を指定。4バイト境界の `0x0000` ～ `0x7ffc`（16 KiBでは `0x3ffc`） |
| `0x10` | 書込 | 停止中に1語転送し、転送位置を4バイト進める |

停止後、先頭からリトルエンディアンでファームウェアを転送する。
**最後の転送後、起動前に必ずstatusを読む。** bit 3が立っていれば起動せず、
処理段階・転送語数・statusを保存する。CONTROL書き込みでfaultが消えるため、
起動後だけの確認では転送異常を検出できない。正常ならCONTROLに1を書いて起動する。
RAM はリセットで消去されない。ゼロ初期化が必要な領域もホストかファームウェアで初期化する。

標準音源は無音で起動する。playing は無音を含むPCM出力開始を示す。起動後にPLAY（`0x01000000`）を送ると曲0を先頭から演奏する。
一時停止や曲の停止は[コマンド](../docs/d2-commands.md)で制御する。CONTROLでCPUを停止・再起動すると両FIFOがクリアされる。

PCM FIFO は8フレーム分で、4フレーム蓄積後に再生が始まる。
`sample_valid` が High のサイクルに `sample[15:0]` が左、`sample[31:16]` が右の
符号付き16ビット PCM となる。出力に待ち制御はない。再生中に空になると無音を出し、
fault が立つ。不正な転送やコマンドのあふれでも fault は次の制御書き込みかリセットまで残る。

[公開端子だけを使う試験](../tests/tb_soundv.sv) と
[ScreenV への接続例](../docs/screenv-audio.md) も参照。

## ホストからの復旧

[ホストAPI](../src/soundv.h) と [起動コード](README.md#host-recovery) を参照。
書き込み元は1つとし、MMIOのアクセス順序を保証する。`sv_try_send` は `sv_report` を返す。
`SV_FULL` の場合は未送信の要求を保持し、後で再試行する。
`sv_send` は停止中なら `SV_STOPPED`、再試行なしで満杯なら `SV_FULL`、
障害なら `SV_FAULT`、再試行を使い切ると `SV_TIMEOUT` を返す。
各待機は最初の読み取りと指定回数の再確認まで。バス自体が応答しない場合は別途タイムアウトが必要。

1. 異常時はCONTROLに書く前に `sv_report` を保存する。例えば既定の32 KiB構成で8,193語目の書き込み後に
   `sv_start_uploaded` を呼ぶと、段階 `SV_UPLOAD`、語数8193、status `0x8`、結果 `SV_FAULT` を返す。
2. クロックとMMIOが正常なら外部割り込みや基板リセットは不要。転送失敗、PCM欠損、無応答時は
   `sv_load` で停止し、正常なイメージを末尾ゼロ埋めで全転送してから起動する。
   statusだけでは転送内容の正しさは保証できない。
3. 標準音源では `sv_wait_playing` で無音出力開始を確認してから `sv_try_send` でPLAYを送る。
   `SV_OP_PLAY` は命令番号であり、`sv_send` に渡す場合は `sv_encode` で32ビットの送信語に変換する。
   モード指定まで出力しない評価版では先にモードを送る。復旧に一度失敗したら再度記録し、
   CONTROLに0を書いて停止し、呼び出し元にエラーを返す。

`make boot-test` は世代1のゲーム音源を使った公開端子の復旧試験。
