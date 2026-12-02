(() => {
  "use strict";

  const labels = {
    monster: ["Monstro", "Monster"], spell: ["Magia", "Spell"], trap: ["Armadilha", "Trap"],
    level: ["Nível", "Level"], rank: ["Classe", "Rank"], link: ["Link", "Link"],
    attack: ["Ataque", "Attack"], defense: ["Defesa", "Defense"], copies: ["Cópias", "Copies"],
    common: ["Comum", "Common"], rare: ["Rara", "Rare"], mixed: ["Comum/Rara", "Common/Rare"], mixedCompact: ["Mista", "Mixed"],
  };
  const language = () => document.documentElement.lang || "pt-BR";
  const word = key => labels[key]?.[language().startsWith("en") ? 1 : 0] || "";
  const safe = value => String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[char]);
  const count = value => Number(value).toLocaleString(language());
  const icon = kind => `<img src="${companionAssetRoot}art/booster-card-${kind}.webp" alt="" width="64" height="64" decoding="async">`;
  const novelty = (label, until) => `<img class="card-novelty" src="${companionAssetRoot}art/card-new.webp"
    alt="${safe(label)}" title="${safe(label)}" width="96" height="96" decoding="async"${until ? ` data-novelty-until="${safe(until)}"` : ""}>`;
  const restrictions = {
    forbidden: ["Proibida · 0 cópias", "Forbidden · 0 copies"],
    limited: ["Limitada · 1 cópia", "Limited · 1 copy"],
    "semi-limited": ["Semilimitada · 2 cópias", "Semi-limited · 2 copies"],
  };
  const hasRestriction = kind => Object.hasOwn(restrictions, kind);
  const restriction = kind => hasRestriction(kind)
    ? `<span class="card-restriction" data-card-restriction="${kind}">${restrictions[kind][language().startsWith("en") ? 1 : 0]}</span>`
    : "";
  const restrictionBadge = kind => hasRestriction(kind)
    ? `<img class="card-restriction-badge" src="${companionAssetRoot}art/filter-game-restrictions.webp"
      alt="" width="128" height="128" decoding="async">`
    : "";
  const rarityLabel = (rarity, compact = false) => {
    const kind = rarity === "both" ? "mixed" : rarity;
    if (!["common", "rare", "mixed"].includes(kind)) return "<span></span>";
    const label = word(kind);
    const name = compact && kind === "mixed"
      ? `<span aria-hidden="true">${word("mixedCompact")}</span><span class="card-summary-hidden-label">${label}</span>`
      : `<span>${label}</span>`;
    return `<span class="card-summary-rarity" title="${label}"><img src="${companionAssetRoot}art/card-rarity-${kind}.webp"
      alt="" width="${kind === "mixed" ? 96 : 64}" height="${kind === "mixed" ? 56 : 64}" decoding="async">${name}</span>`;
  };

  function points(card, field) {
    const value = card[field];
    if (card[field + "_state"] === "variable" || Number.isInteger(value) && value < 0) return "?";
    return Number.isInteger(value) ? count(value) : "";
  }

  function metric(iconName, label, value, abbreviation = "") {
    if (!value) return "";
    return `<span class="card-summary-metric" data-metric="${iconName}" title="${safe(label)}">${icon(iconName)}
      ${abbreviation ? `<span class="card-summary-abbr" aria-hidden="true">${safe(abbreviation)}</span>` : ""}
      <span class="card-summary-hidden-label">${safe(label)} </span><b>${safe(value)}</b></span>`;
  }

  function render(card, {rarity = "", quantity, status = "", showRestriction = false} = {}) {
    const name = card.name || "#" + card.id;
    const kind = word(card.type);
    const ranking = ["link", "rank", "level"].find(field => Number.isInteger(card[field]) && card[field] > 0);
    const stats = card.type === "monster"
      ? (ranking ? metric(ranking === "link" ? "link" : "level", word(ranking), count(card[ranking])) : "")
        + metric("attack", word("attack"), points(card, "attack"), "ATK")
        + (ranking === "link" ? "" : metric("defense", word("defense"), points(card, "defense"), "DEF"))
      : "";
    return `<span class="card-summary"><strong class="card-summary-name" title="${safe(name)}">${icon("name")}<span>${safe(name)}</span></strong>
      ${kind ? `<span class="card-summary-kind">${icon("type")}<span>${safe(kind)}</span></span>` : ""}
      ${stats ? `<span class="card-summary-stats">${stats}</span>` : ""}
      ${rarity || Number.isInteger(quantity) ? `<span class="card-summary-meta">${rarityLabel(rarity, true)}
        ${Number.isInteger(quantity) ? `<b title="${safe(word("copies"))}">×${safe(count(quantity))}</b>` : ""}</span>` : ""}
      ${status ? `<span class="card-summary-status">${safe(status)}</span>` : ""}
      ${showRestriction ? restriction(card.restriction) : ""}</span>`;
  }

  window.CardSummary = {render, novelty, restriction, restrictionBadge, points, rarityLabel};
})();
