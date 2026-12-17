(function () {
  "use strict";
  document.documentElement.classList.add("js");

  var header = document.querySelector(".site-header");
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  var mobileQuery = window.matchMedia("(max-width: 1020px)");

  /* Header: transparent over the hero, solid after scrolling or when a menu is open */
  function updateHeader() {
    if (!header) return;
    var menuOpen = (nav && nav.classList.contains("is-open")) || !!document.querySelector(".has-dropdown.is-open");
    header.classList.toggle("is-solid", window.scrollY > 12 || menuOpen);
  }
  window.addEventListener("scroll", updateHeader, { passive: true });
  updateHeader();

  /* Mobile navigation */
  function setNav(open) {
    if (!toggle || !nav) return;
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    nav.classList.toggle("is-open", open);
    document.body.classList.toggle("nav-open", open);
    updateHeader();
  }
  if (toggle) toggle.addEventListener("click", function () { setNav(toggle.getAttribute("aria-expanded") !== "true"); });
  mobileQuery.addEventListener("change", function (e) { if (!e.matches) setNav(false); });

  /* Solutions mega menu */
  var dropdowns = document.querySelectorAll(".has-dropdown");
  dropdowns.forEach(function (item) {
    var trigger = item.querySelector(".nav-trigger");
    var closeTimer;
    function set(open) {
      item.classList.toggle("is-open", open);
      trigger.setAttribute("aria-expanded", String(open));
      updateHeader();
    }
    trigger.addEventListener("click", function (e) { e.stopPropagation(); set(!item.classList.contains("is-open")); });
    item.addEventListener("mouseenter", function () { if (!mobileQuery.matches) { clearTimeout(closeTimer); set(true); } });
    item.addEventListener("mouseleave", function () { if (!mobileQuery.matches) closeTimer = setTimeout(function () { set(false); }, 120); });
    item.addEventListener("focusout", function (e) { if (!mobileQuery.matches && !item.contains(e.relatedTarget)) set(false); });
    document.addEventListener("click", function (e) { if (!mobileQuery.matches && !item.contains(e.target)) set(false); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    dropdowns.forEach(function (item) {
      if (!item.classList.contains("is-open")) return;
      item.classList.remove("is-open");
      var t = item.querySelector(".nav-trigger");
      t.setAttribute("aria-expanded", "false");
      t.focus();
    });
    if (nav && nav.classList.contains("is-open")) { setNav(false); toggle.focus(); }
    updateHeader();
  });

  /* Ticker pause / play */
  document.querySelectorAll(".ticker").forEach(function (t) {
    var btn = t.querySelector(".ticker-toggle");
    if (!btn) return;
    btn.addEventListener("click", function () {
      var paused = btn.getAttribute("aria-pressed") !== "true";
      btn.setAttribute("aria-pressed", String(paused));
      btn.setAttribute("aria-label", paused ? "Play scrolling list" : "Pause scrolling list");
      t.classList.toggle("is-paused", paused);
    });
  });

  /* Solution explorer: WAI-ARIA tabs with arrow-key navigation */
  document.querySelectorAll(".explorer").forEach(function (ex) {
    var tabs = Array.prototype.slice.call(ex.querySelectorAll('[role="tab"]'));
    var panels = tabs.map(function (t) { return document.getElementById(t.getAttribute("aria-controls")); });
    function select(i, focus) {
      tabs.forEach(function (t, j) {
        var on = i === j;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        panels[j].hidden = !on;
      });
      if (focus) tabs[i].focus();
      if (mobileQuery.matches) tabs[i].scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { select(i, false); });
      t.addEventListener("keydown", function (e) {
        var n = tabs.length, k = e.key, next = null;
        if (k === "ArrowDown" || k === "ArrowRight") next = (i + 1) % n;
        else if (k === "ArrowUp" || k === "ArrowLeft") next = (i - 1 + n) % n;
        else if (k === "Home") next = 0;
        else if (k === "End") next = n - 1;
        if (next !== null) { e.preventDefault(); select(next, true); }
      });
    });
    select(0, false);
  });

  /* Filter chips (careers, insights) */
  document.querySelectorAll(".filter-bar").forEach(function (bar) {
    var target = document.querySelector(bar.getAttribute("data-filter-target"));
    if (!target) return;
    var status = document.getElementById(target.id + "-status");
    var buttons = bar.querySelectorAll(".chip-btn");
    buttons.forEach(function (b) {
      b.addEventListener("click", function () {
        var f = b.getAttribute("data-filter");
        buttons.forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)); });
        var shown = 0;
        target.querySelectorAll("[data-cat]").forEach(function (item) {
          var match = f === "all" || item.getAttribute("data-cat") === f;
          item.hidden = !match;
          if (match) { shown++; item.classList.add("is-visible"); }
        });
        if (status) status.textContent = shown + (shown === 1 ? " item" : " items") + " shown";
      });
    });
  });

  /* Reveal on scroll */
  var revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("is-visible"); io.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -6% 0px" });
    revealEls.forEach(function (el) { io.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* Contact form: prefill from URL, validate, submit */
  var form = document.getElementById("contact-form");
  if (form) {
    var params = new URLSearchParams(window.location.search);
    var pre = params.get("solution");
    var select = form.querySelector("#solution");
    if (pre && select) {
      Array.prototype.forEach.call(select.options, function (o) { if (o.value === pre) select.value = pre; });
    }
    var position = params.get("position");
    var msg = form.querySelector("#message");
    if (position && msg && !msg.value) msg.value = "I would like to apply for: " + position.slice(0, 120) + "\n\n";

    var emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
    var phoneRe = /^[+()\d\s-]{8,20}$/;
    function validateField(field) {
      var input = field.querySelector("input, select, textarea");
      if (!input) return true;
      var v = input.type === "checkbox" ? input.checked : input.value.trim();
      var ok = true;
      if (input.required && !v) ok = false;
      else if (input.type === "email" && v && !emailRe.test(v)) ok = false;
      else if (input.type === "tel" && v && !phoneRe.test(v)) ok = false;
      field.classList.toggle("has-error", !ok);
      input.setAttribute("aria-invalid", String(!ok));
      return ok;
    }
    form.querySelectorAll(".field").forEach(function (field) {
      var input = field.querySelector("input, select, textarea");
      if (!input) return;
      input.addEventListener("blur", function () { validateField(field); });
      ["input", "change"].forEach(function (ev) {
        input.addEventListener(ev, function () { if (field.classList.contains("has-error")) validateField(field); });
      });
    });

    var status = document.getElementById("form-status");
    function showStatus(kind, text) {
      status.className = "form-status form-status--" + kind + " is-visible";
      status.textContent = text;
    }
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var firstInvalid = null;
      form.querySelectorAll(".field").forEach(function (field) {
        if (!validateField(field) && !firstInvalid) firstInvalid = field.querySelector("input, select, textarea");
      });
      if (firstInvalid) { showStatus("error", "Please check the highlighted fields and try again."); firstInvalid.focus(); return; }

      // Set data-endpoint on the <form> (e.g. a Formspree URL or your own API) to enable sending.
      var endpoint = form.getAttribute("data-endpoint");
      if (!endpoint) {
        showStatus("info", "Thank you. The form is not connected to a server yet, so your message was not sent. (Developer note: set data-endpoint on #contact-form.)");
        return;
      }
      var btn = form.querySelector('button[type="submit"]');
      var label = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Sending…";
      fetch(endpoint, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } })
        .then(function (res) {
          if (!res.ok) throw new Error(res.status);
          form.reset();
          showStatus("ok", "Thank you. Your message has been sent. Our solutions team will get back to you within one business day.");
        })
        .catch(function () { showStatus("error", "Sorry, something went wrong while sending your message. Please try again in a moment."); })
        .finally(function () { btn.disabled = false; btn.textContent = label; });
    });
  }
})();
