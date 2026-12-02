"use strict";

const CardSearch = (() => {
  const groups = {
    type: ["Tipo de carta", "Card type", "cards"],
    monster_effect: ["Efeito do monstro", "Monster effects", "subtype"],
    subtype: ["Subtipos", "Subtypes", "subtype"],
    attribute: ["Atributo", "Attribute", "light"],
    race: ["Raça", "Monster type", "race"],
    level: ["Nível", "Level", "level"],
    rank: ["Classe Xyz", "Xyz Rank", "rank"],
    link: ["Valor Link", "Link Rating", "link"],
    arrows: ["Setas Link", "Link Arrows", "link"],
    scale: ["Escala Pêndulo", "Pendulum Scale", "scale"],
    attack: ["ATK", "ATK", "attack"],
    defense: ["DEF", "DEF", "defense"],
    archetype: ["Arquétipo", "Archetype", "cards"],
    function: ["Função", "Function", "spell"],
    pack: ["Pacote", "Pack", "pack"],
    rarity: ["Raridade", "Rarity", "pack"],
    section: ["Seção do baralho", "Deck section", "cards"],
    ownership: ["Coleção", "Collection", "owned"],
    quantity: ["Cópias", "Copies", "owned"],
    recently_acquired: ["Recém-adquiridas", "Recently acquired", "recent"],
    restriction: ["Restrição no jogo", "In-game restriction", "restriction"],
  };
  const icons = new Set(["search", "cards", "monster", "spell", "trap", "level", "light", "dark", "water", "fire", "earth", "wind",
    "divine", "race", "subtype", "rank", "link", "scale", "attack", "defense", "pack", "owned", "recent", "restriction"]);
  const sorts = {
    name_asc: ["Nome A–Z", "Name A–Z", "cards"],
    name_desc: ["Nome Z–A", "Name Z–A", "cards"],
    stars_asc: ["Estrelas ↑", "Stars ↑", "level"],
    stars_desc: ["Estrelas ↓", "Stars ↓", "level"],
    type: ["Tipo de carta", "Card type", "monster"],
    series: ["Série", "Series", "series"],
    pack: ["Pacote", "Booster pack", "pack"],
    attack_desc: ["Maior ATK", "Highest ATK", "attack"],
    defense_desc: ["Maior DEF", "Highest DEF", "defense"],
  };
  const groupedSorts = new Set(["type", "series", "pack"]);
  const cardTypes = {
    monster: ["Todos os monstros", "All monsters", "monster"],
    normal_monster: ["Monstro Normal", "Normal Monster", "monster"],
    effect_monster: ["Monstro de Efeito", "Effect Monster", "subtype"],
    ritual: ["Ritual", "Ritual", "subtype"],
    fusion: ["Fusão", "Fusion", "subtype"],
    synchro: ["Sincro", "Synchro", "level"],
    xyz: ["Xyz", "Xyz", "rank"],
    link: ["Link", "Link", "link"],
    pendulum: ["Pêndulo", "Pendulum", "scale"],
    other_monster: ["Outros monstros", "Other monsters", "monster"],
    spell: ["Magia", "Spell", "spell"],
    trap: ["Armadilha", "Trap", "trap"],
  };
  const translated = {
    normal: "Normal", effect: "Efeito", ritual: "Ritual", fusion: "Fusão", synchro: "Sincro", xyz: "Xyz", pendulum: "Pêndulo",
    link: "Link", tuner: "Regulador", toon: "Toon", spirit: "Espírito", union: "União", gemini: "Gêmeos", flip: "Virar",
    equip: "Equipamento", field: "Campo", continuous: "Contínua", "quick-play": "Rápida", counter: "Resposta",
    forbidden: "Proibida", limited: "Limitada", "semi-limited": "Semilimitada", unlimited: "Sem restrição",
    variable: "Variável (?)", known: "Valor definido", na: "Não se aplica",
    up: "↑", down: "↓", left: "←", right: "→", "up-left": "↖", "up-right": "↗", "down-left": "↙", "down-right": "↘",
    dragon: "Dragão", zombie: "Zumbi", fiend: "Demônio", pyro: "Piro", "sea serpent": "Serpente Marinha",
    rock: "Rocha", machine: "Máquina", fish: "Peixe", dinosaur: "Dinossauro", insect: "Inseto",
    beast: "Besta", "beast-warrior": "Besta-Guerreira", plant: "Planta", aqua: "Aqua", warrior: "Guerreiro",
    "winged beast": "Besta Alada", fairy: "Fada", spellcaster: "Mago", thunder: "Trovão", reptile: "Réptil",
    psychic: "Psíquico", wyrm: "Wyrm", cyberse: "Ciberso", "divine-beast": "Besta Divina",
  };
  let metadata;
  let serial = 0;
  const mounted = new WeakMap();
  const art = key => {
    const asset = key === "series" ? "nav-campaign" : key === "restriction" ? "filter-game-restrictions"
      : "filter-" + (icons.has(key) ? key : "cards");
    return '<img class="search-art" src="' + companionAssetRoot + 'art/' + asset
      + '.webp" alt="" width="28" height="28" decoding="async">';
  };
  const stateFor = (defaultOwnership = "") => ({
    q: "", mode: "name", sort: "name_asc", page: 1, open: false,
    ownership: defaultOwnership, facets: {}, result: null,
  });
  const valuesOf = value => Array.isArray(value) ? value : value?.values || [];
  const nonNumericState = state => state === "variable" || state === "na";
  const cardLabel = value => {
    const key = String(value).toLowerCase();
    const title = key.replace(/(^|[-_ ])([a-z])/g, (_, sep, ch) => (sep ? " " : "") + ch.toUpperCase());
    return (prefs.lang === "pt" && translated[key]) || title;
  };

  function mount(element, options = {}) {
    if (!element) return null;
    const active = mounted.get(element);
    if (active) return active;
    const copy = (pt, en) => prefs.lang === "en" ? en : pt;
    const model = options.selection || stateFor(options.defaultOwnership);
    if (!Object.hasOwn(sorts, model.sort)) model.sort = "name_asc";
    for (const [key, value] of Object.entries(model.facets)) {
      if (nonNumericState(value?.state)) model.facets[key] = { state: value.state };
    }
    const instanceId = "card-search-" + (++serial);
    const label = key => copy(groups[key][0], groups[key][1]);
    const sortLabel = key => copy(sorts[key][0], sorts[key][1]);
    const sortHelp = key => {
      if (key === "stars_asc") return copy("Estrelas crescentes: nível ou classe Xyz", "Stars ascending: Level or Xyz Rank");
      if (key === "stars_desc") return copy("Estrelas decrescentes: nível ou classe Xyz", "Stars descending: Level or Xyz Rank");
      if (key === "series") return copy("Para cartas de várias séries, vale a primeira na ordem das campanhas.",
        "For cards found in multiple series, use the earliest in campaign order.");
      if (key === "pack") return copy("Para cartas de vários pacotes, vale o primeiro em ordem alfabética.",
        "For cards found in multiple packs, use the first in alphabetical order.");
      return "";
    };
    const optionLabel = (key, value) => {
      if (key === "attribute") return attributeName(value);
      if (key === "type" && Object.hasOwn(cardTypes, value)) return copy(cardTypes[value][0], cardTypes[value][1]);
      if (key === "monster_effect") return value === "with_effect" ? copy("Com efeito", "With effects") : copy("Sem efeito", "Without effects");
      if (["type", "rarity", "section", "ownership"].includes(key)) return t(value);
      if (key === "pack") return definition.pack?.labels?.[value] || options.packNames?.[value] || "#" + value;
      return cardLabel(value);
    };
    let scope = options.scope || {};
    element.classList.add("card-search");
    element.innerHTML = '<div class="search-console"><div class="search-entry">' + art("search")
      + '<input type="search" class="search-terms" data-search="query" autocomplete="off" maxlength="120" aria-label="'
      + esc(copy("Buscar cartas", "Search cards")) + '" placeholder="' + esc(copy("Busque uma carta…", "Find a card…")) + '" value="' + esc(model.q) + '">'
      + '<select data-search="mode" aria-label="' + esc(copy("Buscar por", "Search by")) + '">'
      + [["name", copy("Nome", "Name")], ["effect", copy("Texto de efeito", "Effect text")], ["passcode", copy("Código", "Passcode")]]
        .map(([key, name]) => '<option value="' + key + '"' + (model.mode === key ? " selected" : "") + '>' + esc(name) + '</option>').join("")
      + '</select></div><div class="search-quick">'
      + ["", "owned", "missing"].map(value => '<button type="button" class="button small" data-search-owned="' + value + '" aria-pressed="'
        + String(value === model.ownership) + '">' + (value ? art("owned") : "") + esc(value === "missing" ? copy("Faltam", "Missing") : t(value || "all")) + '</button>').join("")
      + '<div class="search-quick-tools"><button type="button" class="button small search-reset" data-search="reset">'
      + esc(copy("Limpar filtros", "Clear filters")) + '</button><details class="search-sort" data-search="sort-picker">'
      + '<summary class="button small search-sort-toggle" data-search="sort-toggle"></summary>'
      + '<div class="search-sort-options" role="group" aria-label="' + esc(copy("Ordenar cartas", "Sort cards")) + '">'
      + Object.keys(sorts).map(key => {
        const help = sortHelp(key);
        return '<button type="button" class="search-sort-option" data-search-sort="' + key + '" aria-pressed="false"'
          + (help ? ' title="' + esc(help) + '"' : "") + '>' + art(sorts[key][2]) + '<span>' + esc(sortLabel(key)) + '</span></button>';
      }).join("") + '</div></details></div></div>'
      + '<div data-search="chips" class="search-chips"></div><details data-search="advanced"' + (model.open ? " open" : "") + '><summary>'
      + art("subtype") + esc(copy("Filtros avançados", "Advanced filters")) + '</summary><div class="search-facets" data-search="facets"></div></details></div>'
      + '<p class="search-result-status" data-search="status" role="status"></p>'
      + '<nav class="card-search-pager" data-search="pager" aria-label="' + esc(copy("Páginas de cartas", "Card pages")) + '" hidden>'
      + '<button type="button" class="button small" data-search-page="-1" aria-label="' + esc(t("previous")) + '">'
      + '<span class="card-search-chevron" aria-hidden="true">‹</span><span class="card-search-page-label">' + esc(t("previous")) + '</span></button>'
      + '<span class="card-search-page-counter" data-search="page-counter" aria-current="page"></span>'
      + '<button type="button" class="button small" data-search-page="1" aria-label="' + esc(t("next")) + '">'
      + '<span class="card-search-page-label">' + esc(t("next")) + '</span><span class="card-search-chevron" aria-hidden="true">›</span></button></nav>'
      + '<div class="card-search-results" data-search="results"></div>';
    const part = name => element.querySelector('[data-search="' + name + '"]');
    const status = part("status");
    const advanced = part("advanced");
    const sortPicker = part("sort-picker");
    const sortToggle = part("sort-toggle");
    const facets = part("facets");
    const results = part("results");
    const pager = part("pager");
    const previousButton = pager.querySelector('[data-search-page="-1"]');
    const nextButton = pager.querySelector('[data-search-page="1"]');
    const counter = part("page-counter");
    let definition = {};
    let activeFacet = "";
    let requestController;
    let timer;
    let closed = false;

    function showSort() {
      const currentLabel = sortLabel(model.sort);
      sortToggle.innerHTML = art(sorts[model.sort][2]) + '<span class="search-sort-caption">'
        + esc(copy("Ordenar", "Sort")) + '</span><span class="search-sort-current">' + esc(currentLabel) + '</span>';
      sortToggle.setAttribute("aria-label", copy("Ordenar cartas por ", "Sort cards by ") + currentLabel);
      for (const option of sortPicker.querySelectorAll("[data-search-sort]")) {
        option.setAttribute("aria-pressed", String(option.dataset.searchSort === model.sort));
      }
    }
    function renderSortedItems(items, sort) {
      const renderGrid = options.renderItems || cardGrid;
      if (!groupedSorts.has(sort)) return renderGrid(items);
      const runs = [];
      for (const card of items) {
        const key = card.sort_group ?? null;
        const previous = runs.at(-1);
        if (previous?.key === key) previous.items.push(card);
        else runs.push({ key, items: [card] });
      }
      return runs.map(run => {
        const type = sort === "type" && Object.hasOwn(cardTypes, run.key) ? cardTypes[run.key] : null;
        const groupName = type ? copy(type[0], type[1]) : run.key ?? (
          sort === "series" ? copy("Sem série", "No series")
            : sort === "pack" ? copy("Sem pacote", "No booster pack") : copy("Sem tipo", "No card type")
        );
        return '<section class="card-search-group"><h3>' + art(type ? type[2] : sorts[sort][2])
          + esc(groupName) + '</h3>' + renderGrid(run.items) + '</section>';
      }).join("");
    }

    function chips() {
      part("chips").innerHTML = Object.entries(model.facets).filter(([key]) => groups[key]).map(([key, value]) => {
        const selected = valuesOf(value);
        const hint = selected.length ? selected.map(item => optionLabel(key, item)).join(", ")
          : typeof value === "boolean" ? copy("Sim", "Yes")
          : value.min != null || value.max != null ? [value.min ?? "…", value.max ?? "…"].join(" – ")
            : optionLabel(key, value.state);
        return '<button type="button" class="search-chip" data-search-remove="' + key + '">' + art(groups[key][2])
          + '<span>' + esc(label(key)) + ' · ' + esc(hint) + '</span><span aria-hidden="true">×</span></button>';
      }).join("");
      for (const buttonElement of element.querySelectorAll("[data-search-owned]")) {
        buttonElement.setAttribute("aria-pressed", String(buttonElement.dataset.searchOwned === model.ownership));
      }
      for (const buttonElement of facets.querySelectorAll("[data-facet-toggle]")) {
        const key = buttonElement.dataset.facetToggle;
        const value = model.facets[key];
        const count = value ? valuesOf(value).length || 1 : 0;
        const badge = buttonElement.querySelector(".search-facet-count");
        badge.hidden = !count;
        badge.textContent = count ? n(count) : "";
        const selection = count === 1 ? copy(" opção selecionada", " option selected") : copy(" opções selecionadas", " options selected");
        buttonElement.setAttribute("aria-label", count ? label(key) + ", " + n(count) + selection : label(key));
      }
    }
    function showFacet(key) {
      const previous = facets.querySelector('[data-facet-toggle][aria-expanded="true"]');
      if (previous) {
        previous.setAttribute("aria-expanded", "false");
        previous.nextElementSibling.hidden = true;
      }
      const next = key && facets.querySelector('[data-facet-toggle="' + key + '"]');
      activeFacet = next ? key : "";
      if (next) {
        next.setAttribute("aria-expanded", "true");
        next.nextElementSibling.hidden = false;
      }
    }
    function facetControls() {
      facets.innerHTML = Object.keys(groups).filter(key => key in definition && key !== "ownership" && !(scope.pack && key === "pack"))
        .map(key => {
          const spec = definition[key];
          const selected = model.facets[key];
          const id = instanceId + "-" + key;
          let controls;
          if (key === "recently_acquired") {
            controls = '<label class="search-option"><input type="checkbox" data-facet-flag="' + key + '"' + (selected ? " checked" : "") + '>'
              + esc(copy("Das últimas 24 horas", "From the last 24 hours")) + '</label>';
          } else if (Array.isArray(spec.values)) {
            const opts = spec.values.map(value => {
              const checked = valuesOf(selected).includes(String(value));
              const icon = key === "type" && Object.hasOwn(cardTypes, value) ? cardTypes[value][2] : String(value);
              const img = icons.has(icon) ? art(icon) : "";
              return '<label class="search-option"><input type="checkbox" data-facet-value="' + key + '" value="' + esc(value)
                + '"' + (checked ? " checked" : "") + '>' + img + '<span>' + esc(optionLabel(key, value)) + '</span></label>';
            }).join("");
            controls = (spec.multi ? '<label class="search-logic">' + esc(copy("Combinar", "Match"))
              + '<select data-facet-mode="' + key + '">'
              + [["any", copy("Qualquer", "Any")], ["all", copy("Todos", "All")], ["exclude", copy("Excluir", "Exclude")]]
                .map(([value, labelText]) => '<option value="' + value + '"' + (selected?.mode === value ? " selected" : "") + '>'
                  + esc(labelText) + '</option>').join("") + '</select></label>' : "")
              + (spec.values.length > 20 ? '<input type="search" class="search-options-query" data-facet-query="' + key
                + '" aria-label="' + esc(copy("Buscar opções em ", "Find options in ") + label(key)) + '" placeholder="'
                + esc(copy("Buscar neste filtro", "Find filter options")) + '">' : "")
              + '<div class="search-options">' + opts + '</div>';
          } else {
            controls = '<div class="search-range">' + [["min", copy("De", "From")], ["max", copy("Até", "To")]]
              .map(([kind, text]) => '<label for="' + id + '-' + kind + '">' + esc(text) + '<input id="' + id + '-' + kind
                + '" type="number" inputmode="numeric" min="' + esc(spec.min) + '" max="' + esc(spec.max) + '" data-facet-range="'
                + key + '" data-bound="' + kind + '" value="' + esc(selected?.[kind] ?? "") + '"></label>').join("")
              + '</div>' + (spec.states?.length ? '<select aria-label="' + esc(label(key)) + '" data-facet-state="' + key + '"><option value="">'
                + esc(copy("Qualquer valor", "Any value")) + '</option>' + spec.states.map(value => '<option value="' + esc(value)
                  + '"' + (selected?.state === value ? " selected" : "") + '>' + esc(optionLabel(key, value)) + '</option>').join("") + '</select>' : "");
          }
          return '<div class="search-facet-item"><button type="button" class="search-facet-toggle" data-facet-toggle="' + key
            + '" aria-expanded="false" aria-controls="' + id + '-panel">' + art(groups[key][2]) + '<span>' + esc(label(key))
            + '</span><span class="search-facet-count" aria-hidden="true" hidden></span></button>'
            + '<fieldset class="search-facet" id="' + id + '-panel" hidden><legend class="search-facet-legend">' + esc(label(key))
            + '</legend>' + controls + '</fieldset></div>';
        }).join("");
      showFacet(activeFacet);
    }
    function show(result, direction = 0) {
      model.result = result;
      const page = result.page || model.page;
      const pageLabel = copy("Página ", "Page ") + n(page) + copy(" de ", " of ") + n(result.pages || 1);
      pager.hidden = result.available === false || result.pages <= 1;
      counter.textContent = pageLabel;
      previousButton.setAttribute("aria-disabled", String(page <= 1));
      nextButton.setAttribute("aria-disabled", String(page >= result.pages));
      if (direction) results.dataset.pageMotion = direction < 0 ? "previous" : "next";
      else delete results.dataset.pageMotion;
      if (scope.restriction && result.restrictions_available === false) {
        status.textContent = copy("A lista de restrições está indisponível nesta instalação.",
          "The restriction list is unavailable for this installation.");
        results.innerHTML = "";
      } else if (result.available === false) {
        status.textContent = t("noCatalog");
        results.innerHTML = "";
      } else {
        status.textContent = (result.inventory_status === "unavailable" && model.ownership
          ? copy("Conecte um save para filtrar pela coleção.", "Connect a save to filter your collection.")
          : n(result.total || 0) + " " + t("cards").toLowerCase() + (pager.hidden ? "" : " · " + pageLabel));
        const items = result.items || [];
        const previous = results.contains(document.activeElement) ? document.activeElement : null;
        const former = [...results.querySelectorAll('[data-action="card"]')];
        const index = former.findIndex(node => node.dataset.id === (previous?.dataset.id || previous?.dataset.draftSelect));
        results.innerHTML = items.length ? renderSortedItems(items, loadedSearch?.sort || model.sort) : empty("noCards");
        if (previous && !previous.isConnected) {
          const controls = [...results.querySelectorAll("[data-action][data-id], [data-draft-select]")];
          const replacement = controls.find(item => previous.dataset.draftSelect
            ? item.dataset.draftSelect === previous.dataset.draftSelect
            : item.dataset.action === previous.dataset.action && item.dataset.id === previous.dataset.id);
          (replacement || nearestResult(index) || part("query")).focus({ preventScroll: true });
        }
      }
    }
    function nearestResult(index) {
      const nodes = [...results.querySelectorAll('[data-action="card"]')];
      return nodes[Math.max(0, Math.min(index, nodes.length - 1))];
    }
    function parameters() {
      const facets = structuredClone(model.facets);
      if (model.ownership) facets.ownership = [model.ownership];
      return { q: model.q, mode: model.mode, sort: model.sort, language: prefs.lang, scope: { ...scope }, facets,
        limit: options.limit || 60, exclude_ids: options.excludeIds?.() || [] };
    }
    function searchPage(body, page, signal) {
      return api("/api/catalog/search", { method: "POST", signal, body: { ...body, page } });
    }
    function navigation(trigger) {
      if (!results.contains(trigger) || !model.result) return null;
      const id = Number(trigger.dataset.id);
      const loaded = model.result;
      const originPage = loaded.page || model.page;
      const originIndex = loaded.items.findIndex(item => Number(item.id) === id);
      if (originIndex < 0) return null;
      const search = structuredClone(loadedSearch || parameters());
      const pages = new Map([[originPage, loaded.items]]);
      return {
        entry: { id, page: originPage, index: originIndex, name: loaded.items[originIndex].name,
          rarity: loaded.items[originIndex].rarity },
        async neighbor(entry, direction, signal) {
          const excluded = new Set(options.excludeIds?.() || []);
          for (let page = entry.page; page > 0 && page <= loaded.pages; page += direction) {
            if (!pages.has(page)) {
              const result = await searchPage(search, page, signal);
              pages.set(page, result.items || []);
            }
            const items = pages.get(page);
            const start = page === entry.page ? entry.index + direction : direction < 0 ? items.length - 1 : 0;
            for (let index = start; index >= 0 && index < items.length; index += direction) {
              const item = items[index];
              if (!excluded.has(Number(item.id))) return { id: Number(item.id), name: item.name, rarity: item.rarity, page, index };
            }
          }
          return null;
        },
        restoreFocus() {
          const searchRoot = element.isConnected ? element : element.id && document.getElementById(element.id);
          const nodes = [...(searchRoot?.querySelectorAll('[data-action="card"]') || [])];
          return nodes.find(node => Number(node.dataset.id) === id)
            || nodes[Math.min(originIndex, nodes.length - 1)] || searchRoot?.querySelector('[data-search="query"]');
        },
      };
    }
    let loadedSearch;
    function showFirstRow() {
      if (document.querySelector("dialog[open]")) return;
      const first = nearestResult(0);
      if (!first) return;
      const rect = first.getBoundingClientRect();
      const top = (parseFloat(getComputedStyle(pager).top) || 0) + pager.offsetHeight + 8;
      const bottom = document.documentElement.clientHeight - (document.querySelector(".mobile-nav")?.offsetHeight || 0);
      if (rect.top < top - 1 || rect.top + Math.min(64, rect.height) > bottom) {
        window.scrollBy({ top: rect.top - top, behavior: "instant" });
      }
    }
    async function load(direction = 0) {
      if (closed || !element.isConnected) return;
      requestController?.abort();
      const current = requestController = new AbortController();
      element.setAttribute("aria-busy", "true");
      if (!model.result) status.textContent = t("loading");
      try {
        const search = parameters();
        const answer = await searchPage(search, model.page, current.signal);
        if (current !== requestController || closed || !element.isConnected) return;
        if (answer.pages > 0 && model.page > answer.pages) { model.page = answer.pages; void load(direction); return; }
        if (!answer.pages) model.page = 1;
        loadedSearch = search;
        show(answer, direction);
        if (direction) showFirstRow();
      } catch (error) {
        if (current === requestController && !closed && error.name !== "AbortError") {
          status.textContent = error.message;
          pager.hidden = true;
          results.innerHTML = '<button type="button" class="button small" data-search="retry">' + esc(t("retry")) + '</button>';
        }
      } finally {
        if (current === requestController && !closed) element.setAttribute("aria-busy", "false");
      }
    }
    function refresh(delay = 0) {
      model.page = 1;
      clearTimeout(timer);
      requestController?.abort();
      element.setAttribute("aria-busy", "true");
      chips();
      timer = setTimeout(load, delay);
    }
    function readRange(container, changedInput) {
      const bounds = [...container.querySelectorAll("[data-facet-range]")];
      const state = container.querySelector("[data-facet-state]");
      bounds.forEach(bound => bound.setCustomValidity(""));
      if (changedInput === state && nonNumericState(state.value)) {
        for (const bound of bounds) bound.value = "";
      } else if (changedInput.value !== "" && nonNumericState(state?.value)) {
        state.value = "";
      }
      for (const bound of bounds) if (!bound.reportValidity()) return null;
      const values = {};
      for (const bound of bounds) {
        if (bound.value !== "") values[bound.dataset.bound] = bound.valueAsNumber;
      }
      if (values.min != null && values.max != null && values.max < values.min) {
        const invalid = changedInput === state ? bounds[0] : changedInput;
        invalid.setCustomValidity(copy("O valor inicial deve ser menor ou igual ao final.", "The start value must be at or below the end value."));
        invalid.reportValidity();
        return null;
      }
      if (state?.value) values.state = state.value;
      return values;
    }
    function changed(event) {
      const input = event.target;
      const { facetValue, facetMode, facetRange, facetState, facetFlag, search } = input.dataset;
      if (search === "mode") { model.mode = input.value; refresh(); return; }
      const key = facetValue || facetMode || facetRange || facetState || facetFlag;
      if (!key || !(key in definition)) return;
      const container = input.closest("fieldset");
      if (facetFlag) {
        delete model.facets[key];
        if (input.checked) model.facets[key] = true;
      } else if (facetValue || facetMode) {
        delete model.facets[key];
        const selected = [...container.querySelectorAll("[data-facet-value]:checked")].map(item => item.value);
        const mode = container.querySelector("[data-facet-mode]")?.value;
        if (selected.length) model.facets[key] = mode ? { values: selected, mode } : selected;
      } else {
        const range = readRange(container, input);
        if (!range) return;
        if (Object.keys(range).length) model.facets[key] = range;
        else delete model.facets[key];
      }
      refresh();
    }
    function clicked(event) {
      const control = event.target.closest("button");
      if (!control) return;
      const { search, searchOwned, searchRemove, searchPage, searchSort, facetToggle } = control.dataset;
      if (Object.hasOwn(sorts, searchSort)) {
        if (model.sort !== searchSort) {
          model.sort = searchSort;
          showSort();
          refresh();
        }
        sortPicker.open = false;
        sortToggle.focus({ preventScroll: true });
        return;
      }
      if (facetToggle) { showFacet(facetToggle === activeFacet ? "" : facetToggle); return; }
      if (search === "retry") void load();
      if (searchOwned !== undefined) { model.ownership = searchOwned; refresh(); }
      if (searchRemove) { delete model.facets[searchRemove]; facetControls(); refresh(); part("query").focus(); }
      if (search === "reset") {
        model.q = "";
        model.facets = {};
        model.ownership = "";
        part("query").value = "";
        facetControls();
        refresh();
        part("query").focus();
      }
      if (searchPage && !pager.hidden && control.getAttribute("aria-disabled") !== "true"
          && element.getAttribute("aria-busy") !== "true") {
        const direction = Number(searchPage);
        model.page += direction;
        void load(direction);
      }
    }
    function typed(event) {
      const input = event.target;
      if (input.dataset.search === "query") { model.q = input.value; refresh(180); }
      if (input.dataset.facetQuery) {
        const normalize = value => value.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "").trim();
        for (const option of input.closest("fieldset").querySelectorAll(".search-option")) {
          option.hidden = !normalize(option.textContent).includes(normalize(input.value));
        }
      }
    }
    function keydown(event) {
      if (event.key !== "Escape" || !activeFacet) return;
      const item = event.target.closest(".search-facet-item");
      const toggle = item?.querySelector('[aria-expanded="true"]');
      if (!toggle || (event.target.dataset.facetQuery && event.target.value)) return;
      event.preventDefault();
      event.stopPropagation();
      showFacet("");
      toggle.focus();
    }
    function toggled() {
      model.open = advanced.open;
      if (!advanced.open) showFacet("");
    }
    function closeSortOutside(event) {
      if (sortPicker.open && !sortPicker.contains(event.target)) sortPicker.open = false;
    }
    function closeSortOnBlur(event) {
      if (!sortPicker.contains(event.relatedTarget)) sortPicker.open = false;
    }
    function closeSortOnEscape(event) {
      if (event.key !== "Escape" || !sortPicker.open) return;
      event.preventDefault();
      event.stopPropagation();
      sortPicker.open = false;
      sortToggle.focus({ preventScroll: true });
    }
    element.addEventListener("input", typed);
    element.addEventListener("change", changed);
    element.addEventListener("click", clicked);
    facets.addEventListener("keydown", keydown);
    advanced.addEventListener("toggle", toggled);
    document.addEventListener("pointerdown", closeSortOutside);
    sortPicker.addEventListener("focusout", closeSortOnBlur);
    sortPicker.addEventListener("keydown", closeSortOnEscape);
    const widget = {
      refresh: load,
      navigation,
      updateItems() { if (model.result) show(model.result); },
      setScope(next) {
        const packFacetChanged = Boolean(scope.pack) !== Boolean(next.pack);
        scope = next;
        if (packFacetChanged) facetControls();
        refresh();
      },
      destroy() {
        closed = true;
        clearTimeout(timer);
        requestController?.abort();
        element.removeEventListener("input", typed);
        element.removeEventListener("change", changed);
        element.removeEventListener("click", clicked);
        facets.removeEventListener("keydown", keydown);
        advanced.removeEventListener("toggle", toggled);
        document.removeEventListener("pointerdown", closeSortOutside);
        sortPicker.removeEventListener("focusout", closeSortOnBlur);
        sortPicker.removeEventListener("keydown", closeSortOnEscape);
        mounted.delete(element);
      },
    };
    mounted.set(element, widget);
    (metadata ||= api("/api/catalog/facets").catch(() => { metadata = null; return {}; })).then(answer => {
      if (closed) return;
      definition = answer.facets || {};
      facetControls();
      chips();
    });
    chips();
    showSort();
    if (model.result) show(model.result);
    void load();
    return widget;
  }
  return { mount, stateFor, cardLabel, navigation: trigger => mounted.get(trigger.closest(".card-search"))?.navigation(trigger) };
})();
