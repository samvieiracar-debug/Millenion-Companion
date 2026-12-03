"use strict";

const DuelistDashboard = (() => {
  const labels = {
    title: ["Central do duelista", "Duelist hub"],
    saved: ["Último save", "Last save"],
    previousSave: ["Último save válido", "Last valid save"],
    sessionBalance: ["Saldo do jogo · aguardando save", "In-game balance · save pending"],
    session: ["Sessão", "Session"],
    featured: ["Baralho em destaque", "Featured deck"],
    missingOne: ["cópia faltante", "missing copy"],
    missingMany: ["cópias faltantes", "missing copies"],
    deckComplete: ["A coleção cobre todas as cópias deste baralho.", "Your collection covers all copies in this deck."],
    noDuel: ["Nenhum duelo de campanha registrado.", "No campaign duel recorded."],
    continueDuel: ["Ver ficha do duelo", "View duel details"],
    faces: ["Rostos", "Faces"],
    lastDefeated: ["Último personagem derrotado", "Last defeated character"],
    noDefeated: ["Nenhuma vitória com oponente identificado.", "No win with an identified opponent."],
    browseCollection: ["Ver coleção", "View collection"],
    packShowcase: ["Vitrine de boosters", "Booster showcase"],
    allPacks: ["Todos os boosters", "All boosters"],
    loadingPacks: ["Carregando boosters…", "Loading boosters…"],
    noPacks: ["Boosters indisponíveis nesta instalação.", "Boosters are unavailable for this installation."],
    noUnlockedPacks: ["Nenhum booster desbloqueado no save atual.", "No boosters unlocked in the current save."],
    unknownProgress: ["Progresso indisponível", "Progress unavailable"],
    allCampaigns: ["Ver campanha", "View campaign"],
    normalProgress: ["Normal", "Normal"],
    reverseProgress: ["Reverso", "Reverse"],
  };
  const label = key => labels[key][prefs.lang === "en" ? 1 : 0];

  function deckFan(deck) {
    const ids = featuredCardIds(deck);
    return '<div class="shelf-fan" aria-hidden="true">' + [0, 1, 2].map(i =>
      '<span class="shelf-card">' + cardFace(state.cards.get(ids[i]), "small") + '</span>').join("") + '</div>';
  }

  function deckPanel(deck, key, missing, avatar) {
    const name = deck?.name || t(deck ? "unnamed" : "noDeck");
    const shortage = missing == null || !deck ? "" : `<p class="duelist-deck-shortage">${esc(missing
      ? n(missing) + " " + label(missing === 1 ? "missingOne" : "missingMany")
      : label("deckComplete"))}</p>`;
    const illustration = `<div class="duelist-stage">
      <div class="duelist-stage-portrait" role="img" aria-label="${esc(avatar?.name || t("neutralDeckAvatar"))}"
        data-avatar-id="${esc(avatar?.id ?? "")}">${deckAvatarArt(avatar)}</div>
      ${deck ? `<a class="duelist-fan" href="${esc(deckHref(key))}"
        aria-label="${esc(t("openDeck") + " · " + name)}">${deckFan(deck)}</a>` : ""}</div>`;
    const composition = deck ? `<dl class="duelist-deck-counts">${["main", "extra", "side"].map(part => `<div>
      <dt>${esc(t(part))}</dt><dd>${n(deck[part]?.length ?? 0)}</dd></div>`).join("")}</dl>` : "";
    return `<section class="duelist-feature" aria-labelledby="duelist-deck-title">
      <div class="duelist-feature-text">
        <h2 id="duelist-deck-title">${esc(label("featured"))}</h2>
        <strong class="duelist-deck-name">${esc(name)}</strong>
        ${composition}${shortage}
        <div class="actions">
          ${link(deck ? "openDeck" : "chooseDeck", deckHref(deck ? key : ""), "primary", "arrow")}
          ${link(label("browseCollection"), "#collection")}
          ${missing > 0 ? link("findDeckCards", deckPacksHref(key)) : ""}
        </div>
      </div>${illustration}
    </section>`;
  }

  function duelPanel(duel) {
    const portrait = /^\/api\/campaign\/portraits\/\d+$/.test(duel?.portrait || "") ? duel.portrait : "";
    const description = duel ? `<p class="duelist-duel-name">${esc(duel.name)}</p>
      <p class="duelist-duel-series">${esc(duel.series)}${duel.opponent ? " · " + esc(duel.opponent) : ""}</p>`
      : `<p class="duelist-duel-series">${esc(label("noDuel"))}</p>`;
    return `<section class="duelist-art-panel duelist-last-duel${portrait ? " has-portrait" : ""}" aria-labelledby="duelist-last-title">
      ${portrait ? `<img class="duelist-last-portrait" src="${esc(portrait)}" alt="" decoding="async">` : ""}
      <div class="duelist-last-content">
        <h2 id="duelist-last-title">${esc(t("last_played"))}</h2>
        ${description}
        ${link(duel ? label("continueDuel") : "openCampaign", duel?.href || "#campaign", "small", "arrow")}
      </div>
    </section>`;
  }

  function facesPanel(defeated) {
    const portrait = /^\/api\/campaign\/portraits\/\d+$/.test(defeated?.portrait || "")
      ? defeated.portrait : companionAssetRoot + "art/nav-gallery.webp";
    const card = Number.isInteger(defeated?.id) ? `<a class="duelist-face" href="#gallery/${defeated.id}">
      <img src="${esc(portrait)}" width="55" height="55" alt="" decoding="async">
      <span><small>${esc(label("lastDefeated"))}</small><strong>${esc(defeated.name)}</strong></span>${icon("arrow")}
    </a>` : `<p class="duelist-faces-empty">${esc(label("noDefeated"))}</p>`;
    return `<section class="duelist-art-panel duelist-faces" aria-labelledby="duelist-faces-title">
      <h2 id="duelist-faces-title">${esc(label("faces"))}</h2>${card}</section>`;
  }

  function collectionProgress(inventory) {
    if (inventory?.inventory_status !== "complete" || !(inventory.total_catalog > 0)) {
      return '<span class="duelist-progress-unavailable">' + esc(label("unknownProgress")) + '</span>';
    }
    const total = inventory.total_catalog;
    const distinct = Math.min(total, Math.max(0, inventory.distinct));
    const percent = n(Math.round(1000 * distinct / total) / 10) + "%";
    return '<div class="duelist-progress"><progress max="' + total + '" value="' + distinct + '" aria-label="'
      + esc(t("unique")) + '"></progress><small>' + esc(percent) + '</small></div>';
  }

  function collection(inventory) {
    const title = '<small>' + esc(t("unique")) + '</small><strong>' + n(inventory?.distinct) + '</strong>';
    const total = Number(inventory?.total_catalog) > 0
      ? '<small class="duelist-collection-total">/ ' + n(inventory.total_catalog) + '</small>' : "";
    return '<section class="duelist-collection-overview"><div>' + title + total + '</div>'
      + collectionProgress(inventory) + '</section>';
  }

  function panelHeading(title, action, href) {
    return `<header class="duelist-panel-head"><h2>${esc(title)}</h2>${link(action, href, "small", "arrow")}</header>`;
  }

  function campaignPanel(series) {
    const content = series?.length ? `<div class="duelist-campaign-grid">${series.map((row, index) => {
      const total = Number(row.total);
      const modes = [
        {name: label("normalProgress"), count: row.completed},
        {name: label("reverseProgress"), count: row.reverse_completed, modifier: " is-reverse"},
      ].map(({name, count, modifier = ""}) => {
        const known = Number.isFinite(total) && total > 0 && Number.isFinite(count);
        const done = known ? Math.min(total, Math.max(0, count)) : 0;
        const fraction = known ? `${n(done)} / ${n(total)}` : "—";
        const complete = known && done === total;
        const meter = known
          ? `<progress max="${total}" value="${done}" aria-label="${esc(row.series + " · " + name)}"></progress>` : "";
        return {description: `${name} ${fraction}`, complete, markup:
          `<div class="duelist-campaign-progress${modifier}${complete ? " is-complete" : ""}">
            <span>${esc(name)}</span><strong>${fraction}</strong>${meter}</div>`};
      });
      const progressName = [row.series, ...modes.map(mode => mode.description)].join(" · ");
      return `<a class="duelist-campaign-entry${modes.every(mode => mode.complete) ? " is-complete" : ""}"
        href="#campaign/${index}" aria-label="${esc(progressName)}">
        <div class="duelist-campaign-art" aria-hidden="true">
          <img class="duelist-campaign-frame" src="${companionAssetRoot}art/frame-${index}.webp" alt="" loading="lazy" decoding="async">
          ${seriesLogo(index, true)}
        </div>
        <div class="duelist-campaign-meters">${modes.map(mode => mode.markup).join("")}</div>
      </a>`;
    }).join("")}</div>` : `<p class="empty">${esc(t("noSave"))}</p>`;
    return `<section class="duelist-art-panel duelist-campaign-panel">
      ${panelHeading(t("campaign"), label("allCampaigns"), "#campaign")}${content}</section>`;
  }

  function boosterShowcaseContent(showcase) {
    if (!showcase?.items.length) {
      const message = !showcase ? "loadingPacks" : showcase.status === "available" ? "noUnlockedPacks" : "noPacks";
      return '<p class="empty">' + esc(label(message)) + '</p>';
    }
    return '<div class="duelist-boosters">' + showcase.items.map(pack => {
      const id = Number(pack.id);
      const series = Number.isInteger(pack.series_index) ? pack.series_index : "";
      const pct = pack.progress?.inventory_status === "complete" ? pack.progress.percent : null;
      const meter = Number.isFinite(pct)
        ? `<progress max="100" value="${pct}" aria-label="${esc(pack.name + " · " + t("sortCoverage"))}"></progress>`
          + `<small>${n(Math.round(pct * 10) / 10)}%</small>`
        : `<small>${esc(label("unknownProgress"))}</small>`;
      const portrait = pack.art?.kind === "portraits"
        ? '<img class="duelist-booster-portrait" src="/api/packs/' + id + '/art" alt="" loading="lazy" decoding="async">' : "";
      return `<a class="duelist-booster" href="#packs/${id}">
        <span class="duelist-booster-stage" aria-hidden="true"><span class="duelist-booster-art">
          <span class="duelist-booster-face booster-series-face" data-booster-series="${series}">${portrait}</span>
          <img src="${companionAssetRoot}art/cinematic-pack.webp" alt="" loading="lazy" decoding="async">
        </span></span>
        <span class="duelist-booster-plaque"><strong>${esc(pack.name)}</strong>${meter}</span>
      </a>`;
    }).join("") + '</div>';
  }

  function boosterShowcase(showcase) {
    return `<section class="duelist-art-panel duelist-pack-panel">
      ${panelHeading(label("packShowcase"), label("allPacks"), "#packs")}
      <div id="home-booster-showcase">${boosterShowcaseContent(showcase)}</div></section>`;
  }

  function statLabel(art, text) {
    return `<span class="duelist-stat-label"><img src="${companionAssetRoot}art/${art}.webp" alt=""
      width="22" height="22" decoding="async">${esc(text)}</span>`;
  }

  function view({ data, dataSource, savedAt, stale, deck, deckKey, avatar, missing, duel, lastDefeated, packs, campaign, tracker }) {
    const inventory = data?.collection;
    const total = data?.duels?.total;
    const damage = data?.stats?.total_damage;
    const averageDamage = total?.played > 0 && Number.isFinite(damage)
      ? (damage / total.played).toLocaleString(locale(), { maximumFractionDigits: 1 }) : "—";
    const winRate = total?.win_rate == null ? "—" : n(total.win_rate) + "%";
    return `<div class="duelist-dashboard">
      <header class="duelist-header">
        <h1>${esc(label("title"))}</h1>
        ${savedAt ? `<p>${esc(label(stale ? "previousSave" : "saved"))} · ${esc(when(savedAt))}</p>` : ""}
      </header>
      ${data ? "" : '<p class="issues">' + esc(t("noSave")) + "</p>"}
      ${tracker || ""}
      <div class="duelist-primary">
        ${deckPanel(deck, deckKey, missing, avatar)}
        <div class="duelist-art-panel duelist-balance">
          <div class="duelist-stat duelist-dp">
            ${statLabel("filter-pack", t("dp"))}<strong>${n(data?.dp)}</strong>
            ${dataSource === "session" ? `<small class="duelist-dp-session">${esc(label("sessionBalance"))}</small>` : ""}
          </div>
          <a class="duelist-stat duelist-collection" href="#collection">
            ${statLabel("filter-owned", t("unique"))}<strong>${n(inventory?.distinct)}</strong>
            ${collectionProgress(inventory)}
          </a>
          <a class="duelist-metrics" href="#stats" aria-label="${esc(t("stats"))}">
            <span class="duelist-stat">${statLabel("booster-card-attack", t("damagePerMatch"))}<strong>${esc(averageDamage)}</strong></span>
            <span class="duelist-stat">${statLabel("trophy-pro_duel", t("winRate"))}<strong>${esc(winRate)}</strong></span>
          </a>
        </div>
        ${duelPanel(duel)}
        ${facesPanel(lastDefeated)}
      </div>
      <div class="duelist-secondary">${boosterShowcase(packs)}${campaignPanel(campaign)}</div>
    </div>`;
  }

  return { view, collection, boosterShowcaseContent };
})();
