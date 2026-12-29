/* ==========================================================================
   SkillBridge — progressive enhancement
   Everything here is optional: every page and form still works without JS.
   ========================================================================== */
(function () {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ------------------------------------------------------------------------
     Header elevation
     ------------------------------------------------------------------------ */
  const header = $("[data-header]");
  if (header) {
    const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 6);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* ------------------------------------------------------------------------
     Dropdowns built on <details>: close on outside click / Escape / link click
     ------------------------------------------------------------------------ */
  const dropdowns = $$("[data-user-menu], [data-mobile-menu]");

  function closeDropdown(details) {
    if (details && details.open) details.open = false;
  }

  function closeAllDropdowns(except) {
    dropdowns.forEach((d) => d !== except && closeDropdown(d));
  }

  dropdowns.forEach((details) => {
    details.addEventListener("toggle", () => {
      if (details.open) closeAllDropdowns(details);
    });
    details.addEventListener("click", (event) => {
      const link = event.target.closest("a");
      if (link && details.contains(link)) closeDropdown(details);
    });
  });

  document.addEventListener("click", (event) => {
    dropdowns.forEach((details) => {
      if (details.open && !details.contains(event.target)) closeDropdown(details);
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    dropdowns.forEach((details) => {
      if (details.open) {
        closeDropdown(details);
        const summary = $("summary", details);
        if (summary) summary.focus();
      }
    });
  });

  /* ------------------------------------------------------------------------
     Toasts
     ------------------------------------------------------------------------ */
  function dismissToast(toast) {
    if (!toast || toast.classList.contains("is-leaving")) return;
    toast.classList.add("is-leaving");
    window.setTimeout(() => toast.remove(), 240);
  }

  $$("[data-toast]").forEach((toast) => {
    const delay = toast.classList.contains("toast-error") ? 9000 : 6500;
    let timer = window.setTimeout(() => dismissToast(toast), delay);
    const pause = () => window.clearTimeout(timer);
    const resume = () => {
      timer = window.setTimeout(() => dismissToast(toast), 3500);
    };
    toast.addEventListener("mouseenter", pause);
    toast.addEventListener("mouseleave", resume);
    toast.addEventListener("focusin", pause);
    toast.addEventListener("focusout", resume);
  });

  document.addEventListener("click", (event) => {
    const btn = event.target.closest("[data-dismiss-toast]");
    if (btn) dismissToast(btn.closest("[data-toast]"));
  });

  /* ------------------------------------------------------------------------
     Confirm modal (used by every data-confirm form)
     ------------------------------------------------------------------------ */
  const modal = $("#confirm-modal");
  let pendingForm = null;
  let lastFocused = null;

  function modalParts() {
    return {
      dialog: $(".modal-dialog", modal),
      title: $("#confirm-title", modal),
      text: $("[data-confirm-text]", modal),
      confirm: $("[data-modal-confirm]", modal),
      cancel: $("[data-modal-cancel].btn, button[data-modal-cancel]", modal),
      icon: $(".modal-icon", modal),
    };
  }

  function openConfirm(form) {
    if (!modal) {
      form.submit();
      return;
    }
    pendingForm = form;
    lastFocused = document.activeElement;
    const parts = modalParts();
    const tone = form.dataset.confirmTone || "danger";

    parts.title.textContent = form.dataset.confirmTitle || "Are you sure?";
    parts.text.textContent = form.dataset.confirm || "Please confirm this action.";
    parts.confirm.textContent = form.dataset.confirmButton || "Yes, continue";
    parts.confirm.classList.toggle("btn-danger", tone !== "primary");
    parts.confirm.classList.toggle("btn-primary", tone === "primary");
    parts.icon.classList.toggle("modal-icon-primary", tone === "primary");

    modal.hidden = false;
    document.documentElement.style.overflow = "hidden";
    window.setTimeout(() => parts.confirm.focus(), 30);
  }

  function closeConfirm() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.documentElement.style.overflow = "";
    pendingForm = null;
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
  }

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    if (!form.matches("form[data-confirm]")) return;
    event.preventDefault();
    openConfirm(form);
  });

  if (modal) {
    modal.addEventListener("click", (event) => {
      if (event.target.closest("[data-modal-cancel]")) {
        event.preventDefault();
        closeConfirm();
        return;
      }
      if (event.target.closest("[data-modal-confirm]")) {
        event.preventDefault();
        const form = pendingForm;
        if (!form) return;
        // Hide immediately; the page will navigate away in the normal case.
        modal.hidden = true;
        document.documentElement.style.overflow = "";
        pendingForm = null;
        form.submit();
      }
    });

    modal.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        closeConfirm();
        return;
      }
      if (event.key === "Tab") {
        const focusables = $$("button, [href], [tabindex]:not([tabindex='-1'])", modal).filter(
          (el) => !el.disabled && el.offsetParent !== null
        );
        if (!focusables.length) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    });
  }

  /* ------------------------------------------------------------------------
     Password visibility toggles
     ------------------------------------------------------------------------ */
  $$("[data-toggle-password]").forEach((button) => {
    const input = document.getElementById(button.dataset.togglePassword);
    if (!input) return;
    button.addEventListener("click", () => {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.textContent = show ? "Hide" : "Show";
      button.setAttribute("aria-label", show ? "Hide password" : "Show password");
      button.setAttribute("aria-pressed", String(show));
    });
  });

  /* ------------------------------------------------------------------------
     Password strength meter (registration)
     ------------------------------------------------------------------------ */
  const strength = $("[data-strength-meter]");
  const password1 = $("#id_password1");
  if (strength && password1) {
    const label = $("[data-strength-label]", strength);
    const words = [
      "Password strength: start typing to check it.",
      "Password strength: too short — use at least 8 characters.",
      "Password strength: weak — add length or mix it up.",
      "Password strength: good — one more variety point would help.",
      "Password strength: strong — that looks solid.",
    ];
    const score = (value) => {
      if (!value) return 0;
      let points = 0;
      if (value.length >= 8) points += 1;
      if (value.length >= 12) points += 1;
      if (/[a-z]/.test(value) && /[A-Z]/.test(value)) points += 1;
      if (/\d/.test(value)) points += 1;
      if (/[^A-Za-z0-9]/.test(value)) points += 1;
      if (value.length < 8) return 1;
      return Math.min(4, Math.max(1, points - 1));
    };
    const update = () => {
      const s = score(password1.value);
      strength.dataset.score = String(s);
      if (label) label.textContent = words[s];
    };
    password1.addEventListener("input", update);
    update();
  }

  /* ------------------------------------------------------------------------
     Character counters
     ------------------------------------------------------------------------ */
  function syncCounter(field) {
    const target = document.querySelector(`[data-char-counter="${field.dataset.charCount}"]`);
    if (!target) return;
    const max = Number(field.getAttribute("maxlength")) || 0;
    target.textContent = String(field.value.length);
    const wrap = target.closest(".char-counter");
    if (wrap) wrap.classList.toggle("is-near", max > 0 && field.value.length >= max * 0.9);
  }
  $$("[data-char-count]").forEach((field) => {
    field.addEventListener("input", () => syncCounter(field));
    syncCounter(field);
  });

  /* ------------------------------------------------------------------------
     Skill form: mode → location hint
     ------------------------------------------------------------------------ */
  const modeSelect = $("[data-mode-select]");
  if (modeSelect) {
    const field = $("[data-location-field]");
    const hint = $("[data-location-hint]");
    const tag = $("[data-location-tag]");
    const input = field ? $("input", field) : null;
    const update = () => {
      if (!field) return;
      const mode = modeSelect.value;
      const needs = mode === "in_person" || mode === "hybrid";
      field.classList.toggle("is-required", needs);
      field.classList.toggle("is-dimmed", !needs);
      if (tag) tag.textContent = needs ? "Required for this format" : "Optional for online";
      if (hint) {
        hint.textContent = needs
          ? "Add a real place — a café, library, campus room or neighbourhood."
          : "Online sessions do not need a place. Add one only if you might also meet in person.";
      }
      if (input) {
        if (needs) input.setAttribute("aria-required", "true");
        else input.removeAttribute("aria-required");
      }
    };
    modeSelect.addEventListener("change", update);
    update();
  }

  /* ------------------------------------------------------------------------
     Explore skills — AJAX filtering, search and pagination
     ------------------------------------------------------------------------ */
  const filterForm = $("[data-skills-filter]");
  const results = $("#skills-results");

  if (filterForm && results && window.fetch && window.URLSearchParams) {
    const searchInput = $("#skill-search", filterForm);
    const clearButton = $("[data-search-clear]", filterForm);
    let controller = null;
    let debounce = null;
    let requestId = 0;

    // #skills-results is replaced on every load, so always look it up fresh.
    const setBusy = (busy) => {
      const live = document.getElementById("skills-results");
      if (!live) return;
      live.classList.toggle("is-loading", busy);
      if (busy) live.setAttribute("aria-busy", "true");
      else live.removeAttribute("aria-busy");
    };

    const buildUrl = () => {
      const params = new URLSearchParams();
      new FormData(filterForm).forEach((value, key) => {
        const v = String(value).trim();
        if (!v) return;
        if (key === "sort" && v === "newest") return;
        params.set(key, v);
      });
      const qs = params.toString();
      return filterForm.action + (qs ? `?${qs}` : "");
    };

    const syncClearButton = () => {
      if (clearButton) clearButton.hidden = !(searchInput && searchInput.value.length);
    };

    const load = (url, { push = true, scroll = false } = {}) => {
      if (controller) controller.abort();
      controller = new AbortController();
      const id = ++requestId;
      setBusy(true);

      fetch(url, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        signal: controller.signal,
        credentials: "same-origin",
      })
        .then((response) => {
          if (!response.ok) throw new Error("Request failed");
          return response.text();
        })
        .then((html) => {
          const parsed = new DOMParser().parseFromString(html, "text/html");
          const fresh = parsed.querySelector("#skills-results");
          if (!fresh) throw new Error("Missing results");
          // Replace the current results node, keep listeners delegated.
          const live = document.getElementById("skills-results");
          live.replaceWith(document.importNode(fresh, true));
          if (push) history.replaceState({ skills: true }, "", url);
          if (scroll) {
            const top = document.getElementById("skills-results");
            if (top) top.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
          }
        })
        .catch((error) => {
          if (error.name === "AbortError") return;
          window.location.assign(url);
        })
        .finally(() => {
          if (id === requestId) setBusy(false);
        });
    };

    const applyNow = () => {
      syncClearButton();
      load(buildUrl());
    };

    filterForm.addEventListener("submit", (event) => {
      event.preventDefault();
      window.clearTimeout(debounce);
      applyNow();
    });

    if (searchInput) {
      searchInput.addEventListener("input", () => {
        syncClearButton();
        window.clearTimeout(debounce);
        debounce = window.setTimeout(applyNow, 260);
      });
      searchInput.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && searchInput.value) {
          event.preventDefault();
          searchInput.value = "";
          applyNow();
        }
      });
    }

    if (clearButton) {
      clearButton.addEventListener("click", () => {
        if (!searchInput) return;
        searchInput.value = "";
        syncClearButton();
        searchInput.focus();
        window.clearTimeout(debounce);
        applyNow();
      });
    }

    $$("select, input[type='radio']", filterForm).forEach((control) => {
      control.addEventListener("change", () => {
        window.clearTimeout(debounce);
        applyNow();
      });
    });

    // Pagination links live inside the replaced results node.
    document.addEventListener("click", (event) => {
      const link = event.target.closest("#skills-results a.page-btn");
      if (!link) return;
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      const url = new URL(link.href, window.location.href);
      load(url.pathname + url.search, { scroll: true });
    });

    window.addEventListener("popstate", () => window.location.reload());
    syncClearButton();
  }
})();
