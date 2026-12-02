"use strict";

(() => {
  const menu = document.getElementById("menu");
  const navigation = document.getElementById("nav");
  const sidebar = document.querySelector(".sidebar");
  const backdrop = document.querySelector(".mobile-nav-backdrop");
  const workspace = document.querySelector(".workspace");
  const skip = document.querySelector(".skip");
  const mobile = matchMedia("(max-width: 780px), (max-width: 1024px) and (hover: none) and (pointer: coarse)");
  let open = false;

  function syncLabel() {
    const english = document.documentElement.lang.startsWith("en");
    menu.setAttribute("aria-label", english ? (open ? "Close menu" : "Open menu") : (open ? "Fechar menu" : "Abrir menu"));
  }

  function setOpen(value, restoreFocus = false) {
    const wasOpen = open;
    open = value && mobile.matches && !document.querySelector("dialog[open]");
    document.body.classList.toggle("nav-open", open);
    menu.setAttribute("aria-expanded", String(open));
    syncLabel();
    workspace.inert = open;
    skip.inert = open;
    sidebar.inert = mobile.matches && !open;
    if (open && !wasOpen) (navigation.querySelector("[aria-current]") || navigation.querySelector("a"))?.focus();
    if (!open && wasOpen && restoreFocus && mobile.matches) menu.focus({ preventScroll: true });
  }

  menu.addEventListener("click", () => setOpen(!open, open));
  backdrop.addEventListener("click", () => setOpen(false, true));
  navigation.addEventListener("click", event => {
    const link = event.target.closest("a[href]");
    if (open && link) setOpen(false, link.hash === location.hash);
  });
  document.addEventListener("keydown", event => {
    if (!open || document.querySelector("dialog[open]")) return;
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false, true);
    }
    if (event.key !== "Tab") return;
    const links = [...navigation.querySelectorAll("a[href]"), menu];
    const first = links[0];
    const last = links.at(-1);
    if (event.shiftKey ? document.activeElement !== first : document.activeElement !== last) return;
    event.preventDefault();
    (event.shiftKey ? last : first).focus();
  });
  mobile.addEventListener("change", () => setOpen(false));
  new MutationObserver(syncLabel).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  new MutationObserver(records => {
    if (open && records.some(({ target }) => target instanceof HTMLDialogElement && target.open)) setOpen(false);
  }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ["open"] });
  window.MobileShell = { close: () => { if (open) setOpen(false); } };
  setOpen(false);
})();
