/* Shared save activity presentation for History, Home, and booster views. */
const Activity = (() => {
  const labels = {
    all: ["Todos", "All"],
    duels: ["Duelos e recompensas", "Duels and rewards"],
    collection: ["Coleção", "Collection"],
    dp: ["Movimentações de DP", "DP changes"],
    unlocks: ["Baralhos e desbloqueios", "Decks and unlocks"],
    boosters: ["Aberturas de boosters", "Booster openings"],
    save: ["Outros registros do save", "Other save changes"],
    observed: ["Observado no save", "Observed in save"],
    companion: ["Gravado pelo Companion", "Saved by Companion"],
    inferred: ["Inferência", "Inference"],
    legacy: ["Importado do protótipo", "Imported from prototype"],
    category: ["Categoria", "Category"],
    evidence: ["Evidência", "Evidence"],
    duel_wins: ["Vitórias registradas", "Wins recorded"],
    duel_played: ["Duelos concluídos", "Duels completed"],
    duel_rewards: ["Recompensas de campanha", "Campaign rewards"],
    campaign: ["Progresso de campanha atualizado", "Campaign progress updated"],
    cards_added: ["Cartas adicionadas à coleção", "Cards added to the collection"],
    probable: ["Abertura provável", "Probable opening"],
    booster_opened: ["Booster aberto pelo Companion", "Booster opened by Companion"],
    booster_batch_opened: ["Lote aberto pelo Companion", "Booster batch opened by Companion"],
    booster_label: ["Booster", "Booster"],
    receipt: ["Ver cartas e DP gastos", "View cards and DP spent"],
    opening_cost: ["DP gastos", "DP spent"],
    opening_added: ["Adicionada", "Added"],
    opening_capped: ["Limite de cópias", "Copy limit reached"],
    opening_rare: ["Rara", "Rare"],
    net_dp: ["Variação líquida de DP", "Net DP change"],
    acquired: ["Cópias adicionadas", "Copies added"],
    removed: ["Cópias removidas", "Copies removed"],
    wins: ["Vitórias", "Wins"],
    played: ["Duelos", "Duels"],
    details: ["Evidência da abertura provável", "Evidence for the probable opening"],
    interval: ["Intervalo entre saves", "Interval between saves"],
    interval_unknown: ["Intervalo entre saves indisponível", "Time between saves unavailable"],
    gain_list: ["Cartas adicionadas no intervalo", "Cards added during the interval"],
    gain_list_unknown: ["A origem não detalha todas as cópias adicionadas.", "The source does not list every copy added."],
    legacy_method: ["Estimativa do protótipo baseada na queda de DP e no ganho de cartas.",
      "Prototype estimate based on a drop in DP and copies gained."],
    empty: ["Nenhum evento registrado.", "No recorded activity."],
    no_match: ["Nenhum evento corresponde aos filtros.", "No activity matches these filters."],
    more: ["Carregar eventos anteriores", "Load older activity"],
    loading: ["Carregando histórico…", "Loading history…"],
    error: ["Não foi possível carregar o histórico.", "Could not load history."],
    retry: ["Tentar novamente", "Retry"],
  };
  const categories = ["all", "duels", "collection", "dp", "unlocks", "boosters", "save"];
  const evidenceTypes = ["all", "observed", "companion", "inferred", "legacy"];
  const escapes = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = value => String(value ?? "").replace(/[&<>"']/g, token => escapes[token]);

  function translations(lang) {
    const en = lang === "en";
    const locale = en ? "en-US" : "pt-BR";
    const number = new Intl.NumberFormat(locale);
    const signed = new Intl.NumberFormat(locale, { signDisplay: "exceptZero" });
    const when = new Intl.DateTimeFormat(locale, { dateStyle: "short", timeStyle: "short" });
    const precise = new Intl.DateTimeFormat(locale, { dateStyle: "short", timeStyle: "medium" });
    return {
      t: key => labels[key]?.[en ? 1 : 0] ?? "",
      n: value => number.format(value),
      signed: value => signed.format(value),
      date(value, withSeconds = false) {
        const date = new Date(value);
        return value && Number.isFinite(date.getTime()) ? (withSeconds ? precise : when).format(date) : "";
      },
    };
  }

  function control(t, id, caption, values, selection) {
    return '<label for="' + id + '"><span>' + esc(t(caption)) + '</span><select id="' + id + '">'
      + values.map(value => '<option value="' + value + '"' + (value === selection ? " selected" : "") + '>'
        + esc(t(value)) + '</option>').join("") + '</select></label>';
  }

  function tag(label, type = "category") {
    return '<span class="activity-tag activity-tag--' + type + '">' + esc(label) + '</span>';
  }

  function facts(item, tr) {
    const values = [];
    if (item.dp_delta) values.push(tr.t("net_dp") + " " + tr.signed(item.dp_delta));
    if (item.cards_added) values.push(tr.t("acquired") + " " + tr.signed(item.cards_added));
    if (item.cards_removed) values.push(tr.t("removed") + " " + tr.signed(-item.cards_removed));
    if (item.duel_delta?.played) values.push(tr.t("played") + " " + tr.signed(item.duel_delta.played));
    if (item.duel_delta?.wins) values.push(tr.t("wins") + " " + tr.signed(item.duel_delta.wins));
    return values.length ? '<p class="activity-facts">' + esc(values.join(" · ")) + '</p>' : "";
  }

  function detail(item, tr, cardName) {
    const interval = item.interval;
    const intervalText = interval ? tr.t("interval") + " · " + tr.date(interval.from, true)
      + " → " + tr.date(interval.to, true) : tr.t("interval_unknown");
    const gains = item.card_gains || [];
    const cards = gains.map(({ id, delta }) => {
      const label = cardName?.(id) || "#" + id;
      return '<li><button type="button" class="activity-card-link" data-action="card" data-id="' + esc(id)
        + '">' + esc(label) + '</button> ×' + tr.n(delta) + '</li>';
    }).join("");
    const listedCopies = gains.reduce((copies, change) => copies + change.delta, 0);
    return '<details class="activity-details" data-detail-key="activity-' + esc(item.id) + '"><summary>' + esc(tr.t("details")) + '</summary><div>'
      + '<p>' + esc(tr.t("net_dp")) + ' <strong>' + esc(tr.signed(item.dp_delta)) + ' DP</strong></p>'
      + '<p>' + esc(intervalText) + '</p>'
      + (cards ? '<p>' + esc(tr.t("gain_list")) + '</p><ul data-card-list="activity-gains-' + esc(item.id) + '">' + cards + '</ul>' : "")
      + (listedCopies < item.cards_added ? '<p>' + esc(tr.t("gain_list_unknown")) + '</p>' : "")
      + (item.evidence.includes("legacy") ? '<p>' + esc(tr.t("legacy_method")) + '</p>' : "")
      + '</div></details>';
  }

  function receiptDetail(item, tr, cardName) {
    const opening = item.opening;
    const cards = draw => draw.map(card => {
      const label = cardName?.(card.id) || "#" + card.id;
      const status = tr.t(card.credited ? "opening_added" : "opening_capped");
      return '<li><button type="button" class="activity-card-link" data-action="card" data-id="' + esc(card.id)
        + '">' + esc(label) + '</button> · ' + esc(status)
        + (card.rarity === "rare" ? ' · ' + esc(tr.t("opening_rare")) : '') + '</li>';
    }).join("");
    const boosters = opening.boosters || [opening];
    return '<details class="activity-details" data-detail-key="activity-' + esc(item.id) + '"><summary>'
      + esc(tr.t("receipt")) + '</summary><div data-card-list="activity-receipt-' + esc(item.id) + '"><p>' + esc(tr.t("opening_cost")) + ' <strong>'
      + tr.n(opening.cost_dp) + '</strong></p>' + boosters.map((booster, index) =>
        '<p><strong>' + (boosters.length > 1 ? esc(tr.t("booster_label") + " " + tr.n(index + 1)) + ' · ' : '')
        + esc(booster.pack_name || "#" + booster.pack_id) + '</strong></p><ul>' + cards(booster.cards) + '</ul>').join("")
      + '</div></details>';
  }

  function itemView(item, tr, options) {
    const { summary, cardName, category = "all", evidence = "all" } = options;
    const inferred = item.evidence.includes("inferred");
    const boosterFirst = inferred && (category === "boosters" || (category === "all" && evidence !== "observed"));
    const title = boosterFirst ? "probable" : category === "all" || item.categories[0] === category
      ? (item.opening?.boosters?.length > 1 ? "booster_batch_opened" : item.title) : category;
    const badges = boosterFirst ? [] : [tag(tr.t("observed"), "observed")];
    if (item.opening) badges.push(tag(tr.t("companion"), "category"));
    if (inferred) badges.push(tag(tr.t(boosterFirst ? "inferred" : "probable"), "inferred"));
    if (item.evidence.includes("legacy")) badges.push(tag(tr.t("legacy"), "legacy"));
    const related = item.categories.filter(key => key !== "boosters" && key !== title
      && (key !== item.categories[0] || boosterFirst));
    badges.push(...related.map(key => tag(tr.t(key))));
    const time = item.saved_at || item.detected_at;
    return '<li class="activity-item' + (boosterFirst ? ' activity-item--inferred' : '') + '"><div class="activity-item-header">'
      + '<strong>' + esc(tr.t(title)) + '</strong><time datetime="' + esc(time) + '">' + esc(tr.date(time)) + '</time></div>'
      + '<div class="activity-tags">' + badges.join("") + '</div>' + facts(item, tr)
      + (!summary && item.opening ? receiptDetail(item, tr, cardName) : '')
      + (!summary && inferred ? detail(item, tr, cardName) : '') + '</li>';
  }

  function list(items, options = {}) {
    const tr = translations(options.lang);
    if (!items?.length) return '<p class="empty">' + esc(tr.t(options.filtered ? "no_match" : "empty")) + '</p>';
    return '<ul class="activity-list">' + items.map(item => itemView(item, tr, options)).join("") + '</ul>';
  }

  function views(options) {
    const { category = "all", evidence = "all", items, next_before, loading, error, lang } = options;
    const { t } = translations(lang);
    const filtered = category !== "all" || evidence !== "all";
    const controls = '<div class="activity-filters">' + control(t, "activity-category", "category", categories, category)
      + control(t, "activity-evidence", "evidence", evidenceTypes, evidence) + '</div>';
    const content = items?.length || (!loading && !error) ? list(items, { ...options, filtered }) : "";
    const status = loading ? '<p class="status-text" role="status">' + esc(t("loading")) + '</p>'
      : error ? '<div class="activity-status"><p class="status-text" role="alert">' + esc(t("error")) + '</p>'
        + '<button type="button" class="button" data-action="history-retry">' + esc(t("retry")) + '</button></div>' : "";
    const more = next_before != null && !error ? '<div class="pager"><button type="button" class="button" data-action="history-more"'
      + (loading ? " disabled" : "") + '>' + esc(t("more")) + '</button></div>' : "";
    return { controls, body: '<section class="panel activity-panel">' + content + status + more + '</section>' };
  }

  return { list, views };
})();
