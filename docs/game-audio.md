# Phase 1 ゲーム用音源

> 旧ゲーム用FW（世代1）の互換資料。標準音源では `0x02000000` は一時停止、`0x05000000` は再開を意味する。コマンドを流用しないこと。 新規導入は[標準音源ガイド](standard.md)を参照。

既存の 16 KiB RAM、深さ4のコマンド FIFO、深さ8のステレオ PCM FIFO を使用する。
音源は RV32I_Zmmul 上で 48 kHz、左右各16 bit を生成する。
「蒼天の稜線」のゲーム用アレンジと街のループ曲を収録した。
リード、応答フレーズ、ベース、分散和音、和音3声、PCMドラム、ノイズを使う。
[従来の楽曲版](ridge.md)はそのまま残し、ゲーム版では効果音と制御の時間を確保するため
デチューンとディレイを省き、伴奏を簡略化した。

## ビルドと試聴

README のツールとリトルエンディアンのホストを使用する。

```sh
make game
make game-demo
make boot-test
make game-test
```

`build/game/demo.wav` はホストCの18.9秒の試聴音源。
3秒で効果音、4.5秒でリード変更、7.5秒からフェード、8.7秒で街へ切替、
最後は効果音だけを再生する。

## ホストからの制御

[既存ローダー](loader.md)のビットストリームを使用する。
Windows PowerShell でプロジェクト直下から実行し、シリアル番号を実機に合わせる。

```powershell
$tool = "bench/loader/soundv_load.py"
$serial = "FTDIのチャネルAのシリアル番号"
python $tool --serial $serial build/game/game.bin --command 0x01000000
python $tool --serial $serial --command 0x03000000
python $tool --serial $serial --command 0x05000003
python $tool --serial $serial --command 0x01000001
python $tool --serial $serial --command 0x04000090
python $tool --serial $serial --command 0x060000BC
python $tool --serial $serial --command 0x02000000
```

ScreenV用の窓は `0x10000200`。既存のアップロード手順で起動し、
[game_audio.h](../src/game_audio.h) の `sv_try_send(port, SV_PLAY | 1)` などを使う。
成功は1。停止中、満杯、fault時は0で、送信を行わない。
FIFOから1フレームにつき最大1件を取り出す。既に生成したPCMには反映されない。
現行版は起動ごとにエンジン用4 KiB内のBSSだけをクリアし、音量224で無音を出力する。
CONTROLの停止・起動は再転送なしでも演奏・効果音を初期化する。PLAYで曲の先頭から開始する。
コアはRAMを保持し、バンクは変更しない。旧版で確実に無音起動するには全RAMを再転送する。
引数は下位24 bit、範囲外と未知の命令は無視する。

| 上位8 bit | 命令 | 引数と動作 |
|---|---|---|
| 01 | PLAY | 0 稜線、1 街。先頭から再生し曲の音色に戻す |
| 02 | STOP | 引数無視。BGMのみ停止 |
| 03 | EFFECT | 0 下降音、1 上昇音、2 低音。専用1声を再トリガー |
| 04 | VOLUME | 0〜255。全体に引数/256を乗算 |
| 05 | VOICE | リードの波形。0 正弦、1 金管、2 ベース、3 ギター |
| 06 | FADE | 1〜65535。引数×256フレームでBGMを減衰し停止。188で約1秒 |

## データ交換

`engine.bin` は音源コード。リンカでBSS込み4 KiBに制限する。
`bank.bin` は [bank.c](../bench/game/bank.c) で生成する10,048バイトの
SoundBank。曲ごとの先頭行・終了行（含まない）・行長・初期音色、効果音の初期位相増分・
毎フレームの増分変化・長さ・波形、音高、波形、打楽器、和音、楽譜を順に格納する。
楽譜の各行はリード、応答、ベース、和音、分散和音、打楽器の6バイト。
音高0は休符、255は保持。和音は下位7 bitを使用。打楽器の下位4 bitは順に
キック、スネア、ハイハット、クラッシュ。音高と波形の表は両曲で共有する。

```sh
python3 bench/game/pack.py build/game/engine.bin build/game/bank.bin build/game/game.bin
```

データを替える場合は第2引数だけ変更して再梱包する。パッカーは範囲を検査し
コードをゼロ埋めしてRAM先頭から4096バイトの位置にデータを置く。
完成イメージは14,144バイト。残り2,240バイトをスタック等に使用できる。
信頼できるイメージのみロードする。バンク全体の交換には停止・再ロードを伴う。
収録曲の切替は実行中に可能。

## 検証範囲

- ホストで制御の動作と2曲のループ境界を検査。GCCの未定義動作・境界検査を有効化。
- `make lm` で公開版 Goma LM v0.2.1 を用意し、`make game-test` で LM Small を検証する。
- 27 MHz のタイマーを使ったRTL試験は20,000,000クロック。
  20命令の順序を確認し、取り出しタイミングに合わせたホストCと出力35,552フレームを照合。
  全曲の最悪処理時間は未確認。後続の Phase 2 では ScreenV 配布版と組み合わせた。

## TangConsole 138K C 実機試験

2026-12-28、既存ローダーの USERCODE 0x844B、STATUS 0x00026230。
BSS初期化追加前のゲーム版14,144バイトをRAMに転送し、CRC32 0x5B0C3668 を受理。
表示モード0で15コマンドを送信し、試験終了時は running、flags 0x5。
FPGA再構成、Flash書き込みなし。

再現には上記の `make game-demo` を実行後、Windowsで
`python bench/game/live.py SERIAL FFMPEG AUDIO` を使用する。各引数は
FTDIチャネルAのシリアル、FFmpeg実行ファイル、HDMIキャプチャのDirectShow音声入力名。
現在のRAMと `build/game/capture.wav` を上書きし、最後に曲0の再生を続ける。
録音後にNumPyを使える環境で `python3 bench/game/check_live.py` を実行する。

USB Digital Audioの25秒の録音から先頭無音を除き、22秒を `build/game/live.wav` に保存。
C参照音との左右平均を100 msごとに比較し、効果音3種、音色変更、曲切替、音量変更、
フェード等の10区間で振幅スペクトルのコサイン類似度の区間中央値は0.9974以上。
各区間の実機対参照RMS比は0.997〜1.008。18.5秒の効果音単独のRMSは2292。
19.1秒から再生、20.1秒で停止、21.1秒で再開し、各安定区間のRMSは4596、0.34、4459。
左右差RMSは0.70。収録はほぼモノラルで、左右分離とビット一致は未確認。
