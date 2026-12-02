(() => {
  "use strict";

  let goal = 1;
  let sort = "series";
  let deckSort = "targets";
  let series = "all";
  let scenario = "uniform";
  let current;
  let returnPosition;

  const copy = {
    title: ["Pacotes", "Packs"],
    goal: ["Meta da coleção", "Collection goal"],
    one: ["1 cópia", "1 copy"],
    three: ["3 cópias", "3 copies"],
    back: ["Voltar aos pacotes", "Back to packs"],
    loading: ["Carregando pacotes…", "Loading packs…"],
    goalComplete: ["Cartas com a meta atingida", "Cards at the target"],
    copiesRemaining: ["Cópias restantes", "Copies remaining"],
    cardsRemaining: ["Cartas abaixo da meta", "Cards below the target"],
    partial: ["Coleção parcial. O progresso é um mínimo conhecido.", "Partial collection. Progress is the known minimum."],
    unavailable: ["Conecte um save para ver seu progresso.", "Connect a save to see your progress."],
    unknownProgress: ["Progresso indisponível", "Progress unavailable"],
    noCatalog: ["Catálogo de boosters indisponível", "Booster catalog unavailable"],
    catalogMissing: ["O Companion ainda não localizou a instalação do Link Evolution.",
      "The Companion could not find the Link Evolution installation."],
    catalogUnreadable: ["O Companion não conseguiu carregar os boosters da pasta do jogo.",
      "The Companion could not load boosters from the game folder."],
    catalogSearching: ["Procurando os arquivos do jogo…", "Searching for the game files…"],
    catalogSearchingBody: ["A vitrine será atualizada quando o catálogo for carregado.",
      "The storefront will update when the catalog is loaded."],
    catalogFound: ["Catálogo de boosters encontrado", "Booster catalog found"],
    catalogReloading: ["Recarregando os boosters…", "Reloading the boosters…"],
    catalogRestart: ["Reinicie o Companion para carregar os boosters.", "Restart Companion to load the boosters."],
    catalogRestartMobile: ["O catálogo precisa ser carregado no PC que roda o Companion.",
      "The catalog needs to be loaded on the PC running Companion."],
    catalogNotFound: ["A busca automática não encontrou um catálogo compatível.",
      "Automatic search could not find a compatible catalog."],
    catalogSelect: ["Em Configurações, busque novamente ou indique a pasta que contém YGO_2020.dat e YGO_2020.toc.",
      "In Settings, search again or choose the folder containing YGO_2020.dat and YGO_2020.toc."],
    catalogSelectMobile: ["No PC que roda o Companion, abra Configurações para buscar novamente ou indicar a pasta do jogo.",
      "On the PC running Companion, open Settings to search again or choose the game folder."],
    settings: ["Abrir configurações", "Open Settings"],
    seriesEmpty: ["Nenhum pacote nesta série.", "No packs in this series."],
    loadError: ["Não foi possível carregar os dados do pacote.", "Pack data could not be loaded."],
    notFound: ["Pacote indisponível no catálogo.", "Pack unavailable in the catalog."],
    retry: ["Tentar novamente", "Try again"],
    shopUnlocked: ["Desbloqueado", "Unlocked"],
    shopLocked: ["Bloqueado", "Locked"],
    shopUnknown: ["Desbloqueio desconhecido", "Unlock status unknown"],
    allSeries: ["Todas as séries", "All series"],
    series: ["Série", "Series"],
    sort: ["Ordenar por", "Sort by"],
    name: ["Nome", "Name"],
    progress: ["Progresso", "Progress"],
    targets: ["Alvos da sua coleção", "Collection targets"],
    targetsMissing: ["Alvos abaixo da meta", "Targets below the goal"],
    deckContext: ["Boosters para o deck", "Boosters for deck"],
    deckTargets: ["Cópias faltantes no deck", "Missing deck copies"],
    deckTargetsEmpty: ["0 cópias faltantes nos pacotes da loja.", "0 missing copies in shop packs."],
    deckSeriesEmpty: ["Nenhum pacote desta série cobre as cópias faltantes.", "No packs in this series contain the missing copies."],
    deckClear: ["Limpar filtro do deck", "Clear deck filter"],
    packsListed: ["pacotes", "packs"],
    price: ["DP por abertura", "DP per opening"],
    list: ["Cartas do pacote", "Cards in this pack"],
    estimate: ["Estimativa para completar a meta", "Estimated cost to reach the goal"],
    calculate: ["Calcular estimativa", "Calculate estimate"],
    computing: ["Simulando aberturas…", "Simulating openings…"],
    noEstimate: ["A estimativa precisa de uma leitura completa da coleção.", "The estimate requires a complete collection reading."],
    noPool: ["Os grupos de cartas deste pacote estão indisponíveis para a simulação.", "This pack's card pools are unavailable for simulation."],
    estimateError: ["Não foi possível carregar a estimativa.", "The estimate could not be loaded."],
    scenario: ["Cenário de sorteio", "Draw scenario"],
    uniform: ["Uniforme com excedentes", "Uniform with excess copies"],
    no_excess: ["Uniforme sem excedentes", "Uniform without excess copies"],
    median: ["Mediana · 50% das rodadas", "Median · 50% of trials"],
    p90: ["Orçamento · 90% das rodadas", "Budget · 90% of trials"],
    assumptions: ["Premissas da simulação", "Simulation assumptions"],
    groups: ["Cada abertura simula 7 cartas comuns e 1 rara. O sorteio é uniforme dentro de cada grupo e pode repetir cartas.",
      "Each opening simulates 7 commons and 1 rare. Draws are uniform within each pool and can repeat cards."],
    weights: ["Os pesos do jogo são desconhecidos. No cenário com excedentes, cópias acima de três são descartadas. No cenário sem excedentes, cartas com três cópias saem do sorteio.",
      "The game's draw weights are unknown. In the excess scenario, copies above three are discarded. In the no excess scenario, cards already owned at three copies are removed from the draw."],
    trials: ["rodadas", "trials"],
    upTo: ["até", "up to"],
    atLeast: ["pelo menos", "at least"],
    moreThan: ["mais de", "more than"],
    openings: ["aberturas", "openings"],
  };

  const lang = () => document.documentElement.lang;
  const t = key => copy[key][lang().startsWith("en") ? 1 : 0];
  const fmt = (value, digits = 0) => Number(value).toLocaleString(lang(), {maximumFractionDigits: digits});
  const escape = value => String(value ?? "").replace(/[&<>"']/g, symbol =>
    ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[symbol]);
  const dataPart = (session, part) => session.root.querySelector(`[data-pack-part="${part}"]`);
  const statusText = (key, error = false) => `<p class="${error ? "issues error" : "status-text"}" role="${error ? "alert" : "status"}">${t(key)}</p>`;
  const selected = (value, active) => value === active ? " selected" : "";
  const storefrontPath = (session, id = null) => `#packs${id ? `/${id}` : ""}${session.deckId ? `?deck=${encodeURIComponent(session.deckId)}` : ""}`;
  const targetsCovered = pack => pack.progress.missing_target_copies ?? pack.progress.missing_targets;

  function deckContext(session, progress) {
    if (!session.targetName) return "";
    const copies = progress?.missing_target_copies;
    return `<div class="pack-studio-context"><div><strong>${t("deckContext")} · ${escape(session.targetName)}</strong>
      ${copies == null ? "" : `<p>${t("deckTargets")} · ${bound(copies, progress)}</p>`}</div>
      <a href="#packs" class="button">${t("deckClear")}</a></div>`;
  }

  function goalSelect() {
    return `<label class="pack-studio-control"><span>${t("goal")}</span><select data-pack-setting="goal">
      <option value="1"${selected(goal, 1)}>${t("one")}</option>
      <option value="3"${selected(goal, 3)}>${t("three")}</option>
    </select></label>`;
  }

  function view() {
    return `<div id="pack-studio">${statusText("loading")}</div>`;
  }

  async function getJson(path, signal) {
    const response = await fetch(path, {signal});
    if (response.status === 404) return null;
    if (!response.ok) throw new Error("Pack request failed");
    return response.json();
  }

  function artwork(pack, eager = false) {
    const art = pack.art;
    if (!art) return "";
    const source = `/api/packs/${pack.id}/art`;
    const loading = eager ? "eager" : "lazy";
    if (art.kind === "portraits") {
      const portraits = Array.from({length: Math.min(2, art.count)}, (_, index) =>
        `<img src="${source}?portrait=${index}" alt="" loading="${loading}" decoding="async">`).join("");
      const framing = pack.id === 1 ? " grandpa" : art.count === 2 ? " pair" : "";
      return `<div class="pack-studio-portraits${framing}" aria-hidden="true">${portraits}</div>`;
    }
    if (art.size) {
      const [w, h] = art.ratio.map(Number);
      const [sx, sy] = art.size.map(Number);
      const [px, py] = art.position.map(Number);
      return `<span class="pack-studio-wrapper atlas" aria-hidden="true" style="--wrap-ratio:${w}/${h};--wrap-size:${sx}% ${sy}%;--wrap-position:${px}% ${py}%"></span>`;
    }
    return `<img class="pack-studio-wrapper" src="${source}" alt="" loading="${loading}" decoding="async">`;
  }

  function meter(progress, emptyLabel = "unavailable") {
    if (progress.percent == null) return `<p class="pack-studio-empty-meter">${t(emptyLabel)}</p>`;
    const partial = progress.inventory_status === "partial" && progress.percent < 100;
    const value = fmt(progress.percent, 2);
    const displayed = `${partial ? `${t("atLeast")} ` : ""}${value}%`;
    return `<div class="pack-studio-meter">
      <progress max="100" value="${progress.percent}" aria-label="${t("progress")} · ${displayed}"></progress>
      <strong aria-hidden="true">${displayed}</strong>
    </div>`;
  }

  const unlockKey = {unlocked: "shopUnlocked", locked: "shopLocked", unknown: "shopUnknown"};
  const unlockStatus = pack => `<span class="pack-studio-unlock ${pack.unlock}">${t(unlockKey[pack.unlock])}</span>`;
  const bound = (value, progress) => `${value > 0 && progress.inventory_status === "partial" ? `${t("upTo")} ` : ""}${fmt(value)}`;

  function tile(pack, session) {
    const progress = pack.progress;
    const copies = session.targetName ? targetsCovered(pack) : progress.missing_targets;
    return `<a class="pack-studio-card pack-studio-era-${pack.series_index}" href="${storefrontPath(session, pack.id)}" data-pack-link="${pack.id}">
      ${artwork(pack)}
      <div class="pack-studio-card-copy">
        <span class="pack-studio-series">${escape(pack.series)}</span>
        <h2>${escape(pack.name)}</h2>
        <p>${fmt(pack.price)} ${t("price")}</p>
        ${meter(progress, "unknownProgress")}
        ${progress.percent == null ? "" : `<p>${t("cardsRemaining")} · ${bound(progress.remaining_cards, progress)}</p>`}
        ${session.targets.length && copies ? `<p>${t(session.targetName ? "deckTargets" : "targetsMissing")} · ${bound(copies, progress)}</p>` : ""}
        ${unlockStatus(pack)}
      </div>
    </a>`;
  }

  function renderTiles(session) {
    const items = session.data?.items || [];
    const statuses = new Set(items.map(pack => pack.progress.inventory_status));
    dataPart(session, "list-status").textContent = statuses.has("unavailable") ? t("unavailable")
      : statuses.has("partial") ? t("partial") : "";
    const sorters = {
      series: (a, b) => a.series_index - b.series_index || a.id - b.id,
      name: (a, b) => a.name.localeCompare(b.name, lang()),
      progress: (a, b) => (b.progress.percent ?? -1) - (a.progress.percent ?? -1) || a.id - b.id,
      targets: (a, b) => session.targetName
        ? (targetsCovered(b) ?? -1) - (targetsCovered(a) ?? -1) || a.id - b.id
        : (b.progress.missing_targets ?? -1) - (a.progress.missing_targets ?? -1) || a.id - b.id,
    };
    const candidates = session.targetName ? items.filter(pack => targetsCovered(pack) > 0) : items;
    const visible = candidates.filter(pack => series === "all" || String(pack.series_index) === series)
      .sort(sorters[session.targetName ? deckSort : sort]);
    const result = dataPart(session, "results");
    const focused = document.activeElement?.dataset.packLink;
    dataPart(session, "count").textContent = visible.length ? `${fmt(visible.length)} ${t("packsListed")}` : "";
    const empty = session.targetName && items.length
      ? candidates.length ? "deckSeriesEmpty" : statuses.has("unavailable") ? null : "deckTargetsEmpty"
      : "seriesEmpty";
    result.innerHTML = visible.length ? visible.map(pack => tile(pack, session)).join("") : empty ? statusText(empty) : "";
    if (focused) result.querySelector(`[data-pack-link="${focused}"]`)?.focus({preventScroll: true});
    if (returnPosition) {
      const {id, top, deckId} = returnPosition;
      returnPosition = null;
      if (session.deckId !== deckId) return;
      requestAnimationFrame(() => {
        if (current !== session) return;
        result.querySelector(`[data-pack-link="${id}"]`)?.focus({preventScroll: true});
        window.scrollTo(0, top);
      });
    }
  }

  function renderEmptyCatalog(session) {
    session.opening?.destroy();
    session.opening = null;
    const host = ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
    const discovery = session.data.catalog_discovery;
    const searching = discovery === "searching";
    const found = discovery === "reload_required";
    const desktop = host && typeof window.chrome?.webview?.postMessage === "function";
    let title = "noCatalog";
    let reason = session.data.status === "missing" ? "catalogMissing" : "catalogUnreadable";
    if (searching) {
      title = "catalogSearching";
      reason = "catalogSearchingBody";
    } else if (found) {
      title = "catalogFound";
      reason = desktop ? "catalogReloading" : host ? "catalogRestart" : "catalogRestartMobile";
    } else if (discovery === "not_found") {
      reason = "catalogNotFound";
    }
    session.root.innerHTML = `<header class="pack-studio-bar"><h1>${t("title")}</h1></header>
      <section class="panel pack-studio-empty" aria-labelledby="pack-catalog-empty-title">
        <h2 id="pack-catalog-empty-title">${t(title)}</h2>
        ${statusText(reason)}
        ${!searching && !found ? `<p>${t(host ? "catalogSelect" : "catalogSelectMobile")}</p>` : ""}
        ${host && !found ? `<a class="button primary" href="#settings">${t("settings")}</a>` : ""}
      </section>`;
  }

  function renderList(session, refreshOpening) {
    if (!session.data.items.length) {
      renderEmptyCatalog(session);
      return;
    }
    if (!dataPart(session, "results")) {
      const bySeries = new Map(session.data.items.map(pack => [String(pack.series_index), pack.series]));
      if (!bySeries.has(series)) series = "all";
      const seriesOptions = [...bySeries].map(([id, label]) =>
        `<option value="${id}"${selected(series, id)}>${escape(label)}</option>`).join("");
      const sortOptions = ["series", "name", "progress", "targets"].map(key =>
        `<option value="${key}"${selected(session.targetName ? deckSort : sort, key)}>${t(key === "targets" && session.targetName ? "deckTargets" : key)}</option>`).join("");
      session.root.innerHTML = `<header class="pack-studio-bar"><div><h1>${t("title")}</h1>
        <p class="muted" data-pack-part="count" aria-live="polite"></p></div>
        <div class="pack-studio-controls">${goalSelect()}
          <label class="pack-studio-control"><span>${t("series")}</span><select data-pack-setting="series">
            <option value="all">${t("allSeries")}</option>${seriesOptions}</select></label>
          <label class="pack-studio-control"><span>${t("sort")}</span><select data-pack-setting="sort">${sortOptions}</select></label>
        </div></header>
        ${deckContext(session)}<div data-pack-part="opening"></div>
        <p class="status-text" data-pack-part="list-status"></p>
        <div class="pack-studio-grid" data-pack-part="results"></div>`;
      session.opening = window.BoosterOpening?.mount(dataPart(session, "opening"), null, {
        packs: session.data.items,
        onCommitted: () => { if (current === session) void refresh(false); },
      });
    } else if (refreshOpening) void session.opening?.refresh();
    renderTiles(session);
  }

  function projectionPanel() {
    return `<section class="panel pack-studio-estimate"><header class="pack-studio-bar">
      <h2>${t("estimate")}</h2>
      <label class="pack-studio-control"><span>${t("scenario")}</span><select data-pack-setting="scenario">
        <option value="uniform"${selected(scenario, "uniform")}>${t("uniform")}</option>
        <option value="no_excess"${selected(scenario, "no_excess")}>${t("no_excess")}</option>
      </select></label></header>
      <div data-pack-part="projection" aria-live="polite" tabindex="-1"></div>
      <details><summary>${t("assumptions")}</summary><p>${t("groups")}</p><p>${t("weights")}</p></details>
    </section>`;
  }

  function projectionStats(data) {
    const row = (key, estimate) => {
      const prefix = estimate.packs == null ? `${t("moreThan")} ` : "";
      return `<div><dt>${t(key)}</dt><dd>${prefix}${fmt(estimate.packs ?? estimate.more_than_packs)} ${t("openings")}
        <small>${prefix}${fmt(estimate.dp ?? estimate.more_than_dp)} DP</small></dd></div>`;
    };
    const sample = data.samples ? `<p class="muted">${fmt(data.samples)} ${t("trials")} · ${t("upTo")} ${fmt(data.horizon)} ${t("openings")}</p>` : "";
    return `<dl class="pack-studio-figures">${row("median", data.p50)}${row("p90", data.p90)}</dl>${sample}`;
  }

  async function renderProjection(session) {
    const box = dataPart(session, "projection");
    if (!box) return;
    session.projectionRequest?.abort();
    box.setAttribute("aria-busy", "false");
    const progress = session.data.progress;
    if (progress.remaining_copies === 0) {
      const zero = {packs: 0, dp: 0};
      box.innerHTML = projectionStats({p50: zero, p90: zero});
      return;
    }
    if (progress.inventory_status !== "complete") {
      box.innerHTML = statusText("noEstimate");
      return;
    }
    if (!session.estimate) {
      box.innerHTML = `<button class="button primary" type="button" data-pack-action="estimate">${t("calculate")}</button>`;
      return;
    }
    const estimateFocused = box.contains(document.activeElement);
    box.setAttribute("aria-busy", "true");
    box.innerHTML = statusText("computing");
    if (estimateFocused) box.focus({preventScroll: true});
    const request = new AbortController();
    session.projectionRequest = request;
    const params = new URLSearchParams({goal: progress.goal, scenario});
    let result;
    try {
      const data = await getJson(`/api/packs/${session.id}/projection?${params}`, request.signal);
      result = data?.status === "available" ? projectionStats(data) : statusText(data?.reason === "pools" ? "noPool" : "noEstimate");
    } catch (error) {
      if (request.signal.aborted) return;
      result = `${statusText("estimateError", true)}<button class="button" type="button" data-pack-action="estimate">${t("retry")}</button>`;
    }
    if (current !== session || request.signal.aborted) return;
    box.setAttribute("aria-busy", "false");
    box.innerHTML = result;
  }

  function renderDetail(session, refreshOpening) {
    const pack = session.data;
    const progress = pack.progress;
    if (!dataPart(session, "progress")) {
      session.root.innerHTML = `<div class="pack-studio-detail">
        <a class="button small pack-studio-back" href="${storefrontPath(session)}">← ${t("back")}</a>
        <header class="pack-studio-hero pack-studio-era-${pack.series_index}">
          ${artwork(pack, true)}
          <div class="pack-studio-hero-copy"><p class="pack-studio-series">${escape(pack.series)}</p>
            <h1>${escape(pack.name)}</h1><p class="pack-studio-price">${fmt(pack.price)} ${t("price")}
            <span data-pack-part="unlock"></span></p>
            ${goalSelect()}
            <div data-pack-part="progress"></div>
          </div>
        </header>
        <div data-pack-part="deck-context"></div>
        <div data-pack-part="opening"></div>
        ${projectionPanel()}
        <section class="pack-studio-pool" aria-labelledby="pack-studio-pool-title">
          <h2 id="pack-studio-pool-title">${t("list")}</h2>
          <div data-pack-part="search"></div>
        </section>
      </div>`;
      if (session.scrollToTop) window.scrollTo(0, 0);
      session.scrollToTop = false;
    }
    dataPart(session, "unlock").innerHTML = unlockStatus(pack);
    const figures = progress.percent == null ? "" : `<dl class="pack-studio-figures">
      <div><dt>${t("goalComplete")}</dt><dd>${fmt(progress.completed_cards)} / ${fmt(progress.total_cards)}</dd></div>
      <div><dt>${t("cardsRemaining")}</dt><dd>${bound(progress.remaining_cards, progress)}</dd></div>
      <div><dt>${t("copiesRemaining")}</dt><dd>${bound(progress.remaining_copies, progress)}</dd></div>
    </dl>`;
    dataPart(session, "progress").innerHTML = meter(progress) + figures
      + (progress.inventory_status === "partial" && progress.percent < 100 ? statusText("partial") : "");
    const context = dataPart(session, "deck-context");
    context.hidden = !session.targetName;
    const markup = deckContext(session, progress);
    if (context.innerHTML !== markup) context.innerHTML = markup;

    if (!session.opening) session.opening = window.BoosterOpening?.mount(dataPart(session, "opening"), pack, {
      onCommitted: () => { if (current === session) void refresh(false); },
    });
    else if (refreshOpening) void session.opening.refresh();

    const searchScope = {pack: pack.id, goal: progress.goal};
    if (!session.search) session.search = session.mountSearch?.(dataPart(session, "search"), searchScope);
    else if (session.searchGoal !== progress.goal) session.search.setScope(searchScope);
    else session.search.refresh();
    session.searchGoal = progress.goal;
    void renderProjection(session);
  }

  async function refresh(refreshOpening = true) {
    const session = current;
    if (!session) return;
    session.request?.abort();
    session.projectionRequest?.abort();
    const request = new AbortController();
    session.request = request;
    const params = new URLSearchParams({goal});
    if (session.targets.length) params.set("targets", session.targets.slice(0, 160).join(","));
    const path = session.id ? `/api/packs/${session.id}` : "/api/pack-studio";
    session.root.setAttribute("aria-busy", "true");
    try {
      const data = await getJson(`${path}?${params}`, request.signal);
      if (current !== session || request.signal.aborted) return;
      session.data = data;
      if (!data) {
        session.opening?.destroy();
        session.opening = null;
        session.root.innerHTML = `<a class="button small pack-studio-back" href="${storefrontPath(session)}">← ${t("back")}</a>${statusText("notFound")}`;
      } else if (session.id) renderDetail(session, refreshOpening);
      else renderList(session, refreshOpening);
    } catch (error) {
      if (current !== session || request.signal.aborted) return;
      if (session.opening) {
        if (refreshOpening) void session.opening.refresh();
        return;
      }
      session.search?.destroy();
      session.search = null;
      session.root.innerHTML = statusText("loadError", true)
        + `<button class="button" type="button" data-pack-action="retry">${t("retry")}</button>`;
    } finally {
      if (current === session && !request.signal.aborted) session.root.setAttribute("aria-busy", "false");
    }
  }

  function leave() {
    if (!current) return;
    current.request?.abort();
    current.projectionRequest?.abort();
    current.events.abort();
    current.search?.destroy();
    current.opening?.destroy();
    current = null;
  }

  function load(packId, {mountSearch, targets = [], targetName = "", deckId = ""} = {}) {
    const root = document.getElementById("pack-studio");
    if (!root) return;
    const id = Number(packId) || null;
    if (current?.root === root && current.id === id && current.deckId === deckId && current.targetName === targetName) {
      current.targets = targets;
      return refresh();
    }
    const scrollToTop = Boolean(id && current?.id !== id);
    leave();
    const events = new AbortController();
    const session = {root, id, mountSearch, targets, targetName, deckId, events, scrollToTop};
    current = session;
    root.addEventListener("change", event => {
      const setting = event.target.dataset.packSetting;
      if (setting === "goal") {
        goal = Number(event.target.value);
        void refresh();
      } else if (setting === "scenario") {
        scenario = event.target.value;
        void renderProjection(session);
      } else if (setting === "series" || setting === "sort") {
        if (setting === "series") series = event.target.value;
        else if (session.targetName) deckSort = event.target.value;
        else sort = event.target.value;
        renderTiles(session);
      }
    }, {signal: events.signal});
    root.addEventListener("click", event => {
      const action = event.target.closest("[data-pack-action]")?.dataset.packAction;
      if (action === "retry") void refresh();
      if (action === "estimate") {
        session.estimate = true;
        void renderProjection(session);
      }
      const link = event.target.closest("[data-pack-link]");
      if (link && !event.metaKey && !event.ctrlKey && !event.altKey && !event.shiftKey) {
        returnPosition = {id: Number(link.dataset.packLink), top: window.scrollY, deckId: session.deckId};
      }
    }, {signal: events.signal});
    window.addEventListener("millennium:catalog-search", ({detail}) => {
      if (!session.id && session.data && !session.data.items.length && session.data.catalog_discovery !== detail) {
        void refresh(false);
      }
    }, {signal: events.signal});
    return refresh();
  }

  window.packStudio = {view, load, refresh, leave};
})();
