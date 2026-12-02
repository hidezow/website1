#!/usr/bin/env python3
"""本文HTMLとメタ情報から記事ページを組み立て、一覧カードと tools/site.py の ARTICLES に登録する。

使い方:
  python3 tools/new_article.py <slug> <本文HTMLのパス> <メタファイルのパス> <導線先商品キー> "<カード用の説明文>" [--owner-story]

  slug     例: article-sales-6(カテゴリーは slug の2番目の語:sales / marketing / repeat)
  メタ     1行目=タイトル、2行目=meta description
  商品キー templatePack / genkaSheet
  画像     assets/img/<カテゴリー>-<番号>.jpg を先に置いておくこと(なければエラー)
  --owner-story  店主の実体験記事(日付行に「店主の実体験」を付ける)

実行後は python3 tools/site.py → python3 tools/verify.py の順で確認する。
"""
import datetime
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAT_LABEL = {"sales": "売上アップ", "marketing": "新規集客", "repeat": "リピート対策"}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    owner_story = "--owner-story" in sys.argv
    if len(args) != 5:
        sys.exit(__doc__)
    slug, body_path, meta_path, product, card_desc = args
    cat = slug.split("-")[1]
    img = f"assets/img/{slug.replace('article-', '')}.jpg"
    if cat not in CAT_LABEL:
        sys.exit(f"カテゴリーが不明です: {cat}")
    if not (ROOT / img).exists():
        sys.exit(f"アイキャッチ画像がありません: {img}")
    if (ROOT / f"{slug}.html").exists():
        sys.exit(f"{slug}.html は既にあります")
    title, desc = [l.strip() for l in pathlib.Path(meta_path).read_text(encoding="utf-8").splitlines()[:2]]
    body = pathlib.Path(body_path).read_text(encoding="utf-8").rstrip()
    d = datetime.date.today()
    date_line = f"公開日: {d.year}年{d.month}月{d.day}日" + (" ／ 店主の実体験" if owner_story else "")

    # ひな形は既存記事(ヘッダー・サイドバー・フッターは site.py が揃える)
    t = (ROOT / "article-sales-1.html").read_text(encoding="utf-8")
    t = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)} - 飲食店経営のミカタ</title>", t, count=1)
    t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(desc)}">', t, count=1)
    t = re.sub(r'(<header class="article-header">\s*<p class="category )[^"]*(">)[^<]*(</p>)',
               rf"\g<1>category-{cat}\g<2>{CAT_LABEL[cat]}\g<3>", t, count=1)
    t = re.sub(r'(<header class="article-header">.*?<h1>).*?(</h1>\s*<p class="article-meta">).*?(</p>)',
               lambda m: m.group(1) + html.escape(title) + m.group(2) + date_line + m.group(3), t, count=1, flags=re.S)
    t = re.sub(r'<img src="[^"]*" alt="[^"]*" class="article-eyecatch">',
               f'<img src="{img}" alt="{html.escape(title)}" class="article-eyecatch">', t, count=1)
    t = re.sub(r'(<div class="article-body">).*?(\n\s*</div>\s*</article>)',
               lambda m: m.group(1) + "\n" + body + m.group(2), t, count=1, flags=re.S)
    (ROOT / f"{slug}.html").write_text(t, encoding="utf-8")

    # site.py の ARTICLES に登録
    sp = ROOT / "tools/site.py"
    s = sp.read_text(encoding="utf-8")
    if f'"{slug}"' not in s:
        s = s.replace("ARTICLES = {\n", f'ARTICLES = {{\n    "{slug}": ("{cat}", "{product}"),\n', 1)
        sp.write_text(s, encoding="utf-8")

    # トップ(新着の先頭)とカテゴリーページにカードを追加
    card = f'''<a href="{slug}.html" class="article-card">
                    <img src="{img}" loading="lazy" alt="" class="article-card-image">
                    <div class="article-card-content">
                        <span class="category category-{cat}">{CAT_LABEL[cat]}</span>
                        <h3>{html.escape(title)}</h3>
                        <p>{html.escape(card_desc)}</p>
                    </div>
                </a>
                '''
    for page in ["index.html", f"category-{cat}.html"]:
        p = ROOT / page
        h = p.read_text(encoding="utf-8")
        if f'href="{slug}.html"' in h:
            continue
        h = re.sub(r'(<div class="article-grid">\n)', lambda m: m.group(1) + "                " + card, h, count=1)
        p.write_text(h, encoding="utf-8")
    print(f"作成: {slug}.html / {img} / カード追加: index.html, category-{cat}.html")
    print("次: python3 tools/site.py → python3 tools/verify.py")


if __name__ == "__main__":
    main()
