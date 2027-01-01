# SoundV FM Recital

> 独立した旧演奏用ファームウェアの再現資料。ここでの曲・クロック・使用量・実機結果はこの実験の条件に限る。 新規導入は[標準音源ガイド](standard.md)を参照。

Tang Console 138K C の [show 版](console138k.md)を使った独立デモ。HDMI ポート 0 に接続し、音量は小さめから調整する。電源投入または SRAM 転送後の約 6 秒間は映像の同期を待ち、その後 42 秒周期で演奏する。鍵盤は譜面から算出した発音指定を示す。左右のメーターは実際の PCM のピークを表示する。全面が赤い場合はバスまたは FIFO のエラー。

| ループ内 | 楽譜と編曲 | パート |
|---|---|---|
| 0～24 秒 | ペツォールト《メヌエット ト長調》冒頭 16 小節 | FM 二重奏 |
| 25～41 秒 | ジョプリン《メイプル・リーフ・ラグ》冒頭 16 小節をもとにした抜粋 | FM 2 声、PSG 3 声、ノイズ、PCM 打楽器 |
| 24～25 秒、41～42 秒 | 休止 | 無音 |

## 楽譜の出典

- Christian Petzold, Menuet, BWV Anh. 114。Paul Waldersee 編、Bach-Gesellschaft Ausgabe XLIII (2)、1894 年、26 ページの[公開譜](https://commons.wikimedia.org/wiki/File:IMSLP532968-PMLP357193-Pezold-BWV114a.pdf)。最初の反復区間を二声に簡略化し、装飾音は省いた。
- Scott Joplin, Maple Leaf Rag。John Stark、著作権表示 1899 年。[Temple University Libraries 所蔵譜](https://digital.library.temple.edu/digital/collection/p15037coll1/id/6540/)の印刷ページ 3、画像識別子 p15037coll1:6536。目録の年は 1899 年で、広告に 1909 年表記があるため、初刷との断定はしない。旋律の音域、内声、和声、終止をデモ向けに変更し、独自の打楽器を加えた。原曲全体の忠実な再現ではない。

いずれも古いパブリックドメインの作品と上記の歴史的な楽譜を基にした。楽譜画像、外部 MIDI、演奏録音、サンプルパックは配布物に含まない。演奏データとドラム波形は `bench/music/score.py` から生成する。

## ビルドと試聴

ホストはリトルエンディアンを想定。既存の C11、Python 3、RISC-V GCC と NumPy を使用。試聴だけなら FPGA ツールは不要。

```sh
make recital
```

`build/music/recital.html` はオフラインで再生できる。WAV は `recital.wav`、`minuet.wav`、`maple-leaf-rag.wav`。いずれもホストで同じ C 関数を実行した参照音声。

138K のビルドには [show 版の追加基板ファイル](console138k.md#診断版の再現手順)も必要。下のパスは ScreenV 配布版の `board.sv` があるディレクトリに合わせる。既存の音源テストと同様に LM と ScreenV は読み取り専用で参照する。

```sh
export CONSOLE_BOARD=/path/to/ScreenV/fpga/console138k
make recital-test
make recital-138k
(cd build/music && sha256sum -c SHA256SUMS)
```

`build/music/soundv-console138k-C.fs` が演奏版。Gowin Programmer の SRAM Program を使う。`make console138k-sram` は別イメージを選ぶ。書き込みにより現在の揮発構成は置き換わる。

## 設計と試験範囲

- 27 MHz の small4、RV32I_Zmmul、16 KiB RAM、48 kHz PCM16 ステレオ。テンポ 120 BPM、16 分音符あたり 6,000 サンプル。二つの FM 声部は正弦波による位相変調で、変調器と搬送波の比、発音ごとのアタック、減衰、持続、リリースで音色を変える。ドラムは 4 kHz の短いキックとスネアを生成し、12 倍に保持して読み出す。
- C の実行イメージは 4,372 バイト、BSS 64 バイト、スタックは別。起動 ROM を 2 KiB から 8 KiB に拡大した。起動時にロードポート経由で転送する。このデモは楽譜、鍵盤用イベントとファームウェアを合成に含めるため、楽曲差し替えには再合成が必要。
- Verilator で各曲の冒頭 14,213 サンプルをホストと照合。初期待機を省略し、ラグ側の試験だけ RAM 初期化時に開始行を 200 に設定。全曲の RTL シミュレーションではない。
- Gowin V1.9.11.03 Education 配置配線の実測は Logic 9,416、Register 4,150、BSRAM 11、DSP 4.5、PLL 3。映像、起動 ROM、鍵盤表示を含む。最小 setup +3.386 ns、hold +0.204 ns。V22 入力に汎用配線を使う PR1014 警告は継続。小面積のコア単体評価には使用しない。

## 2026-12-28 実機結果

Windows D2XX から 138K C の SRAM に転送した。外部 Flash は変更していない。IDCODE 0x0001081B、転送後 STATUS 0x00026230 と USERCODE 0x3BC8 を 2 回確認。ビットストリームの SHA256 は `e36ba124c3538d1e87084089909f35611dc46ced4afd2b786a243228144bff3d`。

USB Video と USB Digital Audio を同一の DirectShow 入力として 46 秒収録した。記録は `build/music/live.mp4`、`live.wav`、`live.png`。収録はループの途中から始まり、38.73 秒付近で先頭に戻る。48 kHz の 2,208,000 組を解析した。左右ピーク 14,208、左右差 RMS 0.7 とほぼ同一なので、実機のステレオ分離は未確認。

`python3 bench/music/capture_check.py` は同じ録画の 180×120 RGB24 10 fps 生データ `live.rgb` とステレオ PCM16 `live.wav` を使う。左右平均の 10 ms ごとのエネルギーで時刻を合わせ、曲ごとに 0.5 秒窓の振幅スペクトルをホスト版と比較した。コサイン類似度中央値はメヌエット 54 窓、ラグ 31 窓ともに小数 3 桁で 1.000。10 fps で抽出した 460 枚すべてで曲名の選択表示が一致した。ビット単位の音声一致を示す試験ではない。
