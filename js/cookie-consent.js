(function () {
  'use strict';

  var STORAGE_KEY = 'migynae_cookie_consent';
  var GA_ID = 'G-YRTYHVLS8B';
  var CLARITY_ID = 'zqjxe5hnwn';
  var analyticsLoaded = false;

  // Always expose a safe gtag stub with Consent Mode v2 denied defaults
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () {
    window.dataLayer.push(arguments);
  };
  window.gtag('consent', 'default', {
    analytics_storage: 'denied',
    ad_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied',
    wait_for_update: 500
  });

  function getSavedConsent() {
    try {
      return window.localStorage.getItem(STORAGE_KEY);
    } catch (e) {
      return null;
    }
  }

  function saveConsent(value) {
    try {
      window.localStorage.setItem(STORAGE_KEY, value);
    } catch (e) {
      // Ignore storage errors in restricted browsing modes
    }
  }

  function clearTrackingCookies() {
    try {
      var cookies = document.cookie ? document.cookie.split(';') : [];
      var host = window.location.hostname;
      var parts = host.split('.');
      var domains = [''];
      if (parts.length >= 2) {
        domains.push('.' + parts.slice(-2).join('.'));
        domains.push('.' + host);
      }
      for (var i = 0; i < cookies.length; i++) {
        var name = cookies[i].split('=')[0].trim();
        if (/^(_ga|_gid|_gat|_clck|_clsk|CLID|ANONCHK|MR|MUID|SM)/.test(name)) {
          for (var d = 0; d < domains.length; d++) {
            var dom = domains[d] ? '; domain=' + domains[d] : '';
            document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + dom;
          }
        }
      }
    } catch (e) {
      // Ignore cookie clearing errors
    }
  }

  function loadAnalyticsAndClarity() {
    if (analyticsLoaded) return;
    analyticsLoaded = true;

    // Grant analytics storage while keeping ad_personalization denied (health privacy compliance)
    window.gtag('consent', 'update', {
      analytics_storage: 'granted',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied'
    });

    // Load Google Analytics 4 (gtag.js)
    var gaScript = document.createElement('script');
    gaScript.async = true;
    gaScript.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GA_ID);
    (document.head || document.documentElement).appendChild(gaScript);
    window.gtag('js', new Date());
    window.gtag('config', GA_ID, { allow_google_signals: false, allow_ad_personalization_signals: false });

    // Load Microsoft Clarity
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r);
      t.async = 1;
      t.src = 'https://www.clarity.ms/tag/' + i;
      y = l.getElementsByTagName(r)[0];
      if (y && y.parentNode) {
        y.parentNode.insertBefore(t, y);
      } else {
        (l.head || l.documentElement).appendChild(t);
      }
    })(window, document, 'clarity', 'script', CLARITY_ID);
  }

  function injectStyles() {
    if (document.getElementById('mg-consent-styles')) return;
    var style = document.createElement('style');
    style.id = 'mg-consent-styles';
    style.textContent =
      '#mg-cookie-banner{position:fixed;left:16px;right:16px;bottom:16px;z-index:99999;max-width:780px;margin:0 auto;' +
      'background:#ffffff;color:#2c3e50;border:1px solid #eadce6;border-radius:16px;' +
      'box-shadow:0 14px 40px rgba(44,24,62,0.18);padding:18px 20px;' +
      'font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;' +
      'display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;}' +
      '#mg-cookie-banner .mg-cb-copy{flex:1 1 360px;font-size:0.88rem;line-height:1.55;color:#4a5568;}' +
      '#mg-cookie-banner .mg-cb-copy strong{color:#2c3e50;display:block;font-size:0.95rem;margin-bottom:3px;}' +
      '#mg-cookie-banner .mg-cb-copy a{color:#CF3476;font-weight:600;text-decoration:underline;}' +
      '#mg-cookie-banner .mg-cb-actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center;}' +
      '#mg-cookie-banner button{border-radius:10px;padding:10px 16px;font-size:0.86rem;font-weight:700;' +
      'cursor:pointer;font-family:inherit;transition:opacity 0.15s ease,transform 0.15s ease;}' +
      '#mg-cookie-banner .mg-cb-reject{background:#f7f3f6;color:#2c3e50;border:1px solid #dcd1dc;}' +
      '#mg-cookie-banner .mg-cb-reject:hover{background:#efe8ee;}' +
      '#mg-cookie-banner .mg-cb-accept{background:linear-gradient(135deg,#CF3476,#a8255e);color:#fff;border:none;' +
      'box-shadow:0 4px 12px rgba(207,52,118,0.28);}' +
      '#mg-cookie-banner .mg-cb-accept:hover{opacity:0.94;}' +
      '@media(max-width:600px){#mg-cookie-banner{left:10px;right:10px;bottom:10px;padding:15px 16px;}' +
      '#mg-cookie-banner .mg-cb-actions{width:100%;}#mg-cookie-banner button{flex:1 1 auto;text-align:center;}}';
    (document.head || document.documentElement).appendChild(style);
  }

  function removeBanner() {
    var el = document.getElementById('mg-cookie-banner');
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function showBanner() {
    // Do not show banner inside embedded same-origin calculator demo iframes
    try {
      if (window.self !== window.top) return;
    } catch (e) {
      return;
    }
    if (!document.body) {
      document.addEventListener('DOMContentLoaded', showBanner, { once: true });
      return;
    }
    if (document.getElementById('mg-cookie-banner')) return;

    injectStyles();
    var banner = document.createElement('div');
    banner.id = 'mg-cookie-banner';
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-label', 'Cookie and analytics consent');
    banner.innerHTML =
      '<div class="mg-cb-copy">' +
      '<strong>Your Privacy Matters</strong>' +
      'We use optional analytics cookies (Google Analytics &amp; Microsoft Clarity) to improve our free pregnancy and period tools. ' +
      'Your personal health inputs are never used for personalised ad targeting. ' +
      '<a href="/privacy-policy">Privacy Policy</a>' +
      '</div>' +
      '<div class="mg-cb-actions">' +
      '<button type="button" class="mg-cb-reject" id="mgCookieReject">Essential Only</button>' +
      '<button type="button" class="mg-cb-accept" id="mgCookieAccept">Accept Analytics</button>' +
      '</div>';

    document.body.appendChild(banner);

    var acceptBtn = document.getElementById('mgCookieAccept');
    var rejectBtn = document.getElementById('mgCookieReject');

    if (acceptBtn) {
      acceptBtn.addEventListener('click', function () {
        saveConsent('accepted');
        removeBanner();
        loadAnalyticsAndClarity();
      });
    }
    if (rejectBtn) {
      rejectBtn.addEventListener('click', function () {
        saveConsent('declined');
        window.gtag('consent', 'update', {
          analytics_storage: 'denied',
          ad_storage: 'denied',
          ad_user_data: 'denied',
          ad_personalization: 'denied'
        });
        clearTrackingCookies();
        removeBanner();
      });
    }
  }

  window.openMigynaeCookieSettings = function () {
    showBanner();
  };

  var saved = getSavedConsent();
  if (saved === 'accepted') {
    loadAnalyticsAndClarity();
  } else if (saved !== 'declined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', showBanner, { once: true });
    } else {
      showBanner();
    }
  }
})();
