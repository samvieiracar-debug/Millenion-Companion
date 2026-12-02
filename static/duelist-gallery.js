"use strict";

const DuelistGallery = (() => {
  const pageSize = 18;
  const labels = {
    locked: ["Duelista trancado", "Locked duelist"],
    unlockRule: ["Vença um duelo contra o personagem para ver sua ficha.", "Win a duel against the character to reveal their profile."],
    unlocks: ["Duelistas revelados", "Duelists revealed"],
    unavailable: ["Galeria indisponível nesta instalação.", "Gallery unavailable for this installation."],
    noMatch: ["Nenhum duelista encontrado.", "No duelists found."],
    all: ["Todas as séries", "All series"],
    search: ["Buscar duelista ou carta", "Find a duelist or card"],
    searchBy: ["Buscar por", "Search by"],
    searchAll: ["Cartas e duelistas", "Cards and duelists"],
    searchCard: ["Só cartas", "Cards only"],
    searchDuelist: ["Só duelistas", "Duelists only"],
    matchingDecks: ["Baralhos que usam a carta", "Decks that use the card"],
    back: ["Voltar à galeria", "Back to gallery"],
    pagesTop: ["Páginas da galeria · início", "Gallery pages · top"],
    pagesBottom: ["Páginas da galeria · fim", "Gallery pages · bottom"],
    page: ["Página {number} de {total}", "Page {number} of {total}"],
    duelDecks: ["Baralhos do personagem", "Character decks"],
    selectedDeck: ["Baralho selecionado", "Selected deck"],
    otherDecks: ["Outros baralhos", "Other decks"],
    deckUnavailable: ["Composição indisponível.", "Deck list unavailable."],
    playedAs: ["Joguei como · Reverso", "Played as · Reverse"],
    against: ["Contra este duelista", "Against this duelist"],
    completions: ["Conquistas de campanha e desafio confirmadas no save", "Campaign and challenge completions confirmed by the save"],
    matchHistory: ["Ative o diário de duelos para guardar seus próximos resultados por personagem.", "Enable the duel journal to record future results by character."],
    journal: ["Partidas guardadas no diário", "Matches in the journal"],
    recorded: ["Jogadas", "Played"],
    wins: ["Vitórias", "Wins"],
    losses: ["Derrotas", "Losses"],
    draws: ["Empates", "Draws"],
    abandoned: ["Abandonos", "Abandoned"],
    campaign_normal: ["Campanha normal", "Normal campaign"],
    campaign_reverse: ["Campanha reversa", "Reverse campaign"],
    challenge: ["Desafio", "Challenge"],
    opponent: ["Oponente", "Opponent"],
    played_as: ["Joguei como", "Played as"],
    player: ["Lado do jogador", "Player side"],
  };
  const label = key => labels[key]?.[prefs.lang === "en" ? 1 : 0] || key;
  const safePortrait = item => /^\/api\/campaign\/portraits\/\d+$/.test(item.portrait || "") ? item.portrait : "";
  const seriesNames = item => (item.series || []).map(id => showcaseSeries[id]).filter(Boolean);
  function href(series, id = null, deck = null) {
    const params = query({ series, deck });
    return "#gallery" + (id === null ? "" : "/" + Number(id)) + (params ? "?" + params : "");
  }
  const pageLabel = page => label("page").replace("{number}", n(page.number)).replace("{total}", n(page.total));

  function tile(item, series) {
    const name = item.name || label("locked");
    const portrait = safePortrait(item);
    const art = portrait ? '<img src="' + esc(portrait) + '" alt="" loading="lazy" decoding="async">' : "";
    if (!item.unlocked) {
      return '<article class="gallery-tile is-locked"><div class="gallery-tile-portrait">' + art
        + '<span class="gallery-lock" aria-hidden="true"></span></div><strong>' + esc(name) + '</strong></article>';
    }
    const url = esc(href(series, item.id));
    const face = '<div class="gallery-tile-portrait">' + art + '</div><strong>' + esc(name)
      + '</strong><small>' + esc(seriesNames(item).join(" · ")) + '</small>';
    if (!item.matching_decks?.length) return '<a class="gallery-tile" href="' + url + '">' + face + '</a>';
    const decks = item.matching_decks.map(deck => '<li><a class="button small" href="'
      + esc(href(series, item.id, deck.id)) + '" aria-label="' + esc(name + " · " + deck.name) + '">'
      + esc(deck.name) + '</a></li>').join("");
    return '<article class="gallery-tile gallery-tile-matching"><a class="gallery-tile-link" href="' + url
      + '">' + face + '</a><ul class="gallery-match-decks" aria-label="' + esc(label("matchingDecks")) + '">'
      + decks + '</ul></article>';
  }

  function pageFor(data, series, requested) {
    const items = data.items.filter(item => series === null || item.series?.includes(series))
      .sort((left, right) => Number(right.unlocked) - Number(left.unlocked) || left.id - right.id);
    const total = Math.max(1, Math.ceil(items.length / pageSize));
    const number = Math.min(total, Math.max(1, requested));
    const start = (number - 1) * pageSize;
    return {number, total, items: items.slice(start, start + pageSize)};
  }

  function pager(page, position) {
    if (page.total <= 1) return "";
    const control = (key, direction, disabled) => {
      const text = '<span class="card-search-page-label">' + esc(t(key)) + '</span>';
      const arrow = '<span class="card-search-chevron" aria-hidden="true">' + (direction < 0 ? '‹' : '›') + '</span>';
      return '<button type="button" class="button small" data-action="gallery-page" data-direction="' + direction
        + '" aria-label="' + esc(t(key)) + '" aria-controls="gallery-results"'
        + (disabled ? ' disabled aria-disabled="true"' : '') + '>' + (direction < 0 ? arrow + text : text + arrow) + '</button>';
    };
    return '<nav class="card-search-pager gallery-pager" data-position="' + position + '" aria-label="'
      + esc(label(position === "top" ? "pagesTop" : "pagesBottom")) + '">'
      + control("previous", -1, page.number === 1)
      + '<span class="card-search-page-counter" aria-current="page" tabindex="-1">' + esc(pageLabel(page)) + '</span>'
      + control("next", 1, page.number === page.total) + '</nav>';
  }

  function grid(page, series, direction = 0) {
    if (!page) return empty("loading");
    const motion = direction ? ' data-page-motion="' + (direction < 0 ? "previous" : "next") + '"' : "";
    const wideTiles = page.items.some(item => item.matching_decks?.length) ? ' gallery-grid-matches' : '';
    const results = page.items.length ? '<div class="gallery-grid' + wideTiles + '">' + page.items.map(item => tile(item, series)).join("") + '</div>'
      : '<p class="empty">' + esc(label("noMatch")) + '</p>';
    return pager(page, "top") + '<div id="gallery-results" class="card-search-results"' + motion + '>'
      + results + '</div>' + pager(page, "bottom");
  }

  function updateGrid(page, series, direction) {
    const target = $("gallery-grid");
    if (!target) return;
    target.innerHTML = grid(page, series, direction);
    $("gallery-page-status").textContent = page ? pageLabel(page) : t("loading");
    if (!direction || !page) return;
    const controls = target.querySelector('[data-position="top"]');
    (controls?.querySelector('button[data-direction="' + direction + '"]:not(:disabled)')
      || controls?.querySelector('[aria-current="page"]'))?.focus({preventScroll: true});
    target.scrollIntoView({block: "start", behavior: "instant"});
  }

  function listing(data, series, text, by, page) {
    const header = '<header class="gallery-header"><div><h1>' + esc(t("gallery")) + '</h1><p>'
      + esc(label("unlockRule")) + '</p></div>' + (data?.total ? '<div class="gallery-unlocked"><strong>'
        + n(data.unlocked) + ' / ' + n(data.total) + '</strong><small>' + esc(label("unlocks")) + '</small></div>' : '') + '</header>';
    if (!data) return '<section class="gallery">' + header + empty("loading") + '</section>';
    if (!data.total) return '<section class="gallery">' + header + '<p class="empty">' + esc(label("unavailable")) + '</p></section>';
    const filter = '<nav class="gallery-filters" aria-label="' + esc(label("all")) + '">'
      + [[null, label("all")], ...showcaseSeries.map((name, index) => [index, name])].map(([index, text]) =>
        '<a class="button small' + (series === index ? ' primary' : '') + '" href="' + esc(href(index))
          + '"' + (series === index ? ' aria-current="true"' : '') + '>'
          + esc(text) + '</a>').join("") + '</nav>';
    const options = [["all", "searchAll"], ["card", "searchCard"], ["duelist", "searchDuelist"]]
      .map(([key, title]) => '<option value="' + key + '"' + (by === key ? ' selected' : '') + '>'
        + esc(label(title)) + '</option>').join("");
    const search = '<div class="gallery-search-controls"><input id="gallery-search" type="search" maxlength="100" aria-label="'
      + esc(label("search")) + '" placeholder="' + esc(label("search")) + '" value="' + esc(text) + '">'
      + '<select id="gallery-search-by" aria-label="' + esc(label("searchBy")) + '">' + options + '</select></div>';
    return '<section class="gallery">' + header + search + filter
      + '<span id="gallery-page-status" role="status"></span><div id="gallery-grid">'
      + grid(page, series) + '</div></section>';
  }

  function deckCards(deck) {
    if (deck.status !== "available") return '<p class="empty">' + esc(label("deckUnavailable")) + '</p>';
    const contexts = (deck.contexts || []).map(context => '<span>'
      + esc([label(context.mode), label(context.role), context.episode].filter(Boolean).join(" · ")) + '</span>').join("");
    return (contexts ? '<div class="gallery-deck-context">' + contexts + '</div>' : "") + sections.map(section => {
      const ids = deck[section] || [];
      if (!ids.length) return "";
      const count = new Map();
      ids.forEach(id => count.set(id, (count.get(id) || 0) + 1));
      const cards = [...count].map(([id, copies]) => '<button type="button" class="gallery-deck-card" data-action="card" '
        + idAttr(id) + '>' + cardPreview(state.cards.get(id)) + '<span>' + esc(cardName(id))
        + (copies > 1 ? ' ×' + n(copies) : '') + '</span></button>').join("");
      return '<h3>' + esc(t(section)) + ' · ' + n(ids.length) + '</h3><div class="gallery-deck-cards">' + cards + '</div>';
    }).join("");
  }

  async function hydrateDeck(detail) {
    if (detail.dataset.loaded || !detail.open) return;
    const deck = state.galleryCharacter?.decks?.find(item => item.id === Number(detail.dataset.galleryDeck));
    if (!deck) return;
    detail.dataset.loaded = "true";
    if (deck.status === "available") await fetchCards(sections.flatMap(section => deck[section] || []));
    if (detail.isConnected) detail.querySelector(".gallery-deck-body").innerHTML = deckCards(deck);
  }

  function profile(item, loading, series, selectedDeck) {
    const back = link(label("back"), href(series), "small");
    if (!item) return '<section class="gallery">' + back + '<p class="empty">'
      + esc(loading ? t("loading") : label("locked")) + '</p></section>';
    const portrait = safePortrait(item);
    const decks = item.decks || [];
    const featured = decks.find(deck => deck.id === selectedDeck && deck.status === "available");
    const deckPanel = (deck, selected = false) => {
      const names = [...new Set((deck.contexts || []).map(context => label(context.mode)))];
      const copy = host && deck.status === "available" ? '<div class="actions gallery-deck-actions">'
        + button("copyCharacterDeck", "gallery-slot-dialog", idAttr(deck.id) + ' data-character-id="' + Number(item.id) + '"', "small", "decks")
        + '</div>' : "";
      return '<details class="gallery-deck" data-gallery-deck="' + Number(deck.id) + '" data-detail-key="gallery-deck-'
        + Number(deck.id) + '"' + (selected ? ' data-gallery-featured open' : '') + '><summary><strong>'
        + esc(deck.name) + '</strong>' + (names.length ? '<small>' + esc(names.join(" · ")) + '</small>' : '')
        + '</summary>' + copy + '<div class="gallery-deck-body">' + empty("loading") + '</div></details>';
    };
    const otherDecks = decks.filter(deck => deck !== featured).map(deck => deckPanel(deck)).join("");
    const featuredPanel = featured ? '<section class="gallery-decks"><h2>' + esc(label("selectedDeck")) + '</h2>'
      + deckPanel(featured, true) + '</section>' : "";
    const otherPanels = otherDecks || !featured ? '<section class="gallery-decks"><h2>'
      + esc(label(featured ? "otherDecks" : "duelDecks")) + '</h2>'
      + (otherDecks || '<p class="empty">' + esc(label("deckUnavailable")) + '</p>') + '</section>' : "";
    const verified = [['against', item.progress?.against], ['playedAs', item.progress?.played_as]];
    const stats = verified.map(([key, count]) => '<div><dt>' + esc(label(key)) + '</dt><dd>'
      + n(count?.confirmed_completions) + '</dd></div>').join("");
    const journal = item.journal ? '<section class="gallery-record"><h2>' + esc(label("journal")) + '</h2>'
      + [["against", item.journal.against], ["playedAs", item.journal.played_as]].map(([role, record]) =>
        '<h3>' + esc(label(role)) + '</h3><dl>' + [["played", "recorded"], ["wins", "wins"], ["losses", "losses"],
          ["draws", "draws"], ["abandoned", "abandoned"]].map(([key, title]) => '<div><dt>'
          + esc(label(title)) + '</dt><dd>' + n(record?.[key]) + '</dd></div>').join("") + '</dl>').join("") + '</section>' : "";
    return '<section class="gallery gallery-profile"><header class="gallery-header"><div>'
      + back + '<h1>' + esc(item.name) + '</h1><p>' + esc(seriesNames(item).join(" · ")) + '</p></div>'
      + (portrait ? '<img class="gallery-profile-portrait" src="' + esc(portrait) + '" alt="">' : '')
      + '</header>' + featuredPanel + '<section class="gallery-record"><h2>' + esc(label("completions")) + '</h2><dl>' + stats
      + '</dl>' + (journal ? '' : '<p>' + esc(label("matchHistory")) + '</p>') + '</section>' + journal
      + otherPanels + '</section>';
  }

  return { listing, pageFor, updateGrid, profile, hydrateDeck };
})();
