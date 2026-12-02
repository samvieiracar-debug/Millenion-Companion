"use strict";

window.CardViewer = (() => {
  let dialog;
  let options;
  let active;
  const part = key => dialog.querySelector(`[data-viewer-part="${key}"]`);

  function configure(config) {
    options = config;
    if (dialog) return;
    dialog = document.createElement("dialog");
    dialog.id = "card-viewer";
    dialog.className = "card-viewer";
    dialog.setAttribute("aria-labelledby", "card-viewer-title");
    dialog.innerHTML = `<div class="card-viewer-shell">
      <header class="card-viewer-head"><div><p data-viewer-part="meta"></p><h2 id="card-viewer-title" data-viewer-part="title" aria-live="polite"></h2></div>
        <button type="button" data-viewer-action="close" class="card-viewer-icon card-viewer-close"><span aria-hidden="true">×</span></button></header>
      <div class="card-viewer-body" data-viewer-part="body" tabindex="0"><div class="card-viewer-stage" data-viewer-part="stage"></div>
        <div class="card-viewer-reading" data-viewer-part="reading"></div></div>
      <footer class="card-viewer-controls">
        <button type="button" data-viewer-action="previous" class="card-viewer-icon card-viewer-arrow card-viewer-previous" hidden><span aria-hidden="true">‹</span></button>
        <div class="card-viewer-actions" data-viewer-part="actions"></div>
        <button type="button" data-viewer-action="next" class="card-viewer-icon card-viewer-arrow card-viewer-next" hidden><span aria-hidden="true">›</span></button>
      </footer></div>`;
    document.body.append(dialog);
    dialog.addEventListener("click", event => {
      if (event.target === dialog) { close(); return; }
      const action = event.target.closest("[data-viewer-action]")?.dataset.viewerAction;
      if (action === "close") close();
      if (action === "previous" || action === "next") move(action);
    });
    dialog.addEventListener("keydown", event => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.target.matches("input, select, textarea")) return;
      const action = { ArrowLeft: "previous", ArrowRight: "next" }[event.key];
      if (action) { event.preventDefault(); move(action); }
    });
    dialog.addEventListener("close", () => {
      if (dialog.open || !active) return;
      const { trigger, source } = active;
      active.detailRequest?.abort();
      active.neighborRequest?.abort();
      active = null;
      (visible(trigger) ? trigger : source.restoreFocus?.())?.focus({ preventScroll: true });
    });
  }

  const visible = node => node?.isConnected && node.getClientRects().length;
  const buttonFor = key => dialog.querySelector(`[data-viewer-action="${key}"]`);
  const close = () => { if (dialog?.open) dialog.close(); };

  function entriesSource(entries, index, { eligible = () => true, restoreFocus } = {}) {
    return {
      entry: entries[index], restoreFocus,
      neighbor(entry, direction) {
        for (let at = entries.indexOf(entry) + direction; at >= 0 && at < entries.length; at += direction) {
          if (eligible(entries[at])) return entries[at];
        }
        return null;
      },
    };
  }

  function listSource(trigger) {
    const grouping = ".cards, .builder-cards, .gallery-deck-cards, ul, ol";
    const root = trigger.closest("[data-card-list]") || trigger.closest(grouping);
    const selector = '[data-action="card"][data-id]';
    const read = list => [...(list?.querySelectorAll(selector) || [trigger])];
    const nodes = read(root);
    const index = nodes.indexOf(trigger);
    const entries = nodes.map(node => ({ id: Number(node.dataset.id) }));
    const listKey = root?.dataset.cardList;
    const group = root?.closest("details[data-detail-key]");
    const groupIndex = group ? [...group.querySelectorAll(grouping)].indexOf(root) : -1;
    const currentGroup = () => group?.isConnected ? group : group
      ? document.querySelector(`details[data-detail-key="${CSS.escape(group.dataset.detailKey)}"]`) : null;
    const currentRoot = () => root?.isConnected ? root : listKey
      ? document.querySelector(`[data-card-list="${CSS.escape(listKey)}"]`) : currentGroup()?.querySelectorAll(grouping)[groupIndex];
    return entriesSource(entries, index, {
      eligible: entry => !listKey || read(currentRoot()).some(node => Number(node.dataset.id) === entry.id),
      restoreFocus() {
        const available = read(currentRoot()).filter(visible);
        return available.find(node => node.dataset.id === trigger.dataset.id) || available[Math.min(index, available.length - 1)]
          || currentGroup()?.querySelector("summary") || options.fallbackFocus?.();
      },
    });
  }

  function open({ id, trigger, source }) {
    if (!options || !id) return false;
    const nested = Boolean(active && dialog.contains(trigger));
    const origin = nested ? { trigger: active.trigger, source: active.source } : { trigger, source };
    const sequence = source || (trigger ? listSource(trigger) : entriesSource([{ id }], 0));
    active?.detailRequest?.abort();
    active?.neighborRequest?.abort();
    active = { trigger: origin.trigger, source: origin.source || sequence, sequence, entry: sequence.entry || { id }, adjacent: {} };
    for (const key of ["previous", "next", "close"]) buttonFor(key).setAttribute("aria-label", options.t(key));
    if (!dialog.open) dialog.showModal();
    buttonFor("close").focus({ preventScroll: true });
    void show();
    return true;
  }

  async function refreshNeighbors() {
    const session = active;
    if (!session || !dialog.open) return;
    session.neighborRequest?.abort();
    const controller = session.neighborRequest = new AbortController();
    session.adjacent = {};
    await Promise.all([["previous", -1], ["next", 1]].map(async ([key, direction]) => {
      try {
        const neighbor = await session.sequence.neighbor(session.entry, direction, controller.signal);
        if (session !== active || controller.signal.aborted || !dialog.open) return;
        session.adjacent[key] = neighbor;
        const control = buttonFor(key);
        if (!neighbor && control === document.activeElement) buttonFor("close").focus({ preventScroll: true });
        control.hidden = !neighbor;
      } catch {
        if (session !== active || controller.signal.aborted || !dialog.open) return;
        buttonFor(key).hidden = true;
      }
    }));
  }

  function move(key) {
    const entry = active?.adjacent[key];
    if (!entry) return;
    active.entry = entry;
    void show();
  }

  function renderCard(card) {
    const { stage, meta, reading, actions } = options.present(card, active.entry);
    part("stage").innerHTML = stage;
    part("meta").innerHTML = meta;
    part("reading").innerHTML = reading;
    part("actions").innerHTML = actions;
  }

  async function show() {
    const session = active;
    session.detailRequest?.abort();
    const controller = session.detailRequest = new AbortController();
    const { id, name } = session.entry;
    session.card = null;
    part("title").textContent = name || options.name(id);
    part("meta").textContent = "";
    part("stage").innerHTML = "";
    part("actions").innerHTML = "";
    part("reading").textContent = options.t("loading");
    part("body").setAttribute("aria-busy", "true");
    part("body").scrollTop = 0;
    void refreshNeighbors();
    try {
      const card = await options.load(id, controller.signal);
      if (session !== active || controller.signal.aborted || !dialog.open) return;
      session.card = card;
      part("title").textContent = card.name;
      renderCard(card);
    } catch (error) {
      if (session !== active || controller.signal.aborted || !dialog.open) return;
      part("reading").textContent = error.message || options.t("unavailable");
    } finally {
      if (session === active && !controller.signal.aborted) part("body").setAttribute("aria-busy", "false");
    }
  }

  function refreshCard() {
    if (!dialog?.open || !active?.card) return;
    const trigger = dialog.contains(document.activeElement) ? document.activeElement : null;
    const match = trigger?.dataset.action;
    renderCard(active.card);
    if (match && !trigger.isConnected) {
      const replacement = [...dialog.querySelectorAll(`[data-action="${CSS.escape(match)}"]`)].find(node =>
        node.dataset.id === trigger.dataset.id && node.dataset.value === trigger.dataset.value);
      replacement?.focus({ preventScroll: true });
    }
  }

  return { configure, open, close, entriesSource, refreshCard, refreshNeighbors };
})();
