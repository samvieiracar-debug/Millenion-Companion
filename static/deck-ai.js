"use strict";

const DeckAI = (() => {
  const labels = {
    toth: "Toth|Toth", deckAiTitle: "Toth|Toth", deckAiCard: "Montar com Toth|Build with Toth",
    deckAiReturn: "Voltar|Back", deckAiActive: "Baralho em uso|Active deck", deckAiUntitled: "Baralho sem nome|Untitled deck",
    deckAiNone: "Nenhum baralho em uso|No active deck", deckAiNew: "Criar rascunho|Start a draft",
    deckAiUse: "Usar rascunho atual|Use current draft", deckAiEdit: "Abrir no montador|Open deck builder",
    deckAiReplace: "Abrir este baralho no montador? O rascunho atual será guardado para você retomar depois.|Open this deck in the builder? Your current draft will be kept so you can resume it later.",
    deckAiRestore: "Retomar rascunho anterior|Resume previous draft",
    deckAiLoading: "Abrindo Toth…|Opening Toth…", deckAiSending: "Toth está preparando a resposta…|Toth is preparing a reply…",
    deckAiCancel: "Cancelar pedido|Cancel request", deckAiCanceled: "Pedido cancelado. O provedor pode levar alguns instantes para encerrar a consulta.|Request canceled. The provider may take a moment to stop.",
    deckAiSyncing: "Atualizando o baralho em uso…|Updating the active deck…", deckAiAppPending: "Aplicando ao rascunho…|Applying to the draft…",
    deckAiConfigured: "Provedor disponível|Provider available", deckAiConfigure: "Configurar provedor|Configure provider",
    deckAiOff: "Provedor indisponível|Provider unavailable", deckAiDisabled: "Desativado|Disabled",
    deckAiUnconfigured: "Conecte um provedor nas configurações para conversar com Toth.|Connect a provider in Settings to chat with Toth.",
    deckAiHostOnly: "Ative o acesso a Toth em dispositivos pareados nas configurações do computador.|Enable access to Toth for paired devices in the PC settings.",
    deckAiHostConfig: "Configure um provedor nas configurações do PC.|Set up a provider in the PC settings.",
    deckAiTalk: "Conversa|Chat", deckAiYou: "Você|You", deckAiAssistant: "Toth|Toth",
    deckAiPreviousDeck: "Baralho anterior|Previous deck", deckAiPrompt: "Escreva para Toth…|Message Toth…",
    deckAiIntro: "O que vamos montar?|What shall we build?",
    deckAiIntroDetail: "Explore sua coleção, encontre cartas que combinam e peça ajuda com seus baralhos.|Explore your collection, find cards that work together, and get help with your decks.",
    deckAiExplore: "Que estratégias posso explorar com a minha coleção?|What strategies can I explore with my collection?",
    deckAiSeedIdeas: "Sugira uma carta em torno da qual eu possa montar um baralho.|Suggest a card I can build a deck around.",
    deckAiExploreChip: "Explorar coleção|Explore collection", deckAiSeedChip: "Escolher carta-base|Find a build-around card",
    deckAiBuildChip: "Montar baralho|Build a deck", deckAiBuildSeedChip: "Montar com a carta-base|Build around this card",
    deckAiImproveChip: "Melhorar consistência|Improve consistency", deckAiExplainChip: "Analisar baralho|Analyze deck",
    deckAiSettingsLabel: "Opções de proposta|Proposal options", deckAiRetryTurn: "Tentar de novo|Try again",
    deckAiOpenSettings: "Configurações de Toth|Toth settings",
    deckAiPreviousProposal: "Ver proposta anterior|View previous proposal",
    deckAiSend: "Enviar|Send", deckAiPartial: "Permitir proposta de rascunho parcial|Allow partial draft proposals",
    deckAiMissing: "Incluir cartas que faltam na coleção|Include cards missing from the collection",
    deckAiPartialProposal: "Rascunho parcial|Partial draft", deckAiReadyProposal: "Baralho completo|Complete deck",
    deckAiSuggestions: "Sugestões para começar|Starter prompts", deckAiBuild: "Sugira um baralho usando minha coleção.|Suggest a deck from my collection.",
    deckAiBuildSeed: "Monte um baralho em torno da carta de referência usando minha coleção.|Build a deck around the reference card using my collection.",
    deckAiImprove: "Como posso melhorar a consistência deste baralho usando minha coleção?|How can I make this deck more consistent using my collection?",
    deckAiExplain: "Analise os pontos fortes e fracos do meu baralho.|Analyze the strengths and weaknesses of my deck.",
    deckAiChanges: "Alterações propostas|Proposed changes", deckAiAdds: "Entradas|Additions", deckAiRemoves: "Saídas|Removals",
    deckAiNoChanges: "As alterações propostas aparecem aqui.|Proposed changes appear here.",
    deckAiNoGroup: "Nenhuma|None", deckAiSelected: "Selecionadas|Selected", deckAiSelectAll: "Selecionar todas|Select all",
    deckAiClear: "Limpar seleção|Clear selection", deckAiApply: "Aplicar ao rascunho|Apply to draft", deckAiApplied: "Alterações aplicadas ao rascunho.|Changes applied to the draft.",
    deckAiUndone: "Alterações desfeitas no rascunho.|Changes undone in the draft.",
    deckAiDraftChanged: "O rascunho local mudou. Use o rascunho atual para gerar uma nova proposta.|The local draft changed. Use the current draft to generate a new proposal.",
    deckAiConflict: "A conversa ou o baralho mudou. Confira o contexto antes de enviar novamente.|The conversation or deck changed. Review the context before sending again.",
    deckAiUseToApply: "Envie o rascunho aberto para Toth ou abra o baralho da conversa no montador.|Share the open draft with Toth or open the conversation’s deck in the builder.",
    deckAiMissingProposal: "Esta proposta inclui cartas que faltam na coleção. Você pode selecionar as alterações que cabem no rascunho.|This proposal includes cards missing from the collection. You can select the changes that fit the draft.",
    deckAiInventoryUnavailable: "Coleção indisponível. Você pode conversar e pedir análises. Reconecte o save para validar propostas e aplicar cartas.|The collection is unavailable. You can still chat and ask for analysis. Reconnect the save to validate proposals and apply card changes.",
    deckAiInventoryPartial: "A coleção foi lida parcialmente. As propostas usam as cópias confirmadas.|The collection was only partially read. Proposals use the copies that were confirmed.",
    deckAiCopyLimit: "Limite de 3 cópias|Limit of 3 copies", deckAiAvailable: "Na coleção|Owned",
    deckAiProvider: "Provedor|Provider", deckAiModel: "Modelo|Model", deckAiKey: "Chave de API|API key",
    deckAiKeySaved: "Chave cadastrada|Key on file", deckAiReplaceKey: "Nova chave de API|New API key", deckAiRemoveKey: "Remover chave cadastrada|Remove saved key",
    deckAiPaired: "Permitir acesso a Toth em dispositivos pareados|Allow paired devices to use Toth",
    deckAiTest: "Testar provedor|Test provider", deckAiTested: "Conexão com o provedor confirmada.|Provider connection confirmed.",
    deckAiAccount: "Conta|Account", deckAiAccountReady: "Conta conectada|Account connected", deckAiAccountOff: "Faça login para usar o ChatGPT.|Sign in to use ChatGPT.",
    deckAiAccountPending: "Aguardando a conclusão do login no navegador.|Waiting for sign-in to finish in the browser.",
    deckAiAccountPermission: "Conclua a autorização da conta no navegador e tente o login novamente.|Complete account authorization in the browser and try signing in again.",
    deckAiLogin: "Preparar login|Prepare sign-in", deckAiReconnect: "Reconectar conta|Reconnect account",
    deckAiLoginNew: "Conectar outra conta|Connect another account",
    deckAiLoginBrowser: "Abrir login no navegador|Open sign-in in browser", deckAiLogout: "Sair da conta|Sign out",
  };
  const endpoint = "/api/deck-ai/";
  const desktop = matchMedia("(min-width: 1190px)");
  const touch = matchMedia("(pointer: coarse)");
  const mobile = matchMedia("(max-width: 780px), (max-width: 1024px) and (hover: none) and (pointer: coarse)");
  const board = document.createElement("section");
  board.className = "deck-ai-board";
  board.setAttribute("aria-labelledby", "deck-ai-title");
  board.innerHTML = `<header class="deck-ai-hero"></header>
    <div class="deck-ai-context" hidden></div>
    <div class="deck-ai-panel-switch" hidden></div>
    <div class="deck-ai-workspace">
      <section class="deck-ai-chat" id="deck-ai-chat" aria-label="">
        <div class="deck-ai-scroll" tabindex="0" role="region">
          <div class="deck-ai-empty" hidden></div>
          <ol id="deck-ai-log" class="deck-ai-log" hidden></ol>
        </div>
        <div class="deck-ai-compose-area">
          <div class="deck-ai-status" role="status"></div>
          <div class="deck-ai-suggestions"></div>
          <form id="deck-ai-composer" class="deck-ai-composer" hidden>
            <label class="deck-ai-visually-hidden" for="deck-ai-prompt"></label>
            <textarea id="deck-ai-prompt" name="prompt" rows="1" maxlength="4000" required></textarea>
            <div class="deck-ai-compose-controls">
              <details class="deck-ai-options"><summary id="deck-ai-options-label"></summary><div class="deck-ai-flags"></div></details>
              <button type="submit" class="deck-ai-tool deck-ai-send" id="deck-ai-send"></button>
              <button type="button" class="deck-ai-tool deck-ai-send" id="deck-ai-cancel-turn" data-ai="cancel-turn" hidden></button>
            </div>
          </form>
        </div>
      </section>
      <div class="deck-ai-proposal-pane" id="deck-ai-proposal" hidden></div>
    </div>`;
  const settings = document.createElement("section");
  settings.className = "panel deck-ai-settings";
  const ui = { open: false, value: null, inFlight: false, busy: "", error: "", notice: "", text: "",
    selected: new Set(), selectedProposal: null, lastSubmit: null, partial: false, missing: false, scroll: null,
    panel: "chat", generation: 0 };
  const config = { value: null, busy: false, working: {}, auth: null, error: "", notice: "", url: "", lang: "" };
  const btn = (key, action, attrs = "", kind = "") => `<button type="button" class="button ${kind}" data-ai="${action}" ${attrs}>${esc(t(key))}</button>`;
  const part = selector => board.querySelector(selector);
  const art = (name, className, size) => `<img class="${className}" src="${companionAssetRoot}art/toth-${name}.webp" width="${size}" height="${size}" alt="">`;
  const iconLabel = (key) => `aria-label="${esc(t(key))}" title="${esc(t(key))}"`;
  const settingsLink = (key, kind) => `<a href="#settings/toth" id="deck-ai-configure" class="${kind}" ${iconLabel(key)}>${icon("settings")}${kind.includes("button") ? esc(t(key)) : ""}</a>`;
  const retryBody = () => {
    const body = ui.lastSubmit?.body;
    return body && body.text === ui.text.trim() && body.allow_partial === ui.partial && body.allow_missing === ui.missing ? body : null;
  };
  const write = (path, method, body, signal) => api(endpoint + path, { method, body, signal });
  const read = path => api(endpoint + path, { cache: "no-store" });
  const freshKey = () => [...crypto.getRandomValues(new Uint8Array(12))].map(value => value.toString(16).padStart(2, "0")).join("");
  const deckKey = draft => draft?.game ? `game-${draft.game.slot}` : draft?.record.id ? `local-${draft.record.id}` : draft?.key;
  const deckBody = draft => ({ key: deckKey(draft), name: draft.record.name.trim(), ...draftContents(draft) });
  const activeDraft = () => state.draft?.type === "decks" ? state.draft : null;
  const localDraft = () => {
    const draft = activeDraft() || savedDraft() || ui.scratch;
    return draft?.type === "decks" ? draft : null;
  };
  const sameDeck = (left, right) => Boolean(left && right && left.key === right.key && left.name === right.name
    && sections.every(section => left[section].length === right[section].length
      && left[section].every((id, index) => id === right[section][index])));
  const stale = () => {
    const local = localDraft(), remote = ui.value?.deck;
    return Boolean(local && remote?.key === deckKey(local) && !sameDeck(deckBody(local), remote));
  };
  const activeMismatch = () => {
    const local = localDraft();
    return Boolean(local && ui.value?.deck && deckKey(local) !== ui.value.deck.key);
  };
  const inventoryStatus = () => ui.value?.inventory_status || state.save?.data?.collection?.inventory_status;
  const inventoryBlocked = () => ["unavailable", "stale"].includes(inventoryStatus())
    || Boolean(!ui.value?.inventory_status && state.save && state.connection !== "connected");
  const profileBackup = () => state.profile ? "deck-ai-previous-draft." + state.profile : "";
  const hasBackup = () => Boolean(profileBackup() && stored(profileBackup(), null));

  function accept(value) {
    ui.value = value;
    const proposal = value?.proposal;
    if (proposal?.id !== ui.selectedProposal) {
      ui.selectedProposal = proposal?.id;
      ui.selected.clear();
    }
    const ids = [...(value?.seed_id ? [value.seed_id] : []), ...(proposal?.changes || []).map(change => change.card_id)];
    if (ids.some(id => !state.cards.has(Number(id)))) void fetchCards(ids).then(() => {
      if (ui.open && ui.value === value) renderBoard();
    });
  }

  function compatibleLocalSeed() {
    const local = localDraft();
    return local && ui.value?.deck?.key === deckKey(local) ? ui.value.seed_id : local?.seed;
  }

  async function sync(deck, seed, forceSeed = false) {
    if (sameDeck(deck, ui.value?.deck) && (!forceSeed || Number(seed || 0) === Number(ui.value?.seed_id || 0))) return;
    const generation = ui.generation;
    const body = { revision: ui.value.revision, deck };
    if (forceSeed || seed != null) body.seed_id = seed ?? null;
    const value = await write("context", "PUT", body);
    if (generation === ui.generation) accept(value);
  }

  async function perform(busy, fn, { refreshOnConflict = true } = {}) {
    if (ui.inFlight) return;
    const generation = ui.generation;
    const current = () => generation === ui.generation;
    ui.inFlight = true;
    ui.busy = busy;
    ui.error = "";
    ui.notice = "";
    renderBoard();
    try {
      await fn(current);
    } catch (error) {
      if (!current()) return;
      if (error.name === "AbortError" && busy === "deckAiSending") {
        ui.notice = t("deckAiCanceled");
      } else if (!host && error.status === 403) {
        accept(null);
        ui.error = t("deckAiHostOnly");
      } else if (error.status === 409 && refreshOnConflict) {
        const value = await read("state").catch(() => ui.value);
        if (!current()) return;
        accept(value);
        if (busy === "deckAiSending" && ["revision_conflict", "stale_revision", "deck_ai_revision", "profile_changed", "request_id_conflict"].includes(error.code)) {
          ui.lastSubmit = null;
        }
        ui.error = error.code && !["revision_conflict", "stale_revision", "deck_ai_revision"].includes(error.code)
          ? error.message : t("deckAiConflict");
      } else ui.error = error.message;
    } finally {
      if (current()) {
        ui.inFlight = false;
        ui.busy = "";
        renderBoard();
      }
    }
  }

  function syncLabel() {
    if (!ui.value) return "";
    return `<span class="deck-ai-provider-state" data-ready="${Boolean(ui.value.configured)}">`
      + esc(t(ui.value.configured ? "deckAiConfigured" : "deckAiOff")) + "</span>";
  }

  function contextMarkup() {
    const { deck, seed_id: seed } = ui.value;
    const local = localDraft();
    const changed = stale();
    const mismatch = activeMismatch();
    const disabled = ui.inFlight ? "disabled" : "";
    return `<div class="deck-ai-context-name">${icon("decks")}<div><span>${esc(t("deckAiActive"))}</span>
      <strong>${esc(deck ? deck.name || t("deckAiUntitled") : t("deckAiNone"))}</strong>
      ${deck ? `<small>${sections.map(section => `${esc(t(section))} ${n(deck[section].length)}`).join(" · ")}</small>` : ""}
      ${seed ? `<small>${esc(t("recentSeed") + " · " + cardName(seed))}</small>` : ""}</div></div><div class="actions">
      ${local && (!deck || changed || mismatch) ? btn("deckAiUse", "use", disabled, "small") : ""}
      ${!deck && !local ? btn("deckAiNew", "new", disabled, "small") : ""}
      ${deck && (!activeDraft() || state.route !== "decks" || mismatch) ? btn("deckAiEdit", "edit", disabled, "small") : ""}
      </div>`;
  }

  function historyProposal(proposal, index) {
    if (!proposal?.changes?.length || proposal.id === ui.value.proposal?.id) return "";
    const before = proposal.deck_before, after = proposal.deck_after;
    const total = before && after ? `<p>${sections.map(section => `${esc(t(section))} ${n(before[section].length)} → ${n(after[section].length)}`).join(" · ")}</p>` : "";
    return `<details class="deck-ai-history" data-ai-history="${index}"><summary data-focus="history-${index}">${esc(t("deckAiPreviousProposal"))}</summary>${total}
      <ul>${proposal.changes.map(change => `<li>${change.kind === "add" ? "+" : "−"}${n(change.quantity)} ${esc(change.name || cardName(change.card_id))} · ${esc(t(change.section))}</li>`).join("")}</ul></details>`;
  }

  function messageMarkup(entry, index) {
    const user = entry.role === "user";
    const active = ui.value.deck?.key;
    const previous = entry.deck_key && active && entry.deck_key !== active;
    return `<li class="deck-ai-message" data-role="${user ? "user" : "assistant"}">
      ${user ? "" : art("avatar", "deck-ai-message-avatar", 34)}
      <div class="deck-ai-message-body"><span class="deck-ai-speaker">${esc(t(user ? "deckAiYou" : "deckAiAssistant"))}
      ${previous ? `<small>${esc(t("deckAiPreviousDeck"))}</small>` : ""}</span>
      <p>${esc(entry.text)}</p>${historyProposal(entry.proposal, index)}</div></li>`;
  }

  function messagesMarkup() {
    const list = ui.value.messages || [];
    const pending = ui.busy === "deckAiSending" && ui.pendingTurn?.revision === ui.value.revision && ui.pendingTurn;
    return list.map(messageMarkup).join("") + (pending
      ? messageMarkup({ role: "user", text: pending.text }, list.length)
        + `<li class="deck-ai-message deck-ai-thinking" data-role="assistant">
          ${art("avatar", "deck-ai-message-avatar", 34)}
          <div class="deck-ai-message-body"><span class="deck-ai-speaker">${esc(t("deckAiAssistant"))}</span>
          <span aria-hidden="true" class="deck-ai-thinking-indicator"><i></i><i></i><i></i></span></div></li>`
      : "");
  }

  function choicesMarkup() {
    const list = ui.value.messages || [];
    const last = list.at(-1);
    const options = last?.role === "assistant" && (!last.deck_key || last.deck_key === ui.value.deck?.key) && Array.isArray(last.options)
      ? last.options.filter(option => typeof option === "string" && option.trim()).slice(0, 5) : [];
    const starters = ui.value.deck
      ? [[ui.value.seed_id ? "deckAiBuildSeedChip" : "deckAiBuildChip", ui.value.seed_id ? "deckAiBuildSeed" : "deckAiBuild"],
        ["deckAiImproveChip", "deckAiImprove"], ["deckAiExplainChip", "deckAiExplain"]]
      : [["deckAiExploreChip", "deckAiExplore"], ["deckAiSeedChip", "deckAiSeedIdeas"]];
    const choices = options.length ? options.map(phrase => [phrase, phrase]) : (list.length ? [] : starters.map(pair => pair.map(t)));
    return choices.length ? `<div class="deck-ai-prompts" role="group" aria-label="${esc(t("deckAiSuggestions"))}">${choices.map(([label, phrase], index) =>
      `<button type="button" class="button deck-ai-pill" data-ai="prompt" data-focus="prompt-${index}" data-phrase="${esc(phrase)}"
        ${ui.inFlight ? "disabled" : ""}>${icon("arrow")}${esc(label)}</button>`).join("")}</div>` : "";
  }

  function emptyMarkup() {
    if (!ui.value && ui.busy === "deckAiLoading") return "";
    const unavailable = ui.value && !ui.value.configured;
    return `${art("avatar", "deck-ai-empty-avatar", 112)}
      <h3>${esc(t(unavailable || !ui.value ? "deckAiTitle" : "deckAiIntro"))}</h3>
      ${ui.value ? `<p>${esc(t(unavailable ? host ? "deckAiUnconfigured" : "deckAiHostConfig" : "deckAiIntroDetail"))}</p>` : ""}
      ${host && unavailable ? settingsLink("deckAiConfigure", "button deck-ai-config-action") : ""}`;
  }

  function syncComposer() {
    const prompt = part("#deck-ai-prompt");
    if (prompt.value !== ui.text) prompt.value = ui.text;
    const scroll = prompt.scrollTop;
    prompt.style.height = "auto";
    prompt.style.height = `${prompt.scrollHeight}px`;
    prompt.scrollTop = scroll;
    part(".deck-ai-chat").dataset.drafting = Boolean(ui.text.trim());
    const cancel = part("#deck-ai-cancel-turn");
    cancel.hidden = ui.busy !== "deckAiSending";
    const sendButton = part("#deck-ai-send");
    sendButton.hidden = !cancel.hidden;
    sendButton.disabled = !ui.value?.configured || !ui.text.trim() || ui.inFlight || stale();
    const retry = part("#deck-ai-retry-turn");
    if (retry) retry.hidden = !retryBody() || sendButton.disabled;
  }

  function proposalCard(change) {
    const id = Number(change.card_id);
    const card = state.cards.get(id);
    const operation = change.kind === "add" ? "+" : "−";
    const rarity = change.rarity || card?.rarity;
    const restriction = CardSummary.restriction(change.restriction || card?.restriction) || `<small>${esc(t("deckAiCopyLimit"))}</small>`;
    const name = card?.name || change.name || `#${id}`;
    return `<li class="deck-ai-change"><input type="checkbox" class="deck-ai-check" id="deck-ai-change-${esc(change.key)}"
      data-change="${esc(change.key)}" ${ui.selected.has(change.key) ? "checked" : ""} ${ui.inFlight ? "disabled" : ""}>
      <label class="deck-ai-change-selection" for="deck-ai-change-${esc(change.key)}"><span class="deck-ai-check-mark" aria-hidden="true"></span>
      <span class="deck-ai-card-face card-preview">${cardFace({ id, image: id > 0 }, "full")}</span>
      <span class="deck-ai-change-body"><strong>${esc(name)}</strong>
      <span class="deck-ai-change-operation">${operation}${n(change.quantity)} · ${esc(t(change.section))}</span>
      ${rarity ? CardSummary.rarityLabel(rarity, true) : ""}${restriction}
      ${change.owned == null ? "" : `<small>${esc(t("deckAiAvailable"))} ×${n(change.owned)}</small>`}
      ${change.missing ? `<small>${esc(t("missingCopies"))} ×${n(change.missing)}</small>` : ""}
      ${change.reason ? `<small class="deck-ai-change-reason">${esc(change.reason)}</small>` : ""}
      </span></label></li>`;
  }

  function changeGroup(kind, label, list) {
    const changes = list.filter(change => change.kind === kind);
    return `<section class="deck-ai-change-group" data-kind="${kind}"><h4>${esc(t(label))}</h4>
      ${changes.length ? `<ul>${changes.map(proposalCard).join("")}</ul>` : `<p>${esc(t("deckAiNoGroup"))}</p>`}</section>`;
  }

  function proposalMarkup() {
    const proposal = ui.value.proposal;
    const count = ui.selected.size;
    const draft = localDraft();
    const canUndo = draft && deckKey(draft) === ui.value.deck?.key && draft.undo && !draft.saving;
    const warning = stale() ? "deckAiDraftChanged" : activeMismatch() ? "deckAiUseToApply" : "";
    const disabled = ui.inFlight ? "disabled" : "";
    return `<section class="deck-ai-proposal" aria-labelledby="deck-ai-changes"><h3 id="deck-ai-changes">${esc(t("deckAiChanges"))}</h3>
      ${proposal?.changes?.length && proposal.deck_key === ui.value.deck?.key ? `
        ${proposal.mode ? `<p class="deck-ai-proposal-mode">${esc(t(proposal.mode === "draft" ? "deckAiPartialProposal" : "deckAiReadyProposal"))}</p>` : ""}
        ${proposal.missing?.length ? `<p class="deck-ai-note">${esc(t("deckAiMissingProposal"))}</p>` : ""}
        <div class="deck-ai-diff">${changeGroup("remove", "deckAiRemoves", proposal.changes)}${changeGroup("add", "deckAiAdds", proposal.changes)}</div>
        ${warning ? `<p class="deck-ai-note" id="deck-ai-warning">${esc(t(warning))}</p>` : ""}
        <div class="deck-ai-selection-bar"><span id="deck-ai-count" aria-live="polite">${esc(t("deckAiSelected"))} · ${n(count)}</span>
        ${btn(count === proposal.changes.length ? "deckAiClear" : "deckAiSelectAll", "select", 'id="deck-ai-select" ' + disabled, "small")}
        ${btn("deckAiApply", "apply", 'id="deck-ai-apply" ' + (ui.inFlight || !count || warning || draft?.saving || inventoryBlocked() ? "disabled" : ""), "primary")}</div>`
        : `<p class="deck-ai-note">${esc(t("deckAiNoChanges"))}</p>`}
      ${canUndo ? btn("undoEditing", "undo", disabled, "small") : ""}</section>`;
  }

  function headerMarkup() {
    const title = state.route === "toth" ? "h1" : "h2";
    const back = state.route === "toth"
      ? `<a href="${esc(ui.back || "#home")}" class="deck-ai-tool deck-ai-page-back" id="deck-ai-close" ${iconLabel("deckAiReturn")}>${icon("back")}</a>`
      : `<button type="button" class="deck-ai-tool" id="deck-ai-close" data-ai="close" ${iconLabel("deckAiReturn")}>${icon("close")}</button>`;
    return `<div class="deck-ai-identity">${art("avatar", "deck-ai-header-avatar", 48)}
      <div><${title} id="deck-ai-title">${esc(t("deckAiTitle"))}</${title}>${syncLabel()}</div></div>
      <div class="deck-ai-hero-actions">${host && ui.value?.configured ? settingsLink("deckAiOpenSettings", "deck-ai-tool") : ""}${back}</div>`;
  }

  function statusMarkup() {
    const message = ui.error || ui.notice || (ui.busy ? t(ui.busy) : "");
    const inventory = ui.value && (inventoryBlocked() ? "deckAiInventoryUnavailable" : inventoryStatus() === "partial" ? "deckAiInventoryPartial" : "");
    const retry = ui.lastSubmit && (ui.error || ui.notice) && ui.value?.configured
      ? btn("deckAiRetryTurn", "retry-turn", 'id="deck-ai-retry-turn"', "small")
      : !ui.value && ui.error && host ? btn("deckAiRetryTurn", "load", "", "small") : "";
    return `${message ? `<div class="deck-ai-feedback${ui.error ? " deck-ai-error" : ""}"><p>${esc(message)}</p>${retry}</div>` : ""}
      ${inventory && !ui.busy ? `<p class="deck-ai-inventory">${esc(t(inventory))}</p>` : ""}
      ${stale() && !ui.value.proposal ? `<p class="deck-ai-note">${esc(t("deckAiDraftChanged"))}</p>` : ""}`;
  }

  function renderPanels() {
    const proposal = ui.value?.proposal;
    const draft = localDraft();
    const hasProposal = Boolean(proposal?.changes?.length && proposal.deck_key === ui.value.deck?.key
      || draft?.undo && deckKey(draft) === ui.value?.deck?.key);
    if (!hasProposal) ui.panel = "chat";
    const switches = part(".deck-ai-panel-switch");
    switches.hidden = !hasProposal;
    switches.innerHTML = ["chat", "proposal"].map(panel => {
      const chat = panel === "chat";
      return `<button type="button" class="button small" data-ai="panel" id="deck-ai-tab-${panel}" data-panel="${panel}"
        aria-controls="${chat ? "deck-ai-chat" : "deck-ai-proposal"}" aria-pressed="${panel === ui.panel}">
        ${icon(chat ? "chat" : "decks")}${esc(t(chat ? "deckAiTalk" : "deckAiChanges"))}</button>`;
    }).join("");
    const workspace = part(".deck-ai-workspace");
    workspace.dataset.proposal = hasProposal;
    workspace.dataset.panel = ui.panel;
    const pane = part(".deck-ai-proposal-pane");
    pane.hidden = !hasProposal;
    const feedback = ui.error || ui.notice || (ui.busy ? t(ui.busy) : "");
    pane.innerHTML = hasProposal ? (feedback
      ? `<div class="deck-ai-proposal-feedback deck-ai-feedback${ui.error ? " deck-ai-error" : ""}" role="status"><p>${esc(feedback)}</p></div>`
      : "") + proposalMarkup() : "";
  }

  function renderBoard() {
    if (!ui.open) return;
    const focused = board.contains(document.activeElement) ? document.activeElement : null;
    const field = focused?.id || focused?.dataset.focus || focused?.dataset.ai;
    const scroller = part(".deck-ai-scroll");
    const wasVisible = scroller.clientHeight > 0;
    const atEnd = ui.stickToEnd || (wasVisible
      ? scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop < 32 : ui.scroll === null);
    const oldScroll = wasVisible ? scroller.scrollTop : ui.scroll;
    if (wasVisible) ui.scroll = atEnd ? null : oldScroll;
    const openHistory = new Set([...board.querySelectorAll("[data-ai-history][open]")].map(item => item.dataset.aiHistory));
    part(".deck-ai-hero").innerHTML = headerMarkup();
    const context = part(".deck-ai-context");
    context.hidden = !ui.value;
    context.innerHTML = ui.value ? contextMarkup() : "";
    part(".deck-ai-status").innerHTML = statusMarkup();
    part(".deck-ai-chat").setAttribute("aria-label", t("deckAiTalk"));
    scroller.setAttribute("aria-label", t("deckAiTalk"));
    const log = part("#deck-ai-log");
    log.innerHTML = ui.value ? messagesMarkup() : "";
    log.hidden = !log.childElementCount;
    const empty = part(".deck-ai-empty");
    empty.innerHTML = log.hidden ? emptyMarkup() : "";
    empty.hidden = !empty.childElementCount;
    const form = part("#deck-ai-composer");
    form.hidden = !ui.value?.configured;
    part(".deck-ai-suggestions").innerHTML = !form.hidden && !ui.busy ? choicesMarkup() : "";
    const prompt = part("#deck-ai-prompt");
    prompt.placeholder = t("deckAiPrompt");
    prompt.readOnly = ui.inFlight;
    part("label[for='deck-ai-prompt']").textContent = t("deckAiPrompt");
    const opts = part(".deck-ai-options");
    opts.hidden = !ui.value?.deck;
    opts.dataset.enabled = ui.partial || ui.missing;
    part("#deck-ai-options-label").innerHTML = `${icon("settings")}<span>${esc(t("deckAiSettingsLabel"))}</span>${icon("chevronDown")}`;
    part(".deck-ai-flags").innerHTML = `<label class="check"><input type="checkbox" id="deck-ai-partial" ${ui.partial ? "checked" : ""} ${ui.inFlight ? "disabled" : ""}>${esc(t("deckAiPartial"))}</label>
      <label class="check"><input type="checkbox" id="deck-ai-missing" ${ui.missing ? "checked" : ""} ${ui.inFlight ? "disabled" : ""}>${esc(t("deckAiMissing"))}</label>`;
    for (const [id, label, glyph] of [["#deck-ai-send", "deckAiSend", "arrowUp"], ["#deck-ai-cancel-turn", "deckAiCancel", "stop"]]) {
      const element = part(id);
      element.setAttribute("aria-label", t(label));
      element.title = t(label);
      element.innerHTML = icon(glyph);
    }
    renderPanels();
    syncComposer();
    for (const item of log.querySelectorAll("[data-ai-history]")) item.open = openHistory.has(item.dataset.aiHistory);
    if (scroller.clientHeight) scroller.scrollTop = atEnd ? scroller.scrollHeight : oldScroll || 0;
    ui.stickToEnd = false;
    if (field && (!focused.isConnected || !focused.getClientRects().length)) {
      const replacement = [...board.querySelectorAll("[id], [data-ai], [data-focus]")].find(item =>
        (item.id || item.dataset.focus || item.dataset.ai) === field && !item.disabled && item.getClientRects().length);
      const controls = [replacement, part("#deck-ai-cancel-turn"), prompt, part("#deck-ai-close"), scroller];
      controls.find(item => item?.getClientRects().length)?.focus({ preventScroll: true });
    }
  }

  function updateExpanded() {
    for (const entry of [$("deck-ai-builder-entry")].filter(Boolean)) {
      entry.setAttribute("aria-expanded", String(ui.open));
      const dock = desktop.matches && $("deck-ai-dock") && host;
      if (dock) entry.removeAttribute("aria-haspopup");
      else entry.setAttribute("aria-haspopup", "dialog");
      entry.setAttribute("aria-controls", dock ? "deck-ai-dock" : "deck-ai-dialog");
    }
  }

  function syncViewport() {
    const viewport = window.visualViewport;
    if (!viewport || !ui.open || !mobile.matches || !board.isConnected) {
      document.documentElement.style.removeProperty("--toth-visual-height");
      document.documentElement.style.removeProperty("--toth-visual-top");
      document.documentElement.removeAttribute("data-toth-keyboard");
      return;
    }
    document.documentElement.style.setProperty("--toth-visual-height", `${viewport.height}px`);
    document.documentElement.style.setProperty("--toth-visual-top", `${viewport.offsetTop}px`);
    document.documentElement.toggleAttribute("data-toth-keyboard", innerHeight - viewport.height > 90);
    syncComposer();
  }

  function present() {
    if (!ui.open) { updateExpanded(); return; }
    const dock = $("deck-ai-dock"), dialog = $("deck-ai-dialog"), page = $("toth-page");
    const target = page || (dock && desktop.matches && host ? dock : dialog);
    const active = ui.beforeFocus || (board.contains(document.activeElement) ? document.activeElement : null);
    ui.beforeFocus = null;
    const moved = board.parentElement !== target;
    if (moved) target.append(board);
    if (dock) dock.hidden = target !== dock;
    if (dialog.open && target !== dialog) dialog.close();
    const showDialog = target === dialog && !dialog.open;
    if (showDialog) dialog.showModal();
    if (moved && active) active.focus({ preventScroll: true });
    syncViewport();
    syncComposer();
    if (moved || showDialog) {
      const scroller = part(".deck-ai-scroll");
      scroller.scrollTop = ui.scroll ?? scroller.scrollHeight;
    }
    updateExpanded();
  }

  function startPolling() {
    clearInterval(ui.timer);
    ui.timer = setInterval(async () => {
      if (!ui.open || ui.inFlight || document.hidden) return;
      const before = ui.value;
      const generation = ui.generation;
      try {
        const value = await read("state");
        if (!ui.open || ui.inFlight || ui.value !== before || generation !== ui.generation) return;
        if (before && value.revision === before.revision && value.configured === before.configured
          && value.allow_paired === before.allow_paired && value.inventory_status === before.inventory_status) return;
        if (!ui.lastSubmit) ui.error = "";
        accept(value);
        renderBoard();
      } catch (error) {
        if (!ui.open || ui.inFlight || host || error.status !== 403 || generation !== ui.generation) return;
        if (ui.value) { accept(null); ui.error = t("deckAiHostOnly"); renderBoard(); }
      }
    }, 4000);
  }

  async function open(trigger, seed = null, page = false) {
    if (ui.open && !seed) { close(); return; }
    ui.returnFocus = trigger;
    ui.open = true;
    renderBoard();
    present();
    if (!page) part("#deck-ai-close")?.focus({ preventScroll: true });
    startPolling();
    await load(seed);
  }

  async function load(seed = null) {
    const failedTurn = ui.lastSubmit;
    const failure = { error: ui.error, notice: ui.notice };
    await perform("deckAiLoading", async current => {
      const value = await read("state");
      if (!current()) return;
      accept(value);
      const draft = state.route === "decks" ? activeDraft() : null;
      if (seed) {
        const sameSeed = ui.value.deck && Number(ui.value.seed_id) === seed;
        const deck = draft ? (stale() ? ui.value.deck : deckBody(draft))
          : sameSeed ? ui.value.deck : { key: freshKey(), name: cardName(seed).slice(0, 100), main: [], extra: [], side: [] };
        if (!draft && !sameSeed) deck[state.cards.get(seed)?.extra ? "extra" : "main"].push(seed);
        await sync(deck, seed, true);
        if (current() && !ui.text.trim()) ui.text = t("deckAiBuildSeed");
      } else if (draft && ui.value.deck?.key !== deckKey(draft)) await sync(deckBody(draft), draft.seed);
      if (current() && failedTurn && ui.lastSubmit === failedTurn) Object.assign(ui, failure);
    });
  }

  function enterPage(from) {
    if (state.route !== "toth" || ui.open) return;
    if (from) ui.back = from;
    void open(null, null, true);
  }

  function close(restore = true) {
    if (!ui.open) return;
    ui.open = false;
    ui.beforeFocus = null;
    const scroller = part(".deck-ai-scroll");
    if (scroller.clientHeight) ui.scroll = scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop < 32 ? null : scroller.scrollTop;
    clearInterval(ui.timer);
    const dock = $("deck-ai-dock"), dialog = $("deck-ai-dialog");
    if (dialog.open) dialog.close();
    if (dock) dock.hidden = true;
    syncViewport();
    updateExpanded();
    if (!restore) return;
    const trigger = ui.returnFocus;
    const fallback = trigger?.id && $(trigger.id);
    const returnedCard = trigger?.dataset.action === "card" && $("view").querySelector(
      `[data-action="card"][data-id="${CSS.escape(trigger.dataset.id)}"]`);
    const destination = [trigger, fallback, returnedCard, $("deck-ai-builder-entry"), $("deck-ai-archive-entry"), $("view")]
      .find(element => element?.isConnected && element.getClientRects().length);
    destination?.focus({ preventScroll: true });
  }

  function updateSelection() {
    const total = ui.value.proposal.changes.length;
    const size = ui.selected.size;
    board.querySelector("#deck-ai-count").textContent = t("deckAiSelected") + " · " + n(size);
    board.querySelector("#deck-ai-select").textContent = t(size === total ? "deckAiClear" : "deckAiSelectAll");
    board.querySelector("#deck-ai-apply").disabled = !size || stale() || activeMismatch() || inventoryBlocked() || Boolean(localDraft()?.saving);
  }

  function saveApplied(deck, before, undo) {
    const draft = activeDraft();
    if (draft && deckKey(draft) === deck.key) {
      Object.assign(draft.record, Object.fromEntries(sections.map(section => [section, deck[section]])));
      draft.undo = undo;
      if ($("draft-items")) updateDraft();
      else persistDraft();
    } else {
      const previous = localDraft();
      const sameLocal = previous && deckKey(previous) === deck.key;
      const saved = { ...(sameLocal ? previous : {}), type: "decks", key: sameLocal ? previous.key : deck.key,
        record: { ...(sameLocal ? previous.record : {}), name: deck.name,
          ...Object.fromEntries(sections.map(section => [section, deck[section]])) },
        seed: before.seed_id, chooseSeed: false, source: previous?.source || "search", undo };
      const saveSection = previous?.section || "main";
      if (state.profile) {
        const current = savedDraft();
        if (current?.type === "lists") remember(profileBackup(), current);
        storeDraft(state.profile, saved, saveSection);
      } else ui.scratch = { ...saved, section: saveSection };
    }
  }

  async function apply() {
    if (!ui.selected.size || stale() || activeMismatch() || inventoryBlocked() || localDraft()?.saving) return;
    await perform("deckAiAppPending", async currentOperation => {
      const before = ui.value;
      const marker = localDraft();
      const contents = marker && deckBody(marker);
      const initialProfile = state.profile;
      const result = await write("apply", "POST", { revision: before.revision,
        proposal_id: before.proposal.id, selected: [...ui.selected] });
      if (!currentOperation()) return;
      accept(result.state);
      const current = localDraft();
      if (initialProfile !== state.profile || (contents ? !current || current.saving || !sameDeck(contents, deckBody(current)) : current)) {
        ui.error = t("deckAiDraftChanged");
        return;
      }
      const undo = Object.fromEntries(sections.map(section => [section, [...before.deck[section]]]));
      saveApplied(result.deck, before, undo);
      void fetchCards(sections.flatMap(section => result.deck[section])).then(() => {
        if (deckKey(activeDraft()) === result.deck.key && $("draft-items")) updateDraft();
      });
      ui.notice = t("deckAiApplied");
    });
  }

  async function undo() {
    const draft = localDraft();
    if (!draft?.undo || draft.saving) return;
    const current = deckBody(draft);
    const old = { ...current, ...draft.undo };
    saveApplied(old, ui.value, null);
    if (!sameDeck(current, ui.value.deck)) {
      ui.notice = t("deckAiUndone");
      renderBoard();
      return;
    }
    await perform("deckAiSyncing", async () => {
      await sync(old, ui.value.seed_id);
      ui.notice = t("deckAiUndone");
    });
  }

  function edit() {
    const { deck, seed_id: seed } = ui.value;
    const previous = localDraft();
    if (previous && deckKey(previous) !== deck.key) {
      if (!profileBackup() || !window.confirm(t("deckAiReplace"))) return;
      const displaced = savedDraft();
      if (displaced && deckKey(displaced) !== deck.key) remember(profileBackup(), displaced);
    }
    close(false);
    if (deckKey(activeDraft()) === deck.key) {
      if (state.route !== "decks") location.hash = deckHref(state.draft.game ? "game-" + state.draft.game.slot : "");
      else $("record-name")?.focus({ preventScroll: true });
      return;
    }
    const next = previous && deckKey(previous) === deck.key ? previous : { type: "decks", key: deck.key,
      record: { name: deck.name, ...Object.fromEntries(sections.map(section => [section, deck[section]])) },
      seed, chooseSeed: false, source: "search" };
    if (state.route === "decks") useDraft(next);
    else { ui.pendingEditor = next; location.hash = "decks"; }
  }

  function useDraft(draft) {
    startDraft("decks", draft.record, draft.seed, draft);
    $("record-name")?.focus({ preventScroll: true });
  }

  function enterEditor() {
    if (!ui.pendingEditor || state.route !== "decks") return;
    const draft = ui.pendingEditor;
    ui.pendingEditor = null;
    useDraft(draft);
  }

  function restoreDraft() {
    const previous = stored(profileBackup(), null);
    if (!previous) return;
    const displaced = savedDraft();
    remember(profileBackup(), displaced);
    if (previous.type === "decks") useDraft(previous);
    else startDraft(previous.type, previous.record, previous.seed, previous);
  }

  async function send() {
    const prompt = ui.text.trim();
    const retry = retryBody();
    if (!prompt || !ui.value?.configured || ui.inFlight || stale()) return;
    const body = retry || { revision: ui.value.revision, text: prompt, request_id: freshKey(),
      allow_partial: ui.partial, allow_missing: ui.missing, language: prefs.lang === "en" ? "en" : "pt" };
    const controller = new AbortController();
    ui.turnAbort = controller;
    ui.lastSubmit = { body };
    ui.pendingTurn = body;
    ui.stickToEnd = true;
    part(".deck-ai-options").open = false;
    await perform("deckAiSending", async current => {
      const value = await write("turn", "POST", body, controller.signal);
      if (!current()) return;
      ui.pendingTurn = null;
      accept(value);
      ui.text = "";
      ui.lastSubmit = null;
    });
    if (ui.turnAbort === controller) {
      ui.turnAbort = null;
      ui.pendingTurn = null;
    }
  }

  board.addEventListener("click", event => {
    const action = event.target.closest("[data-ai]");
    if (!action || action.disabled) return;
    switch (action.dataset.ai) {
      case "close": close(); break;
      case "cancel-turn": ui.turnAbort?.abort(); break;
      case "retry-turn": void send(); break;
      case "load": void load(); break;
      case "panel": ui.panel = action.dataset.panel; renderBoard(); break;
      case "edit": edit(); break;
      case "new": void perform("deckAiSyncing", () => sync({ key: freshKey(), name: "", main: [], extra: [], side: [] }, null, true)); break;
      case "use": void perform("deckAiSyncing", async () => {
        const draft = localDraft();
        if (draft) await sync(deckBody(draft), compatibleLocalSeed(), true);
      }); break;
      case "prompt": {
        const prompt = part("#deck-ai-prompt");
        ui.text = action.dataset.phrase;
        syncComposer();
        prompt.focus();
        prompt.setSelectionRange(prompt.value.length, prompt.value.length);
        break;
      }
      case "select": {
        const all = ui.value.proposal.changes;
        ui.selected = ui.selected.size === all.length ? new Set() : new Set(all.map(change => change.key));
        for (const checkbox of board.querySelectorAll("[data-change]")) checkbox.checked = ui.selected.has(checkbox.dataset.change);
        updateSelection();
        break;
      }
      case "apply": void apply(); break;
      case "undo": void undo(); break;
    }
  });
  board.addEventListener("input", event => {
    if (event.target.id !== "deck-ai-prompt") return;
    ui.text = event.target.value;
    syncComposer();
  });
  board.addEventListener("change", event => {
    const { id, dataset, checked } = event.target;
    if (id === "deck-ai-partial") ui.partial = checked;
    if (id === "deck-ai-missing") ui.missing = checked;
    if (id === "deck-ai-partial" || id === "deck-ai-missing") {
      part(".deck-ai-options").dataset.enabled = ui.partial || ui.missing;
      syncComposer();
    }
    if (dataset.change != null) {
      if (checked) ui.selected.add(dataset.change);
      else ui.selected.delete(dataset.change);
      updateSelection();
    }
  });
  board.addEventListener("submit", event => { event.preventDefault(); void send(); });
  board.addEventListener("keydown", event => {
    if (event.target.id !== "deck-ai-prompt" || event.key !== "Enter" || event.shiftKey
      || event.altKey || event.ctrlKey || event.metaKey || event.isComposing || event.keyCode === 229 || touch.matches) return;
    event.preventDefault();
    if (!part("#deck-ai-send").disabled) void send();
  });
  desktop.addEventListener("change", present);
  mobile.addEventListener("change", syncViewport);
  window.visualViewport?.addEventListener("resize", syncViewport);
  window.visualViewport?.addEventListener("scroll", syncViewport);
  document.getElementById("deck-ai-dialog").addEventListener("close", () => {
    if (board.parentElement === $("deck-ai-dialog") && !$("deck-ai-dialog").open) close();
  });

  function initializeSettings(value, { keepProvider = false } = {}) {
    config.value = value;
    config.auth = value.oauth || config.auth;
    if (keepProvider) return;
    config.working = { provider: value.provider, model: value.model || "", allow_paired: value.allow_paired,
      account: config.auth?.active_account || "", remove: false };
  }

  function currentProvider() {
    return config.value?.choices.find(item => item.id === config.working.provider);
  }

  function authMarkup() {
    const auth = config.auth;
    const names = { connected: "deckAiAccountReady", pending: "deckAiAccountPending", permission_required: "deckAiAccountPermission",
      signed_out: "deckAiAccountOff" };
    const accountRows = auth?.accounts || [];
    const account = config.working.account;
    const working = accountRows.find(item => item.id === account);
    const active = Boolean(working && account === auth?.active_account);
    const pending = auth?.status === "pending";
    const disabled = config.busy || pending ? "disabled" : "";
    const clients = accountRows.map(item => `<option value="${esc(item.id)}"${item.id === account ? " selected" : ""}>${esc(item.label)}</option>`).join("");
    return `<div class="deck-ai-auth"><p>${esc(auth?.message || t(names[auth?.status] || "deckAiAccountOff"))}</p>
      ${clients ? `<label class="field" for="deck-ai-account"><span>${esc(t("deckAiAccount"))}</span>
        <select id="deck-ai-account" ${disabled}>${clients}</select></label>` : ""}
      <div class="actions">${!active || !auth?.connected || auth.status === "error" || !auth.models?.length
        ? btn(active && auth?.connected ? "deckAiReconnect" : "deckAiLogin", "sign-in", disabled, "small") : ""}
      ${accountRows.length ? btn("deckAiLoginNew", "new-account", disabled, "small") : ""}
      ${active && !pending ? btn("deckAiLogout", "sign-out", config.busy ? "disabled" : "", "small") : ""}
      ${config.url ? `<a class="button primary" data-ai="auth-browser" href="${esc(config.url)}" target="_blank" rel="noopener noreferrer">${esc(t("deckAiLoginBrowser"))}</a>` : ""}
      </div></div>`;
  }

  function formSettings() {
    const provider = currentProvider();
    const work = config.working;
    const auth = config.auth;
    const hasKey = work.provider === config.value.provider && config.value.has_api_key;
    const keyField = provider?.auth === "api_key" ? `<label class="field" for="deck-ai-key"><span>${esc(t(hasKey ? "deckAiReplaceKey" : "deckAiKey"))}</span>
      <input type="password" id="deck-ai-key" autocomplete="new-password" maxlength="4096" ${work.remove ? "disabled" : ""}>
      ${hasKey ? `<small>${esc(t("deckAiKeySaved"))}</small>` : ""}</label>
      ${hasKey ? `<label class="check"><input type="checkbox" id="deck-ai-remove-key" ${work.remove ? "checked" : ""}>${esc(t("deckAiRemoveKey"))}</label>` : ""}` : "";
    const models = provider?.auth === "oauth" ? auth?.models || [] : [];
    const oauthAvailable = provider?.auth === "oauth" && auth?.connected && auth.active_account === work.account;
    const modelControl = provider?.auth === "oauth"
      ? `<select id="deck-ai-model" ${!oauthAvailable || !models.length ? "disabled" : ""}><option value="">${esc(t("deckAiModel"))}</option>
        ${models.map(item => `<option value="${esc(item.id)}" ${item.id === work.model ? "selected" : ""}>${esc(item.label || item.id)}</option>`).join("")}</select>`
      : `<input id="deck-ai-model" type="text" maxlength="180" value="${esc(work.model)}" placeholder="${esc(provider?.default_model || "")}" autocomplete="off">`;
    const choices = config.value.choices.map(item => `<option value="${esc(item.id)}" ${item.id === work.provider ? "selected" : ""}>
      ${esc(item.id === "none" ? t("deckAiDisabled") : item.label)}</option>`).join("");
    return `<form id="deck-ai-settings-form"><fieldset ${config.busy ? "disabled" : ""}>
      <div class="deck-ai-settings-fields"><label class="field" for="deck-ai-provider"><span>${esc(t("deckAiProvider"))}</span>
      <select id="deck-ai-provider">${choices}</select></label>${work.provider !== "none" ?
        `<label class="field" for="deck-ai-model"><span>${esc(t("deckAiModel"))}</span>${modelControl}</label>` : ""}${keyField}</div>
      ${provider?.auth === "oauth" ? authMarkup() : ""}
      <label class="check deck-ai-settings-paired"><input id="deck-ai-pair" type="checkbox" ${work.allow_paired ? "checked" : ""}>${esc(t("deckAiPaired"))}</label>
      <div class="actions"><button type="submit" class="button primary">${esc(t("save"))}</button>
      ${work.provider !== "none" ? btn("deckAiTest", "test", provider?.auth === "oauth" && (!oauthAvailable || !models.length) ? "disabled" : "") : ""}</div>
      </fieldset></form>`;
  }

  function renderSettings({ clearKey = false } = {}) {
    if (!settings.isConnected) return;
    const active = settings.contains(document.activeElement) ? document.activeElement : null;
    const oldKey = !clearKey ? settings.querySelector("#deck-ai-key")?.value : "";
    settings.innerHTML = `<div class="panel-head"><h2>${esc(t("deckAiTitle"))}</h2>
      <a class="button small" href="#toth">${icon("chat")}${esc(t("deckAiTalk"))}</a></div>
      <div class="deck-ai-settings-status" role="status" aria-live="polite">${config.error ? `<p class="deck-ai-error">${esc(config.error)}</p>` :
        config.notice ? `<p>${esc(config.notice)}</p>` : !config.value && config.busy ? `<p>${esc(t("deckAiLoading"))}</p>` : ""}</div>
      ${config.value ? formSettings() : config.busy ? "" : btn("retry", "settings-retry")}`;
    config.lang = prefs.lang;
    const key = settings.querySelector("#deck-ai-key");
    if (key && oldKey) key.value = oldKey;
    if (active) (active.id ? settings.querySelector(`#${CSS.escape(active.id)}`) : settings.querySelector(`[data-ai="${active.dataset.ai}"]`))
      ?.focus({ preventScroll: true });
  }

  async function settingTask(fn, options) {
    if (config.busy) return;
    config.busy = true;
    config.error = "";
    config.notice = "";
    renderSettings();
    try { await fn(); }
    catch (error) { config.error = error.message; }
    finally { config.busy = false; renderSettings(options); }
  }

  function settingsBody() {
    const work = config.working;
    const provider = currentProvider();
    const body = { provider: work.provider, model: work.model, allow_paired: work.allow_paired };
    if (provider?.auth === "oauth" && work.account) body.account_id = work.account;
    if (provider?.auth === "api_key") {
      const key = settings.querySelector("#deck-ai-key").value.trim();
      if (work.remove) body.remove_api_key = true;
      else if (key) body.api_key = key;
    }
    return body;
  }

  function startAuthPolling() {
    clearInterval(config.timer);
    config.timer = setInterval(async () => {
      if (config.busy) return;
      try {
        const auth = await read("auth/status");
        if (JSON.stringify(auth) === JSON.stringify(config.auth)) return;
        config.auth = auth;
        if (auth.status !== "pending") {
          clearInterval(config.timer);
          config.url = "";
          config.working.account = auth.active_account || "";
          const value = await read("settings");
          initializeSettings(value, { keepProvider: true });
          if (config.working.provider === "chatgpt") {
            config.working.model = value.provider === "chatgpt" ? value.model || "" : auth.models?.[0]?.id || "";
          }
        }
        renderSettings();
      } catch { /* Keep the pending link visible while the local service reconnects. */ }
    }, 1400);
  }

  settings.addEventListener("input", event => {
    if (event.target.id === "deck-ai-model") config.working.model = event.target.value;
  });
  settings.addEventListener("change", event => {
    const { id, value, checked } = event.target;
    if (id === "deck-ai-provider") {
      config.working.provider = value;
      config.working.remove = false;
      config.working.model = value === config.value.provider ? config.value.model || ""
        : value === "chatgpt" ? config.auth?.models?.[0]?.id || "" : currentProvider()?.default_model || "";
      renderSettings({ clearKey: true });
    }
    if (id === "deck-ai-account") {
      config.working.account = value;
      config.working.model = value === config.auth?.active_account
        ? (config.value.provider === "chatgpt" ? config.value.model : config.auth?.models?.[0]?.id) || "" : "";
      renderSettings();
    }
    if (id === "deck-ai-pair") config.working.allow_paired = checked;
    if (id === "deck-ai-remove-key") { config.working.remove = checked; renderSettings({ clearKey: true }); }
  });
  settings.addEventListener("submit", event => {
    event.preventDefault();
    if (config.busy) return;
    const body = settingsBody();
    void settingTask(async () => {
      initializeSettings(await write("settings", "PUT", body));
      settings.querySelector("#deck-ai-key")?.setAttribute("value", "");
      const key = settings.querySelector("#deck-ai-key");
      if (key) key.value = "";
      config.notice = t("saved");
    });
  });
  settings.addEventListener("click", event => {
    const control = event.target.closest("[data-ai]");
    if (!control || control.disabled || config.busy) return;
    const action = control.dataset.ai;
    if (action === "settings-retry") void settingTask(async () => initializeSettings(await read("settings")));
    if (action === "test") {
      const body = settingsBody();
      void settingTask(async () => {
        await write("providers/test", "POST", body);
        config.notice = t("deckAiTested");
      });
    }
    if (action === "sign-in" || action === "new-account") void settingTask(async () => {
      const newAccount = action === "new-account";
      const result = await write("auth/start", "POST", newAccount ? { new_account: true }
        : config.working.account ? { account_id: config.working.account } : {});
      if (result.status) config.auth = result;
      const url = new URL(result.url);
      if (url.protocol !== "https:") throw new Error(t("unavailable"));
      config.url = url.href;
      startAuthPolling();
    });
    if (action === "sign-out") void settingTask(async () => {
      config.auth = await write("auth/logout", "POST", {});
      clearInterval(config.timer);
      config.url = "";
      config.working.model = "";
      config.working.account = config.auth.active_account || "";
      initializeSettings(await read("settings"), { keepProvider: true });
    });
  });

  function mount() {
    present();
    if (ui.open && !ui.inFlight) renderBoard();
    const mountPoint = $("deck-ai-settings");
    if (!host || !mountPoint) {
      config.beforeFocus = null;
      config.active = false;
      const key = settings.querySelector("#deck-ai-key");
      if (key) key.value = "";
      return;
    }
    if (settings.parentElement !== mountPoint) mountPoint.append(settings);
    config.beforeFocus?.focus({ preventScroll: true });
    config.beforeFocus = null;
    if (config.lang !== prefs.lang || !settings.firstChild) renderSettings();
    if (!config.active) {
      config.active = true;
      void settingTask(async () => {
        initializeSettings(await read("settings"));
        if (config.auth?.status === "pending") startAuthPolling();
      });
    }
  }

  return {
    install: dictionary => Object.assign(dictionary, labels), mount, open, close, enterEditor, enterPage, hasBackup, restoreDraft,
    beforeRender: () => {
      const focus = document.activeElement;
      if (board.contains(focus)) ui.beforeFocus = focus;
      if (settings.contains(focus)) config.beforeFocus = focus;
    },
    draftChanged: () => { if (ui.open && !ui.inFlight) renderBoard(); },
    resetProfile: () => {
      close(false);
      ui.generation += 1;
      ui.turnAbort?.abort();
      accept(null);
      Object.assign(ui, { text: "", scratch: null, lastSubmit: null, pendingTurn: null, turnAbort: null,
        inFlight: false, busy: "", notice: "", error: "", scroll: null, panel: "chat" });
    },
    persistScratch: () => {
      if (ui.scratch && !savedDraft()) storeDraft(state.profile, ui.scratch, ui.scratch.section);
      ui.scratch = null;
    },
  };
})();

