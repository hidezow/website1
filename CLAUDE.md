# 飲食店経営のミカタ ― AI運営マニュアル

このリポジトリは、飲食店オーナー向けメディア兼「自社デジタル商品の販売サイト」です(GitHub Pages / main ブランチで公開)。
目標は月商10万円。アフィリエイトはしません。

## 作業を始める前に必ず読む(順番どおり)
1. `ops/RULES.md` ― 運営ルール(特に B章「誠実さ」)
2. `ops/FAILURES.md` ― 過去の失敗。同じ失敗を繰り返さない
3. `ops/pdca/` の最新ファイル ― 前回の「次にやること」
4. `ops/KPI.md` ― 数字
5. 定例作業なら `ops/playbooks/weekly-cycle.md` の手順どおりに進める

## 構成
- `ops/INTEGRATION.md` 飯テロAI(Instagram)・Muse との連携ルール。オーナーの窓口はこのセッション
- `ops/ORG.md` 仮想の部署と社員・決裁ルール / `ops/STRATEGY.md` 事業戦略 / `ops/CONTENT_PLAN.md` 記事企画台帳
- `site-config.js` 販売URL・LINE・GA4の設定(オーナーが編集) / `shop.js` ボタンの配線と計測
- `tools/site.py` 全ページのナビ・フッター・CTA・sitemap を一括適用(冪等)。HTMLを足したら必ず実行
- `tools/verify.py` 公開前の最終チェック。main に公開する前に必ず実行し、「結果: OK」以外なら公開しない
- `.claude/skills/owner-story-article/` オーナーの実体験を記事にする手順(公開はオーナーの「公開して」の後だけ)
- `assets/img/` Higgsfield生成画像 / `assets/downloads/` 無料配布物
- `products/` 商品の作業場所。**有料ファイル本体は .gitignore で除外**(公開リポジトリのため)

## 作業の終わりに
- 失敗・想定外があれば `ops/FAILURES.md` に記録し、必要ならルールを追加する
- `ops/pdca/YYYY-MM-DD.md` を残す
