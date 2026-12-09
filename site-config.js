/*
 * サイト設定 ― オーナーが編集するのはこのファイルだけ。
 * URL を空欄("")のままにすると、そのボタンは「準備中」と表示されクリックできません(ops/RULES.md B-4)。
 */
window.SITE_CONFIG = {
  // 販売ページのURL(note / BASE / Stripe Payment Links など)
  products: {
    templatePack: { name: '飲食店の販促テンプレート集 56', price: 1980, url: 'https://note.com/rich_alpaca13/n/n3939433e58b5' },
    genkaSheet:   { name: '原価計算＆メニュー分析シート', price: 2480, url: 'https://note.com/rich_alpaca13/n/nf2343a622d85' },
    starterSet:   { name: '繁盛店スターターセット(2点セット)', price: 3980, url: 'https://note.com/rich_alpaca13/n/n5d2e7a1f4295' },
    membership:   { name: '月刊 販促ネタ帳(メンバーシップ)', price: 980, url: '' }
  },
  // LINE公式アカウントの友だち追加URL(例: https://lin.ee/xxxx)
  lineUrl: '',
  // お問い合わせフォームのURL(Googleフォーム等)
  contactUrl: '',
  // Google Analytics 4 の測定ID(例: G-XXXXXXX)。空なら計測しません。
  ga4Id: 'G-WJGSNS6MZX'
};
