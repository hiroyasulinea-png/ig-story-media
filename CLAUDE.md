# ig-story-media

CLUB LOX（エルコレ / L's collection）向けの Instagram ストーリー用動画・画像を作るリポジトリ。

## 「LOXデザインで」と言われたら

`media/reference/lox/` の参考素材（同店の X 投稿）を必ず開いて見てから作る。
下のルールは参考素材から読み取ったもの。迷ったら参考素材の見た目を優先する。

### 参考素材

| ファイル | 見どころ |
|---|---|
| 01_special_highlight_ruby_gold_filigree.jpg | 赤いルビー調の英字＋金の唐草彫刻の英字、金のバラの装飾 |
| 02_shinshun_gold_brush_event.jpg | 金の筆文字の見出し、金の極太明朝の日付、赤い太明朝の告知文、「—— 20:00OPEN ——」の線囲み |
| 03_recruit_red_brush_info_boxes.jpg | 赤いかすれ筆文字、白金の極太明朝、赤地に金枠の情報ボックス3つ、虫眼鏡付きの LINE 検索バー |
| 04_graduation_pink_crystal_gold_mincho.jpg | ピンクのクリスタル文字、金の明朝の名前、金の英数字の日付 |
| 05_graduation_gold_engraved_kanji.jpg | 金の彫刻模様入りの漢字、赤金の日付、名前の明朝＋英字ルビ |
| 06_sansen_gold_brush_textured.jpg | ざらついた金箔の筆文字、火花 |
| 07_banner_lox_rengougun.jpg | 横長バナー、白金の明朝の見出し、炎 |
| 08_10man_gold_filigree_numbers.jpg | 金の唐草彫刻＋宝石入りの数字、縦書きの金の明朝 |
| 09_birthday_engraved_kanji_brush.png | 金の彫刻漢字、赤い筆記体の英字、金の筆文字 |
| 10_first_price_1000yen_story.mp4 | 初回料金ストーリーの見本（1000円の唐草数字、暗い板に金の二重枠） |
| 11_bg_minami_center_story.mp4 | ロゴと下部テキストが入った背景動画（#ミナミの中心地 / club LOX） |

### 全体の雰囲気
- 黒〜暗い赤茶の背景に、金・赤・オレンジの光。炎、火花、金の粒子、レンズフレア、バラや花びら。
- 高級感、ゴージャス、派手。余白は少なめで、見出しを大きく。

### 文字の種類（使い分け）
1. **見出しの数字・英字・名前** → 金の唐草彫刻の文字（細い白金の縁の中に金の唐草模様、宝石のきらめき）。例: 1000円、10万人、NAOYA。
2. **日本語の見出し・告知** → 極太で太細のはっきりした明朝体（Zen Old Mincho 900 など）。白〜シャンパンゴールドのグラデーションに金箔のまだら模様、細い金の縁、オレンジの光。濃い縁取りは付けない。例: 初回料金、160坪豪華内装、圧倒的な、2027年1月10日。
3. **気持ちを伝える大見出し** → 筆文字（金箔、または赤のかすれ）。例: 新春、参戦、ブランク。
4. **強調したい告知** → 赤の太明朝（白〜金の縁）。例: 鏡開き実施/祝い酒ご提供。LINE などの窓口名は黄色。
5. **飾りの英文** → 字間を広くとった小さな英字のセリフ体（"L's collection is finally in Osaka! ..." の段落、"CLUB LOX"）。

### 部品
- 枠: 暗い半透明の板（角は内側に丸くえぐれた形）に金の二重線、角に渦巻きの飾り。または赤地に金枠の四角いボックス。
- 区切り: 「—— テキスト ——」の金や赤の細線、中央にひし形。
- 見出しの左右に金の唐草のつる飾り。
- LINE 誘導は虫眼鏡アイコン付きの検索バー風の帯。
- 画面下部はロゴ＋英文段落＋「CLUB LOX / L'S COLLECTION / エルコレ」。ロゴは描き起こさず、支給の素材や背景に入っているものを使う。

### 文言のルール
- 料金は3桁ごとにコンマを付ける（1,000円 / 3,000円 / 10,000円）。

## 書き出しの仕様
- ストーリー: 1080×1920（9:16）、MP4（H.264 / yuv420p）、24fps。背景動画の長さに合わせる（見本は10秒）。
- 上部のロゴと下部の固定テキスト（#ミナミの中心地 / club LOX）に文字を重ねない。

## 作成スクリプト
- `scripts/make_story.py` — 背景動画に文字や枠を重ねて書き出す。
  - 動画: `python3 scripts/make_story.py <背景.mp4> <出力.mp4>`
  - 1コマの確認: `python3 scripts/make_story.py <背景の静止画.png> <出力.png> preview <フレーム番号>`
- フォントは `scripts/fonts/` にある（Shippori Mincho B1、Zen Old Mincho、Cinzel、Playfair Display、Yuji Boku、Potta One。いずれも SIL Open Font License）。
- `scripts/make_variants.py` — 選べる初回料金プランの4パターン（A 金の唐草数字 / B 赤×金のボックス / C 金の筆文字 / D ルビーのクリスタル）。
  - `python3 scripts/make_variants.py <背景.mp4> media/variants [A B C D]`（`preview` を付けると1コマの PNG）
- `scripts/loxfx.py` — 共通の文字・飾りの効果（lux_text 白金の明朝、ornate_text 唐草彫刻、facet_text ルビー/金のカット面、brush_text 金箔/赤の筆文字、red_box、search_bar、line_title、plaque）と動画の書き出し（render）。新しい動画や画像はこれを使って作る。
- 書き出したものは `media/` に置く。
