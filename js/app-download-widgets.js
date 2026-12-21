(function () {
  'use strict';

  if (window.__mgAppDownloadWidgetsInit) return;
  window.__mgAppDownloadWidgetsInit = true;

  var PLAY_STORE_URL = 'https://play.google.com/store/apps/details?id=com.mimedic.migynae';
  var APP_STORE_URL = 'https://apps.apple.com/in/app/migynae/id6748379521';

  function isEmbedded() {
    try {
      return window.self !== window.top;
    } catch (e) {
      return true;
    }
  }

  function injectBubbleStyles() {
    if (document.getElementById('mg-app-bubbles-styles')) return;
    var style = document.createElement('style');
    style.id = 'mg-app-bubbles-styles';
    style.textContent =
      '#mg-floating-download{position:fixed;right:18px;top:52%;transform:translateY(-50%);z-index:995;' +
      'display:flex;flex-direction:column;align-items:center;gap:10px;pointer-events:none;' +
      'font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;}' +
      '#mg-floating-download .mg-dl-free-badge{display:inline-flex;align-items:center;justify-content:center;' +
      'padding:4px 9px;border-radius:999px;background:linear-gradient(135deg,#e04682 0%,#CF3476 100%);' +
      'color:#ffffff;font-size:10px;font-weight:800;letter-spacing:0.08em;line-height:1;text-transform:uppercase;' +
      'border:1.5px solid #ffffff;box-shadow:0 3px 10px rgba(207,52,118,0.38);margin-bottom:-2px;}' +
      '#mg-floating-download .mg-dl-bubble{pointer-events:auto;position:relative;width:52px;height:52px;' +
      'border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#000000;' +
      'text-decoration:none;border:2px solid rgba(207,52,118,0.28);background:#ffffff;' +
      'box-shadow:0 6px 20px rgba(44,62,80,0.16),0 2px 8px rgba(207,52,118,0.16);' +
      'transition:transform 0.22s ease,box-shadow 0.22s ease,border-color 0.22s ease;}' +
      '#mg-floating-download .mg-dl-bubble:hover,#mg-floating-download .mg-dl-bubble:focus-visible{' +
      'transform:scale(1.08);border-color:#CF3476;' +
      'box-shadow:0 10px 26px rgba(207,52,118,0.32),0 4px 10px rgba(0,0,0,0.12);outline:none;}' +
      '#mg-floating-download .mg-dl-bubble:focus-visible{box-shadow:0 0 0 3px #ffffff,0 0 0 6px #CF3476;}' +
      '#mg-floating-download .mg-dl-bubble svg{width:25px;height:25px;display:block;flex-shrink:0;}' +
      '#mg-floating-download .mg-dl-bubble.mg-dl-ios svg{transform:translateY(-1px);}' +
      '#mg-floating-download .mg-dl-bubble.mg-dl-play svg{width:24px;height:24px;transform:translateX(1px);}' +
      '#mg-floating-download .mg-dl-tooltip{position:absolute;right:calc(100% + 10px);top:50%;' +
      'transform:translateY(-50%) translateX(6px);background:#2c3e50;color:#ffffff;font-size:12.5px;' +
      'font-weight:600;line-height:1;white-space:nowrap;padding:8px 12px;border-radius:999px;' +
      'box-shadow:0 6px 18px rgba(0,0,0,0.18);opacity:0;visibility:hidden;pointer-events:none;' +
      'transition:opacity 0.2s ease,transform 0.2s ease,visibility 0.2s ease;}' +
      '#mg-floating-download .mg-dl-bubble:hover .mg-dl-tooltip,' +
      '#mg-floating-download .mg-dl-bubble:focus-visible .mg-dl-tooltip{' +
      'opacity:1;visibility:visible;transform:translateY(-50%) translateX(0);}' +
      '.mg-dl-highlight{animation:mgDlHighlight 1.3s ease-out;}' +
      '@keyframes mgDlHighlight{0%{box-shadow:0 0 0 0 rgba(207,52,118,0.45);}60%{box-shadow:0 0 0 12px rgba(207,52,118,0);}100%{box-shadow:0 0 0 0 rgba(207,52,118,0);}}' +
      '@media (max-width:768px){' +
      '#mg-floating-download{right:10px;top:56%;gap:8px;}' +
      '#mg-floating-download .mg-dl-free-badge{font-size:9px;padding:3px 7px;margin-bottom:-1px;}' +
      '#mg-floating-download .mg-dl-bubble{width:46px;height:46px;}' +
      '#mg-floating-download .mg-dl-bubble svg{width:21px;height:21px;}' +
      '#mg-floating-download .mg-dl-bubble.mg-dl-play svg{width:19px;height:19px;}' +
      '#mg-floating-download .mg-dl-tooltip{display:none;}}' +
      '@media (prefers-reduced-motion:reduce){' +
      '#mg-floating-download .mg-dl-bubble,#mg-floating-download .mg-dl-tooltip,.mg-dl-highlight{' +
      'transition:none !important;animation:none !important;}}' +
      '@media print{#mg-floating-download{display:none !important;}}';
    (document.head || document.documentElement).appendChild(style);
  }

  function mountFloatingBubbles() {
    if (isEmbedded()) return;
    if (!document.body || document.getElementById('mg-floating-download')) return;

    injectBubbleStyles();

    var wrap = document.createElement('aside');
    wrap.id = 'mg-floating-download';
    wrap.setAttribute('aria-label', 'Download MiGynae App');

    wrap.innerHTML =
      '<span class="mg-dl-free-badge" aria-hidden="true">FREE</span>' +
      '<a href="' + APP_STORE_URL + '" class="mg-dl-bubble mg-dl-ios" target="_blank" rel="noopener" ' +
      'aria-label="Download MiGynae on the App Store" title="Download on the App Store">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<path fill="#000000" d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.96 6.33c.67-.81 1.12-1.94 1-3.08-.96.04-2.13.64-2.82 1.45-.61.71-1.15 1.86-1.01 2.97 1.08.08 2.17-.54 2.83-1.34z"/>' +
      '</svg>' +
      '<span class="mg-dl-tooltip">Download on App Store</span>' +
      '</a>' +
      '<a href="' + PLAY_STORE_URL + '" class="mg-dl-bubble mg-dl-play" target="_blank" rel="noopener" ' +
      'aria-label="Get MiGynae on Google Play" title="Get it on Google Play">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
      '<defs><clipPath id="mg-gp-clip">' +
      '<path d="M3.61 1.814A1.53 1.53 0 0 0 3 3.034v17.932c0 .5.24.94.61 1.22.39.29.93.34 1.42.06l14.77-8.44c.73-.42.73-1.48 0-1.9L5.03 1.754c-.49-.28-1.03-.23-1.42.06z"/>' +
      '</clipPath></defs>' +
      '<g clip-path="url(#mg-gp-clip)">' +
      '<polygon points="0,-2 14,12 0,26" fill="#4285F4"/>' +
      '<polygon points="0,-2 26,0 14,12" fill="#34A853"/>' +
      '<polygon points="0,26 14,12 26,24" fill="#EA4335"/>' +
      '<polygon points="14,12 26,0 26,24" fill="#FBBC04"/>' +
      '</g>' +
      '</svg>' +
      '<span class="mg-dl-tooltip">Get it on Google Play</span>' +
      '</a>';

    document.body.appendChild(wrap);
    if (window.migynaeDecoratePlayLinks) {
      window.migynaeDecoratePlayLinks();
    }
  }

  function findDownloadTarget() {
    return (
      document.getElementById('download-app') ||
      document.querySelector('section.cta-section') ||
      document.querySelector('.app-cta-banner') ||
      document.querySelector('.cta-box') ||
      document.querySelector('.cta-card') ||
      document.querySelector('footer')
    );
  }

  function scrollToDownloadSection(e) {
    var target = findDownloadTarget();
    if (!target) return;
    if (e) e.preventDefault();

    // Close mobile menu if currently open
    var nav = document.querySelector('.nav-links');
    var toggle = document.querySelector('.mobile-menu');
    if (nav && nav.classList.contains('open')) {
      nav.classList.remove('open');
      if (toggle) {
        toggle.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    }

    var header = document.querySelector('header');
    var headerOffset = header ? header.offsetHeight + 16 : 92;
    var rect = target.getBoundingClientRect();
    var targetTop = Math.max(0, rect.top + window.pageYOffset - headerOffset);

    var prefersReduced =
      window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    window.scrollTo({
      top: targetTop,
      behavior: prefersReduced ? 'auto' : 'smooth'
    });

    if (history && history.replaceState) {
      try {
        history.replaceState(null, '', window.location.pathname + window.location.search + '#download-app');
      } catch (err) {
        // Ignore history restrictions
      }
    }

    target.classList.remove('mg-dl-highlight');
    void target.offsetWidth;
    target.classList.add('mg-dl-highlight');
  }

  function bindNavDownloadCta() {
    document.addEventListener('click', function (e) {
      var link = e.target && e.target.closest ? e.target.closest('a[href="#download-app"], .nav-download-cta') : null;
      if (!link) return;
      var href = link.getAttribute('href');
      if (href && href !== '#download-app') return;
      scrollToDownloadSection(e);
    });
  }

  function init() {
    mountFloatingBubbles();
    bindNavDownloadCta();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})();
