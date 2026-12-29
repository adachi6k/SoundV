# 構成案と評価記録

> 以下は当時の構成・測定記録です。現行の [LM Small 組み込み手順](../rtl/README.ja.md) と [再測定結果](regression.md) を参照してください。

以降は初回の OBI 構成の記録。後続の [直結・Zmmul・専用回路の比較](area-comparison.md) で面積と動作を追加検証した。

## 参照した実装

指定の `../LM` は存在しなかった。ScreenV `2d9af31` の gitlink と一致する 開発版の `LM e6b08e2` を `../ScreenV/external/LM` から読み取った。別ブランチや upstream 最新版との一致は未確認。

- LM の `src/LM.sv` は RV32IM を基本とし、`dvu` が常設。Zmmul 専用の切替はない。`src/mlu.sv` は 16×16 の部分積 4 個と符号補正を使う。9K の `rtl.f` から単一要求の `lsu_area.sv` と `rf_2r2w_multiport.sv` を含む CPU 部分を使用した。
- `cosim/README.md` に Whisper と cosim-arch-checker による命令照合環境がある。今回はサイクル計測に Verilator の実 RTL を使い、機能はホスト C と比較。ISS 照合は未実施。LM の `target/tangnano9k/scripts` に OSS と Gowin EDA の両フロー、`scripts/uart_loader.py` に転送手段がある。ボード全体のビルドは実行していない。
- [ScreenV](https://github.com/adachi6k/ScreenV/tree/2d9af31) の Makefile は Verilator と RISC-V GCC を使用。`sim/screenv_sim.sv` は LM の統合 OBI、obi_cut、64 KiB SRAM (0x20000000)、描画窓 (0x10000100、32 B) を接続する。`docs/memory-map.md` の 0x10000200〜0x100002ff は予約。現状のシミュレータに音源デコードはない。統合には領域属性、デコーダ、応答順序、未実装アドレスのエラー試験が必要。

## 本体の初期案

実装済みの範囲と試験用レジスタの定義は [ScreenV 音源テスト](screenv-audio.md) を参照。

```text
ScreenV OBI / UART adapter -> host registers -> command FIFO -> LM
                                 |                              |
                           stopped upload -> local 16 KiB RAM <-+
LM -> stereo PCM FIFO -> sample timer / ready-valid -> HDMI Audio or I2S
```

レジスタ案はベース相対、32 bit 整列。+0x00 CONTROL (停止・起動)、+0x04 STATUS (停止完了・満杯・欠損)、+0x08 CMD (32 bit 単位)、+0x0c ADDR、+0x10 DATA (書込後 4 増加)。PCM FIFO は LM ローカルの出力側。初期案はコマンド 4 語、PCM 8 フレーム。満杯時は送信側を待たせ、欠損時は無音を出し sticky フラグを立てる。停止中のコマンド書込はエラーにしてバス停止を防ぐ。

停止要求後はミュートし、進行中の転送を完了して CPU をリセット保持、FIFO と位相を初期化する。停止完了後だけ RAM をホストに切り替える。範囲外と非整列を拒否し、書込・照合後に先頭から再起動する。単一ポートを時分割でき、実行中の自己書換えは不要。UART 版には CPU 停止中にも動く受信手段が必要。LM の Boot ROM 方式との面積差を測る。異クロックの出力には外部アダプタで非同期 FIFO または音声クロックからの要求同期を使い、独立発振器間の長期ドリフトも検証する。

## 測定範囲

`bench/core.sv` で LM_obi_wrapper の B、BTB、Zicond、A、debug を無効化。U/S、PMA、PMP、精密メモリ、キャッシュ、Sv32 は既定の無効、OBI 最大未完了数 8。割込と時刻入力はゼロ。既存スイッチによる小面積構成であり、最小面積の証明はない。

`make bench` は RV32IM/ILP32、GCC 13.2 -O2。0x80000000 に 16 KiB の統合 RAM、外部 OBI は毎サイクル受理、翌サイクル応答。0x10000000 はテスト終了専用。共有疑似標本 256 個を異なる位相・速度・音量で 128 回ミックスし、出力を RAM に保存。commit 段の有効 PC が関数先頭に到達する隣接間隔 127 個を測る。呼出、復帰、出力保存、外側ループを含む。初期化、ハッシュ計算、実 FIFO、外部待ち時間、割込は含まない。

| ch | 平均 cycles/frame | 最小〜最大 | 50 MHz 時の平均負荷（推定） | ELF text B | BSS B | 出力ハッシュ |
|---:|---:|---:|---:|---:|---:|---|
| 4 | 167.08 | 164〜173 | 16.0% | 532 | 1104 | 85a5232c |
| 8 | 295.09 | 292〜301 | 28.3% | 496 | 1184 | 20e5e6e1 |
| 16 | 550.96 | 548〜556 | 52.9% | 496 | 1344 | 11af9dc7 |
| 32 | 1062.91 | 1060〜1069 | 102.0% | 496 | 1664 | 4ea93998 |

全件ホスト版とハッシュ一致。最大はこの入力での観測値。全経路の上限は未確定。関数単体は全件 196 B、data は 0 B。BSS は入力 512 B、出力 512 B、各声 20 B。GCC の静的スタック報告は start 32 B、mix_frame 0 B。text + BSS + 32 B は順に 1668、1712、1872、2192 B（整列隙間等を除く見積り）。実行時のスタック最大深度は未測定。独立標本を持たせる場合は共有 512 B を全標本の合計に置換する。

## 合成実測

`make synth` の GW1N 向け synth_gowin 結果。CPU と統合 OBI のみ。テスト RAM、ローダ、タイマー、FIFO、音声出力を含まない。

| マッピング | LUT1 / 2 / 3 / 4 | 合計 | FF | ALU | MULT18X18 | RAM16SDP4 |
|---|---|---:|---:|---:|---:|---:|
| Yosys 0.70+post | 464 / 666 / 2425 / 2971 | 6526 | 2897 | 838 | 4 | 107 |
| 参考、0.54+15 のみ | 526 / 1158 / 3349 / 4689 | 9722 | 2897 | 970 | 0 | 107 |

旧版は PATH の先頭を OSS CAD Suite 20250615 にして測定。LUT 合計には ALU、広幅 MUX、分散 RAM を加えていない。物理使用率は配置配線後に判定する。DSP 推論ありでも暫定上限の 3.26 倍。版間差にはマッピング全体の違いも含まれる。50 MHz 達成と 9K への搭載可否は未測定。
