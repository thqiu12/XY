// 全ページ共通：追従ボタンの出し入れ、スマホメニューの閉じ方
(function () {
  var cta = document.querySelector('.float-cta');
  if (cta) {
    // 最初の見出し部分・求人一覧・フッターが見えている間は隠す（文字に重ならないように）
    var zones = document.querySelectorAll('.gx-hero, .hero, .page-hero, .cj-hero, .site-footer, #jobs');
    if ('IntersectionObserver' in window && zones.length) {
      var seen = new Set();
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { seen[e.isIntersecting ? 'add' : 'delete'](e.target); });
        cta.classList.toggle('on', !seen.size);
      });
      zones.forEach(function (z) { io.observe(z); });
    } else { cta.classList.add('on'); }
  }
  var nav = document.getElementById('nav'), btn = document.getElementById('navToggle');
  if (nav && btn) {
    // ページ内にメニューのスクリプトが無いとき（404 など）
    if (!/navToggle/.test([].map.call(document.scripts, function (x) { return x.textContent; }).join(''))) {
      btn.addEventListener('click', function () {
        btn.querySelector('i').className = nav.classList.toggle('open') ? 'ph ph-x' : 'ph ph-list';
      });
    }
    var en = document.documentElement.lang === 'en';
    new MutationObserver(function () {
      var open = nav.classList.contains('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.setAttribute('aria-label', open ? (en ? 'Close menu' : 'メニューを閉じる') : (en ? 'Open menu' : 'メニューを開く'));
    }).observe(nav, { attributes: true, attributeFilter: ['class'] });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('open')) { btn.click(); btn.focus(); }
    });
    document.addEventListener('click', function (e) {
      if (nav.classList.contains('open') && !nav.contains(e.target)) btn.click();
    });
  }
})();
