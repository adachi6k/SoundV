# Starfall Pass — ScreenV と SoundV の実機統合

TangConsole 138K C 用の小さなアクションゲーム。剣を振って3個の結晶を集めると
CLEAR が点灯する。峠と港の往復で背景と曲を同時に替える。起動時は自動プレイ。
画面のゲーム進行を担当するのは ScreenV 側の LM。SoundV の LM は独立して
ゲーム用バンクを演奏する。どちらもピクセルと同じ27 MHz。V9968 は86 MHz、
Geo3D は43 MHz、HDMI の DDR 送信は135 MHz。ゲームの描画には SCREEN 8、
HMMM、LMMM、HMMV と2ページの表示バッファを使う。

## 実行

1. ボードの HDMI 0 と FTDI A を接続。Gowin Programmer の SRAM Program で
   `build/quest/run-out/soundv-console138k-C.fs` を構成する。Flash は使わない。
2. Windows の Python 3.12 と D2XX を使い、SoundV 直下から次を実行する。
   `--load` は SoundV の揮発 RAM に `build/game/game.bin` を転送する。
   転送済みなら省略できる。音源ロード前は画面だけが進む。

```powershell
python bench/quest/play.py $serial --load
```

| 入力 | 操作 |
|---|---|
| A / D | 左 / 右へ一歩 |
| J | 剣を振る |
| K | ジャンプ |
| T | 峠と港を切り替え、結晶をリセット |
| R | 自動プレイへ戻る |
| Q | 自動プレイに戻してPC側を終了 |

入力はフォーカス中の Windows コンソールで1文字ずつ受け付ける。
複数キーの同時押しやUSBゲームパッドには対応していない。
`--auto` はキー待ちなしで自動プレイにする。実機試験時には
`--capture FFMPEG DEVICE` で DirectShow の映像・音声入力を指定し、
台本に従ってJTAG入力を送りながら21秒収録できる。出力先は `build/quest`。

## 接続

| ScreenV のアドレス | 動作 |
|---|---|
| 0x10000204 | SoundVの状態を読む |
| 0x10000208 | ゲーム用32ビットコマンドをFIFOに投入 |
| 0x10000214 | PCコントローラの入力を読む |

JTAG ローダーはファームウェア転送を担当する。この構成では ER2 の操作
`0x55` をキー状態の更新に割り当てる。ビット0〜5が順に左、右、剣、
ジャンプ、場面切替、自動。音源コマンドはすべてホストCPUで生成する。
PCから直接FIFOを操作するPhase 1の手順はこの構成では使わない。

## ビルド

`../ScreenV` の 2d9af31 には実機向け回路が含まれていないため、
[ローダー](loader.md) と同じ ScreenV 配布版のルートを指定する。
配布版の外部依存を含むツリーと、生成済みの `build/loader` が必要。
変更対象のボードRTLと制約は作業用コピーで加工する。元ツリーへの書き込みは行わない。

```sh
export CONSOLE_ROOT=/path/to/ScreenV
export CONSOLE_BOARD="$CONSOLE_ROOT/fpga/console138k"
make quest-inputs
make quest-test
make quest-138k
```

`quest-test` は物理JTAGを模擬し、ゲーム本体と音源の両方をRTLで起動する。
最初のページ表示を待ち、剣、場面変更の入力を送る。ホストの書き込み値、
切替後の画面番号、音源のfaultを検査する。タイミングとピン配置は
別途 `quest-138k` で検査する。

ScreenV配布版の LICENSE と THIRD_PARTY.md、V9968 の docs/notices を参照。
ScreenV本体はApache-2.0。V9968、Geo3DにはMIT表記があり、一部VDPファイルには
別途商用利用条件と表示義務がある。外部RTLや合成済みビットストリームの再配布は
この手順に含めない。

## 配置配線の比較

合成済みネットリストに対して `bash bench/quest/route.sh 220` で再配置配線できる。
3桁は配置、配線、レジスタ複製の順。結果は `build/quest/route-220`。
`python3 bench/quest/timing.py` は各条件の最小余裕と違反数を出力する。
各ジョブで数GiB必要なため、メモリに合わせて順番に実行する。

今回の初回 211 は video で setup 違反24件、最小 −0.354 ns。220 は setup
+0.069 ns、hold +0.138 ns、違反0件。後者を既定にした。Gowin Education
V1.9.11.03 の配置配線後の値は Logic 30,953（23%）、レジスタ16,217、
BSRAM 208（62%）、DSP 18.5、PLL 3。映像と両CPUを含む。最小余裕は
静的解析値。配線リソースについて PR1014 のクロック警告が残る。
試験機で使用したのは `build/quest/route-220/soundv-console138k-C.fs`
（USERCODE 0xEE2E）。この構成ではコントローラに `--route route-220` を付ける。

### 実機録画の検証

2026-12-28、揮発SRAMに統合版を構成し、DONE、STATUS 0x00026230 と
USERCODE 0xEE2E を2回確認。ゲーム音源14,144 B の CRC32 は 0x5B0C3668。
Windows上で場面切替・右移動・剣・ジャンプ・自動プレイを順に送った。
試験終了時のステータスは running、flags 0x5。

最初のDirectShow録画では映像のデバイス時刻が音声とずれたため、
入力に共通のPC時計を指定して再収録した。映像を5 fpsに縮小して
背景の色の変化と結晶ゲージを検出し、左右平均の録音とホストCによる
曲冒頭・効果音の相互相関を照合した。映像は200 ms刻みのため
厳密な出力遅延は測れない。録音の左右差RMSは約0.71で、左右分離は未確認。

```sh
make game-demo
python3 bench/quest/check_live.py
```

録画は `build/quest/live.mp4`、元の収録は `build/quest/live.mkv`、
検証用は `live.rgb` と `live.wav`。自動プレイと同じ物理JTAG経路に
台本の入力を送った。対話操作は別途 Windows ターミナルで実行できる。

9回の背景切替のすべてで、切替先の曲を映像検出時刻の前後0.25秒以内に検出。
曲の冒頭500 msを照合し、開始直後に手動入力で中断した短い港の場面だけは
100 msを照合した。剣の効果音を2.583秒と5.036秒に検出。自動プレイで
結晶ゲージが0個から3個まで進むことも確認した。
