"use strict";

window.DuelTracker = (() => {
  const labels = {
    title: ["Tracker de duelo", "Duel tracker"], open: ["Acompanhar duelo", "Track a duel"],
    details: ["Ficha do duelo", "Duel details"], close: ["Fechar", "Close"],
    setup: ["Contexto do duelo (opcional)", "Duel context (optional)"], mode: ["Modo", "Mode"],
    campaign: ["Campanha", "Campaign"], campaign_normal: ["Campanha normal", "Story campaign"], campaign_reverse: ["Campanha reversa", "Reverse campaign"],
    challenge: ["Desafio", "Challenge"], episode: ["Episódio", "Episode"], opponent: ["Oponente", "Opponent"],
    deck: ["Baralho usado", "Played deck"], story: ["Baralho de história do episódio", "Episode story deck"],
    unknown: ["Indisponível", "Unavailable"], unidentified: ["Ainda não identificado", "Unidentified"],
    choose: ["Compartilhar janela do jogo", "Share game window"], stop: ["Parar captura", "Stop capture"],
    automatic: ["Captura da janela", "Window capture"], manualTitle: ["Registro manual", "Manual entry"],
    gameTitle: ["Leitura direta do jogo", "Read directly from game"], gameStart: ["Acompanhar pelo jogo", "Track through game"],
    gameStop: ["Parar leitura do jogo", "Stop reading game"], gameWaiting: ["Aguardando duelo offline", "Waiting for an offline duel"],
    gameHint: ["Abra um duelo de campanha ou desafio offline na Steam. A leitura mostra LP, turno e o baralho quando a seleção é reconhecida.", "Open an offline campaign duel or challenge on Steam. The tracker shows life points, turn and the deck when the selection is recognized."],
    gameEnded: ["A leitura do jogo foi encerrada. Você pode registrar o resultado no diário.", "Reading from the game has ended. You can record the result in the journal."],
    windowFallback: ["Ler pela imagem da janela", "Read from window image"],
    boardTitle: ["Campo do duelo", "Duel field"], boardStart: ["Ler campo pela janela", "Read field from window"],
    boardStop: ["Parar leitura do campo", "Stop reading the field"],
    boardStartHint: ["Compartilhe a janela do jogo para acompanhar as zonas visíveis.", "Share the game window to follow visible zones."],
    boardWaiting: ["Procurando o campo na janela…", "Looking for the field in the window…"],
    boardOutOfView: ["Aguardando o campo ficar visível. A leitura continua quando a animação ou o menu sair da frente.", "Waiting for a clear view of the field. Reading resumes when the animation or menu clears."],
    boardAspect: ["Para ler o campo, selecione a janela do jogo em 16:9.", "For field reading, select the game window in 16:9."],
    opponent_spells: ["Magias e armadilhas do oponente", "Opponent spells and traps"],
    opponent_monsters: ["Monstros do oponente", "Opponent monsters"],
    extra: ["Zonas extras", "Extra zones"], player_monsters: ["Seus monstros", "Your monsters"],
    player_spells: ["Suas magias e armadilhas", "Your spells and traps"],
    field_empty: ["Vazia", "Empty"], field_face_up: ["Revelada", "Face up"],
    field_face_down: ["Baixada", "Face down"], field_occupied: ["Ocupada", "Occupied"],
    field_unknown: ["Incerta", "Uncertain"], zone_change: ["Mudança no campo", "Field change"],
    manualHint: ["Escolha o resultado para incluir esta partida no diário.", "Choose the result to include this duel in your journal."],
    cancelManual: ["Cancelar registro", "Cancel entry"], returnCapture: ["Voltar à captura", "Back to capture"],
    endSession: ["Encerrar sem salvar", "End without saving"],
    capturing: ["Janela compartilhada", "Window shared"], start: ["Iniciar leitura", "Start reading"],
    resume: ["Retomar leitura", "Resume reading"], manual: ["Registrar resultado manualmente", "Log a result manually"],
    captureHint: ["Mantenha o jogo em modo janela. Na seleção de compartilhamento, escolha a janela do jogo.", "Keep the game in windowed mode. Select the game window when prompted."],
    windowOnly: ["Selecione uma janela para continuar.", "Select a window to continue."],
    captureFailed: ["A janela não enviou vídeo. Abra o jogo em modo janela e tente novamente.", "The window didn’t send video. Open the game in windowed mode and try again."],
    captureDenied: ["O compartilhamento foi cancelado ou bloqueado. Tente escolher a janela do jogo novamente.", "Sharing was canceled or blocked. Try selecting the game window again."],
    capturePolicy: ["A seleção de janela está bloqueada neste ambiente. Abra o Companion em um navegador compatível.", "Window selection is blocked in this environment. Open Companion in a supported browser."],
    noCapture: ["A seleção de janela está indisponível neste navegador.", "Window sharing is unavailable in this browser."],
    calibration: ["Calibrar regiões do HUD", "Calibrate HUD regions"],
    calibrationHint: ["Arraste um retângulo sobre seus LP e depois sobre os LP do oponente.", "Drag a rectangle around your LP, then around the opponent’s LP."],
    calibrationAdvanced: ["Calibração avançada", "Advanced calibration"], correct: ["Corrigir recortes", "Adjust regions"],
    markPlayer: ["Marcar seus LP", "Mark your LP"], markOpponent: ["Marcar LP do oponente", "Mark opponent’s LP"],
    marked: ["Marcado", "Marked"], unmarked: ["A marcar", "Not marked"], readyRegions: ["Recortes de LP prontos", "LP regions ready"],
    area: ["Posição e tamanho da região (%)", "Region position and size (%)"],
    left: ["Esquerda", "Left"], top: ["Topo", "Top"], width: ["Largura", "Width"], height: ["Altura", "Height"],
    applyArea: ["Aplicar região", "Apply region"], clearArea: ["Limpar região", "Clear region"],
    player_lp: ["Seus LP", "Your LP"], opponent_lp: ["LP do oponente", "Opponent LP"],
    turn: ["Turno", "Turn"], turn_owner: ["Dono do turno", "Turn owner"],
    player: ["Você", "You"], result: ["Resultado", "Result"],
    live: ["Ao vivo", "Live"], waiting: ["Aguardando LP do duelo", "Waiting for duel LP"],
    paused: ["Leitura pausada", "Reading paused"], review: ["Resultado a confirmar", "Result to confirm"],
    no_signal: ["A captura deixou de enviar atualizações.", "The capture stopped sending updates."],
    unclear: ["O HUD não está legível. Verifique a janela e as regiões marcadas.", "The HUD could not be read. Check the window and the marked regions."],
    hud_unreadable: ["Recebi a imagem, mas os dois LP ainda não estão legíveis. Confira os recortes na prévia.", "Video is arriving, but both LP values aren’t readable yet. Check the regions in the preview."],
    source_ended: ["O compartilhamento da janela terminou.", "Window sharing ended."],
    source_changed: ["O tamanho da janela mudou. Confira as regiões antes de retomar.", "The window size changed. Check the regions before resuming."],
    ocr_unavailable: ["OCR do Windows indisponível. Você pode confirmar o resultado manualmente.", "Windows OCR is unavailable. You can confirm the result manually."],
    share: ["Exibir o tracker ao vivo no celular pareado", "Show the live tracker on a paired phone"],
    gallery: ["Usar partidas confirmadas do diário na galeria", "Use confirmed journal entries in the gallery"],
    privacy: ["A análise roda no PC. O celular recebe os dados da partida. Os recortes da janela são descartados após a leitura.", "Recognition runs on the PC. The phone receives match data. Window crops are discarded after recognition."],
    limitations: ["Ocupação dos campos e arquétipo indisponíveis nesta leitura.", "Field occupancy and archetype are unavailable in this reading."],
    revealed_card: ["Carta revelada", "Revealed card"], set_card: ["Baixar carta com a face para baixo", "Set a face-down card"],
    summon: ["Invocar monstro", "Summon monster"], attack: ["Atacar", "Attack"],
    destroy: ["Destruir carta", "Destroy card"], activate: ["Ativar carta", "Activate card"],
    revive: ["Trazer carta do cemitério", "Return a card from the Graveyard"],
    effect: ["Efeito observado", "Observed effect"], annotations: ["Registrar jogada observada", "Record an observed play"],
    annotationKind: ["Tipo de evento", "Event type"], effectText: ["Descrição do efeito", "Effect description"],
    actor: ["Quem jogou", "Who played"], cardController: ["Quem controlava a carta", "Who controlled the card"],
    cardName: ["Nome da carta visível", "Visible card name"], attacker: ["Monstro atacante", "Attacking monster"],
    targetName: ["Carta alvo", "Target card"], targetType: ["Alvo do ataque", "Attack target"],
    cardTarget: ["Outra carta", "Another card"], directAttack: ["Direto aos LP", "Direct to LP"],
    summonPosition: ["Posição do monstro", "Monster position"], position_attack: ["Ataque", "Attack"],
    position_defense: ["Defesa", "Defense"], noTurn: ["Turno sem leitura", "Turn not read"],
    annotate: ["Registrar jogada", "Record play"], user_observed: ["Anotação manual", "Manual entry"],
    window_ocr: ["HUD", "HUD"], game_native: ["Leitura do jogo", "Game reading"],
    board_vision: ["Observação do campo", "Field observation"], card_panel: ["Nome na tela", "On-screen name"],
    useHighlightedCard: ["Usar última carta em destaque", "Use last highlighted card"],
    noEvents: ["As jogadas e mudanças observadas aparecerão aqui durante o duelo.", "Observed plays and changes will appear here during the duel."],
    earlierTurns: ["Turnos anteriores", "Earlier turns"],
    confirm: ["Salvar resultado", "Save result"], discard: ["Descartar rascunho", "Discard draft"],
    discardQuestion: ["Descartar esta partida sem gravar no diário?", "Discard this duel without saving it to the journal?"],
    win: ["Vitória", "Win"], loss: ["Derrota", "Loss"], draw: ["Empate", "Draw"], abandoned: ["Abandono", "Abandoned"],
    journal: ["Diário de duelos", "Duel journal"], empty: ["Nenhuma partida confirmada neste perfil.", "No confirmed duels for this profile."],
    more: ["Ver partidas anteriores", "Load earlier duels"], saved: ["Resultado salvo no diário.", "Result saved to the journal."],
    events: ["Linha do tempo do duelo", "Duel timeline"], eventStart: ["LP reconhecidos nos dois lados", "LP recognized on both sides"],
    ocr: ["OCR confirmado", "Confirmed OCR"], verified: ["Confirmado pelo jogador", "Player confirmed"],
    loading: ["Carregando…", "Loading…"], error: ["O tracker não respondeu. Tente novamente.", "The tracker didn’t respond. Try again."],
    damage: ["Dano indisponível. Variações de LP podem incluir custos de ativação.", "Damage unavailable. LP changes can include activation costs."],
    version: ["Versão", "Version"],
  };
  const keys = ["player_lp", "opponent_lp", "turn", "turn_owner", "result", "revealed_card"];
  const results = ["win", "loss", "draw", "abandoned"];
  const modes = ["campaign_normal", "campaign_reverse", "challenge"];
  const geometry = ["left", "top", "width", "height"];
  const boardRows = ["opponent_spells", "opponent_monsters", "extra", "player_monsters", "player_spells"];
  const annotationKinds = ["summon", "set_card", "attack", "destroy", "activate", "revive", "effect"];
  const cardKinds = new Set(["summon", "attack", "destroy", "activate", "revive"]);
  const slotSymbols = { empty: "·", face_up: "▣", face_down: "▧", occupied: "■", unknown: "–" };
  const local = location.hostname === "127.0.0.1" || location.hostname === "localhost";
  const api = "/api/duel-tracker";
  const lang = () => document.documentElement.lang.startsWith("en") ? "en" : "pt";
  const l = key => labels[key]?.[lang() === "en" ? 1 : 0] || key;
  const safe = value => String(value ?? "").replace(/[&<>"']/g, mark => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[mark]);
  const control = (action, label = action, style = "small") => `<button type="button" class="button ${style}" data-tracker-action="${action}">${safe(l(label))}</button>`;
  const option = (value, label) => `<option value="${safe(value)}">${safe(label)}</option>`;
  const displayValue = value => value == null ? "—" : typeof value === "number" ? value.toLocaleString(lang()) : l(value);
  const optionList = entries => option("", l("unidentified")) + entries.map(entry => option(...entry)).join("");
  const captureAvailable = () => local && Boolean(navigator.mediaDevices?.getDisplayMedia);
  const eventMarkup = new WeakMap();
  const recordedEvents = new WeakMap();

  let dashboardHost, dialog, options, media, captureBanner, dashboardMarkup;
  let current = { status: "idle" }, trackRequest = 0, stateOrder = 0, capturePending = false, polling = false;
  let commandBusy = false, captureTimer, lastVideoTime, captureRatio, resultKey, journalLoaded = false;
  let captureAttempt = 0, optionsRequest = 0, autoStartSource, correcting = false;
  let drag, rects = {};

  async function request(path, body, method = "POST") {
    const response = await fetch(api + path, body === undefined ? { cache: "no-store" } : {
      method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!response.ok) {
      const detail = await response.json().then(data => data.detail).catch(() => null);
      throw new Error(typeof detail === "string" && local && lang() === "pt" ? detail : l("error"));
    }
    return response.json();
  }

  function coordinatesValid(rect) {
    return Array.isArray(rect) && rect.length === 4 && rect.every(Number.isFinite) && rect[0] >= 0 && rect[1] >= 0 &&
      rect[2] >= 0.002 && rect[3] >= 0.002 && rect[0] + rect[2] <= 1.0001 && rect[1] + rect[3] <= 1.0001;
  }

  function loadRects() {
    try {
      const data = JSON.parse(localStorage.getItem("millennium.tracker.hud." + captureRatio.toFixed(2))) || {};
      return Object.fromEntries(keys.filter(key => coordinatesValid(data[key])).map(key => [key, data[key]]));
    } catch {
      return {};
    }
  }

  function storeRects() {
    try {
      localStorage.setItem("millennium.tracker.hud." + captureRatio.toFixed(2), JSON.stringify(rects));
    } catch { /* Regions remain available for this session. */ }
  }

  function labelForState() {
    return l(current.manual_mode ? "manualTitle" : current.status === "idle" ? current.game_tracking ? "gameWaiting" : "open" : current.status);
  }

  function liveMetrics() {
    return ["player_lp", "opponent_lp", "turn", "turn_owner"].map(key => `<div>
      <dt>${safe(l(key))}</dt><dd>${safe(displayValue(current[key]))}</dd></div>`).join("");
  }

  function nativeBoardActive(snapshot = current) {
    return snapshot.game_tracking && snapshot.source === "game_native" && snapshot.status === "live";
  }

  function liveCard() {
    if (current.status === "idle") return local ? `<div class="duel-tracker-idle"><h2>${safe(l("title"))}</h2>${control("open", current.game_tracking ? "gameWaiting" : "open")}</div>` : "";
    const portrait = /^\/api\/campaign\/portraits\/\d+$/.test(current.portrait || "")
      ? `<img class="duel-tracker-portrait" src="${safe(current.portrait)}" alt="" width="80" height="80">` : "";
    return `<div class="duel-tracker-live">${portrait}<div class="duel-tracker-identity">
      <h2>${safe(current.opponent || l("title"))}</h2>
      <span class="duel-tracker-status" data-tracker-status="${safe(current.status)}">${safe(labelForState())}</span>
      <small>${safe(l(current.mode))}${current.episode ? " · " + safe(current.episode) : ""}</small></div>
      <dl class="duel-tracker-lp">${liveMetrics()}</dl><div class="duel-tracker-actions">${control("open", "details")}
      ${media && local ? control("stop") : ""}</div></div>`;
  }

  function renderDashboard() {
    if (!dashboardHost?.isConnected) return;
    const markup = liveCard();
    if (dashboardMarkup === markup) return;
    const focused = dashboardHost.contains(document.activeElement) ? document.activeElement.dataset.trackerAction : null;
    dashboardMarkup = markup;
    dashboardHost.hidden = !markup;
    dashboardHost.innerHTML = markup;
    if (focused) dashboardHost.querySelector(`[data-tracker-action="${focused}"]`)?.focus();
  }

  function updateState(next, order) {
    if (order < stateOrder) return;
    stateOrder = order;
    if (current.profile && next.profile && current.profile !== next.profile) {
      stopMedia();
      options = null;
      journalLoaded = false;
      if (dialog?.open) void loadOptions();
    }
    current = next;
    if (media?.kind === "board" && (!nativeBoardActive(next) || next.session_id !== media.sessionId)) stopMedia();
    if (local && ["review", "ocr_unavailable"].includes(next.detected_result ? "review" : next.reason)) stopMedia();
    renderDashboard();
    updateDialog();
    maybeStartCapture();
  }

  async function poll() {
    if (polling || commandBusy || !(dashboardHost?.isConnected || dialog?.open || media)) return;
    polling = true;
    const order = ++trackRequest;
    try {
      updateState(await request("/state"), order);
    } catch {
      if (!local) updateState({ status: "idle" }, order);
    } finally {
      polling = false;
    }
  }

  function activeContext() {
    const native = current.source === "game_native";
    return `<dl class="duel-tracker-lp">${liveMetrics()}</dl>
      <p>${safe(l(current.mode))}${current.episode ? " · " + safe(current.episode) : ""}${current.opponent ? " · " + safe(current.opponent) : ""}</p>
      ${current.deck_name ? `<p>${safe(l("deck"))} · ${safe(current.deck_name)} · ${safe(l("version"))} ${safe(current.deck_version.slice(0, 10))}</p>` : ""}
      ${native ? `<p>${safe(l(current.reason === "source_ended" ? "gameEnded" : "gameTitle"))}</p>` :
        current.reason && labels[current.reason] && current.reason !== "manual" ? `<p>${safe(l(current.reason))}</p>` : ""}
      ${native ? "" : `<p>${safe(l("limitations"))}</p>`}`;
  }

  function renderBoard(zones) {
    if (!zones) return "";
    const rows = boardRows.map(zone => `<div class="duel-tracker-board-row" data-zone="${zone}">
      <span>${safe(l(zone))}</span><ol>${(zones[zone] || []).map((value, index) => {
        const state = Object.hasOwn(slotSymbols, value) ? value : "unknown";
        const name = `${index + 1} · ${l("field_" + state)}`;
        return `<li data-state="${state}" aria-label="${safe(name)}" title="${safe(name)}">${slotSymbols[state]}</li>`;
      }).join("")}</ol></div>`).join("");
    return `<div class="duel-tracker-board-grid">${rows}</div><ul class="duel-tracker-board-legend">
      ${Object.entries(slotSymbols).map(([key, symbol]) => `<li data-state="${key}"><b aria-hidden="true">${symbol}</b> ${safe(l("field_" + key))}</li>`).join("")}</ul>`;
  }

  function dialogHtml() {
    return `<header class="duel-tracker-dialog-head"><h2 id="duel-tracker-title">${safe(l("open"))}</h2><div class="duel-tracker-head-actions">
      ${local ? `${control("cancel-manual", "cancelManual")}${control("discard", "endSession")}` : ""}${control("close")}</div></header>
      <p data-tracker-error class="duel-tracker-message" role="status" hidden></p>
      <section data-tracker-part="live" hidden><strong data-tracker-summary></strong><div data-tracker-metrics></div></section>
      <section data-tracker-part="board" class="duel-tracker-board" hidden>
        <div class="duel-tracker-board-head"><h3>${safe(l("boardTitle"))}</h3>
          ${local ? `${control("board-start", "boardStart")}${control("board-stop", "boardStop")}` : ""}</div>
        <p data-tracker-part="board-status" role="status" hidden></p><div data-tracker-board-grid></div>
      </section>
      ${local ? "" : `<section data-tracker-part="public-events" hidden><h3>${safe(l("events"))}</h3><div data-tracker-public-events></div></section>`}
      ${local ? `<section data-tracker-part="game" class="duel-tracker-capture">
        <h3>${safe(l("gameTitle"))}</h3><p data-tracker-part="game-hint">${safe(l("gameHint"))}</p>
        <p data-tracker-part="game-waiting" role="status" hidden>${safe(l("gameWaiting"))}</p>
        <div class="duel-tracker-actions">${control("game-start", "gameStart", "primary")}${control("game-stop", "gameStop")}</div></section>
      <details data-tracker-part="capture" class="duel-tracker-capture"><summary>${safe(l("windowFallback"))}</summary>
        <p data-tracker-capture-hint>${safe(l(captureAvailable() ? "captureHint" : "noCapture"))}</p>
        <div class="duel-tracker-actions">${control("choose", "choose", "primary")}${control("stop")}${control("correct")}</div></details>
      <details data-tracker-part="setup"><summary>${safe(l("setup"))}</summary><div class="duel-tracker-fields">
        <label>${safe(l("mode"))}<select data-tracker-field="mode">${modes.map(key => option(key, l(key))).join("")}</select></label>
        <label><span data-tracker-context-label>${safe(l("episode"))}</span><select data-tracker-field="context" disabled></select></label>
        <label>${safe(l("deck"))}<select data-tracker-field="deck" disabled></select></label></div></details>
      <section data-tracker-part="calibration" class="duel-tracker-calibration" hidden>
        <div data-tracker-part="guidance"><p>${safe(l("calibrationHint"))}</p>
          <div class="duel-tracker-region-steps">${control("mark-player", "markPlayer")}${control("mark-opponent", "markOpponent")}</div>
          <p data-tracker-region-status role="status"></p></div>
        <div class="duel-tracker-preview"><video muted playsinline aria-hidden="true"></video><div data-tracker-overlay></div></div>
        <details data-tracker-part="advanced"><summary>${safe(l("calibrationAdvanced"))}</summary><label>${safe(l("calibration"))}
          <select data-tracker-field="region">${keys.map(key => option(key, l(key))).join("")}</select></label>
          <div class="duel-tracker-fields duel-tracker-coordinates">${geometry.map(key =>
          `<label>${safe(l(key))}<input type="number" min="0" max="100" step="0.01" data-tracker-coordinate="${key}"></label>`).join("")}</div>
          <div class="duel-tracker-actions">${control("apply", "applyArea")}${control("clear", "clearArea")}</div></details>
        <div class="duel-tracker-actions" data-tracker-part="start-actions">${control("start", "start", "primary")}</div></section>
      <div data-tracker-part="manual-entry">${control("manual")}</div>
      <p data-tracker-part="manual-help" hidden>${safe(l("manualHint"))}</p>
      <details data-tracker-part="result" hidden><summary>${safe(l("result"))}</summary><div class="duel-tracker-fields"><label>${safe(l("result"))}
        <select data-tracker-field="result">${option("", "—")}${results.map(key => option(key, l(key))).join("")}</select></label></div>
        <div class="duel-tracker-actions">${control("finish", "confirm", "primary")}${control("return-capture", "returnCapture")}</div></details>
      <details data-tracker-part="annotations" hidden><summary>${safe(l("annotations"))}</summary><form class="duel-tracker-annotation">
        <div class="duel-tracker-fields">
          <label>${safe(l("annotationKind"))}<select data-tracker-field="annotation-kind">${annotationKinds.map(key => option(key, l(key))).join("")}</select></label>
          <label><span data-tracker-side-label>${safe(l("actor"))}</span><select data-tracker-field="annotation-side">${["player", "opponent"].map(key => option(key, l(key))).join("")}</select></label>
          <label data-tracker-annotation-card><span data-tracker-card-label>${safe(l("cardName"))}</span><input type="text" maxlength="160" data-tracker-field="annotation-card"></label>
          <label data-tracker-annotation-position>${safe(l("summonPosition"))}<select data-tracker-field="annotation-position">${["attack", "defense"].map(key => option(key, l("position_" + key))).join("")}</select></label>
          <label data-tracker-annotation-target-type hidden>${safe(l("targetType"))}<select data-tracker-field="annotation-target-type">${["cardTarget", "directAttack"].map(key => option(key, l(key))).join("")}</select></label>
          <label data-tracker-annotation-target hidden>${safe(l("targetName"))}<input type="text" maxlength="160" data-tracker-field="annotation-target"></label>
          <label data-tracker-annotation-text hidden>${safe(l("effectText"))}<textarea maxlength="160" rows="2" data-tracker-field="annotation-text"></textarea></label>
        </div><div class="duel-tracker-actions"><button type="submit" class="button primary" data-tracker-action="annotate">${safe(l("annotate"))}</button>
          ${control("use-highlighted", "useHighlightedCard")}</div></form></details>
      <details class="duel-tracker-events" data-tracker-part="events" open hidden><summary>${safe(l("events"))}</summary><div data-tracker-events></div></details>
      <details class="duel-tracker-journal" data-tracker-part="journal"><summary>${safe(l("journal"))}</summary><div data-tracker-journal></div>
        ${control("more")}</details>` : ""}`;
  }

  function showMessage(message = "") {
    if (!dialog?.open) return;
    const element = dialog.querySelector("[data-tracker-error]");
    element.hidden = !message;
    element.textContent = message;
  }

  const part = name => dialog.querySelector(`[data-tracker-part="${name}"]`);
  const field = name => dialog.querySelector(`[data-tracker-field="${name}"]`);
  const action = name => dialog.querySelector(`[data-tracker-action="${name}"]`);
  const calibrated = () => coordinatesValid(rects.player_lp) && coordinatesValid(rects.opponent_lp);
  const editingRegions = () => Boolean(media?.kind === "ocr" && (correcting || !calibrated()));

  function annotationBody() {
    const kind = field("annotation-kind").value;
    const body = { kind, side: field("annotation-side").value };
    if (cardKinds.has(kind)) body.card = field("annotation-card").value.trim();
    if (kind === "summon") body.position = field("annotation-position").value;
    if (kind === "attack" && field("annotation-target-type").value === "cardTarget") body.target = field("annotation-target").value.trim();
    if (kind === "effect") body.text = field("annotation-text").value.trim();
    return body;
  }

  function highlightedCard() {
    const event = current.events?.findLast(event => event.kind === "revealed_card");
    return event && Date.now() - Date.parse(event.at) <= 30_000 ? cardName(event.value) : "";
  }

  function updateAnnotation() {
    const { kind, card, target, text } = annotationBody();
    for (const [name, shown] of Object.entries({ card: cardKinds.has(kind), position: kind === "summon", "target-type": kind === "attack", target: target !== undefined, text: kind === "effect" })) {
      dialog.querySelector(`[data-tracker-annotation-${name}]`).hidden = !shown;
    }
    dialog.querySelector("[data-tracker-side-label]").textContent = l(kind === "destroy" ? "cardController" : "actor");
    dialog.querySelector("[data-tracker-card-label]").textContent = l(kind === "attack" ? "attacker" : "cardName");
    action("annotate").disabled = commandBusy || card === "" || target === "" || text === "";
    const suggestion = highlightedCard();
    const use = action("use-highlighted");
    use.hidden = !cardKinds.has(kind) || !suggestion;
    use.disabled = commandBusy;
    use.textContent = suggestion ? `${l("useHighlightedCard")} · ${suggestion}` : l("useHighlightedCard");
  }

  function updateBoard(active) {
    const section = part("board");
    const sharing = media?.kind === "board";
    const available = active && current.source === "game_native" && (current.board_status || (local && nativeBoardActive() && captureAvailable()));
    section.hidden = !available;
    if (!available) return;
    if (local) {
      action("board-start").hidden = Boolean(media) || !nativeBoardActive() || !captureAvailable();
      action("board-start").disabled = capturePending || commandBusy;
      action("board-stop").hidden = !sharing;
    }
    const feedback = part("board-status");
    const label = current.zones ? "" : current.board_status === "out_of_view" ? "boardOutOfView" : sharing ? "boardWaiting" : local ? "boardStartHint" : "";
    feedback.hidden = !label;
    if (feedback.textContent !== l(label)) feedback.textContent = l(label);
    const grid = section.querySelector("[data-tracker-board-grid]");
    const markup = renderBoard(current.zones);
    if (grid.innerHTML !== markup) grid.innerHTML = markup;
  }

  function updateDialog() {
    if (!dialog?.open) return;
    const active = current.status !== "idle";
    const manual = local && current.manual_mode === true;
    const title = dialog.querySelector("#duel-tracker-title");
    title.textContent = l(manual ? "manualTitle" : active ? "details" : "open");
    const live = part("live");
    live.hidden = !active || manual;
    if (!live.hidden) {
      live.querySelector("[data-tracker-summary]").textContent = labelForState();
      live.querySelector("[data-tracker-metrics]").innerHTML = activeContext();
    }
    updateBoard(active);
    if (!local) {
      part("public-events").hidden = !current.public_events?.length;
      updateEvents(dialog.querySelector("[data-tracker-public-events]"), current.public_events, current.opponent);
      return;
    }
    const scan = Boolean(media && current.scan_enabled);
    const review = current.status === "review";
    const editing = editingRegions();
    const configured = Boolean(options && options.profile === current.profile);
    const native = current.source === "game_native";
    const gameTracking = Boolean(current.game_tracking);
    action("close").hidden = manual;
    action("cancel-manual").hidden = !manual;
    action("cancel-manual").disabled = commandBusy;
    action("discard").hidden = !active || manual;
    part("game").hidden = Boolean(media || capturePending || (active && !gameTracking));
    part("game-hint").hidden = active;
    part("game-waiting").hidden = active || !gameTracking;
    action("game-start").hidden = gameTracking;
    action("game-start").disabled = commandBusy || !current.profile;
    action("game-stop").hidden = !gameTracking;
    action("game-stop").disabled = commandBusy;
    part("setup").hidden = active || gameTracking;
    part("capture").hidden = manual || review || gameTracking || native;
    if (media) part("capture").open = true;
    dialog.querySelector("[data-tracker-capture-hint]").hidden = Boolean(media);
    part("calibration").hidden = media?.kind !== "ocr" || capturePending || review || manual;
    part("calibration").dataset.editing = String(editing);
    part("guidance").hidden = !editing;
    part("advanced").hidden = !editing;
    if (editing) {
      const status = calibrated() ? l("readyRegions") : ["player_lp", "opponent_lp"].map(key =>
        `${l(key)} · ${l(coordinatesValid(rects[key]) ? "marked" : "unmarked")}`).join(" / ");
      const regionStatus = dialog.querySelector("[data-tracker-region-status]");
      if (regionStatus.textContent !== status) regionStatus.textContent = status;
      action("mark-player").setAttribute("aria-pressed", String(selectedRegion() === "player_lp"));
      action("mark-opponent").setAttribute("aria-pressed", String(selectedRegion() === "opponent_lp"));
    }
    action("choose").hidden = Boolean(media) || !captureAvailable();
    action("choose").disabled = commandBusy || capturePending;
    action("stop").hidden = !media;
    action("correct").hidden = !media || editing || !scan;
    action("correct").disabled = commandBusy;
    part("start-actions").hidden = !media || (scan && !editing);
    action("start").disabled = commandBusy || capturePending || !configured || !calibrated();
    action("start").textContent = l(active ? "resume" : "start");
    part("manual-entry").hidden = active || Boolean(media) || gameTracking;
    action("manual").disabled = commandBusy || capturePending || !configured;
    part("manual-help").hidden = !manual;
    part("result").hidden = !active;
    part("result").querySelector("summary").hidden = manual;
    part("events").hidden = !active || (manual && !current.events?.length);
    part("annotations").hidden = !active;
    const resultVersion = `${current.session_id}/${current.detected_result}/${native && current.reason === "source_ended"}`;
    if (active && resultKey !== resultVersion) {
      field("result").value = current.detected_result || "";
      part("result").open = manual || review || (native && current.reason === "source_ended");
      resultKey = resultVersion;
    }
    if (!active) resultKey = null;
    action("finish").disabled = commandBusy || !field("result").value;
    action("discard").disabled = commandBusy;
    action("return-capture").hidden = !manual;
    action("return-capture").disabled = commandBusy;
    updateAnnotation();
    updateEvents(dialog.querySelector("[data-tracker-events]"), active ? current.events : null, current.opponent);
    action("more").hidden = !action("more").dataset.before;
  }

  function updateOptions() {
    if (!local || !dialog?.open || !options) return;
    const mode = field("mode").value;
    const reverse = mode === "campaign_reverse";
    const challenge = mode === "challenge";
    const context = field("context");
    const deck = field("deck");
    const contexts = challenge ? options.challenges.map(item => [item.id, item.name]) : options.episodes.map(item => {
      const opponent = reverse ? item.reverse_opponent : item.normal_opponent;
      return [`${item.series}/${item.slot}`, `${item.series_name} · ${item.name}${opponent ? " · " + opponent : ""}`];
    });
    const selectedContext = context.value;
    context.innerHTML = optionList(contexts);
    if (contexts.some(([id]) => String(id) === selectedContext)) context.value = selectedContext;
    context.disabled = !contexts.length;
    dialog.querySelector("[data-tracker-context-label]").textContent = l(challenge ? "opponent" : "episode");
    const episode = challenge ? null : options.episodes.find(item => `${item.series}/${item.slot}` === context.value);
    const decks = options.decks.map(item => [item.id, item.name || item.id]);
    if (episode?.[reverse ? "reverse_story" : "normal_story"]) decks.unshift(["story", l("story")]);
    const selectedDeck = deck.value;
    deck.innerHTML = optionList(decks);
    if (decks.some(([id]) => id === selectedDeck)) deck.value = selectedDeck;
    deck.disabled = !decks.length;
    updateDialog();
  }

  async function loadOptions() {
    const order = ++optionsRequest;
    try {
      const response = await request("/options");
      if (order !== optionsRequest) return;
      options = response;
      updateOptions();
      maybeStartCapture();
    } catch (error) {
      if (order === optionsRequest) showMessage(error.message);
    }
  }

  function openDialog() {
    if (dialog?.open) return;
    if (!dialog) {
      dialog = document.createElement("dialog");
      dialog.className = "duel-tracker-dialog";
      dialog.setAttribute("aria-labelledby", "duel-tracker-title");
      document.body.append(dialog);
      dialog.addEventListener("click", onAction);
      dialog.addEventListener("cancel", event => {
        if (!local || (!current.manual_mode && !interruptibleCapture())) return;
        event.preventDefault();
        if (current.manual_mode) void cancelManual(true);
        else closeTracker();
      });
      dialog.addEventListener("close", () => {
        if (!dialog.open && interruptibleCapture()) void stopCapture("source_ended");
      });
      dialog.addEventListener("change", event => {
        const name = event.target.dataset.trackerField;
        if (name === "mode") field("context").value = "";
        if (name === "mode" || name === "context") updateOptions();
        if (name === "region") drawRegions();
        if (name === "result") updateDialog();
        if (name?.startsWith("annotation-")) updateAnnotation();
      });
      dialog.addEventListener("input", event => {
        if (event.target.dataset.trackerField?.startsWith("annotation-")) updateAnnotation();
      });
      dialog.addEventListener("submit", event => {
        if (!event.target.matches(".duel-tracker-annotation")) return;
        event.preventDefault();
        if (!action("annotate").disabled) void annotate();
      });
      dialog.addEventListener("toggle", event => {
        if (event.target === part("journal") && event.target.open && !journalLoaded) void loadJournal();
        if (event.target.open && recordedEvents.has(event.target)) {
          const { events, opponent } = recordedEvents.get(event.target);
          updateEvents(event.target.querySelector("[data-tracker-recorded-events]"), events, opponent, true);
          recordedEvents.delete(event.target);
        }
      }, true);
    }
    dialog.innerHTML = dialogHtml();
    resultKey = null;
    dialog.showModal();
    journalLoaded = false;
    if (local) {
      configureOverlay(dialog.querySelector("[data-tracker-overlay]"));
      if (media) preview();
      if (options) updateOptions();
      void loadOptions();
    }
    updateDialog();
    void poll();
  }

  const cardName = data => typeof data === "string" ? data : data?.name || "";
  const sideName = (side, opponent) => side === "opponent" ? opponent || l(side) : l(side);

  function fieldEventText(event) {
    const en = lang() === "en";
    const position = event.position && l("position_" + event.position).toLocaleLowerCase(lang());
    if (event.kind === "position_change" && position) return en ? `Observed in ${position} position` : `Posição observada: ${position}`;
    if (event.value === "empty") return en ? "The zone became empty" : "A zona ficou vazia";
    if (event.value === "face_down") return event.previous === "empty"
      ? en ? "A face-down card appeared" : "Apareceu uma carta com a face para baixo"
      : en ? "Face-down card" : "Carta com a face para baixo";
    if (event.value === "face_up") return position
      ? en ? `Face-up card in ${position} position` : `Carta revelada em posição de ${position}`
      : en ? "Face-up card" : "Carta com a face para cima";
    return en ? "Occupied zone" : "Zona ocupada";
  }

  function eventText(event, opponent) {
    const en = lang() === "en";
    const side = event.side && sideName(event.side, opponent);
    const card = cardName(event.card);
    switch (event.kind) {
      case "zone_change":
      case "position_change": return `${l(event.zone)} · ${event.slot} · ${fieldEventText(event)}`;
      case "start": return l("eventStart");
      case "set_card": return en ? `${side} set a face-down card` : `${side} baixou uma carta com a face para baixo`;
      case "summon": {
        const position = l("position_" + event.position).toLocaleLowerCase(lang());
        return en ? `${side} summoned ${card} in ${position} position` : `${side} invocou ${card} em posição de ${position}`;
      }
      case "attack": {
        const target = cardName(event.target) || l("directAttack");
        return en ? `${side} attacked with ${card} → ${target}` : `${side} atacou com ${card} → ${target}`;
      }
      case "destroy": return en ? `${side} · ${card} was destroyed` : `${side} · ${card} foi destruída`;
      case "activate": return en ? `${side} activated ${card}` : `${side} ativou ${card}`;
      case "revive": return en ? `${side} · ${card} returned from the Graveyard` : `${side} · ${card} voltou do cemitério`;
      case "revealed_card": return `${en ? "Card shown" : "Carta em destaque"} · ${cardName(event.value)}`;
      default: {
        const value = event.kind === "turn_owner" ? sideName(event.value, opponent) : displayValue(event.value);
        const delta = Number.isFinite(event.delta) ? ` (${event.delta > 0 ? "+" : ""}${event.delta.toLocaleString(lang())})` : "";
        return [l(event.kind), side, event.value == null ? "" : value + delta].filter(Boolean).join(" · ");
      }
    }
  }

  function renderEvent(event, opponent) {
    const clock = event.at && new Date(event.at).toLocaleTimeString(lang());
    const source = labels[event.source] ? l(event.source) : null;
    const hasLP = [event.lp?.player, event.lp?.opponent].some(Number.isFinite);
    const lp = hasLP ? `${l("player_lp")} ${displayValue(event.lp.player)} · ${l("opponent_lp")} ${displayValue(event.lp.opponent)}` : "";
    return `<li data-source="${safe(event.source)}"><span class="duel-tracker-event-text">${safe(eventText(event, opponent))}</span>
      <span class="duel-tracker-event-meta">${clock ? `<time datetime="${safe(event.at)}">${safe(clock)}</time>` : ""}
        ${source ? `<small>${safe(source)}</small>` : ""}${lp ? `<small class="duel-tracker-event-lp">${safe(lp)}</small>` : ""}</span></li>`;
  }

  function renderEvents(events, opponent, persist) {
    if (!events?.length) return `<p>${safe(l(persist ? "unknown" : "noEvents"))}</p>`;
    const groups = new Map();
    let turn = null;
    const ordered = events.slice().sort((first, second) => (Date.parse(first.at) || 0) - (Date.parse(second.at) || 0));
    for (const event of ordered) {
      turn = Object.hasOwn(event, "turn") ? event.turn : event.kind === "turn" ? event.value : turn;
      const group = groups.get(turn) || { turn, owner: null, events: [] };
      group.owner = event.turn_owner ?? (event.kind === "turn_owner" ? event.value : group.owner);
      if (event.kind !== "turn" && event.kind !== "turn_owner") group.events.push(event);
      groups.set(turn, group);
    }
    const turns = Array.from(groups.values()).reverse();
    const renderTurn = group => `<section class="duel-tracker-turn">
      <h4>${safe(group.turn == null ? l("noTurn") : `${l("turn")} ${displayValue(group.turn)}`)}
        ${group.owner ? `<small>${safe(sideName(group.owner, opponent))}</small>` : ""}</h4>
      <ol class="duel-tracker-event-list">${group.events.map(event => renderEvent(event, opponent)).join("")}</ol></section>`;
    const latest = (persist ? turns : turns.slice(0, 2)).map(renderTurn).join("");
    const earlier = !persist && turns.length > 2
      ? `<details class="duel-tracker-earlier"><summary>${safe(l("earlierTurns"))}</summary>${turns.slice(2).map(renderTurn).join("")}</details>` : "";
    return latest + earlier + (persist ? `<p>${safe(l("damage"))}</p>` : "");
  }

  function updateEvents(element, events, opponent, persist = false) {
    const open = element.querySelector(".duel-tracker-earlier")?.open;
    const markup = renderEvents(events, opponent, persist);
    if (eventMarkup.get(element) === markup) return;
    eventMarkup.set(element, markup);
    element.innerHTML = markup;
    if (open) {
      const earlier = element.querySelector(".duel-tracker-earlier");
      if (earlier) earlier.open = true;
    }
  }

  async function loadJournal(before) {
    const target = dialog.querySelector("[data-tracker-journal]");
    const button = action("more");
    button.disabled = true;
    if (!before) target.textContent = l("loading");
    try {
      const data = await request(`/journal${before ? "?before=" + encodeURIComponent(before) : ""}`);
      if (!target.isConnected) return;
      const template = document.createElement("template");
      template.innerHTML = data.items.map(duel => {
        const date = new Date(duel.finished_at).toLocaleString(lang());
        return `<details data-tracker-recorded-duel><summary>${safe(l(duel.result))} · ${safe(l(duel.mode))}${duel.opponent ? " · " + safe(duel.opponent) : ""}</summary>
          <p>${safe(date)} · ${safe(l(duel.result_source === "ocr_confirmed" ? "ocr" : "verified"))}</p>
          ${duel.deck_name ? `<p>${safe(duel.deck_name)} · ${safe(l("version"))} ${safe(duel.deck_version.slice(0, 10))}</p>` : ""}
          <div data-tracker-recorded-events></div></details>`;
      }).join("");
      template.content.querySelectorAll("[data-tracker-recorded-duel]").forEach((entry, index) => recordedEvents.set(entry, data.items[index]));
      if (!before) target.innerHTML = data.items.length ? "" : `<p>${safe(l("empty"))}</p>`;
      target.append(template.content);
      button.dataset.before = data.next_before || "";
      button.hidden = !data.next_before;
      journalLoaded = true;
    } catch (error) {
      if (before) showMessage(error.message);
      else target.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }

  function preview() {
    const video = dialog?.querySelector("[data-tracker-part=calibration] video");
    if (video) {
      video.srcObject = media?.kind === "ocr" ? media.stream : null;
      if (video.srcObject) void video.play().catch(() => {});
    }
    drawRegions();
  }

  function banner() {
    if (!captureBanner) {
      captureBanner = document.createElement("div");
      captureBanner.className = "duel-tracker-banner";
      captureBanner.addEventListener("click", onAction);
      document.body.append(captureBanner);
    }
    captureBanner.hidden = !media;
    captureBanner.innerHTML = media ? `<span>${safe(l("capturing"))}</span>${control("open", "details")}${control("stop")}` : "";
  }

  function maybeStartCapture() {
    if (!autoStartSource || media !== autoStartSource || capturePending || commandBusy || !dialog?.open
      || !current.profile || options?.profile !== current.profile || current.manual_mode || current.status === "review") return;
    autoStartSource = null;
    void startDuel(true);
  }

  async function chooseWindow(kind = "ocr") {
    if (!dialog?.open || !captureAvailable() || media || capturePending || commandBusy || current.manual_mode) return;
    const sessionId = current.session_id;
    if (kind === "board" && (!sessionId || !nativeBoardActive())) return;
    const attempt = ++captureAttempt;
    const currentAttempt = () => attempt === captureAttempt && dialog.open &&
      (kind !== "board" || (current.session_id === sessionId && nativeBoardActive()));
    capturePending = true;
    showMessage();
    updateDialog();
    let stream, playbackTimeout;
    try {
      stream = await navigator.mediaDevices.getDisplayMedia({
        video: { displaySurface: "window", frameRate: 5 }, audio: false,
        monitorTypeSurfaces: "exclude", surfaceSwitching: "exclude", selfBrowserSurface: "exclude",
      });
      if (!currentAttempt()) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      const track = stream.getVideoTracks()[0];
      if (track?.getSettings().displaySurface !== "window") throw new Error(l("windowOnly"));
      const video = document.createElement("video");
      video.muted = true;
      video.playsInline = true;
      video.srcObject = stream;
      video.className = "duel-tracker-source";
      video.setAttribute("aria-hidden", "true");
      document.body.append(video);
      media = { stream, video, track, canvas: document.createElement("canvas"), kind, sessionId };
      track.addEventListener("ended", () => { if (media?.track === track) void stopCapture("source_ended"); }, { once: true });
      await Promise.race([
        video.play(),
        new Promise((_, reject) => {
          playbackTimeout = setTimeout(() => reject(new Error(l("captureFailed"))), 10000);
        }),
      ]);
      if (!currentAttempt() || media?.track !== track) return;
      captureRatio = video.videoWidth / video.videoHeight;
      if (!Number.isFinite(captureRatio) || captureRatio === 0) throw new Error(l("captureFailed"));
      if (kind === "board") {
        if (!boardAspect(captureRatio)) throw new Error(l("boardAspect"));
        lastVideoTime = -1;
        const source = media;
        captureTimer = setTimeout(() => void sample(source), 0);
      } else {
        rects = loadRects();
        correcting = !calibrated();
        if (correcting) field("region").value = coordinatesValid(rects.player_lp) ? "opponent_lp" : "player_lp";
        if (!correcting) autoStartSource = media;
        preview();
      }
      banner();
      renderDashboard();
      showMessage();
    } catch (error) {
      stream?.getTracks().forEach(track => track.stop());
      if (!currentAttempt()) return;
      if (media && media.stream === stream) stopMedia();
      const reasons = { NotAllowedError: "captureDenied", SecurityError: "capturePolicy",
        TypeError: "capturePolicy", InvalidStateError: "capturePolicy" };
      showMessage([l("windowOnly"), l("boardAspect")].includes(error.message) ? error.message : l(reasons[error.name] || "captureFailed"));
      updateDialog();
    } finally {
      clearTimeout(playbackTimeout);
      if (attempt === captureAttempt) {
        capturePending = false;
        updateDialog();
        maybeStartCapture();
      }
    }
  }

  function stopMedia() {
    captureAttempt++;
    capturePending = false;
    autoStartSource = null;
    correcting = false;
    drag = null;
    clearTimeout(captureTimer);
    if (!media) return;
    const { stream, video } = media;
    media = null;
    stream.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    video.remove();
    preview();
    banner();
  }

  function interruptibleCapture() {
    return capturePending || Boolean(media?.kind === "ocr" && (!current.scan_enabled || correcting));
  }

  function closeTracker() {
    if (interruptibleCapture()) void stopCapture("source_ended");
    dialog.close();
  }

  async function stopCapture(reason = "manual") {
    stopMedia();
    updateDialog();
    renderDashboard();
    if (current.scan_enabled && current.session_id) {
      const order = ++trackRequest;
      try {
        updateState(await request("/pause", { ...commandBody(), reason }), order);
      } catch (error) {
        showMessage(error.message);
      }
    }
  }

  const selectedRegion = () => field("region")?.value || keys[0];

  function drawRegions() {
    const layer = dialog?.querySelector("[data-tracker-overlay]");
    if (!layer || !media) return;
    const selected = selectedRegion();
    layer.replaceChildren(...keys.flatMap(key => {
      const bounds = key === selected && drag?.rect ? drag.rect : rects[key];
      if (!bounds) return [];
      const box = document.createElement("span");
      box.className = "duel-tracker-region";
      box.dataset.selected = String(key === selected);
      box.textContent = l(key);
      ["left", "top", "width", "height"].forEach((property, index) => { box.style[property] = `${bounds[index] * 100}%`; });
      return [box];
    }));
    geometry.forEach((key, index) => {
      const field = dialog.querySelector(`[data-tracker-coordinate="${key}"]`);
      field.value = rects[selected] ? Number((rects[selected][index] * 100).toFixed(2)) : "";
    });
    updateDialog();
  }

  function configureOverlay(layer) {
    const point = event => {
      const bounds = layer.getBoundingClientRect();
      return [(event.clientX - bounds.left) / bounds.width, (event.clientY - bounds.top) / bounds.height]
        .map(value => Math.min(1, Math.max(0, value)));
    };
    layer.addEventListener("pointerdown", event => {
      if (!editingRegions() || event.button !== 0 || !event.isPrimary) return;
      const [x, y] = point(event);
      drag = { x, y, pointerId: event.pointerId };
      layer.setPointerCapture(event.pointerId);
    });
    layer.addEventListener("pointermove", event => {
      if (drag?.pointerId !== event.pointerId) return;
      const [x, y] = point(event);
      drag.rect = [Math.min(x, drag.x), Math.min(y, drag.y), Math.abs(drag.x - x), Math.abs(drag.y - y)];
      drawRegions();
    });
    layer.addEventListener("pointerup", event => {
      if (drag?.pointerId !== event.pointerId) return;
      if (coordinatesValid(drag.rect)) {
        const region = selectedRegion();
        rects[region] = drag.rect;
        storeRects();
        if (region === "player_lp" && !coordinatesValid(rects.opponent_lp)) field("region").value = "opponent_lp";
      }
      drag = null;
      drawRegions();
    });
    layer.addEventListener("pointercancel", () => { drag = null; drawRegions(); });
  }

  function crop(source, rect) {
    const { video, canvas } = source;
    const [x, y, width, height] = rect.map((value, index) => value * (index % 2 ? video.videoHeight : video.videoWidth));
    let scale = Math.min(2, 920 / width, 255 / height);
    for (let attempt = 0; attempt < 3; attempt += 1) {
      canvas.width = Math.max(8, Math.round(width * scale));
      canvas.height = Math.max(8, Math.round(height * scale));
      canvas.getContext("2d", { alpha: false }).drawImage(video, x, y, width, height, 0, 0, canvas.width, canvas.height);
      const encoded = canvas.toDataURL("image/png").split(",")[1];
      if (encoded?.length <= 360000) return encoded;
      scale *= 0.65;
    }
    return null;
  }

  const boardAspect = ratio => Math.abs(ratio / (16 / 9) - 1) <= .05;

  function boardFrame(source) {
    const { video, canvas } = source;
    const x = video.videoWidth / 1920;
    const y = video.videoHeight / 1080;
    canvas.width = 880;
    canvas.height = 675;
    const context = canvas.getContext("2d", { alpha: false });
    context.drawImage(video, 520 * x, 150 * y, 880 * x, 675 * y, 0, 0, 880, 675);
    context.fillStyle = "#000";
    context.fillRect(0, 0, 880, 15);
    const encoded = canvas.toDataURL("image/jpeg", .78).split(",")[1];
    return encoded?.length <= 400000 ? encoded : null;
  }

  const commandBody = () => ({ profile: current.profile, session_id: current.session_id });

  async function sampleHighlight(source) {
    if (source.highlightPending || performance.now() < (source.highlightRetry || 0)) return;
    const { video, canvas } = source;
    const x = video.videoWidth / 1920;
    const y = video.videoHeight / 1080;
    canvas.width = 382;
    canvas.height = 55;
    canvas.getContext("2d", { alpha: false }).drawImage(video, 8 * x, 541 * y, 382 * x, 55 * y, 0, 0, 382, 55);
    const highlight = canvas.toDataURL("image/png").split(",")[1];
    if (!highlight || highlight.length > 80000) return;
    source.highlightPending = true;
    try {
      // The regular tracker poll receives recognized events without delaying field readings.
      await request("/observe-highlight", { ...commandBody(), highlight, language: lang() });
    } catch {
      source.highlightRetry = performance.now() + 10_000;
    } finally {
      source.highlightPending = false;
    }
  }

  async function sample(source) {
    const board = source.kind === "board";
    const scanning = () => media === source && (board ? nativeBoardActive() && current.session_id === source.sessionId : current.scan_enabled && !correcting);
    if (!scanning()) return;
    const video = source.video;
    const next = () => { if (scanning()) captureTimer = setTimeout(() => void sample(source), 750); };
    if (source.track.getSettings().displaySurface !== "window") return stopCapture("source_ended");
    if (board && video.videoWidth && !boardAspect(video.videoWidth / video.videoHeight)) {
      showMessage(l("boardAspect"));
      return stopCapture("source_changed");
    }
    if (video.videoWidth && Math.abs(video.videoWidth / video.videoHeight / captureRatio - 1) > 0.025) return stopCapture("source_changed");
    if (source.track.muted || video.readyState < 2 || video.currentTime === lastVideoTime || commandBusy) return next();
    lastVideoTime = video.currentTime;
    let body;
    if (board) {
      const frame = boardFrame(source);
      if (!frame) return next();
      body = { frame };
    } else {
      const regions = Object.fromEntries(Object.entries(rects).map(([key, rect]) => [key, crop(source, rect)]).filter(([, data]) => data));
      if (!regions.player_lp || !regions.opponent_lp) return next();
      body = { language: lang(), regions };
    }
    const order = ++trackRequest;
    try {
      const response = request(board ? "/observe-board" : "/observe", { ...commandBody(), ...body });
      if (board) void sampleHighlight(source);
      const state = await response;
      if (media === source) updateState(state, order);
    } catch (error) {
      showMessage(error.message);
      await poll();
    } finally {
      next();
    }
  }

  async function runCommand(callback) {
    if (commandBusy) return;
    commandBusy = true;
    showMessage();
    updateDialog();
    try {
      await callback();
    } catch (error) {
      showMessage(error.message);
    } finally {
      commandBusy = false;
      updateDialog();
    }
  }

  function startDuel(capture) {
    return runCommand(async () => {
      if (!options || options.profile !== current.profile || (capture && (!media || !calibrated()))) return;
      const order = ++trackRequest;
      const source = media;
      if (current.session_id) {
        updateState(await request("/resume", commandBody()), order);
      } else {
        const mode = field("mode").value;
        const context = field("context").value;
        const body = { profile: options.profile, mode, capture, deck: field("deck").value || null };
        if (context && mode === "challenge") body.opponent_id = Number(context);
        else if (context) [body.series, body.slot] = context.split("/").map(Number);
        updateState(await request("/start", body), order);
      }
      if (!capture) stopMedia();
      else if (media !== source) await stopCapture("source_ended");
      else {
        correcting = false;
        lastVideoTime = -1;
        captureTimer = setTimeout(() => void sample(source), 0);
      }
    });
  }

  async function cancelManual(close) {
    if (!current.manual_mode) return;
    await runCommand(async () => {
      const order = ++trackRequest;
      const next = await request("/discard", commandBody());
      updateState(next, order);
      if (close) dialog.close();
    });
    if (!close && current.status === "idle") (captureAvailable() ? action("choose") : action("manual"))?.focus();
  }

  function selectRegion(region) {
    field("region").value = region;
    drawRegions();
  }

  function finishDuel(discard) {
    if (discard && !window.confirm(l("discardQuestion"))) return;
    return runCommand(async () => {
      const order = ++trackRequest;
      if (discard) updateState(await request("/discard", commandBody()), order);
      else {
        const profile = current.profile;
        const game_tracking = current.game_tracking;
        await request("/finish", { ...commandBody(), result: field("result").value });
        updateState({ status: "idle", profile, game_tracking }, order);
        window.dispatchEvent(new Event("millennium:duel-journal-changed"));
        showMessage(l("saved"));
        part("journal").open = true;
        void loadJournal();
      }
      stopMedia();
      renderDashboard();
    });
  }

  function annotate() {
    return runCommand(async () => {
      const order = ++trackRequest;
      updateState(await request("/annotate", { ...commandBody(), ...annotationBody() }), order);
      ["card", "target", "text"].forEach(name => { field("annotation-" + name).value = ""; });
    });
  }

  function onAction(event) {
    const button = event.target.closest("[data-tracker-action]");
    if (!button || button.disabled) return;
    switch (button.dataset.trackerAction) {
      case "open": openDialog(); break;
      case "close": closeTracker(); break;
      case "game-start":
      case "game-stop":
        void runCommand(async () => {
          const order = ++trackRequest;
          const enabled = button.dataset.trackerAction === "game-start";
          updateState(await request("/game-track", { profile: current.profile, enabled }), order);
        });
        break;
      case "choose": void chooseWindow(); break;
      case "board-start": void chooseWindow("board"); break;
      case "board-stop": void stopCapture(); break;
      case "stop": void stopCapture(); break;
      case "start": void startDuel(true); break;
      case "correct":
        correcting = true;
        clearTimeout(captureTimer);
        selectRegion("player_lp");
        action("mark-player").focus();
        break;
      case "mark-player": selectRegion("player_lp"); break;
      case "mark-opponent": selectRegion("opponent_lp"); break;
      case "manual": void startDuel(false); break;
      case "cancel-manual": void cancelManual(true); break;
      case "return-capture": void cancelManual(false); break;
      case "finish": void finishDuel(false); break;
      case "discard": void finishDuel(true); break;
      case "use-highlighted":
        field("annotation-card").value = highlightedCard();
        field("annotation-card").focus();
        updateAnnotation();
        break;
      case "apply": {
        const bounds = geometry.map(key => dialog.querySelector(`[data-tracker-coordinate="${key}"]`).valueAsNumber / 100);
        if (coordinatesValid(bounds)) {
          rects[selectedRegion()] = bounds;
          storeRects();
          drawRegions();
        }
        break;
      }
      case "clear": delete rects[selectedRegion()]; storeRects(); drawRegions(); break;
      case "more": if (button.dataset.before) void loadJournal(button.dataset.before); break;
    }
  }

  function dashboard() {
    return `<section class="duel-tracker-panel panel" data-duel-tracker-panel hidden></section>`;
  }

  function hydrate(root) {
    dashboardHost = root.querySelector("[data-duel-tracker-panel]");
    if (!dashboardHost) return;
    dashboardMarkup = null;
    dashboardHost.addEventListener("click", onAction);
    renderDashboard();
    void poll();
  }

  async function mountSettings(root) {
    if (!local || root.querySelector("[data-duel-tracker-settings]")) return;
    const section = document.createElement("section");
    section.className = "panel duel-tracker-settings";
    section.setAttribute("data-duel-tracker-settings", "");
    section.innerHTML = `<div class="panel-head"><h2>${safe(l("title"))}</h2>${control("open")}</div>
      <p>${safe(l("privacy"))}</p>
      <label class="check"><input type="checkbox" data-tracker-pref="share_live" disabled> ${safe(l("share"))}</label>
      <label class="check"><input type="checkbox" data-tracker-pref="gallery" disabled> ${safe(l("gallery"))}</label>
      <p data-tracker-settings-message role="status" hidden></p>`;
    root.append(section);
    section.addEventListener("click", onAction);
    const inputs = [...section.querySelectorAll("[data-tracker-pref]")];
    const feedback = section.querySelector("[data-tracker-settings-message]");
    const original = {};
    const set = values => {
      Object.assign(original, values);
      inputs.forEach(input => { input.checked = original[input.dataset.trackerPref]; input.disabled = false; });
    };
    try {
      const data = await request("/options");
      if (!section.isConnected) return;
      options = data;
      set(data.preferences);
      section.addEventListener("change", async event => {
        if (!event.target.dataset.trackerPref) return;
        const updated = Object.fromEntries(inputs.map(input => [input.dataset.trackerPref, input.checked]));
        inputs.forEach(input => { input.disabled = true; });
        feedback.hidden = true;
        try {
          const values = await request("/preferences", { profile: data.profile, ...updated }, "PUT");
          set(values);
        } catch (error) {
          set(original);
          feedback.textContent = error.message;
          feedback.hidden = false;
        }
      });
    } catch (error) {
      feedback.hidden = false;
      feedback.textContent = error.message;
    }
  }

  setInterval(() => void poll(), 1400);
  window.addEventListener("pagehide", () => {
    if (!media) return;
    if (current.scan_enabled && current.session_id) {
      void fetch(api + "/pause", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...commandBody(), reason: "source_ended" }), keepalive: true }).catch(() => {});
    }
    stopMedia();
  });

  return { dashboard, hydrate, mountSettings };
})();
