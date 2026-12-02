"use strict";

window.DeckAcquisition = (() => {
  const mounted = new WeakMap();
  const officialSource = "https://steamcommunity.com/app/1150640/discussions/0/1871749460500586614/";

  function odds(pool, upper = false) {
    return upper ? pool.upper_probability : pool.probability;
  }

  function combine(left, right) {
    const cap = left.length - 1;
    const result = left.map(() => 0);
    for (let i = 0; i <= cap; i++) {
      for (let j = 0; j <= cap; j++) {
        result[Math.min(cap, i + j)] += left[i] * right[j];
      }
    }
    return result;
  }

  function repeated(pool, count, target, upper) {
    const chance = odds(pool, upper);
    let remaining = pool.slots * count;
    let distribution = [1, ...Array(target).fill(0)];
    let power = [1 - chance, chance, ...Array(target - 1).fill(0)];
    while (remaining) {
      if (remaining % 2) distribution = combine(distribution, power);
      power = combine(power, power);
      remaining = Math.floor(remaining / 2);
    }
    return distribution;
  }

  function probabilities(pack, count, target, upper = false) {
    const sequence = (size, ceiling) => combine(repeated(pack.common, size, target, ceiling),
      repeated(pack.rare, size, target, ceiling));
    const distribution = upper && count > 1 ? combine(sequence(1, false), sequence(count - 1, true))
      : sequence(count, false);
    return { atLeastOne: Math.min(1, distribution.slice(1).reduce((sum, value) => sum + value, 0)),
      complete: Math.min(1, distribution[target]) };
  }

  function mount(element, options) {
    if (!element) return null;
    mounted.get(element)?.destroy();
    const { api, lang, state: memory = {}, hrefForPack } = options;
    const english = lang === "en";
    const locale = english ? "en-US" : "pt-BR";
    const word = (pt, en) => english ? en : pt;
    const number = new Intl.NumberFormat(locale);
    const percentage = new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 2 });
    const cost = value => number.format(value) + " DP";
    const percent = value => value > 0 && value < 0.0001 ? "< " + percentage.format(0.0001)
      : value > 0.9999 ? "≈ " + percentage.format(1) : percentage.format(value);
    const asset = name => companionAssetRoot + "art/" + name;
    const parent = element.closest("details");
    const events = new AbortController();
    const cache = new Map();
    let model = {};
    let card;
    let data;
    let pending;
    let contextKey;
    let cardListKey;
    let lastError = false;

    element.classList.add("acquisition-planner");
    element.innerHTML = `
      <p class="acquisition-message" data-acq="status" role="status"></p>
      <button class="button small acquisition-retry" data-acq="retry" type="button" hidden>${word("Tentar novamente", "Retry")}</button>
      <div class="acquisition-content" data-acq="content" hidden>
        <div class="acquisition-target">
          <img class="acquisition-target-image" data-acq="card-art" alt="" width="58" height="84" loading="lazy" decoding="async">
          <div class="acquisition-target-copy">
            <label class="acquisition-field">
              <span>${word("Carta faltante", "Missing card")}</span>
              <select data-acq="card"></select>
            </label>
            <div class="acquisition-target-meta">
              <span data-acq="missing"></span>
              <button class="button small" data-acq="card-link" data-action="card" type="button">${word("Ver carta", "View card")}</button>
            </div>
          </div>
        </div>
        <div class="acquisition-sources" data-acq="sources">
          <label class="acquisition-field">
            <span class="acquisition-source-label"><img src="${asset("filter-pack.webp")}" alt="" width="20" height="20">${word("Booster de origem", "Source booster")}</span>
            <select data-acq="pack" disabled></select>
          </label>
          <div class="acquisition-source-meta">
            <span data-acq="pack-state"></span>
            <a class="acquisition-pack-link" data-acq="pack-link" hidden>${word("Ver booster", "View booster")}</a>
          </div>
        </div>
        <div class="acquisition-scenario" data-acq="scenario" hidden>
          <div class="acquisition-quantity">
            <label class="acquisition-field">
              <span>${word("Quantidade de boosters", "Number of boosters")}</span>
              <input data-acq="quantity" type="number" min="1" step="1" inputmode="numeric" value="1" aria-describedby="acquisition-limit">
            </label>
            <div class="acquisition-presets" role="group" aria-label="${word("Quantidades sugeridas", "Suggested quantities")}">
              <button class="button small" type="button" data-acq-quantity="1" aria-pressed="false">1</button>
              <button class="button small" type="button" data-acq-quantity="5" aria-pressed="false">5</button>
              <button class="button small" type="button" data-acq-quantity="10" aria-pressed="false">10</button>
              <button class="button small" type="button" data-acq-quantity="max">${word("Máximo", "Maximum")}</button>
            </div>
          </div>
          <p class="acquisition-limit" id="acquisition-limit" data-acq="limit"></p>
          <dl class="acquisition-budget">
            <div><dt>${word("Custo", "Cost")}</dt><dd data-acq="cost"></dd></div>
            <div><dt data-acq="budget-label">${word("Saldo após", "Balance after")}</dt><dd data-acq="remainder"></dd></div>
          </dl>
          <section class="acquisition-outcome" aria-labelledby="acquisition-result-label" aria-live="polite" aria-atomic="true">
            <h3 id="acquisition-result-label">${word("Chance estimada", "Estimated odds")}</h3>
            <p class="acquisition-outcome-note" data-acq="projection-note" hidden>${word("Projeção conservadora para esta quantidade.", "Conservative projection for this quantity.")}</p>
            <dl class="acquisition-metrics">
              <div>
                <dt>${word("Conseguir pelo menos uma", "Get at least one")}</dt>
                <dd data-acq="first"></dd>
                <progress data-acq="first-meter" max="1" aria-hidden="true" value="0"></progress>
              </div>
              <div data-acq="completion">
                <dt data-acq="completion-label"></dt>
                <dd data-acq="complete"></dd>
                <progress data-acq="complete-meter" max="1" aria-hidden="true" value="0"></progress>
              </div>
            </dl>
          </section>
          <details class="acquisition-model">
            <summary>${word("Como a chance é estimada", "How the odds are estimated")}</summary>
            <div class="acquisition-method">
              <p>${word("Cada booster tem 7 cartas regulares e 1 rara. Na versão Steam analisada, cada entrada tem peso 10 até 2 cópias e peso 1 a partir de 3 no contador usado pela loja. O jogo atualiza os pesos entre boosters.", "Each pack has 7 regular cards and 1 rare. In the Steam build analyzed, each entry has weight 10 up to 2 copies and weight 1 at 3 or more in the shop’s counter. The game updates the weights between packs.")}</p>
              <p>${word("Para dizer quantas cópias faltam no baralho, o Companion também conta as cartas iniciais do acervo.", "To show how many copies are missing from your deck, Companion also counts cards in the starting collection.")}</p>
              <p>${word("O cálculo inclui o viés numérico do gerador da versão Steam e trata os sorteios como independentes. Para várias aberturas, a estimativa principal mantém o acervo atual como referência. A chance pode subir se as outras cartas atingirem o limite durante a sequência.", "The calculation includes the numerical bias of the Steam build's generator and treats draws as independent. For multiple packs, the main estimate uses your current collection as a reference. The odds can rise if other cards reach their cap during the sequence.")}</p>
              <ul class="acquisition-draws" data-acq="draws"></ul>
              <p data-acq="upper" hidden></p>
              <a href="${officialSource}" target="_blank" rel="noopener noreferrer">${word("Explicação da Konami na Steam", "Konami's explanation on Steam")}</a>
            </div>
          </details>
        </div>
      </div>`;

    const part = key => element.querySelector('[data-acq="' + key + '"]');
    const input = part("quantity");
    const presets = Array.from(element.querySelectorAll("[data-acq-quantity]"));
    const shown = () => !parent || parent.open;
    const openPack = pack => hrefForPack?.(pack.id) || "#packs/" + pack.id;
    const selectedPack = () => data?.packs?.find(pack => pack.id === memory.packId);
    const quantity = () => memory.quantity;
    const availableDp = () => Number.isSafeInteger(data?.dp) && data.dp >= 0 ? data.dp
      : Number.isSafeInteger(model.balance) && model.balance >= 0 ? model.balance : null;

    function budgetDp() {
      const balance = availableDp();
      if (balance === null) return null;
      const requested = model.budget == null || model.budget === "" ? null : Number(model.budget);
      return Number.isSafeInteger(requested) && requested >= 0 ? Math.min(balance, requested) : balance;
    }

    const purchaseAvailable = pack => data?.shop_open === true && pack.unlock === "unlocked";

    function maxPacks(pack) {
      const budget = budgetDp();
      if (!Number.isSafeInteger(pack?.price) || pack.price <= 0 || budget === null) return 0;
      const maximum = Math.floor(budget / pack.price);
      return purchaseAvailable(pack) && Number.isSafeInteger(pack.max_affordable)
        ? Math.min(maximum, pack.max_affordable) : maximum;
    }

    function status(message, retry = false) {
      part("status").textContent = message;
      part("status").hidden = !message;
      part("retry").hidden = !retry;
    }

    function setTarget() {
      part("card").value = String(card.id);
      const preview = part("card-art");
      const source = card.image ? "/api/cards/" + card.id + "/image?size=full" : asset("card-back.png");
      if (preview.dataset.source !== source) {
        preview.dataset.source = source;
        preview.src = source;
      }
      part("card-link").dataset.id = card.id;
      part("missing").textContent = number.format(card.missing) + (card.missing === 1
        ? word(" cópia faltante", " copy missing") : word(" cópias faltantes", " copies missing"));
    }

    function errorMessage(code) {
      if (code === "inventory" || code === "save_unavailable" || code === "save_corrupt") {
        return word("Conecte um save atualizado para incluir seu acervo na estimativa.", "Connect a current save to include your collection in the estimate.");
      }
      if (code === "copies_limit") return word("Confira quantas cópias ainda faltam no baralho.", "Check how many copies are still missing from the deck.");
      if (code === "pools") return word("Os dados de sorteio deste booster estão incompletos.", "The draw data for this booster is incomplete.");
      if (code === "card_missing") return word("A carta não foi encontrada no catálogo.", "The card could not be found in the catalog.");
      if (code === "catalog_unavailable") return word("O catálogo de boosters está indisponível.", "The booster catalog is unavailable.");
      return word("Não foi possível carregar a estimativa.", "Could not load the estimate.");
    }

    function packLabel(pack) {
      const suffix = pack.unlock === "locked" ? word("Bloqueado", "Locked")
        : pack.unlock !== "unlocked" ? word("Desbloqueio desconhecido", "Unlock unknown") : "";
      return [pack.name, Number.isSafeInteger(pack.price) && pack.price > 0 ? cost(pack.price) : "", suffix]
        .filter(Boolean).join(" · ");
    }

    function drawSources() {
      const select = part("pack");
      const packs = data?.packs || [];
      select.replaceChildren();
      select.disabled = !packs.length;
      part("sources").hidden = !packs.length;
      if (!packs.length) {
        part("scenario").hidden = true;
        return;
      }
      const best = packs.find(pack => pack.unlock === "unlocked" && pack.status === "available" && maxPacks(pack) > 0)
        || packs.find(pack => pack.unlock === "unlocked")
        || packs.find(pack => pack.status === "available") || packs[0];
      const selection = selectedPack() || best;
      memory.packId = selection.id;
      select.replaceChildren(...packs.map(pack => new Option(packLabel(pack), String(pack.id))));
      select.value = String(memory.packId);
      drawPack();
    }

    function drawPack() {
      const pack = selectedPack();
      part("scenario").hidden = !pack || pack.status !== "available";
      if (!pack) return;
      const packLink = part("pack-link");
      packLink.hidden = false;
      packLink.href = openPack(pack);
      const state = data?.shop_open === false ? word("Loja bloqueada", "Shop locked")
        : pack.unlock === "locked" ? word("Booster bloqueado", "Booster locked")
        : pack.unlock !== "unlocked" ? word("Desbloqueio desconhecido", "Unlock unknown") : "";
      part("pack-state").textContent = state || (pack.status !== "available" ? errorMessage(pack.code) : "");
      if (pack.status !== "available") {
        status(errorMessage(pack.code));
        return;
      }
      status("");
      const maximum = maxPacks(pack);
      input.max = Math.max(1, maximum);
      input.disabled = !maximum;
      setQuantity(quantity() || 1);
    }

    function setQuantity(value, writeInput = true) {
      const pack = selectedPack();
      if (!pack || pack.status !== "available") return;
      const maximum = maxPacks(pack);
      const count = Number.isFinite(value) ? Math.min(Math.max(1, maximum), Math.max(1, Math.trunc(value))) : 1;
      memory.quantity = count;
      if (writeInput) input.value = String(count);
      for (const preset of presets) {
        const target = preset.dataset.acqQuantity === "max" ? maximum : Number(preset.dataset.acqQuantity);
        preset.disabled = !maximum || target > maximum;
        if (preset.hasAttribute("aria-pressed")) {
          preset.setAttribute("aria-pressed", String(!preset.disabled && count === target));
        }
      }
      const budget = budgetDp();
      const balance = availableDp();
      const total = Number.isSafeInteger(pack.price) && pack.price > 0 ? pack.price * count : null;
      const shopAvailable = purchaseAvailable(pack);
      const hint = maximum
        ? word("Cabem até ", "You can budget up to ") + number.format(maximum) + (maximum === 1
          ? word(" booster", " booster") : word(" boosters", " boosters")) + " · " + cost(budget)
        : word("Sem DP suficiente para comprar. A chance abaixo considera um booster.", "You cannot afford this booster. The odds below are for one pack.");
      part("limit").textContent = maximum && !shopAvailable
        ? hint + word(" · Projeção para quando liberar", " · Projection for when it unlocks") : hint;
      part("cost").textContent = total === null ? "—" : cost(total);
      part("budget-label").textContent = budget < balance
        ? word("Orçamento após", "Budget after") : word("Saldo após", "Balance after");
      part("remainder").textContent = total === null || budget === null || total > budget || !shopAvailable
        ? "—" : cost(budget - total);
      drawOdds(pack, count);
    }

    function drawOdds(pack, count) {
      if (!pack.common || !pack.rare) return;
      const { atLeastOne, complete } = probabilities(pack, count, card.missing);
      part("first").textContent = percent(atLeastOne);
      part("first-meter").value = atLeastOne;
      part("projection-note").hidden = count === 1;
      part("completion").hidden = card.missing <= 1;
      part("completion-label").textContent = word("Conseguir as ", "Get all ") + number.format(card.missing)
        + word(" cópias faltantes", " missing copies");
      part("complete").textContent = percent(complete);
      part("complete-meter").value = complete;
      const rows = [[pack.common, word("Regulares", "Regular")], [pack.rare, word("Raras", "Rare")]];
      part("draws").replaceChildren(...rows.map(([pool, title]) => {
        const row = document.createElement("li");
        row.textContent = title + " · " + percent(odds(pool)) + word(" por sorteio", " per draw")
          + " · " + number.format(pool.slots) + word(" por booster", " per pack");
        return row;
      }));
      const upper = part("upper");
      upper.hidden = count === 1;
      if (count > 1) {
        const ceiling = probabilities(pack, count, card.missing, true);
        upper.textContent = word("Teto do modelo se as outras cartas já estiverem no limite após o primeiro booster", "Model ceiling if all other cards are capped after the first pack")
          + " · " + percent(ceiling.atLeastOne) + word(" para pelo menos uma", " for at least one")
          + (card.missing > 1 ? " · " + percent(ceiling.complete) + word(" para completar", " to finish") : "");
      }
    }

    function showResult(result) {
      data = result;
      drawSources();
      if (!result.packs?.length) {
        status(result.status === "unavailable" ? errorMessage(result.code)
          : word("Nenhum booster conhecido contém esta carta.", "No known booster contains this card."));
      }
    }

    async function load(retry = false) {
      if (!card || !shown() || pending || lastError && !retry) return;
      const key = card.id + ":" + card.missing;
      if (!retry && cache.has(key)) {
        if (data !== cache.get(key)) showResult(cache.get(key));
        return;
      }
      const controller = new AbortController();
      pending = controller;
      lastError = false;
      status(word("Buscando boosters desta carta…", "Finding boosters for this card…"));
      try {
        const result = await api("/api/pack-studio/card-odds?card_id=" + card.id + "&copies=" + card.missing,
          { signal: controller.signal });
        if (pending !== controller || controller.signal.aborted || events.signal.aborted) return;
        if (!result) throw new Error("empty response");
        cache.set(key, result);
        showResult(result);
      } catch {
        if (pending === controller && !controller.signal.aborted && !events.signal.aborted) {
          lastError = true;
          status(errorMessage(), true);
        }
      } finally {
        if (pending === controller) pending = null;
      }
    }

    function resetSources() {
      pending?.abort();
      pending = null;
      data = null;
      lastError = false;
      drawSources();
    }

    function update(next) {
      if (events.signal.aborted) return;
      const before = contextKey;
      const oldCard = card;
      const oldBudget = model.budget;
      model = { ...model, ...next };
      contextKey = String(model.revision ?? "") + ":" + String(model.balance ?? "");
      if (before !== contextKey) cache.clear();
      const cards = model.cards;
      const hasCards = Boolean(cards?.length);
      part("content").hidden = !hasCards;
      if (!hasCards) {
        card = null;
        cardListKey = null;
        cache.clear();
        resetSources();
        status(cards === null ? errorMessage("inventory") : word("Seu acervo cobre todas as cartas deste baralho.", "Your collection covers every card in this deck."));
        return;
      }
      const key = JSON.stringify(cards.map(item => [item.id, item.name, item.missing]));
      if (cardListKey !== key) {
        cardListKey = key;
        part("card").replaceChildren(...cards.map(item => new Option(item.name + " · ×" + item.missing, String(item.id))));
      }
      card = cards.find(item => item.id === memory.cardId) || cards[0];
      memory.cardId = card.id;
      setTarget();
      if (before !== contextKey || oldCard?.id !== card.id || oldCard?.missing !== card.missing) {
        resetSources();
        status("");
      } else if (oldBudget !== model.budget && data) {
        drawPack();
      }
      void load();
    }

    element.addEventListener("change", event => {
      const control = event.target;
      if (control === part("card")) {
        memory.cardId = Number(control.value);
        memory.packId = null;
        update({});
      } else if (control === part("pack")) {
        memory.packId = Number(control.value);
        drawPack();
      } else if (control === input) {
        setQuantity(input.valueAsNumber);
      }
    }, { signal: events.signal });
    input.addEventListener("input", () => {
      if (input.value) setQuantity(input.valueAsNumber, false);
    }, { signal: events.signal });
    element.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (button === part("retry")) void load(true);
      const preset = button?.dataset.acqQuantity;
      if (preset) setQuantity(preset === "max" ? maxPacks(selectedPack()) : Number(preset));
    }, { signal: events.signal });
    part("card-art").addEventListener("error", () => {
      const preview = part("card-art");
      const fallback = asset("card-back.png");
      if (preview.getAttribute("src") !== fallback) preview.src = fallback;
    }, { signal: events.signal });
    parent?.addEventListener("toggle", () => {
      if (parent.open) void load();
      else {
        pending?.abort();
        pending = null;
      }
    }, { signal: events.signal });

    const session = {
      update,
      destroy() {
        resetSources();
        events.abort();
        mounted.delete(element);
      },
    };
    mounted.set(element, session);
    update(options);
    return session;
  }

  return { mount, probabilities };
})();
