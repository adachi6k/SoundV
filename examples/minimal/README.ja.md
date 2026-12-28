# game.bin からステレオPCMを取り出す

[English](README.md) · 日本語 · [SoundV](../../README.ja.md)

ScreenVとHDMIを使わず、27 MHzのSoundVにホストを接続する例です。
Ubuntu 24.04で、SoundVのルートから実行します。パスに空白を含めないでください。

```sh
sudo apt-get update
sudo apt-get install -y build-essential git python3 verilator gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf
export LM="$PWD/build/LM"
git clone https://github.com/adachi6k/goma-lm.git "$LM"
git -C "$LM" checkout --detach 588aa155edd6ae1aae6d8cfeb4da4c6a8ca2558b
make example-test
```

[ホストC](player.c) と [最小RTL](top.sv) を [Verilator試験](../../tests/minimal.cpp) で接続します。
付属バンクで最初に出る非ゼロPCMは `First PCM L=-814 R=-730` です。
初回と再転送なしの再起動で、PLAY前の有効な無音とPLAY後の発音を検証します。

## 接続と起動

`CLOCK_KHZ` に実際のクロック周波数をkHzで指定します。単一Verilog版は
書き出し時に指定し、インスタンスを `soundv audio` に変更します。
起動時に同期リセット `rst` をHighにします。32バイトの窓の先頭は
`0x10000200` です。変更時はRTLの `BASE` とCのアドレスを合わせます。
単一の書き込み元で順序を保証し、整列した32ビット単位で1クロックずつ書きます。

`build/game/game.bin` の14,144バイトをリトルエンディアンの32ビット配列に格納し、
`player.c` を `-Isrc` でビルドします。`game_log log;` を用意し
`play_game(&board_io, game, known_good, &log)` を呼びます。

1. `sv_load` が +0 に0を書いて停止し、+16 に3,536語とゼロ560語を書きます。
   +4 でfaultを確認してから +0 に1を書いて起動します。CONTROL書き込みでfaultが消えます。
2. `sv_wait_playing` でbit 2を待ちます。無音でもタイマーが動けばplayingが立ちます。
3. `sv_send` が +8 にPLAY 0（`0x01000000`）を送ります。FIFOに残る無音の後に発音します。
4. 562または563クロックごとに `valid` が立つたび、符号付き16ビットの
   `left`（下位）と `right`（上位）を同時に受け取ります。readyはありません。
   CONTROL停止を受理したエッジでvalidと出力が0になります。停止中は受信側でミュートします。
   別クロックへは非同期FIFOでステレオ単位に渡し、受信側で速度差・あふれ・欠損を扱います。

第2引数をヌル、復旧用の第3引数を正常イメージにすると再転送せず再起動します。
CONTROL停止・起動はRAMを保持し、現行ゲーム版はBSSを消去して演奏・効果音を初期化します。
`SV_STOP` はBGMのみ停止します。旧版は末尾ゼロ埋めで再転送し、独自版は自身で初期化してください。

## 異常と復旧

異常時は `sv_report` の段階・語数・status・結果を `log.failures` に保存し、
正常イメージで一度だけ再試行します。再失敗時は2件目を保存し、停止してエラーを返します。
成功時も `log.count` を確認し、再生中は別途faultを監視します。
`SV_STOPPED` は停止、`SV_FULL` は即時送信時の満杯、`SV_FAULT` は待っても消えない異常、
`SV_TIMEOUT` は待機上限です。各待機は最大16,001回の読み取りです。バス停止には別途対策が必要です。

## 独自ファームウェア

RV32I_Zmmul、ILP32でビルドし、命令・データ・スタックに `0x80000000` から16 KiBを使います。
先頭から実行します。[起動コード](../../bench/start.S)・[リンカスクリプト](../../bench/link.ld)・
[生成ループ](../../bench/screenv/firmware.c) を参照してください。
音源CPU側では `0x10000000` のbit 1が立つと `0x10000004` から命令を1語取得でき、
bit 0が0なら `0x10000008` に左右をまとめたPCMを1語書けます。

評価版はモードを送ってからplayingを待ちます。bit 0〜4はPCM、PSGとノイズ、FM、ADPCM、
エフェクトです。全機能のモード31はゲームのPLAY 0とは異なります。
27 MHzの予算562.5サイクルに対し全機能の平均は従来のsmall4で585.33、公開版で566.24です。
どちらも予算を超えるので、この例ではゲーム版を使います。
