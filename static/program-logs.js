/* Diagnostics shown only on the companion host. */
window.ProgramLogs = (() => {
  const labels = {
    title: ["Logs do programa", "Program logs"],
    localOnly: ["Abra o Companion no computador para consultar os logs do programa.",
      "Open Companion on the host computer to view program logs."],
    filters: ["Filtros dos logs", "Log filters"],
    search: ["Buscar nos logs", "Search logs"],
    placeholder: ["Mensagem, evento ou detalhe", "Message, event, or detail"],
    level: ["Nível", "Level"], category: ["Categoria", "Category"], period: ["Período", "Time period"],
    all: ["Todos", "All"], anyTime: ["Todo o período", "All time"],
    quarterHour: ["Últimos 15 minutos", "Last 15 minutes"], hour: ["Última hora", "Last hour"],
    day: ["Últimas 24 horas", "Last 24 hours"], week: ["Últimos 7 dias", "Last 7 days"],
    custom: ["Intervalo personalizado", "Custom range"],
    since: ["De", "From"], until: ["Até", "To"],
    live: ["Ao vivo", "Live"], pause: ["Pausar", "Pause"], resume: ["Retomar", "Resume"],
    paused: ["Atualização pausada", "Updates paused"], refresh: ["Atualizar", "Refresh"],
    clear: ["Limpar filtros", "Clear filters"], more: ["Carregar logs anteriores", "Load older logs"],
    details: ["Detalhes técnicos", "Technical details"], event: ["Evento", "Event"], id: ["Registro", "Entry"],
    none: ["Nenhum log registrado.", "No logs recorded."],
    noMatch: ["Nenhum log corresponde aos filtros.", "No logs match the filters."],
    loading: ["Carregando logs…", "Loading logs…"], loadError: ["Não foi possível carregar os logs.", "Could not load logs."],
    invalidDate: ["A data inicial deve ser anterior ou igual à data final.", "The start date must be on or before the end date."],
    shown: ["Registros exibidos", "Entries shown"],
    debug: ["Depuração", "Debug"], info: ["Informação", "Information"],
    warning: ["Aviso", "Warning"], error: ["Erro", "Error"], critical: ["Crítico", "Critical"],
    http: ["Requisições", "Requests"], app: ["Companion", "Companion"],
    save: ["Save do jogo", "Game save"], catalog: ["Catálogo", "Catalog"],
    boosters: ["Boosters", "Boosters"], decks: ["Baralhos", "Decks"],
    duel: ["Duelo", "Duel"], devices: ["Dispositivos", "Devices"],
    desktop: ["Janela do PC", "Desktop window"], python: ["Servidor Python", "Python server"],
    capture: ["Captura e OCR", "Capture and OCR"], collection: ["Coleção", "Collection"],
    campaign: ["Campanha", "Campaign"], gallery: ["Galeria", "Gallery"],
    achievements: ["Conquistas", "Achievements"], images: ["Imagens", "Images"],
    stats: ["Estatísticas", "Statistics"], settings: ["Configurações", "Settings"],
  };
  const knownLevels = ["debug", "info", "warning", "error", "critical"];
  const periods = new Map([["anyTime", 0], ["quarterHour", 15], ["hour", 60], ["day", 1_440], ["week", 10_080], ["custom", 0]]);
  const destinations = {
    save: "settings", catalog: "settings", desktop: "settings", settings: "settings", devices: "devices",
    boosters: "packs", decks: "decks", collection: "collection", campaign: "campaign", gallery: "gallery",
    achievements: "achievements", stats: "stats",
  };
  const defaults = { level: "", category: "", q: "", period: "anyTime", since: "", until: "", live: true };
  const pageSize = 60;
  const pollDelay = 5000;

  async function getJson(path, options) {
    const response = await fetch(path, options);
    if (!response.ok) throw new Error("Log request failed");
    return response.json();
  }

  function mount(element, { local = true, api = getJson, lang = document.documentElement.lang, state = {} } = {}) {
    if (!element) return null;
    const en = lang.toLowerCase().startsWith("en");
    const locale = en ? "en-US" : "pt-BR";
    const t = key => (Object.hasOwn(labels, key) ? labels[key][+en] : key);
    const name = key => t(String(key ?? "")).replaceAll("_", " ");
    const dateFormat = new Intl.DateTimeFormat(locale, { dateStyle: "short", timeStyle: "medium" });
    const numberFormat = new Intl.NumberFormat(locale);
    const events = new AbortController();
    const { signal } = events;
    const labelsFor = { packs: "boosters" };
    const create = (tag, text, className) => {
      const node = document.createElement(tag);
      if (text != null) node.textContent = text;
      if (className) node.className = className;
      return node;
    };
    const instance = { refresh() {}, destroy() { events.abort(); }, matches: node => node === element && !signal.aborted };

    if (!local) {
      const section = create("section", null, "panel program-logs");
      section.append(create("h2", t("title")), create("p", t("localOnly"), "program-log-empty"));
      element.replaceChildren(section);
      return instance;
    }

    const filters = Object.assign(state, { ...defaults, ...state });
    if (!periods.has(filters.period)) filters.period = defaults.period;
    element.innerHTML = `<section class="panel program-logs" aria-labelledby="program-logs-title">
      <header class="program-log-header">
        <h2 id="program-logs-title">${t("title")}</h2>
        <div class="program-log-tools">
          <span class="program-log-live" data-log-live-label></span>
          <button type="button" class="button small" data-log-live></button>
          <button type="button" class="button small" data-log-refresh>${t("refresh")}</button>
        </div>
      </header>
      <form class="program-log-filters" aria-label="${t("filters")}">
        <label class="program-log-search"><span>${t("search")}</span><input name="q" type="search" maxlength="100"
          placeholder="${t("placeholder")}" autocomplete="off"></label>
        <label><span>${t("level")}</span><select name="level"></select></label>
        <label><span>${t("category")}</span><select name="category"></select></label>
        <label><span>${t("period")}</span><select name="period"></select></label>
        <div class="program-log-dates" data-log-dates hidden>
          <label><span>${t("since")}</span><input name="since" type="datetime-local"></label>
          <label><span>${t("until")}</span><input name="until" type="datetime-local"></label>
        </div>
        <button type="button" class="button small program-log-clear" data-log-clear>${t("clear")}</button>
      </form>
      <p class="program-log-result" data-log-result role="status" aria-atomic="true"></p>
      <p class="program-log-error" data-log-error role="alert" hidden></p>
      <ol class="program-log-list" data-log-list></ol>
      <button type="button" class="button program-log-more" data-log-more hidden>${t("more")}</button>
    </section>`;

    const find = selector => element.querySelector(selector);
    const form = find("form");
    const control = field => form.elements.namedItem(field);
    const body = find("[data-log-list]");
    const result = find("[data-log-result]");
    const warning = find("[data-log-error]");
    const more = find("[data-log-more]");
    const live = find("[data-log-live]");
    const liveLabel = find("[data-log-live-label]");
    const refresh = find("[data-log-refresh]");
    const clear = find("[data-log-clear]");
    let entries = [];
    let nextBefore = null;
    let pending = null;
    let scheduled = 0;
    let debounce = 0;

    function choices(field, values, { all = true } = {}) {
      const select = control(field);
      const entries = [...new Set(values.filter(value => typeof value === "string" && value))];
      if (filters[field] && !entries.includes(filters[field])) entries.push(filters[field]);
      if (field === "category") entries.sort((a, b) => name(a).localeCompare(name(b), locale));
      const keys = all ? ["", ...entries] : entries;
      if ([...select.options].some((option, index) => option.value !== keys[index]) || select.options.length !== keys.length) {
        select.replaceChildren(...keys.map(key => new Option(key ? name(key) : t("all"), key)));
      }
      select.value = filters[field];
    }

    function showFilters() {
      for (const key of ["q", "period", "since", "until"]) control(key).value = filters[key];
      find("[data-log-dates]").hidden = filters.period !== "custom";
    }

    function showLive() {
      live.setAttribute("aria-pressed", String(filters.live));
      live.textContent = t(filters.live ? "pause" : "resume");
      liveLabel.textContent = t(filters.live ? "live" : "paused");
      liveLabel.classList.toggle("is-live", filters.live);
    }

    function showError(message = "") {
      warning.hidden = !message;
      warning.textContent = message;
    }

    function filtered() {
      return Boolean(filters.level || filters.category || filters.q.trim() || filters.period !== "anyTime");
    }

    function showResults() {
      const message = entries.length ? `${t("shown")} · ${numberFormat.format(entries.length)}` : t(filtered() ? "noMatch" : "none");
      if (result.textContent !== message) result.textContent = message;
      more.hidden = nextBefore == null;
    }

    function query(before) {
      const args = new URLSearchParams({ limit: pageSize });
      for (const key of ["level", "category", "q"]) {
        const value = filters[key].trim();
        if (value) args.set(key, value);
      }
      if (filters.period === "custom") {
        const since = filters.since && new Date(filters.since);
        const until = filters.until && new Date(filters.until);
        if ((since && !Number.isFinite(since.getTime())) || (until && !Number.isFinite(until.getTime()))
            || (since && until && since > until)) return null;
        if (since) args.set("since", since.toISOString());
        if (until) {
          until.setSeconds(59, 999);
          args.set("until", until.toISOString());
        }
      } else if (periods.get(filters.period)) {
        args.set("since", new Date(Date.now() - periods.get(filters.period) * 60_000).toISOString());
      }
      if (before != null) args.set("before", before);
      return args;
    }

    function technicalLine(term, value) {
      const line = create("div");
      line.append(create("dt", term), create("dd", value));
      return line;
    }

    function itemNode(item) {
      const level = knownLevels.includes(item.level) ? item.level : "other";
      const node = create("li", null, `program-log-item program-log-item--${level}`);
      const heading = create("div", null, "program-log-meta");
      heading.append(create("span", name(item.level), "program-log-level"),
        create("span", name(item.category), "program-log-category"));
      const date = new Date(item.timestamp);
      if (item.timestamp && Number.isFinite(date.getTime())) {
        const time = create("time", dateFormat.format(date));
        time.dateTime = date.toISOString();
        heading.append(time);
      }
      const detail = create("details", null, "program-log-details");
      const data = create("dl");
      data.append(technicalLine(t("event"), item.event), technicalLine(t("id"), `#${item.id}`));
      for (const [key, value] of Object.entries(item.details || {})) {
        const text = value && typeof value === "object" ? JSON.stringify(value) : String(value);
        data.append(technicalLine(key.replaceAll("_", " "), text));
      }
      detail.append(create("summary", t("details")), data);
      if (Object.hasOwn(destinations, item.category)) {
        const destination = destinations[item.category];
        const link = create("a", t(labelsFor[destination] || destination));
        link.href = `#${destination}`;
        detail.append(link);
      }
      node.append(heading, create("p", item.message, "program-log-message"), detail);
      return node;
    }

    function showPage(data, mode, params) {
      choices("level", Array.isArray(data.levels) && data.levels.length ? data.levels : knownLevels);
      choices("category", Array.isArray(data.categories) ? data.categories : []);
      const page = data.items.filter(item => item && Number.isSafeInteger(item.id)).sort((a, b) => b.id - a.id);
      // If a burst exceeds a page, start at its newest entries and page backward from there.
      if (mode === "replace" || (mode === "live" && page.length && page.at(-1).id > (entries[0]?.id ?? 0))) {
        entries = [];
        body.replaceChildren();
        nextBefore = data.next_before ?? null;
      }
      const previousIds = new Set(entries.map(entry => entry.id));
      const added = page.filter(item => !previousIds.has(item.id)).map(item => ({
        id: item.id, time: Date.parse(item.timestamp), node: itemNode(item),
      }));
      if (mode === "older") {
        body.append(...added.map(item => item.node));
        entries.push(...added);
        nextBefore = data.next_before ?? null;
      } else {
        body.prepend(...added.map(item => item.node));
        entries.unshift(...added);
      }
      const since = Date.parse(params.get("since"));
      if (mode === "live" && Number.isFinite(since)) {
        entries = entries.filter(entry => {
          if (entry.time >= since) return true;
          entry.node.remove();
          return false;
        });
      }
      showResults();
    }

    function schedule() {
      clearTimeout(scheduled);
      if (filters.live && !signal.aborted && !document.hidden && element.isConnected) {
        scheduled = setTimeout(() => void load("live"), pollDelay);
      }
    }

    function busy(value) {
      if (value) body.setAttribute("aria-busy", "true");
      else body.removeAttribute("aria-busy");
      more.disabled = value;
      refresh.disabled = value;
    }

    async function load(mode = "replace") {
      if (signal.aborted || !element.isConnected || (mode === "older" && (nextBefore == null || (pending && pending.mode !== "live")))
          || (mode === "live" && (document.hidden || pending || !filters.live))) return;
      clearTimeout(scheduled);
      pending?.controller.abort();
      const request = pending = { controller: new AbortController(), mode };
      const params = query(mode === "older" ? nextBefore : null);
      if (mode === "replace") {
        entries = [];
        nextBefore = null;
        body.replaceChildren();
        more.hidden = true;
        result.textContent = "";
      }
      showError();
      if (params == null) {
        pending = null;
        busy(false);
        showError(t("invalidDate"));
        return;
      }
      if (mode === "replace") result.textContent = t("loading");
      if (mode !== "live") busy(true);
      try {
        const data = await api(`/api/program-logs?${params}`, { cache: "no-store", signal: request.controller.signal });
        if (!signal.aborted && !request.controller.signal.aborted && pending === request && element.isConnected) {
          showPage(data, mode, params);
        }
      } catch (error) {
        if (pending === request && error.name !== "AbortError") {
          if (mode === "replace") result.textContent = "";
          showError(t("loadError"));
        }
      } finally {
        if (pending === request) {
          pending = null;
          busy(false);
          schedule();
        }
      }
    }

    function stopLive() {
      clearTimeout(scheduled);
      if (pending?.mode === "live") pending.controller.abort();
    }

    function applyFilters() {
      clearTimeout(debounce);
      void load();
    }

    form.addEventListener("input", event => {
      if (event.target.name !== "q") return;
      filters.q = event.target.value;
      clearTimeout(scheduled);
      pending?.controller.abort();
      clearTimeout(debounce);
      debounce = setTimeout(applyFilters, 280);
    }, { signal });
    form.addEventListener("change", event => {
      const { name, value } = event.target;
      if (name === "q" || !Object.hasOwn(defaults, name)) return;
      filters[name] = value;
      if (name === "period") showFilters();
      applyFilters();
    }, { signal });
    form.addEventListener("submit", event => { event.preventDefault(); applyFilters(); }, { signal });
    clear.addEventListener("click", () => {
      Object.assign(filters, defaults, { live: filters.live });
      control("level").value = "";
      control("category").value = "";
      showFilters();
      applyFilters();
    }, { signal });
    more.addEventListener("click", () => void load("older"), { signal });
    refresh.addEventListener("click", applyFilters, { signal });
    live.addEventListener("click", () => {
      filters.live = !filters.live;
      showLive();
      if (filters.live) void load("live");
      else stopLive();
    }, { signal });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) stopLive();
      else if (filters.live) void load("live");
    }, { signal });

    choices("level", knownLevels);
    choices("category", []);
    choices("period", [...periods.keys()], { all: false });
    showFilters();
    showLive();
    void load();
    return {
      ...instance,
      refresh: applyFilters,
      destroy() {
        events.abort();
        pending?.controller.abort();
        clearTimeout(debounce);
        clearTimeout(scheduled);
      },
    };
  }

  return { mount };
})();
