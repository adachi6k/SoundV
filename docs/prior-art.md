# 先行例と命令拡張

> 以下は当時の構成・測定記録です。現行の [LM Small 組み込み手順](../rtl/README.ja.md) と [再測定結果](regression.md) を参照してください。

## 公開資料による比較

2026-12-27 調査。各行はリンク先の公称値・報告値。未確認は参照資料から同定できなかった項目。SoundV と同条件の再合成や速度測定は実施していない。

| 対象 | 構成・性能 | 面積 | ライセンスと SoundV への示唆 |
|---|---|---|---|
| [TangNanoFaust](https://github.com/pschatzmann/TangNanoFaust) | Tang Nano 20K、Faust を独自浮動小数点 DSP で実行。48 MHz、48 kHz で 1000 cycles/frame、正弦 10 声で半分未満 | 同構成の LUT 未確認 | [Apache-2.0、SDRAM コントローラに GPLv3 の例外](https://github.com/pschatzmann/TangNanoFaust/blob/main/docs/licensing.md)。実行時差替えの直接の先例。SoundV は標準 C と小規模デバイスで比較する |
| [Tiliqua](https://apf.audio/modules/current/tiliqua/) | ECP5、4 入出力ずつ、192 kHz 対応。RISC-V で UI、ハード DSP で音声処理する例 | デザイン別 LUT 未確認 | [主に CERN-OHL-S-2.0、一部 BSD-3-Clause](https://github.com/apfaudio/tiliqua#license)。制御用 CPU を置く場合との役割分担を比較 |
| [Noaidi](https://github.com/Thorwegian/noaidi-fpga-synth) | Tang Nano 20K と ESP32。32 声、各 8 ユニゾン、96 kHz、ハードウェア ADSR | LUT 未確認 | CERN-OHL-S v2。専用回路の並列性が強い。PCM の声数とは直接比較できない |
| [Tang-Nano MIDI Sounder](https://github.com/kingyoPiyo/Tang-Nano_MIDI_Sounder) | GW1N-1、16ch × 4 音、562.5 kHz、ΔΣ 出力 | 340 LUT、102 ALU、146 レジスタ、4/4 BSRAM | MIT。固定機能なら小規模にできる実例。RAM も比較する |
| [Nuclei Audio Library](https://github.com/Nuclei-Software/nuclei-audio-library) | P/V 向けコーデックや SpeexDSP、Opus 等。対象 PCM カーネルの cycles 未確認 | ソフトウェア単体の LUT は対象外 | トップレベル Apache-2.0。個別コーデックの条件を要確認。将来のソフトウェア最適化の比較先 |

CPU 方式の仮説は、同時使用しない機能の間で演算器と RAM を使い回し、音源アルゴリズムと制御を C で更新できること。専用 PCM のみの面積や、固定 DSP による高密度な並列処理での優位は示せていない。実行時ロード自体は TangNanoFaust にもある。

既存資産の扱いは 開発版の `LM LICENSING.md` に従う。LM オリジナルは原則 Apache-2.0、multiport_ram.sv は MIT、比較用 OBI 構成で読み込む riscv-dbg の dm_pkg.sv は Solderpad Hardware License 0.51。ScreenV のルートに LICENSE は確認できず、参照に限定した。外部 RTL や音源コードは同梱していない。

## RISC-V P の状況
[RV32E との関係と公式の批准見通し](rv32e.md) も参照。

[公式リリース](https://github.com/riscv/riscv-p-spec/releases) の 0.6 は Developed、安定化段階。[作業原稿](https://github.com/riscv/riscv-p-spec/blob/master/P-ext-proposal.adoc) の改訂履歴は 2026-12-17 の 0.61 で飽和報告を xsat に変更。未批准のため命令名、符号化、CSR を固定 ABI にしない。

[公式リポジトリのツール一覧](https://github.com/riscv/riscv-p-spec#toolchain-implementations) は 0.21 用 RuyiSDK GCC、binutils、QEMU と旧系列 0.9.11 を区別する。[Nuclei の既存 DSP 実装](https://doc.nucleisys.com/nuclei_spec/isa/dsp.html) も現行草案との互換性は未確認。手元で空の C を `-march=rv32imp -mabi=ilp32` でコンパイルすると GCC 13.2 + binutils 2.42 はアセンブラで既定の P 版が見つからず、GCC 15.2 はオプション段階で拒否した。これは各環境の既定指定の試験。0.61 対応 RTL、LLVM、Whisper の対応範囲は未確認。

## 動的プロファイルからの選定

8ch の関数内 128 回、計 24,768 命令。lw 4096、lh 3072、sw 1024、mul 2048、srai 2304、add 4352。ロード 28.9%、乗算 8.3%。逆アセンブル上の内側は 21 命令/声で、7 ロード、1 ストア、2 乗算。命令比率はストール時間を表さない。

1. 第一候補は RV32 の `MUL.H00` と `MUL.H01`。符号付き標本の下位半語と左右ゲインの下位・上位半語からそれぞれ 32 bit の積を得る。ゲインを整列した 1 語としてロードすれば lh 2 回を lw 1 回に置換できる。8ch で 8 命令/フレーム削減見込み。C の型別名規則を守るため次版は明示的なパック表現を使う。既存 MLU の入力半語選択と符号拡張で試す。
2. `SATI` は最終左右の 16 bit 飽和に使える。分岐と定数生成を削れるが 1 フレーム 2 回に限られ、xsat 更新と例外処理を含めたコストを確認する。
3. `PWMUL.H` は標本を複製し、ゲイン対と 2 レーンの符号付き拡幅積を計算できる。既存の 4 個の部分積器のうち 2 個を流用する案。符号補正、標本複製、レジスタ対への書戻し、バイパス、ハザード制御を要する。まず 1 の案と比較する。

`PM2ADD.H` は左右が混ざる水平和になり、声を対に組み直しても積ごとの切捨てが変わる。`PMULQ.H` の狭い結果も下位精度を失うため参照版には採用しない。P 命令の効果は全て推定。面積が制約の間は標準 RV32IM を維持する。
