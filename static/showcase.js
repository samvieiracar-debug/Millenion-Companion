"use strict";

const showcaseCopy = {
  seriesChoice: "Escolha uma série para ver os duelos, os oponentes e o progresso.|Choose a series to explore its duels, opponents and progress.",
  campaignsBack: "Todas as campanhas|All campaigns",
  duelsList: "Duelos da campanha|Campaign duels",
  openCampaign: "Ver duelos|Explore duels",
  campaignResume: "Último duelo registrado|Last recorded duel",
  normalRoute: "História|Story",
  reverseRoute: "Duelo reverso|Reverse duel",
  stageLocked: "Bloqueado|Locked",
  stageReady: "Disponível|Available",
  stageAttempted: "Tentado|Attempted",
  stageComplete: "Concluído|Complete",
  stageUnknown: "Sem registro|No record",
  lastDuelReward: "Última recompensa|Last reward",
  duelPlayer: "Duelista|Duelist",
  duelOpponent: "Oponente|Opponent",
  duelTip: "Dica do jogo|Game tip",
  dateLabel: "Data|Date",
  showChartValues: "Ver valores|Show values",
  matchOverview: "Desempenho em duelos|Duel performance",
  resultsByMode: "Resultados por modo|Results by mode",
  totalDamage: "Dano acumulado|Total damage",
  damagePerMatch: "Dano médio por partida|Average damage per match",
  averageDamageBasis: "Dano acumulado ÷ duelos registrados|Total damage ÷ recorded duels",
  damageTypes: "Fontes de dano|Damage sources",
  damageHint: "O dano direto também conta como dano de batalha.|Direct damage also counts as battle damage.",
  summonTypes: "Invocações por tipo|Summons by type",
  playMilestones: "Marcas da sua jornada|Milestones along the way",
  noDuelsChart: "As partidas registradas aparecem aqui após o primeiro duelo.|Your first recorded duel will appear here.",
  lastAchievement: "Último desbloqueio|Latest unlock",
  allTrophies: "Todas|All",
  earnedTrophies: "Desbloqueadas|Unlocked",
  pendingTrophies: "Pendentes|Locked",
  trophyFilter: "Filtrar conquistas|Filter achievements",
  noTrophyMatches: "Nenhuma conquista nesta seleção.|No achievements match this selection.",
  trophyCampaign: "Campanhas|Campaigns",
  trophySummon: "Invocações|Summons",
  trophyDuel: "Duelos|Duels",
  trophyCollection: "Coleção e baralhos|Collection and decks",
  trophyOther: "Outras conquistas|Other achievements",
};

const showcaseSeries = ["Yu-Gi-Oh!", "Yu-Gi-Oh! GX", "Yu-Gi-Oh! 5D’s", "Yu-Gi-Oh! ZEXAL", "Yu-Gi-Oh! ARC-V", "Yu-Gi-Oh! VRAINS"];
const showcaseStageLabels = ["stageLocked", "stageReady", "stageAttempted", "stageComplete", "stageReady"];

function seriesLogo(index, decorative = false) {
  return '<img class="series-logo" src="' + companionAssetRoot + 'art/show-' + index + '.png" alt="' + esc(decorative ? "" : showcaseSeries[index]) + '" decoding="async">';
}

function stageProgress(label, complete, total) {
  const count = Number.isFinite(total) && total > 0;
  return '<div class="campaign-meter"><span>' + esc(t(label)) + '</span><b>' + (count ? n(complete) + " / " + n(total) : "—")
    + '</b><progress aria-label="' + esc(t(label)) + '" value="' + (count ? Number(complete) || 0 : 0)
    + '" max="' + (count ? total : 1) + '"></progress></div>';
}

function campaignShowcase() {
  const save = state.save?.data;
  const series = state.campaignDetails?.series || [];
  const focus = state.campaignFocus;
  if (Number.isInteger(focus) && focus >= 0 && focus < showcaseSeries.length) {
    const campaign = save?.campaign?.[focus];
    const metadata = series.find(entry => Number(entry.index) === focus)?.duels || [];
    return campaignDetail(focus, campaign, metadata, save?.last_played);
  }
  return head("campaign", "seriesChoice") + '<div class="series-gallery">' + showcaseSeries.map((_, index) => {
    const campaign = save?.campaign?.[index];
    const marker = save?.last_played;
    const recent = marker?.series_index === index && Number(marker.duel_index) > 0;
    return '<a class="series-tile series-era-' + index + '" href="#campaign/' + index + '"' + CampaignArt.background(index, "tile") + '>'
      + (recent ? '<span class="series-recent">' + esc(t("campaignResume")) + '</span>' : '')
      + '<div class="series-content">' + seriesLogo(index)
      + '<div class="series-meters">' + stageProgress("normalRoute", campaign?.completed, campaign?.total)
      + stageProgress("reverseRoute", campaign?.reverse_completed, campaign?.total) + '</div><span class="series-link">'
      + esc(t("openCampaign")) + ' <span aria-hidden="true">↗</span></span></div></a>';
  }).join("") + '</div>' + (!save ? empty("noSave") : "") + duelJournalPanel(true);
}

function campaignDetail(index, campaign, metadata, lastPlayed) {
  const saveDuels = new Map((campaign?.duels || []).map(duel => [Number(duel.index), duel]));
  const extra = new Map(metadata.map(duel => [Number(duel.index), duel]));
  const duelIndices = [...new Set([...saveDuels.keys(), ...extra.keys()])]
    .filter(duelIndex => Number.isInteger(duelIndex) && duelIndex > 0).sort((left, right) => left - right);
  const lastIndex = lastPlayed?.series_index === index ? Number(lastPlayed.duel_index) : null;
  const total = campaign?.total ?? duelIndices.length;
  const summary = stageProgress("normalRoute", campaign?.completed, campaign ? total : null)
    + stageProgress("reverseRoute", campaign?.reverse_completed, campaign ? total : null);
  return '<nav class="series-breadcrumb" aria-label="' + esc(t("campaign")) + '"><a class="button small" href="#campaign">← '
    + esc(t("campaignsBack")) + '</a>' + CampaignArt.controls(index) + '</nav><header class="series-hero series-era-' + index + '"'
    + CampaignArt.background(index, "hero") + '><div class="series-identity"><h1>' + seriesLogo(index) + '</h1>'
    + CampaignArt.credits(index) + '</div><div class="series-meters">' + summary + '</div></header>'
    + '<section class="campaign-trail"><header><h2>' + esc(t("duelsList")) + '</h2><strong>' + n(total) + '</strong></header>'
    + (duelIndices.length ? '<div>' + duelIndices.map(number => campaignDuel(number, saveDuels.get(number), extra.get(number), number === lastIndex)).join("") + '</div>'
      : empty(state.loading ? "loading" : "unavailable")) + '</section>';
}

function campaignDuel(number, progress, details, recent) {
  const stateLabel = value => t(showcaseStageLabels[value] || "stageUnknown");
  const title = details?.name || t("duel") + " " + n(number);
  const faceoff = [details?.protagonist && [t("duelPlayer"), details.protagonist], details?.opponent && [t("duelOpponent"), details.opponent]].filter(Boolean);
  const reward = Number(progress?.last_dp) > 0 || progress?.state === 3 || progress?.reverse_state === 3;
  const portrait = /^\/api\/campaign\/portraits\/[0-9]+$/.test(details?.opponent_portrait ?? "") ? details.opponent_portrait : "";
  return '<details class="trail-stage' + (progress?.state === 3 ? " is-complete" : "") + '" data-campaign-duel="'
    + Number(number) + '" data-detail-key="duel-' + Number(number) + '"' + (recent ? ' open' : '') + '>'
    + '<summary' + (portrait ? ' class="has-portrait"' : '') + '><span class="trail-number">' + esc(n(number)) + '</span>'
    + (portrait ? '<span class="trail-portrait"><img src="' + esc(portrait)
      + '" width="68" height="70" decoding="async" loading="lazy" alt=""></span>' : '')
    + '<span class="trail-heading"><strong>' + esc(title) + '</strong>'
    + (details?.opponent ? '<small>' + esc(details.opponent) + '</small>' : '') + '</span>'
    + '<span class="trail-status">' + tag(stateLabel(progress?.state), progress?.state === 3 ? "cyan" : "")
    + (recent ? '<small>' + esc(t("campaignResume")) + '</small>' : '') + '</span></summary>'
    + '<div class="trail-detail">' + (details?.description ? '<p>' + esc(details.description) + '</p>' : '')
    + '<dl class="trail-facts">' + [...faceoff, [t("normalRoute"), stateLabel(progress?.state)],
      [t("reverseRoute"), stateLabel(progress?.reverse_state)], [t("lastDuelReward"), reward ? n(progress.last_dp) + " DP" : "—"]]
      .map(([term, value]) => '<div><dt>' + esc(term) + '</dt><dd>' + esc(value) + '</dd></div>').join("") + '</dl>'
    + (details?.tip ? '<p class="trail-tip"><strong>' + esc(t("duelTip")) + '</strong><br>' + esc(details.tip) + '</p>' : '')
    + '</div></details>';
}

const showcaseChartSpecs = new Map();
const showcaseChartInstances = [];
const showcaseModeFamilies = ["campaign", "challenge", "multiplayer", "battle_pack"];
const showcaseSummons = ["normal_summons", "tribute_summons", "ritual_summons", "fusion_summons", "xyz_summons", "synchro_summons", "pendulum_summons"];
const showcaseDamage = ["battle_damage", "direct_damage", "effect_damage", "reflected_damage"];
const showcaseMilestones = ["match_wins", "non_match_wins", "chains_activated", "decks_created", "cards_won_campaign"];

function chartShowcase(id, title, spec, columns, values, options = {}) {
  const { note = "", center = "", literalColumns = false } = options;
  if (spec) showcaseChartSpecs.set(id, spec);
  const visual = spec
    ? '<div class="showcase-canvas' + (center ? ' is-ring' : '') + '"><canvas id="' + id + '" role="img" aria-label="' + esc(t(title)) + '"></canvas>'
      + (center ? '<div class="chart-center" aria-hidden="true"><strong>' + esc(center) + '</strong><small>' + esc(t("winRate")) + '</small></div>' : '') + '</div>'
    : empty(options.emptyLabel || "noDuelsChart");
  return '<section class="showcase-chart panel"><h2>' + esc(t(title)) + '</h2>' + visual + (note ? '<p>' + esc(t(note)) + '</p>' : '')
    + (values.length ? '<details class="chart-values"><summary>' + esc(t("showChartValues")) + '</summary>'
      + rows(literalColumns ? columns : columns.map(t), values) + '</details>' : '') + '</section>';
}

function statsShowcase(tabs = "") {
  const data = state.save?.data;
  if (!data) return head("stats", "statsDesc", tabs) + empty("noSave") + duelJournalPanel();
  const total = data.duels.total;
  const combats = Object.entries(data.duels.modes);
  const modes = showcaseModeFamilies.filter(key => data.duels.modes[key]).map(key => [key, data.duels.modes[key]]);
  const saved = Array.isArray(state.timeline) ? state.timeline : [];
  const labels = saved.map(point => when(point.saved_at));
  const modesTable = combats.map(([key, value]) => [t(key), n(value.played), n(value.wins), n(value.non_wins), value.win_rate == null ? "—" : n(value.win_rate) + "%"]);
  const statSeries = keys => ({ labels: keys.map(t), datasets: [{ label: "count", values: keys.map(key => data.stats[key] ?? null), color: "cyan" }] });
  const statValues = keys => keys.map(key => [t(key), n(data.stats[key])]);
  const hasMatches = total.played > 0;
  const winRate = total.win_rate == null ? "—" : n(total.win_rate) + "%";
  const damage = data.stats.total_damage;
  const averageDamage = hasMatches && Number.isFinite(damage)
    ? (damage / total.played).toLocaleString(locale(), { maximumFractionDigits: 1 }) : "—";
  const dpHistory = chartShowcase("sc-dp", "dpHistory", saved.length > 1 ? { type: "line", labels, datasets: [
    { label: "dp", values: saved.map(point => point.dp), color: "cyan" },
  ] } : null, ["dateLabel", "dp"], saved.map((point, index) => [labels[index], n(point.dp)]), { emptyLabel: "noTrend" });
  const duelHistory = chartShowcase("sc-trend", "duelTrend", saved.length > 1 ? { type: "line", labels, datasets: [
    { label: "win", values: saved.map(point => point.wins), color: "cyan" },
    { label: "nonWin", values: saved.map(point => point.non_wins), color: "gold" },
  ] } : null, ["dateLabel", "win", "nonWin"], saved.map((point, index) => [labels[index], n(point.wins), n(point.non_wins)]), { emptyLabel: "noTrend" });
  return head("stats", "statsDesc", tabs) + '<section class="stats-lead" aria-label="' + esc(t("matchOverview")) + '">'
    + '<div class="stats-numbers"><article class="stats-highlight"><span>' + esc(t("damagePerMatch"))
    + '</span><strong>' + esc(averageDamage) + '</strong><small>' + esc(t("averageDamageBasis")) + '</small></article>'
    + [["duels", n(total.played)], ["win", n(total.wins)], ["totalDamage", n(damage)]]
      .map(([label, value]) => '<article><span>' + esc(t(label)) + '</span><strong>' + esc(value) + '</strong></article>').join("") + '</div>'
    + chartShowcase("sc-win", "winRate", hasMatches ? { type: "doughnut", labels: [t("win"), t("nonWin")],
      datasets: [{ label: "duels", values: [total.wins, total.non_wins], colors: ["cyan", "gold"] }] } : null,
      ["type", "count"], [[t("win"), n(total.wins)], [t("nonWin"), n(total.non_wins)]], { center: hasMatches ? winRate : "" })
    + '</section>' + duelJournalPanel() + '<div class="showcase-charts">' + chartShowcase("sc-modes", "resultsByMode",
      modes.some(([, value]) => value.played > 0) ? { type: "bar", stacked: true, labels: modes.map(([key]) => t(key)), datasets: [
        { label: "win", values: modes.map(([, value]) => value.wins), color: "cyan" },
        { label: "nonWin", values: modes.map(([, value]) => value.non_wins), color: "gold" },
      ] } : null, ["type", "duels", "win", "nonWin", "winRate"], modesTable)
    + chartShowcase("sc-summons", "summonTypes", { type: "bar", ...statSeries(showcaseSummons) }, ["type", "count"], statValues(showcaseSummons))
    + chartShowcase("sc-damage", "damageTypes", { type: "bar", ...statSeries(showcaseDamage) }, ["type", "count"], statValues(showcaseDamage), { note: "damageHint" })
    + dpHistory + duelHistory + '</div><section class="milestones"><h2>' + esc(t("playMilestones")) + '</h2><dl>'
    + statValues(showcaseMilestones).map(([label, value]) => '<div><dt>' + esc(label) + '</dt><dd>' + esc(value) + '</dd></div>').join("")
    + '</dl></section>';
}

function unmountShowcaseCharts() {
  for (const instance of showcaseChartInstances) instance.destroy();
  showcaseChartInstances.length = 0;
  showcaseChartSpecs.clear();
}

function mountShowcaseCharts() {
  if (!showcaseChartSpecs.size) return;
  const theme = getComputedStyle(document.documentElement);
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const colors = Object.fromEntries(["gold", "cyan", "line", "muted", "surface"].map(key => [key, theme.getPropertyValue("--" + key).trim()]));
  for (const [id, spec] of showcaseChartSpecs) {
    const canvas = document.getElementById(id);
    if (!canvas) continue;
    if (typeof globalThis.Chart !== "function") {
      canvas.parentElement.hidden = true;
      canvas.closest(".showcase-chart")?.querySelector(".chart-values")?.setAttribute("open", "");
      continue;
    }
    const ring = spec.type === "doughnut";
    const bars = spec.type === "bar";
    const numberAxis = { beginAtZero: bars, stacked: spec.stacked, grid: { color: colors.line }, ticks: { color: colors.muted, precision: 0 } };
    const labelsAxis = { stacked: spec.stacked, grid: { display: false }, ticks: { color: colors.muted, maxTicksLimit: bars ? 14 : 4, maxRotation: 0 } };
    const config = {
      type: spec.type,
      data: {
        labels: spec.labels,
        datasets: spec.datasets.map(dataset => ({
          label: dataset.literal ? dataset.label : t(dataset.label), data: dataset.values,
          backgroundColor: dataset.colors?.map(color => colors[color]) || (spec.type === "line" ? colors[dataset.color] + "2b" : colors[dataset.color]),
          borderColor: ring ? colors.surface : colors[dataset.color],
          borderWidth: ring ? 3 : bars ? 0 : 2,
          borderRadius: bars ? 4 : 0,
          fill: spec.type === "line" && spec.datasets.length === 1,
          tension: 0.25, pointRadius: 1.5, pointHoverRadius: 4, maxBarThickness: 26,
        })),
      },
      options: {
        locale: document.documentElement.lang, responsive: true, maintainAspectRatio: false,
        animation: reducedMotion ? false : { duration: 360 },
        indexAxis: bars ? "y" : "x", cutout: ring ? "72%" : undefined,
        interaction: { intersect: false, mode: ring ? "nearest" : "index", axis: bars ? "y" : "x" },
        scales: ring ? undefined : bars ? { x: numberAxis, y: labelsAxis } : { x: labelsAxis, y: numberAxis },
        layout: { padding: ring ? { bottom: 6 } : 2 },
        plugins: { legend: { display: ring || spec.datasets.length > 1, position: "bottom",
          labels: { color: colors.muted, boxWidth: 9, boxHeight: 9, usePointStyle: true, padding: 12 } } },
      },
    };
    try { showcaseChartInstances.push(new globalThis.Chart(canvas, config)); }
    catch (error) {
      console.error(error);
      canvas.parentElement.hidden = true;
      canvas.closest(".showcase-chart")?.querySelector(".chart-values")?.setAttribute("open", "");
    }
  }
}

const showcaseTrophyCategories = { campaign: "trophyCampaign", summon: "trophySummon", duel: "trophyDuel", collection: "trophyCollection", other: "trophyOther" };
const showcaseTrophyFilters = { all: "allTrophies", unlocked: "earnedTrophies", locked: "pendingTrophies" };
let showcaseTrophyFilter = "all";

function achievementsShowcase() {
  const items = state.achievements?.items || [];
  if (!items.length) return head("achievements", "achievementsDesc") + empty(state.loading ? "loading" : "achievementsWaiting");
  const unlocked = items.filter(item => item.unlocked);
  const latest = unlocked.filter(item => item.unlocked_at)
    .sort((first, second) => Date.parse(second.unlocked_at) - Date.parse(first.unlocked_at))[0];
  const groups = new Map(Object.keys(showcaseTrophyCategories).map(category => [category, []]));
  for (const item of items) (groups.get(item.category) || groups.get("other")).push(item);
  const match = item => showcaseTrophyFilter === "all" || item.unlocked === (showcaseTrophyFilter === "unlocked");
  return '<header class="trophy-hero"><div><h1>' + esc(t("achievements")) + '</h1><p>' + esc(t("achievementsDesc"))
    + '</p><div class="trophy-meter"><strong>' + n(unlocked.length) + ' <small>/ ' + n(items.length) + '</small></strong>'
    + '<span>' + esc(t("earnedTrophies")) + '</span>' + progress(unlocked.length, items.length) + '</div>'
    + (latest ? '<div class="trophy-latest"><span>' + esc(t("lastAchievement")) + '</span><strong>' + esc(latest.name)
      + '</strong><time datetime="' + esc(latest.unlocked_at) + '">' + esc(when(latest.unlocked_at)) + '</time></div>' : '')
    + '</div></header><div class="trophy-filters" role="group" aria-label="' + esc(t("trophyFilter")) + '">'
    + Object.entries(showcaseTrophyFilters).map(([filter, label]) => '<button class="button" type="button" data-trophy-filter="' + filter
      + '" aria-pressed="' + (filter === showcaseTrophyFilter) + '">' + esc(t(label)) + '</button>').join("") + '</div>'
    + '<p class="empty trophy-no-results"' + (items.some(match) ? ' hidden' : '') + '>' + esc(t("noTrophyMatches")) + '</p>'
    + [...groups].filter(([, group]) => group.length).map(([category, group]) => '<section class="trophy-group trophy-category-' + category
      + '"' + (group.some(match) ? '' : ' hidden') + '><h2>' + esc(t(showcaseTrophyCategories[category])) + '</h2><div class="trophy-grid">'
      + [...group].sort((first, second) => Number(second.unlocked) - Number(first.unlocked)).map(item => '<article class="trophy-card" data-trophy-state="'
        + (item.unlocked ? "unlocked" : "locked") + '"' + (match(item) ? '' : ' hidden')
        + '><div class="trophy-insignia" aria-hidden="true">' + (/^ID_[A-Z_]+$/.test(item.id)
          ? '<img decoding="async" loading="lazy" alt="" src="' + companionAssetRoot + 'art/trophy-' + item.id.toLowerCase().slice(3) + '.webp">' : '')
        + '</div><div><h3>' + esc(item.name) + '</h3><p>' + esc(item.description)
        + '</p></div><footer>' + tag(t(item.unlocked ? "unlocked" : "locked"), item.unlocked ? "cyan" : "")
        + (item.unlocked_at ? '<time datetime="' + esc(item.unlocked_at) + '">' + esc(when(item.unlocked_at)) + '</time>' : '')
        + '</footer></article>').join("") + '</div></section>').join("");
}

document.addEventListener("click", event => {
  const control = event.target?.closest?.("[data-trophy-filter]");
  if (!control) return;
  showcaseTrophyFilter = control.dataset.trophyFilter;
  for (const button of document.querySelectorAll("[data-trophy-filter]")) {
    button.setAttribute("aria-pressed", String(button === control));
  }
  let visible = 0;
  for (const group of document.querySelectorAll(".trophy-group")) {
    let groupVisible = 0;
    for (const card of group.querySelectorAll("[data-trophy-state]")) {
      card.hidden = showcaseTrophyFilter !== "all" && card.dataset.trophyState !== showcaseTrophyFilter;
      if (!card.hidden) groupVisible++;
    }
    group.hidden = groupVisible === 0;
    visible += groupVisible;
  }
  const emptyState = document.querySelector(".trophy-no-results");
  if (emptyState) emptyState.hidden = visible > 0;
});

function duelJournalPanel(campaignOnly = false) {
  return '<div data-duel-journal-stats="' + (campaignOnly ? "campaign" : "all") + '" hidden></div>';
}

const duelJournalCopy = {
  title: ["Resultados do diário de duelos", "Duel journal results"],
  modes: ["Por modo", "By mode"],
  opponents: ["Por oponente", "By opponent"],
  decks: ["Por versão do baralho", "By deck version"],
  monthly: ["Evolução mensal por modo", "Monthly progress by mode"],
  name: ["Nome", "Name"],
  sample: ["Partidas registradas", "Recorded matches"],
  rate: ["Vitórias em partidas decididas", "Wins in decided matches"],
  wins: ["Vitórias", "Wins"],
  losses: ["Derrotas", "Losses"],
  draws: ["Empates", "Draws"],
  abandoned: ["Abandonos", "Abandoned"],
  help: ["O diário conta apenas duelos registrados a partir da ativação do tracker.",
    "The journal counts only matches recorded since enabling the tracker."],
  empty: ["Nenhum resultado registrado ainda. Você pode ativar o diário em Configurações.",
    "No results recorded yet. Enable the journal in Settings."],
  campaign_normal: ["Campanha normal", "Normal campaign"],
  campaign_reverse: ["Campanha reversa", "Reverse campaign"],
  challenge: ["Desafios offline", "Offline challenges"],
};

async function loadDuelJournal(panel) {
  const label = key => duelJournalCopy[key]?.[prefs.lang === "en" ? 1 : 0] ?? key;
  const response = await fetch("/api/duel-tracker/statistics");
  if (!response.ok || !panel.isConnected) return;
  const report = await response.json();
  if (!panel.isConnected || !report?.total) return;
  const campaignOnly = panel.dataset.duelJournalStats === "campaign";
  const modes = report.by_mode || [];
  const recency = report.from ? esc(when(report.from)) + " – " + esc(when(report.through)) : "";
  const rate = value => value == null ? "—" : new Intl.NumberFormat(locale(), {
    style: "percent", maximumFractionDigits: 1,
  }).format(value / 100);
  const columns = ["name", "sample", "wins", "losses", "draws", "abandoned", "rate"].map(label);
  const group = (title, entries, name, open = false) => entries.length ? '<details class="chart-values"'
    + (open ? ' open' : '') + '><summary>' + esc(label(title)) + '</summary>'
    + rows(columns, entries.map(item => [name(item), n(item.played), n(item.wins), n(item.losses), n(item.draws),
      n(item.abandoned), rate(item.win_rate)])) + '</details>' : "";
  let body = "";
  if (report.total.played > 0) {
    body = '<p>' + esc(label("help")) + ' ' + recency + '</p>'
      + group("modes", modes, item => label(item.mode), true);
    if (report.by_mode_period?.length) {
      const month = new Intl.DateTimeFormat(locale(), {month: "short", year: "numeric", timeZone: "UTC"});
      body += group("monthly", report.by_mode_period, item =>
        label(item.mode) + " · " + month.format(new Date(item.period + "-01T00:00:00Z")));
    }
    if (!campaignOnly) {
      body += group("opponents", report.by_opponent, item => item.opponent);
    }
  } else if (!campaignOnly) {
    body = '<p>' + esc(label("empty")) + '</p>';
  }
  if (!body) return;
  panel.innerHTML = '<section class="showcase-chart panel"><h2>' + esc(label("title")) + '</h2>' + body + '</section>';
  panel.hidden = false;
}

document.addEventListener("DOMContentLoaded", () => {
  const view = document.getElementById("view");
  const loadedPanels = new WeakSet();
  function mountJournal() {
    const panel = view.querySelector("[data-duel-journal-stats]");
    if (!panel || loadedPanels.has(panel)) return;
    loadedPanels.add(panel);
    void loadDuelJournal(panel).catch(() => {});
  }
  new MutationObserver(mountJournal).observe(view, {childList: true});
  mountJournal();
});
