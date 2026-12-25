(function () {
  'use strict';

  var STORAGE_KEY = 'migynae_cookie_consent';
  var GA_ID = 'G-YRTYHVLS8B';
  var CLARITY_ID = 'zqjxe5hnwn';
  var analyticsLoaded = false;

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

  // Do not auto-show a cookie consent banner on page load.
  // Load GA4 and Microsoft Clarity immediately for every visitor unless they explicitly opted out
  // via the footer Cookie Settings link.
  var saved = getSavedConsent();
  var allowAnalyticsOnLoad = saved !== 'declined';

  // Always expose a safe gtag stub with Consent Mode v2 defaults.
  // Analytics and non-personalized ad measurement load by default unless opted out;
  // ad_user_data and ad_personalization always remain denied for health-privacy compliance.
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () {
    window.dataLayer.push(arguments);
  };
  if (allowAnalyticsOnLoad) {
    window['ga-disable-' + GA_ID] = false;
    window.gtag('consent', 'default', {
      analytics_storage: 'granted',
      ad_storage: 'granted',
      ad_user_data: 'denied',
      ad_personalization: 'denied'
    });
  } else {
    window['ga-disable-' + GA_ID] = true;
    window.gtag('consent', 'default', {
      analytics_storage: 'denied',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied',
      wait_for_update: 500
    });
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
        if (/^(_ga|_gid|_gat|_gcl_|_clck|_clsk|CLID|ANONCHK|MR|MUID|SM)/.test(name)) {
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

  function grantAnalyticsConsent() {
    window['ga-disable-' + GA_ID] = false;
    // Grant analytics and non-personalized ad measurement while keeping ad_personalization denied
    window.gtag('consent', 'update', {
      analytics_storage: 'granted',
      ad_storage: 'granted',
      ad_user_data: 'denied',
      ad_personalization: 'denied'
    });
    if (typeof window.clarity === 'function') {
      window.clarity('consentv2', {
        ad_Storage: 'denied',
        analytics_Storage: 'granted'
      });
    }
  }

  function loadAnalyticsAndClarity() {
    if (analyticsLoaded) {
      grantAnalyticsConsent();
      return;
    }
    analyticsLoaded = true;

    window['ga-disable-' + GA_ID] = false;

    // Grant analytics and non-personalized ad measurement while keeping ad_personalization denied
    window.gtag('consent', 'update', {
      analytics_storage: 'granted',
      ad_storage: 'granted',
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

    // Load Microsoft Clarity and pass Consent API v2 signal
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

    window.clarity('consentv2', {
      ad_Storage: 'denied',
      analytics_Storage: 'granted'
    });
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
        window['ga-disable-' + GA_ID] = true;
        window.gtag('consent', 'update', {
          analytics_storage: 'denied',
          ad_storage: 'denied',
          ad_user_data: 'denied',
          ad_personalization: 'denied'
        });
        if (typeof window.clarity === 'function') {
          window.clarity('consentv2', {
            ad_Storage: 'denied',
            analytics_Storage: 'denied'
          });
        }
        clearTrackingCookies();
        removeBanner();
      });
    }
  }

  window.openMigynaeCookieSettings = function () {
    showBanner();
  };

  if (allowAnalyticsOnLoad) {
    loadAnalyticsAndClarity();
  }

  // Pass ad UTM / click tags from the landing URL to Google Play links via &referrer=...
  // Ad visitors carry encoded attribution into Play Install Referrer; non-ad visitors keep the plain link.
  var PLAY_REFERRER_KEY = 'migynae_play_referrer';
  var PLAY_APP_ID = 'com.mimedic.migynae';
  var ALLOWED_TAG_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id', 'gclid'];

  function parseQueryPairs(search) {
    var result = {};
    if (!search || search.charAt(0) !== '?') return result;
    var parts = search.slice(1).split('&');
    for (var i = 0; i < parts.length; i++) {
      if (!parts[i]) continue;
      var eqIdx = parts[i].indexOf('=');
      var rawKey = eqIdx === -1 ? parts[i] : parts[i].slice(0, eqIdx);
      var rawVal = eqIdx === -1 ? '' : parts[i].slice(eqIdx + 1);
      var key = '';
      var val = '';
      try {
        key = decodeURIComponent(rawKey.replace(/\+/g, ' ')).trim().toLowerCase();
        val = decodeURIComponent(rawVal.replace(/\+/g, ' ')).trim();
      } catch (e) {
        continue;
      }
      if (key && val && !result[key]) {
        result[key] = val.slice(0, 128);
      }
    }
    return result;
  }

  function buildReferrerFromSearch(search) {
    var params = parseQueryPairs(search);
    var pairs = [];
    var hasUtm = false;
    for (var i = 0; i < ALLOWED_TAG_KEYS.length; i++) {
      var k = ALLOWED_TAG_KEYS[i];
      if (params[k]) {
        if (k.indexOf('utm_') === 0) hasUtm = true;
      }
    }
    // If visitor arrived via Google Ads auto-tagging (gclid) without manual UTMs, include google/cpc source+medium
    if (params.gclid && !hasUtm) {
      params.utm_source = 'google';
      params.utm_medium = 'cpc';
    }
    var totalLen = 0;
    for (var j = 0; j < ALLOWED_TAG_KEYS.length; j++) {
      var key = ALLOWED_TAG_KEYS[j];
      if (params[key]) {
        var pair = key + '=' + encodeURIComponent(params[key]);
        var addedLen = pairs.length ? pair.length + 1 : pair.length;
        if (totalLen + addedLen > 512) break;
        pairs.push(pair);
        totalLen += addedLen;
      }
    }
    return pairs.join('&');
  }

  function isExternalReferrer() {
    try {
      if (!document.referrer) return false;
      var refHost = new URL(document.referrer).hostname.toLowerCase().replace(/^www\./, '');
      var curHost = window.location.hostname.toLowerCase().replace(/^www\./, '');
      return refHost !== curHost;
    } catch (e) {
      return false;
    }
  }

  function getActivePlayReferrer() {
    var fromUrl = buildReferrerFromSearch(window.location.search || '');
    if (fromUrl) {
      try {
        window.sessionStorage.setItem(PLAY_REFERRER_KEY, fromUrl);
      } catch (e) {
        // Ignore sessionStorage errors in restricted browsing modes
      }
      return fromUrl;
    }
    // Fresh visit from an external non-ad referrer clears any stale ad tags from earlier in the same tab
    if (isExternalReferrer()) {
      try {
        window.sessionStorage.removeItem(PLAY_REFERRER_KEY);
      } catch (e) {
        // Ignore storage errors
      }
      return '';
    }
    try {
      return window.sessionStorage.getItem(PLAY_REFERRER_KEY) || '';
    } catch (e) {
      return '';
    }
  }

  function buildPlayStoreUrl(rawHref, referrerStr) {
    if (!rawHref || !referrerStr) return rawHref;
    var hashIdx = rawHref.indexOf('#');
    var hash = hashIdx === -1 ? '' : rawHref.slice(hashIdx);
    var withoutHash = hashIdx === -1 ? rawHref : rawHref.slice(0, hashIdx);
    var qIdx = withoutHash.indexOf('?');
    if (qIdx === -1) return rawHref;

    var base = withoutHash.slice(0, qIdx);
    if (!/^https?:\/\/play\.google\.com\/store\/apps\/details\/?$/i.test(base)) return rawHref;
    var query = withoutHash.slice(qIdx + 1);
    var parts = query.split('&');
    var hasMatchingAppId = false;
    var kept = [];

    for (var i = 0; i < parts.length; i++) {
      if (!parts[i]) continue;
      var eq = parts[i].indexOf('=');
      var k = (eq === -1 ? parts[i] : parts[i].slice(0, eq)).toLowerCase();
      var v = eq === -1 ? '' : parts[i].slice(eq + 1);
      if (k === 'id' && v === PLAY_APP_ID) {
        hasMatchingAppId = true;
      }
      if (k === 'referrer') {
        continue;
      }
      kept.push(parts[i]);
    }
    if (!hasMatchingAppId) return rawHref;

    kept.push('referrer=' + encodeURIComponent(referrerStr));
    return base + '?' + kept.join('&') + hash;
  }

  function decorateAnchor(anchor, referrerStr) {
    if (!anchor || !anchor.getAttribute || !referrerStr) return;
    var rawHref = anchor.getAttribute('href');
    if (!rawHref) return;
    var updated = buildPlayStoreUrl(rawHref, referrerStr);
    if (updated && updated !== rawHref) {
      anchor.setAttribute('href', updated);
    }
  }

  function decorateAllPlayLinks() {
    var referrerStr = getActivePlayReferrer();
    if (!referrerStr) return;
    var links = document.querySelectorAll('a[href*="play.google.com/store/apps/details"]');
    for (var i = 0; i < links.length; i++) {
      decorateAnchor(links[i], referrerStr);
    }
  }

  var APPLE_APP_ID = '6743377052';

  function isMiGynaePlayUrl(rawHref) {
    if (!rawHref) return false;
    var withoutHash = rawHref.split('#')[0];
    var qIdx = withoutHash.indexOf('?');
    if (qIdx === -1) return false;
    var base = withoutHash.slice(0, qIdx);
    if (!/^https?:\/\/play\.google\.com\/store\/apps\/details\/?$/i.test(base)) return false;
    var parts = withoutHash.slice(qIdx + 1).split('&');
    for (var i = 0; i < parts.length; i++) {
      var eq = parts[i].indexOf('=');
      var k = (eq === -1 ? parts[i] : parts[i].slice(0, eq)).toLowerCase();
      var v = eq === -1 ? '' : parts[i].slice(eq + 1);
      if (k === 'id' && v === PLAY_APP_ID) return true;
    }
    return false;
  }

  function isMiGynaeAppStoreUrl(rawHref) {
    if (!rawHref) return false;
    return /^https?:\/\/apps\.apple\.com\//i.test(rawHref) && rawHref.indexOf('id' + APPLE_APP_ID) !== -1;
  }

  function getAttributionWindow() {
    try {
      if (window.self !== window.top && window.top && typeof window.top.gtag === 'function') {
        // Verify same-origin access before using parent window
        void window.top.location.pathname;
        return window.top;
      }
    } catch (e) {
      // Cross-origin iframe; fall back to current window
    }
    return window;
  }

  function trackStoreClick(anchor, referrerStr) {
    if (!anchor || !anchor.getAttribute) return;
    var rawHref = anchor.getAttribute('href');
    if (!rawHref) return;

    var eventName = '';
    if (isMiGynaePlayUrl(rawHref)) {
      eventName = 'play_store_click';
    } else if (isMiGynaeAppStoreUrl(rawHref)) {
      eventName = 'app_store_click';
    } else {
      return;
    }

    var targetWin = getAttributionWindow();
    if (targetWin['ga-disable-' + GA_ID] || typeof targetWin.gtag !== 'function') return;

    var inIframe = targetWin !== window;
    var pagePath = '';
    try {
      pagePath = targetWin.location.pathname || '/';
    } catch (e) {
      pagePath = '/';
    }
    var ctaText = '';
    try {
      ctaText = (anchor.textContent || anchor.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 60);
    } catch (e) {
      ctaText = '';
    }

    targetWin.gtag('event', eventName, {
      page_path: pagePath,
      cta_context: inIframe ? 'demo_iframe' : 'page',
      cta_text: ctaText || eventName,
      has_ad_referrer: Boolean(referrerStr),
      transport_type: 'beacon'
    });
  }

  function onPlayLinkInteraction(event) {
    var referrerStr = getActivePlayReferrer();
    var target = event.target;
    while (target && target !== document && target.nodeType === 1) {
      if (target.tagName && target.tagName.toUpperCase() === 'A') {
        if (referrerStr) {
          decorateAnchor(target, referrerStr);
        }
        if (event.type === 'click' || (event.type === 'auxclick' && event.button === 1)) {
          trackStoreClick(target, referrerStr);
        }
        break;
      }
      target = target.parentNode;
    }
  }

  window.migynaeDecoratePlayLinks = decorateAllPlayLinks;

  // Capture ad tags immediately on script load (even before DOMContentLoaded)
  getActivePlayReferrer();

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', decorateAllPlayLinks, { once: true });
  } else {
    decorateAllPlayLinks();
  }
  document.addEventListener('click', onPlayLinkInteraction, true);
  document.addEventListener('auxclick', onPlayLinkInteraction, true);
  document.addEventListener('contextmenu', onPlayLinkInteraction, true);

  // Ensure sitewide floating app download bubbles & smooth #download-app scroll load on every page
  if (!window.__mgAppDownloadWidgetsInit && !document.querySelector('script[src*="app-download-widgets.js"]')) {
    var dlScript = document.createElement('script');
    dlScript.src = '/js/app-download-widgets.js';
    dlScript.defer = true;
    (document.head || document.documentElement).appendChild(dlScript);
  }
})();
