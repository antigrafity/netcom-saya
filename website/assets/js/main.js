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

  /* Reveal on scroll. Kickers, photo bands and process tracks get their own motion class (CSS only animates when motion is allowed). */
  document.querySelectorAll(".h-kicker, .eyebrow, .h-steps, .timeline").forEach(function (el) {
    el.classList.add("m-in");
  });
  var revealEls = document.querySelectorAll(".reveal, .m-in");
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
    if (position && msg && !msg.value) {
      msg.value = position === "General application"
        ? "I would like to submit a general application.\n\n"
        : "I would like to apply for the " + position.slice(0, 120) + " position.\n\n";
    }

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
        showStatus("info", "Your message was not sent. This form is currently unavailable. Please copy your message and try again later.");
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
          showStatus("ok", "Thank you for your message. Our solutions team will respond within one business day.");
        })
        .catch(function () { showStatus("error", "We couldn’t send your message. Please try again in a moment."); })
        .finally(function () { btn.disabled = false; btn.textContent = label; });
    });
  }

  /* All descriptions are justified in CSS. To keep word gaps small, each paragraph is
     measured in a hidden left-aligned copy at its full width and at slightly narrower widths
     (down to MIN_WIDTH_RATIO); the width with the smallest worst-case gap is applied. */
  var MIN_WIDTH_RATIO = 0.97;
  var JUSTIFY_SELECTOR = "main p, .site-footer p";
  function wrapWords(node) {
    Array.prototype.slice.call(node.childNodes).forEach(function (child) {
      if (child.nodeType === 3) {
        var frag = document.createDocumentFragment();
        child.nodeValue.split(/(\s+)/).forEach(function (part) {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
          var span = document.createElement("span");
          span.className = "jw";
          span.textContent = part;
          frag.appendChild(span);
        });
        child.parentNode.replaceChild(frag, child);
      } else if (child.nodeType === 1 && !/^(svg|img|br)$/i.test(child.nodeName)) {
        wrapWords(child);
      }
    });
  }
  /* Largest extra space per word gap (px) when `el` is justified at `width`; -1 if one line. */
  function worstGap(el, width) {
    var clone = el.cloneNode(true);
    clone.removeAttribute("id");
    clone.classList.remove("reveal");
    clone.setAttribute("aria-hidden", "true");
    clone.style.cssText = "position:absolute;left:-9999px;top:0;visibility:hidden;text-align:left;margin:0;max-width:none;box-sizing:content-box;padding-left:0;padding-right:0;width:" + width + "px";
    el.parentNode.insertBefore(clone, el.nextSibling);
    wrapWords(clone);
    var originLeft = clone.getBoundingClientRect().left;
    var lines = [];
    Array.prototype.forEach.call(clone.querySelectorAll(".jw"), function (w) {
      var r = w.getBoundingClientRect();
      var last = lines[lines.length - 1];
      if (!last || Math.abs(r.top - last.top) > r.height / 2) lines.push({ top: r.top, right: r.right, words: 1 });
      else { last.right = r.right; last.words += 1; }
    });
    clone.parentNode.removeChild(clone);
    if (lines.length < 2) return -1;
    var worst = 0;
    for (var i = 0; i < lines.length - 1; i++) {
      var gaps = Math.max(1, lines[i].words - 1);
      worst = Math.max(worst, (width - (lines[i].right - originLeft)) / gaps);
    }
    return worst;
  }
  function tighten(el) {
    el.style.maxWidth = "";
    var cs = getComputedStyle(el);
    if (!/^(block|list-item)$/.test(cs.display) || el.querySelector("p, ul, ol, div, svg, img")) return;
    var pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
    var full = el.clientWidth - pad;
    if (full <= 0) return;
    var best = worstGap(el, full), bestW = full;
    if (best <= 0) return;
    for (var w = full - Math.max(4, full * 0.01); w >= full * MIN_WIDTH_RATIO; w -= Math.max(4, full * 0.01)) {
      var g = worstGap(el, Math.floor(w));
      if (g >= 0 && g < best - 0.5) { best = g; bestW = Math.floor(w); }
    }
    if (bestW < full) el.style.maxWidth = (bestW + pad) + "px";
  }
  function applyJustify() {
    document.querySelectorAll(JUSTIFY_SELECTOR).forEach(function (el) {
      if (el.closest(".btn, .float-card, .eyebrow, .hs-title") || el.classList.contains("eyebrow")) return;
      tighten(el);
    });
  }
  var justifyTimer;
  function scheduleJustify() { clearTimeout(justifyTimer); justifyTimer = setTimeout(applyJustify, 150); }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(applyJustify); else window.addEventListener("load", applyJustify);
  window.addEventListener("resize", scheduleJustify);
  document.addEventListener("toggle", scheduleJustify, true);
  document.addEventListener("click", function (e) { if (e.target.closest("[role=tab], .ex-tab, button")) scheduleJustify(); });
})();
