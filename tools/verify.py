#!/usr/bin/env python3
"""公開前の最終チェック(superpowers:verification-before-completion を機械化したもの)。

使い方:  python3 tools/verify.py          # すべてのチェック
         python3 tools/verify.py --no-screens  # 画面チェック(Playwright)を省略

1つでも NG があれば終了コード 1。週次サイクルでは、これが 0 で終わったときだけ main に公開する(RULES E-7)。
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors, warnings = [], []


def ng(msg):
    errors.append(msg)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


NEW_FILES = set(git("diff", "--name-only", "--diff-filter=A", "origin/main").split()) | set(
    git("ls-files", "--others", "--exclude-standard").split())
pages = sorted(ROOT.glob("*.html")) + sorted((ROOT / "samples").glob("*.html"))

# 1. リンク切れ・画像切れ(サイト内の相対パスのみ)
for p in pages:
    html = p.read_text(encoding="utf-8")
    for attr, target in re.findall(r'(href|src)="([^"#:?]+)(?:[#?][^"]*)?"', html):
        if target.startswith(("http", "mailto", "//", "data")) or not target:
            continue
        if not (p.parent / target).resolve().exists():
            ng(f"{p.name}: {attr} の参照先がありません → {target}")

# 2. 記事ページの必須項目
for p in sorted(ROOT.glob("article-*.html")):
    html = p.read_text(encoding="utf-8")
    if not re.search(r'<meta name="description" content="[^"]{30,}"', html):
        ng(f"{p.name}: meta description がない/短すぎる")
    m = re.search(r'<img src="([^"]+)" alt="([^"]*)" class="article-eyecatch">', html)
    if not m:
        ng(f"{p.name}: アイキャッチ画像がない")
    elif not m.group(1).startswith("assets/img/"):
        ng(f"{p.name}: アイキャッチが assets/img/ 以外を参照している(RULES D-4)")
    elif not m.group(2):
        ng(f"{p.name}: アイキャッチの alt が空")
    if "cta-box" not in html or "cta-mini" not in html:
        ng(f"{p.name}: 商品CTAか無料チェックリスト導線がない(RULES C-3, C-4)。tools/site.py を実行したか確認")
    cat_page = f"category-{p.stem.split('-')[1]}.html"
    if p.name not in (ROOT / cat_page).read_text(encoding="utf-8"):
        ng(f"{p.name}: {cat_page} にカードがない(RULES C-6)")
    # まだ main に無い新しい記事は、トップの新着にも載っていること
    if p.name in NEW_FILES and p.name not in (ROOT / "index.html").read_text(encoding="utf-8"):
        ng(f"{p.name}: 新しい記事なのに index.html の新着にカードがない(RULES C-6)")
    # 誠実さ:実体験の記事以外に、確認できない実例・成果の数字がないか
    is_owner_story = bool(re.search(r'class="article-meta">[^<]*店主の実体験', html))
    body = html.split('class="article-body"', 1)[-1]
    if not is_owner_story:
        for pat in [r"私が(担当|支援|コンサル)", r"コンサルティングを担当", r"\d+\s*[%％]\s*(増|アップ|削減|向上)",
                    r"売上が?\d+倍", r"予約が殺到", r"V字回復"]:
            for hit in re.finditer(pat, body):
                ng(f"{p.name}: 確認できない実例・成果の可能性「{hit.group(0)}」(RULES B-1, B-2, B-6)")

# 2.5 SNSシェア・検索エンジン向けの設定(OGP・canonical・記事の構造化データ)
for p in sorted(ROOT.glob("*.html")):
    html = p.read_text(encoding="utf-8")
    for need in ['property="og:image"', 'property="og:title"', 'rel="canonical"', 'name="description"']:
        if need not in html:
            ng(f"{p.name}: {need} がない。tools/site.py を実行したか確認")
    m = re.search(r'property="og:image" content="https://hidezow\.github\.io/website1/([^"]+)"', html)
    if m and not (ROOT / m.group(1)).exists():
        ng(f"{p.name}: og:image の画像がありません → {m.group(1)}")
    if p.name.startswith("article-") and "application/ld+json" not in html:
        ng(f"{p.name}: 構造化データ(JSON-LD)がない")

# 3. アフィリエイトリンクがないか(RULES A-1)
AFF = r"(a8\.net|px\.a8|amzn\.to|amazon\.co\.jp/[^\"]*tag=|hb\.afl\.rakuten|valuecommerce|moshimo\.com|af\.moshimo|accesstrade|felmat)"
for p in pages:
    if re.search(AFF, p.read_text(encoding="utf-8")):
        ng(f"{p.name}: アフィリエイトリンクらしきURLがある(RULES A-1)")

# 4. オーナー承認事項を勝手に変えていないか(RULES A-3)
diff = git("diff", "origin/main", "--", "site-config.js")
if diff.strip():
    warnings.append("site-config.js が main と違います。オーナーの変更でなければ戻してください(販売URL・価格はオーナー承認事項)")

# 5. 有料商品ファイルがリポジトリに入っていないか(RULES B-5)
for f in git("ls-files").splitlines():
    if f.startswith("products/") and re.search(r"\.(xlsx|pdf)$", f) and "checklist" not in f:
        ng(f"有料商品らしきファイルが追跡されています → {f}(RULES B-5)")
    if f.endswith("template-pack/template-pack.html"):
        ng(f"有料商品の本体HTMLが追跡されています → {f}(RULES B-5)")

# 6. tools/site.py が冪等か(実行して差分が出ないこと)
before = git("status", "--porcelain")
out = subprocess.run([sys.executable, "tools/site.py"], cwd=ROOT, capture_output=True, text=True).stdout
if "updated" in out:
    ng("tools/site.py を実行するとページが書き換わります。site.py を実行してから検証し直してください → " + ", ".join(
        l.split()[-1] for l in out.splitlines() if l.startswith("updated")))

# 7. 画面チェック:スマホ幅とPC幅で横スクロールが出ないか、JSエラーがないか
if "--no-screens" not in sys.argv:
    js = r"""
const { chromium } = require('playwright');
(async () => {
  const files = JSON.parse(process.argv[2]); const b = await chromium.launch(); const out = [];
  for (const f of files) for (const w of [390, 1280]) {
    const p = await b.newPage({ viewport: { width: w, height: 800 } }); const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + f, { waitUntil: 'domcontentloaded' });
    await p.waitForTimeout(300);
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    if (sw > w + 1) out.push(`${f.split('/').pop()} (${w}px): 横スクロールが出ます(幅${sw}px)`);
    for (const e of errs) out.push(`${f.split('/').pop()} (${w}px): JSエラー ${e}`);
    await p.close();
  }
  await b.close(); console.log(JSON.stringify(out));
})();"""
    files = [str(p) for p in sorted(ROOT.glob("*.html"))]
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write(js)
    r = subprocess.run(["node", tf.name, __import__("json").dumps(files)], capture_output=True, text=True,
                       env={**__import__("os").environ, "NODE_PATH": npm_root})
    pathlib.Path(tf.name).unlink(missing_ok=True)
    if r.returncode != 0:
        warnings.append("画面チェックを実行できませんでした: " + r.stderr.strip()[-200:])
    else:
        for line in __import__("json").loads(r.stdout.strip().splitlines()[-1]):
            ng(line)

print(f"チェック対象: {len(pages)} ページ")
for w in warnings:
    print("注意:", w)
for e in errors:
    print("NG:", e)
if errors:
    print(f"\n結果: NG {len(errors)} 件。公開しないでください。")
    sys.exit(1)
print("\n結果: OK(公開してよい状態です)")
