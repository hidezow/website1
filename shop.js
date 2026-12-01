/* 販売リンク・計測の共通処理。site-config.js の後に読み込む。 */
(function () {
  var c = window.SITE_CONFIG || { products: {} };

  function track(name, params) {
    if (typeof window.gtag === 'function') window.gtag('event', name, params || {});
  }

  // GA4
  if (c.ga4Id) {
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(c.ga4Id);
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', c.ga4Id);
  }

  function wire(el, url, eventName, params) {
    if (url) {
      el.href = url;
      el.target = '_blank';
      el.rel = 'noopener';
      el.addEventListener('click', function () { track(eventName, params); });
    } else {
      el.removeAttribute('href');
      el.classList.add('is-disabled');
      el.setAttribute('aria-disabled', 'true');
      el.textContent = '準備中(まもなく販売開始)';
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-buy]').forEach(function (el) {
      var p = c.products[el.getAttribute('data-buy')];
      wire(el, p && p.url, 'begin_checkout', { item_id: el.getAttribute('data-buy'), value: p && p.price, currency: 'JPY' });
    });
    document.querySelectorAll('[data-line]').forEach(function (el) {
      if (c.lineUrl) { wire(el, c.lineUrl, 'line_click'); }
      else { el.style.display = 'none'; }  // 未設定なら出さない(無料特典が「準備中」に見えないように)
    });
    document.querySelectorAll('[data-contact]').forEach(function (el) {
      if (c.contactUrl) { el.href = c.contactUrl; el.target = '_blank'; el.rel = 'noopener'; }
    });
    document.querySelectorAll('[data-track]').forEach(function (el) {
      el.addEventListener('click', function () { track(el.getAttribute('data-track')); });
    });
  });
})();
