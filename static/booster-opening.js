(() => {
  "use strict";

  const copy = {
    room: ["Sala de boosters", "Booster room"],
    simulate: ["Simular abertura", "Simulate opening"],
    simulate_note: ["Prévia sem débito ou alteração da coleção.", "Preview with no DP spent or changes to your collection."],
    commit: ["Abrir e gravar no save", "Open and write to save"],
    native: ["Compra na loja do jogo via Steam Link", "Buy in the game's shop via Steam Link"],
    balance: ["Saldo atual", "Current balance"],
    available_balance: ["Saldo disponível", "Available balance"],
    cost: ["Preço da abertura", "Opening cost"],
    after: ["Saldo após abertura", "Balance after opening"],
    dp_before: ["Saldo anterior", "Previous balance"],
    refresh: ["Atualizar saldo e disponibilidade", "Refresh balance and availability"],
    checking: ["Verificando disponibilidade…", "Checking availability…"],
    opening: ["Abrindo booster…", "Opening booster…"],
    opening_queued: ["Abertura pendente", "Opening pending"],
    queued_notice: ["O saldo e a coleção aguardam confirmação no jogo.", "Your balance and collection are awaiting confirmation in the game."],
    unconfirmed_notice: ["Verificando se o jogo gravou o saldo e a coleção desta abertura.",
      "Checking whether the game saved the balance and collection from this opening."],
    queued_waiting: ["A abertura aguarda disponibilidade para gravar. O Companion continua tentando enquanto esta sala estiver aberta.",
      "The opening is waiting for the game to become available for saving. Companion will keep trying while this room is open."],
    queued_unwritten: ["Abertura não gravada", "Opening not saved"],
    stale_opening: ["Gravação não confirmada", "Save not confirmed"],
    review_pending: ["Ver abertura pendente", "Review pending opening"],
    queue_title: ["Fila de aberturas", "Opening queue"],
    queue_active_count: ["em andamento", "in progress"],
    queue_finished_one: ["encerrada", "finished"],
    queue_finished_count: ["encerradas", "finished"],
    queue_hide_finished: ["Limpar encerradas", "Clear finished"],
    queue_reserved: ["DP reservados", "Reserved DP"],
    queue_waiting: ["Aguardando gravação", "Waiting to save"],
    queue_syncing: ["Gravando no jogo", "Saving in the game"],
    queue_review: ["Verificando a gravação", "Checking the save"],
    queue_confirmed: ["Confirmada", "Confirmed"],
    queue_cancelled: ["Cancelada", "Canceled"],
    queue_unverified: ["Encerrada sem confirmação", "Closed without confirmation"],
    queue_cancel_notice: ["O pedido foi encerrado. Confira o saldo antes de confirmar outra abertura.",
      "This order has ended. Check your balance before confirming another opening."],
    queue_unverified_notice: ["A gravação deste pedido ficou sem confirmação. Confira o saldo e a coleção no jogo.",
      "The save for this order could not be confirmed. Check your balance and collection in the game."],
    queue_result: ["Ver cartas", "View cards"],
    queue_position: ["Posição na fila", "Queue position"],
    reopen: ["Abrir outro", "Open another"],
    load_error: ["Não foi possível verificar a abertura.", "Opening availability could not be checked."],
    request_error: ["Não foi possível concluir a operação.", "The operation could not be completed."],
    recover: ["Recuperar resultado", "Recover result"],
    result_uncertain: ["O resultado pode já estar no save. A recuperação retoma a mesma abertura confirmada.",
      "The result may already be in the save. Recovery continues the same confirmed opening."],
    confirm: ["Confirmar abertura", "Confirm opening"],
    confirm_note: ["O Companion descontará o preço em DP e gravará as cópias no save.", "The Companion will spend the listed DP and write the copies to the save."],
    cancel: ["Cancelar", "Cancel"],
    saved: ["Abertura gravada no save", "Opening written to the save"],
    simulation: ["Abertura simulada", "Simulated opening"],
    review_saved: ["Ver última abertura", "Review last opening"],
    session_opening: ["Abertura confirmada no jogo", "Opening confirmed in the game"],
    session_save_pending: ["O jogo aplicou as cartas e os DP. A gravação do arquivo de save ainda está pendente.",
      "Cards and DP were applied in the game. The save file is still pending."],
    observed_opening: ["Abertura registrada na sessão", "Opening recorded in the session"],
    observed_save_pending: ["As cartas foram confirmadas na sessão em que a abertura ocorreu. O recibo em disco ainda está pendente.",
      "The cards were confirmed in the opening session. The save-file receipt is still pending."],
    review_simulation: ["Ver última simulação", "Review last simulation"],
    history: ["Ver Histórico", "View History"],
    close: ["Fechar", "Close"],
    open_one: ["Abrir 1", "Open 1"],
    open_ten: ["Abrir 10", "Open 10"],
    custom: ["Personalizado", "Custom"],
    cart: ["Sua pilha", "Your stack"],
    stock: ["Estoque de boosters", "Booster stock"],
    empty: ["Arraste um booster para a pilha ou use Adicionar.", "Drag a booster into the stack or choose Add."],
    sort_hint: ["Arraste para mudar a ordem ou use as setas.", "Drag to reorder or use the arrows."],
    add: ["Adicionar", "Add"],
    quantity: ["Quantidade", "Quantity"],
    remove: ["Remover", "Remove"],
    up: ["Mover para cima", "Move up"],
    down: ["Mover para baixo", "Move down"],
    locked: ["Bloqueado", "Locked"],
    unknown: ["Desbloqueio desconhecido", "Unlock status unknown"],
    continue: ["Continuar para o lacre", "Continue to the seal"],
    skip_confirmation: ["Dispensar confirmação neste perfil e navegador", "Skip confirmation for this profile and browser"],
    restore_confirmation: ["Pedir confirmação novamente", "Ask for confirmation again"],
    drag_seal: ["Arraste a faixa do lacre da esquerda para a direita.", "Drag the seal strip from left to right."],
    keyboard_seal: ["Rasgar com toque ou teclado", "Tear by tap or keyboard"],
    seal_title: ["Abertura na mesa", "At the opening table"],
    next: ["Próxima carta", "Next card"],
    pause: ["Pausar", "Pause"],
    resume: ["Continuar", "Resume"],
    all: ["Ver resultado", "View results"],
    previous_page: ["Página anterior", "Previous page"],
    next_page: ["Próxima página", "Next page"],
    page: ["Página", "Page"],
    stack_position: ["Booster", "Booster"],
    sound: ["Som", "Sound"],
    vibration: ["Vibração", "Vibration"],
    back_result: ["Voltar ao resultado", "Back to results"],
    detail_loading: ["Carregando ficha…", "Loading card details…"],
    detail_unavailable: ["A ficha completa está indisponível.", "Full card details are unavailable."],
    effect: ["Efeito", "Effect"],
    revealed: ["reveladas", "revealed"],
    common: ["Comum", "Common"],
    rare: ["Rara", "Rare"],
    new: ["Carta nova", "New card"],
    repeated: ["Repetida · +1 cópia", "Duplicate · +1 copy"],
    at_limit: ["Repetida · limite de 3", "Duplicate · limit of 3"],
    unknown_copies: ["Posse desconhecida", "Ownership unknown"],
    device_title: ["Abertura de boosters pela rede", "Booster openings over the local network"],
    remote_help: ["A liberação vale neste perfil durante o pareamento. A compra é registrada assim que o jogo puder gravar.",
      "Permission applies to this profile for the pairing session. The purchase is recorded as soon as the game can save."],
    remote_allow: ["Autorizar aberturas pela rede", "Allow network openings"],
    remote_revoke: ["Revogar liberação", "Revoke permission"],
    remote_on: ["Gravação pelo celular liberada.", "Mobile save writes allowed."],
    remote_off: ["Gravação pelo celular bloqueada.", "Mobile save writes blocked."],
    remote_pair: ["Ative o pareamento para liberar aberturas pelo celular.", "Enable pairing to allow mobile openings."],
    remote_profile: ["Conecte um perfil de jogo para liberar aberturas pelo celular.", "Connect a game profile to allow mobile openings."],
    remote_only_host: ["Peça a liberação em Dispositivos no computador anfitrião para gravar aberturas pelo celular.",
      "Allow mobile openings under Devices on the host PC."],
    remote_disabled: ["A gravação pelo celular precisa de liberação em Dispositivos no computador anfitrião.",
      "Mobile save writes require permission under Devices on the host PC."],
    save_unavailable: ["Conecte um save para gravar a abertura.", "Connect a save to write the opening."],
    save_corrupt: ["O save atual falhou na validação.", "The current save failed validation."],
    starter_unavailable: ["Resgate os baralhos iniciais no jogo para liberar a loja.", "Claim the starter decks in the game to unlock the shop."],
    shop_locked: ["Libere a loja no jogo para gravar a abertura.", "Unlock the shop in the game to write the opening."],
    pack_locked: ["Desbloqueie todos os boosters da pilha no jogo para gravar a abertura.", "Unlock every booster in the stack to write the opening."],
    pack_unavailable: ["Os dados locais deste booster estão indisponíveis.", "This booster's local data is unavailable."],
    insufficient_dp: ["Saldo insuficiente para gravar a abertura.", "You need more DP to write the opening."],
    game_not_closed: ["Não foi possível identificar a sessão do jogo. Atualize a disponibilidade.", "The game session could not be identified. Refresh availability."],
    waiting_menu: ["Você pode reservar a abertura até o jogo poder gravar.", "You can queue the opening until the game can save."],
    awaiting_save: ["O saldo exibido veio do jogo. O Companion confere o arquivo de save automaticamente para liberar a próxima compra.",
      "The balance shown comes from the running game. Companion checks the save file automatically before enabling the next purchase."],
    incompatible: ["Esta versão do jogo ainda não permite salvar durante a execução.", "This version of the game does not support saving while running yet."],
    save_uncertain: ["O jogo ainda não confirmou a gravação. Confira o comprovante antes de abrir outro booster.", "The game has not confirmed the save yet. Check the receipt before opening another pack."],
    pairing_expired: ["Abra o link atual de pareamento fornecido pelo computador anfitrião.", "Open the current pairing link from the host PC."],
    profile_changed: ["O perfil do save mudou. Confira o perfil ativo e tente novamente.", "The save profile changed. Check the active profile and try again."],
    version_changed: ["O save mudou. Confira o saldo atualizado antes de confirmar outra abertura.", "The save changed. Check the updated balance before confirming another opening."],
    reservation_cancelled: ["A reserva deixou de ser válida. Nenhum DP foi descontado por esta abertura.",
      "The reservation is no longer valid. No DP was spent on this opening."],
    reservation_exists: ["Já há uma abertura pendente neste perfil. Retome a mesma abertura.",
      "An opening is already pending for this profile. Resume the same opening."],
    save_conflict: ["O save mudou durante a operação. Atualize a disponibilidade.", "The save changed during the operation. Refresh availability."],
    idempotency_conflict: ["O identificador desta abertura já pertence a outra operação.", "This opening ID already belongs to another operation."],
    receipt_missing: ["O pedido anterior não foi encontrado. Confira o saldo para abrir outro booster.",
      "The previous order was not found. Check your balance before opening another booster."],
    receipt_stale: ["A abertura anterior ficou sem confirmação e o save mudou. Confira o saldo antes de confirmar outra abertura.",
      "The previous opening could not be confirmed and the save has changed. Check your balance before confirming another opening."],
    price_changed: ["O preço mudou. Confira o novo total antes de confirmar.", "The price changed. Check the new total before confirming."],
    pack_missing: ["Um dos boosters não está disponível no catálogo.", "A booster is unavailable in the catalog."],
    access_denied: ["Abra o link atual de pareamento para recuperar esta abertura.", "Use the current pairing link to recover this opening."],
  };

  const language = () => document.documentElement.lang || "pt-BR";
  const t = key => copy[key][language().startsWith("en") ? 1 : 0];
  const escape = value => String(value ?? "").replace(/[&<>"']/g, symbol =>
    ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[symbol]);
  const format = value => value == null ? "—" : Number(value).toLocaleString(language());
  const dp = value => value == null ? "—" : `${format(value)} DP`;
  const labelError = (error, fallback) => Object.hasOwn(copy, error.code) ? t(error.code)
    : (!language().startsWith("en") && error.status && error.message) || t(fallback);
  const button = (action, label, style = "", attributes = "") => `<button type="button" class="button ${style}"
    data-booster-action="${action}" ${attributes}>${t(label)}</button>`;
  const closeButton = () => `<button type="button" class="button booster-close" data-booster-action="close"
    aria-label="${t("close")}">×</button>`;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const SEAL_VISUAL_PACKS = 10;
  const RESULT_BOOSTERS_PER_PAGE = 10;
  const SYNC_RETRY_MS = 3000;
  const PACK_OPEN_MS = 900;
  const PACK_STAGGER_MS = 85;
  const CARD_TURN_MS = 550;
  const CARD_HOLD_MS = 2840;
  const BATCH_CARD_HOLD_MS = 1940;
  let audio;

  async function getJSON(path, {method, body, signal} = {}) {
    const response = await fetch(path, {
      method, signal, cache: "no-store",
      ...(body ? {headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {}),
    });
    const data = await response.json().catch(() => null);
    if (!response.ok || !data || data.ok === false) {
      const error = new Error(data?.error || (typeof data?.detail === "string" ? data.detail : ""));
      error.code = data?.code;
      error.status = response.ok ? undefined : response.status;
      throw error;
    }
    return data;
  }
  const request = (path, options) => getJSON(`/api/booster-open/${path}`, options);
  const post = (path, body, signal) => request(path, {method: "POST", body, signal});

  // Preserve the confirmed operation before sending it. A retry always uses that same request.
  const memory = new Map();
  function operationStore(kind, profile, packId = "cart", value) {
    const key = `millennium.booster.${kind}:${profile || "unbound"}:${packId}`;
    try {
      const storage = kind === "simulation" ? sessionStorage : localStorage;
      if (value === undefined) return JSON.parse(storage.getItem(key)) ?? memory.get(key) ?? null;
      if (value === null) storage.removeItem(key);
      else storage.setItem(key, JSON.stringify(value));
      memory.delete(key);
    } catch {
      if (value === undefined) return memory.get(key) ?? null;
      if (value === null) memory.delete(key);
      else memory.set(key, value);
    }
  }

  const openOrderStates = ["waiting", "syncing", "review"];
  const orderStates = [...openOrderStates, "confirmed", "cancelled", "unverified"];
  const isOpenOrder = order => openOrderStates.includes(order.queue_state);
  const isUnverified = result => result?.queue_state === "unverified";
  const needsConfirmation = result => result?.committed === false && !isUnverified(result)
    && (["queued", "unconfirmed"].includes(result.persistence) || result.queue_order === true);
  const invalidatesReservation = error => ["version_changed", "reservation_cancelled", "receipt_stale"].includes(error.code);
  const releasesPending = error => invalidatesReservation(error) || error.code === "idempotency_conflict";

  function unlockSound() {
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      audio ||= new Audio();
      if (audio.state === "suspended") void audio.resume().catch(() => {});
    } catch { /* Opening continues when Web Audio is unavailable. */ }
  }

  function soundCue(kind) {
    if (audio?.state !== "running") return;
    const now = audio.currentTime;
    const oscillator = audio.createOscillator();
    const gain = audio.createGain();
    oscillator.type = "sine";
    oscillator.frequency.setValueAtTime(kind === "tear" ? 185 : kind === "rare" ? 560 : 360, now);
    oscillator.frequency.exponentialRampToValueAtTime(kind === "tear" ? 55 : kind === "rare" ? 840 : 430, now + .15);
    gain.gain.setValueAtTime(.045, now);
    gain.gain.exponentialRampToValueAtTime(.001, now + .2);
    oscillator.connect(gain).connect(audio.destination);
    oscillator.start(now);
    oscillator.stop(now + .2);
  }

  function operationKey() {
    // The paired LAN is served over HTTP, where randomUUID is unavailable.
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    return Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
  }

  function balances(before, cost, after, receipt = false, reserved) {
    return `<dl class="booster-balances">
      <div><dt>${t(receipt ? "dp_before" : reserved == null ? "balance" : "available_balance")}</dt><dd>${dp(before)}</dd></div>
      <div><dt>${t("cost")}</dt><dd>${dp(cost)}</dd></div>
      <div><dt>${t("after")}</dt><dd>${dp(after)}</dd></div>
    </dl>${reserved > 0 ? `<p class="booster-reserved">${t("queue_reserved")} · ${dp(reserved)}</p>` : ""}`;
  }

  function additionalPacks(balance, cost, price) {
    if (!Number.isSafeInteger(price) || price <= 0 || !Number.isFinite(cost)) return 0;
    if (!Number.isFinite(balance)) return null;
    return Math.max(0, Math.floor((balance - cost) / price));
  }

  function roomMarkup(pack) {
    return `<section class="booster-room${pack ? ` pack-studio-era-${Number(pack.series_index)}` : ""}" aria-labelledby="booster-room-title">
      <div class="booster-room-copy"><h2 id="booster-room-title">${t("room")}</h2>
      <div class="booster-options">
        ${pack ? button("quick-one", "open_one", "primary") + button("quick-ten", "open_ten") : ""}
        ${button("custom", "custom", pack ? "" : "primary")}
      </div></div>
      <div data-booster-part="balance" hidden></div>
      <div class="booster-availability" data-booster-part="availability">
        <p data-booster-part="status" role="status"></p>
        <p data-booster-part="error" role="alert"></p>
        ${button("refresh", "refresh", "booster-text-action")}
        ${button("recover", "recover")}
        <a href="#devices" data-booster-part="devices" hidden>${t("device_title")}</a>
      </div>
      <details class="booster-order-panel" data-booster-part="order-panel" hidden>
        <summary class="booster-order-summary" data-booster-part="order-summary">
          ${t("queue_title")} <span data-booster-part="order-count"></span>
        </summary>
        <div class="booster-order-content">
          ${button("clear-finished", "queue_hide_finished", "booster-text-action")}
          <ul class="booster-orders" data-booster-part="orders"></ul>
        </div>
      </details>
      <div class="booster-history" data-booster-part="history" hidden>
        ${button("saved", "review_saved")}${button("legacy-preview", "review_pending")}${button("simulation", "review_simulation")}
      </div>
      ${button("restore-confirmation", "restore_confirmation", "booster-text-action", "hidden")}
      ${pack ? `<a class="booster-native" href="https://store.steampowered.com/remoteplay" target="_blank" rel="noopener">${t("native")}</a>` : ""}
      <dialog class="booster-dialog" aria-labelledby="booster-dialog-title" data-booster-part="dialog"></dialog>
    </section>`;
  }

  const isNew = card => card.credited === true && card.owned_before === 0;

  function cardArt(card, size = "small", lazy = false, ownership = true) {
    const id = Number(card.id);
    const art = Number.isSafeInteger(id) && id > 0
      ? `<img src="/api/cards/${id}/image?size=${size}" alt="" width="268" height="391" decoding="async"${lazy ? ' loading="lazy"' : ""}>` : "";
    return `<span class="booster-card-art">${art}${ownership && isNew(card) ? CardSummary.novelty(t("new")) : ""}</span>`;
  }

  function preloadArt(entry) {
    const id = Number(entry?.card.id);
    if (!Number.isSafeInteger(id) || id <= 0) return;
    const image = new Image();
    image.src = `/api/cards/${id}/image?size=small`;
  }

  function summary(card, info, ownership = true) {
    const rarity = card.rarity === "rare" ? "rare" : "common";
    const detail = card.credited == null ? "unknown_copies" : !card.credited ? "at_limit"
      : isNew(card) ? "" : "repeated";
    return CardSummary.render({...info, ...card}, {
      rarity, quantity: ownership ? card.owned_after : undefined, status: ownership && detail ? t(detail) : "",
    });
  }

  function revealedCard(card, info, group, index, ownership) {
    const rarity = card.rarity === "rare" ? "rare" : "common";
    return `<li><button class="booster-card booster-card-${rarity}" type="button"
      data-booster-action="card" data-card-group="${group}" data-card-index="${index}">
      ${cardArt(card, "small", true, ownership)}${summary(card, info, ownership)}</button></li>`;
  }

  function wrapper(pack, lazy = false) {
    const series = Number.isInteger(pack.series_index) ? pack.series_index : "";
    const portraits = pack.art?.kind === "portraits"
      ? Array.from({length: Math.min(2, pack.art.count)}, (_, index) =>
        `<img src="/api/packs/${Number(pack.id)}/art?portrait=${index}" alt="" decoding="async"${lazy ? ' loading="lazy"' : ""}>`).join("")
      : "";
    return `<span class="booster-wrapper pack-studio-era-${Number(pack.series_index)}" aria-hidden="true">
      <span class="booster-wrapper-portraits booster-series-face${pack.id === 1 ? " grandpa" : ""}" data-booster-series="${series}">${portraits}</span>
      <span class="booster-wrapper-name">${escape(pack.name)}</span>
    </span>`;
  }

  const deviceMarkup = () => `<section class="panel booster-device" data-booster-device aria-labelledby="booster-device-title">
    <h2 id="booster-device-title">${t("device_title")}</h2>
    <p>${t("remote_help")}</p>
    <p data-booster-device-status role="status">${t("checking")}</p>
    <p data-booster-device-error role="alert"></p>
    <button type="button" class="button primary" id="booster-device-toggle" hidden>${t("remote_allow")}</button>
    <button type="button" class="button booster-text-action" id="booster-device-refresh" hidden>${t("refresh")}</button>
  </section>`;

  function hydrateDevice(container) {
    const panel = container.querySelector("[data-booster-device]");
    if (!panel || panel.dataset.hydrated) return;
    panel.dataset.hydrated = "true";
    const toggle = panel.querySelector("#booster-device-toggle");
    const refresh = panel.querySelector("#booster-device-refresh");
    const status = panel.querySelector("[data-booster-device-status]");
    const warning = panel.querySelector("[data-booster-device-error]");
    let remote;
    let busy = false;

    async function update(change = false) {
      if (busy) return;
      busy = true;
      const active = document.activeElement;
      toggle.disabled = true;
      toggle.hidden = !remote?.local;
      refresh.hidden = true;
      warning.textContent = "";
      status.textContent = t("checking");
      try {
        remote = await request("remote", change ? {method: "PUT", body: {enabled: !remote.enabled, profile: remote.profile}} : {});
      } catch (error) {
        warning.textContent = labelError(error, "load_error");
        refresh.hidden = false;
      } finally {
        const key = !remote ? null : remote.enabled ? "remote_on" : !remote.local ? "remote_only_host"
          : !remote.pairing_enabled ? "remote_pair" : !remote.profile ? "remote_profile" : "remote_off";
        status.textContent = key ? t(key) : "";
        toggle.hidden = !remote?.local;
        toggle.disabled = !remote?.pairing_enabled || !remote.profile;
        toggle.textContent = t(remote?.enabled ? "remote_revoke" : "remote_allow");
        if (active === toggle && !toggle.disabled && !toggle.hidden) toggle.focus({preventScroll: true});
        busy = false;
      }
    }

    toggle.addEventListener("click", () => void update(true));
    refresh.addEventListener("click", () => void update());
    void update();
  }

  const commitsInFlight = new Map();
  const cardDetails = new Map();

  function loadCard(card) {
    const id = Number(card.id);
    if (!cardDetails.has(id)) {
      cardDetails.set(id, getJSON(`/api/cards/${id}`).catch(() => {
        cardDetails.delete(id);
        return null;
      }));
    }
    return cardDetails.get(id);
  }

  function packetGroups(result, pack) {
    return result.boosters ?? [{pack_id: result.pack_id ?? pack?.id,
      pack_name: result.pack_name || pack?.name, cost_dp: result.cost_dp, cards: result.cards}];
  }

  function mount(container, pack, {onCommitted, packs = []} = {}) {
    container.innerHTML = roomMarkup(pack);
    const part = name => container.querySelector(`[data-booster-part="${name}"]`);
    const control = name => container.querySelector(`[data-booster-action="${name}"]`);
    const dialog = part("dialog");
    const events = new AbortController();
    const listens = {signal: events.signal};
    const orderPanel = part("order-panel");
    orderPanel.open = operationStore("queue-expanded", null) === true;
    let catalog = new Map(packs.map(item => [item.id, item]));
    if (pack) catalog.set(pack.id, pack);
    let stockRequest;
    let stockError = "";
    let check;
    let quoteRefreshTimer;
    let orderRoutes;
    let orders = new Map();
    let ordersRequest;
    let orderTimer;
    let orderSelection = 0;
    let orderGeneration = 0;
    let orderMarkup = "";
    let reservedDp;
    const orderReceipts = new Map();
    let queued;
    let retryTimer;
    let retrying = false;
    let quote;
    let balance;
    let profile;
    let recentProfile;
    const receiptChecks = new Set();
    let quoteError = "";
    let errorText = "";
    let pending;
    let detachedLegacy;
    let saved;
    let simulation;
    let busy = false;
    let stage = "";
    let composer = false;
    let opener = "custom";
    let openerOrder;
    let selection = [];
    let custom = [];
    let approved;
    let approvedQueue = false;
    let sealMode;
    let sealSubmitted = false;
    let shown;
    let shownFailure = "";
    let shownFailureTitle = "";
    let shownSyncError = "";
    let shownGroups;
    let scopedResult;
    let resultPage = 0;
    let panelVersion = 0;
    let timer;
    let revealIndex = -1;
    let paused = false;
    let drag;
    let tear;
    const feedback = operationStore("feedback", null) || {sound: false, vibration: false};

    const selectedIds = () => selection.map(item => item.id);
    const currentQuote = () => quote?.signature === selectedIds().join(",") ? quote : null;
    const cartCost = () => selection.reduce((total, item) => total + Number(item.price), 0);
    const canCheckSaveQuote = () => !events.signal.aborted && document.visibilityState !== "hidden" && !check
      && !busy && !pending && ["awaiting_save", "result_uncertain"].includes((currentQuote() || balance)?.code);
    const cartBalance = () => {
      const latest = currentQuote();
      const before = latest?.dp ?? balance?.dp;
      const cost = latest?.total_dp ?? cartCost();
      const after = latest ? latest.dp_after : before == null || before < cost ? null : before - cost;
      return balances(before, cost, after, false, latest?.reserved_dp ?? balance?.reserved_dp);
    };

    function render() {
      const current = currentQuote();
      const code = current?.code || balance?.code;
      const packSpecific = !pack && !current && ["insufficient_dp", "pack_locked", "pack_unavailable"].includes(code);
      const reservation = activeQueue();
      const status = reservation ? t(reservation.result?.persistence === "unconfirmed" ? "unconfirmed_notice"
        : reservation.result ? "queued_notice" : "queued_waiting") : busy ? t("opening")
        : !pending && !balance && !quoteError ? t("checking")
          : packSpecific ? "" : Object.hasOwn(copy, code) ? t(code) : (current || balance)?.reason || "";
      const statusPart = part("status");
      if (statusPart.textContent !== status) statusPart.textContent = status;
      part("error").textContent = errorText || quoteError || (pending && !busy && !activeQueue() ? t("result_uncertain") : "");
      const price = pack ? Number(pack.price) : null;
      part("balance").hidden = !pack && balance?.dp == null;
      const after = balance?.dp != null && price != null && balance.dp >= price ? balance.dp - price : null;
      part("balance").innerHTML = balances(balance?.dp, price, after, false, reservedDp ?? balance?.reserved_dp);
      part("devices").hidden = code !== "remote_disabled";
      control("recover").hidden = !pending;
      control("recover").disabled = busy || Boolean(reservation && !reservation.result);
      control("recover").textContent = t(activeQueue()?.result ? "review_pending" : "recover");
      control("refresh").hidden = busy || Boolean(!pending && (balance?.can_commit || balance?.can_queue) && !quoteError && !errorText);
      for (const action of ["quick-one", "quick-ten", "custom"]) {
        const trigger = control(action);
        if (trigger) trigger.disabled = busy;
      }
      control("saved").hidden = !saved;
      control("legacy-preview").hidden = !detachedLegacy;
      control("legacy-preview").textContent = t(detachedLegacy?.failure ? "queue_result" : "review_pending");
      control("simulation").hidden = !simulation;
      part("history").hidden = !saved && !simulation && !detachedLegacy;
      control("restore-confirmation").hidden = !profile || !operationStore("skip", profile);
      renderOrders();
      if (stage === "cart") renderCartControls();
      if (stage === "seal" && !busy && pending) {
        const status = part("seal-status");
        status.textContent = errorText || t(activeQueue() ? "queued_waiting" : "result_uncertain");
        control("recover-seal").hidden = Boolean(activeQueue() && !queued.result);
      }
      scheduleSaveQuoteCheck();
    }

    function readRecords() {
      const owner = profile === undefined ? operationStore("pending-profile", null) : profile;
      pending = null;
      if (owner) {
        const current = operationStore("pending", owner);
        const legacy = !current && pack && operationStore("pending", owner, pack.id);
        if (current) {
          const {queue_order, ...body} = current;
          pending = {body, path: "cart", queueOrder: queue_order === true};
        } else if (legacy) pending = {body: legacy, path: String(pack.id)};
        if (queued?.record.body.profile === owner) pending = queued.record;
        if (pending && !pending.queueOrder && !activeQueue()) {
          const preview = operationStore("pending-preview", owner, pending.path);
          if (preview?.key === pending.body.idempotency_key && needsConfirmation(preview.result)) {
            try {
              validateOpening(preview.result, pending, requestedIds(pending));
              queued = {record: pending, result: preview.result, checkReceipt: true};
            } catch { /* An old or incomplete preview must be recovered from the server. */ }
          }
        }
      }
      saved = profile === undefined ? null : operationStore("saved", profile) || (pack && operationStore("saved", profile, pack.id));
      simulation = profile === undefined ? null : operationStore("simulation", profile)
        || (pack && operationStore("simulation", profile, pack.id));
      detachedLegacy = profile === undefined ? null : operationStore("legacy-preview", profile);
      if (detachedLegacy) {
        try {
          if (detachedLegacy.record.body.profile !== profile || detachedLegacy.record.queueOrder
            || (detachedLegacy.failure && !invalidatesReservation({code: detachedLegacy.failure}))) throw new Error();
          validateOpening(detachedLegacy.result, detachedLegacy.record, requestedIds(detachedLegacy.record));
        } catch { detachedLegacy = null; }
      }
    }

    function isPending({body, path}) {
      return pending?.path === path && pending.body.profile === body.profile
        && pending.body.idempotency_key === body.idempotency_key;
    }

    function activeQueue() {
      return queued && isPending(queued.record) ? queued : null;
    }

    function rememberRequest(record) {
      const {body, path} = record;
      pending = record;
      operationStore("pending", body.profile, path, record.queueOrder ? {...body, queue_order: true} : body);
      operationStore("pending-profile", null, "cart", body.profile);
    }

    function forgetRequest(record) {
      const {body, path} = record;
      if (operationStore("pending", body.profile, path)?.idempotency_key === body.idempotency_key) {
        operationStore("pending", body.profile, path, null);
        if (operationStore("pending-profile", null) === body.profile) operationStore("pending-profile", null, "cart", null);
      }
      if (operationStore("pending-preview", body.profile, path)?.key === body.idempotency_key) {
        operationStore("pending-preview", body.profile, path, null);
      }
      if (isPending(record)) pending = null;
      if (queued?.record.body.idempotency_key === body.idempotency_key) {
        queued = null;
        clearTimeout(retryTimer);
        retryTimer = null;
      }
    }

    function readReceipt({body, path, queueOrder}, signal) {
      const query = new URLSearchParams({profile: body.profile});
      const base = queueOrder ? "cart/queue" : `${path}/receipt`;
      return request(`${base}/${encodeURIComponent(body.idempotency_key)}?${query}`, {signal});
    }

    function notifyCommitted() {
      window.dispatchEvent(new Event("millennium:booster-committed"));
      onCommitted?.();
    }

    function detachAcceptedLegacy() {
      const known = activeQueue();
      if (!orderRoutes || !known?.result || known.record.queueOrder) return;
      detachedLegacy = {record: known.record, result: known.result};
      operationStore("legacy-preview", known.record.body.profile, "cart", detachedLegacy);
      forgetRequest(known.record);
    }

    function saveLatestReceipt(result) {
      const savedAt = Date.parse(saved?.created_at);
      if (!Number.isFinite(savedAt) || Date.parse(result.created_at) >= savedAt) storeCommitted(result);
    }

    async function refreshLegacyPreview(owner, signal) {
      const legacy = detachedLegacy;
      if (!legacy || legacy.failure) return;
      const {record} = legacy;
      const current = () => owner === profile && !signal.aborted
        && detachedLegacy?.record.body.idempotency_key === record.body.idempotency_key;
      try {
        const result = await readReceipt(record, signal);
        if (!current()) return;
        validateOpening(result, record, requestedIds(record));
        if (result.committed) {
          operationStore("legacy-preview", owner, "cart", null);
          detachedLegacy = null;
          saveLatestReceipt(result);
          if (shown?.receipt_id === result.receipt_id && !shown.committed) syncShownOwnership(result);
          notifyCommitted();
          void refresh({quiet: true});
        } else if (result.persistence !== legacy.result.persistence) {
          detachedLegacy = {record, result};
          operationStore("legacy-preview", owner, "cart", detachedLegacy);
          if (shown?.receipt_id === result.receipt_id) {
            shown = result;
            updateShownReceipt();
          }
        }
        render();
      } catch (error) {
        if (!current() || !invalidatesReservation(error)) return;
        detachedLegacy = {...legacy, failure: error.code};
        operationStore("legacy-preview", owner, "cart", detachedLegacy);
        showLegacyFailure();
        render();
      }
    }

    function showLegacyFailure() {
      const legacy = detachedLegacy;
      if (!legacy?.failure || shown?.receipt_id !== legacy.result.receipt_id) return;
      shownFailureTitle = legacy.failure === "receipt_stale" ? "stale_opening" : "queued_unwritten";
      shownFailure = t(legacy.failure);
      updateShownReceipt();
    }

    function dismissedOrders() {
      const stored = operationStore("dismissed-orders", profile);
      return new Set(Array.isArray(stored) ? stored : []);
    }

    function visibleOrders(dismissed = dismissedOrders()) {
      return [...orders.values()].filter(order => isOpenOrder(order) || !dismissed.has(order.receipt_id));
    }

    function clearFinishedOrders() {
      if (!profile) return;
      const dismissed = dismissedOrders();
      const finished = visibleOrders(dismissed).filter(order => !isOpenOrder(order));
      if (!finished.length) return;
      for (const order of finished) dismissed.add(order.receipt_id);
      operationStore("dismissed-orders", profile, "cart", [...dismissed].slice(-100));
      renderOrders();
      (orderPanel.hidden ? control("custom") : part("order-summary")).focus({preventScroll: true});
    }

    function renderOrders() {
      const list = part("orders");
      const visible = visibleOrders();
      const active = visible.filter(isOpenOrder).length;
      const finished = visible.length - active;
      orderPanel.hidden = !visible.length;
      control("clear-finished").hidden = !finished;
      const summary = [];
      if (active) summary.push(`${format(active)} ${t("queue_active_count")}`);
      if (finished) summary.push(`${format(finished)} ${t(finished === 1 ? "queue_finished_one" : "queue_finished_count")}`);
      part("order-count").textContent = summary.join(" · ");
      const markup = orderPanel.open ? visible.map(order => {
        const label = t(`queue_${order.queue_state}`);
        const position = isOpenOrder(order) && order.position > 0 ? `${t("queue_position")} ${format(order.position)} · ` : "";
        const amounts = new Map();
        for (const id of order.packs) amounts.set(id, (amounts.get(id) || 0) + 1);
        const names = [...amounts].map(([id, amount]) => {
          const name = catalog.get(id)?.name || `${t("stack_position")} ${format(id)}`;
          return amount === 1 ? name : `${name} ×${format(amount)}`;
        }).join(" · ");
        const canReview = order.queue_state !== "cancelled" || orderReceipts.has(order.receipt_id);
        return `<li class="booster-order"><div><strong>${escape(names)}</strong><p>${escape(position)}${escape(label)} · ${dp(order.cost_dp)}</p></div>
          ${canReview ? button("review-order", "queue_result", "small", `data-booster-key="${escape(order.idempotency_key)}"`) : ""}</li>`;
      }).join("") : "";
      if (orderMarkup === markup) return;
      const focus = list.contains(document.activeElement) ? document.activeElement.dataset.boosterKey : null;
      list.innerHTML = orderMarkup = markup;
      if (focus) [...list.querySelectorAll("button")].find(button => button.dataset.boosterKey === focus)?.focus({preventScroll: true});
    }

    function validOrder(order) {
      return typeof order?.idempotency_key === "string" && Boolean(order.idempotency_key)
        && typeof order.receipt_id === "string" && Boolean(order.receipt_id) && orderStates.includes(order.queue_state)
        && Number.isSafeInteger(order.cost_dp) && Array.isArray(order.packs)
        && order.packs.length > 0 && order.packs.every(Number.isSafeInteger);
    }

    function orderRecord(order, owner = profile) {
      return {path: "cart", queueOrder: true, body: {profile: owner, idempotency_key: order.idempotency_key,
        total_dp: order.cost_dp, packs: order.packs}};
    }

    function markShownOrderCancelled(order) {
      if (shown?.receipt_id !== order.receipt_id || shown.profile !== profile) return;
      shown = {...shown, queue_state: "cancelled"};
      shownFailureTitle = "queued_unwritten";
      shownFailure = t("queue_cancel_notice");
      updateShownReceipt();
    }

    function rememberOrder(result, record) {
      if (record) forgetRequest(record);
      if (profile !== result.profile || events.signal.aborted) return;
      const key = result.idempotency_key;
      const previous = orders.get(key);
      orderGeneration++;
      orders.set(key, {...previous, idempotency_key: key, receipt_id: result.receipt_id, queue_state: result.queue_state,
        cost_dp: result.cost_dp, packs: packetGroups(result, pack).map(group => group.pack_id)});
      orderReceipts.set(result.receipt_id, result);
      if (result.committed) saveLatestReceipt(result);
      else if (isUnverified(result) && saved?.receipt_id === result.receipt_id) {
        saved = result;
        operationStore("saved", result.profile, "cart", result);
      }
      if (shown?.receipt_id === result.receipt_id) {
        if (result.committed !== shown.committed) syncShownOwnership(result);
        else {
          shown = result;
          updateShownReceipt();
        }
      }
    }

    function scheduleOrderCheck() {
      if (orderTimer != null || !orderRoutes || !profile || events.signal.aborted || document.visibilityState === "hidden") return;
      orderTimer = setTimeout(() => {
        orderTimer = null;
        void refreshOrders();
      }, SYNC_RETRY_MS);
    }

    async function refreshOrders() {
      if (!orderRoutes || !profile || ordersRequest || events.signal.aborted || document.visibilityState === "hidden") return;
      clearTimeout(orderTimer);
      orderTimer = null;
      const owner = profile;
      const generation = orderGeneration;
      const signal = events.signal;
      ordersRequest = true;
      try {
        const data = await request("cart/queue", {signal});
        if (signal.aborted || owner !== profile || data.profile !== owner || generation !== orderGeneration || !Array.isArray(data.orders)) return;
        const previous = orders;
        const oldReserved = reservedDp;
        reservedDp = Number.isSafeInteger(data.reserved_dp) ? data.reserved_dp : undefined;
        orders = new Map(data.orders.filter(validOrder).map(order => [order.idempotency_key, order]));
        let released = false;
        let confirmed = false;
        for (const order of orders.values()) {
          const prior = previous.get(order.idempotency_key);
          if (prior && isOpenOrder(prior) && !isOpenOrder(order)) {
            released = true;
            if (order.queue_state === "confirmed") confirmed = true;
          }
        }
        const lastSaved = orders.get(saved?.idempotency_key);
        if (isUnverified(lastSaved) && saved?.profile === owner && saved.receipt_id === lastSaved.receipt_id
            && !isUnverified(saved)) {
          rememberOrder({...saved, queue_state: "unverified", committed: false, persistence: "unconfirmed"});
        }
        render();
        if (confirmed) notifyCommitted();
        if (released || (oldReserved !== undefined && oldReserved !== reservedDp)) void refresh({quiet: true});
        const viewed = orders.get(shown?.idempotency_key);
        if (shown?.profile === owner && viewed?.receipt_id === shown.receipt_id && viewed.queue_state !== shown.queue_state) {
          if (viewed.queue_state === "cancelled") markShownOrderCancelled(viewed);
          else {
            const record = orderRecord(viewed, owner);
            const result = await readReceipt(record, signal);
            if (owner === profile && !signal.aborted) {
              validateOpening(result, record, viewed.packs);
              rememberOrder(result);
              render();
            }
          }
        }
      } catch (error) {
        if (!signal.aborted && owner === profile && [401, 403].includes(error.status)) {
          orders.clear();
          orderReceipts.clear();
          reservedDp = undefined;
          render();
        }
      } finally {
        if (!signal.aborted && owner === profile) await refreshLegacyPreview(owner, signal);
        ordersRequest = null;
        scheduleOrderCheck();
      }
    }

    async function reviewOrder(key, trigger) {
      const order = orders.get(key);
      if (!order) return;
      const owner = profile;
      const selection = ++orderSelection;
      trigger.disabled = true;
      try {
        const record = orderRecord(order, owner);
        const result = order.queue_state === "cancelled" && orderReceipts.has(order.receipt_id)
          ? {...orderReceipts.get(order.receipt_id), queue_state: "cancelled"}
          : await readReceipt(record, events.signal);
        if (events.signal.aborted || owner !== profile || selection !== orderSelection || dialog.open) return;
        validateOpening(result, record, order.packs);
        rememberOrder(result);
        opener = "review-order";
        openerOrder = key;
        present(result, false);
        render();
      } catch (error) {
        if (!events.signal.aborted && owner === profile && selection === orderSelection) {
          errorText = labelError(error, "request_error");
          render();
        }
      } finally {
        trigger.disabled = false;
      }
    }

    async function loadRecent() {
      if (!profile || busy || events.signal.aborted) return;
      if (activeQueue()) {
        scheduleRetry();
        return;
      }
      const owner = profile;
      const toRecover = pending;
      const key = toRecover ? JSON.stringify([owner, toRecover.path, toRecover.body.idempotency_key]) : owner;
      if (receiptChecks.has(key) || (!toRecover && recentProfile === owner)) return;
      receiptChecks.add(key);
      if (!toRecover) recentProfile = owner;
      const isCurrent = () => !events.signal.aborted && !busy && profile === owner
        && (toRecover ? isPending(toRecover) : !pending);
      try {
        const inFlight = toRecover && commitsInFlight.get(toRecover.body.idempotency_key);
        const result = toRecover ? await (inFlight?.catch(() => readReceipt(toRecover, events.signal))
          ?? readReceipt(toRecover, events.signal))
          : await request("cart/latest", {signal: events.signal});
        if (!isCurrent() || result.profile !== owner) return;
        if (result.queue_order === true) {
          if (!toRecover) return;
          validateOpening(result, toRecover, requestedIds(toRecover));
          rememberOrder(result, toRecover);
          if (isCurrentSeal(toRecover)) present(result, true);
          if (result.committed) notifyCommitted();
          void refreshOrders();
        } else if (needsConfirmation(result)) {
          const record = toRecover || {body: result.reservation, path: "cart"};
          if (!validReservation(record.body, owner)) return;
          validateOpening(result, record, requestedIds(record));
          if (!toRecover) rememberRequest(record);
          holdOpening(record, result);
          detachAcceptedLegacy();
          if (isCurrentSeal(record)) present(result, true);
        } else if (result.committed) {
          if (toRecover) validateOpening(result, toRecover, requestedIds(toRecover));
          storeCommitted(result, toRecover);
          if (toRecover && (!dialog.open || isCurrentSeal(toRecover))) {
            opener = "saved";
            present(result, true);
          }
          if (toRecover || result.persistence === "session") notifyCommitted();
        }
        render();
      } catch (error) {
        const missing = error.status === 404 && error.code === "receipt_missing";
        if (toRecover && isCurrent() && !commitsInFlight.has(toRecover.body.idempotency_key)
          && (missing || releasesPending(error))) {
          forgetRequest(toRecover);
          recentProfile = undefined;
          errorText = labelError(error, "request_error");
          render();
          void loadRecent();
        }
      } finally {
        receiptChecks.delete(key);
      }
    }

    function clearSaveQuoteCheck() {
      clearTimeout(quoteRefreshTimer);
      quoteRefreshTimer = null;
    }

    function scheduleSaveQuoteCheck() {
      if (quoteRefreshTimer != null || !canCheckSaveQuote()) return;
      quoteRefreshTimer = setTimeout(() => {
        quoteRefreshTimer = null;
        if (canCheckSaveQuote()) void refresh({quiet: true});
      }, SYNC_RETRY_MS);
    }

    async function refresh({quiet = false} = {}) {
      const ids = selectedIds();
      const seed = pack || catalog.values().next().value;
      if (!ids.length && !seed) return;
      clearSaveQuoteCheck();
      check?.abort();
      const controller = check = new AbortController();
      if (!quiet) {
        quote = null;
        quoteError = "";
        render();
      }
      try {
        const body = {packs: ids.length ? ids : [seed.id]};
        let withOrders = orderRoutes !== false;
        let latest;
        if (withOrders) {
          try {
            latest = await post("cart/queue/quote", body, controller.signal);
          } catch (error) {
            if (error.status !== 404 || error.code) throw error;
            withOrders = false;
          }
        }
        if (!withOrders) latest = await post("cart/quote", body, controller.signal);
        if (controller.signal.aborted || events.signal.aborted) return;
        const changed = profile !== undefined && profile !== latest.profile;
        if (changed) {
          orderGeneration++;
          orderSelection++;
          orders.clear();
          orderReceipts.clear();
          reservedDp = undefined;
        }
        orderRoutes = withOrders;
        profile = latest.profile;
        balance = latest;
        quoteError = "";
        if (ids.length) quote = {...latest, signature: ids.join(",")};
        readRecords();
        detachAcceptedLegacy();
        if (changed && (stage === "confirm" || stage === "seal" && !sealSubmitted) && !busy) {
          errorText = t("profile_changed");
          dialog.close();
        }
      } catch (error) {
        if (controller.signal.aborted || events.signal.aborted) return;
        quoteError = labelError(error, "load_error");
        readRecords();
      } finally {
        if (check === controller) check = null;
      }
      render();
      void loadRecent();
      void refreshOrders();
    }

    function stockMarkup() {
      if (!catalog.size) return `<p class="booster-muted">${stockError || t("checking")}</p>`;
      return `<ul class="booster-stock-grid">${[...catalog.values()].map(item => {
        const label = item.unlock === "locked" ? "locked" : item.unlock === "unlocked" ? "" : "unknown";
        const id = Number(item.id);
        const dragLabel = escape(`${t("add")} · ${item.name}`);
        return `<li class="booster-stock-item" data-booster-stock-id="${id}">
          <button type="button" class="booster-stock-handle" tabindex="-1" data-booster-drag="stock" data-booster-value="${id}"
            data-booster-action="add" aria-label="${dragLabel}">${wrapper(item)}</button>
          <div class="booster-stock-copy"><strong>${escape(item.name)}</strong><span>${dp(item.price)}</span>
            ${label ? `<span class="pack-studio-unlock ${label}">${t(label)}</span>` : ""}
            <label class="booster-stock-quantity"><span>${t("quantity")}</span>
              <input type="number" inputmode="numeric" min="1" step="1" value="1" required
                data-booster-quantity aria-label="${escape(`${t("quantity")} · ${item.name}`)}"></label>
            ${button("add", "add", "booster-add", `data-booster-value="${id}" aria-label="${dragLabel}"`)}
          </div></li>`;
      }).join("")}</ul>${stockError ? `<p class="booster-muted">${stockError}</p>` : ""}`;
    }

    async function loadStock() {
      if (packs.length || stockRequest) return;
      const controller = stockRequest = new AbortController();
      try {
        const data = await getJSON("/api/pack-studio", {signal: controller.signal});
        if (events.signal.aborted) return;
        packs = data.items;
        catalog = new Map(packs.map(item => [item.id, item]));
        if (pack && !catalog.has(pack.id)) catalog.set(pack.id, pack);
        stockError = catalog.size ? "" : t("pack_unavailable");
      } catch (error) {
        if (events.signal.aborted) return;
        stockError = escape(labelError(error, "load_error"));
      } finally {
        stockRequest = null;
      }
      if (stage === "cart") {
        cancelDrag();
        part("stock").innerHTML = stockMarkup();
        renderCartControls();
      }
      if (!balance && catalog.size && !selection.length) void refresh();
    }

    function dialogHeader(title, subtitle = "") {
      return `<header class="booster-dialog-heading"><div><h2 id="booster-dialog-title" tabindex="-1">${title}</h2>
        ${subtitle ? `<p>${subtitle}</p>` : ""}</div>${closeButton()}</header>`;
    }

    function clearScreen() {
      clearTimeout(timer);
      cancelDrag();
      cancelTear();
      panelVersion++;
    }

    function screen(name, content, focus = "#booster-dialog-title") {
      clearScreen();
      stage = name;
      dialog.dataset.boosterStage = name;
      dialog.innerHTML = `<div class="booster-dialog-inner">${content}</div>`;
      if (!dialog.open) dialog.showModal();
      dialog.scrollTop = 0;
      dialog.querySelector(focus)?.focus({preventScroll: true});
    }

    function showCart() {
      orderSelection++;
      if (busy) return;
      screen("cart", `${dialogHeader(t(composer ? "custom" : "room"), composer ? "" : escape(selection[0]?.name))}
        <div class="booster-cart-quote" data-booster-part="cart-balance" aria-live="polite"></div>
        ${composer ? `<div class="booster-builder">
          <section class="booster-cart" data-booster-drop aria-labelledby="booster-cart-title">
            <div class="booster-cart-title"><h3 id="booster-cart-title">${t("cart")}</h3><span data-booster-part="cart-count"></span></div>
            <div data-booster-part="cart-items"></div>
          </section>
          <section class="booster-stock" aria-labelledby="booster-stock-title">
            <h3 id="booster-stock-title">${t("stock")}</h3><div class="booster-stock-inner" data-booster-part="stock">${stockMarkup()}</div>
          </section>
        </div><div class="booster-drag-preview" data-booster-part="drag-preview" aria-hidden="true" hidden></div>` : ""}
        <div class="booster-cart-toolbar">
          <p class="booster-cart-status" data-booster-part="cart-status" role="status"></p>
          <div class="booster-dialog-actions">${button("simulate", "simulate")}${button("prepare", "commit", "primary")}</div>
        </div>`);
      renderCartItems();
      renderCartControls();
      void refresh();
      if (composer) void loadStock();
    }

    function renderCartItems(action, position) {
      if (stage !== "cart" || !composer) return;
      const items = part("cart-items");
      const scrollTop = items.scrollTop;
      if (!selection.length) items.innerHTML = `<p class="booster-empty">${t("empty")}</p>`;
      else items.innerHTML = `<p class="booster-muted">${t("sort_hint")}</p>
        <ol class="booster-stack-list">${selection.map((item, index) => {
          const positionAttr = `data-booster-value="${index}"`;
          function moveButton(action, symbol, disabled) {
            const description = escape(`${t(action)} · ${item.name}`);
            return `<button type="button" class="button" aria-label="${description}" title="${description}"
              data-booster-action="${action}" ${positionAttr}${disabled ? " disabled" : ""}>${symbol}</button>`;
          }
          return `<li data-booster-position="${index}">
            <span class="booster-stack-label" data-booster-drag="stack" ${positionAttr}>
              ${wrapper(item, true)}<span><strong>${escape(item.name)}</strong><small>${dp(item.price)}</small>
                <span class="pack-studio-unlock locked" data-booster-lock hidden>${t("locked")}</span></span>
            </span>
            <div class="booster-stack-controls">
              ${moveButton("up", "↑", index === 0)}${moveButton("down", "↓", index === selection.length - 1)}${moveButton("remove", "×", false)}
            </div></li>`;
        }).join("")}</ol>`;
      items.scrollTop = scrollTop;
      part("cart-count").textContent = `${format(selection.length)} ${selection.length === 1 ? "booster" : "boosters"}`;
      if (action) {
        const button = items.querySelector(`[data-booster-action="${action}"][data-booster-value="${position}"]:enabled`);
        (button || items.querySelector(`[data-booster-action="remove"][data-booster-value="${position}"]`)
          || dialog.querySelector('[data-booster-action="add"]:enabled'))?.focus({preventScroll: true});
      }
    }

    function renderCartControls() {
      const latest = currentQuote();
      part("cart-balance").innerHTML = cartBalance();
      part("cart-status").textContent = pending ? t(activeQueue() ? "queued_waiting" : "result_uncertain") : quoteError || (
        selection.length && !latest ? t("checking")
          : latest?.code ? labelError({code: latest.code, message: latest.reason, status: 400}, "load_error") : "");
      control("prepare").disabled = !(latest?.can_commit || latest?.can_queue) || Boolean(pending) || busy;
      control("simulate").disabled = !selection.length || busy;
      const available = latest?.dp ?? balance?.dp;
      const cost = latest?.total_dp ?? cartCost();
      for (const stock of dialog.querySelectorAll("[data-booster-stock-id]")) {
        const item = catalog.get(Number(stock.dataset.boosterStockId));
        const limit = additionalPacks(available, cost, Number(item?.price));
        for (const add of stock.querySelectorAll('[data-booster-action="add"]')) add.disabled = limit === 0;
        const quantity = stock.querySelector("[data-booster-quantity]");
        quantity.disabled = limit == null || limit === 0;
        quantity.max = Math.max(1, limit ?? 1);
        if (quantity.disabled) quantity.value = "1";
      }
      for (const [index, badge] of [...dialog.querySelectorAll("[data-booster-lock]")].entries()) {
        const current = latest?.packs?.[index]?.unlocked;
        badge.hidden = current == null ? selection[index].unlock !== "locked" : current;
      }
    }

    function updateCart(action, value, position, amount = 1) {
      if (stage !== "cart" || !composer || busy) return;
      let focus;
      if (action === "add") {
        const item = catalog.get(value);
        const latest = currentQuote();
        const limit = additionalPacks(latest?.dp ?? balance?.dp, latest?.total_dp ?? cartCost(), Number(item?.price));
        if (!item || !Number.isSafeInteger(amount) || amount < 1 || amount > (limit ?? 1)) return;
        // Insert the selected copies as one run, keeping the order of every other booster.
        position ??= selection.length;
        custom = selection = selection.slice(0, position).concat(Array(amount).fill(item), selection.slice(position));
      } else {
        if (!selection[value]) return;
        const target = action === "up" ? value - 1 : action === "down" ? value + 1 : position;
        if (action !== "remove" && (target < 0 || target >= selection.length || target === value)) return;
        const [item] = selection.splice(value, 1);
        if (action !== "remove") selection.splice(target, 0, item);
        focus = action === "move" ? null : action;
        position = action === "remove" ? Math.min(value, selection.length - 1) : target;
      }
      errorText = "";
      renderCartItems(focus, position);
      void refresh();
    }

    function startDrag(event, source) {
      if (!event.isPrimary || event.button !== 0 || source.disabled || busy) return;
      drag = {pointer: event.pointerId, source, kind: source.dataset.boosterDrag,
        value: Number(source.dataset.boosterValue), x: event.clientX, y: event.clientY};
    }

    function trackDrag(event) {
      if (event.pointerId !== drag?.pointer) return;
      const cart = dialog.querySelector("[data-booster-drop]");
      if (!drag.preview) {
        if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 8) return;
        drag.source.setPointerCapture(drag.pointer);
        drag.preview = part("drag-preview");
        drag.preview.textContent = (drag.kind === "stock" ? catalog.get(drag.value) : selection[drag.value]).name;
        drag.preview.hidden = false;
        cart.classList.add("booster-drop-ready");
      }
      event.preventDefault();
      drag.preview.style.left = `${event.clientX}px`;
      drag.preview.style.top = `${event.clientY}px`;
      const target = document.elementFromPoint(event.clientX, event.clientY);
      drag.target = cart.contains(target);
      const row = drag.target ? target.closest("[data-booster-position]") : null;
      const rect = row?.getBoundingClientRect();
      const below = rect && event.clientY > (rect.top + rect.bottom) / 2;
      drag.position = row ? Number(row.dataset.boosterPosition) + Number(below) : selection.length;
      cart.classList.toggle("booster-drop-hover", drag.target);
      cart.querySelector(".booster-drop-before, .booster-drop-after")?.classList.remove("booster-drop-before", "booster-drop-after");
      row?.classList.add(below ? "booster-drop-after" : "booster-drop-before");
    }

    function cancelDrag() {
      if (!drag) return;
      const current = drag;
      drag = null;
      if (!current.preview) return;
      current.preview.hidden = true;
      dialog.querySelector("[data-booster-drop]")?.classList.remove("booster-drop-ready", "booster-drop-hover");
      dialog.querySelector(".booster-drop-before, .booster-drop-after")?.classList.remove("booster-drop-before", "booster-drop-after");
      if (current.source.hasPointerCapture(current.pointer)) current.source.releasePointerCapture(current.pointer);
    }

    function finishDrag(event) {
      if (event.pointerId !== drag?.pointer) return;
      const current = drag;
      cancelDrag();
      if (!current.preview) return;
      event.preventDefault();
      dialog.addEventListener("click", blockDragClick, {capture: true, once: true});
      setTimeout(() => dialog.removeEventListener("click", blockDragClick, true), 0);
      if (!current.target) return;
      if (current.kind === "stock") updateCart("add", current.value, current.position);
      else updateCart("move", current.value, current.position - Number(current.value < current.position));
    }

    function blockDragClick(event) {
      if (event.detail > 0) event.stopImmediatePropagation();
    }

    function prepare() {
      const latest = currentQuote();
      if (!(latest?.can_commit || latest?.can_queue) || pending || busy) return;
      approved = {packs: selectedIds(), profile: latest.profile, version: latest.version,
        total_dp: latest.total_dp, idempotency_key: operationKey(), reveal_waiting: true};
      approvedQueue = orderRoutes === true;
      if (operationStore("skip", approved.profile)) {
        showSeal("commit");
        return;
      }
      screen("confirm", `${dialogHeader(t("confirm"))}<p>${t("confirm_note")}</p>${cartBalance()}
        <label class="booster-check"><input type="checkbox" data-booster-part="skip-confirmation"> ${t("skip_confirmation")}</label>
        <div class="booster-dialog-actions">${button("back-cart", "cancel")}${button("seal-commit", "continue", "primary")}</div>`);
    }

    function receiptTitle(result) {
      if (shownFailureTitle) return t(shownFailureTitle);
      if (result.queue_state === "cancelled") return t("queued_unwritten");
      if (isUnverified(result)) return t("queue_unverified");
      if (needsConfirmation(result)) return t("opening_queued");
      if (!result.committed) return t("simulation");
      return t({session: "session_opening", observed: "observed_opening"}[result.persistence] || "saved");
    }

    function receiptNotice(result) {
      if (result.queue_state === "cancelled") return shownFailure || t("queue_cancel_notice");
      if (isUnverified(result)) return t("queue_unverified_notice");
      const label = {queued: "queued_notice", unconfirmed: "unconfirmed_notice", session: "session_save_pending",
        observed: "observed_save_pending"}[result.persistence];
      const orderStatus = result.queue_order && needsConfirmation(result) ? t(`queue_${result.queue_state}`) : "";
      return shownFailure || [orderStatus, label ? t(label) : "", shownSyncError].filter(Boolean).join(" · ");
    }

    function persistenceNotice(result) {
      const notice = receiptNotice(result);
      return `<p class="booster-session-notice" data-booster-part="receipt-notice" role="status"${notice ? "" : " hidden"}>
        ${escape(notice)}</p>`;
    }

    function showSeal(mode) {
      const first = selection[0];
      if (!first) return;
      sealMode = mode;
      sealSubmitted = false;
      const simulated = mode === "simulate";
      const stack = selection.slice(1, SEAL_VISUAL_PACKS).map((item, index) => `<div class="booster-seal-pack booster-seal-rear"
        style="--depth:${index + 1}"><div class="booster-seal-main">${wrapper(item)}</div>
        <div class="booster-seal-flap">${wrapper(item)}</div></div>`).join("");
      screen("seal", `${dialogHeader(t("seal_title"), simulated ? t("simulate_note") : "")}
        <div class="booster-vault">
          <div class="booster-seal-stack" data-booster-part="seal-stack">${stack}
            <div class="booster-seal-pack booster-seal-front">
              <div class="booster-seal-main">${wrapper(first)}</div><div class="booster-seal-flap">${wrapper(first)}</div>
              <div class="booster-seal-tear" aria-hidden="true"></div>
              <div class="booster-seal-handle" data-booster-part="seal-handle" data-booster-mode="${mode}" aria-hidden="true"></div>
            </div>
          </div>
          <div class="booster-seal-caption"><p>${t("drag_seal")}</p>
            <p class="booster-muted">${escape(first.name)}${selection.length > 1 ? ` · ${format(selection.length)} boosters` : ""}</p></div>
        </div>
        <div class="booster-seal-controls">${cartBalance()}
          <div class="booster-dialog-actions">
            ${button("back-cart", "cancel")}${button("tear", "keyboard_seal", "primary", `data-booster-mode="${mode}"`)}
            ${button("recover-seal", "recover", "", "hidden")}
            <p data-booster-part="seal-status" role="status"></p>
          </div>${feedbackMarkup()}
        </div>`, '[data-booster-action="tear"]');
    }

    function feedbackMarkup() {
      return `<div class="booster-feedback">${["sound", "vibration"].filter(key => key !== "vibration" || "vibrate" in navigator)
        .map(key => `<label class="booster-check"><input type="checkbox" data-booster-feedback="${key}"${feedback[key] ? " checked" : ""}> ${t(key)}</label>`).join("")}</div>`;
    }

    function cue(kind) {
      if (feedback.sound) soundCue(kind);
      if (feedback.vibration && !reducedMotion.matches) navigator.vibrate?.(kind === "tear" ? 35 : kind === "rare" ? 22 : 8);
    }

    function startTear(event, handle) {
      if (!event.isPrimary || event.button !== 0 || busy || tear || stage !== "seal") return;
      const rect = handle.getBoundingClientRect();
      if (event.clientX > rect.left + rect.width * .43) return;
      event.preventDefault();
      tear = {handle, mode: handle.dataset.boosterMode, pointer: event.pointerId,
        origin: event.clientX, width: rect.width, progress: 0};
      handle.setPointerCapture(event.pointerId);
    }

    function trackTear(event) {
      if (event.pointerId !== tear?.pointer) return;
      const current = tear;
      current.progress = Math.max(0, Math.min(1, (event.clientX - current.origin) / (current.width * .57)));
      const stack = part("seal-stack");
      stack.style.setProperty("--tear-progress", `${current.progress * 100}%`);
      stack.style.setProperty("--tear-lift", `${current.progress * -12}%`);
      stack.style.setProperty("--tear-angle", `${current.progress * 11}deg`);
    }

    function cancelTear() {
      if (!tear) return;
      const current = tear;
      tear = null;
      if (current.handle.hasPointerCapture(current.pointer)) current.handle.releasePointerCapture(current.pointer);
      const stack = part("seal-stack");
      for (const property of ["--tear-progress", "--tear-lift", "--tear-angle"]) stack?.style.removeProperty(property);
    }

    function beginOpening(mode) {
      if (busy || stage !== "seal") return;
      if (mode === "commit") {
        readRecords();
        if (pending) {
          render();
          control("recover-seal").focus({preventScroll: true});
          return;
        }
      }
      if (feedback.sound) unlockSound();
      cue("tear");
      sealSubmitted = true;
      const stack = part("seal-stack");
      stack.style.setProperty("--pack-open-duration", `${PACK_OPEN_MS}ms`);
      stack.style.setProperty("--pack-open-stagger", `${PACK_STAGGER_MS}ms`);
      stack.classList.add("booster-torn");
      for (const button of dialog.querySelectorAll(".button")) button.disabled = true;
      part("seal-status").textContent = t("opening");
      void perform(mode, mode === "commit" ? {body: approved, path: "cart", queueOrder: approvedQueue} : null, false);
    }

    function submit(record, recovering) {
      const {body, path, queueOrder} = record;
      const key = body.idempotency_key;
      if (!commitsInFlight.has(key)) {
        const operation = (async () => {
          if (recovering) {
            try {
              return await readReceipt(record);
            } catch (error) {
              if (!["receipt_missing", "opening_pending"].includes(error.code)) throw error;
            }
          }
          try {
            return await post(queueOrder ? "cart/queue" : `${path}/commit`, body);
          } catch (error) {
            if (error.status && error.status < 500 && !["save_conflict", "save_uncertain", "opening_pending"].includes(error.code)) throw error;
            // The response can be lost after applying a purchase. Only read its receipt here.
            return readReceipt(record).catch(receiptError => {
              if (invalidatesReservation(receiptError)) throw receiptError;
              throw error;
            });
          }
        })();
        commitsInFlight.set(key, operation.finally(() => commitsInFlight.delete(key)));
      }
      return commitsInFlight.get(key);
    }

    const requestedIds = ({body, path}) => body.packs || [Number(path)];

    function validReservation(body, owner) {
      return body?.profile === owner && body.reveal_waiting === true && Array.isArray(body.packs)
        && body.packs.length > 0 && body.packs.every(Number.isSafeInteger)
        && Number.isSafeInteger(body.total_dp) && typeof body.version === "string"
        && typeof body.idempotency_key === "string" && Boolean(body.idempotency_key);
    }

    function validateOpening(result, record, ids) {
      const groups = packetGroups(result, pack);
      const validState = isUnverified(result)
        ? record?.queueOrder && result.committed === false && result.persistence === "unconfirmed"
        : result.committed === true || needsConfirmation(result);
      const validReceipt = record ? result.profile === record.body.profile
        && typeof result.receipt_id === "string" && Boolean(result.receipt_id)
        && (record.path !== "cart" || result.cost_dp === record.body.total_dp)
        && (record.queueOrder ? result.queue_order === true && result.idempotency_key === record.body.idempotency_key
          && orderStates.includes(result.queue_state) : result.queue_order !== true)
        && validState
        : result.committed === false && !result.queue_order && !needsConfirmation(result);
      const previous = activeQueue()?.result;
      if (!validReceipt || (record && !record.queueOrder && previous && result.receipt_id !== previous.receipt_id) || groups.length !== ids.length
        || groups.some((group, index) => group.pack_id !== ids[index] || !Array.isArray(group.cards) || group.cards.length !== 8)) throw new Error();
    }

    function isCurrentSeal(record) {
      return dialog.open && stage === "seal" && sealMode === "commit" && approved?.idempotency_key === record.body.idempotency_key;
    }

    function storeCommitted(result, record) {
      operationStore("saved", result.profile, "cart", result);
      if (record) forgetRequest(record);
      if (profile === undefined || profile === result.profile) saved = result;
      errorText = "";
    }

    function holdOpening(record, result) {
      const previous = activeQueue()?.result;
      queued = {record, result: previous?.persistence === "unconfirmed" ? previous : result || previous};
      errorText = "";
      if (queued.result) {
        operationStore("pending-preview", record.body.profile, record.path,
          {key: record.body.idempotency_key, result: queued.result});
      }
      if (queued.result && shown?.receipt_id === queued.result.receipt_id) {
        shown = queued.result;
        shownSyncError = "";
        updateShownReceipt();
      }
      scheduleRetry();
    }

    function scheduleRetry() {
      if (retryTimer != null || retrying || !activeQueue() || events.signal.aborted) return;
      retryTimer = setTimeout(() => {
        retryTimer = null;
        void retryOpening();
      }, SYNC_RETRY_MS);
    }

    function handleOpeningFailure(record, error, recovering) {
      if (error.code === "waiting_menu" && !record.queueOrder) {
        holdOpening(record);
        return;
      }
      const reservation = activeQueue()?.result;
      const uncertain = reservation ? !invalidatesReservation(error)
        : !error.status || error.status >= 500 || error.status === 401 || error.status === 403
        || ["opening_pending", "save_uncertain", "save_conflict"].includes(error.code)
        || (recovering && ["profile_changed", "access_denied"].includes(error.code));
      errorText = uncertain && !Object.hasOwn(copy, error.code) ? t("result_uncertain") : labelError(error, "request_error");
      if (!uncertain) {
        forgetRequest(record);
        recentProfile = undefined;
      }
      if (reservation && uncertain) queued.checkReceipt = true;
      if (reservation && shown?.receipt_id === reservation.receipt_id) {
        if (uncertain) shownSyncError = errorText;
        else {
          shownFailure = errorText;
          shownFailureTitle = error.code === "receipt_stale" ? "stale_opening" : "queued_unwritten";
        }
        updateShownReceipt();
      }
    }

    async function retryOpening() {
      if (busy || !activeQueue() || events.signal.aborted) return;
      const {record, result: reservation, checkReceipt} = queued;
      retrying = true;
      try {
        const result = checkReceipt || reservation?.persistence === "unconfirmed"
          ? await readReceipt(record, events.signal) : await submit(record, false);
        if (!isPending(record) || events.signal.aborted) return;
        validateOpening(result, record, requestedIds(record));
        if (needsConfirmation(result)) {
          holdOpening(record, result);
          if (isCurrentSeal(record)) present(result, true);
        } else {
          const previous = activeQueue()?.result;
          storeCommitted(result, record);
          if (previous && shown?.receipt_id === result.receipt_id) syncShownOwnership(result);
          else if (isCurrentSeal(record)) present(result, true);
          notifyCommitted();
          void refresh();
        }
      } catch (error) {
        if (isPending(record) && !events.signal.aborted) {
          handleOpeningFailure(record, error, true);
          if (!pending) void refresh();
        }
      } finally {
        retrying = false;
        if (!events.signal.aborted) {
          render();
          scheduleRetry();
        }
      }
    }

    async function perform(mode, record, recovering) {
      if (busy) return;
      const sync = mode === "commit";
      busy = true;
      errorText = "";
      if (sync) rememberRequest(record);
      render();
      const ids = sync ? requestedIds(record) : selectedIds();
      const cascade = recovering || reducedMotion.matches ? Promise.resolve() : new Promise(resolve =>
        setTimeout(resolve, PACK_OPEN_MS + (Math.min(ids.length, SEAL_VISUAL_PACKS) - 1) * PACK_STAGGER_MS));
      let result;
      try {
        result = sync ? await submit(record, recovering) : await post("cart/simulate", {packs: ids});
        validateOpening(result, record, ids);
        if (sync && record.queueOrder) rememberOrder(result, record);
        else if (needsConfirmation(result)) holdOpening(record, result);
        else if (sync) storeCommitted(result, record);
        else {
          operationStore("simulation", result.profile, "cart", result);
          if (profile === undefined || profile === result.profile) simulation = result;
        }
        if (profile !== undefined && profile !== result.profile) result = null;
        await cascade;
      } catch (error) {
        result = null;
        if (sync) handleOpeningFailure(record, error, recovering);
        else errorText = labelError(error, "request_error");
      } finally {
        busy = false;
        if (!events.signal.aborted) {
          if (result) present(result, true);
          else if (stage === "seal") {
            control("close").disabled = false;
            control("back-cart").disabled = false;
            control("recover-seal").disabled = false;
            control("recover-seal").hidden = !pending;
            control("tear").disabled = sync;
            part("seal-status").textContent = errorText;
          }
          render();
          scheduleRetry();
          if (sync) {
            void refresh();
            if (result?.committed) notifyCommitted();
          }
        }
      }
    }

    function setShownResult(result) {
      shown = result;
      shownGroups = packetGroups(result, pack);
      scopedResult = shownGroups.flatMap((group, position) => group.cards.map(card => ({group, card, position})));
    }

    function updateShownReceipt() {
      if (!dialog.open || !["reveal", "result"].includes(stage)) return;
      dialog.querySelector("#booster-dialog-title").textContent = receiptTitle(shown);
      const notice = part("receipt-notice");
      notice.textContent = receiptNotice(shown);
      notice.hidden = !notice.textContent;
    }

    function syncShownOwnership(result) {
      setShownResult(result);
      shownFailure = "";
      shownFailureTitle = "";
      shownSyncError = "";
      updateShownReceipt();
      // Replace ownership metadata without replacing the animated card, card buttons or playback controls.
      function ownership(card, summaryRoot, artRoot) {
        const info = summaryRoot.querySelector(".card-summary");
        if (info) info.outerHTML = summary(card, result.card_info?.[card.id], result.committed);
        const art = artRoot.querySelector(".booster-card-art");
        const novelty = art?.querySelector(".card-novelty");
        if (result.committed && isNew(card)) {
          if (!novelty) art?.insertAdjacentHTML("beforeend", CardSummary.novelty(t("new")));
        } else novelty?.remove();
      }
      if (stage === "reveal" && scopedResult[revealIndex]) {
        ownership(scopedResult[revealIndex].card, part("reveal-panel"), part("reveal-card"));
      } else if (stage === "result") {
        const balancesPart = part("receipt-balances");
        balancesPart.innerHTML = receiptBalances(result);
        balancesPart.hidden = !balancesPart.innerHTML;
        const historyPart = part("receipt-history");
        historyPart.innerHTML = receiptHistory(result);
        historyPart.hidden = !historyPart.innerHTML;
        for (const button of dialog.querySelectorAll('[data-booster-action="card"]')) {
          const card = shownGroups[button.dataset.cardGroup]?.cards[button.dataset.cardIndex];
          if (card) ownership(card, button, button);
        }
      }
    }

    function present(result, animate) {
      setShownResult(result);
      resultPage = 0;
      shownFailure = "";
      shownFailureTitle = "";
      shownSyncError = "";
      if (!animate || reducedMotion.matches) {
        showResult();
        return;
      }
      revealIndex = -1;
      paused = false;
      scopedResult.slice(0, 3).forEach(preloadArt);
      screen("reveal", `${dialogHeader(receiptTitle(result))}
        ${persistenceNotice(result)}
        <div class="booster-vault booster-reveal-room">
          <div class="booster-reveal-card" data-booster-part="reveal-card" data-card-tilt></div>
          <div class="booster-reveal-panel" data-booster-part="reveal-panel"></div>
        </div>
        <div class="booster-reveal-tools">
          <div class="booster-dialog-actions">${button("pause", "pause")}${button("next", "next")}
            ${button("all", "all", "primary")}</div>
          ${feedbackMarkup()}
        </div>`);
      revealNext();
    }

    function revealNext() {
      if (stage !== "reveal") return;
      clearTimeout(timer);
      const entry = scopedResult[++revealIndex];
      if (!entry) {
        showResult();
        return;
      }
      const {group, card, position} = entry;
      const panel = part("reveal-panel");
      const rarity = card.rarity === "rare" ? "rare" : "common";
      const progress = `${format(revealIndex + 1)} / ${format(scopedResult.length)} ${t("revealed")}`;
      const groupTitle = `${t("stack_position")} ${format(position + 1)} / ${format(shownGroups.length)} · ${escape(group.pack_name)}`;
      const ownership = !needsConfirmation(shown) && !isUnverified(shown);
      part("reveal-card").innerHTML = `<div class="card-tilt-surface"><div class="booster-flip booster-flip-${rarity}" style="--card-turn-time:${CARD_TURN_MS}ms">
        <span class="booster-card-back" aria-hidden="true"></span>${cardArt(card, "small", false, ownership)}</div></div>`;
      panel.innerHTML = `<p class="booster-reveal-count">${groupTitle}</p><p class="booster-muted">${progress}</p>
        ${summary(card, shown.card_info?.[card.id], ownership)}<div data-booster-part="card-text"></div>`;
      const revision = ++panelVersion;
      void loadCard(card).then(detail => {
        if (!detail || panelVersion !== revision || stage !== "reveal") return;
        const description = detail.description || "";
        const excerpt = description.length > 220 ? `${description.slice(0, 219).trimEnd()}…` : description;
        if (excerpt) part("card-text").innerHTML = `<p class="booster-effect">${escape(excerpt)}</p>`;
      });
      const nextCard = scopedResult[revealIndex + 1]?.card;
      if (nextCard) void loadCard(nextCard);
      preloadArt(scopedResult[revealIndex + 3]);
      cue(rarity);
      scheduleReveal();
    }

    function scheduleReveal() {
      clearTimeout(timer);
      if (!paused) {
        const hold = scopedResult.length > 8 ? BATCH_CARD_HOLD_MS : CARD_HOLD_MS;
        timer = setTimeout(revealNext, CARD_TURN_MS + hold);
      }
    }

    function receiptBalances(result) {
      if (needsConfirmation(result) || isUnverified(result)) return "";
      return result.committed ? balances(result.dp_before, result.cost_dp, result.dp_after, true) : `<p>${t("simulate_note")}</p>`;
    }

    function receiptHistory(result) {
      return result.committed && !["session", "observed"].includes(result.persistence)
        ? `<a class="booster-history-link" href="#history" data-booster-action="close">${t("history")}</a>` : "";
    }

    function showResult() {
      const result = shown;
      const ownership = !needsConfirmation(result) && !isUnverified(result);
      const date = result.created_at && new Date(result.created_at);
      const dateLabel = date && !Number.isNaN(date.getTime())
        ? `<time datetime="${date.toISOString()}">${escape(date.toLocaleString(language(), {dateStyle: "short", timeStyle: "short"}))}</time>` : "";
      const balanceMarkup = receiptBalances(result);
      const historyMarkup = receiptHistory(result);
      const pages = Math.ceil(shownGroups.length / RESULT_BOOSTERS_PER_PAGE);
      const start = resultPage * RESULT_BOOSTERS_PER_PAGE;
      const navigation = pages > 1 ? `<div class="booster-dialog-actions">
        ${button("previous-page", "previous_page", "", resultPage === 0 ? "disabled" : "")}
        <span>${t("page")} ${format(resultPage + 1)} / ${format(pages)}</span>
        ${button("next-page", "next_page", "", resultPage + 1 === pages ? "disabled" : "")}</div>` : "";
      screen("result", `${dialogHeader(receiptTitle(result), dateLabel)}
        ${persistenceNotice(result)}
        <div data-booster-part="receipt-balances"${balanceMarkup ? "" : " hidden"}>${balanceMarkup}</div>
        ${navigation}
        ${shownGroups.slice(start, start + RESULT_BOOSTERS_PER_PAGE).map((group, index) => {
          const position = start + index;
          return `<section class="booster-result-group">
          <h3>${t("stack_position")} ${format(position + 1)} · ${escape(group.pack_name)}</h3>
          <ol class="booster-cards" role="list">${group.cards.map((card, index) => revealedCard(card, result.card_info?.[card.id], position, index, ownership)).join("")}</ol>
        </section>`;
        }).join("")}
        ${navigation}
        <div class="booster-dialog-actions">${!pending ? button("reopen", "reopen", "primary") : ""}
          <div data-booster-part="receipt-history"${historyMarkup ? "" : " hidden"}>${historyMarkup}</div></div>`);
    }

    function inspectCard(group, index, trigger) {
      const card = shownGroups[group]?.cards[index];
      if (!card) return;
      const position = shownGroups.slice(0, group).reduce((total, current) => total + current.cards.length, index);
      const entries = shownGroups.flatMap(current => current.cards.map(item => ({
        id: Number(item.id), name: item.name, label: current.pack_name, rarity: item.rarity,
      })));
      const source = window.CardViewer.entriesSource(entries, position);
      window.CardViewer.open({ id: Number(card.id), trigger, source });
    }

    function restoreFocus() {
      const trigger = opener === "review-order"
        ? [...part("orders").querySelectorAll("button")].find(button => button.dataset.boosterKey === openerOrder)
        : control(opener);
      (trigger && !trigger.hidden && !trigger.disabled ? trigger : control("custom")).focus({preventScroll: true});
    }

    dialog.addEventListener("close", () => {
      if (dialog.open) return;
      clearScreen();
      stage = "";
      if (!busy) restoreFocus();
    }, listens);
    dialog.addEventListener("cancel", event => {
      if (busy || tear || drag?.preview) {
        event.preventDefault();
        if (tear) cancelTear();
        else if (drag) cancelDrag();
      }
    }, listens);
    dialog.addEventListener("error", event => {
      if (event.target instanceof HTMLImageElement) event.target.hidden = true;
    }, {...listens, capture: true});
    dialog.addEventListener("dragstart", event => event.preventDefault(), listens);
    dialog.addEventListener("pointerdown", event => {
      const handle = event.target.closest('[data-booster-part="seal-handle"]');
      if (handle) startTear(event, handle);
      const source = event.target.closest("[data-booster-drag]");
      if (source) startDrag(event, source);
    }, listens);
    dialog.addEventListener("pointermove", event => {
      trackDrag(event);
      trackTear(event);
    }, {...listens, passive: false});
    dialog.addEventListener("pointerup", event => {
      finishDrag(event);
      if (event.pointerId !== tear?.pointer) return;
      const current = tear;
      trackTear(event);
      cancelTear();
      if (current.progress >= 1) beginOpening(current.mode);
    }, listens);
    for (const type of ["pointercancel", "lostpointercapture"]) dialog.addEventListener(type, event => {
      if (event.pointerId === drag?.pointer && (type === "pointercancel" || event.target === drag.source)) cancelDrag();
      if (event.pointerId === tear?.pointer) cancelTear();
    }, listens);
    window.addEventListener("blur", () => { cancelDrag(); cancelTear(); }, listens);
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") {
        clearSaveQuoteCheck();
        clearTimeout(orderTimer);
        orderTimer = null;
      } else {
        scheduleSaveQuoteCheck();
        void refreshOrders();
      }
    }, listens);
    window.addEventListener("storage", event => {
      if (!event.key?.startsWith("millennium.booster.pending")) return;
      if (!busy) {
        readRecords();
        render();
        void loadRecent();
        void refreshOrders();
      }
    }, listens);
    reducedMotion.addEventListener("change", event => {
      if (event.matches && stage === "reveal") showResult();
    }, listens);
    dialog.addEventListener("change", event => {
      const key = event.target.dataset.boosterFeedback;
      if (!key) return;
      feedback[key] = event.target.checked;
      if (key === "sound" && feedback.sound) unlockSound();
      operationStore("feedback", null, "cart", feedback);
    }, listens);
    dialog.addEventListener("keydown", event => {
      if (event.key !== "Enter" || !event.target.matches("[data-booster-quantity]")) return;
      event.preventDefault();
      event.target.closest("[data-booster-stock-id]").querySelector(".booster-add").click();
    }, listens);
    orderPanel.addEventListener("toggle", () => {
      operationStore("queue-expanded", null, "cart", orderPanel.open);
      renderOrders();
    }, listens);
    container.addEventListener("click", event => {
      const trigger = event.target.closest("[data-booster-action]");
      if (!trigger || trigger.disabled) return;
      const action = trigger.dataset.boosterAction;
      if (action === "clear-finished") {
        clearFinishedOrders();
        return;
      }
      if (busy) return;
      const value = Number(trigger.dataset.boosterValue);
      if (action === "close") dialog.close();
      if (action === "back-cart") showCart();
      if (["quick-one", "quick-ten", "custom", "reopen"].includes(action)) {
        opener = action === "reopen" ? pack ? "quick-one" : "custom" : action;
        composer = opener === "custom";
        selection = composer ? custom : Array(opener === "quick-ten" ? 10 : 1).fill(pack);
        errorText = "";
        showCart();
      }
      if (action === "add") {
        const quantity = trigger.classList.contains("booster-add")
          ? trigger.closest("[data-booster-stock-id]").querySelector("[data-booster-quantity]") : null;
        if (quantity && !quantity.disabled && !quantity.reportValidity()) return;
        const amount = quantity && !quantity.disabled ? quantity.valueAsNumber : 1;
        updateCart(action, value, undefined, amount);
      }
      if (["remove", "up", "down"].includes(action)) updateCart(action, value);
      if (action === "prepare") prepare();
      if (action === "restore-confirmation") {
        operationStore("skip", profile, "cart", null);
        render();
        restoreFocus();
      }
      if (action === "seal-commit") {
        if (part("skip-confirmation").checked) operationStore("skip", approved.profile, "cart", true);
        render();
        showSeal("commit");
      }
      if (action === "simulate") showSeal("simulate");
      if (action === "tear") beginOpening(trigger.dataset.boosterMode);
      if (action === "next") revealNext();
      if (action === "pause") {
        paused = !paused;
        trigger.textContent = t(paused ? "resume" : "pause");
        scheduleReveal();
      }
      if (action === "all") showResult();
      if (action === "previous-page" || action === "next-page") {
        resultPage += action === "previous-page" ? -1 : 1;
        showResult();
      }
      if (action === "card") inspectCard(Number(trigger.dataset.cardGroup), Number(trigger.dataset.cardIndex), trigger);
      if (action === "review-order") void reviewOrder(trigger.dataset.boosterKey, trigger);
      if (action === "legacy-preview" && detachedLegacy) {
        opener = action;
        present(detachedLegacy.result, false);
        showLegacyFailure();
      }
      if (["recover", "recover-seal"].includes(action) && pending) {
        opener = "recover";
        const preview = activeQueue()?.result;
        if (preview) present(preview, shown?.receipt_id !== preview.receipt_id);
        else void perform("commit", pending, true);
      }
      if (action === "saved" || action === "simulation") {
        opener = action;
        present(action === "saved" ? saved : simulation, action === "saved");
      }
      if (action === "refresh") {
        errorText = "";
        recentProfile = undefined;
        void refresh();
      }
    }, listens);
    readRecords();
    render();
    void refresh();
    return {
      refresh,
      destroy() {
        check?.abort();
        stockRequest?.abort();
        events.abort();
        clearSaveQuoteCheck();
        clearTimeout(retryTimer);
        clearTimeout(orderTimer);
        clearScreen();
        if (dialog.open) dialog.close();
      },
    };
  }

  window.BoosterOpening = {mount, devicePanel: deviceMarkup, hydrateDevice};
})();
