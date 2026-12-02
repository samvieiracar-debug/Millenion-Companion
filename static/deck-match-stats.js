"use strict";

window.DeckMatchStats = (() => {
  const prefix = "/api/duel-tracker";
  const resultKeys = ["win", "loss", "draw", "abandoned"];
  const modes = ["campaign", "campaign_normal", "campaign_reverse", "challenge"];
  const strings = {
    deckStats: ["Estatísticas por baralho", "Deck statistics"],
    matches: ["Histórico de partidas", "Match history"],
    deck: ["Baralho", "Deck"], allDecks: ["Todos os baralhos", "All decks"],
    version: ["Versão", "Version"], allVersions: ["Todas as versões", "All versions"],
    mode: ["Modo", "Mode"], allModes: ["Todos os modos", "All modes"],
    result: ["Resultado", "Result"], allResults: ["Todos os resultados", "All results"],
    rate: ["Taxa de vitória", "Win rate"], played: ["Partidas registradas", "Recorded matches"],
    wins: ["Vitórias", "Wins"], losses: ["Derrotas", "Losses"],
    draws: ["Empates", "Draws"], abandons: ["Abandonos", "Abandoned"],
    win: ["Vitória", "Win"], loss: ["Derrota", "Loss"], draw: ["Empate", "Draw"],
    abandoned: ["Abandono", "Abandoned"],
    basis: ["Resultados vinculados no diário de duelos. A taxa de vitória considera vitórias, derrotas e empates.",
      "Results linked in the duel journal. Win rate uses wins, losses and draws."],
    emptyStats: ["As partidas aparecem aqui depois de serem vinculadas a um baralho.",
      "Matches appear here after being linked to a deck."],
    emptySelection: ["Nenhuma partida registrada para esta seleção.", "No matches recorded for this selection."],
    emptyMatches: ["As partidas registradas pelo tracker aparecem aqui.", "Matches recorded by the tracker appear here."],
    localMatches: ["Abra o Histórico no computador que executa o Companion para consultar os detalhes das partidas.",
      "Open History on the computer running Companion to view match details."],
    loading: ["Carregando…", "Loading…"], refresh: ["Atualizar", "Refresh"],
    retry: ["Tentar novamente", "Try again"], more: ["Carregar partidas anteriores", "Load older matches"],
    loadError: ["Não foi possível carregar os dados. Tente novamente.", "Could not load the data. Try again."],
    unnamedDeck: ["Baralho", "Deck"], pending: ["Baralho a definir", "Deck to be assigned"],
    historyDeck: ["Versão registrada no diário", "Version recorded in the journal"],
    storyDeck: ["Baralho da história do episódio", "Episode story deck"],
    deckStatsLink: ["Ver estatísticas do baralho", "View deck statistics"], source: ["Identificação do baralho", "Deck identification"],
    chooseDeck: ["Definir baralho", "Assign deck"], changeDeck: ["Alterar baralho", "Change deck"],
    selectDeck: ["Selecione o baralho usado", "Choose the deck used"],
    saveDeck: ["Salvar vínculo", "Save assignment"], unlink: ["Sem baralho vinculado", "No linked deck"],
    deckHelp: ["O vínculo usa a composição atual do baralho escolhido.", "The assignment uses the selected deck’s current composition."],
    assigned: ["Baralho vinculado à partida.", "Deck linked to the match."],
    unlinked: ["Vínculo removido.", "Assignment removed."],
    saveError: ["Não foi possível salvar o vínculo.", "Could not save the assignment."],
    profileChanged: ["O perfil mudou. Atualize as partidas antes de salvar.", "The profile changed. Refresh the matches before saving."],
    timeline: ["Linha do tempo do duelo", "Duel timeline"], programLogs: ["Logs do programa durante o duelo", "Program logs during this duel"],
    logDescription: ["Detalhes do log", "Log details"], info: ["Informação", "Information"],
    debug: ["Depuração", "Debug"], warning: ["Aviso", "Warning"], error: ["Erro", "Error"],
    noEvents: ["O diário guardou o resultado desta partida.", "The journal recorded the result for this match."],
    nativeReplay: ["Abrir replay nativo", "Open native replay"],
    campaign: ["Campanha", "Campaign"], campaign_normal: ["Campanha normal", "Story campaign"],
    campaign_reverse: ["Campanha reversa", "Reverse campaign"], challenge: ["Desafio offline", "Offline challenge"],
    opponent: ["Oponente", "Opponent"], player: ["Você", "You"], episode: ["Episódio", "Episode"],
    date: ["Data", "Date"], noTurn: ["Sem identificação de turno", "Turn not identified"], turn: ["Turno", "Turn"],
    game_native: ["Leitura do jogo", "Game reading"], game: ["Leitura do jogo", "Game reading"],
    native: ["Leitura do jogo", "Game reading"], window_ocr: ["Leitura do HUD", "HUD reading"],
    board_vision: ["Visão do campo", "Field vision"], user_observed: ["Anotação do diário", "Journal annotation"],
    card_panel: ["Carta na tela", "On-screen card"], user_selected: ["Escolhido no tracker", "Selected in tracker"],
    user_assigned: ["Vinculado no histórico", "Assigned in history"], manual: ["Vinculado no histórico", "Assigned in history"],
    legacy: ["Registro por composição", "Recorded by composition"], ocr_confirmed: ["Resultado confirmado por OCR", "OCR-confirmed result"],
    user_confirmed: ["Resultado confirmado pelo jogador", "Player-confirmed result"],
    damage_dealt: ["Dano causado", "Damage dealt"], damage_taken: ["Dano recebido", "Damage taken"],
    maximum_damage: ["Maior dano", "Maximum damage"],
    start: ["Início da leitura do duelo", "Duel reading started"], turn_owner: ["Dono do turno", "Turn owner"],
    player_lp: ["Seus LP", "Your LP"], opponent_lp: ["LP do oponente", "Opponent LP"],
    position_change: ["Mudança de posição", "Position change"], zone_change: ["Mudança no campo", "Field change"],
    player_monsters: ["Seus monstros", "Your monsters"], opponent_monsters: ["Monstros do oponente", "Opponent monsters"],
    player_spells: ["Suas magias e armadilhas", "Your spells and traps"],
    opponent_spells: ["Magias e armadilhas do oponente", "Opponent spells and traps"], extra: ["Zonas extras", "Extra zones"],
    empty: ["Vazia", "Empty"], face_down: ["Face para baixo", "Face down"], face_up: ["Face para cima", "Face up"],
    occupied: ["Ocupada", "Occupied"], unknown: ["Indisponível", "Unavailable"],
    revealed_card: ["Carta revelada", "Revealed card"], summon: ["Invocação", "Summon"],
    set_card: ["Carta baixada", "Set card"], attack: ["Ataque", "Attack"], destroy: ["Carta destruída", "Card destroyed"],
    activate: ["Ativação", "Activation"], revive: ["Carta trazida do cemitério", "Card returned from the Graveyard"],
    effect: ["Efeito observado", "Observed effect"], defense: ["Defesa", "Defense"],
    direct: ["Ataque direto", "Direct attack"], position_attack: ["Ataque", "Attack"], position_defense: ["Defesa", "Defense"],
  };

  async function request(path, { body, ...options } = {}) {
    const response = await fetch(path, { ...options,
      ...(body ? { body: JSON.stringify(body), headers: { "Content-Type": "application/json" } } : {}) });
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
  }

  function node(tag, value, className) {
    const element = document.createElement(tag);
    if (value != null) element.textContent = value;
    if (className) element.className = className;
    return element;
  }

  function link(label, path) {
    const anchor = node("a", label, "button small");
    anchor.href = path;
    return anchor;
  }

  function button(label, className = "button small") {
    const element = node("button", label, className);
    element.type = "button";
    return element;
  }

  function filterField(title) {
    const label = node("label", null, "deck-match-filter");
    const select = node("select");
    label.append(node("span", title), select);
    return { label, select };
  }

  function setOptions(select, first, options, selected) {
    select.replaceChildren(new Option(first, ""), ...options.map(([key, label]) => new Option(label, key)));
    if (options.some(([key]) => key === selected)) select.value = selected;
  }

  const deckRoute = (key, version) =>
    `#stats/decks/${encodeURIComponent(key)}${version ? `?version=${encodeURIComponent(version)}` : ""}`;
  const identity = row => row.deck_key || `legacy:${row.deck_version}`;
  const tallyKeys = ["played", "wins", "losses", "draws", "abandoned"];
  const counts = value => Number.isFinite(value) && value >= 0 ? value : 0;

  function totals(records) {
    const result = Object.fromEntries(tallyKeys.map(key => [key, 0]));
    for (const row of records) for (const key of tallyKeys) result[key] += counts(row[key]);
    const concluded = result.wins + result.losses + result.draws;
    return { ...result, win_rate: concluded ? 100 * result.wins / concluded : null };
  }

  function viewText(lang) {
    const en = String(lang ?? "pt").toLowerCase().startsWith("en");
    const locale = en ? "en-US" : "pt-BR";
    const fallback = value => String(value ?? "").replaceAll("_", " ");
    const t = value => Object.hasOwn(strings, value) ? strings[value][+en] : fallback(value);
    const number = new Intl.NumberFormat(locale);
    const percent = new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 1 });
    const dateFormat = new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" });
    const timeFormat = new Intl.DateTimeFormat(locale, { timeStyle: "medium" });
    return {
      t, locale, number,
      rate: value => Number.isFinite(value) ? percent.format(value / 100) : "—",
      date: (value, onlyTime = false) => Number.isFinite(Date.parse(value))
        ? (onlyTime ? timeFormat : dateFormat).format(new Date(value)) : "",
    };
  }

  function sectionFor(element, title, art) {
    const section = node("section", null, "panel deck-match-panel");
    const header = node("header", null, "deck-match-heading");
    const icon = node("img");
    icon.src = `${companionAssetRoot}art/${art}.webp`;
    icon.alt = "";
    icon.width = icon.height = 34;
    header.append(icon, node("h2", title));
    section.append(header);
    element.replaceChildren(section);
    return { section, header };
  }

  function statusLine(section) {
    const status = node("p", null, "deck-match-status");
    status.setAttribute("role", "status");
    section.append(status);
    return status;
  }

  function metricList(row, view, compact = false) {
    const { t, number, rate } = view;
    const list = node("dl", null, compact ? "deck-match-metrics compact" : "deck-match-metrics");
    const metrics = [["rate", rate(row.win_rate)], ["played", number.format(counts(row.played))],
      ["wins", number.format(counts(row.wins))], ["losses", number.format(counts(row.losses))],
      ["draws", number.format(counts(row.draws))], ["abandons", number.format(counts(row.abandoned))]];
    for (const [key, value] of metrics) {
      const metric = node("div", null, `deck-match-metric deck-match-metric--${key}`);
      metric.append(node("dt", t(key)), node("dd", value));
      list.append(metric);
    }
    return list;
  }

  function resultBar(row, view) {
    const all = totals([row]);
    if (!all.played) return null;
    const bar = node("div", null, "deck-match-result-bar");
    bar.setAttribute("aria-hidden", "true");
    for (const [key, count] of [[ "win", all.wins ], [ "loss", all.losses ], [ "draw", all.draws ], [ "abandoned", all.abandoned ]]) {
      if (!count) continue;
      const part = node("span", null, `deck-match-result--${key}`);
      part.style.flexGrow = count;
      part.title = `${view.t(key)} · ${view.number.format(count)}`;
      bar.append(part);
    }
    return bar;
  }

  function mountDecks(element, { api = request, lang, local = true, deckKey = "", deckVersion = "", deckName = "" } = {}) {
    const view = viewText(lang);
    const { t, locale } = view;
    const lifecycle = new AbortController();
    const { signal } = lifecycle;
    const { section, header } = sectionFor(element, t("deckStats"), "nav-stats");
    const refresh = button(t("refresh"));
    header.append(refresh);
    const form = node("div", null, "deck-match-filters");
    const decks = filterField(t("deck"));
    const versions = filterField(t("version"));
    const kind = filterField(t("mode"));
    form.append(decks.label, versions.label, kind.label);
    section.append(form);
    const status = statusLine(section);
    const summary = node("div", null, "deck-match-summary");
    const cards = node("div", null, "deck-match-stat-list");
    section.append(summary, cards, node("p", t("basis"), "deck-match-note"));
    if (local) section.append(link(t("matches"), "#history/matches"));
    let rows = [];
    let deckNames = new Map();
    let selected = deckKey;
    let version = deckVersion;
    let mode = "";
    let requested = false;

    function render() {
      const names = new Map(deckNames);
      if (deckKey && !names.has(deckKey)) names.set(deckKey, deckName || deckKey);
      for (const row of rows) names.set(identity(row), names.get(identity(row)) || row.deck_name || t("unnamedDeck"));
      const choices = [...names].sort((first, second) => first[1].localeCompare(second[1], locale));
      setOptions(decks.select, t("allDecks"), choices, selected);
      const base = rows.filter(row => !selected || identity(row) === selected);
      const versionsForDeck = !selected ? [] : [...new Set(base.map(row => row.deck_version))];
      versions.label.hidden = !selected || (versionsForDeck.length < 2 && !version);
      setOptions(versions.select, t("allVersions"), versionsForDeck.map(key => [key, key.slice(0, 10)]), version);
      const modesForDeck = [...new Set(base.flatMap(row => (row.by_mode || []).map(entry => entry.mode)))];
      kind.label.hidden = !modesForDeck.length && !mode;
      setOptions(kind.select, t("allModes"), modesForDeck.map(key => [key, t(key)]), mode);
      const visible = base.filter(row => !version || row.deck_version === version).map(row => {
        if (!mode) return row;
        const stats = row.by_mode?.find(item => item.mode === mode);
        return stats && { ...row, ...stats };
      }).filter(Boolean);
      status.textContent = visible.length ? "" : t(selected || mode || version ? "emptySelection" : "emptyStats");
      summary.replaceChildren();
      cards.replaceChildren();
      if (!visible.length) return;
      if (visible.length > 1) summary.append(metricList(totals(visible), view));
      for (const row of visible) {
        const card = node("article", null, "deck-match-stat-card");
        const metadata = node("div", null, "deck-match-tags");
        metadata.append(node("span", `${t("version")} ${row.deck_version.slice(0, 10)}`));
        if (!row.deck_key) metadata.append(node("span", t("historyDeck")));
        card.append(node("h3", names.get(identity(row)) || row.deck_name || t("unnamedDeck")), metadata);
        const bar = resultBar(row, view);
        if (bar) card.append(bar);
        card.append(metricList(row, view, true));
        cards.append(card);
      }
    }

    async function load() {
      if (requested || signal.aborted) return;
      requested = true;
      refresh.disabled = true;
      status.textContent = t("loading");
      try {
        const [report, options] = await Promise.all([
          api(prefix + "/statistics", { signal, cache: "no-store" }),
          local ? api(prefix + "/options", { signal, cache: "no-store" }).catch(() => null) : null,
        ]);
        if (signal.aborted) return;
        rows = (report?.by_deck || []).filter(row => typeof row?.deck_version === "string" && row.deck_version);
        deckNames = new Map((options?.decks || []).filter(deck => deck?.id && deck?.name).map(deck => [deck.id, deck.name]));
        render();
        refresh.textContent = t("refresh");
      } catch {
        if (signal.aborted) return;
        status.textContent = t("loadError");
        refresh.textContent = t("retry");
      } finally {
        requested = false;
        if (!signal.aborted) refresh.disabled = false;
      }
    }

    refresh.addEventListener("click", load, { signal });
    decks.select.addEventListener("change", () => {
      selected = decks.select.value;
      version = mode = "";
      render();
    }, { signal });
    versions.select.addEventListener("change", () => { version = versions.select.value; render(); }, { signal });
    kind.select.addEventListener("change", () => { mode = kind.select.value; render(); }, { signal });
    void load();
    return { refresh: load, destroy: () => lifecycle.abort() };
  }

  function cardName(value) {
    if (typeof value === "string") return value;
    return typeof value?.name === "string" ? value.name : "";
  }

  function eventText(event, duel, view) {
    const { t, number } = view;
    const side = value => value === "opponent" ? duel.opponent || t("opponent") : t(value);
    const who = event.side && side(event.side);
    const card = cardName(event.card) || (event.kind === "revealed_card" ? cardName(event.value) : "");
    const target = cardName(event.target);
    if (event.kind === "zone_change" || event.kind === "position_change") {
      return [t(event.kind), t(event.zone), event.slot, t(event.value),
        event.position && t("position_" + event.position)].filter(Boolean).join(" · ");
    }
    if (event.kind === "attack") return [t("attack"), who, card && `${card} → ${target || t("direct")}`].filter(Boolean).join(" · ");
    const value = event.kind === "turn_owner" ? side(event.value)
      : Number.isFinite(event.value) ? number.format(event.value)
      : typeof event.value === "string" && !card ? t(event.value) : "";
    const delta = Number.isFinite(event.delta) ? ` (${event.delta > 0 ? "+" : ""}${number.format(event.delta)})` : "";
    return [t(event.kind), who, card || value + delta, event.position && t("position_" + event.position)].filter(Boolean).join(" · ");
  }

  function timeline(duel, view) {
    const { t, date, number } = view;
    const outer = node("section", null, "deck-match-timeline");
    const byTurn = new Map();
    let previousTurn = null;
    const events = Array.isArray(duel.events) ? duel.events : [];
    for (const event of events) {
      if (!event?.kind) continue;
      const current = Object.hasOwn(event, "turn") ? event.turn : event.kind === "turn" ? event.value : previousTurn;
      previousTurn = current;
      if (!byTurn.has(current)) byTurn.set(current, []);
      byTurn.get(current).push(event);
    }
    if (!byTurn.size) return null;
    outer.append(node("h4", t("timeline")));
    for (const [turn, group] of byTurn) {
      const block = node("div", null, "deck-match-turn");
      const entries = node("ol");
      block.append(node("h5", turn == null ? t("noTurn") : `${t("turn")} ${number.format(turn)}`), entries);
      for (const event of group) {
        const entry = node("li");
        const meta = node("div", null, "deck-match-event-meta");
        const time = date(event.at, true);
        if (time) {
          const stamp = node("time", time);
          stamp.dateTime = event.at;
          meta.append(stamp);
        }
        if (event.source) meta.append(node("span", t(event.source)));
        if (Number.isFinite(event.lp?.player) || Number.isFinite(event.lp?.opponent)) {
          const format = value => Number.isFinite(value) ? number.format(value) : "—";
          meta.append(node("span", `LP ${format(event.lp.player)} / ${format(event.lp.opponent)}`));
        }
        entry.append(node("span", eventText(event, duel, view)), meta);
        entries.append(entry);
      }
      outer.append(block);
    }
    return outer;
  }

  function programLogs(logs, view) {
    if (!Array.isArray(logs) || !logs.length) return null;
    const section = node("details", null, "deck-match-logs");
    const list = node("ol");
    for (const item of logs) {
      const message = typeof item === "string" ? item : item?.message;
      if (!message) continue;
      const time = view.date(item?.timestamp ?? item?.at, true);
      const entry = node("li", [time, item?.level && view.t(item.level), message].filter(Boolean).join(" · "));
      const fields = item?.details && typeof item.details === "object" ? Object.entries(item.details) : [];
      if (fields.length) {
        const detail = node("details");
        const facts = node("dl");
        for (const [key, value] of fields) {
          const fact = node("div");
          fact.append(node("dt", view.t(key)), node("dd", typeof value === "object" ? JSON.stringify(value) : String(value)));
          facts.append(fact);
        }
        detail.append(node("summary", view.t("logDescription")), facts);
        entry.append(detail);
      }
      list.append(entry);
    }
    if (!list.childElementCount) return null;
    section.append(node("summary", view.t("programLogs")), list);
    return section;
  }

  function replayHref(duel) {
    const replay = duel.replay?.url || duel.replay_url;
    const origin = duel.replay?.source || duel.replay_source;
    if (typeof replay !== "string" || origin !== "game_native") return null;
    try {
      const url = new URL(replay, location.origin);
      return url.origin === location.origin && url.pathname.startsWith("/api/") && !url.username && !url.password
        ? url.href : null;
    } catch {
      return null;
    }
  }

  function mountMatches(element, { api = request, lang, local = true } = {}) {
    const view = viewText(lang);
    const { t, date, number } = view;
    const lifecycle = new AbortController();
    const { signal } = lifecycle;
    const { section, header } = sectionFor(element, t("matches"), "nav-history");
    if (!local) {
      section.append(node("p", t("localMatches"), "deck-match-note"));
      return { destroy: () => lifecycle.abort() };
    }
    const refresh = button(t("refresh"));
    header.append(refresh);
    const form = node("div", null, "deck-match-filters");
    const decks = filterField(t("deck"));
    const kind = filterField(t("mode"));
    const outcomes = filterField(t("result"));
    form.append(decks.label, kind.label, outcomes.label);
    section.append(form);
    setOptions(decks.select, t("allDecks"), [["unassigned", t("unlink")]], "");
    setOptions(kind.select, t("allModes"), modes.map(mode => [mode, t(mode)]), "");
    setOptions(outcomes.select, t("allResults"), resultKeys.map(result => [result, t(result)]), "");
    const status = statusLine(section);
    const records = node("div", null, "deck-match-records");
    const more = button(t("more"));
    more.hidden = true;
    section.append(records, more);
    let before = null;
    let profile = null;
    let requested = false;
    let optionsRequest;
    const historicalDecks = new Map();

    function options() {
      if (!optionsRequest) optionsRequest = api(prefix + "/options", { signal, cache: "no-store" }).catch(error => {
        optionsRequest = null;
        throw error;
      });
      return optionsRequest;
    }

    async function loadDeckFilters() {
      try {
        const info = await options();
        if (signal.aborted || info.profile !== profile) return;
        const names = new Map(historicalDecks);
        for (const deck of info.decks || []) if (deck.id && deck.name) names.set(deck.id, deck.name);
        const choices = [...names].sort((first, second) => first[1].localeCompare(second[1], view.locale));
        setOptions(decks.select, t("allDecks"), [["unassigned", t("unlink")], ...choices], decks.select.value);
      } catch {
        // The journal and its other filters remain available independently of the catalog.
      }
    }

    function assignment(duel, record) {
      const details = node("details", null, "deck-match-assignment");
      const label = node("summary", t(duel.deck_key || duel.deck_version ? "changeDeck" : "chooseDeck"));
      const form = node("form");
      const field = filterField(t("deck"));
      const submit = button(t("saveDeck"), "button primary small");
      submit.type = "submit";
      const notice = node("p", null, "deck-match-status");
      notice.setAttribute("role", "status");
      field.select.required = true;
      submit.disabled = true;
      form.append(field.label, node("small", t("deckHelp"), "deck-match-note"), submit, notice);
      details.append(label, form);

      async function listDecks() {
        if (!details.open) return;
        submit.disabled = field.select.disabled = true;
        notice.textContent = t("loading");
        try {
          const info = await options();
          if (signal.aborted || !details.isConnected) return;
          if (info.profile !== profile) {
            notice.textContent = t("profileChanged");
            return;
          }
          const choices = (info.decks || []).map(deck => [deck.id, deck.name]);
          const episode = (info.episodes || []).find(item => item.series === duel.series && item.slot === duel.slot);
          if ((duel.mode === "campaign_normal" && episode?.normal_story)
              || (duel.mode === "campaign_reverse" && episode?.reverse_story)) {
            choices.unshift(["story", t("storyDeck")]);
          }
          if (duel.deck_key || duel.deck_version) choices.push(["unlink", t("unlink")]);
          setOptions(field.select, t("selectDeck"), choices, "");
          submit.disabled = field.select.disabled = choices.length === 0;
          notice.textContent = choices.length ? "" : t("emptySelection");
        } catch {
          if (!signal.aborted) notice.textContent = t("loadError");
        }
      }

      details.addEventListener("toggle", listDecks, { signal });
      form.addEventListener("submit", async event => {
        event.preventDefault();
        event.stopPropagation();
        if (!profile || !field.select.value || submit.disabled) return;
        submit.disabled = true;
        const selected = field.select.value;
        try {
          const updated = await api(`${prefix}/journal/${encodeURIComponent(duel.id)}/deck`, {
            method: "PUT", body: { deck: selected === "unlink" ? null : selected, profile }, signal,
          });
          if (signal.aborted || !record.isConnected) return;
          if (updated.deck_key && updated.deck_name) historicalDecks.set(updated.deck_key, updated.deck_name);
          const notification = t(selected === "unlink" ? "unlinked" : "assigned");
          if (decks.select.value && (updated.deck_key || "unassigned") !== decks.select.value) {
            await load();
            if (!signal.aborted) status.textContent = notification;
            return;
          }
          const replacement = match(updated, true);
          record.replaceWith(replacement);
          replacement.querySelector("summary").focus({ preventScroll: true });
          status.textContent = notification;
          void loadDeckFilters();
        } catch (error) {
          if (!signal.aborted) {
            notice.textContent = error?.status === 409 || error?.message === "409" ? t("profileChanged") : t("saveError");
            submit.disabled = false;
          }
        }
      }, { signal });
      return details;
    }

    function match(duel, open = false) {
      const record = node("details", null, "deck-match-record");
      const summary = node("summary", null, "deck-match-record-summary");
      const result = resultKeys.includes(duel.result) ? duel.result : "unknown";
      const badge = node("span", t(result), `deck-match-badge deck-match-result--${result}`);
      const title = node("span", null, "deck-match-record-identity");
      title.append(node("strong", duel.opponent || duel.episode || t(duel.mode || "unknown")),
        node("small", [duel.mode && t(duel.mode), duel.deck_name || t("pending")].filter(Boolean).join(" · ")));
      summary.append(badge, title);
      const finished = date(duel.finished_at);
      if (finished) {
        const time = node("time", finished);
        time.dateTime = duel.finished_at;
        summary.append(time);
      }
      const content = node("div", null, "deck-match-record-detail");
      record.append(summary, content);
      record.open = open;

      function render() {
        const factList = node("dl", null, "deck-match-facts");
        const facts = [["deck", duel.deck_name], ["version", duel.deck_version?.slice(0, 10)],
          ["episode", duel.episode], ["result", duel.result_source && t(duel.result_source)]];
        for (const key of ["damage_dealt", "damage_taken", "maximum_damage"]) {
          if (Number.isFinite(duel[key])) facts.push([key, number.format(duel[key])]);
        }
        if (duel.deck_source) facts.push(["source", t(duel.deck_source)]);
        for (const [key, value] of facts) if (value) {
          const fact = node("div");
          fact.append(node("dt", t(key)), node("dd", value));
          factList.append(fact);
        }
        if (factList.childElementCount) content.append(factList);
        const tools = node("div", null, "deck-match-record-tools");
        if (duel.deck_key) tools.append(link(t("deckStatsLink"), deckRoute(duel.deck_key, duel.deck_version)));
        const replay = replayHref(duel);
        if (replay) tools.append(link(t("nativeReplay"), replay));
        if (tools.childElementCount) content.append(tools);
        content.append(assignment(duel, record));
        const events = timeline(duel, view);
        if (events) content.append(events);
        else content.append(node("p", t("noEvents"), "deck-match-note"));
        void api(`${prefix}/journal/${encodeURIComponent(duel.id)}/logs`, { signal, cache: "no-store" })
          .then(data => {
            if (signal.aborted || !content.isConnected) return;
            const logs = programLogs(data?.items, view);
            if (logs) content.append(logs);
          }).catch(() => {});
      }
      if (open) render();
      else record.addEventListener("toggle", () => {
        if (record.open && !content.hasChildNodes()) render();
      }, { signal });
      return record;
    }

    async function load(append = false) {
      if (requested || signal.aborted || (append && before == null)) return;
      requested = true;
      refresh.disabled = more.disabled = true;
      decks.select.disabled = kind.select.disabled = outcomes.select.disabled = true;
      status.textContent = t("loading");
      const parameters = new URLSearchParams({ limit: 20 });
      if (append) parameters.set("before", before);
      for (const [key, control] of [["deck", decks.select], ["mode", kind.select], ["result", outcomes.select]]) {
        if (control.value) parameters.set(key, control.value);
      }
      try {
        const page = await api(`${prefix}/journal?${parameters}`, { signal, cache: "no-store" });
        if (signal.aborted) return;
        if (!append || page.profile !== profile) {
          optionsRequest = null;
          records.replaceChildren();
        }
        if (profile && page.profile !== profile) historicalDecks.clear();
        profile = page.profile;
        before = page.next_before ?? null;
        const items = (page.items || []).filter(item => typeof item?.id === "string");
        for (const item of items) if (item.deck_key && item.deck_name) historicalDecks.set(item.deck_key, item.deck_name);
        records.append(...items.map(item => match(item)));
        status.textContent = records.childElementCount ? "" : t(decks.select.value || kind.select.value || outcomes.select.value ? "emptySelection" : "emptyMatches");
        refresh.textContent = t("refresh");
        more.hidden = before == null;
        void loadDeckFilters();
      } catch {
        if (signal.aborted) return;
        status.textContent = t("loadError");
        refresh.textContent = t("retry");
      } finally {
        requested = false;
        if (!signal.aborted) {
          refresh.disabled = more.disabled = false;
          decks.select.disabled = kind.select.disabled = outcomes.select.disabled = false;
        }
      }
    }
    refresh.addEventListener("click", () => void load(), { signal });
    more.addEventListener("click", () => void load(true), { signal });
    form.addEventListener("change", () => void load(), { signal });
    void load();
    return { refresh: load, destroy: () => lifecycle.abort() };
  }

  return { mountDecks, mountMatches };
})();
