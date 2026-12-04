"use strict";

const DeckAI = (() => {
  const labels = {
    toth: "Toth|Toth", deckAiTitle: "Toth|Toth", deckAiCard: "Montar com Toth|Build with Toth",
    deckAiAskCard: "Perguntar ao Toth|Ask Toth", deckAiGeneral: "Consultoria de Yu-Gi-Oh!|Yu-Gi-Oh! advice",
    deckAiReturn: "Voltar|Back", deckAiActive: "Conversa do baralho|Deck chat", deckAiUntitled: "Baralho sem nome|Untitled deck",
    deckAiUse: "Atualizar com o rascunho|Sync current draft", deckAiEdit: "Abrir no editor|Open deck builder",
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
    deckAiPrompt: "Escreva para Toth…|Message Toth…",
    deckAiIntro: "O que vamos montar?|What shall we build?",
    deckAiIntroDetail: "Analise este baralho, compare opções e proponha mudanças usando sua coleção.|Analyze this deck, compare options, and propose changes using your collection.",
    deckAiGeneralIntro: "O que você quer explorar?|What would you like to explore?",
    deckAiGeneralDetail: "Converse sobre Yu-Gi-Oh!, explore sua coleção e tire dúvidas sobre estatísticas e estratégias.|Talk about Yu-Gi-Oh!, explore your collection, and ask about statistics and strategy.",
    deckAiGeneralCard: "Como posso usar a carta {card}?|How can I use {card}?",
    deckAiExplore: "Que estratégias posso explorar com a minha coleção?|What strategies can I explore with my collection?",
    deckAiSeedIdeas: "Sugira uma carta em torno da qual eu possa montar um baralho.|Suggest a card I can build a deck around.",
    deckAiExploreChip: "Explorar coleção|Explore collection", deckAiSeedChip: "Escolher carta-base|Find a build-around card",
    deckAiStats: "Como avaliar a consistência de uma estratégia?|How can I evaluate a strategy's consistency?", deckAiStatsChip: "Estatísticas e estratégia|Statistics and strategy",
    deckAiBuildChip: "Montar baralho|Build a deck", deckAiBuildSeedChip: "Montar com a carta-base|Build around this card",
    deckAiImproveChip: "Melhorar consistência|Improve consistency", deckAiExplainChip: "Analisar baralho|Analyze deck",
    deckAiSettingsLabel: "Ferramentas|Tools", deckAiRetryTurn: "Tentar de novo|Try again",
    deckAiThreadTools: "Ferramentas desta conversa|Tools for this conversation",
    deckAiToolCatalog: "Catálogo do jogo|Game catalogue", deckAiToolCollection: "Minha coleção|My collection",
    deckAiToolProgress: "Progresso e estatísticas|Progress and statistics",
    deckAiToolOpening: "Chance de mão inicial|Opening hand odds",
    deckAiToolHistory: "Consultar histórico e preferências|Read history and preferences",
    deckAiToolDeckMemory: "Baralhos e memória|Decks and memory",
    deckAiToolProposals: "Propostas para o editor|Deck editor proposals",
    deckAiSavingTools: "Salvando ferramentas desta conversa…|Saving tools for this conversation…",
    deckAiReset: "Reiniciar conversa|Reset conversation",
    deckAiConfirmReset: "Apagar as mensagens, a memória e a proposta pendente desta conversa?|Delete this conversation’s messages, memory and pending proposal?",
    deckAiResetting: "Reiniciando conversa…|Resetting conversation…",
    deckAiResetDone: "Conversa reiniciada.|Conversation reset.",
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
    deckAiGeneralInventoryUnavailable: "Coleção indisponível. Reconecte o save para incluir suas cartas na consulta.|Collection unavailable. Reconnect the save to include your cards in the conversation.",
    deckAiInventoryPartial: "A coleção foi lida parcialmente. As propostas usam as cópias confirmadas.|The collection was only partially read. Proposals use the copies that were confirmed.",
    deckAiCopyLimit: "Limite de 3 cópias|Limit of 3 copies", deckAiAvailable: "Na coleção|Owned",
    deckAiProvider: "Provedor|Provider", deckAiModel: "Modelo|Model", deckAiKey: "Chave de API|API key",
    deckAiModelId: "Identificador do modelo|Model ID", deckAiListModels: "Listar modelos|List models",
    deckAiModelsLoading: "Consultando modelos…|Loading models…", deckAiModelsEmpty: "O provedor não retornou modelos disponíveis.|The provider returned no available models.",
    deckAiModelsNoMatch: "Nenhum modelo encontrado.|No matching models.", deckAiModelSearch: "Buscar modelos|Search models",
    deckAiModelBilling: "Cobrança|Billing", deckAiAllBilling: "Todas as opções|All options", deckAiBillingDetails: "Preços do provedor|Provider pricing",
    deckAiModelsKey: "Informe a chave de API para listar os modelos.|Enter your API key to list the models.",
    deckAiModelsAccount: "Conecte uma conta para listar os modelos do plano.|Connect an account to list your plan’s models.",
    deckAiModelsRemove: "Desmarque a remoção da chave para consultar os modelos.|Uncheck key removal to list the models.",
    deckAiBillFree: "Gratuito|Free", deckAiBillPaid: "Pago|Paid", deckAiBillTiered: "Cota grátis e opção paga|Free quota and paid option",
    deckAiBillPlan: "Conforme o plano|Depends on plan", deckAiBillLocal: "Execução local|Runs locally", deckAiBillUnknown: "Cobrança não informada|Billing unspecified",
    deckAiPromotionPending: "Baralho salvo. A conversa será sincronizada ao reabrir Toth neste baralho.|Deck saved. Toth will sync the conversation when reopened for this deck.",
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
  const threadState = thread => ({ thread, open: false, value: null, inFlight: false, busy: "", error: "", notice: "", text: "",
    selected: new Set(), selectedProposal: null, lastSubmit: null, partial: false, missing: false, scroll: null,
    openHistory: new Set(), panel: "chat", generation: 0 });
  const threads = new Map();
  let ui = threadState("general");
  let renderedThread;
  const config = { value: null, busy: false, working: {}, auth: null, error: "", notice: "", url: "", lang: "" };
  const billingLabels = { free: "deckAiBillFree", paid: "deckAiBillPaid", tiered: "deckAiBillTiered",
    plan: "deckAiBillPlan", local: "deckAiBillLocal", unknown: "deckAiBillUnknown" };
  const toolLabels = { catalog: "deckAiToolCatalog", collection: "deckAiToolCollection",
    progress: "deckAiToolProgress", opening: "deckAiToolOpening", history: "deckAiToolHistory",
    deck_memory: "deckAiToolDeckMemory", proposals: "deckAiToolProposals" };
  const btn = (key, action, attrs = "", kind = "") => `<button type="button" class="button ${kind}" data-ai="${action}" ${attrs}>${esc(t(key))}</button>`;
  const part = selector => board.querySelector(selector);
  const art = (name, className, size) => `<img class="${className}" src="${companionAssetRoot}art/toth-${name}.webp" width="${size}" height="${size}" alt="">`;
  const iconLabel = (key) => `aria-label="${esc(t(key))}" title="${esc(t(key))}"`;
  const settingsLink = (key, kind) => `<a href="#settings/toth" id="deck-ai-configure" class="${kind}" ${iconLabel(key)}>${icon("settings")}${kind.includes("button") ? esc(t(key)) : ""}</a>`;
  const retryBody = () => {
    const body = ui.lastSubmit?.body;
    return body && body.text === ui.text.trim() && body.allow_partial === ui.partial && body.allow_missing === ui.missing ? body : null;
  };
  const threadPath = (path, thread) => `${path}?thread=${encodeURIComponent(thread)}`;
  const write = (path, method, body, signal) => api(endpoint + path, { method, body, signal });
  const read = (path, signal) => api(endpoint + path, { cache: "no-store", signal });
  const readThread = (thread = ui.thread, signal) => read(threadPath("state", thread), signal);
  const writeThread = (path, method, body, signal, thread = ui.thread) => write(threadPath(path, thread), method, body, signal);
  const freshKey = () => [...crypto.getRandomValues(new Uint8Array(12))].map(value => value.toString(16).padStart(2, "0")).join("");
  const deckKey = draft => draft?.game ? `game-${draft.game.slot}` : draft?.record.id ? `local-${draft.record.id}` : draft?.key;
  const deckBody = draft => ({ key: deckKey(draft), name: draft.record.name.trim(), ...draftContents(draft) });
  const activeDraft = () => state.draft?.type === "decks" ? state.draft : null;
  const localDraft = () => deckKey(activeDraft()) === ui.thread ? activeDraft() : null;
  const isGeneral = () => ui.thread === "general";
  const sameDeck = (left, right) => Boolean(left && right && left.key === right.key && left.name === right.name
    && sections.every(section => left[section].length === right[section].length
      && left[section].every((id, index) => id === right[section][index])));
  const stale = () => {
    const local = localDraft(), remote = ui.value?.deck;
    return Boolean(local && remote?.key === deckKey(local) && !sameDeck(deckBody(local), remote));
  };
  const inventoryStatus = () => ui.value?.inventory_status || state.save?.data?.collection?.inventory_status;
  const inventoryBlocked = () => ["unavailable", "stale"].includes(inventoryStatus())
    || Boolean(!ui.value?.inventory_status && state.save && state.connection !== "connected");
  const profileBackup = () => state.profile ? "deck-ai-previous-draft." + state.profile : "";
  const hasBackup = () => Boolean(profileBackup() && stored(profileBackup(), null));

  function accept(value, session = ui) {
    if (value && value.thread !== session.thread) return;
    session.value = value;
    const proposal = value?.proposal;
    if (proposal?.id !== session.selectedProposal) {
      session.selectedProposal = proposal?.id;
      session.selected.clear();
    }
    const ids = [...(value?.seed_id ? [value.seed_id] : []), ...(proposal?.changes || []).map(change => change.card_id)];
    if (session === ui && ui.open && ids.some(id => !state.cards.has(Number(id)))) void fetchCards(ids).then(() => {
      if (ui === session && ui.open && ui.value === value) renderBoard();
    });
  }

  async function sync(deck, seed, forceSeed = false) {
    if (deck.key !== ui.thread) return;
    if (sameDeck(deck, ui.value?.deck) && (!forceSeed || Number(seed || 0) === Number(ui.value?.seed_id || 0))) return;
    const session = ui;
    const generation = session.generation;
    const body = { revision: ui.value.revision, deck };
    if (forceSeed || seed != null) body.seed_id = seed ?? null;
    const value = await writeThread("context", "PUT", body);
    if (session === ui && generation === ui.generation) accept(value);
  }

  async function perform(busy, fn, { refreshOnConflict = true, background = false } = {}) {
    if (ui.inFlight) return;
    const session = ui;
    const generation = session.generation;
    const current = () => (background || session === ui) && generation === session.generation;
    const renderCurrent = () => { if (session === ui && session.open) renderBoard(); };
    Object.assign(session, { inFlight: true, busy, error: "", notice: "" });
    renderCurrent();
    try {
      await fn(current);
    } catch (error) {
      if (!current()) return;
      if (error.name === "AbortError" && busy === "deckAiSending") {
        session.notice = t("deckAiCanceled");
      } else if (!host && error.status === 403) {
        accept(null, session);
        session.error = t("deckAiHostOnly");
      } else if (error.status === 409 && refreshOnConflict) {
        const value = await readThread(session.thread).catch(() => session.value);
        if (!current()) return;
        accept(value, session);
        if (busy === "deckAiSending" && ["revision_conflict", "stale_revision", "deck_ai_revision", "profile_changed", "request_id_conflict"].includes(error.code)) {
          session.lastSubmit = null;
        }
        session.error = error.code && !["revision_conflict", "stale_revision", "deck_ai_revision"].includes(error.code)
          ? error.message : t("deckAiConflict");
      } else session.error = error.message;
    } finally {
      if (current()) {
        session.inFlight = false;
        session.busy = "";
        renderCurrent();
      }
    }
  }

  function syncLabel() {
    if (!ui.value) return "";
    return `<span class="deck-ai-provider-state" data-ready="${Boolean(ui.value.configured)}">`
      + esc(t(ui.value.configured ? "deckAiConfigured" : "deckAiOff")) + "</span>";
  }

  function contextMarkup() {
    if (isGeneral()) return `<div class="deck-ai-context-name">${icon("chat")}
      <strong>${esc(t("deckAiGeneral"))}</strong></div>
      <a href="#decks" class="button small deck-ai-editor-link" data-ai="archive">${esc(t("deckAiEdit"))}</a>`;
    const { deck, seed_id: seed } = ui.value;
    const draft = localDraft();
    const disabled = ui.inFlight ? "disabled" : "";
    return `<div class="deck-ai-context-name">${icon("decks")}<div><span>${esc(t("deckAiActive"))}</span>
      <strong>${esc(draft?.record.name.trim() || deck?.name || t("deckAiUntitled"))}</strong>
      ${deck ? `<small>${sections.map(section => `${esc(t(section))} ${n(deck[section].length)}`).join(" · ")}</small>` : ""}
      ${seed ? `<small>${esc(t("recentSeed") + " · " + cardName(seed))}</small>` : ""}</div></div><div class="actions">
      ${draft && (!deck || stale()) ? btn("deckAiUse", "use", disabled, "small") : ""}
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
    const bullets = !user && Array.isArray(entry.bullets) ? entry.bullets.filter(item => typeof item === "string" && item.trim()) : [];
    const caveat = !user && typeof entry.caveat === "string" ? entry.caveat.trim() : "";
    return `<li class="deck-ai-message" data-role="${user ? "user" : "assistant"}">
      ${user ? "" : art("avatar", "deck-ai-message-avatar", 34)}
      <div class="deck-ai-message-body"><span class="deck-ai-speaker">${esc(t(user ? "deckAiYou" : "deckAiAssistant"))}</span>
      <p>${esc(entry.text)}</p>${bullets.length ? `<ul class="deck-ai-answer-points">${bullets.map(item => `<li>${esc(item)}</li>`).join("")}</ul>` : ""}
      ${caveat ? `<p class="deck-ai-answer-caveat">${esc(caveat)}</p>` : ""}${historyProposal(entry.proposal, index)}</div></li>`;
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
      : [["deckAiExploreChip", "deckAiExplore"], ["deckAiSeedChip", "deckAiSeedIdeas"], ["deckAiStatsChip", "deckAiStats"]];
    const choices = options.length ? options.map(phrase => [phrase, phrase]) : (list.length ? [] : starters.map(pair => pair.map(t)));
    return choices.length ? `<div class="deck-ai-prompts" role="group" aria-label="${esc(t("deckAiSuggestions"))}">${choices.map(([label, phrase], index) =>
      `<button type="button" class="button deck-ai-pill" data-ai="prompt" data-focus="prompt-${index}" data-phrase="${esc(phrase)}"
        ${ui.inFlight ? "disabled" : ""}>${icon("arrow")}${esc(label)}</button>`).join("")}</div>` : "";
  }

  function emptyMarkup() {
    if (!ui.value && ui.busy === "deckAiLoading") return "";
    const unavailable = ui.value && !ui.value.configured;
    const intro = isGeneral() ? "deckAiGeneralIntro" : "deckAiIntro";
    const detail = isGeneral() ? "deckAiGeneralDetail" : "deckAiIntroDetail";
    return `${art("avatar", "deck-ai-empty-avatar", 112)}
      <h3>${esc(t(unavailable || !ui.value ? "deckAiTitle" : intro))}</h3>
      ${ui.value ? `<p>${esc(t(unavailable ? host ? "deckAiUnconfigured" : "deckAiHostConfig" : detail))}</p>` : ""}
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
    sendButton.disabled = !ui.value?.configured || !ui.text.trim() || ui.inFlight || stale()
      || (!isGeneral() && (!ui.value.deck || !localDraft() || localDraft().saving));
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
    const warning = stale() ? "deckAiDraftChanged" : !draft ? "deckAiUseToApply" : "";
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
    const title = ui.page ? "h1" : "h2";
    const back = ui.page
      ? `<a href="${esc(ui.back || "#home")}" class="deck-ai-tool deck-ai-page-back" id="deck-ai-close" ${iconLabel("deckAiReturn")}>${icon("back")}</a>`
      : `<button type="button" class="deck-ai-tool" id="deck-ai-close" data-ai="close" ${iconLabel("deckAiReturn")}>${icon("close")}</button>`;
    return `<div class="deck-ai-identity">${art("avatar", "deck-ai-header-avatar", 48)}
      <div><${title} id="deck-ai-title">${esc(t("deckAiTitle"))}</${title}>${syncLabel()}</div></div>
      <div class="deck-ai-hero-actions">${host && ui.value?.configured ? settingsLink("deckAiOpenSettings", "deck-ai-tool") : ""}${back}</div>`;
  }

  function statusMarkup() {
    const message = ui.error || ui.notice || (ui.busy ? t(ui.busy) : "");
    const inventory = ui.value && (inventoryBlocked()
      ? isGeneral() ? "deckAiGeneralInventoryUnavailable" : "deckAiInventoryUnavailable"
      : inventoryStatus() === "partial" ? "deckAiInventoryPartial" : "");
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
    const hasProposal = !isGeneral() && Boolean(proposal?.changes?.length && proposal.deck_key === ui.value.deck?.key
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
    const sameThread = renderedThread === ui && !ui.restoreScroll;
    const wasVisible = sameThread && scroller.clientHeight > 0;
    const atEnd = ui.stickToEnd || (wasVisible
      ? scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop < 32 : ui.scroll === null);
    const oldScroll = wasVisible ? scroller.scrollTop : ui.scroll;
    if (wasVisible) ui.scroll = atEnd ? null : oldScroll;
    if (sameThread) rememberHistory();
    ui.restoreScroll = false;
    renderedThread = ui;
    part(".deck-ai-hero").innerHTML = headerMarkup();
    const context = part(".deck-ai-context");
    context.hidden = !isGeneral() && !ui.value;
    context.innerHTML = context.hidden ? "" : contextMarkup();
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
    opts.hidden = !ui.value;
    const tools = ui.value?.tools || [];
    opts.dataset.enabled = ui.partial || ui.missing || tools.some(tool => !tool.enabled);
    part("#deck-ai-options-label").innerHTML = `${icon("settings")}<span>${esc(t("deckAiSettingsLabel"))}</span>${icon("chevronDown")}`;
    const toolChoices = tools.filter(tool => toolLabels[tool.id]).map(tool =>
      `<label class="check"><input type="checkbox" id="deck-ai-tool-${esc(tool.id)}" data-ai-tool="${esc(tool.id)}"
        ${tool.enabled ? "checked" : ""} ${ui.inFlight ? "disabled" : ""}>${esc(t(toolLabels[tool.id]))}</label>`).join("");
    const proposalFlags = ui.value?.deck && tools.some(tool => tool.id === "proposals" && tool.enabled)
      ? `<div class="deck-ai-proposal-options"><label class="check"><input type="checkbox" id="deck-ai-partial"
        ${ui.partial ? "checked" : ""} ${ui.inFlight ? "disabled" : ""}>${esc(t("deckAiPartial"))}</label>
        <label class="check"><input type="checkbox" id="deck-ai-missing" ${ui.missing ? "checked" : ""}
        ${ui.inFlight ? "disabled" : ""}>${esc(t("deckAiMissing"))}</label></div>` : "";
    part(".deck-ai-flags").innerHTML = `<fieldset><legend>${esc(t("deckAiThreadTools"))}</legend>
      ${toolChoices}</fieldset>${proposalFlags}
      ${btn("deckAiReset", "reset", ui.inFlight || !ui.value?.messages?.length ? "disabled" : "", "small")}`;
    for (const [id, label, glyph] of [["#deck-ai-send", "deckAiSend", "arrowUp"], ["#deck-ai-cancel-turn", "deckAiCancel", "stop"]]) {
      const element = part(id);
      element.setAttribute("aria-label", t(label));
      element.title = t(label);
      element.innerHTML = icon(glyph);
    }
    renderPanels();
    syncComposer();
    for (const item of log.querySelectorAll("[data-ai-history]")) item.open = ui.openHistory.has(item.dataset.aiHistory);
    if (scroller.clientHeight) scroller.scrollTop = atEnd ? scroller.scrollHeight : oldScroll || 0;
    ui.stickToEnd = false;
    if (field && (!focused.isConnected || !focused.getClientRects().length)) {
      const replacement = [...board.querySelectorAll("[id], [data-ai], [data-focus]")].find(item =>
        (item.id || item.dataset.focus || item.dataset.ai) === field && !item.disabled && item.getClientRects().length);
      const controls = [replacement, part("#deck-ai-cancel-turn"), prompt, part("#deck-ai-close"), scroller];
      controls.find(item => item?.getClientRects().length)?.focus({ preventScroll: true });
    }
  }

  function rememberHistory() {
    ui.openHistory = new Set([...board.querySelectorAll("[data-ai-history][open]")].map(item => item.dataset.aiHistory));
  }

  function updateExpanded() {
    for (const entry of [$("deck-ai-builder-entry")].filter(Boolean)) {
      entry.setAttribute("aria-expanded", String(ui.open && !isGeneral()));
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
    const target = (ui.page && page) || (!isGeneral() && dock && desktop.matches && host ? dock : dialog);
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
      const session = ui;
      const { value: before, generation } = session;
      try {
        const value = await readThread(session.thread);
        if (ui !== session || !ui.open || ui.inFlight || ui.value !== before || generation !== ui.generation) return;
        if (before && value.revision === before.revision && value.configured === before.configured
          && value.allow_paired === before.allow_paired && value.inventory_status === before.inventory_status) return;
        if (!ui.lastSubmit) ui.error = "";
        accept(value);
        renderBoard();
      } catch (error) {
        if (ui !== session || !ui.open || ui.inFlight || host || error.status !== 403 || generation !== ui.generation) return;
        if (ui.value) { accept(null); ui.error = t("deckAiHostOnly"); renderBoard(); }
      }
    }, 4000);
  }

  function open(trigger, seed = null) {
    const draft = activeDraft();
    const thread = deckKey(draft) || "general";
    if (ui.open && ui.thread === thread && !seed) { close(); return; }
    void activate(thread, { trigger, seed });
  }

  async function activate(thread, { trigger = null, seed = null, page = false, from } = {}) {
    close(false);
    if (!threads.has(thread)) threads.set(thread, threadState(thread));
    ui = threads.get(thread);
    if (from) ui.back = from;
    ui.page = page;
    ui.returnFocus = trigger;
    ui.open = true;
    ui.restoreScroll = true;
    part(".deck-ai-options").open = false;
    part(".deck-ai-proposal-pane").scrollTop = 0;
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
      const draft = localDraft();
      if (draft?.record.id && ui.thread.startsWith("local-")) await finishPromotion(ui.thread);
      if (!current()) return;
      const value = await readThread();
      if (!current()) return;
      accept(value);
      if (draft && draft === localDraft()) {
        await sync(deckBody(draft), seed ?? ui.value.seed_id ?? draft.seed, seed !== null);
        if (current() && seed && !ui.text.trim()) ui.text = t("deckAiBuildSeed");
      } else if (isGeneral() && seed && !ui.text.trim()) {
        ui.text = t("deckAiGeneralCard").replace("{card}", () => cardName(seed));
      }
      if (current() && failedTurn && ui.lastSubmit === failedTurn) Object.assign(ui, failure);
    });
  }

  function enterPage(from) {
    if (state.route !== "toth" || ui.open) return;
    void activate("general", { page: true, from });
  }

  function close(restore = true) {
    if (!ui.open) return;
    ui.open = false;
    if (!ui.turnAbort) {
      ui.generation += 1;
      Object.assign(ui, { inFlight: false, busy: "", pendingTurn: null });
    }
    ui.stickToEnd = false;
    ui.beforeFocus = null;
    const scroller = part(".deck-ai-scroll");
    if (scroller.clientHeight) ui.scroll = scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop < 32 ? null : scroller.scrollTop;
    rememberHistory();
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

  const promotionKey = (profile, destination) => `deck-ai-promotion.${profile || "default"}.${destination}`;

  async function finishPromotion(destination, profile = state.profile) {
    const storageKey = promotionKey(profile, destination);
    let promotion = stored(storageKey, null);
    const pending = threads.get(promotion?.source)?.turnCompletion;
    if (pending) {
      await pending;
      if (profile !== state.profile) return;
      promotion = stored(storageKey, null);
    }
    if (!promotion) return;
    const { source, deck } = promotion;
    for (let attempt = 0; attempt < 2; attempt++) {
      if (profile !== state.profile) return;
      const stateFrom = await readThread(source);
      if (profile !== state.profile) return;
      if (!stateFrom.deck) { remember(storageKey, null); return; }
      try {
        const stateTo = await writeThread("context", "PUT", { revision: stateFrom.revision, deck, move_from: source }, undefined, destination);
        remember(storageKey, null);
        if (profile !== state.profile) return;
        const previous = threads.get(source);
        if (previous) {
          const next = threads.get(destination) || threadState(destination);
          Object.assign(next, { value: stateTo, text: next.text || previous.text, partial: previous.partial, missing: previous.missing });
          threads.set(destination, next);
          threads.delete(source);
        }
        return;
      } catch (error) {
        if (error.status !== 409 || attempt) throw error;
      }
    }
  }

  async function promoteDraft(draft, saved, profile) {
    if (draft.game || draft.record.id || profile !== state.profile) return;
    const source = deckKey(draft);
    const destination = `local-${saved.id}`;
    if (ui.thread === source) close(false);
    const deck = { key: destination, name: saved.name, ...draftContents({ record: saved }) };
    remember(promotionKey(profile, destination), { source, deck });
    const finish = async () => {
      try { await finishPromotion(destination, profile); }
      catch (error) {
        if (threads.get(source)?.value?.deck) showToast(t("deckAiPromotionPending"));
        if ([403, 404].includes(error.status) && !threads.has(source)) remember(promotionKey(profile, destination), null);
      }
    };
    if (threads.get(source)?.turnCompletion) void finish();
    else await finish();
  }

  function updateSelection() {
    const total = ui.value.proposal.changes.length;
    const size = ui.selected.size;
    board.querySelector("#deck-ai-count").textContent = t("deckAiSelected") + " · " + n(size);
    board.querySelector("#deck-ai-select").textContent = t(size === total ? "deckAiClear" : "deckAiSelectAll");
    const draft = localDraft();
    board.querySelector("#deck-ai-apply").disabled = !size || stale() || inventoryBlocked() || !draft || draft.saving;
  }

  function saveApplied(draft, deck, undo, profile = state.profile) {
    Object.assign(draft.record, Object.fromEntries(sections.map(section => [section, deck[section]])));
    draft.undo = undo;
    if (draft === activeDraft()) {
      if (state.route === "decks" && $("draft-items")) updateDraft();
      else persistDraft();
    } else storeDraft(profile, draft, draft.section);
  }

  async function apply() {
    const marker = localDraft();
    if (!marker || marker.saving || !ui.selected.size || stale() || inventoryBlocked()) return;
    await perform("deckAiAppPending", async currentOperation => {
      const before = ui.value;
      const contents = deckBody(marker);
      const initialProfile = state.profile;
      const result = await writeThread("apply", "POST", { revision: before.revision,
        proposal_id: before.proposal.id, selected: [...ui.selected] });
      if (currentOperation()) accept(result.state);
      if (initialProfile !== state.profile) return;
      const current = activeDraft() === marker ? marker : marker.game ? savedGameDraft(marker.game.slot) : savedDraft();
      if (current?.key !== marker.key || current.saving || !sameDeck(contents, deckBody(current))) {
        if (currentOperation()) ui.error = t("deckAiDraftChanged");
        return;
      }
      const undo = Object.fromEntries(sections.map(section => [section, [...before.deck[section]]]));
      saveApplied(current, result.deck, undo, initialProfile);
      void fetchCards(sections.flatMap(section => result.deck[section])).then(() => {
        if (deckKey(activeDraft()) === result.deck.key && $("draft-items")) updateDraft();
      });
      if (currentOperation()) ui.notice = t("deckAiApplied");
    });
  }

  async function undo() {
    const draft = localDraft();
    if (!draft?.undo || draft.saving) return;
    const current = deckBody(draft);
    const old = { ...current, ...draft.undo };
    saveApplied(draft, old, null);
    if (!sameDeck(current, ui.value.deck)) {
      ui.notice = t("deckAiUndone");
      renderBoard();
      return;
    }
    await perform("deckAiSyncing", async currentOperation => {
      await sync(old, ui.value.seed_id);
      if (currentOperation()) ui.notice = t("deckAiUndone");
    });
  }

  function useDraft(draft) {
    startDraft("decks", draft.record, draft.seed, draft);
    $("record-name")?.focus({ preventScroll: true });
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
    if (part("#deck-ai-send").disabled || !prompt) return;
    const body = retry || { revision: ui.value.revision, text: prompt, request_id: freshKey(),
      allow_partial: ui.partial, allow_missing: ui.missing, language: prefs.lang === "en" ? "en" : "pt" };
    const session = ui;
    const controller = new AbortController();
    Object.assign(session, { turnAbort: controller, lastSubmit: { body }, pendingTurn: body, stickToEnd: true });
    part(".deck-ai-options").open = false;
    const task = perform("deckAiSending", async current => {
      const value = await writeThread("turn", "POST", body, controller.signal, session.thread);
      if (!current()) return;
      session.pendingTurn = null;
      const newProposal = value.proposal && value.proposal.id !== session.value?.proposal?.id;
      accept(value, session);
      if (newProposal) {
        session.panel = "proposal";
        session.selected = new Set(value.proposal.changes.map(change => change.key));
      }
      session.text = "";
      session.lastSubmit = null;
    }, { background: true });
    session.turnCompletion = task;
    try { await task; }
    finally {
      if (session.turnAbort === controller) {
        Object.assign(session, { turnAbort: null, pendingTurn: null, turnCompletion: null });
      }
    }
  }

  board.addEventListener("click", event => {
    const action = event.target.closest("[data-ai]");
    if (!action || action.disabled) return;
    switch (action.dataset.ai) {
      case "close": close(); break;
      case "cancel-turn": ui.turnAbort?.abort(); break;
      case "retry-turn": void send(); break;
      case "reset": {
        if (!ui.value || !window.confirm(t("deckAiConfirmReset"))) break;
        const session = ui;
        void perform("deckAiResetting", async current => {
          const value = await writeThread("reset", "POST", { revision: session.value.revision }, undefined, session.thread);
          if (!current()) return;
          accept(value, session);
          Object.assign(session, { text: "", lastSubmit: null, panel: "chat", notice: t("deckAiResetDone") });
          part(".deck-ai-options").open = false;
        });
        break;
      }
      case "load": void load(); break;
      case "panel": ui.panel = action.dataset.panel; renderBoard(); break;
      case "archive":
        if (!event.ctrlKey && !event.metaKey && !event.altKey && !event.shiftKey) {
          event.preventDefault();
          navigateDeckArchive();
        }
        break;
      case "use": void perform("deckAiSyncing", async () => {
        const draft = localDraft();
        if (draft) await sync(deckBody(draft), ui.value.seed_id ?? draft.seed, true);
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
    if (dataset.aiTool && ui.value) {
      const session = ui;
      const enabled = session.value.tools.filter(tool => tool.id === dataset.aiTool ? checked : tool.enabled)
        .map(tool => tool.id);
      void perform("deckAiSavingTools", async current => {
        const value = await writeThread("tools", "PUT", { revision: session.value.revision, enabled },
          undefined, session.thread);
        if (current()) {
          accept(value, session);
          session.lastSubmit = null;
        }
      });
      return;
    }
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

  function clearCatalog() {
    config.catalog?.controller.abort();
    config.catalog = null;
  }

  const catalogRows = () => config.catalog?.value?.models || [];
  const billingFor = row => Object.hasOwn(billingLabels, row.billing) ? row.billing : "unknown";

  function modelResults() {
    const models = catalogRows();
    const { query = "", billing = "" } = config.catalog || {};
    const term = query.trim().toLocaleLowerCase();
    const filtered = models.filter(row => (!billing || billingFor(row) === billing)
      && `${row.label} ${row.id}`.toLocaleLowerCase().includes(term));
    if (!filtered.length) return `<p class="muted">${esc(t(models.length ? "deckAiModelsNoMatch" : "deckAiModelsEmpty"))}</p>`;
    return `<ul class="deck-ai-model-results" aria-label="${esc(t("deckAiModel"))}">${filtered.map(row => {
      const label = row.label || row.id;
      const billing = billingFor(row);
      return `<li><button type="button" class="deck-ai-model-choice" data-ai="pick-model" data-model="${esc(row.id)}"
        aria-pressed="${row.id === config.working.model}"><span><strong>${esc(label)}</strong>${label === row.id ? "" : `<small>${esc(row.id)}</small>`}</span>
        <small class="deck-ai-billing" data-billing="${billing}">${esc(t(billingLabels[billing]))}</small></button></li>`;
    }).join("")}</ul>`;
  }

  function modelCatalogMarkup(provider) {
    if (!provider || provider.id === "none") return "";
    const catalog = config.catalog;
    const hasModels = catalogRows().length > 0;
    const unavailable = config.working.remove ? "deckAiModelsRemove"
      : provider.auth === "oauth" && !config.working.account ? "deckAiModelsAccount" : "";
    const categories = [...new Set(catalogRows().map(billingFor))];
    const url = catalog?.value?.billing_url;
    const pricing = /^https:\/\//.test(url || "")
      ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(t("deckAiBillingDetails"))}</a>` : "";
    const feedback = unavailable ? t(unavailable) : catalog?.error || (catalog?.busy ? t("deckAiModelsLoading") : "");
    return `<section class="deck-ai-model-catalog" aria-label="${esc(t("deckAiListModels"))}">
      <div class="actions">${btn("deckAiListModels", "list-models", `id="deck-ai-list-models" aria-controls="deck-ai-model-results"${unavailable ? " disabled" : ""}${catalog?.busy ? ' aria-disabled="true"' : ""}`, "small")}${pricing}</div>
      <div class="deck-ai-model-feedback${catalog?.error ? " deck-ai-error" : ""}" role="status">${esc(feedback)}</div>
      ${hasModels ? `<div class="deck-ai-model-filters"><label class="field" for="deck-ai-model-search"><span>${esc(t("deckAiModelSearch"))}</span>
        <input type="search" id="deck-ai-model-search" value="${esc(catalog.query)}" autocomplete="off"></label>
        <label class="field" for="deck-ai-model-billing"><span>${esc(t("deckAiModelBilling"))}</span><select id="deck-ai-model-billing">
          <option value="">${esc(t("deckAiAllBilling"))}</option>${categories.map(key => `<option value="${key}" ${key === catalog.billing ? "selected" : ""}>${esc(t(billingLabels[key]))}</option>`).join("")}
        </select></label></div>` : ""}
      <div id="deck-ai-model-results" aria-busy="${Boolean(catalog?.busy)}">${catalog?.value ? modelResults() : ""}</div></section>`;
  }

  async function listModels() {
    if (config.catalog?.busy || config.working.remove) return;
    const provider = currentProvider();
    const body = { provider: provider.id };
    if (provider.auth === "api_key") {
      const key = settings.querySelector("#deck-ai-key")?.value.trim();
      if (key) body.api_key = key;
    } else if (provider.auth === "oauth" && config.working.account) body.account_id = config.working.account;
    const catalog = { busy: true, query: "", billing: "", controller: new AbortController() };
    config.catalog = catalog;
    renderSettings();
    try {
      catalog.value = await write("models", "POST", body, catalog.controller.signal);
    } catch (error) {
      catalog.error = error.code === "provider_not_configured" && provider.auth === "api_key" ? t("deckAiModelsKey") : error.message;
    } finally {
      catalog.busy = false;
      if (config.catalog === catalog) renderSettings();
    }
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
    const activeOauth = auth?.connected && auth.active_account === work.account;
    const available = activeOauth ? auth.models || [] : [];
    const models = provider?.auth === "oauth"
      ? [...new Map([...available, ...catalogRows()].map(row => [row.id, row])).values()] : [];
    const oauthAvailable = provider?.auth === "oauth" && (activeOauth || models.length > 0);
    const modelControl = provider?.auth === "oauth"
      ? `<select id="deck-ai-model" ${!oauthAvailable || !models.length ? "disabled" : ""}><option value="">${esc(t("deckAiModel"))}</option>
        ${work.model && !models.some(item => item.id === work.model) ? `<option value="${esc(work.model)}" selected>${esc(work.model)}</option>` : ""}
        ${models.map(item => `<option value="${esc(item.id)}" ${item.id === work.model ? "selected" : ""}>${esc(item.label || item.id)}</option>`).join("")}</select>`
      : `<input id="deck-ai-model" type="text" maxlength="180" value="${esc(work.model)}" placeholder="${esc(provider?.default_model || "")}" autocomplete="off">`;
    const choices = config.value.choices.map(item => `<option value="${esc(item.id)}" ${item.id === work.provider ? "selected" : ""}>
      ${esc(item.id === "none" ? t("deckAiDisabled") : item.label)}</option>`).join("");
    return `<form id="deck-ai-settings-form"><fieldset ${config.busy ? "disabled" : ""}>
      <div class="deck-ai-settings-fields"><label class="field" for="deck-ai-provider"><span>${esc(t("deckAiProvider"))}</span>
      <select id="deck-ai-provider">${choices}</select></label>${work.provider !== "none" ?
        `<label class="field" for="deck-ai-model"><span>${esc(t(provider?.auth === "oauth" ? "deckAiModel" : "deckAiModelId"))}</span>${modelControl}</label>` : ""}${keyField}</div>
      ${provider?.auth === "oauth" ? authMarkup() : ""}
      ${modelCatalogMarkup(provider)}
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
    const { id, value } = event.target;
    if (id === "deck-ai-model") {
      config.working.model = value;
      const results = settings.querySelector("#deck-ai-model-results");
      if (config.catalog?.value && results) results.innerHTML = modelResults();
    }
    if (id === "deck-ai-key" && config.catalog) {
      clearCatalog();
      const caret = event.target.selectionStart;
      renderSettings();
      settings.querySelector("#deck-ai-key")?.setSelectionRange(caret, caret);
    }
    if (id === "deck-ai-model-search" && config.catalog?.value) {
      config.catalog.query = value;
      settings.querySelector("#deck-ai-model-results").innerHTML = modelResults();
    }
  });
  settings.addEventListener("change", event => {
    const { id, value, checked } = event.target;
    if (id === "deck-ai-provider") {
      clearCatalog();
      config.working.provider = value;
      config.working.remove = false;
      config.working.model = value === config.value.provider ? config.value.model || ""
        : value === "chatgpt" ? config.auth?.models?.[0]?.id || "" : currentProvider()?.default_model || "";
      renderSettings({ clearKey: true });
    }
    if (id === "deck-ai-account") {
      clearCatalog();
      config.working.account = value;
      config.working.model = value === config.auth?.active_account
        ? (config.value.provider === "chatgpt" ? config.value.model : config.auth?.models?.[0]?.id) || "" : "";
      renderSettings();
    }
    if (id === "deck-ai-pair") config.working.allow_paired = checked;
    if (id === "deck-ai-remove-key") { clearCatalog(); config.working.remove = checked; renderSettings({ clearKey: true }); }
    if (id === "deck-ai-model-billing" && config.catalog?.value) {
      config.catalog.billing = value;
      settings.querySelector("#deck-ai-model-results").innerHTML = modelResults();
    }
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
    if (action === "list-models") void listModels();
    if (action === "pick-model") {
      config.working.model = control.dataset.model;
      settings.querySelector("#deck-ai-model").value = config.working.model;
      for (const option of settings.querySelectorAll("[data-model]")) option.setAttribute("aria-pressed", String(option === control));
    }
    if (action === "settings-retry") void settingTask(async () => initializeSettings(await read("settings")));
    if (action === "test") {
      const body = settingsBody();
      void settingTask(async () => {
        await write("providers/test", "POST", body);
        config.notice = t("deckAiTested");
      });
    }
    if (action === "sign-in" || action === "new-account") void settingTask(async () => {
      clearCatalog();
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
      clearCatalog();
      config.auth = await write("auth/logout", "POST", {});
      clearInterval(config.timer);
      config.url = "";
      config.working.model = "";
      config.working.account = config.auth.active_account || "";
      initializeSettings(await read("settings"), { keepProvider: true });
    });
  });

  function mount() {
    if (ui.open && !isGeneral() && !localDraft()) close(false);
    present();
    if (ui.open && !ui.inFlight) renderBoard();
    const mountPoint = $("deck-ai-settings");
    if (!host || !mountPoint) {
      config.beforeFocus = null;
      config.active = false;
      clearCatalog();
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
    install: dictionary => Object.assign(dictionary, labels), mount, open, close, enterPage, hasBackup, restoreDraft, promoteDraft,
    beforeRender: () => {
      const focus = document.activeElement;
      if (board.contains(focus)) ui.beforeFocus = focus;
      if (settings.contains(focus)) config.beforeFocus = focus;
    },
    draftChanged: () => {
      if (ui.open && !isGeneral() && !localDraft()) close(false);
      else if (ui.open && !ui.inFlight) renderBoard();
    },
    resetProfile: () => {
      close(false);
      for (const session of threads.values()) {
        session.generation += 1;
        session.turnAbort?.abort();
      }
      threads.clear();
      ui = threadState("general");
    },
  };
})();

