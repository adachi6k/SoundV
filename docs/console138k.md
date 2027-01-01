# Tang Console 138K での HDMI 音源テスト

> 旧16 KiB基板実験の記録。後述のshow版の入力更新と当時の実機測定は別の版に対応する。標準音源の[配置配線比較](../bench/gowin/README.md)にHDMIや基板回路は含まない。 新規導入は[標準音源ガイド](standard.md)を参照。

Tang Console Dock と Tang Mega 138K SOM の GW5AST-LV138PG484AC1/I0、Device Version C を対象とする。SoundV の small4、16 KiB RAM、ファームウェア転送回路、テスト画面、HDMI 送信器を搭載する。[ScreenV との協調試験](screenv-audio.md) は別構成。今回は ScreenV のホスト CPU、VDP、Geo3D、DDR3 は搭載していない。

実機で映像と 5 音源を確認した構成は [show 版](#実機で確認したデモ版-show)。以下の通常版は実機でカラーバーとなった。show 版の合成には [追加の基板ファイル](#診断版の再現手順)を使う。

## 通常版の起動

1. [ビルド手順](build.md#tang-console-138k-の-hdmi-音源デモ)で生成する。基板の型番と版を確認する。
2. HDMI ポート 0 に音声対応のモニターをつなぎ、音量を下げる。映像は 720×480p、約 59.94 Hz。EDID 読み出しや HPD 判定は行わない。
3. Gowin Programmer の SRAM Program で `build/console138k/soundv-console138k-C.fs` をロードする。外部 Flash の書き換えは不要。既存の SRAM 構成はロードで置き換わる。
4. PCM 8ch、PSG 3ch＋ノイズ、FM 2ch、独自 4 bit ADPCM、PCM＋PSG＋FM の順に各 120 フレーム（2.002 秒）で循環する。L/R は直前の動画フレームのピーク値。下のバーは進行度。赤一色は FIFO または音源バスの異常を示す。

起動時は内蔵 ROM から通常のロードポートを通して複合ファームウェアを転送し、残りの RAM をゼロクリアする。各音源の切り替えはコマンドで行う。このトップには外部からのファームウェア転送機能はない。ROM は 2,048 バイトまで。

## 回路

- 入力 V22 の 50 MHz を PLL で 20 MHz に変換し、次段 PLL で 135 MHz を生成する。CLKDIV の 5 分周出力 27 MHz を CPU、画面、HDMI に共用する。音源タイマーは 562 または 563 クロックに一度、平均 48 kHz。左右各 16 bit の下位に 8 個のゼロを追加して 24 bit の HDMI サンプルとして送る。
- HDMI ポート 0 の差動対は順に D0 J14/H14、D1 J15/H15、D2 K17/J17、クロック G15/G16。ローカルの ScreenV 配布版にある `fpga/console138k/board.cst` と `docs/hdmi138k.md` の基板情報を参照。独立した [制約](../bench/hdmi/console138k/board.cst) と [トップ](../bench/hdmi/console138k/board.v) を使用する。
- ScreenV が参照する V9968_Cartridge の `hdmi_tx_gw_patched.vhd`（J-7SYSTEM WORKS LIMITED、MIT）をビルド時に変換する。27 MHz、48 kHz、VIC 2 を指定し、GW5A の OSER10 が受け付けない 2 個のパラメータを除く。元ファイルは変更しない。HDMI ライセンスは送信器の MIT ライセンスに含まれない。

## 検証範囲

`make console138k-test` では合成入力の SoundV と HDMI 送信器を Verilator で実行する。切り替えを 2 フレームに短縮し、11 フレームを観測。送信器の初期化中は最初の垂直同期後まで PCM パケットが出ない。FIFO 出力と参照 C を照合し、シリアライザー入力を復号して RGB、音声、ACR、パケットの BCH を検査する。さらに別試験で Gowin の GW5A 機能モデルにテストパターンを通し、CLKDIV、OSER10、差動出力の 10 bit 境界とデータを確認する。PLL は理想クロックで代用する。

- `scene0.png` から `scene4.png` と `hdmi.wav` は送信器から復号した画像と短い音声。
- `preview.html` は復号画像に参照 C の約 10 秒の音声を合わせたもの。レベル表示と進行度はブラウザ側で更新する。
- `impl/pnr/project.rpt.txt` と `impl/pnr/project_tr_content.html` は配置配線結果と静的タイミング解析。すべての出力は `build/console138k/` 以下にある。

## 2026-12-27 の結果

Gowin V1.9.11.03 Education で配置配線し、ピンとクロックを照合した。Logic 5,333 / 138,240（内訳は配置配線レポート参照）、レジスタ 2,438、BSRAM 16 / 340、DSP 4.5 / 298、PLL 2、OSER10 4。画面と送信器を含む値。

27 MHz 域の Fmax は静的解析で 48.401 MHz。最小 setup +16.377 ns、hold +0.188 ns、両方とも違反終点 0 件。135 MHz は専用シリアライザー用で独立した Fmax 解析経路なし。V22 の入力クロックに汎用配線を使う PR1014 警告あり。この解析に実機の PLL ロック、差動信号品質、モニターでの映像・音声は含まれない。

クリーンなソースからの試験で参照 C と一致した PCM は 8,798 サンプル、HDMI 復号は 8,052 サンプル、映像は 5,280 表示行。GW5A 機能モデルの別試験で 8,001 ワードが一致した。ビットストリームは `cd build/console138k && sha256sum -c SHA256SUMS` で照合できる。

## openFPGALoader からの一時書き込み

Linux から USB デバッガを直接使える場合は、他のデバッガを閉じ、対象の Console だけをつないで `make console138k-sram` を実行する。既存のイメージを使い、再合成は行わない。openFPGALoader v1.2.0 の出力形式を想定。ファイルの SHA256 とヘッダー、JTAG の単一 IDCODE 0x0001081b を確認し、SRAM 書き込み後に DONE_FINAL と CRC エラービットを検査する。IDCODE だけでは基板や版を識別できない。実機の版 C を確認してから実行する。映像・音声の確認は別途必要。

## 2026-12-27 実機への SRAM 転送

Windows FTDI D2XX の A チャンネルから、以前の ScreenV 用転送処理を今回のイメージに合わせて使用した。JTAG IDCODE は 0x0001081B。4,510,922 バイトの構成データに BSRAM 初期化 2,816 行を含めた。Flash への書き込みは行っていない。

- ビットストリーム SHA256 `588b4382463289f3a74e69414e431f3bf9da01da586de85cf7967d1c5265e725`
- 転送前の USERCODE は 0x415C。転送後に STATUS 0x00026230 と USERCODE 0x82C0 を 2 回確認し、DONE_FINAL とイメージの一致を確認した。
- USB 534D:2109 の USB Digital Audio で 48 kHz、ステレオ、16 bit の 718,560 フレームを収録。左右とも最小 −1、最大 +1 でテスト音を確認できなかった。録音端子のミュートは解除、音量は 100%。記録は `build/console138k/audio-only.wav`。
- USB Video は DirectShow の開始時に I/O エラーとなった。この時点で Windows カメラが起動していた。映像の取得と音声の再試験が必要。シミュレーションで得た画像や WAV は実機収録と区別する。

## HDMI 再試験（2026-12-27 夜〜28 日）

Windows カメラ終了後、同一 USB キャプチャの映像と音声を同時取得した。V22、HDMI ポート 0、GW5AST-138C。以下は生成済みの比較用イメージを含む個別の試験記録。SRAM 転送には Windows 側の D2XX を使い、FLASH は変更していない。

| 構成 | USERCODE | 収録 | 結果 |
|---|---|---:|---|
| OSER10 と CLKDIV | 0x82C0 | 15 秒 | カラーバー、両 ch ピーク 1 |
| 2 出力 PLL と ODDR | 0x0DCB | 15 秒 | 同上 |
| 6 秒 DVI / 14 秒 HDMI 切替、ODDR | 0x2ACE | 26 秒 | 同上 |
| 比較用の既存 Flash から再起動 | 0x0EE3 | 15 秒 | KOMOREBI の表示を確認 |

上の 3 構成の転送直後は STATUS が 0x00026230、DONE_FINAL と USERCODE はそれぞれ一致した。USB キャプチャは 720×480 MJPEG、音声は 48 kHz、16 bit、2 ch。各収録を毎秒 10 枚、180×120 に変換した RGB では、診断版の 260 枚すべてが初回のカラーバーと画素単位で一致した。動作する起動構成を同じ配線で収録できたので、入力アプリの競合だけではこの結果を説明できない。

記録は順に `build/console138k/`、`build/odd/`、`build/diag/`、`build/bootcheck/` の `live.png`、`live.mp4`、`live.wav`。比較用起動構成の映像は機器の動作確認用で、SoundV の出力ではない。

### ScreenV の基板回路を用いた追加試験（12 月 28 日）

手元の ScreenV 配布版の `fpga/console138k` から、3 PLL、リセット回路、ODDR 出力を使った。先頭の 300 フレームは DVI、その後は HDMI。通常の `make console138k` とは別の診断用イメージ。映像選択直後にレジスタを入れる前の試作で、クロック別の集計だけでは分からない −3.620 ns の違反を検出した。この版は転送せず、出荷用スクリプトにも違反行の検査を追加した。

- 修正版の最小 setup は +0.700 ns、hold は +0.189 ns。Logic 5,667、BSRAM 16、PLL 3、ODDR 4。STATUS 0x00026230、USERCODE 0x9BB0 を 2 回確認。
- `build/dock/dvi.png` と切替予定時刻後の `build/dock/probe.png` は同じ赤一色の画面。デモの `status[3]` 異常表示と整合する。音声付き収録は 2 回とも 50 秒でタイムアウトした。音声レベルは未測定。静止画だけでは HDMI の音声パケット受信も確認できない。
- 続く診断版では、画面上部の左から順に、実行、コマンド満杯、再生、異常、ローカル RAM 書き込み、バス要求受理、ポーリング、コマンド取得、PCM 書き込み、未定義アクセス、PCM 満杯時書き込み、PCM 空読みを表示する。ビット 4～11 は起動後の履歴で、黄が 1。ビット 16～31 は異常前後のバスアドレス下位 16 ビットを LSB から表示する。再生前だけ無音を供給し、エラー時も画面の残りを維持する。

### 診断版の再現手順

通常版の生成後、別途 Apache-2.0 の ScreenV 配布版から `fpga/console138k` を指定する。今回参照した `../ScreenV` のコミット 2d9af31 にはこのディレクトリがない。配布版の `board.sv` の SHA256 は `a4dee699cbd192e5ccc4c7bacc05d8d3588bdceb69fbd05e1701f2a130930383`。外部ファイルは作業ディレクトリにコピーしてから加工する。実験の再現用なので GHDL と Yosys が生成する名前にも依存する。合成前に 8 ファイルのハッシュを検査し、異なる場合は停止する。

The `show` manifest used by `make loader-inputs` now checks the Goma LM v0.2.1
netlist generated with slang in Yosys 0.54+15 and exported by Yosys 0.70+post.
The CPU instance name affects the generated `sound.v` digest. Use the
manifest from the same revision as the RTL. For the original board experiment, use the
[historical manifest](https://github.com/adachi6k/SoundV/blob/2a0b3a5/bench/hdmi/console138k/diagnostic/show.sha256)
with its matching sources. The earlier hardware results apply to that build.

```sh
make console138k-test
board=/path/to/ScreenV/fpga/console138k
bash bench/hdmi/console138k/diagnostic/build.sh "$board" status
bash bench/hdmi/console138k/diagnostic/build.sh "$board" logic
```

第 3 引数に `--generate-only` を付けると入力照合までを実行する。出力は `build/console138k-status/` と `build/console138k-logic/` に分離する。自動で基板に書き込む処理は含まない。どちらも同じ Yosys の単一要素メモリ展開、マルチプレクサ変換、未定義値のゼロ化、同期信号の 60 段遅延を用いる。2 つの版の違いは文字と起動コードの ROM の実装。診断用の LUT4 化には面積コストがあり、小面積評価には使わない。

収録の照合は Python 3 と NumPy で実行する。収録ディレクトリに 180×120、10 fps の RGB24 生データ `live.rgb` と、同じ開始時刻の 48 kHz PCM16 ステレオ `live.wav` を置く。画面の選択行と各音源の参照スペクトルを照合する簡易試験であり、ビット単位の一致や欠落のない伝送を保証しない。

```sh
python3 bench/hdmi/console138k/check_capture.py build/status build/console138k/preview.html
python3 bench/hdmi/console138k/check_capture.py build/logic build/console138k/preview.html
```

- `status` 版は USERCODE 0x480E、Logic 5,820、BSRAM 16。17 秒で 170 枚の縮小画像と 816,000 ステレオフレームを取得。選択行は 5 段を順に巡回した。文字は表示されず、エラー表示あり。ポーリングまで進み、コマンド取得と PCM 書き込みの履歴がない。未定義アクセスの履歴あり。左右ピークは各 1 で音声試験は不合格。
- `logic` 版は 860 個の LUT4 を明示して起動コードと文字の初期値を供給する。配置配線後の Logic 7,491、BSRAM 15（pROM 0）、最小 setup +1.430 ns、hold +0.199 ns。シミュレーションでは上記 2 版の PCM 8,798 サンプルと送信前の TMDS 列が一致した。
- `logic` 版の USERCODE は 0x1EFE。17 秒間に文字と 5 段の選択表示を確認。音声は左右ピーク 1 のまま。`status` と `logic` はともに異常検出時のバス下位 16 ビットが 0x4014。上位アドレス、命令かデータか、起点となる命令は未特定。
- `tone` 版では Yosys の `memory_map` 対象にレジスタファイル、命令バッファ、コマンドと PCM の FIFO を追加。再生停止中かつ異常がある時だけ、代わりに小音量の三角波が出る。USERCODE 0x97B0、Logic 8,575、BSRAM 11。17 秒間の全 170 枚が再生中かつ異常なしで、コマンド取得と PCM 書き込み履歴あり。参照スペクトルとの類似度は両 ch で 0.707～1.000。5 音源の順序が一致した。検査音は作動していない。左右ピークは各 15,261、左右差の最大値は 3。録音上はほぼモノラル。どのメモリの展開が効いたかは未特定。

`tone` と、診断表示および検査音を含まない `show` は次の手順で再生成する。実機では Windows 経由で転送した。通常の `make console138k-sram` は別の OSER10 版を選ぶので注意。

```sh
bash bench/hdmi/console138k/diagnostic/build.sh "$board" tone
bash bench/hdmi/console138k/diagnostic/build.sh "$board" show
python3 -m unittest discover -s bench/hdmi/console138k
```

`diagnostic/check_tone.py` は異常表示がある場合の三角波専用である。5 音源の判定には `check_capture.py` を使う。

## 実機で確認したデモ版 show

2026-12-28、GW5AST-138C の SRAM にロード。書き込み後の STATUS 0x00026230、USERCODE 0x7FC1 を 2 回確認。Flash 変更なし。`build/show/soundv-console138k-C.fs` の SHA256 は `f99fa20ecfa179c0273a132da8f2796c7f3e8a56cd28e7f6b301c3843868ba46`。再生成先は `build/console138k-show/`。診断用の三角波と上段の診断表示を取り除いた。最初の約 5 秒は映像のみ。

- 画面と出力回路込みの Logic 8,530、Register 4,244、BSRAM 11、DSP 4.5、PLL 3。最小 setup +1.293 ns、hold +0.193 ns。PR1014 は残る。小面積目標の評価用構成とは異なる。
- シミュレーションで PCM 8,798 サンプルが元の試験と一致。HDMI 復号は音声 8,052 サンプル、映像 5,280 表示行を確認。
- 最初の収録 `build/show/live.mp4` は MJPEG 復号エラーと約 1 モード分のずれがあり不合格。同じ FPGA 構成で DirectShow の映像と音声を 1 入力にまとめて再取得した。時間の手動補正なし。
- 合格した記録は `build/synced/live.mp4`、`live.png`、`live.wav`。17 秒、170 枚の縮小画像、816,000 組の PCM。1.3～11.3 秒に PCM、PSG、FM、ADPCM、MIX の一巡を確認。各区間中央で左右平均の参照スペクトルとの類似度は順に 1.000、0.997、1.000、1.000、0.994。
- 録音の左右ピークはともに 16,415。左右差の最大値は 3、RMS は 0.706。シミュレーションで復号した音声の左右差は最大 11,372。実機の経路で左右が混合された箇所は未特定。ステレオ分離は未確認。

```sh
python3 bench/hdmi/console138k/check_capture.py build/synced build/console138k/preview.html
```
