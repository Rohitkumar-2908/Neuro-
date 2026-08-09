// csrf.js — every POST/PUT/DELETE fetch in this app should go through
// NPFetch instead of raw fetch(), so the CSRF token security.py issues
// (read here from a <meta> tag base.html renders) rides along automatically.
(function () {
  function getToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  window.NPFetch = function (url, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = Object.assign({}, options.headers || {});
    if (method !== "GET" && method !== "HEAD") {
      headers["X-CSRFToken"] = getToken();
    }
    return fetch(url, Object.assign({}, options, { headers }));
  };
})();
