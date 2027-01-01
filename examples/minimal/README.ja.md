# 標準音源からステレオPCMを取り出す

[English](README.md) · 日本語 · [SoundV](../../README.ja.md)

27 MHz、2ポートSmall DSP、32 KiBの構成で、ホストから標準デモを転送します。
最初の曲を再生し、対応版の指定を伴う地下・地上の切り替え、一時停止、再開、シーン1への移動、警告音、楽曲停止を試します。

Ubuntu 24.04で、空白を含まないパスに取得したSoundVのルートから実行します。

```sh
sudo apt-get update
sudo apt-get install -y build-essential git python3 verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
make lm
make standard-example-test
```

最初の非ゼロPCMはバンクに応じて変わります。[試験](test.cpp)はその値を表示し、
PLAY前の有効な無音を含む全観測フレームを[C参照](../../src/d2.c)と照合します。
[シミュレーション用モニター](watch.sv)で命令の消費とPCMの生成時刻を合わせます。
合成にはSoundVと[top.sv](top.sv)を使います。単一ファイル版の試験にはMorty 0.9.0を
用意して `make standard-package-example-test MORTY=./build/morty` を実行します。

## 接続と起動

[ファイル一覧](../../rtl/README.md#add-soundv-to-a-project)または同じ版の単一ファイルに
`top.sv` を加えます。`CLOCK_KHZ` は実入力周波数をkHzで指定し、RAMは既定の32 KiBを
使います。起動時に同期リセット `rst` をHighにします。32バイトの窓の先頭は
`0x10000200` です。変更時はRTLの `BASE` と[standard.c](standard.c)のアドレスを
揃えます。単一の書き込み元で順序を保証し、整列した32ビット単位で1クロックずつ
書きます。状態の読み出しは先頭から+4です。バスの書き込み完了順序も保証してください。

`make standard-image` で[検査済みイメージ](../../docs/image.md)を作成します。
`build/standard/soundv.bin` の版、長さ、完全性を確認し、リトルエンディアンの
32ビット配列8,192語として扱います。正常な復旧用イメージも用意します。
旧16 KiB用ボードローダーはこのイメージを転送できません。
`standard.c` を `-Isrc -DSV_RAM_KIB=32` でビルドします。

```c
#include "standard.h"

sv_result boot_music(const uint32_t image[SV_RAM_WORDS],
                     const uint32_t backup[SV_RAM_WORDS], audio_log *log) {
  return start_audio(&audio_io, image, backup, log);
}
```

1. `sv_load` が +0 に0を書いて停止を確認し、+16 に全語を書き込みます。
   +0 に1を書いて状態が消える前にfaultを確認します。
2. `sv_wait_playing` でbit 2を待ちます。タイマーは最初に無音を出力します。
3. `audio_command` がPLAYを +8 に送ります。成功は受理を示し、生成済みの音声が先に流れます。
4. 562または563クロックごとの `valid` で、符号付き16ビットの左右を同時に取り込みます。
   下位16ビットが左、上位16ビットが右です。readyはありません。停止中はミュートします。
   HDMIやI²Sは別途接続し、異なるクロック間では非同期FIFOで左右を一緒に転送します。
   速度差、あふれ、欠損への対処も受信側で行います。

## 再生制御

[標準API](../../src/soundv.h)で次の小節にシーン1へ切り替える例です。戻り値を確認します。

```c
sv_report change_music(void) {
  return audio_command(&audio_io, (sv_request){SV_OP_SCENE, 1, SV_NEXT_BAR});
}
```

`SV_OP_PAUSE` は `SV_OP_RESUME` 用に位置を保存し、`SV_OP_STOP` は位置を破棄します。
いずれも効果音は継続します。旧ゲーム音源とは命令の意味が異なります。
[コマンド仕様](../../docs/d2-commands.md)を参照してください。

## 異常と復旧

- `SV_FULL` では書き込まないので重要な命令を保持し、後で再試行します。受理済みの命令は再送しません。
- `SV_STOPPED` では起動が必要です。`SV_TIMEOUT` は待機上限です。
  各待機は最大16,001回の読み取りで、バス自体の停止には別途対策が必要です。
- 再生中もfaultを監視し、停止前に記録します。起動例では失敗を `audio_log` に保存し、
  正常イメージで一度だけ再試行します。再失敗時はCPUを停止します。成功時も記録件数を確認します。
  [障害復旧](../../rtl/README.md#host-recovery)を参照してください。

## 独自ファームウェア

CPUは `0x80000000` から起動します。既定RAMの末尾は `0x80007fff` です。
[CPU構成](../../rtl/README.md#cpu-options)とメモリ配置に合うリンカスクリプトを使います。
[標準音源用](../../bench/d2/engine.ld)はバンクとスタックの領域を確保します。
音源CPU内部では `0x10000000` のbit 0がPCM満杯、bit 1が命令ありを示します。
命令がある場合だけ `0x10000004` を読み、空きがある場合だけ `0x10000008` にPCMを書きます。

16 KiBの互換試験は[player.c](player.c) と `RAM_KIB=16` を使います。
標準音源とイメージや命令を混用しないでください。
