# 外部依存と素材の出典

[English](THIRD_PARTY.md) · 日本語

SoundV のソースは [Apache License 2.0](LICENSE) を採用する。
以下は参照先のライセンス表示と用途の記録である。
外部のチェックアウト、変換後の RTL、FPGA イメージ、録画は Git 管理に含めない。

## SoundV 単体

外部 RTL は Goma LM のみ。LM のサブモジュール初期化は不要。
`make rtl-test`、`make audio-test`、`make game-test`、`make audio-area` は ScreenV や PULP を使用しない。

単一ファイル版の生成に [Morty 0.9.0](https://github.com/pulp-platform/morty) を使う。
生成物には固定版のLM Smallをインクルード展開・内部名変更のうえApache-2.0で同梱する。

| 依存先 | 使用箇所 | 参照した表示 |
|---|---|---|
| [Goma LM](https://github.com/adachi6k/goma-lm/tree/v0.1.0) | 公式LM Small、2R1W RFを無変更で使用 | Apache-2.0 |

ソースからのビルドでは Goma LM を別途取得する。
両方を再配布する場合はそれぞれのライセンスと表示を含める。ボード向けの成果物には個別の依存先も確認する。

## 比較評価・デモ用の追加依存
追加試験 `make ram-test` はローカルにインストールした Gowin の GW1N 用
`prim_sim.v` をベンダーの利用条件に従って参照する。SoundV には同梱しない。

OBI比較はv0.1.0同梱のPULP型定義を利用。旧版の比較実験のみ開発版 LM `e6b08e2` を利用。Gowin JTAG と multiport RAM に MIT 表示がある。

| 依存先 | 使用箇所 | 参照した表示 |
|---|---|---|
| [PULP riscv-dbg](https://github.com/pulp-platform/riscv-dbg) | 比較用 OBI ラッパー（`make bench`、`make synth`）と ScreenV 協調シミュレーションのデバッグ型定義 `src/dm_pkg.sv`。HDMI には不要 | Solderpad Hardware License 0.51、ETH Zurich and University of Bologna |
| [ScreenV](https://github.com/adachi6k/ScreenV) | 協調シミュレーション、138K の基板定義、ゲーム用ホスト | シミュレーション版は 2d9af31。実機用配布版は別途必要で、配布版の LICENSE は Apache-2.0。THIRD_PARTY.md と個別表示も参照 |
| [V9968_Cartridge](https://github.com/hra1129/V9968_Cartridge/tree/df8a0f1cc4d410968a1e6298f0ee2464521c9f4c) | VDP、Geo3D、HDMI | ルートに MIT 表示。Geo3D に Alex Moncks の MIT 表示。VDP は下記の例外あり |
| J-7SYSTEM WORKS LIMITED | 上記ツリーの `hdmi_tx_gw_patched.vhd` | MIT、Copyright (c) 2022 J-7SYSTEM WORKS LIMITED。HDMI に関する権利は別途確認 |

実機版が参照する `vdp_command.v`、`vdp_timing_control_ssg.v`、
`vdp_color_palette.v` には上流の個別ヘッダーがある。ScreenV 配布版の
`docs/notices/VDP-header.txt` に記載された表示条件と商用利用時の書面許可に注意する。
実機向け成果物を配布する際は、利用版のヘッダーと付属文書を再確認する。

## ソフトウェアとデータ

- `make check` と `make game-demo` はリポジトリ内の C と Python だけで処理する。
  [試聴用MP4](docs/audio/demo.mp4) と [MP3](docs/audio/demo.mp3) は同梱の楽譜と音源バンクをC参照版で演奏し、FFmpegで変換した。
  映像とサムネイルの生成には Pillow、NumPy とローカルの DejaVu フォントを使用する。
- FM Recital は1894年版のメヌエットと John Stark 版の Maple Leaf Rag の公開譜をもとにした。
  [版・ページ・編曲範囲](docs/recital.md#楽譜の出典)を参照。外部録音は同梱しない。
- Gowin EDA、FTDI D2XX、FFmpeg や各ツールの実行ファイルは同梱しない。
  依存するツールの導入手順は [ビルドガイド](docs/build.md) に記載する。
