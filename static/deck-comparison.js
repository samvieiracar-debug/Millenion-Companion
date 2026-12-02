"use strict";

const DeckComparison = (() => {
  const targetsByDeck = new Map();
  const plural = key => prefs.lang === "en" ? { main: "Main", extra: "Extra", side: "Side" }[key] : t(key);
  const frequencies = cards => {
    const counts = new Map();
    for (const id of cards) counts.set(id, (counts.get(id) || 0) + 1);
    return counts;
  };

  function probability(size, hits, draws) {
    if (!size || !hits || !draws) return 0;
    let miss = 1;
    for (let i = 0; i < Math.min(size, draws); i++) {
      miss *= Math.max(0, size - hits - i) / (size - i);
    }
    return 1 - miss;
  }
  function formatPercent(value) {
    return Intl.NumberFormat(locale(), { style: "percent", maximumFractionDigits: 1 }).format(value);
  }
  function metrics(deck) {
    const composition = ["monster", "spell", "trap", "unknownCards"];
    const summoning = ["fusion", "synchro", "xyz", "link", "unknownCards"];
    const type = new Map(composition.map(key => [key, 0]));
    const extra = new Map(summoning.map(key => [key, 0]));
    const curve = new Map();
    const increment = (collection, key) => collection.set(key, (collection.get(key) || 0) + 1);
    for (const id of deck.main) {
      const card = state.cards.get(id);
      increment(type, type.has(card?.type) ? card.type : "unknownCards");
    }
    for (const id of deck.extra) {
      const card = state.cards.get(id);
      const flags = card?.subtypes || [card?.subtype];
      increment(extra, summoning.find(key => flags.includes(key)) || "unknownCards");
    }
    for (const id of [...deck.main, ...deck.extra]) {
      const card = state.cards.get(id);
      for (const group of ["level", "rank", "link"]) {
        if (Number.isInteger(card?.[group])) increment(curve, group + "/" + card[group]);
      }
    }
    return { type, extra, curve };
  }
  function chart(id, title, decks, scores, keys, label) {
    const labels = keys.map(label);
    const datasets = decks.map((deck, i) => ({ label: deck.name || t("unnamed"), literal: true, color: i ? "cyan" : "gold",
      values: keys.map(key => scores[i].get(key) || 0) }));
    return chartShowcase(id, title, labels.length ? { type: "bar", labels, datasets } : null,
      [t("type"), ...datasets.map(row => row.label)],
      keys.map((_, i) => [labels[i], ...datasets.map(dataset => n(dataset.values[i]))]),
      { literalColumns: true, emptyLabel: "noCards" });
  }
  function targetSet(deckId) {
    if (!targetsByDeck.has(deckId)) targetsByDeck.set(deckId, new Set());
    return targetsByDeck.get(deckId);
  }
  function chances(deckId, deck) {
    const chosen = targetSet(deckId);
    const hits = deck.main.filter(id => chosen.has(id)).length;
    const area = deck.main.length;
    return '<div class="comparison-probabilities"><div><strong>' + (hits ? formatPercent(probability(area, hits, 5)) : "—")
      + '</strong><small>' + esc(t("handFive")) + '</small></div><div><strong>' + (hits ? formatPercent(probability(area, hits, 6)) : "—")
      + '</strong><small>' + esc(t("handSix")) + '</small></div></div>';
  }
  function handPanel(deckId, deck, side) {
    const check = targetSet(deckId);
    const cards = [...frequencies(deck.main)].sort(([a], [b]) => cardName(a).localeCompare(cardName(b), locale()));
    return '<section class="panel comparison-hand"><h3>' + esc(deck.name || t("unnamed")) + '</h3>'
      + '<div id="compare-hand-' + side + '">' + chances(deckId, deck) + '</div>'
      + '<details><summary>' + esc(t("handTargets")) + '</summary><div class="comparison-targets">'
      + cards.map(([id, copies]) => '<label class="check"><input type="checkbox" data-hand-side="' + side + '" data-hand-card="' + Number(id)
        + '"' + (check.has(id) ? " checked" : "") + '><span>' + esc(cardName(id)) + ' · ×' + n(copies) + '</span></label>').join("")
      + '</div></details></section>';
  }
  function render(decks, ids) {
    const [left, right] = decks;
    if (!left || !right) return empty("choosePair");
    const scores = decks.map(metrics);
    const copies = decks.map(deck => frequencies(sections.flatMap(key => deck[key])));
    const overlapping = [...copies[0]].filter(([id]) => copies[1].has(id));
    const shared = overlapping.reduce((count, [id, value]) => count + Math.min(value, copies[1].get(id)), 0);
    const union = key => [...new Set(scores.flatMap(metrics => [...metrics[key].keys()]))];
    const curve = union("curve").sort((a, b) => {
      const [groupA, valueA] = a.split("/");
      const [groupB, valueB] = b.split("/");
      return ["level", "rank", "link"].indexOf(groupA) - ["level", "rank", "link"].indexOf(groupB) || Number(valueA) - Number(valueB);
    });
    const curveLabel = value => {
      const [group, number] = value.split("/");
      const copy = group === "rank" ? (prefs.lang === "en" ? "Rank" : "Classe") : t(group);
      return copy + " " + n(number);
    };
    return '<div class="comparison-summary">' + decks.map(deck => '<div class="kpi"><span class="label">' + esc(deck.name || t("unnamed"))
      + '</span><strong>' + deckSize(deck) + '</strong><small>' + sections.map(plural).map(esc).join(" · ") + '</small></div>').join("")
      + kpi("sharedCards", n(overlapping.length), n(shared) + " · " + t("duplicatedCards")) + '</div>'
      + '<div class="showcase-charts section-gap">' + chart("deck-types", "compareProfile", decks, scores.map(item => item.type), union("type"), t)
      + chart("deck-extra", "compareInvocations", decks, scores.map(item => item.extra), union("extra"), summonLabel)
      + chart("deck-curve", "compareCurve", decks, scores.map(item => item.curve), curve, curveLabel) + "</div>"
      + '<h2 class="section-gap">' + esc(t("handCompare")) + '</h2><p class="status-text">' + esc(t("handPick"))
      + '</p><div class="comparison-hands">'
      + decks.map((deck, i) => handPanel(ids[i], deck, i)).join("") + '</div>'
      + '<p class="comparison-note muted">' + esc(t("winUnavailable")) + '</p>';
  }
  function summonLabel(key) {
    return prefs.lang === "en"
      ? { fusion: "Fusion", synchro: "Synchro", xyz: "Xyz", link: "Link" }[key] || t(key)
      : { fusion: "Fusão", synchro: "Sincro", xyz: "Xyz", link: "Link" }[key] || t(key);
  }
  function toggle(side, card, checked, ids) {
    const deckId = ids[side];
    const deck = findDeck(deckId);
    if (!deck || !deck.main.includes(card)) return;
    const selection = targetSet(deckId);
    if (checked) selection.add(card);
    else selection.delete(card);
    ids.forEach((id, index) => {
      if (id === deckId) {
        const area = $("compare-hand-" + index);
        if (area) area.innerHTML = chances(id, deck);
        const checkbox = document.querySelector('[data-hand-side="' + index + '"][data-hand-card="' + card + '"]');
        if (checkbox) checkbox.checked = checked;
      }
    });
  }
  return { render, toggle, probability };
})();
