"use strict";

const $ = id => document.getElementById(id);
const GAME_SAVE_RETRY_MS = 3000;
const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);
const copy = {
  inDraft: "Em uso|In use", inCollection: "Na coleção|In collection", missingCopies: "Cópias faltando|Missing copies",
  draftStock: "Disponíveis|Available", planCopy: "Planejar cópia|Plan a copy", planCopyShort: "Planejar|Plan",
  draftStockEmpty: "As cópias da coleção já estão em uso.|All owned copies are already in use.",
  selectForDraft: "Selecionar|Select", draftBulkAdd: "Adicionar seleção|Add selection", selectedCards: "Selecionadas|Selected",
  undoEditing: "Desfazer|Undo", resumeEditing: "Retomar rascunho|Resume draft", deckFromList: "Criar baralho|Create deck",
  compareProfile: "Composição das cartas|Card composition", compareInvocations: "Tipos de invocação no Extra|Extra Deck summon types",
  compareCurve: "Nível, Classe Xyz e Valor Link|Level, Xyz Rank and Link Rating", handCompare: "Consistência da abertura|Opening consistency",
  handTargets: "Cartas-alvo|Target cards", handPick: "Escolha cartas do Principal para calcular a chance de ver pelo menos uma delas.|Choose Main Deck cards to calculate the chance of seeing at least one of them.",
  handFive: "Mão inicial · 5 cartas|Opening hand · 5 cards",
  handSix: "Jogando em segundo · após 1 compra|Going second · after 1 draw", sharedCards: "Cartas distintas em comum|Shared distinct cards",
  duplicatedCards: "Cópias em comum|Shared copies", unknownCards: "Cartas sem ficha|Cards without metadata",
  winUnavailable: "Vitória simulada disponível após validação da cobertura completa dos dois baralhos.|Simulated win rate requires verified coverage of both decks.",
  home: "Início|Home", collection: "Coleção|Collection", decks: "Baralhos|Decks", packs: "Pacotes|Packs",
  stats: "Estatísticas|Statistics", campaign: "Campanha|Campaign", achievements: "Conquistas|Achievements",
  devices: "Dispositivos|Devices", settings: "Configurações|Settings", history: "Histórico|History", gallery: "Galeria|Gallery",
  historyGame: "App e jogo|App and game", historyLogs: "Logs|Logs", historyViews: "Visões do histórico|History views",
  historyMatches: "Partidas|Matches", statsGeneral: "Geral|Overview", statsViews: "Visões das estatísticas|Statistics views",
  deckStatsShortcut: "Estatísticas do baralho|Deck statistics",
  activity: "Atividade recente|Recent activity", nav: "Navegação principal|Main navigation", menu: "Abrir menu|Open menu",
  close: "Fechar|Close", save: "Salvar|Save", remove: "Remover|Remove", back: "Voltar|Back", loading: "Carregando…|Loading…",
  retry: "Tentar novamente|Try again", unavailable: "Dados temporariamente indisponíveis.|Data is temporarily unavailable.",
  connected: "Save conectado|Save connected", waiting: "Aguardando save|Waiting for save",
  connecting: "Conectando…|Connecting…", disconnected: "Reconectando…|Reconnecting…",
  title: "Painel do duelista|Duelist dashboard", subtitle: "Yu-Gi-Oh! Legacy of the Duelist: Link Evolution",
  homeDesc: "Acompanhe sua coleção, seu progresso e seus baralhos conforme o jogo salva.|Follow your collection, progress and decks as the game saves.",
  openCollection: "Abrir coleção|Open collection", mainDeck: "Deck principal|Featured deck", noDeck: "Nenhum deck selecionado|No deck selected",
  dp: "Duel Points", unique: "Cartas distintas|Unique cards", copies: "Cópias na coleção|Collection copies",
  noEvents: "As alterações aparecem aqui após a próxima gravação do jogo.|Changes appear here after the game's next save.",
  noSave: "Abra o jogo e grave um save para começar.|Open the game and create a save to get started.",
  new: "Novidade|New", common: "Comum|Common", rare: "Rara|Rare", mixed: "Comum / Rara|Common / Rare",
  all: "Todas|All", owned: "Obtidas|Owned", missing: "Faltantes|Missing", monster: "Monstro|Monster", spell: "Magia|Spell", trap: "Armadilha|Trap",
  search: "Buscar pelo nome ou ID|Search by name or ID", type: "Tipo|Type", ownership: "Na coleção|Ownership",
  noCards: "Nenhuma carta corresponde aos filtros.|No cards match your filters.",
  noCatalog: "Catálogo indisponível. Verifique a instalação na Steam.|Catalog unavailable. Check the Steam installation.",
  collectionDesc: "Cartas do jogo. As cartas cinza ainda faltam na coleção.|Cards from the game. Gray cards are missing from your collection.",
  cards: "cartas|cards", previous: "Anterior|Previous", next: "Próxima|Next", level: "Nível|Level", count: "Quantidade|Quantity",
  related: "Cartas relacionadas|Related cards", archetypes: "Arquétipos|Archetypes", deckUsage: "Baralhos que usam esta carta|Decks using this card",
  noRelated: "O jogo não indica cartas relacionadas.|The game lists no related cards.", favorites: "Favoritas|Favorites", wishlist: "Desejadas|Wishlist",
  attribute: "Atributo|Attribute", race: "Raça|Race", applySuggestions: "Adicionar sugestões|Add suggestions",
  lists: "Listas|Lists", addFavorite: "Favoritar|Favorite", addWishlist: "Adicionar às desejadas|Add to wishlist", addToList: "Adicionar à lista|Add to list",
  chooseList: "Escolher lista|Choose list", noLists: "Crie uma lista personalizada para adicionar cartas.|Create a custom list to add cards.",
  plans: "Estantes|Shelves", gameDecks: "Baralhos do jogo|In-game decks",
  deckDesc: "Monte, importe e compare baralhos usando sua coleção.|Build, import and compare decks using your collection.",
  newDeck: "Novo baralho|New deck", newList: "Nova lista|New list", noLocalDecks: "Crie um baralho ou importe um arquivo .ydk.|Create a deck or import a .ydk file.",
  noGameDecks: "O save ainda não tem baralhos personalizados.|The save has no custom decks yet.", unnamed: "Sem nome|Untitled",
  name: "Nome|Name", cancel: "Cancelar|Cancel", importYdk: "Importar .ydk|Import .ydk", exportYdk: "Exportar .ydk|Export .ydk",
  exportSave: "Baixar cópia do save|Download save copy", edit: "Editar|Edit", copyDeck: "Criar cópia editável|Create editable copy",
  feature: "Destacar|Feature", featured: "Em destaque|Featured", deckName: "Nome do baralho|Deck name", listName: "Nome da lista|List name",
  deckOwner: "Nome do dono no Companion|Owner name in Companion", deckAvatar: "Avatar do baralho|Deck avatar", deckOwnerLabel: "Dono|Owner",
  neutralDeckAvatar: "Escaravelho|Scarab", lockedDeckAvatar: "Avatar indisponível|Avatar unavailable",
  deckAvatarUnlock: "O avatar também aparece no jogo quando o personagem está liberado nele.|The avatar also appears in-game when the character is unlocked there.",
  deckAvatarLocked: "Escolha um avatar liberado na galeria.|Choose an avatar unlocked in the gallery.",
  main: "Principal|Main", extra: "Extra", side: "Reserva|Side",
  saveNote: "O Companion exporta o save para um arquivo separado.|Companion exports the save to a separate file.",
  noSection: "Nenhuma carta nesta seção.|No cards in this section.", addCard: "Adicionar carta|Add card",
  editorSearch: "Informe pelo menos 2 caracteres para buscar cartas.|Enter at least 2 characters to search for cards.",
  compare: "Comparar baralhos|Compare decks", chooseDeck: "Escolher baralho|Choose a deck",
  choosePair: "Escolha dois baralhos para comparar.|Choose two decks to compare.", suggest: "Sugerir cartas|Suggest cards", suggestions: "Sugestões|Suggestions",
  noSuggestions: "Nenhuma carta disponível atende aos critérios da sugestão.|No available cards match the suggestion criteria.",
  seed: "Carta escolhida|Selected card", reasonRelated: "Relação no jogo|In-game relation", reasonArchetype: "Arquétipo compartilhado|Shared archetype",
  reasonBalance: "Equilíbrio do baralho|Deck balance", reasonLowLevel: "Monstro de nível baixo|Low-level monster", reasonAvailability: "Cópias disponíveis|Available copies",
  saved: "Salvo.|Saved.", deleted: "Removido.|Removed.", added: "Carta adicionada.|Card added.",
  confirmDelete: "Remover este item do Companion?|Remove this item from the Companion?",
  ydkFile: "Arquivo .ydk|.ydk file", selectYdk: "Escolha um arquivo .ydk válido.|Choose a valid .ydk file.",
  limits: "Limites do jogo: 60 principais, 15 extras, 15 na reserva e 3 cópias por carta.|Game limits: 60 main, 15 extra, 15 side, and 3 copies per card.",
  limitReached: "O limite desta seção ou da carta foi atingido.|The section or card limit has been reached.",
  packDesc: "Veja o progresso por pacote e onde encontrar as cartas que você procura.|Track pack completion and find the cards you're looking for.",
  packHints: "Compre pacotes no jogo. O histórico indica uma possível compra quando o saldo diminui e novas cartas aparecem.|Buy packs in the game. The history marks a possible purchase when your balance drops and new cards appear.",
  packMissing: "cartas-alvo ausentes|missing target cards", recommendations: "Recomendações|Recommendations",
  packHistory: "Histórico de possíveis compras|Possible purchase history", spend: "DP gastos em possíveis compras|DP spent on possible purchases",
  noPack: "Nenhuma possível compra registrada.|No possible purchases recorded.",
  noPackTargets: "Marque cartas desejadas ou coloque cartas faltantes em seus baralhos para orientar as recomendações.|Wishlist cards or add missing cards to your decks to guide recommendations.",
  win: "Vitórias|Wins", nonWin: "Sem vitória|Non-wins", duels: "Duelos|Duels", winRate: "Taxa de vitórias|Win rate",
  modes: "Duelos por modo|Duels by mode", counters: "Outros contadores|Other counters",
  dpHistory: "Evolução de DP|DP over time", duelTrend: "Vitórias e duelos sem vitória|Wins and non-wins",
  noTrend: "O gráfico aparece após dois saves registrados.|The chart appears after two recorded saves.",
  statsDesc: "Duelos sem vitória podem incluir empates e abandonos.|Non-wins can include draws and abandoned games.",
  normal: "Normal", reverse: "Reversa|Reverse", campaignDesc: "Progresso dos duelos por série.|Duel progress by series.",
  avatars: "Avatares|Avatars", recipes: "Receitas|Recipes", challenges: "Desafios|Challenges",
  achievementsDesc: "Conquistas oficiais de Link Evolution encontradas no cache local da Steam.|Official Link Evolution achievements found in Steam's local cache.",
  unlocked: "Desbloqueada|Unlocked", locked: "Bloqueada|Locked",
  achievementsWaiting: "Abra o jogo pela Steam para carregar os dados de conquistas.|Launch the game through Steam to load achievement data.",
  achievementToast: "Conquista desbloqueada|Achievement unlocked", cardToast: "Novas cartas|New cards",
  sound: "Sons|Sounds", soundDesc: "Toque um sinal ao detectar novas cartas ou conquistas.|Play a chime when new cards or achievements are detected.",
  skipIntro: "Pular introdução|Skip intro", skipIntroNow: "Pular intro|Skip intro",
  playIntro: "Reproduzir introdução|Play intro", enableIntroSound: "Ativar som|Unmute intro",
  disableIntroSound: "Silenciar intro|Mute intro",
  useAnchor: "Usar como base do baralho|Use as the deck base", changeAnchor: "Trocar carta-base|Change base card",
  anchorTitle: "Escolha a carta-base|Choose a base card",
  anchorHelp: "Abra a ficha para ler o efeito e use a carta como ponto de partida.|Open a card to read its effect and use it as a starting point.",
  noAnchor: "Montar sem carta-base|Build without a base card",
  addToDraft: "Adicionar ao baralho|Add to deck", addCopy: "+1 cópia|+1 copy",
  showIncluded: "Mostrar cartas no baralho|Show cards in the deck", browseCards: "Buscar cartas|Search cards",
  effectReference: "Citação no texto de efeito|Mentioned in card text",
  buyPlan: "Planejar aquisição|Plan acquisition", budget: "Orçamento em DP|DP budget",
  bestPack: "Booster recomendado|Recommended booster", poolCoverage: "Cópias-alvo no pacote|Target copies in this pool",
  maxPacks: "Pacotes no orçamento|Packs within budget", noBudgetPack: "Nenhum booster desbloqueado cobre as faltas dentro deste saldo.|No unlocked booster covers your targets within this budget.",
  noFreshBudget: "A recomendação precisa de saldo e coleção confirmados pelo save.|Recommendations need a current balance and collection.",
  fullDraft: "A coleção cobre este baralho.|Your collection covers this deck.",
  testSound: "Testar som|Test sound", notifications: "Notificações|Notifications", mute: "Silenciar notificações|Mute notifications",
  unmute: "Reativar notificações|Unmute notifications", lang: "Idioma|Language", theme: "Tema|Theme", dark: "Escuro|Dark", light: "Claro|Light",
  preferences: "Preferências|Preferences", dataSource: "Fonte de dados|Data source",
  desktopWindow: "Janela do Companion|Companion window", desktopWindowMode: "Modo de exibição|Display mode",
  desktopWindowResolution: "Resolução|Resolution", desktopWindowAspect: "Proporção|Aspect ratio",
  desktopWindowed: "Janela|Windowed", desktopBorderless: "Sem bordas|Borderless",
  desktopFullscreen: "Tela cheia|Fullscreen", desktopAutomatic: "Automática|Automatic",
  desktopScreen: "Tela atual|Current display", desktopApply: "Aplicar|Apply",
  desktopWindowLoading: "Consultando a janela…|Reading window settings…",
  desktopWindowApplying: "Aplicando as opções…|Applying settings…",
  desktopWindowSaved: "Opções aplicadas.|Settings applied.",
  desktopWindowUnavailable: "Não foi possível comunicar com a janela.|Could not reach the desktop window.",
  apiDocs: "Documentação da API|API documentation", achievementProgress: "Progresso das conquistas|Achievement progress",
  devicesDesc: "Conecte um celular ou navegador usando a mesma rede do computador.|Connect a phone or another browser on the same network as your computer.",
  lan: "Acesso pela rede local|Local network access", enableLan: "Ativar acesso|Enable access", disableLan: "Desativar acesso|Disable access",
  lanDisabled: "O acesso externo ao computador está desativado.|Access from outside this computer is disabled.",
  lanOnlyHost: "O computador que executa o Companion controla o acesso pela rede.|The computer running Companion controls network access.",
  shareUrl: "Endereço para conectar|Connection address", copyUrl: "Copiar endereço|Copy address", copied: "Endereço copiado.|Address copied.",
  noDevices: "Nenhum outro dispositivo conectado.|No other devices connected.", deviceList: "Dispositivos conectados|Connected devices",
  device: "Dispositivo|Device", lastSeen: "Último acesso|Last seen", sortPacks: "Ordenar por|Sort by", sortCoverage: "Progresso|Progress", sortName: "Nome|Name",
  allEvents: "Todos os eventos|All events", noHistory: "Nenhum evento registrado.|No events recorded.", oldEvents: "Eventos anteriores|Older events",
  possible_pack: "Possível pacote|Possible pack", duel: "Duelo|Duel", victory: "Vitória|Win", non_win: "Sem vitória|Non-win",
  unlocks: "Desbloqueios|Unlocks", battle_packs: "Pacotes de batalha|Battle packs", last_played: "Último duelo|Last duel",
  play_count: "Sessão|Session", save_only: "Gravação do jogo|Game save", challenge: "Desafios|Challenges",
  campaign_normal: "Campanha normal|Normal campaign", campaign_reverse: "Campanha reversa|Reverse campaign",
  multiplayer: "Multijogador|Multiplayer", multiplayer_1v1: "Multijogador 1v1|Multiplayer 1v1", multiplayer_tag: "Multijogador tag|Multiplayer tag",
  ranked: "Competitivo|Ranked", player_match: "Partida casual|Casual match", battle_pack: "Pacote de batalha|Battle pack",
  battle_pack_1: "Pacote de batalha 1|Battle pack 1", battle_pack_2: "Pacote de batalha 2|Battle pack 2", battle_pack_3: "Pacote de batalha 3|Battle pack 3",
  match_wins: "Vitórias de partida|Match wins", non_match_wins: "Vitórias fora de partida|Non-match wins",
  normal_summons: "Invocações normais|Normal summons", tribute_summons: "Invocações-tributo|Tribute summons",
  ritual_summons: "Invocações rituais|Ritual summons", fusion_summons: "Invocações-fusão|Fusion summons",
  xyz_summons: "Invocações-Xyz|Xyz summons", synchro_summons: "Invocações-sincro|Synchro summons",
  pendulum_summons: "Invocações-pêndulo|Pendulum summons", total_damage: "Dano total|Total damage",
  battle_damage: "Dano de batalha|Battle damage", direct_damage: "Dano direto|Direct damage", effect_damage: "Dano de efeito|Effect damage",
  reflected_damage: "Dano refletido|Reflected damage", chains_activated: "Correntes ativadas|Chains activated",
  decks_created: "Baralhos criados|Decks created", cards_won_campaign: "Cartas ganhas na campanha|Cards won in campaign",
  darkAttribute: "Trevas|Dark", lightAttribute: "Luz|Light", fire: "Fogo|Fire", water: "Água|Water", earth: "Terra|Earth", wind: "Vento|Wind", divine: "Divino|Divine",
  deckArchive: "Estante de baralhos|Deck archive", gameShelf: "Do jogo|In-game", localShelf: "Criados no Companion|Made in Companion",
  featureMode: "Baralho na tela inicial|Dashboard deck", featureFirst: "Primeiro do jogo|First in-game deck",
  featureCustom: "Escolhido por você|Your selection", featureLast: "Último usado|Last used",
  firstDeckHelp: "Usa o primeiro slot ocupado do jogo ou o primeiro baralho do Companion.|Shows the first occupied game slot, or the first Companion deck.",
  recentDeckHelp: "Marque um baralho como usado na estante para mostrá-lo aqui.|Mark a deck as used in the archive to show it here.",
  customDeckHelp: "Escolha um baralho de qualquer estante.|Pick a deck from either shelf.",
  openDeck: "Abrir baralho|Open deck", usedDeck: "Marcar como usado|Mark as used",
  lastUsed: "Último marcado como usado|Last marked as used", markUsedDone: "Baralho marcado como usado.|Deck marked as used.",
  slot: "Slot do jogo|Game slot", chooseSlot: "Escolha o slot do jogo|Choose a game slot",
  noSlot: "Escolher depois|Choose later", emptySlot: "Vazio|Empty",
  saveToGame: "Gravar no jogo|Write to game", applySlot: "Gravar neste slot|Write to this slot",
  copyCharacterDeck: "Copiar para slot do jogo|Copy to a game slot",
  slotProfileChanged: "O perfil do jogo mudou. Abra o seletor de slots novamente.|The game profile changed. Open the slot picker again.",
  useSelectedSlot: "Salvar e gravar no jogo|Save and write to game",
  saveSlotIntro: "O jogo pode ficar aberto. Se estiver ocupado, a gravação fica pendente. O Companion cria um backup do save.|The game can stay open. If it is busy, the save stays pending. Companion creates a backup.",
  slotConfirm: "Gravar o baralho no slot selecionado?|Write the deck to the selected slot?",
  slotReplace: "Ocupar o slot no lugar deste baralho?|Replace the deck in this slot?",
  slotReplaceCopy: "Substituir este baralho na cópia do save?|Replace this deck in the exported save copy?",
  slotSaved: "Baralho gravado no slot|Deck written to slot", backupFile: "Backup|Backup",
  searchCardName: "Buscar cartas pelo nome|Search cards by name", cardBinder: "Cartas disponíveis|Available cards",
  composition: "Composição|Composition", deckBuilder: "Montar baralho|Build deck", recentSeed: "Carta de referência|Reference card",
  deckMetadata: "Dono, avatar e slot|Owner, avatar and slot", deckCopyLimit: "Até 3 cópias por carta|Up to 3 copies per card",
  deckBuilderTools: "Carta-base e sugestões|Key card and suggestions",
  draftDragHelp: "Abra para ler. Arraste pela alça para adicionar.|Open to read. Drag by the handle to add.",
  draftReturnHelp: "Arraste uma carta pela alça até Cartas disponíveis para devolver uma cópia.|Drag a card by its handle to Available cards to return one copy.",
  draftReturnDrop: "Devolver às cartas disponíveis|Return to available cards",
  draftDragHandle: "Arrastar carta|Drag card", draftDropTitle: "Solte em uma seção|Drop into a section",
  draftDropWrongSection: "Esta carta não pode ir para essa seção.|This card does not fit in that section.",
  draftDropAdded: "Carta adicionada|Card added",
  deckTabSearch: "Buscar|Search", deckTabDeck: "Baralho|Deck", bulkSelect: "Selecionar várias|Select multiple",
  draftAddShort: "Adicionar|Add",
  draftSectionFull: "Seção cheia|Section is full",
  draftCopiesFull: "Limite de três cópias atingido|Three-copy limit reached",
  draftDropFits: "Esta carta cabe em|This card fits in",
  acquisitionWholeDeck: "Comparar boosters para o baralho inteiro|Compare boosters for the entire deck",
  acquisitionShopLocked: "A loja de boosters ainda está bloqueada.|The booster shop is still locked.",
  acquisitionEstimate: "Estimativa de aquisição|Acquisition estimate", acquisitionMean: "Cópias esperadas|Expected copies",
  acquisitionRanking: "Cobertura por booster|Coverage by booster",
  acquisitionFullChance: "Chance de completar|Chance of completion", acquisitionAssumptions: "Premissas da estimativa|Estimate assumptions",
  acquisitionDraw: "Cada booster sorteia sete comuns e uma rara. O peso de cada carta é 10 enquanto você tem até duas cópias e 1 quando já tem três. A estimativa usa esses pesos e a sua coleção.|Each booster draws seven commons and one rare. Each card has weight 10 while you own up to two copies and weight 1 once you have three. The estimate uses those weights and your collection.",
  acquisitionPlans: "Amostras por opção|Samples per option", acquisitionPlanLimit: "Boosters por plano, no máximo|Maximum boosters per plan",
  cardEffect: "Efeito|Effect", classification: "Classificação|Classification", subtype: "Subtipo|Subtype",
  combatStats: "Atributos de combate|Combat stats", rarity: "Raridade|Rarity",
  xyzRank: "Classe Xyz|Xyz Rank", pendulumScale: "Escala Pêndulo|Pendulum Scale",
  gameDeckSaved: "Baralho salvo|Deck saved",
  deckAvatarGame: "Avatar aplicado no jogo.|Avatar applied in-game.",
  deckAvatarCompanion: "O avatar escolhido aparece no Companion até estar disponível no jogo.|The selected avatar appears in Companion until it is available in-game.",
  gameDeckNameShortened: "O título foi encurtado para caber no jogo.|The title was shortened to fit in the game.",
  saveCopyReady: "Cópia do save baixada.|Save copy downloaded.",
  waitingGameSave: "Gravação pendente. O Companion verifica o jogo a cada 3 segundos.|Save pending. Companion checks the game every 3 seconds.",
  checkingGameSave: "Conferindo a gravação do baralho…|Checking the deck save…",
  gameSaveUnconfirmed: "O jogo encerrou sem gravar este baralho. Você pode tentar salvar novamente.|The game closed before saving this deck. You can try saving again.",
  gameConfirmationUnavailable: "A confirmação expirou. Confira o slot atual antes de salvar novamente.|The confirmation expired. Check the current slot before saving again.",
  gameSlotPending: "Uma gravação anterior deste slot ainda está em verificação.|An earlier save for this slot is still being checked.",
  gameSlotChanged: "Este baralho mudou no jogo enquanto você editava|This deck changed in the game while you were editing",
  gameSlotReview: "Ver mudanças no jogo|View changes in the game", gameSlotAccept: "Continuar com meu rascunho|Keep editing my draft",
  gameSlotOriginal: "Ao abrir o editor|When you opened the editor", gameSlotCurrent: "No jogo agora|In the game now",
  gameDraftProfile: "O perfil do jogo mudou. Retome o rascunho no perfil de origem.|The game profile changed. Resume the draft from its original profile.",
  findDeckCards: "Buscar cartas faltantes|Find missing cards",
  draftOverflow: "Cartas acima do limite que ficaram na lista de origem|Cards above the limit kept in the source list",
  draftChangesPending: "A versão enviada foi salva. As edições mais recentes continuam no rascunho.|The submitted version was saved. Your latest edits are still in the draft.",
  savingDraft: "Salvando…|Saving…", skipToContent: "Pular para o conteúdo|Skip to content",
};
Object.assign(copy, showcaseCopy);
DeckAI.install(copy);

const paths = {
  home: '<path d="M3 10 12 3l9 7v10H3zM9 20v-6h6v6"/>',
  collection: '<rect x="7" y="4" width="12" height="16"/><path d="M4 17V5m9 3 3 4-3 4-3-4z"/>',
  decks: '<path d="m12 3 9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/>',
  packs: '<path d="M4 5h16v14H4zM4 8h16m0 8H4m8-6 2 2-2 2-2-2z"/>',
  stats: '<path d="M4 20h16M7 16v-5m5 5V5m5 11V8"/>',
  campaign: '<path d="m3 5 6 2 6-2 6 2v12l-6-2-6 2-6-2zm6 2v12m6-14v12"/>',
  achievements: '<path d="M7 4h10v7a5 5 0 0 1-10 0zm0 2H4v2a3 3 0 0 0 3 3m10-5h3v2a3 3 0 0 1-3 3m-5 5v4m-4 0h8"/>',
  devices: '<rect x="3" y="4" width="14" height="11"/><rect x="15" y="9" width="6" height="11"/><path d="M7 19h5m-2-4v4m8-2h0"/>',
  settings: '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="10" cy="18" r="2"/>',
  history: '<path d="M4 6v5h5M4 11a8 8 0 1 1 2 7m6-10v4l3 2"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5"/>',
  moon: '<path d="M20 14a8.5 8.5 0 0 1-10-10 8.5 8.5 0 1 0 10 10z"/>',
  bell: '<path d="M6 10a6 6 0 0 1 12 0v4l2 3H4l2-3zm4 10h4"/>',
  muted: '<path d="M6 10v4l-2 3h16m-2-3v-4a6 6 0 0 0-8-5m0 15h4M3 3l18 18"/>',
  arrow: '<path d="M4 12h15m-5-5 5 5-5 5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  chat: '<path d="M20 11.5a6.5 6.5 0 0 1-6.5 6.5H9l-5 3v-5.5A6.5 6.5 0 0 1 9.5 5h4a6.5 6.5 0 0 1 6.5 6.5zM9 11.5h.01m3 0h.01m3 0h.01"/>',
  arrowUp: '<path d="M12 19V5m-5 5 5-5 5 5"/>',
  back: '<path d="M20 12H5m5 5-5-5 5-5"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  chevronDown: '<path d="m6 9 6 6 6-6"/>',
};
const icon = name => '<svg viewBox="0 0 24 24" aria-hidden="true">' + paths[name] + '</svg>';
const routes = ["home", "collection", "packs", "decks", "toth", "campaign", "gallery", "stats", "history", "achievements", "devices", "settings"];
const host = ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
function stored(key, fallback) {
  try { return JSON.parse(localStorage.getItem("millennium." + key)) ?? fallback; }
  catch { return fallback; }
}
function remember(key, value) {
  try { localStorage.setItem("millennium." + key, JSON.stringify(value)); }
  catch { /* Local storage may be unavailable on this browser. */ }
}
const featureModes = ["featureFirst", "featureCustom", "featureLast"];
const prefs = { lang: stored("lang", "pt"), theme: stored("theme", "dark"), sound: stored("sound", true),
  muted: stored("muted", false), featured: stored("featured", ""), lastDeck: stored("last-deck", ""),
  featureMode: stored("deck-mode", "featureCustom"), skipIntro: stored("skip-intro", false) };
const desktopWindowBridge = window.chrome?.webview;
const hasDesktopWindow = typeof desktopWindowBridge?.postMessage === "function"
  && typeof desktopWindowBridge?.addEventListener === "function";
const desktopWindowChannel = "millennium-window";
const desktopWindowFields = [
  ["mode", "desktopWindowMode", [["windowed", "desktopWindowed"], ["borderless", "desktopBorderless"],
    ["fullscreen", "desktopFullscreen"]]],
  ["resolution", "desktopWindowResolution", [["auto", "desktopAutomatic"], ["1280x720", "1280 × 720"],
    ["1600x900", "1600 × 900"], ["1920x1080", "1920 × 1080"], ["2560x1440", "2560 × 1440"], ["3840x2160", "3840 × 2160"]]],
  ["aspect", "desktopWindowAspect", [["auto", "desktopAutomatic"], ["16:9", "16:9"], ["16:10", "16:10"], ["21:9", "21:9"], ["4:3", "4:3"]]],
];
const desktopWindowState = { draft: { mode: "windowed", resolution: "auto", aspect: "auto" }, ready: false,
  screen: null, pending: "", notice: "", error: "", timer: null };
const t = key => {
  const words = (copy[key] || String(key ?? "").replace(/_/g, " ")).split("|");
  return (prefs.lang === "en" ? words[1] : words[0]) ?? words[0];
};
const locale = () => prefs.lang === "en" ? "en-US" : "pt-BR";
const n = value => value == null ? "—" : Number(value).toLocaleString(locale());
const signed = value => value > 0 ? "+" + n(value) : n(value);
function when(value) {
  if (!value) return "—";
  const date = new Date(typeof value === "number" && value < 1e12 ? value * 1000 : value);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString(locale(), { dateStyle: "short", timeStyle: "short" });
}
const state = {
  route: "home", connection: "connecting", save: null, lastEvent: null, snapshot: null,
  archetypes: null, achievements: null, devices: null, timeline: [], homePacks: null,
  records: { decks: [], lists: [] }, cards: new Map(), packFocus: null, packDeck: "",
  collectionSearch: CardSearch.stateFor(),
  deckTab: "plans", deckFocus: "", draft: null, section: "main", suggestions: null, slotDialog: null,
  deckAvatars: [],
  campaignFocus: null, campaignDuel: null, campaignDetails: null,
  galleryFocus: null, gallerySeries: null, galleryList: null, galleryCharacter: null, galleryQuery: "", galleryPage: 1,
  galleryDeck: null, gallerySearchBy: "all", galleryLoadedQuery: null,
  comparison: ["", ""], loading: false, error: "", profile: "",
  activity: { items: [], next_before: null, category: "all", evidence: "all", loading: false, error: "" },
  historyTab: "game", statsTab: "general", statsDeck: "", statsVersion: "", logs: {},
  achievementSet: null, newCards: null,
};
let reloadingCatalog = false;
function diagnosticError(error) {
  const type = error?.name;
  return ["Error", "TypeError", "RangeError", "ReferenceError", "SyntaxError", "NetworkError"].includes(type)
    ? type : "UnknownError";
}
function programReport(event, details = {}) {
  const source = state.route === "history" && state.historyTab === "logs" ? "logs" : state.route;
  void api("/api/program-logs/client", { method: "POST", body: { event, source, ...details }, keepalive: true })
    .catch(() => {});
}
function reloadDiscoveredCatalog() {
  if (!hasDesktopWindow || reloadingCatalog || state.save?.catalog_discovery !== "reload_required"
      || state.draft || $("detail").open) return;
  desktopWindowBridge.postMessage({ channel: "millennium-save", action: "reload-discovered-catalog" });
  reloadingCatalog = true;
}
function query(params) {
  return new URLSearchParams(Object.entries(params).filter(([, value]) => value !== "" && value != null)).toString();
}
async function request(endpoint, options = {}) {
  const init = { ...options };
  if (init.body && typeof init.body !== "string") {
    init.headers = { "Content-Type": "application/json", ...init.headers };
    init.body = JSON.stringify(init.body);
  }
  const response = await fetch(endpoint, init);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    const message = typeof error.detail === "string" ? error.detail : error.detail?.message || error.error || t("unavailable");
    throw Object.assign(new Error(message), { status: response.status, code: error.detail?.code, detail: error.detail });
  }
  return response;
}
async function api(url, options) {
  const response = await request(url, options);
  return response.status === 204 ? null : response.json();
}

function updateConnection() {
  const status = state.connection;
  $("connection-label").textContent = t(["connected", "connecting", "disconnected"].includes(status) ? status : "waiting");
  $("connection-label").parentElement.classList.toggle("connected", status === "connected");
  $("connection-date").textContent = state.save?.saved_at ? when(state.save.saved_at) : "";
}
function updateChrome() {
  document.documentElement.dataset.theme = prefs.theme;
  document.body.classList.toggle("toth-page-open", state.route === "toth");
  document.documentElement.lang = locale();
  document.querySelector('meta[name="theme-color"]').content = prefs.theme === "dark" ? "#101011" : "#e8dccb";
  $("nav").setAttribute("aria-label", t("nav"));
  document.querySelector(".skip").textContent = t("skipToContent");
  $("nav").innerHTML = routes.map(route => '<a class="nav-link" href="#' + route + '"'
    + (state.route === route ? ' aria-current="page"' : '') + '><img class="nav-art" src="' + companionAssetRoot + 'art/'
    + (route === "gallery" ? "cinematic-gallery-icon" : route === "toth" ? "toth-icon" : "nav-" + route)
    + '.webp" width="32" height="32" alt="">' + esc(t(route)) + '</a>').join("");
  $("breadcrumb").textContent = t(state.route);
  $("menu").setAttribute("aria-label", t("menu"));
  $("theme").innerHTML = icon(prefs.theme === "dark" ? "sun" : "moon");
  $("theme").title = t(prefs.theme === "dark" ? "light" : "dark");
  $("theme").setAttribute("aria-label", $("theme").title);
  $("bell").innerHTML = icon(prefs.muted ? "muted" : "bell");
  $("bell").title = t(prefs.muted ? "unmute" : "mute");
  $("bell").setAttribute("aria-label", $("bell").title);
  $("bell").setAttribute("aria-pressed", String(prefs.muted));
  DesktopUpdate.refresh();
  updateConnection();
}
const button = (key, action, attrs = "", kind = "", glyph = "") =>
  '<button type="button" class="button ' + kind + '" data-action="' + action + '" ' + attrs + '>'
  + (glyph ? icon(glyph) : "") + esc(t(key)) + "</button>";
const link = (key, href, kind = "", glyph = "") =>
  '<a class="button ' + kind + '" href="' + esc(href) + '">' + (glyph ? icon(glyph) : "") + esc(t(key)) + "</a>";
const head = (title, desc = "", actions = "") => '<div class="page-head"><div><h1>' + esc(t(title)) + "</h1>"
  + (desc ? "<p>" + esc(t(desc)) + "</p>" : "") + "</div>" + actions + "</div>";
const panel = (title, content, rhs = "") => '<section class="panel"><div class="panel-head"><h2>'
  + esc(t(title)) + "</h2>" + rhs + "</div>" + content + "</section>";
const empty = key => '<p class="empty">' + esc(t(key)) + "</p>";
const tag = (value, kind = "") => '<span class="tag ' + kind + '">' + esc(value) + '</span>';
const idAttr = id => 'data-id="' + esc(id) + '"';
function progress(value, total) {
  const pct = total > 0 ? Math.max(0, Math.min(100, value / total * 100)) : 0;
  return '<div class="progress" role="progressbar" aria-label="' + esc(t("sortCoverage")) + '" aria-valuenow="' + Math.round(pct)
    + '"><span style="width:' + pct + '%"></span></div>';
}
const kpi = (key, value, note = "") => '<div class="kpi"><span class="label">' + esc(t(key)) + "</span><strong>" + esc(value)
  + "</strong>" + (note ? "<small>" + esc(note) + "</small>" : "") + "</div>";
function select(id, choices, value, label, classes = "") {
  return '<select id="' + id + '" class="' + classes + '" aria-label="' + esc(t(label)) + '">'
    + choices.map(([key, name]) => '<option value="' + esc(key) + '"' + (String(key) === String(value) ? " selected" : "") + ">" + esc(name) + "</option>").join("") + "</select>";
}
const choices = keys => keys.map(key => [key, t(key)]);
function rows(headings, items) {
  return '<div class="table-scroll"><table class="table"><thead><tr>'
    + headings.map(item => '<th scope="col">' + esc(item) + "</th>").join("") + "</tr></thead><tbody>"
    + items.map(row => "<tr>" + row.map(item => "<td>" + esc(item) + "</td>").join("") + "</tr>").join("") + "</tbody></table></div>";
}
const names = items => Array.isArray(items) ? items.map(item => typeof item === "object" && item !== null
  ? item.name || item.label || item.id : item).filter(Boolean) : [];
function cacheCard(card) {
  if (card && Number.isFinite(Number(card.id))) state.cards.set(Number(card.id), { ...state.cards.get(Number(card.id)), ...card });
  return card;
}
function owned(card) {
  const collection = state.save?.data?.collection?.owned;
  return collection ? collection[card.id] || 0 : card.owned || 0;
}
const cardName = id => state.cards.get(Number(id))?.name || "#" + id;
const attributeName = value => {
  const key = String(value).toLowerCase();
  return t(key === "dark" || key === "light" ? key + "Attribute" : key);
};
function cardFace(card, size, alt = "") {
  if (!card?.image || !Number.isInteger(Number(card.id))) return "";
  return '<img class="card-face" src="/api/cards/' + Number(card.id) + '/image?size=' + size
    + '" alt="' + esc(alt) + '" decoding="async"' + (size === "small" ? ' loading="lazy"' : "") + ">";
}
function cardPreview(card, detail = false) {
  const preview = '<span class="card-preview' + (detail ? ' card-tilt-surface' : "") + '">'
    + cardFace(card, detail ? "full" : "small", detail ? card.name : "") + "</span>";
  return detail ? '<span class="card-viewer-hover" data-card-tilt>' + preview + "</span>" : preview;
}
let noveltyTimer;
function expireNovelty() {
  clearTimeout(noveltyTimer);
  const stamp = Date.now() / 1000;
  let next = Infinity;
  for (const [id, until] of state.newCards || []) {
    if (until <= stamp) state.newCards.delete(id);
    else next = Math.min(next, until);
  }
  for (const marker of document.querySelectorAll("[data-novelty-until]")) {
    const until = Number(marker.dataset.noveltyUntil);
    if (until <= stamp) marker.remove();
    else next = Math.min(next, until);
  }
  if (Number.isFinite(next)) noveltyTimer = setTimeout(expireNovelty, Math.max(25, (next - stamp) * 1000));
}
function cardNovelty(card) {
  const until = state.newCards ? state.newCards.get(Number(card.id)) : card.new_until;
  return until > Date.now() / 1000 && owned(card) ? CardSummary.novelty(t("new"), until) : "";
}
function cardGrid(items, { composition = false, listKey = "", showRestriction = false } = {}) {
  return '<div class="cards"' + (listKey ? ' data-card-list="' + esc(listKey) + '"' : '') + '>' + items.map(item => {
    const card = item?.deckCopies != null ? item
      : cacheCard(typeof item === "object" ? item : state.cards.get(Number(item)) || { id: item, name: "#" + item });
    const knownMissing = !composition && !owned(card) && state.save?.data?.collection?.inventory_status === "complete";
    return '<button type="button" class="card-tile' + (knownMissing ? " missing" : "") + '" data-action="card" ' + idAttr(Number(card.id)) + ">"
      + cardPreview(card) + cardNovelty(card) + (showRestriction ? CardSummary.restrictionBadge(card.restriction) : "")
      + CardSummary.render(card, {rarity: card.rarity, quantity: card.deckCopies ?? owned(card), showRestriction}) + "</button>";
  }).join("") + "</div>";
}
function deckOptions() {
  return [...state.records.decks.map(deck => [String(deck.id), deck]),
    ...(state.save?.data?.decks || []).map(deck => ["game-" + deck.slot, deck])];
}
const deckSize = deck => ["main", "extra", "side"].map(key => n(deck?.[key]?.length ?? deck?.[key + "_count"] ?? 0)).join(" / ");
const deckHref = key => "#decks" + (key ? "/" + encodeURIComponent(key) : "");
const deckPacksHref = (key, pack = "") => "#packs" + (pack ? "/" + pack : "") + (key ? "?deck=" + encodeURIComponent(key) : "");
function featuredKey() {
  if (prefs.featureMode === "featureFirst") {
    const first = state.save?.data?.decks?.[0];
    return first ? "game-" + first.slot : state.records.decks[0] ? String(state.records.decks[0].id) : "";
  }
  return prefs.featureMode === "featureLast" ? prefs.lastDeck : prefs.featured;
}
function featuredDeck() {
  return findDeck(featuredKey());
}
const featuredCardIds = deck => [...new Set(deck?.main || [])].slice(0, 3);
function lastCampaignDuel(data) {
  const series = data?.last_played?.series_index;
  const index = data?.last_played?.duel_index;
  const savedSeries = data?.campaign?.[series];
  if (!Number.isInteger(series) || !Number.isInteger(index) || index <= 0
    || !savedSeries?.duels?.some(duel => Number(duel.index) === index)) return null;
  const details = state.campaignDetails?.series?.find(item => Number(item.index) === series)?.duels
    .find(item => Number(item.index) === index);
  return {
    name: details?.name || t("duel") + " " + n(index), series: savedSeries.series,
    opponent: details?.opponent, portrait: details?.opponent_portrait,
    href: "#campaign/" + series + "/" + index,
  };
}
function dashboard() {
  const data = state.save?.data;
  const deck = featuredDeck();
  return DuelistDashboard.view({
    data, dataSource: state.save?.data_source, savedAt: state.save?.saved_at, stale: state.save?.data_stale || state.connection !== "connected",
    deck, deckKey: featuredKey(), avatar: selectedDeckAvatar(deck?.avatar_id), missing: deckShortage(deck),
    duel: lastCampaignDuel(data), lastDefeated: state.save?.last_defeated, packs: state.homePacks,
    tracker: window.DuelTracker?.dashboard?.(data),
    campaign: data?.campaign,
  });
}
function collectionView() {
  return head("collection", "collectionDesc") + '<div id="collection-overview">'
    + DuelistDashboard.collection(state.save?.data?.collection) + '</div>'
    + '<div id="collection-search"></div><div id="archetype-progress">' + archetypeProgress() + '</div>';
}
function archetypeProgress() {
  const items = state.archetypes?.items || [];
  return items.length ? '<details class="panel section-gap"><summary>' + esc(t("archetypes")) + "</summary>"
    + rows([t("archetypes"), t("owned"), t("cards")], items.map(row => [row.name, n(row.owned), n(row.total)])) + "</details>" : "";
}
function packsView() {
  return packStudio.view(state.packFocus);
}
let gallerySearchTimer;
let gallerySearchController;
let pendingGalleryDeck = false;
function gallerySearchQuery() {
  const q = state.galleryQuery.trim();
  return query({ q, by: q && state.gallerySearchBy !== "all" ? state.gallerySearchBy : "" });
}
function galleryPageFor(requested) {
  if (!state.galleryList || state.galleryLoadedQuery !== gallerySearchQuery()) return null;
  return DuelistGallery.pageFor(state.galleryList, state.gallerySeries, requested);
}
function galleryView() {
  if (state.galleryFocus !== null) {
    return DuelistGallery.profile(state.galleryCharacter, state.loading, state.gallerySeries, state.galleryDeck);
  }
  const page = galleryPageFor(state.galleryPage);
  if (page) state.galleryPage = page.number;
  return DuelistGallery.listing(state.galleryList, state.gallerySeries, state.galleryQuery, state.gallerySearchBy, page);
}

function updateGalleryPage(requested, direction = 0) {
  if (state.galleryFocus !== null) return;
  const page = galleryPageFor(requested);
  if (direction && page?.number === state.galleryPage) return;
  state.galleryPage = page?.number ?? 1;
  DuelistGallery.updateGrid(page, state.gallerySeries, direction);
}
function scheduleGallerySearch() {
  clearTimeout(gallerySearchTimer);
  gallerySearchController?.abort();
  updateGalleryPage(1);
  gallerySearchTimer = setTimeout(() => void hydrate(), 200);
}
function viewTabs(className, title, current, items) {
  return '<nav class="' + className + ' actions" aria-label="' + esc(t(title)) + '">'
    + items.map(([id, href, label]) =>
      '<a href="' + href + '" class="button small' + (current === id ? ' primary" aria-current="page"' : '"') + '>'
      + esc(t(label)) + '</a>').join("") + '</nav>';
}
function historyView() {
  const tabs = viewTabs("history-tabs", "historyViews", state.historyTab, [
    ["game", "#history", "historyGame"], ["matches", "#history/matches", "historyMatches"], ["logs", "#history/logs", "historyLogs"],
  ]);
  if (state.historyTab === "logs") return head("history", "", tabs) + '<div id="program-logs"></div>';
  if (state.historyTab === "matches") return head("history", "", tabs) + '<div id="match-history"></div>';
  const presentation = Activity.views({ ...state.activity, lang: prefs.lang, cardName });
  return head("history", "", tabs) + presentation.controls + presentation.body;
}
function statsView() {
  const tabs = viewTabs("stats-tabs", "statsViews", state.statsTab, [
    ["general", "#stats", "statsGeneral"], ["decks", "#stats/decks", "decks"],
  ]);
  return state.statsTab === "decks" ? head("stats", "", tabs) + '<div id="deck-statistics"></div>' : statsShowcase(tabs);
}

const sections = ["main", "extra", "side"];
const limits = { main: 60, extra: 15, side: 15 };
const specialNames = { favorites: "Favoritas", wishlist: "Desejadas" };
const listName = record => {
  const matched = Object.keys(specialNames).find(key => specialNames[key] === record.name);
  return matched ? t(matched) : record.name;
};
const specialList = key => state.records.lists.find(record => record.name === specialNames[key]);
const record = (kind, id) => state.records[kind].find(item => String(item.id) === String(id));
const findDeck = id => deckOptions().find(([key]) => key === String(id))?.[1];
const isDeckKey = key => /^(?:game-[1-9]\d*|[1-9]\d*)$/.test(key || "");

function deckRequirements(deck) {
  const required = new Map();
  for (const section of sections) {
    for (const cardId of deck?.[section] || []) {
      const id = Number(cardId);
      if (Number.isInteger(id) && id > 0) required.set(id, (required.get(id) || 0) + 1);
    }
  }
  return required;
}

function deckShortage(deck) {
  const inventory = state.save?.data?.collection;
  if (!deck || inventory?.inventory_status !== "complete") return null;
  return [...deckRequirements(deck)].reduce((total, [id, needed]) =>
    total + Math.max(0, needed - (inventory.owned[id] || 0)), 0);
}

const selectedDeckAvatar = id => state.deckAvatars.find(avatar => avatar.id === id);

function deckAvatarArt(avatar) {
  const portrait = avatar?.portrait;
  if (/^\/api\/campaign\/portraits\/\d+$/.test(portrait || "")) {
    return '<img src="' + esc(portrait) + '" alt="" loading="lazy" decoding="async">';
  }
  if (avatar) {
    const initials = avatar.name.trim().split(/\s+/).slice(0, 2).map(word => [...word][0]).join("");
    return '<span aria-hidden="true">' + esc(initials.toLocaleUpperCase()) + '</span>';
  }
  return '<img src="' + companionAssetRoot + 'icon.png" alt="" loading="lazy" decoding="async">';
}

const deckCaseCard = deck => deck.main?.[0] ?? deck.extra?.[0] ?? deck.side?.[0];

function deckCover(deck) {
  const avatar = selectedDeckAvatar(deck.avatar_id);
  const avatarName = avatar?.name || t("neutralDeckAvatar");
  const card = cardFace(state.cards.get(deckCaseCard(deck)), "small");
  return '<div class="shelf-cover"><div class="deck-case"><div class="deck-case-insert"' + (card ? ' data-card="true"' : '') + '>'
    + (card ? '<span class="deck-case-card" aria-hidden="true">' + card + '</span>' : '')
    + '<span class="deck-case-avatar deck-portrait" role="img" aria-label="' + esc(avatarName)
    + '" data-avatar-id="' + esc(avatar?.id ?? "") + '">' + deckAvatarArt(avatar) + '</span></div></div></div>';
}

function deckOwner(deck) {
  return deck.owner_name ? '<span class="deck-owner">' + esc(t("deckOwnerLabel") + " · " + deck.owner_name) + '</span>' : "";
}

function featureSettings() {
  const mode = prefs.featureMode;
  const options = [["", t("chooseDeck")], ...deckOptions().map(([key, deck]) => [
    key, t(deck.slot ? "gameShelf" : "localShelf") + " · " + (deck.name || t("unnamed")),
  ])];
  return '<section class="feature-controls panel"><div><h2>' + esc(t("featureMode")) + '</h2><p class="muted">'
    + esc(t({featureFirst: "firstDeckHelp", featureLast: "recentDeckHelp"}[mode] || "customDeckHelp")) + '</p></div><div class="feature-options">'
    + select("feature-mode", choices(featureModes), mode, "featureMode")
    + (mode === "featureCustom" ? select("feature-picked", options, prefs.featured, "chooseDeck") : "")
    + '</div></section>';
}

function deckShelf(label, entries, className, emptyCopy) {
  return '<section class="deck-shelf ' + className + '"><div class="shelf-title"><h2>' + esc(t(label)) + '</h2><span>'
    + n(entries.length) + '</span></div><div class="shelf-scene">' + (entries.length ? '<div class="shelf-grid">' + entries.map(([id, deck]) => {
      const tags = (featuredKey() === id ? tag(t("featured"), "cyan") : "") + (prefs.lastDeck === id ? tag(t("lastUsed")) : "");
      return '<a class="shelf-item" href="' + deckHref(id) + '">' + deckCover(deck) + '<div class="shelf-plaque"><strong>'
        + esc(deck.name || t("unnamed")) + '</strong>' + deckOwner(deck) + '<small>' + (deck.slot ? esc(t("slot")) + ' ' + n(deck.slot) + ' · ' : "")
        + deckSize(deck) + '</small>' + (tags ? '<div class="tags">' + tags + '</div>' : '') + '</div></a>';
    }).join("") + '</div>' : '<div class="shelf-empty">' + empty(emptyCopy) + '</div>') + '</div></section>';
}

function deckDetail(id, deck) {
  const back = link("deckArchive", "#decks", "small");
  if (!deck) return head("decks", "", back) + empty(state.loading || !state.save ? "loading" : "noDeck");
  const artwork = deckCover(deck);
  const measures = sections.map(key => '<div><strong>' + n(deck[key].length) + '</strong><span>'
    + esc(t(key)) + '</span></div>').join("");
  const controls = button(prefs.featureMode === "featureCustom" && prefs.featured === id ? "featured" : "feature",
    "feature-deck", idAttr(id), "small") + button("usedDeck", "mark-deck-used", idAttr(id), "small")
    + link("deckStatsShortcut", "#stats/decks/" + encodeURIComponent(id), "small")
    + (deck.slot ? (host ? button(savedGameDraft(deck.slot) ? "resumeEditing" : "edit", "edit-game-deck", idAttr(deck.slot), "primary") : "")
      + button("copyDeck", "copy-deck", idAttr(id), "small")
      : button("edit", "edit-deck", idAttr(id), "primary") + button("exportYdk", "download-ydk", idAttr(id), "small")
        + (host ? button("saveToGame", "slot-dialog", idAttr(id), "small") : "")
        + button("remove", "delete-deck", idAttr(id), "small danger"))
    + (deckRequirements(deck).size && deckShortage(deck) !== 0 ? link("findDeckCards", deckPacksHref(id), "small") : "");
  return '<div class="deck-detail-nav">' + back + '</div><section class="deck-detail-hero room-art"><div>'
    + '<p class="eyebrow">' + esc(t(deck.slot ? "gameShelf" : "localShelf"))
    + (deck.slot ? " · " + esc(t("slot")) + " " + n(deck.slot) : "") + '</p><h1>' + esc(deck.name || t("unnamed"))
    + '</h1>' + deckOwner(deck) + '<div class="deck-measures">' + measures + '</div><div class="actions">' + controls + '</div></div>' + artwork + '</section>'
    + sections.map(key => '<section class="panel deck-composition"><div class="panel-head"><h2>' + esc(t(key))
      + '</h2><span>' + n(deck[key].length) + '</span></div>' + (deck[key].length
        ? cardGrid(deckEntries(deck[key]), { composition: true, listKey: "deck-" + id + "-" + key }) : empty("noSection"))
      + '</section>').join("");
}

function deckEntries(cards) {
  const frequency = new Map();
  for (const id of cards) frequency.set(id, (frequency.get(id) || 0) + 1);
  return [...frequency].map(([id, copies]) => ({ ...state.cards.get(id), id, name: cardName(id), deckCopies: copies }));
}

function field(id, label, options = "") {
  return '<label class="field" for="' + id + '"><span>' + esc(t(label)) + "</span>" + options + "</label>";
}
function comparisonView() {
  const options = [["", t("chooseDeck")], ...deckOptions().map(([id, entry]) => [id, entry.name || t("unnamed")])];
  const [a, b] = state.comparison;
  return '<div class="comparison-bar">' + select("compare-left", options, a, "chooseDeck")
    + select("compare-right", options, b, "chooseDeck") + '</div><div id="compare-data">' + comparisonData() + "</div>";
}
function comparisonData() {
  return DeckComparison.render(state.comparison.map(findDeck), state.comparison);
}
function tabs(key, entries, action) {
  return '<div class="section-tabs">' + entries.map(entry => button(entry, action,
    'data-value="' + entry + '" aria-pressed="' + (entry === key) + '"')).join("") + "</div>";
}
function listRecords() {
  const records = state.records.lists;
  const keys = Object.keys(specialNames);
  const items = keys.map(key => specialList(key) || { name: specialNames[key], cards: [], id: key }).concat(
    records.filter(item => !Object.values(specialNames).includes(item.name)),
  );
  return items.map(item => {
    const removable = Number.isFinite(Number(item.id)) && !Object.values(specialNames).includes(item.name);
    return '<div class="record-row"><div><strong>' + esc(listName(item)) + "</strong><br><small>" + n(item.cards.length)
      + " " + esc(t("cards")) + '</small></div><div class="actions">'
      + button("edit", "edit-list", idAttr(item.id), "small")
      + (item.cards.length ? button("deckFromList", "list-to-deck", idAttr(item.id), "small") : "")
      + (removable ? button("remove", "delete-list", idAttr(item.id), "small danger") : "") + "</div></div>";
  }).join("");
}
function deckView() {
  if (state.draft) return editorView();
  if (state.deckFocus) return deckDetail(state.deckFocus, findDeck(state.deckFocus));
  const tab = state.deckTab;
  const actions = tab === "lists" ? '<div class="actions">' + button("newList", "new-list", "", "primary", "plus")
    + (savedDraft()?.type === "lists" ? button("resumeEditing", "draft-resume", "", "small") : "") + "</div>" : '<div class="actions">'
    + button("newDeck", "new-deck", "", "primary", "plus") + button("importYdk", "import-ydk")
    + '<a href="#toth" id="deck-ai-archive-entry" class="button small deck-ai-entry">' + icon("chat") + esc(t("deckAiTitle")) + '</a>'
    + (savedDraft()?.type === "decks" ? button("resumeEditing", "draft-resume", "", "small") : "")
    + (DeckAI.hasBackup() ? button("deckAiRestore", "deck-ai-restore", "", "small") : "") + "</div>";
  const inGame = (state.save?.data?.decks || []).map(deck => ["game-" + deck.slot, deck]);
  const local = state.records.decks.map(deck => [String(deck.id), deck]);
  return '<section class="deck-archive-hero room-art">' + head("deckArchive", "deckDesc", actions) + '</section>'
    + tabs(tab, ["plans", "lists", "compare"], "deck-tab")
    + (tab === "plans" ? featureSettings() + deckShelf("gameShelf", inGame, "game-shelf", "noGameDecks")
    + deckShelf("localShelf", local, "local-shelf", "noLocalDecks")
      : tab === "lists" ? panel("lists", listRecords()) : panel("compare", comparisonView()));
}
function currentSection() {
  return state.draft.type === "lists" ? "cards" : state.section;
}
function selectedRows() {
  const cards = deckEntries(state.draft.record[currentSection()]);
  return cards.length ? '<div class="builder-cards">' + cards.map(card => builderCard(card, false)).join("") + '</div>' : empty("noSection");
}
function draftSummary() {
  const draft = state.draft;
  const totals = draft.type === "lists" ? tag(n(draft.record.cards.length) + " " + t("cards")) : "";
  const undo = draft.undo ? button("undoEditing", "draft-undo", "", "small") : "";
  return totals || undo ? '<div class="tags">' + totals + undo + "</div>" : "";
}
function draftCount(draft) {
  return sections.reduce((sum, key) => sum + (draft.record[key]?.length || 0), 0);
}
function selectDraftTab(value) {
  const draft = state.draft;
  if (!draft || !["search", "deck"].includes(value)) return;
  draft.mobileTab = value;
  document.querySelector(".deck-editor").dataset.mobileTab = value;
  for (const tab of document.querySelectorAll('[data-action="draft-mobile-tab"]')) tab.setAttribute("aria-pressed", String(tab.dataset.value === value));
  persistDraft();
}
function builderResults(items) {
  const draft = state.draft;
  const reasons = new Map((draft.related?.items || []).map(item => [item.id, item.reason]));
  const excluded = new Set(draftExclusions(draft));
  const available = items.filter(card => !excluded.has(Number(card.id)));
  return available.length ? '<div class="builder-cards">' + available.map(card => builderCard(cacheCard(card), true,
    relationText(reasons.get(card.id)))).join("") + "</div>" : empty("noCards");
}
function draftBulk() {
  return '<span class="muted" role="status">' + esc(t("selectedCards")) + " · " + n(state.draft.selected.size) + '</span>'
    + button("draftBulkAdd", "draft-bulk-add", state.draft.selected.size ? "" : "disabled", "small");
}
function draftSectionTabs() {
  return '<div class="section-tabs builder-sections">' + sections.map(key =>
    '<button type="button" class="button" data-action="draft-section" data-value="' + key + '" aria-pressed="'
    + (key === state.section) + '">' + esc(t(key)) + ' <span class="builder-section-meter"><span data-draft-section-count="' + key + '">'
    + n(state.draft.record[key].length) + '</span><span class="builder-section-limit">/' + n(limits[key]) + '</span></span></button>'
  ).join("") + '</div>';
}
function draftInventory() {
  const collection = state.save?.data?.collection;
  return collection?.inventory_status === "complete" && !state.save.data_stale ? collection.owned : null;
}
function draftStock(id, draft = state.draft) {
  const collection = draftInventory();
  const copies = collection ? collection[id] || 0 : null;
  const used = draft.type === "lists" ? Number(draft.record.cards.includes(id)) : deckRequirements(draft.record).get(id) || 0;
  return { copies, used, remaining: copies === null ? null : Math.max(0, copies - used) };
}
function draftAddControl(id, stock = draftStock(id)) {
  const draft = state.draft;
  const isList = draft.type === "lists";
  const section = isList ? "cards" : deckSectionForCard(id, currentSection());
  const planning = !isList && stock.remaining === 0;
  return {
    label: isList ? "addCard" : planning ? "planCopy" : "addToDraft",
    short: planning ? "planCopyShort" : "draftAddShort",
    disabled: draft.saving || (isList ? stock.used > 0 : draftAtLimit(draft.record, id, section, stock.used)),
  };
}
function builderCard(card, adding, relation = "") {
  const draft = state.draft;
  const id = Number(card.id);
  const isList = draft.type === "lists";
  const choose = adding && draft.chooseSeed;
  const stock = draftStock(id, draft);
  const control = draftAddControl(id, stock);
  const action = choose ? "draft-anchor" : adding ? "draft-add" : "draft-remove";
  const actionLabel = t(choose ? "useAnchor" : adding ? control.label : "remove");
  const actionText = !adding ? "−" : choose || isList ? esc(actionLabel)
    : '<span class="builder-add-full">' + esc(actionLabel) + '</span><span class="builder-add-short">' + esc(t(control.short)) + '</span>';
  const label = actionLabel + " · " + card.name;
  const canDrag = !draft.saving && (!adding || (!choose && !isList && stock.used < 3 && stock.remaining !== 0));
  const drag = canDrag ? ' data-draft-drag="' + id + '"' + (adding ? "" : ' data-draft-return="' + currentSection() + '"') : "";
  const copies = stock.copies ?? (owned(card) || null);
  const shortage = !adding && !isList && stock.copies !== null ? Math.max(0, stock.used - stock.copies) : 0;
  return '<div class="builder-card' + (stock.copies === 0 ? ' builder-unowned' : '')
    + '"><button type="button" class="builder-preview" data-action="card" '
    + idAttr(id) + drag + '>' + cardPreview(card) + cardNovelty(card)
    + (!isList ? CardSummary.restrictionBadge(card.restriction) : "")
    + '<strong>' + esc(card.name) + '</strong></button><div class="builder-quantity">'
    + (relation ? '<span class="builder-relation">' + esc(relation) + '</span>' : "")
    + (!adding ? '<span>' + esc(t("inDraft")) + ' ×' + n(card.deckCopies) + '</span>' : "")
    + '<span>' + esc(t("inCollection")) + (copies === null ? ' —' : ' ×' + n(copies)) + '</span>'
    + (!isList ? CardSummary.restriction(card.restriction) : "")
    + (adding && !choose && !isList && stock.used && stock.remaining !== null
      ? '<span class="builder-stock">' + esc(t("draftStock")) + ' ×' + n(stock.remaining) + '</span>' : "")
    + (shortage ? '<span class="error">' + esc(t("missingCopies")) + ' · ' + n(shortage) + '</span>' : "")
    + (adding && !choose ? '<label class="check builder-multi"><input type="checkbox" class="builder-check" data-draft-select="' + id + '"'
      + (draft.selected.has(id) ? " checked" : "") + (control.disabled ? " disabled" : "") + ' aria-label="' + esc(t("selectForDraft") + " · " + card.name)
      + '">' + esc(t("selectForDraft")) + '</label>' : "")
    + '<div class="builder-card-actions"><button type="button" class="builder-action' + (adding ? ' builder-action-add' : '')
    + '" data-action="' + action + '" ' + idAttr(id)
    + (adding && !choose && control.disabled ? " disabled" : "")
    + ' aria-label="' + esc(label) + '" title="' + esc(label) + '">' + actionText + '</button>'
    + (drag ? '<span class="builder-drag-handle"' + drag + ' aria-hidden="true" title="' + esc(t("draftDragHandle")) + '">⠿</span>' : "")
    + (!adding && !isList ? button(stock.remaining === 0 ? "planCopy" : "addCopy", "draft-add",
      idAttr(id) + (control.disabled ? " disabled" : ""), "small builder-copy-action") : "")
    + '</div></div></div>';
}
const reasonLabel = { seed: "seed", related: "reasonRelated", archetype: "reasonArchetype", balance: "reasonBalance",
  low_level: "reasonLowLevel", availability: "reasonAvailability" };
function relationText(reason) {
  if (!reason) return "";
  const title = t(reason.key === "effect" ? "effectReference" : reasonLabel[reason.key] || "related");
  return title + (reason.detail ? " · " + reason.detail : "");
}
function draftExclusions(draft) {
  if (draft?.type !== "decks" || draft.showIncluded || draft.chooseSeed) return [];
  const collection = draftInventory();
  return [...deckRequirements(draft.record)]
    .filter(([id, used]) => used >= 3 || (collection && used >= (collection[id] || 0)))
    .map(([id]) => id);
}

function relatedResults() {
  const draft = state.draft;
  if (!draft.related) return draft.relatedError ? empty("unavailable") : empty("loading");
  const excluded = new Set(draftExclusions(draft));
  const items = draft.related.items.filter(item => !excluded.has(item.id));
  if (!items.length) return empty("noRelated");
  return '<div class="builder-cards">' + items.map(item => {
    const card = state.cards.get(item.id) || cacheCard(item);
    return builderCard(card, true, relationText(item.reason));
  }).join("") + '</div>';
}

function draftDeficits(draft) {
  const inventory = state.save?.data?.collection;
  if (inventory?.inventory_status !== "complete" || state.save?.data_stale) return null;
  return [...deckRequirements(draft.record)].map(([id, amount]) => [id, Math.max(0, amount - (inventory.owned[id] || 0))])
    .filter(([, amount]) => amount > 0);
}

function acquisitionInputs(draft) {
  const data = state.save?.data;
  const cards = draftDeficits(draft)?.map(([id, missing]) => ({
    id, missing, name: cardName(id), owned: data.collection.owned[id] || 0,
    image: Boolean(state.cards.get(id)?.image),
  })) ?? null;
  return { cards, balance: data?.dp ?? null, budget: draft.budget === "" ? null : Number(draft.budget),
    revision: `${state.profile}:${state.snapshot}:${state.save?.revision ?? ""}` };
}

function acquisitionCount(draft) {
  const deficits = draftDeficits(draft);
  return deficits?.length ? n(deficits.length) + " " + t("cards").toLowerCase() : "";
}

function draftRecommendation() {
  const draft = state.draft;
  const deficits = draftDeficits(draft);
  if (deficits === null) return '<p class="muted">' + esc(t("noFreshBudget")) + '</p>';
  if (!deficits.length) return '<p class="muted">' + esc(t("fullDraft")) + '</p>';
  const copies = deficits.reduce((total, [, amount]) => total + amount, 0);
  const result = draft.recommendation;
  const pack = result?.recommendation;
  if (result && !pack) {
    const message = result.status === "no_match" ? "noBudgetPack" : result.code === "shop_locked" ? "acquisitionShopLocked" : "noFreshBudget";
    return '<p class="muted">' + esc(t(message)) + '</p>';
  }
  if (!pack) return "";
  const estimate = result.estimate;
  const ranking = result.ranked?.length > 1 ? '<details class="draft-estimates"><summary>' + esc(t("acquisitionRanking")) + '</summary><ol>'
    + result.ranked.map(item => '<li>' + esc(item.pack_name) + ' · ' + n(item.covered_copies) + '/' + n(copies) + ' · ' + n(item.price) + ' DP</li>').join('')
    + '</ol></details>' : "";
  const options = estimate ? '<section class="draft-estimates"><h3>' + esc(t("acquisitionEstimate")) + '</h3><ol>'
    + estimate.options.map(option => '<li><strong>' + option.packs.map(item => n(item.quantity) + '× ' + esc(item.name)).join(' + ')
      + '</strong><div>' + n(option.price) + ' DP · ' + esc(t("acquisitionMean")) + ' '
      + option.average_copies.toLocaleString(locale(), { maximumFractionDigits: 2 }) + '/' + n(estimate.target_copies)
      + ' · ' + esc(t("acquisitionFullChance")) + ' ' + option.complete_probability.toLocaleString(locale(), { style: "percent", maximumFractionDigits: 1 })
      + '</div></li>').join('') + '</ol><details><summary>' + esc(t("acquisitionAssumptions")) + '</summary><p>' + esc(t("acquisitionDraw"))
    + '</p><p>' + esc(t("acquisitionPlans")) + ' · ' + n(estimate.samples) + ' · ' + esc(t("acquisitionPlanLimit")) + ' · ' + n(estimate.max_packs)
    + '</p></details></section>' : '';
  return '<div class="draft-recommendation"><small>' + esc(t("bestPack")) + '</small><strong>'
    + esc(pack.pack_name) + '</strong><span>' + n(pack.price) + ' DP · ' + esc(t("maxPacks")) + ' ' + n(pack.max_packs)
    + ' · ' + esc(t("poolCoverage")) + ' ' + n(pack.covered_copies) + '/' + n(copies) + '</span>'
    + link("packs", "#packs/" + Number(pack.pack_id), "small", "arrow") + '</div>' + ranking + options;
}

function acquisitionView(draft) {
  return '<details class="draft-acquisition" data-detail-key="draft-acquisition"><summary>'
    + '<img src="' + companionAssetRoot + 'art/nav-packs.webp" alt="" width="26" height="26">'
    + '<strong>' + esc(t("buyPlan")) + '</strong><span id="draft-acquisition-count">' + esc(acquisitionCount(draft)) + '</span></summary>'
    + '<div id="draft-acquisition-planner"></div>'
    + '<details class="draft-acquisition-budget" data-detail-key="draft-acquisition-budget"><summary>' + esc(t("acquisitionWholeDeck"))
    + '</summary><form id="draft-budget-form" class="actions"><label class="field"><span>' + esc(t("budget"))
    + '</span><input name="budget" type="number" min="0" step="1" value="' + esc(draft.budget ?? "")
    + '" placeholder="' + esc(n(state.save?.data?.dp)) + '"></label>'
    + '<button class="button small" type="submit">' + esc(t("acquisitionEstimate")) + '</button></form>'
    + '<div id="draft-recommendation" aria-live="polite">' + draftRecommendation() + '</div></details></details>';
}
function suggestionResults() {
  if (!state.suggestions) return "";
  const items = state.suggestions.items || [];
  return panel("suggestions", items.length ? '<div class="list" data-card-list="draft-suggestions">' + items.map(item => {
    const card = cacheCard(item.card);
    return '<div class="record-row suggested-card"><div><button type="button" class="text-button" data-action="card" ' + idAttr(card.id) + ">"
      + cardPreview(card) + '<span>' + esc(card.name) + "</span></button> ×" + n(item.copies) + "<br><small>" + esc((item.reasons || []).map(reason => t(reasonLabel[reason.key] || reason.key)
        + (reason.detail ? " · " + (reason.key === "balance" ? t(reason.detail) : reason.detail) : "")).join(" · ")) + "</small></div>"
      + button("addCard", "draft-add", idAttr(card.id) + ' data-section="' + esc(item.section || "main") + '"', "small") + "</div>";
  }).join("") + "</div>" : empty("noSuggestions"), items.length ? button("applySuggestions", "apply-suggestions", "", "small") : "");
}
function slotOptions(items, includeEmpty = false) {
  const choices = items.map(({slot, name}) => [String(slot), t("slot") + " " + n(slot) + " · " + (name ?? t("emptySlot"))]);
  return includeEmpty ? [["", t("noSlot")], ...choices] : choices;
}

function draftSlotOptions() {
  const names = new Map((state.save?.data?.decks || []).map(deck => [deck.slot, deck.name]));
  return slotOptions(Array.from({length: 32}, (_, index) => ({slot: index + 1, name: names.get(index + 1) ?? null})), true);
}

function deckAvatarSelection(id) {
  const avatar = selectedDeckAvatar(id);
  const name = avatar?.name || t(id == null ? "neutralDeckAvatar" : "lockedDeckAvatar");
  return '<span class="deck-portrait">' + deckAvatarArt(avatar) + '</span><span>' + esc(name) + '</span>';
}

function deckAvatarChoices(picker, id) {
  const neutral = { id: null, name: t("neutralDeckAvatar") };
  return [neutral, ...state.deckAvatars].map(avatar => {
    const value = avatar.id ?? "";
    return '<label class="deck-avatar-option"><input type="radio" id="' + picker + '-avatar-choice-' + (value === "" ? "default" : value)
      + '" name="' + picker + '-avatar" value="' + value
      + '"' + (id === avatar.id ? ' checked' : '') + '><span class="deck-portrait">'
      + deckAvatarArt(avatar.id === null ? null : avatar) + '</span><span>' + esc(avatar.name) + '</span></label>';
  }).join("");
}

function deckAvatarPicker(picker, id, disabled = false) {
  const key = picker + "-avatar-picker";
  return '<details class="deck-avatar-picker" id="' + key + '" data-detail-key="' + key + '" data-deck-avatar-picker="' + picker
    + '"><summary><span>' + esc(t("deckAvatar")) + '</span><span class="deck-avatar-current">' + deckAvatarSelection(id)
    + '</span></summary><fieldset class="deck-avatar-choices" aria-label="' + esc(t("deckAvatar")) + '"' + (disabled ? " disabled" : "")
    + '>' + deckAvatarChoices(picker, id) + '</fieldset><p>' + esc(t("deckAvatarUnlock")) + '</p></details>';
}

function deckOwnerField(id, value = "", disabled = false) {
  return field(id, "deckOwner", '<input type="text" id="' + id + '" maxlength="100" value="' + esc(value || "")
    + '" autocomplete="off"' + (disabled ? " disabled" : "") + '>');
}

function editorView() {
  const draft = state.draft;
  const data = draft.record;
  const isList = draft.type === "lists";
  const key = isList ? "listName" : "deckName";
  const readonly = isList && Object.values(specialNames).includes(data.name);
  const name = field("record-name", key, '<input id="record-name" maxlength="100" value="' + esc(readonly ? listName(data) : data.name)
    + '"' + (readonly ? " readonly" : "") + (draft.saving ? " disabled" : "") + ">");
  const tabsMarkup = isList ? "" : draftSectionTabs();
  const related = !isList && !draft.chooseSeed && draft.source === "related" && draft.seed;
  const suggestions = isList ? "" : draft.chooseSeed ? '<section class="draft-anchor"><strong>' + esc(t("anchorTitle"))
    + '</strong><p>' + esc(t("anchorHelp")) + '</p>' + button("noAnchor", "draft-no-anchor", "", "small") + '</section>'
    : '<section class="draft-anchor"><div class="suggest-controls">'
      + (draft.seed ? '<button type="button" class="builder-anchor-card text-button'
        + (draftStock(draft.seed, draft).copies === 0 ? ' builder-unowned' : '') + '" data-action="card" ' + idAttr(draft.seed) + '>'
        + cardPreview(state.cards.get(draft.seed)) + '<strong>' + esc(t("seed") + " · " + cardName(draft.seed)) + '</strong></button>' : "")
      + button(draft.seed ? "changeAnchor" : "useAnchor", "draft-choose-anchor", "", "small")
      + button("suggest", "draft-suggest", "", "small") + '</div>'
      + (draft.seed ? '<div class="actions draft-source">'
        + button("related", "draft-source", 'id="draft-source-related" data-value="related" aria-pressed="' + Boolean(related) + '"', "small")
        + button("browseCards", "draft-source", 'data-value="search" aria-pressed="' + !related + '"', "small") + '</div>' : "")
      + '<label class="check"><input type="checkbox" id="draft-show-included"' + (draft.showIncluded ? " checked" : "")
      + '>' + esc(t("showIncluded")) + '</label></section>';
  const slots = isList || draft.game ? "" : field("chosen-game-slot", "slot", select("chosen-game-slot", draftSlotOptions(),
    String(data.game_slot ?? ""), "slot"));
  const deckFields = isList ? "" : '<details class="builder-metadata" data-detail-key="draft-metadata"><summary>'
    + esc(t("deckMetadata")) + (draft.game ? '<span class="builder-origin">' + esc(t("slot")) + ' ' + n(draft.game.slot) + '</span>' : "")
    + '</summary><div class="builder-identity">' + deckOwnerField("record-owner", data.owner_name, draft.saving)
    + slots + deckAvatarPicker("deck", data.avatar_id, draft.saving) + '</div></details>';
  const binderTools = !suggestions ? "" : draft.chooseSeed || draft.seed ? suggestions
    : '<details class="builder-tools" data-detail-key="draft-tools"><summary>' + esc(t("deckBuilderTools")) + '</summary>' + suggestions + '</details>';
  const locked = draft.saving ? "disabled" : "";
  const controls = button("save", "draft-save", locked, "primary")
    + (host && !isList && !draft.game ? button("useSelectedSlot", "draft-save-game", locked, "small") : "");
  const aiButton = isList ? "" : button("deckAiTitle", "deck-ai-open", 'id="deck-ai-builder-entry"', "small deck-ai-entry", "chat");
  const excluded = sections.filter(part => draft.excluded?.[part]).map(part => t(part) + " +" + n(draft.excluded[part]));
  const overflowNotice = excluded.length ? '<p class="issues" role="status">' + esc(t("draftOverflow")) + " · "
    + esc(excluded.join(" · ")) + "</p>" : "";
  const dropTargets = (isList ? "" : '<div class="builder-drop-dock" data-draft-dock="add" aria-hidden="true" hidden><div>'
      + sections.map(section => '<span data-draft-drop="' + section + '">' + esc(t(section)) + '</span>').join("") + '</div></div>')
    + '<div class="builder-drop-dock" data-draft-dock="remove" aria-hidden="true" hidden>'
    + '<span data-draft-drop="collection">' + esc(t("draftReturnDrop")) + '</span></div>'
    + '<div class="builder-drag-preview" aria-hidden="true" hidden></div><div class="builder-drag-hint" aria-hidden="true" hidden></div>';
  return '<header class="builder-command room-art"><h1>' + esc(t(isList ? "lists" : "deckBuilder")) + '</h1>'
    + '<div class="builder-name">' + name + '</div><div class="actions builder-command-actions">'
    + aiButton + controls + button("cancel", "draft-cancel", draft.saving && (!draft.waiting || draft.applying) ? "disabled" : "", "small") + '</div></header>'
    + '<div id="draft-save-status" role="status">' + gameDraftStatus(draft) + '</div>' + overflowNotice + deckFields
    + (isList ? "" : acquisitionView(draft))
    + (isList ? "" : '<div class="draft-mobile-tabs" role="group" aria-label="' + esc(t("deckBuilder")) + '">'
      + button("deckTabSearch", "draft-mobile-tab", 'id="draft-mobile-search" data-value="search" aria-controls="draft-binder" aria-pressed="' + (draft.mobileTab === "search") + '"', "small")
      + '<button type="button" class="button small" data-action="draft-mobile-tab" data-value="deck" aria-controls="draft-composition" aria-pressed="'
      + (draft.mobileTab === "deck") + '">' + esc(t("deckTabDeck")) + ' <span id="draft-mobile-count">' + n(draftCount(draft)) + '</span></button></div>')
    + '<div id="draft-feedback" class="builder-feedback" role="status" hidden></div>'
    + '<div class="editor deck-editor' + (draft.multi ? ' builder-selecting' : '') + '"' + (!isList ? ' data-mobile-tab="' + draft.mobileTab + '"' : '')
    + '><section id="draft-composition" class="panel builder-panel" aria-labelledby="draft-composition-title"' + (isList ? "" : ' data-draft-drop="current"')
    + '><div class="panel-head"><h2 id="draft-composition-title">' + esc(t("composition"))
    + '</h2><div id="draft-counts">' + draftSummary() + '</div></div>' + tabsMarkup
    + '<div class="builder-composition-tools">' + (isList ? "" : '<span class="builder-copy-limit">' + esc(t("deckCopyLimit")) + '</span>')
    + '</div><p class="builder-drag-help">' + esc(t("draftReturnHelp")) + '</p>'
    + '<div id="draft-items" class="result-list" data-card-list="draft-items">'
    + selectedRows() + '</div></section><div id="draft-binder" data-draft-drop="collection">'
    + '<section class="panel builder-panel builder-catalog" aria-labelledby="draft-catalog-title"><div class="builder-catalog-header"><div class="panel-head"><h2 id="draft-catalog-title">'
    + esc(t("cardBinder")) + '</h2></div><div class="builder-toolbelt">' + binderTools
    + (draft.chooseSeed ? '' : '<details class="builder-select-mode"' + (draft.multi ? ' open' : '') + '><summary>'
      + esc(t("bulkSelect")) + '</summary><div class="builder-bulk" id="draft-bulk">' + draftBulk() + '</div></details>')
    + '</div></div>' + (isList ? "" : deckRestrictionsPanel())
    + (isList || draft.chooseSeed ? "" : '<p class="builder-drag-help">' + esc(t("draftDragHelp")) + '</p>')
    + (related ? '<div id="draft-related" data-card-list="draft-related">' + relatedResults() + '</div>' : '<div id="builder-search"></div>')
    + '</section>'
    + '<div id="suggestion-items">' + suggestionResults() + "</div></div>"
    + (isList ? "" : '<aside id="deck-ai-dock" hidden></aside>') + dropTargets + "</div>";
}

const restrictionTabs = [
  ["restricted", "Todas", "All"],
  ["forbidden", "Proibidas", "Forbidden"],
  ["limited", "Limitadas", "Limited"],
  ["semi-limited", "Semilimitadas", "Semi-limited"],
];
const restrictionTitle = () => prefs.lang === "en" ? "In-game card restrictions" : "Restrições de cartas do jogo";
function deckRestrictionsPanel() {
  const selected = state.draft.restrictionScope || "restricted";
  const tabs = restrictionTabs.map(([id, pt, en]) => '<button type="button" class="button small"'
    + ' data-action="draft-restriction" data-value="' + id + '" aria-pressed="' + (selected === id) + '">'
    + esc(prefs.lang === "en" ? en : pt) + '</button>').join("");
  return '<details class="builder-restrictions" id="draft-restrictions-panel" data-detail-key="draft-restrictions">'
    + '<summary><img src="' + companionAssetRoot + 'art/filter-game-restrictions.webp" alt="" width="24" height="24" decoding="async">'
    + esc(restrictionTitle()) + '</summary>'
    + '<div class="actions builder-restriction-tabs" role="group" aria-label="' + esc(restrictionTitle()) + '">'
    + tabs + '</div><div id="draft-restrictions-search"></div></details>';
}
function syncDraftRestrictions() {
  const panel = $("draft-restrictions-panel");
  if (!panel?.open || !state.draft) {
    restrictionSearch?.destroy();
    restrictionSearch = null;
    return;
  }
  if (!restrictionSearch) {
    const draft = state.draft;
    restrictionSearch = CardSearch.mount($("draft-restrictions-search"), {
      selection: draft.restrictionSearch ||= CardSearch.stateFor(),
      scope: {restriction: draft.restrictionScope || "restricted"}, limit: 24,
      renderItems: items => cardGrid(items, {showRestriction: true}),
    });
  }
}
function selectDraftRestriction(value) {
  if (!restrictionSearch || !state.draft || !restrictionTabs.some(([id]) => id === value)) return;
  state.draft.restrictionScope = value;
  for (const tab of $("draft-restrictions-panel").querySelectorAll('[data-action="draft-restriction"]')) {
    tab.setAttribute("aria-pressed", String(tab.dataset.value === value));
  }
  restrictionSearch.setScope({restriction: value});
}

function devicesView() {
  const data = state.devices;
  const enabled = data?.enabled;
  const toggle = button(enabled ? "disableLan" : "enableLan", "lan-toggle", (data ? "" : "disabled") + ' data-enabled="' + !enabled + '"', "primary");
  const address = data?.local && enabled && data.url ? '<div class="device-invite"><div class="device-invite-link">'
    + '<label for="lan-url" class="label">' + esc(t("shareUrl")) + '</label><div class="device-url">'
    + '<input id="lan-url" type="url" value="' + esc(data.url) + '" readonly>' + button("copyUrl", "lan-copy")
    + "</div></div>" + DeviceQR.render(data.url, { lang: prefs.lang }) + "</div>" : "";
  const devices = data?.items || [];
  return head("devices", "devicesDesc") + panel("lan", (host ? toggle : "<p>" + esc(t("lanOnlyHost")) + "</p>")
    + ((!enabled && data) ? '<p class="status-text">' + esc(t("lanDisabled")) + "</p>" : "") + address)
    + (window.BoosterOpening?.devicePanel?.() || "")
    + (host ? panel("deviceList", devices.length ? rows([t("device"), "IP", t("lastSeen")],
      devices.map(item => [item.name, item.address, when(item.seen_at)])) : empty("noDevices")) : "");
}
function desktopWindowSettingsView() {
  if (!hasDesktopWindow) return "";
  const fields = desktopWindowFields.map(([key, label, options]) => {
    const id = "desktop-window-" + key;
    return field(id, label, select(id, options.map(([value, title]) => [value, t(title)]), desktopWindowState.draft[key], label));
  }).join("");
  return panel("desktopWindow", '<form id="desktop-window-form"><div class="actions">' + fields
    + '</div><p id="desktop-window-screen" class="status-text" hidden></p><div class="actions">'
    + '<button type="submit" class="button primary" disabled>' + esc(t("desktopApply")) + '</button></div>'
    + '</form><p id="desktop-window-status" class="status-text" role="status"></p>');
}

function syncDesktopWindowSettings() {
  const form = $("desktop-window-form");
  if (!form) return;
  const { draft, ready, screen, pending, notice, error } = desktopWindowState;
  form.setAttribute("aria-busy", String(Boolean(pending)));
  for (const [key] of desktopWindowFields) {
    const field = $("desktop-window-" + key);
    field.value = draft[key];
    field.disabled = !ready || Boolean(pending);
  }
  const monitor = $("desktop-window-screen");
  monitor.hidden = !screen;
  monitor.textContent = screen ? `${t("desktopScreen")} · ${screen.width} × ${screen.height}` : "";
  const button = form.querySelector('button[type="submit"]');
  button.disabled = Boolean(pending);
  button.textContent = t(ready ? "desktopApply" : "retry");
  const status = $("desktop-window-status");
  status.textContent = error || (notice ? t(notice) : "");
  status.classList.toggle("error", Boolean(error) || notice === "desktopWindowUnavailable");
  status.hidden = !status.textContent;
}

function requestDesktopWindow(action) {
  if (!hasDesktopWindow || desktopWindowState.pending) return;
  desktopWindowState.pending = action;
  desktopWindowState.notice = action === "apply" ? "desktopWindowApplying" : "desktopWindowLoading";
  desktopWindowState.error = "";
  const unavailable = () => {
    clearTimeout(desktopWindowState.timer);
    desktopWindowState.pending = "";
    desktopWindowState.notice = "desktopWindowUnavailable";
    if (action === "apply") programReport("window_failed");
    syncDesktopWindowSettings();
  };
  desktopWindowState.timer = setTimeout(unavailable, 5000);
  syncDesktopWindowSettings();
  const message = { channel: desktopWindowChannel, action };
  try {
    desktopWindowBridge.postMessage(action === "apply" ? { ...message, ...desktopWindowState.draft } : message);
  } catch {
    unavailable();
  }
}

function acceptDesktopWindow({ data }) {
  if (data?.channel !== desktopWindowChannel || data.type !== "state") return;
  const { screen, error } = data;
  const verifiedState = desktopWindowFields.every(([key, , options]) => options.some(([value]) => value === data[key]));
  if (verifiedState) {
    desktopWindowState.draft = Object.fromEntries(desktopWindowFields.map(([key]) => [key, data[key]]));
    desktopWindowState.ready = true;
  }
  desktopWindowState.screen = Number.isInteger(screen?.width) && screen.width > 0
    && Number.isInteger(screen?.height) && screen.height > 0 ? screen : null;
  desktopWindowState.error = typeof error === "string" ? error : "";
  desktopWindowState.notice = !verifiedState ? "desktopWindowUnavailable"
    : desktopWindowState.pending === "apply" && !desktopWindowState.error ? "desktopWindowSaved" : "";
  clearTimeout(desktopWindowState.timer);
  if (desktopWindowState.pending === "apply") {
    if (verifiedState && !desktopWindowState.error) programReport("window_applied", { mode: data.mode });
    else programReport("window_failed");
  }
  desktopWindowState.pending = "";
  syncDesktopWindowSettings();
}

function settingsView() {
  const languages = [["pt", "Português"], ["en", "English"]];
  return head("settings") + '<div class="split">' + panel("preferences", field("language", "lang", select("language", languages, prefs.lang, "lang"))
    + field("theme-setting", "theme", select("theme-setting", choices(["dark", "light"]), prefs.theme, "theme"))
    + '<label class="check"><input type="checkbox" id="skip-intro-setting"' + (prefs.skipIntro ? " checked" : "")
    + '>' + esc(t("skipIntro")) + '</label>')
    + panel("notifications", '<label class="check"><input type="checkbox" id="sound-setting"' + (prefs.sound ? " checked" : "")
      + '>' + esc(t("sound")) + '</label><p class="status-text">' + esc(t("soundDesc")) + "</p>"
      + button("testSound", "test-sound") + '<label class="check"><input type="checkbox" id="muted-setting"'
      + (prefs.muted ? " checked" : "") + '>' + esc(t("mute")) + "</label>") + "</div>" + desktopWindowSettingsView() + DesktopUpdate.settings()
    + (host ? '<div id="save-settings"></div><div id="deck-ai-settings" tabindex="-1"></div>' : "")
    + panel("dataSource", '<p class="status-text">' + esc(t("subtitle")) + "</p>" + (host ? link("apiDocs", "/docs", "small") : ""));
}

function dialogTop(title) {
  return '<div class="dialog-top"><span class="label">' + esc(t(title)) + '</span>'
    + button("close", "close-dialog", "", "small") + "</div>";
}
function cardViewerFacts(card, rarity) {
  const field = (label, icon, value, html = false) => value === "" ? ""
    : '<div class="card-viewer-fact"><dt>' + esc(t(label)) + '</dt><dd>'
      + (icon ? '<img src="' + companionAssetRoot + 'art/' + icon + '.webp" alt="" width="20" height="20">' : "")
      + (html ? value : '<span>' + esc(value) + '</span>') + '</dd></div>';
  const group = (title, fields) => fields ? '<section class="card-viewer-facts"><h3>' + esc(t(title))
    + '</h3><dl>' + fields + '</dl></section>' : "";
  const type = ["monster", "spell", "trap"].includes(card.type) ? card.type : "cards";
  const attribute = ["light", "dark", "water", "fire", "earth", "wind", "divine"].includes(card.attribute);
  const subtypes = (card.subtypes?.length ? card.subtypes : [card.subtype])
    .filter(subtype => subtype && subtype !== card.type).map(CardSearch.cardLabel).join(" · ");
  const level = card.link > 0 ? field("link", "booster-card-link", n(card.link))
    : card.rank > 0 ? field("xyzRank", "filter-rank", n(card.rank))
    : card.level > 0 ? field("level", "booster-card-level", n(card.level)) : "";
  const identity = field("type", "filter-" + type, t(card.type))
    + (attribute ? field("attribute", "filter-" + card.attribute, attributeName(card.attribute)) : "")
    + field("rarity", rarity ? "" : "filter-pack", rarity ? CardSummary.rarityLabel(rarity) : t("unavailable"), Boolean(rarity))
    + field("race", "filter-race", card.race ? CardSearch.cardLabel(card.race) : "")
    + field("subtype", "filter-subtype", subtypes);
  const battle = card.type === "monster" ? level
    + field("ATK", "booster-card-attack", CardSummary.points(card, "attack"))
    + (!card.link ? field("DEF", "booster-card-defense", CardSummary.points(card, "defense")) : "")
    + (Number.isInteger(card.scale) ? field("pendulumScale", "filter-scale", n(card.scale)) : "") : "";
  return group("classification", identity) + group("combatStats", battle);
}
function cardViewerPresentation(card, entry) {
  const links = card.related_cards || card.related || [];
  const packs = card.pack_names || card.packs || [];
  const listRecordIds = state.records.lists.filter(item => !item.cards.includes(card.id));
  const draft = state.route === "decks" ? state.draft : null;
  const canAdd = draft && !draft.chooseSeed && !draft.saving;
  const draftControl = canAdd ? draftAddControl(Number(card.id)) : null;
  const primaryAction = draftControl ? button(draftControl.label, "draft-add-from-card",
    idAttr(card.id) + (draftControl.disabled ? " disabled" : ""), "primary")
    : button("useAnchor", "suggest-from-card", idAttr(card.id), "small");
  const actions = '<div class="actions">' + primaryAction + ["favorites", "wishlist"].map(key => {
      const present = specialList(key)?.cards.includes(card.id);
      return button(key, "favorite",
        idAttr(card.id) + ' data-value="' + key + '" aria-pressed="' + Boolean(present) + '"', "small");
    }).join("") + button(state.draft?.type === "decks" ? "deckAiCard" : "deckAiAskCard", "deck-ai-card", idAttr(card.id), "small deck-ai-entry", "chat")
    + '</div><div data-viewer-part="feedback" class="card-viewer-feedback" role="status" hidden></div>';
  const reading = cardViewerFacts(card, entry.rarity ?? card.rarity)
    + '<section class="card-viewer-effect"><h3>' + esc(t("cardEffect")) + '</h3><p>'
    + esc(card.description || t("unavailable")) + '</p></section>'
    + (canAdd && draft.type === "decks" ? '<div class="actions detail-part">' + button("useAnchor", "suggest-from-card", idAttr(card.id), "small") + '</div>' : "")
    + (listRecordIds.length ? '<form id="add-list-form" class="actions" data-id="' + card.id + '">'
      + select("list-picker", listRecordIds.map(item => [item.id, listName(item)]), "", "chooseList")
      + '<button type="submit" class="button small">' + esc(t("addToList")) + "</button></form>" : "")
    + (packs.length ? '<section class="detail-part"><h3>' + esc(t("packs")) + '</h3><div class="tags">'
      + packs.map(pack => typeof pack === "object" ? '<button type="button" class="button small" data-action="inspect-pack" '
        + idAttr(pack.id) + ">" + esc(pack.name) + "</button>" : tag(pack)).join("") + "</div></section>" : "")
    + (names(card.archetypes).length ? '<section class="detail-part"><h3>' + esc(t("archetypes")) + '</h3><div class="tags">'
      + names(card.archetypes).map(item => tag(item)).join("") + "</div></section>" : "")
    + (names(card.deck_names).length ? '<section class="detail-part"><h3>' + esc(t("deckUsage")) + '</h3><div class="tags">'
      + names(card.deck_names).map(item => tag(item, "cyan")).join("") + "</div></section>" : "")
    + (links.length ? '<details class="detail-part card-viewer-related"><summary>' + esc(t("related")) + '</summary>' + cardGrid(links) + '</details>' : "");
  const meta = (entry.label ? esc(entry.label) + " · " : "") + "#" + n(card.id) + " · " + esc(t("inCollection")) + " ×" + n(owned(card));
  return { stage: cardPreview(card, true), meta, reading, actions };
}
function showDialog(content, title = "") {
  const dialog = $("detail");
  $("detail-body").innerHTML = content;
  dialog.setAttribute("aria-label", title || t("collection"));
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}
function importDialog() {
  showDialog(dialogTop("importYdk") + '<form id="import-form">'
    + field("ydk-file", "ydkFile", '<input type="file" id="ydk-file" accept=".ydk,text/plain" required>')
    + field("ydk-name", "deckName", '<input type="text" id="ydk-name" maxlength="100" autocomplete="off">')
    + deckOwnerField("ydk-owner") + deckAvatarPicker("ydk", null)
    + '<button type="submit" class="button primary">' + esc(t("importYdk")) + "</button></form>", t("importYdk"));
}

const views = { home: dashboard, collection: collectionView, packs: packsView, decks: deckView, campaign: campaignShowcase,
  stats: statsView, history: historyView, achievements: achievementsShowcase, devices: devicesView,
  gallery: galleryView, settings: settingsView, toth: () => '<div id="toth-page"></div>' };
let viewSearch;
let restrictionSearch;
let logsView;
let acquisitionPlanner;
let matchView;
let pendingCampaignDuel = null;
function restoreViewFocus(view, previous) {
  if (!previous || previous === view || previous.isConnected) return;
  let replacement = previous.id && $(previous.id);
  const group = previous.closest("details[data-detail-key]");
  const scope = group ? [...view.querySelectorAll("details[data-detail-key]")]
    .find(item => item.dataset.detailKey === group.dataset.detailKey) : view;
  if (!replacement && previous.matches("summary")) replacement = scope?.querySelector("summary");
  if (!replacement && previous.hasAttribute("href")) {
    replacement = [...(scope?.querySelectorAll("[href]") || [])].find(item => item.getAttribute("href") === previous.getAttribute("href"));
  }
  if (!replacement && previous.dataset.action) {
    replacement = [...(scope?.querySelectorAll("[data-action]") || [])].find(item =>
      item.dataset.action === previous.dataset.action && item.dataset.id === previous.dataset.id && item.dataset.value === previous.dataset.value);
  }
  if (!replacement && previous.id === "lan-url") replacement = view.querySelector('[data-action="lan-toggle"]');
  if (!replacement && state.route === "devices" && previous.dataset.action === "retry") {
    replacement = view.querySelector('[data-action="lan-toggle"]:enabled') || view;
  }
  if (!replacement) return;
  replacement.focus({ preventScroll: true });
  if (previous.selectionStart != null && replacement.setSelectionRange) {
    replacement.setSelectionRange(previous.selectionStart, previous.selectionEnd, previous.selectionDirection);
  }
}

function navigateToCampaignDuel(view) {
  if (!pendingCampaignDuel) return;
  const episode = view.querySelector('details[data-campaign-duel="' + pendingCampaignDuel + '"]');
  if (!episode) return;
  pendingCampaignDuel = null;
  episode.open = true;
  episode.querySelector("summary")?.focus({ preventScroll: true });
  episode.scrollIntoView({ block: "start" });
}

function render({ preserve = true } = {}) {
  const view = $("view");
  const previous = preserve && view.contains(document.activeElement) ? document.activeElement : null;
  DeckAI.beforeRender();
  const details = new Map(preserve ? [...view.querySelectorAll("details[data-detail-key]")]
    .map(item => [item.dataset.detailKey, item.open]) : []);
  cancelDraftDrag();
  viewSearch?.destroy();
  viewSearch = null;
  restrictionSearch?.destroy();
  restrictionSearch = null;
  logsView?.destroy();
  logsView = null;
  acquisitionPlanner?.destroy();
  acquisitionPlanner = null;
  matchView?.destroy();
  matchView = null;
  unmountShowcaseCharts();
  view.setAttribute("aria-busy", String(state.loading));
  try {
    view.innerHTML = (state.error ? '<p class="issues error" role="alert">' + esc(state.error) + " "
      + button("retry", "retry", "", "small") + "</p>" : "") + views[state.route]();
    if ($("collection-search")) viewSearch = CardSearch.mount($("collection-search"), { selection: state.collectionSearch });
    if ($("builder-search") && state.draft) {
      const draft = state.draft;
      draft.searchExclusions = draftExclusions(draft).join(",");
      viewSearch = CardSearch.mount($("builder-search"),
        { selection: draft.search, limit: 36, renderItems: builderResults, excludeIds: () => draftExclusions(draft) });
    }
    if (state.route === "stats" || $("compare-data")) mountShowcaseCharts();
    if (state.route === "home") window.DuelTracker?.hydrate?.(view);
    if (state.route === "settings") {
      window.DuelTracker?.mountSettings?.(view);
      window.SaveSettings?.mount($("save-settings"), { onApplied: () => api("/api/state", { cache: "no-store" }).then(acceptState) });
      syncDesktopWindowSettings();
      DesktopUpdate.syncSettings();
    }
    if (state.route === "devices") window.BoosterOpening?.hydrateDevice?.(view, previous?.id);
    const logs = $("program-logs");
    if (logs) logsView = window.ProgramLogs?.mount(logs, { local: host, api, lang: prefs.lang, state: state.logs });
    const matchOptions = { local: host, api, lang: prefs.lang };
    if ($("match-history")) matchView = window.DeckMatchStats?.mountMatches($("match-history"), matchOptions);
    if ($("deck-statistics")) {
      matchView = window.DeckMatchStats?.mountDecks($("deck-statistics"), {
        ...matchOptions, deckKey: state.statsDeck, deckVersion: state.statsVersion, deckName: findDeck(state.statsDeck)?.name,
      });
    }
    for (const detail of view.querySelectorAll("details[data-detail-key]")) {
      if (details.has(detail.dataset.detailKey)) detail.open = details.get(detail.dataset.detailKey);
    }
    syncDraftRestrictions();
    const planner = $("draft-acquisition-planner");
    if (planner) {
      const draft = state.draft;
      acquisitionPlanner = window.DeckAcquisition?.mount(planner, {
        ...acquisitionInputs(draft), api, lang: prefs.lang, state: draft.acquisition ||= {},
        hrefForPack: id => deckPacksHref(draft.game ? "game-" + draft.game.slot : state.deckFocus, id),
      });
    }
    restoreViewFocus(view, previous);
    DeckAI.mount();
    navigateToCampaignDuel(view);
    const featuredDeck = view.querySelector("[data-gallery-featured]");
    if (featuredDeck) {
      if (featuredDeck.open) void DuelistGallery.hydrateDeck(featuredDeck);
      if (pendingGalleryDeck) {
        pendingGalleryDeck = false;
        featuredDeck.querySelector("summary").focus({preventScroll: true});
        featuredDeck.scrollIntoView({block: "start"});
      }
    }
  } catch (error) {
    console.error(error);
    programReport("interface_error", { error_type: diagnosticError(error) });
    view.innerHTML = '<p class="issues error" role="alert">' + esc(t("unavailable")) + " " + button("retry", "retry") + "</p>";
  }
}
function updateDraft(inventoryChanged = false) {
  if (!state.draft || !$("draft-items")) return;
  const draft = state.draft;
  const active = document.activeElement;
  redrawDraftList($("draft-items"), selectedRows(), () => $("record-name"));
  $("draft-counts").innerHTML = draftSummary();
  if ($("draft-bulk")) $("draft-bulk").innerHTML = draftBulk();
  if (draft.type === "decks") {
    $("draft-mobile-count").textContent = n(draftCount(draft));
    const signature = JSON.stringify(draftContents(draft));
    const compositionChanged = draft.compositionSignature !== signature;
    const sectionChanged = draft.renderedSection !== state.section;
    draft.renderedSection = state.section;
    if (compositionChanged || inventoryChanged) {
      draft.compositionSignature = signature;
      draft.recommendation = null;
    }
    if (compositionChanged || inventoryChanged || sectionChanged) {
      const exclusions = draftExclusions(draft).join(",");
      const searchChanged = draft.searchExclusions !== exclusions;
      draft.searchExclusions = exclusions;
      const related = $("draft-related");
      if (related) {
        redrawDraftList(related, relatedResults(), () => $("draft-source-related"));
      }
      const anchor = document.querySelector(".builder-anchor-card");
      anchor?.classList.toggle("builder-unowned", draftStock(draft.seed, draft).copies === 0);
      viewSearch?.updateItems();
      if (searchChanged || inventoryChanged) void viewSearch?.refresh();
      if (searchChanged || inventoryChanged) void CardViewer.refreshNeighbors();
    }
    const recommendation = $("draft-recommendation");
    if (recommendation) recommendation.innerHTML = draftRecommendation();
    const acquisition = $("draft-acquisition-count");
    if (acquisition) acquisition.textContent = acquisitionCount(draft);
    acquisitionPlanner?.update(acquisitionInputs(draft));
  } else viewSearch?.updateItems();
  for (const tab of document.querySelectorAll('[data-action="draft-section"]')) {
    tab.setAttribute("aria-pressed", String(tab.dataset.value === state.section));
    tab.querySelector("[data-draft-section-count]").textContent = n(draft.record[tab.dataset.value].length);
    tab.classList.toggle("builder-section-added", draft.feedback?.section === tab.dataset.value);
  }
  if (active && !active.isConnected && active.dataset.action === "draft-undo") {
    const target = document.querySelector('#draft-items [data-action="card"], [data-search="query"]') || $("record-name");
    target?.focus({ preventScroll: true });
  }
  const viewerAdd = document.querySelector('#card-viewer[open] [data-action="draft-add-from-card"]');
  if (viewerAdd) {
    const control = draftAddControl(Number(viewerAdd.dataset.id));
    viewerAdd.textContent = t(control.label);
    if (control.disabled && viewerAdd === document.activeElement) {
      document.querySelector('#card-viewer [data-viewer-action="close"]')?.focus({ preventScroll: true });
    }
    viewerAdd.disabled = control.disabled;
  }
  persistDraft();
  DeckAI.draftChanged();
}
function redrawDraftList(root, markup, fallback) {
  const active = root.contains(document.activeElement) ? document.activeElement : null;
  const selector = '[data-action="card"]';
  const id = active?.dataset.id || active?.dataset.draftSelect;
  const before = [...root.querySelectorAll(selector)].findIndex(node => node.dataset.id === id);
  root.innerHTML = markup;
  if (!active || active.isConnected) return;
  const controls = [...root.querySelectorAll("[data-action][data-id], [data-draft-select]")];
  const match = controls.find(node => !node.disabled && (active.dataset.draftSelect
    ? node.dataset.draftSelect === id : node.dataset.action === active.dataset.action && node.dataset.id === id));
  const cards = [...root.querySelectorAll(selector)];
  (match || cards[Math.max(0, Math.min(before, cards.length - 1))] || fallback())?.focus({ preventScroll: true });
}
function switchPage(route, focus = false, previousHash = "#home") {
  DeckAI.close(false);
  if (state.slotDialog && state.slotDialog.hash !== location.hash && $("detail").open) $("detail").close();
  const [fragment, search = ""] = route.split("?", 2);
  const [section, item, subitem] = fragment.split("/");
  clearTimeout(homePacksTimer);
  if (state.route === "gallery") {
    clearTimeout(gallerySearchTimer);
    gallerySearchController?.abort();
  }
  if (state.route === "packs") packStudio.leave();
  if (state.route === "history") {
    historyController?.abort();
    state.activity.loading = false;
  }
  CardViewer.close();
  state.route = routes.includes(section) ? section : "home";
  state.historyTab = section === "history" && (item === "logs" || item === "matches") ? item : "game";
  state.statsTab = section === "stats" && item === "decks" ? "decks" : "general";
  state.statsDeck = state.statsTab === "decks" && /^(?:[1-9]\d*|(?:game|story)-\d+)$/.test(subitem ?? "") ? subitem : "";
  const version = new URLSearchParams(search).get("version");
  state.statsVersion = state.statsDeck && /^[a-f0-9]{64}$/.test(version ?? "") ? version : "";
  programReport("page_opened");
  state.packFocus = section === "packs" && /^[1-9]\d*$/.test(item || "") ? Number(item) : null;
  const packDeck = section === "packs" && new URLSearchParams(search).get("deck");
  state.packDeck = isDeckKey(packDeck) ? packDeck : "";
  const previousDeck = state.deckFocus;
  state.deckFocus = section === "decks" && isDeckKey(item) ? item : "";
  if (state.route !== "toth") {
    const draftGameKey = state.draft?.game ? "game-" + state.draft.game.slot : "";
    const draftKey = draftGameKey || String(state.draft?.type === "decks" ? state.draft.record.id ?? "" : "");
    if (draftGameKey && state.deckFocus !== draftGameKey) state.draft = null;
    if (state.deckFocus && previousDeck !== state.deckFocus && state.deckFocus !== draftKey) state.draft = null;
  }
  if (section === "decks" && focus) state.deckTab = "plans";
  state.campaignFocus = section === "campaign" && /^[0-5]$/.test(item || "") ? Number(item) : null;
  state.campaignDuel = state.campaignFocus !== null && /^[1-9]\d*$/.test(subitem || "") ? Number(subitem) : null;
  const galleryFocus = section === "gallery" && /^\d+$/.test(item || "") ? Number(item) : null;
  if (state.galleryFocus !== galleryFocus) state.galleryCharacter = null;
  state.galleryFocus = galleryFocus;
  const galleryDeck = galleryFocus === null ? null : new URLSearchParams(search).get("deck");
  state.galleryDeck = /^\d{1,5}$/.test(galleryDeck ?? "") ? Number(galleryDeck) : null;
  pendingGalleryDeck = state.galleryDeck !== null;
  if (section === "gallery") {
    const series = new URLSearchParams(search).get("series");
    const gallerySeries = /^[0-5]$/.test(series || "") ? Number(series) : null;
    if (state.gallerySeries !== gallerySeries) state.galleryPage = 1;
    state.gallerySeries = gallerySeries;
  }
  state.error = "";
  state.loading = ["collection", "packs", "achievements", "devices", "decks", "campaign", "gallery"].includes(state.route);
  window.MobileShell?.close();
  updateChrome();
  if (focus) {
    window.scrollTo(0, 0);
    $("view").focus({ preventScroll: true });
  }
  pendingCampaignDuel = state.campaignDuel;
  render({ preserve: false });
  DeckAI.enterPage(previousHash);
  if (state.route === "settings") {
    requestDesktopWindow("get");
    if (item === "toth") {
      const tothSettings = $("deck-ai-settings");
      tothSettings?.focus({ preventScroll: true });
      tothSettings?.scrollIntoView({ block: "start" });
    }
  }
  void hydrate();
  reloadDiscoveredCatalog();
}

function navigateDeckArchive() {
  if (state.draft) persistDraft();
  state.draft = null;
  state.deckTab = "plans";
  if (location.hash !== "#decks") { location.hash = "decks"; return; }
  DeckAI.close(false);
  state.deckFocus = "";
  render({ preserve: false });
  $("view").focus({ preventScroll: true });
  void hydrate();
}

let historyController;
async function loadActivity({ more = false, quiet = false } = {}) {
  if (state.route !== "history" || state.historyTab !== "game") return;
  const activity = state.activity;
  if (more && (activity.loading || activity.next_before == null)) return;
  if (quiet && activity.loading) return;
  historyController?.abort();
  const controller = historyController = new AbortController();
  const redraw = () => {
    if (state.route !== "history" || state.historyTab !== "game") return;
    render();
  };
  activity.loading = !quiet;
  activity.error = "";
  if (!quiet) redraw();
  try {
    const latest = await api("/api/activity?" + query({
      limit: 40, category: activity.category, evidence: activity.evidence, before: more ? activity.next_before : null,
    }), { signal: controller.signal });
    if (controller !== historyController || state.route !== "history") return;
    if (more) activity.items.push(...latest.items);
    else if (quiet && activity.items.length && latest.items.length && latest.items.at(-1).id <= activity.items[0].id) {
      const byId = new Map(activity.items.map(item => [item.id, item]));
      latest.items.forEach(item => byId.set(item.id, item));
      activity.items = [...byId.values()].sort((a, b) => b.id - a.id);
    } else {
      activity.items = latest.items;
      activity.next_before = latest.next_before;
    }
    if (more) activity.next_before = latest.next_before;
  } catch (error) {
    if (controller === historyController && error.name !== "AbortError" && !quiet) activity.error = error.message;
  } finally {
    if (controller === historyController) {
      activity.loading = false;
      redraw();
    }
  }
}

let deviceRevision = 0;
let deviceRequest = 0;
function updateDevices(devices) {
  const changed = JSON.stringify(state.devices) !== JSON.stringify(devices);
  state.devices = devices;
  if (state.route !== "devices") return;
  const recovering = Boolean(state.error);
  state.error = "";
  if (changed || recovering || state.loading) render();
}
async function pollDevices() {
  const version = deviceRevision;
  const read = ++deviceRequest;
  const current = () => read === deviceRequest && version === deviceRevision && state.route === "devices";
  try {
    const devices = await api("/api/devices");
    if (current()) updateDevices(devices);
  } catch (error) {
    if (!current() || state.error === error.message) return;
    state.error = error.message;
    render();
  }
}

function packTargets(deck) {
  if (deck) return [...deckRequirements(deck)].map(([id, amount]) => id + ":" + amount);
  const counts = state.save?.data?.collection?.owned || {};
  const targets = new Map((specialList("wishlist")?.cards || []).map(id => [Number(id), 0]));
  for (const [, entry] of deckOptions()) {
    for (const [id, amount] of deckRequirements(entry)) {
      if ((counts[id] || 0) < amount) targets.set(id, Math.max(amount, targets.get(id) || 0));
    }
  }
  return [...targets].slice(0, 160).map(([id, amount]) => amount ? id + ":" + amount : String(id));
}

let hydration = 0;
let campaignDetailsRequest;
let homePacksRequest;
let homePacksCache;
let homePacksTimer;
function getCampaignDetails() {
  if (state.campaignDetails) return Promise.resolve(state.campaignDetails);
  return campaignDetailsRequest ||= api("/api/campaign/details").then(details => {
    state.campaignDetails = details;
    return details;
  }).finally(() => { campaignDetailsRequest = null; });
}
function homePacksKey() {
  return JSON.stringify([state.profile, state.snapshot,
    state.save?.data_source === "session" ? state.save.revision : null]);
}
function scheduleHomePacks(delay) {
  clearTimeout(homePacksTimer);
  if (state.route === "home" && !document.hidden) {
    homePacksTimer = setTimeout(refreshHomePacks, Math.max(100, delay));
  }
}
function refreshHomePacks() {
  if (state.route !== "home" || document.hidden) return;
  const key = homePacksKey();
  const now = Date.now();
  if (homePacksCache?.key === key && homePacksCache.expires > now) {
    scheduleHomePacks(homePacksCache.expires - now);
    return;
  }
  if (homePacksRequest?.key === key) return homePacksRequest.promise;
  const promise = api("/api/pack-studio/showcase", { cache: "no-store" }).catch(() => null).then(data => {
    if (homePacksRequest?.promise !== promise || homePacksKey() !== key) return;
    const delay = data?.refresh_in_ms ?? 30000;
    homePacksCache = { key, expires: Date.now() + delay };
    if (data || !state.homePacks) {
      state.homePacks = data ?? { status: "unavailable", items: [] };
      const showcase = $("home-booster-showcase");
      if (showcase) {
        const focused = showcase.contains(document.activeElement) ? document.activeElement.hash : "";
        showcase.innerHTML = DuelistDashboard.boosterShowcaseContent(state.homePacks);
        if (focused) {
          const replacement = [...showcase.querySelectorAll("a")].find(link => link.hash === focused);
          (replacement || showcase.parentElement.querySelector('a[href="#packs"]'))?.focus({ preventScroll: true });
        }
      }
    }
    scheduleHomePacks(delay);
  }).finally(() => {
    if (homePacksRequest?.promise === promise) homePacksRequest = null;
  });
  homePacksRequest = { key, promise };
  return promise;
}
async function hydrate() {
  const revision = ++hydration;
  const route = state.route;
  const galleryQuery = route === "gallery" && state.galleryFocus === null ? gallerySearchQuery() : null;
  const current = () => revision === hydration && state.route === route
    && (galleryQuery === null || galleryQuery === gallerySearchQuery());
  try {
    if (route === "collection") {
      const result = await api("/api/archetypes");
      if (current()) {
        state.archetypes = result;
        $("archetype-progress").innerHTML = archetypeProgress();
      }
    }
    if (route === "packs") {
      await getRecords();
      if (current()) {
        const deck = findDeck(state.packDeck);
        await packStudio.load(state.packFocus, {
          targets: packTargets(deck), targetName: deck ? deck.name || t("unnamed") : "", deckId: state.packDeck,
          mountSearch: (element, scope) => CardSearch.mount(element, { scope }),
        });
      }
    }
    if (route === "home") {
      await Promise.all([getRecords().then(() => {
        if (current()) return fetchCards(featuredCardIds(featuredDeck()));
      }), getDeckAvatars(), getCampaignDetails().catch(() => null), refreshHomePacks()]);
    }
    if (route === "decks") await Promise.all([getRecords(), getDeckAvatars()]);
    if (route === "decks" && !state.draft) {
      const selected = findDeck(state.deckFocus);
      const ids = selected ? sections.flatMap(part => selected[part] || [])
        : deckOptions().map(([, deck]) => deckCaseCard(deck)).filter(Number.isInteger);
      await fetchCards(ids);
    }
    if (route === "campaign") {
      await Promise.all([getCampaignDetails(), CampaignArt.load(true)]);
    }
    if (route === "gallery") {
      if (galleryQuery !== null) {
        clearTimeout(gallerySearchTimer);
        gallerySearchController?.abort();
        const controller = gallerySearchController = new AbortController();
        const path = "/api/gallery" + (galleryQuery ? "?" + galleryQuery : "");
        const data = await api(path, { signal: controller.signal, cache: "no-store" });
        if (current() && !controller.signal.aborted) {
          state.galleryList = data;
          state.galleryLoadedQuery = galleryQuery;
          state.error = "";
        }
      } else {
        const character = await api("/api/gallery/" + state.galleryFocus).catch(error => {
          if (error.status === 404) return null;
          throw error;
        });
        if (current()) state.galleryCharacter = character;
      }
    }
    if (route === "stats" && state.statsTab === "general") {
      const data = await api("/api/timeline");
      if (current()) state.timeline = data.items;
    }
    if (route === "history") await loadActivity();
    if (route === "achievements") await getAchievements();
    if (route === "devices") await pollDevices();
  } catch (error) {
    if (current() && error.name !== "AbortError") state.error = error.message;
  } finally {
    if (current()) {
      state.loading = false;
      $("view").setAttribute("aria-busy", "false");
      if ((state.error && route !== "devices") || !["collection", "packs", "history", "devices", "toth"].includes(route)
          && !(route === "decks" && state.draft) && !(route === "stats" && state.statsTab === "decks")) render();
    }
  }
}
let recordsRequest = 0;
async function getRecords() {
  const revision = ++recordsRequest;
  const profile = state.profile;
  const records = await api("/api/records");
  if (revision === recordsRequest && profile === state.profile) state.records = records;
}
let deckAvatarsRequest = 0;
function pickerAvatarId(picker) {
  const value = picker.querySelector('input[type="radio"]:checked')?.value;
  return value ? Number(value) : null;
}
async function getDeckAvatars() {
  const revision = ++deckAvatarsRequest;
  const profile = state.profile;
  const gallery = await api("/api/gallery").catch(() => null);
  if (!gallery || revision !== deckAvatarsRequest || profile !== state.profile) return;
  const avatars = gallery.items.filter(item => item.unlocked);
  if (JSON.stringify(avatars) === JSON.stringify(state.deckAvatars)) return;
  state.deckAvatars = avatars;
  for (const picker of document.querySelectorAll("[data-deck-avatar-picker]")) {
    const name = picker.dataset.deckAvatarPicker;
    const id = name === "deck" ? state.draft?.record.avatar_id : pickerAvatarId(picker);
    picker.querySelector(".deck-avatar-current").innerHTML = deckAvatarSelection(id);
    picker.querySelector("fieldset").innerHTML = deckAvatarChoices(name, id);
  }
}
async function fetchCards(input) {
  const ids = [...new Set(input.map(Number))].filter(id => id && state.cards.get(id)?.image == null);
  if (!ids.length) return;
  const batches = [];
  for (let i = 0; i < ids.length; i += 100) batches.push(ids.slice(i, i + 100));
  await Promise.all(batches.map(async batch => {
    const data = await api("/api/cards?" + query({ ids: batch.join(","), language: prefs.lang })).catch(() => null);
    (data?.items || []).forEach(cacheCard);
  }));
}

CardViewer.configure({
  t, name: cardName, present: cardViewerPresentation,
  load: async (id, signal) => {
    const [card] = await Promise.all([
      api("/api/cards/" + id + "?" + query({ language: prefs.lang }), { signal }),
      getRecords().catch(() => {}),
    ]);
    return cacheCard(card);
  },
  fallbackFocus: () => $("draft-source-related") || $("draft-mobile-search") || $("view"),
});
function openCard(id, trigger) {
  CardViewer.open({ id, trigger, source: CardSearch.navigation(trigger) });
}
function closeDialog() {
  if ($("card-viewer").open) CardViewer.close();
  else if ($("detail").open) $("detail").close();
}
function showToast(message, error = false) {
  const node = document.createElement("div");
  node.className = "toast" + (error ? " error" : "");
  node.textContent = message;
  $("toasts").append(node);
  setTimeout(() => node.remove(), 4700);
}
let audio;
async function unlockAudio() {
  const Audio = window.AudioContext || window.webkitAudioContext;
  if (!Audio) return;
  if (!audio) audio = new Audio();
  if (audio.state === "suspended") await audio.resume().catch(() => {});
}
function chime(achievement = false) {
  if (!audio || audio.state !== "running") return;
  const start = audio.currentTime + .015;
  const notes = achievement ? [523.25, 659.25, 783.99, 1046.5] : [659.25, 880];
  notes.forEach((note, index) => {
    const pulse = audio.createOscillator();
    const gain = audio.createGain();
    const time = start + index * .10;
    pulse.type = index === notes.length - 1 ? "sine" : "triangle";
    pulse.frequency.value = note;
    gain.gain.setValueAtTime(.001, time);
    gain.gain.exponentialRampToValueAtTime(.055, time + .02);
    gain.gain.exponentialRampToValueAtTime(.001, time + .28);
    pulse.connect(gain);
    gain.connect(audio.destination);
    pulse.start(time);
    pulse.stop(time + .29);
  });
}
async function getAchievements() {
  const language = prefs.lang;
  const result = await api("/api/achievements?" + query({ language }));
  if (language !== prefs.lang) return;
  state.achievements = result;
  if (result.status !== "available") return;
  const current = new Set(result.items.filter(item => item.unlocked).map(item => item.id));
  if (state.achievementSet && !prefs.muted) {
    const newItems = result.items.filter(item => item.unlocked && !state.achievementSet.has(item.id));
    newItems.forEach(item => showToast(t("achievementToast") + " · " + item.name));
    if (newItems.length && prefs.sound) chime(true);
  }
  state.achievementSet = current;
}

function savedDraft() {
  const value = state.profile ? stored("draft." + state.profile, null) : null;
  return value && ["decks", "lists"].includes(value.type) && value.record ? value : null;
}
function savedGameDraft(slot) {
  return state.profile ? stored("draft-game." + state.profile + "." + slot, null) : null;
}
function storeDraft(profile, draft, section, game = draft?.game) {
  if (!profile) return;
  const location = game ? "draft-game." + profile + "." + game.slot : "draft." + profile;
  remember(location, draft ? {
    type: draft.type, record: draft.record, seed: draft.seed, section, key: draft.key, excluded: draft.excluded,
    chooseSeed: draft.chooseSeed, source: draft.source, showIncluded: draft.showIncluded, budget: draft.budget,
    game, gameStatus: draft.gameStatus, mobileTab: draft.mobileTab, multi: draft.multi, undo: draft.undo,
    search: { ...draft.search, result: null },
  } : null);
}
function persistDraft() {
  storeDraft(state.draft?.game?.profile || state.profile, state.draft, state.section);
}
function startDraft(kind, entry, seed = null, resume = null, excluded = null) {
  if (state.draft?.saving) return;
  const base = kind === "decks" ? { id: null, name: "", owner_name: "", avatar_id: null, main: [], extra: [], side: [], game_slot: null }
    : { id: null, name: "", cards: [] };
  const draft = {
    type: kind, record: { ...base, ...(entry ? structuredClone(entry) : {}) }, seed,
    search: { ...CardSearch.stateFor(), ...resume?.search },
    key: resume?.key || Date.now().toString(36) + "-" + Math.random().toString(36).slice(2),
    excluded: resume?.excluded || excluded, saving: false, selected: new Set(), undo: resume?.undo || null,
    chooseSeed: resume?.chooseSeed ?? (kind === "decks" && !entry && !seed),
    source: resume?.source || (seed ? "related" : "search"), showIncluded: resume?.showIncluded || false,
    game: resume?.game, gameStatus: resume?.gameStatus,
    mobileTab: resume?.mobileTab || (resume?.game ? "deck" : "search"), multi: resume?.multi || false,
    budget: resume?.budget ?? "", related: null, relatedError: false, recommendation: null,
  };
  state.draft = draft;
  state.section = sections.includes(resume?.section) ? resume.section : "main";
  state.suggestions = null;
  if (kind === "decks" && seed && !entry) changeDraft(seed, true, "main", false);
  draft.compositionSignature = JSON.stringify(draftContents(draft));
  persistDraft();
  render();
  const ids = kind === "decks" ? sections.flatMap(key => draft.record[key]) : draft.record.cards;
  void fetchCards(seed ? [...ids, seed] : ids).then(() => {
    if (state.draft !== draft) return;
    updateDraft();
    const anchor = document.querySelector(".builder-anchor-card");
    if (anchor) anchor.innerHTML = cardPreview(state.cards.get(seed)) + '<strong>' + esc(t("seed") + " · " + cardName(seed)) + '</strong>';
  });
  if (seed) void loadDraftRelated(draft);
  if (draft.game?.confirmation) void saveGameDraft(draft);
}
async function loadDraftRelated(draft) {
  const seed = draft.seed;
  try {
    const result = await api("/api/decks/related/" + seed);
    await fetchCards(result.items.map(item => item.id));
    if (state.draft !== draft || draft.seed !== seed) return;
    draft.related = result;
    draft.relatedError = false;
  } catch {
    if (state.draft !== draft || draft.seed !== seed) return;
    draft.relatedError = true;
  }
  if ($("draft-related")) redrawDraftList($("draft-related"), relatedResults(), () => $("draft-source-related"));
  else viewSearch?.updateItems();
}
function selectDraftAnchor(id) {
  const draft = state.draft;
  if (draft?.type !== "decks" || !Number.isInteger(id)) return;
  if (!deckRequirements(draft.record).has(id) && !changeDraft(id, true, "main", false)) {
    showToast(t("limitReached"), true);
    return;
  }
  closeDialog();
  draft.seed = id;
  draft.source = "related";
  draft.chooseSeed = false;
  draft.related = null;
  draft.relatedError = false;
  draft.recommendation = null;
  state.suggestions = null;
  persistDraft();
  render();
  void loadDraftRelated(draft);
}
async function recommendDraft(form) {
  const draft = state.draft;
  if (draft?.type !== "decks") return;
  const deficits = draftDeficits(draft);
  if (!deficits?.length) return;
  draft.budget = form.elements.budget.value;
  acquisitionPlanner?.update(acquisitionInputs(draft));
  const signature = draft.compositionSignature;
  const snapshot = state.snapshot;
  const result = await api("/api/pack-studio/recommendation?" + query({
    deficits: deficits.map(([id, amount]) => id + ":" + amount).join(","), budget: draft.budget,
  }));
  if (draft !== state.draft || signature !== draft.compositionSignature || snapshot !== state.snapshot) return;
  draft.recommendation = result;
  persistDraft();
  if ($("draft-recommendation")) redrawDraftList($("draft-recommendation"), draftRecommendation(), () => form.elements.budget);
}
function draftContents(draft) {
  return Object.fromEntries((draft.type === "lists" ? ["cards"] : sections).map(key => [key, [...draft.record[key]]]));
}
function deckSectionForCard(id, section) {
  const extra = state.cards.get(id)?.extra;
  return section === "side" || extra == null ? section : extra ? "extra" : "main";
}
function draftAtLimit(entry, id, section, copies = deckRequirements(entry).get(id) || 0) {
  return entry[section].length >= limits[section] || copies >= 3;
}
function changeDraft(id, adding, section, redraw = true) {
  if (!state.draft || state.draft.saving || !Number.isInteger(id)) return false;
  const draft = state.draft;
  const entry = draft.record;
  const isList = draft.type === "lists";
  section ||= currentSection();
  const target = isList ? "cards" : adding ? deckSectionForCard(id, section) : section;
  const cards = entry[target];
  if (!cards) return false;
  if (adding) {
    if (isList && cards.includes(id)) return false;
    if (!isList && draftAtLimit(entry, id, target)) {
      if (redraw) showDraftFeedback(t(draftLimitReason(entry, id, target)), true);
      return false;
    }
    if (redraw) draft.undo = draftContents(draft);
    cards.push(id);
    draft.selected.delete(id);
  } else {
    const position = cards.indexOf(id);
    if (position < 0) return false;
    if (redraw) draft.undo = draftContents(draft);
    cards.splice(position, 1);
  }
  if (redraw) {
    if (adding && !isList) showDraftFeedback(draftAddedMessage(id, target), false, target);
    else showDraftFeedback();
    updateDraft();
  }
  return true;
}

function draftAddedMessage(id, section) {
  return prefs.lang === "en" ? cardName(id) + " added to " + t(section)
    : cardName(id) + (section === "side" ? " entrou na " : " entrou no ") + t(section);
}
function draftLimitReason(entry, id, section) {
  return (deckRequirements(entry).get(id) || 0) >= 3 ? "draftCopiesFull" : entry[section].length >= limits[section] ? "draftSectionFull" : "";
}
function showDraftFeedback(message, error = false, section) {
  const draft = state.draft;
  if (!draft) return;
  draft.feedback = message ? { message, error, section } : null;
  for (const node of [$("draft-feedback"), document.querySelector('#card-viewer[open] [data-viewer-part="feedback"]')]) {
    if (!node) continue;
    node.hidden = !message;
    node.classList.toggle("error", error);
    node.innerHTML = message ? '<span>' + esc(message) + '</span>'
      + (section && draft.undo ? button("undoEditing", "draft-undo", "", "small") : "") : "";
  }
}

const draftSectionDropSelector = '[data-draft-drop]:not([data-draft-drop="collection"]), [data-action="draft-section"]';
const draftCollectionDropSelector = '[data-draft-drop="collection"]';
let draftDrag = null;
let ignoredDraftClick = null;

function dropSection(target) {
  const section = target?.dataset.draftDrop || target?.dataset.value;
  return section === "current" ? state.section : section;
}

function draftDropError(drag, section) {
  if (deckSectionForCard(drag.id, section) !== section) return t("draftDropFits") + " " + t(deckSectionForCard(drag.id, "main")) + " / " + t("side");
  const limit = draftLimitReason(drag.draft.record, drag.id, section);
  return limit ? t(limit) : draftStock(drag.id, drag.draft).remaining === 0 ? t("draftStockEmpty") : "";
}

function draftDropTarget(drag, event) {
  const target = document.elementFromPoint(event.clientX, event.clientY)?.closest(drag.dropSelector);
  return target && drag.editor.contains(target) ? target : null;
}

function cancelDraftDrag() {
  const drag = draftDrag;
  if (!drag) return;
  draftDrag = null;
  if (!drag.targets) return;
  for (const target of drag.targets) target.classList.remove("builder-drop-ready", "builder-drop-hover", "builder-drop-blocked");
  drag.source.closest(".builder-card")?.classList.remove("builder-card-dragging");
  drag.dock.hidden = true;
  drag.preview.hidden = true;
  drag.hint.hidden = true;
  if (drag.source.hasPointerCapture(drag.pointer)) drag.source.releasePointerCapture(drag.pointer);
}

document.addEventListener("pointerdown", event => {
  if (!event.isPrimary || event.button !== 0) return;
  ignoredDraftClick = null;
  const source = event.target.closest("[data-draft-drag]");
  const draft = state.draft;
  if (!source || !draft || draft.saving) return;
  if (event.pointerType !== "mouse" && !source.classList.contains("builder-drag-handle")) return;
  const id = Number(source.dataset.draftDrag);
  const sourceSection = source.dataset.draftReturn;
  if (!sourceSection) {
    if (draft.type !== "decks") return;
    const stock = draftStock(id, draft);
    if (stock.remaining === 0 || stock.used >= 3) return;
  }
  draftDrag = { source, editor: source.closest(".deck-editor"), draft, id, sourceSection,
    dropSelector: sourceSection ? draftCollectionDropSelector : draftSectionDropSelector,
    pointer: event.pointerId, x: event.clientX, y: event.clientY };
});

document.addEventListener("pointermove", event => {
  const drag = draftDrag;
  if (!drag || event.pointerId !== drag.pointer) return;
  if (state.draft !== drag.draft || drag.draft.saving || !drag.source.isConnected) { cancelDraftDrag(); return; }
  if (!drag.targets) {
    if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 8) return;
    drag.source.setPointerCapture(drag.pointer);
    ignoredDraftClick = drag.source;
    drag.source.closest(".builder-card").classList.add("builder-card-dragging");
    drag.dock = drag.editor.querySelector('[data-draft-dock="' + (drag.sourceSection ? "remove" : "add") + '"]');
    drag.preview = drag.editor.querySelector(".builder-drag-preview");
    drag.hint = drag.editor.querySelector(".builder-drag-hint");
    drag.targets = drag.editor.querySelectorAll(drag.dropSelector);
    drag.preview.innerHTML = cardPreview(state.cards.get(drag.id));
    drag.preview.hidden = false;
    drag.dock.hidden = false;
  }
  event.preventDefault();
  drag.preview.style.left = event.clientX + "px";
  drag.preview.style.top = event.clientY + "px";
  const hovered = draftDropTarget(drag, event);
  const error = hovered && !drag.sourceSection && draftDropError(drag, dropSection(hovered));
  drag.hint.hidden = !error;
  if (error) {
    drag.hint.textContent = error;
    drag.hint.style.left = Math.max(102, Math.min(window.innerWidth - 102, event.clientX)) + "px";
    drag.hint.style.top = Math.max(42, event.clientY - 130) + "px";
  }
  for (const target of drag.targets) {
    const valid = Boolean(drag.sourceSection) || !draftDropError(drag, dropSection(target));
    target.classList.toggle("builder-drop-ready", valid);
    target.classList.toggle("builder-drop-hover", hovered === target && valid);
    target.classList.toggle("builder-drop-blocked", hovered === target && !valid);
  }
}, { passive: false });

document.addEventListener("pointerup", event => {
  const drag = draftDrag;
  if (!drag || event.pointerId !== drag.pointer) return;
  const target = drag.targets && drag.source.isConnected && draftDropTarget(drag, event);
  cancelDraftDrag();
  if (!target || state.draft !== drag.draft) return;
  if (drag.sourceSection) {
    changeDraft(drag.id, false, drag.sourceSection);
    return;
  }
  const section = dropSection(target);
  const error = draftDropError(drag, section);
  if (error) { showDraftFeedback(error, true); return; }
  changeDraft(drag.id, true, section);
});

for (const type of ["pointercancel", "lostpointercapture"]) document.addEventListener(type, event => {
  if (event.pointerId === draftDrag?.pointer) cancelDraftDrag();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") cancelDraftDrag();
});
window.addEventListener("blur", cancelDraftDrag);
document.addEventListener("dragstart", event => {
  if (event.target.closest("[data-draft-drag]")) event.preventDefault();
});

async function draftFromList(id) {
  const entry = record("lists", id);
  const profile = state.profile;
  const previousDraft = state.draft;
  if (!entry || previousDraft?.saving) return;
  const ids = [...new Set(entry.cards)];
  await fetchCards(ids);
  if (profile !== state.profile || state.route !== "decks" || state.draft !== previousDraft) return;
  const distinct = { name: listName(entry), main: [], extra: [], side: [] };
  const excluded = { main: 0, extra: 0 };
  for (const card of ids) {
    const part = state.cards.get(card)?.extra ? "extra" : "main";
    if (distinct[part].length < limits[part]) distinct[part].push(card);
    else excluded[part]++;
  }
  startDraft("decks", distinct, null, null, excluded);
}

function draftBody({ type, record: value }) {
  return type === "lists" ? { name: value.name, cards: value.cards }
    : { name: value.name, main: value.main, extra: value.extra, side: value.side, game_slot: value.game_slot,
      owner_name: value.owner_name, avatar_id: value.avatar_id };
}

async function openGameDraft(slot) {
  const draft = savedGameDraft(slot);
  if (draft) {
    startDraft(draft.type, draft.record, draft.seed, draft);
    return;
  }
  const key = state.deckFocus;
  const origin = await api("/api/save/slots/" + slot);
  if (state.route !== "decks" || state.deckFocus !== key) return;
  if (state.profile && origin.profile !== state.profile) throw new Error(t("gameDraftProfile"));
  startDraft("decks", origin.deck, null, { game: { slot, profile: origin.profile, version: origin.version, original: origin.deck } });
}

function gameDraftStatus(draft) {
  if (draft.saving && draft.game?.confirmation) return esc(t("checkingGameSave"));
  if (draft.waiting) return esc(t("waitingGameSave"));
  if (draft.saving) return esc(t("savingDraft"));
  if (!draft.gameStatus) return "";
  const { message, conflict } = draft.gameStatus;
  return '<div class="issues error">' + esc(message) + (conflict
    ? ' ' + button("gameSlotReview", "draft-review-game", "", "small") : "") + '</div>';
}

function setDraftSaving(draft, saving) {
  draft.saving = saving;
  if (state.draft !== draft || !$("draft-save-status")) return;
  $("draft-save-status").innerHTML = gameDraftStatus(draft);
  for (const control of document.querySelectorAll('[data-action="draft-save"], [data-action="draft-save-game"], [data-action="draft-cancel"], #record-name')) {
    control.disabled = saving && !(draft.waiting && !draft.applying && control.dataset.action === "draft-cancel");
  }
  if (draft.type === "decks") {
    $("record-owner").disabled = saving;
    $("deck-avatar-picker").querySelector("fieldset").disabled = saving;
  }
  if (draft.game) {
    $("draft-items").inert = saving;
    $("draft-binder").inert = saving;
    CardViewer.refreshCard();
  }
  DeckAI.draftChanged();
}

function gameConfirmationToken(error) {
  const token = error.code === "save_uncertain" && error.detail?.confirmation;
  return typeof token === "string" && token ? token : null;
}

const gameConfirmationQueries = new Map();

async function waitForGameConfirmation(slot, profile, token, active) {
  const endpoint = `/api/save/slots/${slot}/confirmation/${encodeURIComponent(token)}`;
  const key = JSON.stringify([profile, slot, token]);
  while (active()) {
    if (!gameConfirmationQueries.has(key)) {
      gameConfirmationQueries.set(key, api(endpoint, { cache: "no-store" }).finally(() => gameConfirmationQueries.delete(key)));
    }
    let result;
    try {
      result = await gameConfirmationQueries.get(key);
    } catch (error) {
      const unavailable = error.status === 409 && (!error.code || error.code === "save_unavailable");
      if (error.status && error.status < 500 && error.status !== 429 && !unavailable) throw error;
    }
    if (!active()) return null;
    if (result && (result.profile !== profile || result.slot !== slot)) throw new Error(t("gameDraftProfile"));
    if (["confirmed", "conflict", "unconfirmed"].includes(result?.state)) return result;
    await new Promise(resolve => setTimeout(resolve, GAME_SAVE_RETRY_MS));
  }
  return null;
}

function completeGameDraft(draft, saved) {
  const { game } = draft;
  const dirty = game.confirmationSubmission && game.confirmationSubmission !== JSON.stringify(draftBody(draft));
  if (dirty) {
    delete game.confirmation;
    delete game.confirmationSubmission;
    game.version = saved.version;
    game.original = saved.deck;
    persistDraft();
  } else {
    state.draft = null;
    storeDraft(game.profile, null, state.section, game);
  }
  const decks = state.save?.data?.decks;
  const index = decks?.findIndex(deck => deck.slot === game.slot);
  if (index >= 0) decks[index] = saved.deck;
  showToast(gameDeckFeedback(t(dirty ? "draftChangesPending" : "gameDeckSaved"), saved));
  if (state.route === "decks") render();
  void api("/api/state").then(acceptState).catch(() => {});
}

async function saveGameDraft(draft) {
  if (draft.saving) return;
  const { game } = draft;
  if (draft.gameStatus?.conflict && !game.confirmation) return reviewGameDraft();
  const { slot, profile, version } = game;
  const submitted = structuredClone(draftBody(draft));
  const body = { ...submitted, profile, version };
  const current = () => state.draft === draft && (!state.profile || state.profile === profile);
  draft.gameStatus = null;
  try {
    while (current() && !game.confirmation) {
      draft.waiting = false;
      draft.applying = true;
      setDraftSaving(draft, true);
      try {
        const saved = await api("/api/save/slots/" + slot, { method: "PUT", body });
        if (current()) completeGameDraft(draft, saved);
        return;
      } catch (error) {
        const token = gameConfirmationToken(error);
        if (token) {
          const confirmation = { confirmation: token, confirmationSubmission: JSON.stringify(submitted) };
          Object.assign(game, confirmation);
          const storageKey = "draft-game." + profile + "." + slot;
          if (current()) persistDraft();
          else {
            const resumed = state.draft;
            if (resumed?.key === draft.key && resumed.game?.slot === slot && resumed.game?.profile === profile && !resumed.game.confirmation) {
              Object.assign(resumed.game, confirmation);
              persistDraft();
              if (!resumed.saving) void saveGameDraft(resumed);
            } else {
              const storedDraft = stored(storageKey, null);
              if (storedDraft?.key === draft.key && !storedDraft.game?.confirmation) {
                remember(storageKey, { ...storedDraft, game: { ...storedDraft.game, ...confirmation } });
              }
            }
          }
          break;
        }
        if (!current()) return;
        if (game.confirmation) break;
        if (error.code !== "waiting_menu") {
          const messages = { slot_changed: "gameSlotChanged", profile_changed: "gameDraftProfile",
            deck_avatar_locked: "deckAvatarLocked", slot_pending: "gameSlotPending" };
          draft.gameStatus = { message: messages[error.code] ? t(messages[error.code]) : error.message,
            conflict: error.code === "slot_changed" ? error.detail : null };
          persistDraft();
          return;
        }
        draft.applying = false;
        draft.waiting = true;
        setDraftSaving(draft, true);
        await new Promise(resolve => setTimeout(resolve, GAME_SAVE_RETRY_MS));
      }
    }
    if (!current() || !game.confirmation) return;
    draft.waiting = false;
    draft.applying = false;
    setDraftSaving(draft, true);
    try {
      const saved = await waitForGameConfirmation(slot, profile, game.confirmation, current);
      if (!current() || !saved) return;
      if (saved.state === "confirmed") {
        completeGameDraft(draft, saved);
        return;
      }
      delete game.confirmation;
      delete game.confirmationSubmission;
      draft.gameStatus = saved.state === "conflict" ? { message: t("gameSlotChanged"), conflict: saved }
        : { message: t("gameSaveUnconfirmed") };
      persistDraft();
    } catch (error) {
      if (!current()) return;
      draft.gameStatus = error.status === 404 ? { message: t("gameConfirmationUnavailable"), conflict: { profile, slot } }
        : { message: error.message };
      persistDraft();
    }
  } finally {
    draft.applying = false;
    draft.waiting = false;
    setDraftSaving(draft, false);
  }
}

async function reviewGameDraft() {
  const draft = state.draft;
  if (!draft?.game) return;
  const latest = await api("/api/save/slots/" + draft.game.slot, { cache: "no-store" }).catch(error => {
    if (error.status !== 404 || !draft.gameStatus?.conflict) throw error;
    return { ...draft.gameStatus.conflict, deck: null };
  });
  if (state.draft !== draft) return;
  if (latest.profile !== draft.game.profile) throw new Error(t("gameDraftProfile"));
  const changed = deck => deck ? '<strong>' + esc(deck.name) + '</strong>' + sections.map(key => {
    const cards = deckEntries(deck[key] || []).map(card => esc(card.name) + " ×" + n(card.deckCopies));
    return '<div><strong>' + esc(t(key)) + '</strong><p>' + (cards.join(" · ") || "—") + '</p></div>';
  }).join("") : '<p>' + esc(t("emptySlot")) + '</p>';
  await fetchCards([draft.game.original, latest.deck].filter(Boolean).flatMap(deck => sections.flatMap(key => deck[key] || [])));
  if (state.draft !== draft) return;
  draft.gameReview = latest.deck ? latest : null;
  showDialog(dialogTop("gameSlotReview") + '<div class="split builder-game-review"><section><h2>' + esc(t("gameSlotOriginal"))
    + '</h2>' + changed(draft.game.original) + '</section><section><h2>' + esc(t("gameSlotCurrent")) + '</h2>' + changed(latest.deck)
    + '</section></div>' + (latest.deck ? button("gameSlotAccept", "draft-accept-game", "", "primary") : ""), t("gameSlotReview"));
}

async function saveDraft(writeToGame = false) {
  const draft = state.draft;
  if (!draft || draft.saving) return;
  const { type, record: value } = draft;
  if (!value.name.trim()) {
    if (draft.type === "decks") selectDraftTab("deck");
    $("record-name").setAttribute("required", "");
    $("record-name").reportValidity();
    return;
  }
  if (draft.game) return saveGameDraft(draft);
  const profile = state.profile;
  const routeAtSave = location.hash;
  const body = structuredClone(draftBody(draft));
  const url = "/api/records/" + type + (value.id ? "/" + value.id : "");
  setDraftSaving(draft, true);
  try {
    const saved = await api(url, { method: value.id ? "PUT" : "POST", body });
    if (type === "decks" && !value.id) await DeckAI.promoteDraft(draft, saved, profile);
    value.id = saved.id;
    const dirty = JSON.stringify(draftBody(draft)) !== JSON.stringify(body);
    const current = state.draft === draft;
    if (!profile || profile === state.profile) {
      ++recordsRequest;
      const records = state.records[type];
      const index = records.findIndex(entry => entry.id === saved.id);
      if (index < 0) records.push(saved);
      else records[index] = saved;
    }
    if (current) {
      if (!dirty) state.draft = null;
      persistDraft();
    } else if (profile) {
      const persisted = stored("draft." + profile, null);
      if (persisted?.key === draft.key) storeDraft(profile, dirty ? draft : null, persisted.section);
    }
    showToast(t(dirty ? "draftChangesPending" : "saved"));
    if (!current || dirty || state.route !== "decks" || location.hash !== routeAtSave) return;
    if (type === "decks" && location.hash !== deckHref(saved.id)) location.hash = deckHref(saved.id);
    else render();
    if (writeToGame && type === "decks") await openSlotDialog(saved.id);
  } finally {
    setDraftSaving(draft, false);
  }
}
async function removeRecord(type, id) {
  if (!window.confirm(t("confirmDelete"))) return;
  await api("/api/records/" + type + "/" + id, { method: "DELETE" });
  await getRecords();
  state.comparison = state.comparison.map(value => type === "decks" && value === id ? "" : value);
  if (type === "decks" && prefs.featured === id) { prefs.featured = ""; remember("featured", ""); }
  if (type === "decks" && prefs.lastDeck === id) { prefs.lastDeck = ""; remember("last-deck", ""); }
  showToast(t("deleted"));
  if (state.deckFocus === id) location.hash = "decks";
  else render();
}
async function mutateList(id, existing, fallback, toggle = false) {
  const cards = existing ? [...existing.cards] : [];
  if (cards.includes(id)) {
    if (!toggle) return;
    cards.splice(cards.indexOf(id), 1);
  } else {
    cards.push(id);
  }
  await api("/api/records/lists" + (existing?.id ? "/" + existing.id : ""), {
    method: existing?.id ? "PUT" : "POST", body: { name: existing?.name || fallback, cards },
  });
  await getRecords();
  CardViewer.refreshCard();
  showToast(t("saved"));
}
async function getSuggestions() {
  if (!state.draft) return;
  const draft = state.draft;
  if (draft?.type !== "decks") return;
  const response = await api("/api/suggestions", { method: "POST", body: { card_id: draft.seed || null, deck: draft.record } });
  if (state.draft !== draft) return;
  state.suggestions = response;
  if ($("suggestion-items")) $("suggestion-items").innerHTML = suggestionResults();
}
function applySuggestions() {
  const entry = state.draft?.record;
  if (!entry) return;
  state.draft.undo = draftContents(state.draft);
  let added = 0;
  for (const item of state.suggestions?.items || []) {
    const id = item.card.id;
    const section = item.section;
    if (!sections.includes(section)) continue;
    const existing = sections.flatMap(key => entry[key]).filter(cardId => cardId === id).length;
    const copies = Math.max(0, Math.min(item.copies, 3 - existing, owned(item.card) - existing, limits[section] - entry[section].length));
    entry[section].push(...Array(copies).fill(id));
    added += copies;
  }
  state.suggestions = null;
  updateDraft();
  if ($("suggestion-items")) $("suggestion-items").innerHTML = "";
  showToast(added ? "+" + n(added) + " " + t("cards") : t("limitReached"), !added);
}
async function refreshComparison() {
  const selected = state.comparison.join("/");
  const decks = state.comparison.map(findDeck).filter(Boolean);
  await fetchCards(decks.flatMap(deck => sections.flatMap(key => deck[key] || [])));
  if (!$("compare-data") || selected !== state.comparison.join("/")) return;
  unmountShowcaseCharts();
  $("compare-data").innerHTML = comparisonData();
  mountShowcaseCharts();
}
function gameDeckFeedback(message, { avatar_sync, name_truncated }, downloadOnly = false) {
  const avatar = avatar_sync === "companion" ? t("deckAvatarCompanion")
    : avatar_sync === "game" && !downloadOnly ? t("deckAvatarGame") : "";
  return [message, avatar, name_truncated ? t("gameDeckNameShortened") : ""].filter(Boolean).join(" ");
}

async function download(type, id, parameters = {}) {
  const search = query(parameters);
  const response = await request("/api/" + (type === "ydk" ? "ydk" : "save") + "/export/" + id + (search ? "?" + search : ""));
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const entry = record("decks", id);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = type === "ydk" ? (entry?.name || "baralho") + ".ydk" : "savegame.dat";
  anchor.click();
  if (type === "save") showToast(gameDeckFeedback(t("saveCopyReady"), {
    avatar_sync: response.headers.get("X-Deck-Avatar-Sync"),
    name_truncated: response.headers.get("X-Deck-Name-Truncated") === "1",
  }, true));
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
let slotDialogRequest = 0;

async function openSlotDialog(id, characterId = null) {
  const fromGallery = characterId !== null;
  const galleryDeck = () => state.route === "gallery" && state.galleryCharacter?.id === characterId
    && state.galleryCharacter.decks?.find(item => item.id === id && item.status === "available");
  const deck = fromGallery ? galleryDeck() : findDeck(id);
  if (!host || !deck) return;
  const requestId = ++slotDialogRequest;
  const hash = location.hash;
  const initialProfile = state.profile;
  const data = await api("/api/save/slots", { cache: "no-store" });
  if (requestId !== slotDialogRequest || hash !== location.hash || (fromGallery && !galleryDeck())) return;
  const profile = data.profile || state.profile;
  if ((initialProfile && initialProfile !== state.profile) || (state.profile && state.profile !== profile)) {
    throw new Error(t("slotProfileChanged"));
  }
  const source = fromGallery ? "character." + characterId + "." + id : id;
  const confirmationKey = profile ? "slot-confirmation." + profile + "." + source : "";
  const saved = confirmationKey ? stored(confirmationKey, null) : null;
  const confirmation = typeof saved?.token === "string" && data.items.some(item => item.slot === saved.slot) ? saved : null;
  const applyPath = "/api/save/apply/" + (fromGallery ? "character/" + characterId + "/" : "") + id;
  state.slotDialog = { ...data, id, fromGallery, applyPath, hash, profile, confirmationKey, confirmation };
  const firstEmpty = data.items.find(item => item.name === null)?.slot;
  const selected = confirmation?.slot ?? (deck.game_slot || firstEmpty || data.items[0]?.slot);
  const title = fromGallery ? "copyCharacterDeck" : "saveToGame";
  showDialog(dialogTop(title) + "<h2>" + esc(deck.name) + '</h2><p class="muted">'
    + esc(t("saveSlotIntro")) + '</p><form id="slot-apply-form">'
    + field("destination-slot", "chooseSlot", select("destination-slot", slotOptions(data.items), String(selected), "chooseSlot"))
    + '<p id="slot-save-status" class="status-text" role="status" hidden></p><div class="actions"><button type="submit" class="button primary">' + esc(t("applySlot")) + '</button>'
    + (fromGallery ? "" : button("exportSave", "slot-copy")) + '</div></form>', t(title));
  if (confirmation) void finishSlot(true).catch(error => showToast(error.message, true));
}
async function finishSlot(write) {
  const operation = state.slotDialog;
  if (!operation || (!write && operation.fromGallery)) return;
  const current = () => state.slotDialog === operation && $("detail").open && location.hash === operation.hash
    && (!state.profile || state.profile === operation.profile);
  if (!current()) return;
  const field = $("destination-slot");
  if (field.disabled || (!write && operation.confirmation)) return;
  const selected = operation.items.find(item => item.slot === (operation.confirmation?.slot ?? Number(field.value)));
  if (!selected) return;
  const replace = selected.name !== null;
  const question = replace ? t(write ? "slotReplace" : "slotReplaceCopy") + "\n" + selected.name : t("slotConfirm");
  if (!operation.confirmation && (replace || (write && !operation.fromGallery))
      && !window.confirm(question + "\n" + t("slot") + " " + selected.slot)) return;
  if (!write) {
    await download("save", operation.id, { slot: selected.slot, replace });
    return;
  }
  const submit = $("slot-apply-form").querySelector('[type="submit"]');
  const status = $("slot-save-status");
  const setConfirmation = confirmation => {
    operation.confirmation = confirmation;
    if (operation.confirmationKey) remember(operation.confirmationKey, confirmation);
  };
  const showStatus = (text, error = false) => {
    status.textContent = text;
    status.hidden = false;
    status.classList.toggle("error", error);
  };
  const notice = key => showStatus(t(key));
  async function reloadSlots() {
    const latest = await api("/api/save/slots", { cache: "no-store" }).catch(() => null);
    if (!current() || !latest || latest.profile !== operation.profile) return false;
    operation.items = latest.items;
    operation.version = latest.version;
    field.innerHTML = slotOptions(latest.items).map(([slot, label]) => '<option value="' + esc(slot) + '">' + esc(label) + '</option>').join("");
    field.value = String(selected.slot);
    return true;
  }
  field.disabled = true;
  submit.disabled = true;
  status.hidden = true;
  status.textContent = "";
  try {
    let result;
    while (current() && !operation.confirmation) {
      try {
        result = await api(operation.applyPath, {
          method: "POST", body: { slot: selected.slot, replace, version: operation.version,
            ...(operation.fromGallery ? { profile: operation.profile } : {}) },
        });
        break;
      } catch (error) {
        const token = gameConfirmationToken(error);
        if (token) {
          setConfirmation({ token, slot: selected.slot });
          break;
        }
        if (!current()) return;
        if (error.code !== "waiting_menu") throw error;
        notice("waitingGameSave");
        await new Promise(resolve => setTimeout(resolve, GAME_SAVE_RETRY_MS));
      }
    }
    if (current() && operation.confirmation) {
      notice("checkingGameSave");
      let failure;
      try {
        result = await waitForGameConfirmation(selected.slot, operation.profile, operation.confirmation.token, current);
      } catch (error) {
        if (error.status !== 404) throw error;
        failure = "gameConfirmationUnavailable";
      }
      if (!current()) return;
      if (result?.state === "conflict") failure = "gameSlotChanged";
      if (result?.state === "unconfirmed") failure = "gameSaveUnconfirmed";
      if (failure) {
        notice(failure);
        if (await reloadSlots()) setConfirmation(null);
        return;
      }
      if (result?.state === "confirmed") setConfirmation(null);
    }
    if (!current() || !result) return;
    closeDialog();
    showToast(gameDeckFeedback(t("slotSaved") + " " + n(result.slot) + (result.backup ? " · " + t("backupFile") + " " + result.backup : ""), result));
    location.hash = deckHref("game-" + result.slot);
  } catch (error) {
    if (!operation.fromGallery) throw error;
    if (current()) {
      if (error.status === 409 && !error.code) await reloadSlots();
      if (current()) showStatus(error.message, true);
    }
  } finally {
    field.disabled = false;
    submit.disabled = false;
  }
}
async function copyAddress() {
  const field = $("lan-url");
  if (!field) return;
  try {
    await navigator.clipboard.writeText(field.value);
  } catch {
    field.focus();
    field.select();
    if (!document.execCommand("copy")) return;
  }
  showToast(t("copied"));
}
const actions = {
  retry: () => {
    if (state.route !== "devices") state.error = "";
    return hydrate();
  },
  card: ({ id }, trigger) => openCard(Number(id), trigger),
  "deck-ai-open": (_, trigger) => DeckAI.open(trigger),
  "deck-ai-restore": () => DeckAI.restoreDraft(),
  "deck-ai-card": ({ id }) => {
    const viewer = $("card-viewer");
    if (!viewer.open) return;
    const route = location.hash;
    viewer.addEventListener("close", () => {
      if (location.hash === route) DeckAI.open(document.activeElement, Number(id));
    }, { once: true });
    CardViewer.close();
  },
  "close-dialog": closeDialog,
  "inspect-pack": ({ id }) => {
    if ($("detail").open || $("card-viewer").open) closeDialog();
    if (/^[1-9]\d*$/.test(id)) location.hash = deckPacksHref(state.packDeck, id);
  },
  "lan-toggle": async ({ enabled }) => {
    ++deviceRevision;
    try {
      const updated = await api("/api/devices/toggle", { method: "POST", body: { enabled: enabled === "true" } });
      ++deviceRevision;
      updateDevices(updated);
    } catch (error) {
      ++deviceRevision;
      throw error;
    }
  },
  "lan-copy": copyAddress,
  "test-sound": async () => { await unlockAudio(); chime(true); },
  "feature-deck": ({ id }) => {
    prefs.featured = id;
    prefs.featureMode = "featureCustom";
    remember("featured", id);
    remember("deck-mode", prefs.featureMode);
    render();
  },
  "mark-deck-used": ({ id }) => {
    prefs.lastDeck = id;
    remember("last-deck", id);
    render();
    showToast(t("markUsedDone"));
  },
  "deck-tab": ({ value }) => { state.deckTab = value; render(); if (value === "compare") return refreshComparison(); },
  "new-deck": () => startDraft("decks"),
  "new-list": () => startDraft("lists"),
  "list-to-deck": ({ id }) => draftFromList(id),
  "edit-deck": ({ id }) => startDraft("decks", record("decks", id)),
  "edit-game-deck": ({ id }) => openGameDraft(Number(id)),
  "edit-list": ({ id }) => startDraft("lists", record("lists", id) || { name: specialNames[id], cards: [] }),
  "copy-deck": ({ id }) => {
    const entry = findDeck(id);
    startDraft("decks", { name: entry.name, main: entry.main, extra: entry.extra, side: entry.side,
      owner_name: entry.owner_name, avatar_id: entry.avatar_id ?? null });
  },
  "delete-deck": ({ id }) => removeRecord("decks", id),
  "delete-list": ({ id }) => removeRecord("lists", id),
  "draft-cancel": () => {
    const draft = state.draft;
    if (draft?.saving && (!draft.waiting || draft.applying)) return;
    state.draft = null;
    storeDraft(draft?.game?.profile || state.profile, null, state.section, draft?.game);
    render();
  },
  "draft-resume": () => {
    const draft = savedDraft();
    if (draft) startDraft(draft.type, draft.record, draft.seed, draft);
  },
  "draft-save": () => saveDraft(),
  "draft-save-game": () => saveDraft(true),
  "draft-review-game": reviewGameDraft,
  "draft-accept-game": () => {
    const draft = state.draft;
    if (!draft?.gameReview) return;
    draft.game.version = draft.gameReview.version;
    draft.game.original = draft.gameReview.deck;
    delete draft.game.confirmation;
    delete draft.game.confirmationSubmission;
    draft.gameReview = null;
    draft.gameStatus = null;
    $("draft-save-status").innerHTML = "";
    closeDialog();
    persistDraft();
    document.querySelector('[data-action="draft-save"]')?.focus({ preventScroll: true });
  },
  "draft-suggest": getSuggestions,
  "draft-anchor": ({ id }) => selectDraftAnchor(Number(id)),
  "draft-choose-anchor": () => {
    if (!state.draft) return;
    state.draft.chooseSeed = true;
    persistDraft();
    render();
    $("builder-search")?.querySelector("[data-search=query]")?.focus({ preventScroll: true });
  },
  "draft-no-anchor": () => {
    if (!state.draft) return;
    state.draft.chooseSeed = false;
    state.draft.source = "search";
    persistDraft();
    render();
  },
  "draft-source": ({ value }) => {
    if (!state.draft || !["related", "search"].includes(value)) return;
    state.draft.source = value;
    persistDraft();
    render();
  },
  "draft-mobile-tab": ({ value }) => selectDraftTab(value),
  "draft-section": ({ value }) => { state.section = value; updateDraft(); },
  "draft-add": ({ id, section }) => changeDraft(Number(id), true, section || currentSection()),
  "draft-add-from-card": ({ id }) => changeDraft(Number(id), true, currentSection()),
  "draft-remove": ({ id }) => changeDraft(Number(id), false),
  "draft-bulk-add": () => {
    const draft = state.draft;
    if (!draft || draft.saving || !draft.selected.size) return;
    const previous = draftContents(draft);
    let added = 0;
    for (const id of draft.selected) if (changeDraft(id, true, currentSection(), false)) added++;
    if (added) draft.undo = previous;
    draft.selected.clear();
    updateDraft();
    viewSearch?.updateItems();
    showDraftFeedback(added ? "+" + n(added) + " " + t("cards") : t("limitReached"), !added, added ? currentSection() : undefined);
  },
  "draft-undo": (_, trigger) => {
    const draft = state.draft;
    if (!draft?.undo || draft.saving) return;
    Object.assign(draft.record, draft.undo);
    draft.undo = null;
    const focus = document.activeElement?.closest("#card-viewer") && document.querySelector('#card-viewer [data-action="draft-add-from-card"]');
    showDraftFeedback();
    updateDraft();
    if (focus) focus.focus({ preventScroll: true });
    else if (!trigger.isConnected && document.activeElement === document.body) {
      const targets = document.querySelectorAll('#draft-source-related, #draft-items [data-action="card"], [data-search="query"], #record-name');
      [...targets].find(node => node.getClientRects().length)?.focus({ preventScroll: true });
    }
  },
  "apply-suggestions": applySuggestions,
  "suggest-from-card": ({ id }) => {
    closeDialog();
    state.deckTab = "plans";
    if (state.draft?.type === "decks" && state.route === "decks") {
      selectDraftAnchor(Number(id));
    } else if (state.route === "decks") startDraft("decks", null, Number(id));
    else { state.pendingSeed = Number(id); location.hash = "decks"; }
  },
  favorite: ({ id, value }) => mutateList(Number(id), specialList(value), specialNames[value], true),
  "import-ydk": importDialog,
  "download-ydk": ({ id }) => download("ydk", id),
  "slot-dialog": ({ id }) => openSlotDialog(id),
  "gallery-slot-dialog": ({ id, characterId }) => openSlotDialog(Number(id), Number(characterId)),
  "draft-restriction": ({ value }) => selectDraftRestriction(value),
  "slot-copy": () => finishSlot(false),
  "gallery-page": ({ direction }) => {
    const delta = Number(direction);
    if (delta === -1 || delta === 1) updateGalleryPage(state.galleryPage + delta, delta);
  },
  "history-more": () => loadActivity({ more: true }),
  "history-retry": () => loadActivity(),
};

document.addEventListener("input", event => {
  if (event.target.id === "gallery-search") {
    state.galleryQuery = event.target.value;
    scheduleGallerySearch();
  }
  const { id, value } = event.target;
  if (id === "record-name" && state.draft && !event.target.readOnly) {
    state.draft.record.name = value;
    persistDraft();
    DeckAI.draftChanged();
  }
  if (id === "record-owner" && state.draft?.type === "decks") {
    state.draft.record.owner_name = value;
    persistDraft();
  }
});
document.addEventListener("change", event => {
  const { id, value, checked } = event.target;
  if (id === "gallery-search-by") {
    state.gallerySearchBy = value;
    if (state.galleryQuery.trim()) scheduleGallerySearch();
  }
  const diagnosticPreference = {
    language: "language", "theme-setting": "theme", "skip-intro-setting": "intro",
    "sound-setting": "sound", "muted-setting": "muted",
  }[id];
  if (diagnosticPreference) programReport("preference_changed", { operation: diagnosticPreference });
  if (event.target.form?.id === "desktop-window-form") {
    const entry = desktopWindowFields.find(([key]) => id === "desktop-window-" + key);
    if (entry?.[2].some(([option]) => option === value)) {
      desktopWindowState.draft[entry[0]] = value;
      desktopWindowState.notice = "";
      desktopWindowState.error = "";
      syncDesktopWindowSettings();
    }
  }
  if (checked && ["deck-avatar", "ydk-avatar"].includes(event.target.name)) {
    const picker = event.target.closest("[data-deck-avatar-picker]");
    const avatar = pickerAvatarId(picker);
    picker.querySelector(".deck-avatar-current").innerHTML = deckAvatarSelection(avatar);
    if (event.target.name === "deck-avatar" && state.draft?.type === "decks") {
      state.draft.record.avatar_id = avatar;
      persistDraft();
    }
  }
  if (id === "language") {
    prefs.lang = value;
    remember("lang", value);
    state.cards.clear();
    updateChrome();
    render();
    void getAchievements().catch(() => {});
  }
  if (id === "theme-setting") setTheme(value);
  if (id === "draft-show-included" && state.draft) {
    state.draft.showIncluded = checked;
    state.draft.searchExclusions = draftExclusions(state.draft).join(",");
    persistDraft();
    if ($("draft-related")) redrawDraftList($("draft-related"), relatedResults(), () => $("draft-source-related"));
    viewSearch?.updateItems();
    void viewSearch?.refresh();
    void CardViewer.refreshNeighbors();
  }
  if (id === "skip-intro-setting") {
    prefs.skipIntro = checked;
    remember("skip-intro", checked);
  }
  if (id === "sound-setting") {
    prefs.sound = checked;
    remember("sound", checked);
    if (checked) void unlockAudio();
  }
  if (id === "muted-setting") setMute(checked);
  if (id === "activity-category" || id === "activity-evidence") {
    state.activity[id.slice("activity-".length)] = value;
    state.activity.items = [];
    state.activity.next_before = null;
    void loadActivity();
  }
  if (id === "feature-mode") {
    prefs.featureMode = value;
    remember("deck-mode", value);
    render();
    $("feature-mode").focus();
  }
  if (id === "feature-picked") {
    prefs.featured = value;
    remember("featured", value);
    render();
    $("feature-picked").focus();
  }
  if (id === "chosen-game-slot" && state.draft) {
    state.draft.record.game_slot = value ? Number(value) : null;
    persistDraft();
  }
  if (event.target.dataset.draftSelect && state.draft) {
    const id = Number(event.target.dataset.draftSelect);
    if (checked) state.draft.selected.add(id);
    else state.draft.selected.delete(id);
    $("draft-bulk").innerHTML = draftBulk();
  }
  if (id === "compare-left" || id === "compare-right") {
    state.comparison[id === "compare-left" ? 0 : 1] = value;
    void refreshComparison();
  }
  if (event.target.dataset.handCard) DeckComparison.toggle(Number(event.target.dataset.handSide),
    Number(event.target.dataset.handCard), checked, state.comparison);
  if (id === "ydk-file" && !$("ydk-name").value) $("ydk-name").value = (event.target.files[0]?.name || "").replace(/\.ydk$/i, "").slice(0, 100);
});
document.addEventListener("click", async event => {
  if (event.detail && ignoredDraftClick?.contains(event.target)) {
    ignoredDraftClick = null;
    event.preventDefault();
    return;
  }
  const trigger = event.target.closest("[data-action]");
  if (!trigger || trigger.disabled) return;
  const execute = actions[trigger.dataset.action];
  if (!execute) return;
  const synchronous = ["card", "draft-add", "draft-add-from-card", "draft-remove", "draft-undo", "draft-section", "draft-mobile-tab"];
  const lock = !synchronous.includes(trigger.dataset.action) && (trigger.dataset.action !== "retry" || state.route !== "devices");
  try {
    if (lock) trigger.disabled = true;
    await execute(trigger.dataset, trigger);
  } catch (error) {
    showToast(error.code === "deck_avatar_locked" ? t("deckAvatarLocked") : error.message, true);
  } finally {
    if (lock) trigger.disabled = false;
  }
});
document.addEventListener("submit", async event => {
  const form = event.target;
  event.preventDefault();
  if (form.id === "desktop-window-form") {
    requestDesktopWindow(desktopWindowState.ready ? "apply" : "get");
    return;
  }
  const submit = form.querySelector('button[type="submit"]');
  if (submit?.disabled) return;
  try {
    if (submit) submit.disabled = true;
    if (form.id === "slot-apply-form") await finishSlot(true);
    if (form.id === "draft-budget-form") await recommendDraft(form);
    if (form.id === "add-list-form") await mutateList(Number(form.dataset.id), record("lists", $("list-picker").value));
    if (form.id === "import-form") {
      const file = $("ydk-file").files[0];
      if (!file || file.size > 12000) throw new Error(t("selectYdk"));
      const name = $("ydk-name").value.trim() || file.name.replace(/\.ydk$/i, "").slice(0, 100);
      const owner_name = $("ydk-owner").value;
      const avatar_id = pickerAvatarId($("ydk-avatar-picker"));
      await api("/api/ydk/import", { method: "POST", body: { name, text: await file.text(), owner_name, avatar_id } });
      await getRecords();
      closeDialog();
      state.deckTab = "plans";
      render();
      showToast(t("saved"));
    }
  } catch (error) {
    showToast(error.code === "deck_avatar_locked" ? t("deckAvatarLocked") : error.message, true);
  } finally {
    if (submit) submit.disabled = false;
  }
});

function setTheme(theme) {
  prefs.theme = theme;
  remember("theme", theme);
  updateChrome();
  if ($("theme-setting")) $("theme-setting").value = theme;
  if (state.route === "stats" || $("compare-data")) render();
}
function setMute(muted) {
  prefs.muted = muted;
  remember("muted", muted);
  updateChrome();
  if ($("muted-setting")) $("muted-setting").checked = muted;
}
$("theme").addEventListener("click", () => setTheme(prefs.theme === "dark" ? "light" : "dark"));
$("bell").addEventListener("click", () => setMute(!prefs.muted));
document.querySelector(".skip").addEventListener("click", event => {
  event.preventDefault();
  $("view").focus({ preventScroll: true });
  $("view").scrollIntoView({ block: "start" });
});
$("detail").addEventListener("click", event => { if (event.target === $("detail")) closeDialog(); });
$("detail").addEventListener("close", () => {
  state.slotDialog = null;
  reloadDiscoveredCatalog();
});
document.addEventListener("error", event => {
  if (event.target instanceof HTMLImageElement && event.target.classList.contains("card-face")) {
    event.target.hidden = true;
  }
}, true);
document.addEventListener("pointerdown", () => { if (prefs.sound) void unlockAudio(); }, { passive: true });
document.addEventListener("toggle", event => {
  if (event.target.id === "draft-restrictions-panel") syncDraftRestrictions();
  if (event.target.matches?.("[data-deck-avatar-picker][open]")) void getDeckAvatars();
  if (event.target.matches?.(".builder-select-mode") && state.draft) {
    const draft = state.draft;
    draft.multi = event.target.open;
    event.target.closest(".deck-editor").classList.toggle("builder-selecting", draft.multi);
    persistDraft();
  }
  if (event.target instanceof HTMLDetailsElement && event.target.hasAttribute("data-gallery-deck")) {
    void DuelistGallery.hydrateDeck(event.target);
  }
}, true);
window.addEventListener("hashchange", event => {
  const previousHash = new URL(event.oldURL).hash;
  switchPage(location.hash.slice(1), true, previousHash === "#toth" ? "#home" : previousHash || "#home");
  if (state.route !== "decks" || !state.pendingSeed) return;
  const seed = state.pendingSeed;
  state.pendingSeed = null;
  startDraft("decks", null, seed);
});
window.addEventListener("error", event => {
  if (event instanceof ErrorEvent) {
    programReport("interface_error", { error_type: diagnosticError(event.error) });
  }
});
window.addEventListener("unhandledrejection", event => {
  if (event.reason?.name !== "AbortError") {
    programReport("interface_error", { error_type: diagnosticError(event.reason) });
  }
});

function acceptState(payload) {
  const events = payload.events || [];
  const latest = events[0]?.id || 0;
  const profileChanged = state.profile && payload.profile && state.profile !== payload.profile;
  if (!profileChanged && state.lastEvent !== null && latest > state.lastEvent && !prefs.muted) {
    const earned = events.filter(event => event.id > state.lastEvent).reduce((total, event) => total + (event.payload?.cards_added || 0), 0);
    if (earned) {
      showToast(t("cardToast") + " +" + n(earned));
      if (prefs.sound) chime();
    }
  }
  const liveChanged = state.save?.data_source !== payload.data_source
    || (payload.data_source === "session" && state.save?.revision !== payload.revision);
  const deckChanged = state.save?.deck_revision !== payload.deck_revision;
  const defeatedChanged = state.save?.last_defeated?.id !== payload.last_defeated?.id;
  const changed = profileChanged || state.snapshot !== payload.snapshot_id || state.lastEvent !== latest || liveChanged;
  const connectionChanged = state.connection !== payload.status || state.save?.data_stale !== payload.data_stale;
  if (profileChanged) {
    DeckAI.resetProfile();
    if (state.slotDialog && $("detail").open) {
      $("detail").close();
      showToast(t("slotProfileChanged"));
    }
    if (state.draft?.game) showToast(t("gameDraftProfile"));
    state.draft = null;
    state.suggestions = null;
    state.records = { decks: [], lists: [] };
    state.deckAvatars = [];
    state.comparison = ["", ""];
    state.activity.items = [];
    state.activity.next_before = null;
    state.homePacks = null;
    homePacksRequest = homePacksCache = null;
    state.galleryList = state.galleryCharacter = null;
    state.galleryLoadedQuery = null;
    state.galleryPage = 1;
  }
  const hadProfile = Boolean(state.profile);
  state.profile = payload.profile || state.profile;
  if (!hadProfile && state.profile && state.draft) persistDraft();
  state.lastEvent = latest;
  state.snapshot = payload.snapshot_id;
  const catalogChanged = state.save?.catalog_discovery !== payload.catalog_discovery;
  state.save = payload;
  if (catalogChanged) {
    window.dispatchEvent(new CustomEvent("millennium:catalog-search", { detail: payload.catalog_discovery }));
  }
  reloadDiscoveredCatalog();
  state.connection = payload.status;
  if (profileChanged) DeckAI.enterPage();
  state.newCards = payload.new_cards
    ? new Map(Object.entries(payload.new_cards).map(([id, until]) => [Number(id), until])) : null;
  expireNovelty();
  updateConnection();
  if ((connectionChanged || defeatedChanged) && !changed && state.route === "home") render();
  if (connectionChanged && !changed && state.route === "decks" && state.draft) updateDraft(true);
  if (deckChanged && !changed && (state.route === "home" || state.route === "decks" && !state.draft)) void hydrate();
  if (!changed) return;
  if (state.route === "collection") {
    const overview = $("collection-overview");
    if (overview) overview.innerHTML = DuelistDashboard.collection(payload.data?.collection);
    void viewSearch?.refresh();
    void hydrate();
  }
  if (state.route === "home" || state.route === "stats" && state.statsTab === "general") {
    render();
    void hydrate();
  }
  if (profileChanged && (state.route === "history" && state.historyTab === "matches"
      || state.route === "stats" && state.statsTab === "decks")) render();
  if (state.route === "packs") {
    if (profileChanged) void hydrate();
    else void packStudio.refresh();
  }
  if (state.route === "campaign") render();
  if (state.route === "gallery") void hydrate();
  if (state.route === "history" && state.historyTab === "game") void loadActivity({ quiet: !profileChanged });
  if (state.route === "devices" && profileChanged) render();
  if (state.route === "decks") {
    if (state.draft) {
      updateDraft(true);
      void restrictionSearch?.refresh();
      void getDeckAvatars();
    }
    else void hydrate();
  }
}

window.addEventListener("millennium:booster-committed", () => {
  const beforeRequest = state.save;
  void api("/api/state", {cache: "no-store"}).then(payload => {
    if (state.save === beforeRequest
        || (payload.profile === state.profile && payload.revision >= state.save?.revision)) acceptState(payload);
  }).catch(() => {});
});
window.addEventListener("millennium:duel-journal-changed", () => {
  if (state.route === "stats" || state.route === "history" && state.historyTab === "matches") render();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) clearTimeout(homePacksTimer);
  else {
    expireNovelty();
    void refreshHomePacks();
  }
});

let reconnect;
let streamDelivered = false;
function connect() {
  clearTimeout(reconnect);
  const socket = new WebSocket((location.protocol === "https:" ? "wss:" : "ws:") + "//" + location.host + "/ws");
  socket.addEventListener("message", event => {
    streamDelivered = true;
    try { acceptState(JSON.parse(event.data)); }
    catch (error) { console.error(error); }
  });
  socket.addEventListener("close", () => {
    state.connection = "disconnected";
    updateConnection();
    if (state.route === "home") render();
    reconnect = setTimeout(connect, 1600);
  });
  socket.addEventListener("error", () => socket.close());
}
if (hasDesktopWindow) desktopWindowBridge.addEventListener("message", acceptDesktopWindow);
DesktopUpdate.start();
switchPage(location.hash.slice(1));
if (!new URLSearchParams(location.search).has("catalog")) Intro.show();
void api("/api/state").then(payload => { if (!streamDelivered) acceptState(payload); }).catch(() => {});
connect();
if (state.route !== "achievements") void getAchievements().catch(() => {});
setInterval(() => {
  void getAchievements().then(() => { if (state.route === "achievements" && !state.loading) render(); }).catch(() => {});
  if (state.route === "devices") void pollDevices();
}, 12000);
