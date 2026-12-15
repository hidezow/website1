#!/usr/bin/env python3
"""サイト共通パーツの一括適用ツール(何度実行しても同じ結果になる=冪等)。

使い方:  python3 tools/site.py
- 全HTMLのナビ・フッター・スクリプト読込を共通化
- 記事ページに アイキャッチ画像 / 無料チェックリスト導線 / 商品CTA / meta description を付与
- トップ・カテゴリーの記事カード画像を assets/img/ に差し替え
- sitemap.xml を再生成
新しい記事を追加したら ARTICLES に1行足してから実行する(ops/playbooks/weekly-cycle.md 参照)。
"""
import html
import json
import pathlib
import re
import datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE_URL = "https://hidezow.github.io/website1/"

# slug: (カテゴリ, 導線先商品キー)
ARTICLES = {
    "article-sales-8": ("sales", "genkaSheet"),
    "article-marketing-7": ("marketing", "templatePack"),
    "article-sales-7": ("sales", "genkaSheet"),
    "article-marketing-6": ("marketing", "templatePack"),
    "article-repeat-5": ("repeat", "templatePack"),
    "article-sales-6": ("sales", "genkaSheet"),
    "article-marketing-5": ("marketing", "templatePack"),
    "article-sales-1": ("sales", "genkaSheet"),
    "article-sales-2": ("sales", "genkaSheet"),
    "article-sales-3": ("sales", "genkaSheet"),
    "article-sales-4": ("sales", "genkaSheet"),
    "article-sales-5": ("sales", "genkaSheet"),
    "article-marketing-1": ("marketing", "templatePack"),
    "article-marketing-2": ("marketing", "templatePack"),
    "article-marketing-3": ("marketing", "templatePack"),
    "article-marketing-4": ("marketing", "templatePack"),
    "article-repeat-1": ("repeat", "templatePack"),
    "article-repeat-2": ("repeat", "templatePack"),
    "article-repeat-3": ("repeat", "templatePack"),
    "article-repeat-4": ("repeat", "templatePack"),
}

PRODUCT_CTA = {
    "templatePack": dict(
        img="assets/img/product-template-pack.jpg",
        label="この記事を、今日の実践に",
        title="飲食店の販促テンプレート集 56",
        text="看板コピー、LINE配信12ヶ月分、サンキューレター、口コミ返信、接客トークまで。【】を書き換えるだけで使える文例を56本まとめました。",
        anchor="template-pack",
    ),
    "genkaSheet": dict(
        img="assets/img/product-genka-sheet.jpg",
        label="数字の見える化を、5分で",
        title="原価計算＆メニュー分析シート",
        text="食材を登録するだけで、メニューごとの原価率・推奨売価・「看板商品/見直し候補」の分類まで自動計算。Excel・Googleスプレッドシート対応。",
        anchor="genka-sheet",
    ),
}

NAV = """<nav class="main-nav">
                <ul>
                    <li><a href="category-sales.html">売上アップ</a></li>
                    <li><a href="category-marketing.html">新規集客</a></li>
                    <li><a href="category-repeat.html">リピート対策</a></li>
                    <li><a href="free-checklist.html">無料チェックリスト</a></li>
                    <li><a href="shop.html" class="nav-shop">教材ストア</a></li>
                </ul>
            </nav>"""

FOOTER = """<footer class="site-footer">
        <div class="container">
            <ul class="footer-links">
                <li><a href="shop.html">教材ストア</a></li>
                <li><a href="free-checklist.html">無料チェックリスト</a></li>
                <li><a href="#" data-contact>お問い合わせ</a></li>
                <li><a href="tokushoho.html">特定商取引法に基づく表記</a></li>
                <li><a href="privacy.html">プライバシーポリシー</a></li>
            </ul>
            <p>&copy; 2026 飲食店経営のミカタ. All Rights Reserved.</p>
        </div>
    </footer>"""

SCRIPTS = '<script src="site-config.js"></script>\n    <script src="shop.js"></script>'

SHOP_WIDGET = """<div class="widget sidebar-shop">
                <h3 class="widget-title">教材ストア</h3>
                <a href="shop.html" data-track="sidebar_shop"><img src="assets/img/product-template-pack.jpg" alt="飲食店の販促テンプレート集 56 の表紙"></a>
                <p>記事のノウハウを、そのまま使える形に。テンプレート集・原価計算シートを販売しています。</p>
                <a href="shop.html" class="btn-contact" data-track="sidebar_shop">教材を見る</a>
            </div>
            <div class="widget">
                <h3 class="widget-title">無料チェックリスト</h3>
                <p>お店の弱点が5分でわかる「繁盛店セルフ診断チェックリスト30」(PDF)を無料で配布中。</p>
                <a href="free-checklist.html" class="btn-contact" data-track="sidebar_checklist">無料でダウンロード</a>
            </div>"""


def sub_once(pattern, repl, text, flags=re.S):
    return re.sub(pattern, repl, text, count=1, flags=flags)


def common(text):
    # 古いインラインCSSのページを共通スタイルに統一
    if 'href="style.css"' not in text:
        text = sub_once(r"<style>.*?</style>", '<link rel="stylesheet" href="style.css">', text)
    text = sub_once(r'<nav class="main-nav">.*?</nav>', NAV, text)
    text = sub_once(r'<footer class="site-footer">.*?</footer>', FOOTER, text)
    if 'src="shop.js"' not in text:
        text = text.replace("</body>", "    " + SCRIPTS + "\n</body>", 1)
    # プロフィールの「ご相談はこちら」をお問い合わせ設定に接続
    text = text.replace('<a href="#" class="btn-contact">ご相談はこちら</a>',
                        '<a href="#" class="btn-contact" data-contact>ご相談はこちら</a>')
    if "sidebar-shop" not in text and '<div class="widget profile-widget">' in text:
        text = text.replace('<div class="widget profile-widget">',
                            SHOP_WIDGET + '\n            <div class="widget profile-widget">', 1)
    return text


def card_images(text):
    # 記事カードの画像を、リンク先記事の専用画像に差し替える
    def repl(m):
        slug = m.group(1)
        if slug not in ARTICLES:
            return m.group(0)
        img = f"assets/img/{slug.replace('article-', '')}.jpg"
        title = re.search(r"<h3>(.*?)</h3>", m.group(0), re.S)
        alt = html.escape(title.group(1).strip()) if title else ""
        return re.sub(r'<img src="[^"]*"(?: loading="lazy")*(?: alt="[^"]*")?',
                      f'<img src="{img}" loading="lazy" alt="{alt}"', m.group(0), count=1)
    return re.sub(r'<a href="(article-[a-z]+-\d+)\.html" class="article-card">.*?</a>', repl, text, flags=re.S)


def article(slug, text):
    cat, product = ARTICLES[slug]
    img = f"assets/img/{slug.replace('article-', '')}.jpg"
    title = re.search(r"<h1>(.*?)</h1>", text.split('class="article-header"')[1], re.S).group(1).strip()
    text = sub_once(r'<img src="[^"]*" alt="[^"]*" class="article-eyecatch">',
                    f'<img src="{img}" alt="{html.escape(title)}" class="article-eyecatch">', text)

    if '<meta name="description"' not in text:
        body = text.split('class="article-body"')[1]
        first_p = re.sub(r"<[^>]+>", "", re.search(r"<p>(.*?)</p>", body, re.S).group(1))
        desc = re.sub(r"\s+", "", first_p)[:110]
        text = text.replace('<meta name="viewport"', f'<meta name="description" content="{html.escape(desc)}">\n    <meta name="viewport"', 1)

    if "cta-mini" not in text:
        mini = """
                    <div class="cta-mini">
                        <p><strong>【無料】繁盛店セルフ診断チェックリスト30</strong> ― 集客・接客・リピート・数字管理の30項目で、お店の「伸びしろ」が5分でわかります。</p>
                        <a href="free-checklist.html" class="text-link" data-track="article_checklist">PDFを無料でダウンロードする →</a>
                    </div>
"""
        # 本文の2つ目のセクションの直後(=序盤〜中盤)に挿入
        idx = -1
        for _ in range(2):
            idx = text.find("</section>", idx + 1)
        if idx != -1:
            idx += len("</section>")
            text = text[:idx] + mini + text[idx:]
    if "cta-box" not in text:
        p = PRODUCT_CTA[product]
        box = f"""
                    <aside class="cta-box">
                        <img src="{p['img']}" alt="{p['title']}">
                        <div>
                            <span class="cta-label">{p['label']}</span>
                            <h3>{p['title']}</h3>
                            <p>{p['text']}</p>
                            <a href="shop.html#{p['anchor']}" class="btn-buy" data-track="article_cta_{product}">詳しく見る</a>
                        </div>
                    </aside>
"""
        text = sub_once(r"(\n\s*</div>\s*</article>)", box + r"\1", text)
    return text


# ===== SEO・SNSシェア用(OGP・canonical・構造化データ)=====
SITE_NAME = "飲食店経営のミカタ"
DEFAULT_OG_IMAGE = "assets/img/og-default.jpg"
PAGE_DESC = {
    "index.html": "焼肉ホルモン店を7年目まで続けてきた店主が運営する、小さな飲食店のための集客・リピート・利益改善のノウハウメディア。すぐ使える販促テンプレートや原価計算シートも販売しています。",
    "category-sales.html": "客単価・原価率・FLコスト・値上げなど、小さな飲食店が売上と利益を伸ばすための記事一覧です。",
    "category-marketing.html": "Googleマップ(MEO)・看板・口コミ返信・Instagramなど、小さな飲食店が新規のお客様を呼ぶための記事一覧です。",
    "tokushoho.html": "飲食店経営のミカタで販売するデジタル商品の、特定商取引法に基づく表記です。",
    "privacy.html": "飲食店経営のミカタのプライバシーポリシー(アクセス解析・商品の購入・お問い合わせ・アフィリエイトについて)です。",
    "category-repeat.html": "LINE公式アカウント・お見送り・アンケート・サンキューレターなど、お客様にまた来てもらうための記事一覧です。",
}


def seo_head(name, text):
    """<head> に OGP・canonical・構造化データを入れる(印の間を毎回作り直すので冪等)。"""
    if name in PAGE_DESC and '<meta name="description"' not in text:
        text = text.replace('<meta name="viewport"',
                            f'<meta name="description" content="{html.escape(PAGE_DESC[name])}">\n    <meta name="viewport"', 1)
    title_m = re.search(r"<title>(.*?)</title>", text, re.S)
    desc_m = re.search(r'<meta name="description" content="([^"]*)"', text)
    if not title_m:
        return text
    title = html.unescape(title_m.group(1).strip())
    desc = html.unescape(desc_m.group(1)) if desc_m else ""
    url = BASE_URL + ("" if name == "index.html" else name)
    eye = re.search(r'<img src="([^"]+)" alt="[^"]*" class="article-eyecatch">', text)
    image = BASE_URL + (eye.group(1) if eye else DEFAULT_OG_IMAGE)
    is_article = name.startswith("article-")
    e = lambda v: html.escape(v, quote=True)
    lines = [
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        f'<meta property="og:type" content="{"article" if is_article else "website"}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image}">',
        '<meta property="og:locale" content="ja_JP">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    if is_article:
        d = re.search(r"公開日: (\d+)年(\d+)月(\d+)日", text)
        h1 = re.search(r'<header class="article-header">.*?<h1>(.*?)</h1>', text, re.S)
        data = {
            "@context": "https://schema.org", "@type": "Article",
            "headline": html.unescape(h1.group(1).strip()) if h1 else title,
            "description": desc, "image": [image], "mainEntityOfPage": url,
            "author": {"@type": "Organization", "name": SITE_NAME, "url": BASE_URL},
            "publisher": {"@type": "Organization", "name": SITE_NAME, "url": BASE_URL},
        }
        if d:
            data["datePublished"] = f"{int(d.group(1)):04d}-{int(d.group(2)):02d}-{int(d.group(3)):02d}"
        lines.append('<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + "</script>")
    block = "<!-- seo:start -->\n    " + "\n    ".join(lines) + "\n    <!-- seo:end -->"
    if "<!-- seo:start -->" in text:
        text = re.sub(r"<!-- seo:start -->.*?<!-- seo:end -->", lambda m: block, text, count=1, flags=re.S)
    else:
        text = text.replace("</head>", "    " + block + "\n</head>", 1)
    return text


def related_block(slug, pages):
    """同じカテゴリーの記事2本+店主の実体験記事(または別カテゴリー1本)への「あわせて読みたい」。"""
    cat = ARTICLES[slug][0]
    num = lambda s: int(s.rsplit("-", 1)[1])
    same = sorted([s for s in ARTICLES if ARTICLES[s][0] == cat and s != slug and s in pages], key=num, reverse=True)[:2]
    others = [s for s in pages if re.search(r'class="article-meta">[^<]*店主の実体験', pages[s]) and s != slug and s not in same]
    if not others:
        others = sorted([s for s in ARTICLES if ARTICLES[s][0] != cat and s in pages], key=num, reverse=True)
    picks = same + others[:1]
    items = []
    for s in picks:
        h1 = re.search(r'<header class="article-header">.*?<h1>(.*?)</h1>', pages[s], re.S)
        items.append(f'<li><a href="{s}.html">{h1.group(1).strip() if h1 else s}</a></li>')
    return ('<!-- related:start -->\n                    <div class="related-box">\n'
            '                        <p class="related-title">あわせて読みたい</p>\n                        <ul>\n                            '
            + "\n                            ".join(items) +
            '\n                        </ul>\n                    </div>\n                    <!-- related:end -->')


def add_related(slug, text, pages):
    block = related_block(slug, pages)
    if "<!-- related:start -->" in text:
        return re.sub(r"<!-- related:start -->.*?<!-- related:end -->", lambda m: block, text, count=1, flags=re.S)
    # 商品CTAの直前に入れる
    return text.replace('<aside class="cta-box">', block + '\n                    <aside class="cta-box">', 1)


def sitemap():
    today = datetime.date.today().isoformat()
    pages = sorted(p.name for p in ROOT.glob("*.html")
                   if p.name != "404.html" and 'name="robots" content="noindex"' not in p.read_text(encoding="utf-8"))
    urls = "\n".join(
        f"  <url><loc>{BASE_URL}{'' if n == 'index.html' else n}</loc><lastmod>{today}</lastmod></url>" for n in pages)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n',
        encoding="utf-8")


def main():
    pages = {p.stem: p.read_text(encoding="utf-8") for p in ROOT.glob("article-*.html")}
    for path in sorted(ROOT.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        orig = text
        text = common(text)
        text = card_images(text)
        if path.stem in ARTICLES:
            text = article(path.stem, text)
            text = add_related(path.stem, text, pages)
        text = seo_head(path.name, text)
        if text != orig:
            path.write_text(text, encoding="utf-8")
            print("updated", path.name)
    sitemap()
    print("sitemap.xml written")


if __name__ == "__main__":
    main()
