# SoundV の 16 レジスタ版と P 拡張

> 旧small4・small4eの検討記録。以下のP仕様の記述も当時の調査に基づく。[現在のSmall DSP](../rtl/README.ja.md)はZba、Zicond、Zilx草案0.9のRV32全8命令、P草案0.61の5命令と飽和フラグを実装している。 新規導入は[標準音源ガイド](standard.md)を参照。

2026-12-27 の比較。基準は [small4](compact-lm.md)。いずれも 4 エントリ IFU、縮小 CSR、2R1W、固定遅延 1 ポート RAM、Zmmul、同じパイプラインを使用した。P 命令は含めていない。

## 合成実測

| 構成 | LUT1 / 2 / 3 / 4 | LUT 合計 | FF | ALU | MULT18X18 | RAM16SDP4 |
|---|---|---:|---:|---:|---:|---:|
| small4、32 本 | 293 / 495 / 1331 / 1802 | 3921 | 1755 | 364 | 4 | 57 |
| small4e、16 本 | 347 / 485 / 1268 / 1706 | 3806 | 1737 | 364 | 4 | 41 |

GW1N、Yosys 0.70+post、平坦化した CPU と RAM 接続ロジックを比較。16 KiB RAM 本体や周辺回路は除外。115 LUT（2.9%）、18 FF、分散 RAM 16 個（28.1%）の削減。RF 部分の分散 RAM は 32 から 16 個へ半減する。RF 単体での合成差を CPU 全体の節約量に足すことはできない。面積目標 2000 LUT は CPU 単体で 1806 LUT 超過。物理占有率、Fmax は未測定。

### 実装範囲

[RV32E の仕様](https://docs.riscv.org/reference/isa/unpriv/rv32e.html) では x0〜x15 が使用でき、x16〜x31 の指定は予約。SoundV の試験版は上位レジスタ指定に対して不正命令例外を選択した。デコーダで有効なレジスタフィールドを検査し、即値やオフセットは維持する。misa.E をセットし misa.I をクリア。RF を 16 語に、RVT を x1〜x15 の 15 個の所有ビットに縮めた。元の 5 bit のモジュール境界を維持し、デコード後のレジスタ番号の上位ビットを 0 にして合成での最適化に任せた。LM 本体のツリーは変更しない。

## PCM 性能

GCC 13.2、-O2。従来の RV32IM / ILP32 バイナリは除算を使わず、比較先は rv32e_zmmul / ilp32e で再ビルドした。手元の GCC は E 版の ELF 属性を rv32e1p9_zmmul1p0 と出力した。最新版 ISA 全体の適合試験は未実施。

| ch | 32 本 平均 cycles | 16 本 平均（最小〜最大） | ELF text B 32→16 本 | 静的スタック B 32→16 本 |
|---|---:|---:|---:|---:|
| 4 | 170.06 | 174.06（171〜177） | 532→536 | 32→20 |
| 8 | 298.06 | 299.06（296〜302） | 496→504 | 32→16 |
| 16 | 553.94 | 554.94（552〜558） | 496→504 | 32→16 |
| 32 | 1065.89 | 1066.89（1064〜1070） | 496→504 | 32→16 |

各行 128 フレーム、関数先頭の commit 間隔 127 個。BSS と出力ハッシュは共通。両 ABI で mix_frame は 196 B、スタック 0 B。呼出側のコードは異なり、4ch の E 版では関数初回到達後にスタックへ 127 回書き込む。測定器は GCC が報告したスタック範囲を分けて計数し、それ以外の位相・出力書込みはアドレス、順番、値を C と照合する。50 MHz 換算では 16 本版の 8ch は 28.7%、16ch は 53.3%。FM・フィルタなどでのレジスタ不足は未測定。

[予約レジスタ試験](../tests/rv32e.S) は上位番号指定をエンコードするため I 版アセンブラを使用。rd、rs1、rs2、ロード・ストア、分岐、JALR、CSR、除算の mcause と mepc、復帰後の状態、5 bit 即値の合法性を検査する。[負荷試験](../tests/wb_stress.py) は E 版のアセンブラで 2048 命令を生成し、16 本 × 16 回の値を Python モデルと照合する。

## P 拡張の公式状況

- [公式リリース](https://github.com/riscv/riscv-p-spec/releases/tag/v0.6-internal-review) は 0.6 の内部レビュー版。[作業原稿](https://raw.githubusercontent.com/riscv/riscv-p-spec/master/P-ext-proposal.adoc) は 2026-12-17 改訂の 0.61、Developed、安定化中。凍結や批准の完了は確認できない。[RISC-V International の TG 計画](https://riscv.atlassian.net/wiki/spaces/RQGN/pages/2408087555/PoW%2B-%2BPacked%2BSIMD%2BP%2BTG) には理事会批准の見込みが 2027-04-29 とある。確定日ではない。
- [0.61 原稿](https://github.com/riscv/riscv-p-spec/blob/master/P-ext-proposal.adoc) の冒頭には `RV32 (RV32E?) and RV64` と記されている。E 対応を確定事項として扱えない。E は I に追加する機能ではなく 16 本の基本 ISA。P は既存の整数レジスタを使うため、16 本でも 1 語に 16 bit × 2 レーンを保持できる。
- 同原稿で P は Zmmul、Zba、Zbb に依存する。0.61 は飽和の累積フラグを xsat と xcsr の bit 0 で共有する。両 CPU とも Zba/Zbb とこの CSR 状態を省いており、P 全体の実装には追加面積が必要。古い計画文書の vxsat 表記より現行原稿を優先した。
- [命令定義](https://raw.githubusercontent.com/riscv/riscv-p-spec/master/P-ext-proposal.adoc) の MUL.H00、MUL.H01 は 1 宛先で、2R1W に合わせやすい。PWMUL.H は 2 個の 32 bit 積を連続する偶数・奇数レジスタ対に書く。対番号 0 への結果は破棄される。E にこの規則を当てはめる仮定では書込先は x2:x3〜x14:x15 の 7 対。[ILP32E の ABI](https://github.com/riscv-non-isa/riscv-elf-psabi-doc/blob/master/riscv-cc.adoc) で sp、gp、tp を避けると x6:x7〜x14:x15 の 5 対が残り、これも生存値次第でさらに減る。1W では 2 回の書込みと途中状態の保護が必要。これは 32 本版にも共通する。

当面は small4 を P 評価基準に維持し、分散 RAM が制約なら small4e を選ぶ。P の正式な E 対応、依存拡張のコスト、レジスタ圧の高い処理を確認するまで 16 本に固定しない。候補命令だけを試した場合は P 準拠を表明しない。
