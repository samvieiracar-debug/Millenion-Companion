"use strict";

window.SaveSettings = (() => {
  const endpoint = "/api/settings/save-source";
  const gameEndpoint = "/api/settings/game-directory";
  const catalogScanEndpoint = gameEndpoint + "/scan";
  const channel = "millennium-save";
  const loopback = ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
  const bridge = window.chrome?.webview;
  const desktop = typeof bridge?.postMessage === "function" && typeof bridge?.addEventListener === "function";
  const canDrop = desktop && typeof bridge.postMessageWithAdditionalObjects === "function";
  let mounted;
  let sequence = 0;

  function mount(element, { onApplied } = {}) {
    if (!element || !loopback || mounted?.element === element) return;
    mounted?.dispose();
    const controller = new AbortController();
    const { signal } = controller;
    const say = (pt, en) => document.documentElement.lang.startsWith("en") ? en : pt;
    const asset = name => '<img src="' + companionAssetRoot + 'art/' + name
      + '.webp" width="28" height="28" alt="" decoding="async">';
    const drop = canDrop
      ? '<div class="save-source-drop" data-save-drop>' + asset("filter-cards") + '<span><strong>'
        + say("Arraste o arquivo de save até aqui", "Drop the save file here") + '</strong><small>'
        + say("Solte um arquivo para monitorar o save no local atual.", "Drop one file to monitor the save in its current location.")
        + '</small></span></div>' : "";
    const choose = desktop
      ? '<button type="button" class="button primary" id="save-source-folder">' + asset("filter-search")
        + say("Escolher pasta", "Choose folder") + '</button><button type="button" class="button" id="save-source-browse">'
        + say("Escolher arquivo", "Choose file") + '</button>' : "";
    const manual = desktop ? ""
      : '<form class="save-source-manual" id="save-source-manual"><label class="field" for="save-source-input"><span>'
        + say("Caminho da pasta ou do arquivo", "Folder or file path")
        + '</span><input id="save-source-input" type="text" autocomplete="off" spellcheck="false" required'
        + ' placeholder="D:\\Jogos\\Yu-Gi-Oh!\\savegame.dat"></label><button type="submit" class="button primary">'
        + say("Usar caminho", "Use path") + '</button></form><p class="save-source-hint">'
        + say("Abra a janela do Companion no PC para usar o Explorador ou arrastar um save.",
          "Open the Companion desktop window to browse or drop a save file.") + '</p>';
    const steam = desktop
      ? '<button type="button" class="button" id="save-source-steam">' + say("Adicionar à biblioteca Steam", "Add to Steam library") + '</button>'
      : '<a class="button" href="steam://open/addnonsteamgame">' + say("Adicionar à biblioteca Steam", "Add to Steam library") + '</a>';
    const chooseGame = desktop
      ? '<button type="button" class="button" id="save-source-game-folder">'
        + say("Escolher pasta do jogo", "Choose game folder") + '</button>' : "";
    const gameForm = desktop ? ""
      : '<form class="save-source-manual" id="save-source-game-form"><label class="field" for="save-source-game-input"><span>'
        + say("Caminho da pasta do jogo", "Game folder path")
        + '</span><input id="save-source-game-input" type="text" autocomplete="off" spellcheck="false" required'
        + ' placeholder="D:\\Jogos\\Yu-Gi-Oh!"></label><button type="submit" class="button">'
        + say("Usar pasta", "Use folder") + '</button></form>';

    element.innerHTML = '<section class="panel save-source" aria-labelledby="save-source-title"><div class="panel-head">'
      + '<h2 id="save-source-title">' + say("Local do save", "Save location") + '</h2>'
      + '<span class="tag" data-save-mode hidden></span></div><div class="save-source-body">'
      + '<dl class="save-source-paths"><div><dt>' + say("Pasta monitorada", "Monitored folder")
      + '</dt><dd data-save-directory></dd></div><div><dt>' + say("Arquivo de save", "Save file")
      + '</dt><dd data-save-path></dd></div></dl><div class="actions">' + choose
      + '<button type="button" class="button" id="save-source-scan">' + asset("filter-search")
      + say("Buscar automaticamente", "Search automatically") + '</button></div>' + manual + drop
      + '<p class="save-source-status" data-save-status role="status" aria-live="polite" aria-atomic="true"></p></div>'
      + '<section class="save-source-catalog" aria-labelledby="save-source-catalog-title"><header>'
      + '<h3 id="save-source-catalog-title">' + say("Catálogo do jogo", "Game catalog") + '</h3>'
      + '<p class="save-source-hint">'
      + say("O Companion procura os arquivos do Link Evolution no PC. Você também pode indicar a pasta do jogo.",
        "Companion looks for the Link Evolution files on this PC. You can also choose the game folder.")
      + '</p></header><dl class="save-source-paths"><div><dt>' + say("Pasta do jogo", "Game folder")
      + '</dt><dd data-save-game-directory></dd></div></dl>'
      + '<p class="save-source-status" data-save-catalog-status role="status"></p>'
      + '<div class="actions"><button type="button" class="button" id="save-source-catalog-scan">' + asset("filter-search")
      + say("Buscar catálogo", "Find catalog") + '</button>' + chooseGame + '</div>' + gameForm
      + '<p class="save-source-status" data-save-catalog-action role="status" aria-atomic="true"></p></section>'
      + '<div class="save-source-steam"><div><h3>' + say("Jogo externo na Steam", "Non-Steam game")
      + '</h3><p class="save-source-hint">'
      + say("Adicione o executável do jogo instalado como atalho na sua biblioteca.",
        "Add the installed game's executable as a shortcut in your library.") + '</p>'
      + (desktop ? "" : '<code data-save-steam-path hidden></code><p class="save-source-hint">'
        + say("No seletor da Steam, clique em Procurar e escolha YuGiOh.exe.",
          "In Steam's picker, click Browse and select YuGiOh.exe.") + '</p>')
      + '</div>' + steam + '</div></section>';

    const select = selector => element.querySelector(selector);
    const actionButtons = element.querySelectorAll("button");
    const input = select("#save-source-input");
    const gameInput = select("#save-source-game-input");
    const catalogScan = select("#save-source-catalog-scan");
    const zone = select("[data-save-drop]");
    const live = () => !signal.aborted && element.isConnected;
    let current = null;
    let busy = false;
    let pending = null;
    let timer;
    let dragDepth = 0;
    let catalogEvent;
    function showStatus(message = "", error = false, game = false) {
      if (!live()) return;
      const target = select(game ? "[data-save-catalog-action]" : "[data-save-status]");
      target.textContent = message;
      target.classList.toggle("error", error);
    }

    function setBusy(value) {
      busy = value;
      for (const button of actionButtons) button.disabled = value;
      catalogScan.disabled = value || current?.catalog_discovery === "searching";
      if (input) input.disabled = value;
      if (gameInput) gameInput.disabled = value;
      if (zone) zone.setAttribute("aria-disabled", String(value));
    }

    function showSource(data, syncInputs = true) {
      current = data;
      if (!live()) return;
      const mode = select("[data-save-mode]");
      mode.hidden = false;
      mode.textContent = data.mode === "manual" ? say("Manual", "Manual") : say("Automático", "Automatic");
      select("[data-save-directory]").textContent = data.directory || say("Não localizada", "Not found");
      select("[data-save-path]").textContent = data.path || say("Nenhum save encontrado", "No save found");
      if (input && syncInputs) input.value = data.mode === "manual" ? data.path || "" : "";
      select("[data-save-game-directory]").textContent = data.game_directory || say("Não localizada", "Not found");
      if (gameInput && syncInputs) gameInput.value = data.game_directory || "";
      const catalogStatus = select("[data-save-catalog-status]");
      const packCount = new Intl.NumberFormat(document.documentElement.lang).format(data.pack_count || 0);
      const discovery = data.catalog_discovery;
      catalogScan.disabled = busy || discovery === "searching";
      let summary = say("Catálogo de boosters indisponível.", "Booster catalog unavailable.");
      if (discovery === "searching") {
        summary = say("Procurando os arquivos do jogo…", "Searching for the game files…");
      } else if (discovery === "reload_required") {
        summary = desktop ? say("Catálogo encontrado. Recarregando…", "Catalog found. Reloading…")
          : say("Catálogo encontrado. Reinicie o Companion para carregar os boosters.",
            "Catalog found. Restart Companion to load the boosters.");
      } else if (data.restart_required) {
        summary = say("Catálogo aguardando recarregamento.", "Catalog waiting to reload.");
      } else if (data.pack_count) {
        summary = data.pack_count === 1 ? say("1 booster carregado.", "1 booster loaded.")
          : say(`${packCount} boosters carregados.`, `${packCount} boosters loaded.`);
      } else if (discovery === "not_found") {
        summary = say("A busca automática não encontrou um catálogo compatível.",
          "Automatic search could not find a compatible catalog.");
      } else if (data.catalog_status === "available") {
        summary = say("A pasta foi lida, mas o catálogo veio sem boosters.",
          "The folder was read, but its catalog contains no boosters.");
      }
      catalogStatus.textContent = summary;
      const steamPath = select("[data-save-steam-path]");
      if (steamPath) {
        steamPath.hidden = !data.game_directory;
        steamPath.textContent = data.game_directory
          ? data.game_directory.replace(/[\\/]+$/, "") + "\\YuGiOh.exe" : "";
      }
    }

    async function scanCatalog() {
      if (busy || !live() || current?.catalog_discovery === "searching") return;
      const observed = catalogEvent;
      setBusy(true);
      showStatus("", false, true);
      try {
        const data = await api(catalogScanEndpoint, { method: "POST", signal });
        if (!live()) return;
        if (catalogEvent === observed || catalogEvent.detail === data.catalog_discovery) showSource(data, false);
        if (data.catalog_discovery === "idle" && data.pack_count) {
          showStatus(say("O catálogo já está carregado.", "The catalog is already loaded."), false, true);
        }
      } catch (error) {
        if (error.name !== "AbortError") showStatus(error.message || say(
          "Não foi possível iniciar a busca.", "The search could not be started."), true, true);
      } finally {
        if (live()) setBusy(false);
      }
    }

    function updateCatalog(event) {
      if (!live() || current?.catalog_discovery === event.detail) return;
      catalogEvent = event;
      void api(endpoint, { cache: "no-store", signal }).then(data => {
        if (live() && catalogEvent === event) showSource(data, false);
      }).catch(() => {});
    }

    async function apply(mode, path) {
      if (busy || !live()) return;
      const game = mode === "game";
      setBusy(true);
      let restarting = false;
      showStatus(mode === "auto" ? say("Procurando um save do jogo…", "Looking for a game save…")
        : game ? say("Validando a pasta do jogo…", "Checking the game folder…")
          : say("Validando o save…", "Validating the save…"), false, game);
      try {
        const body = game ? { path } : mode === "manual" ? { mode, path } : { mode };
        const data = await api(game ? gameEndpoint : endpoint, { method: "PUT", body, signal });
        if (!live()) return;
        showSource(data);
        if (data.restart_required && desktop) {
          showStatus(say("Recarregando o catálogo…", "Reloading the catalog…"), false, game);
          bridge.postMessage({ channel, action: "reload-catalog" });
          restarting = true;
        } else if (data.restart_required) {
          showStatus(say("Pasta salva. Reinicie o Companion para carregar o catálogo.",
            "Folder saved. Restart Companion to load the catalog."), false, game);
          if (!game) await onApplied?.();
        } else if (game) {
          showStatus(say("Pasta do jogo atualizada.", "Game folder updated."), false, true);
        } else if (data.save_error) {
          showStatus(data.save_error, true);
          await onApplied?.();
        } else {
          showStatus(say("Local do save atualizado.", "Save location updated."));
          if (onApplied) await onApplied();
          else location.reload();
        }
      } catch (error) {
        if (error.name !== "AbortError") showStatus(error.message || (game
          ? say("Não foi possível atualizar a pasta do jogo.", "Could not update the game folder.")
          : say("Não foi possível atualizar o local do save.", "Could not update the save location.")), true, game);
      } finally {
        if (live() && !restarting) setBusy(false);
      }
    }

    function selectNative(action, file) {
      if (busy || !live()) return;
      const requestId = String(++sequence);
      const game = action === "browse-game-folder";
      pending = { requestId, action, game };
      setBusy(true);
      showStatus(action === "steam" ? say("Abrindo o seletor da Steam…", "Opening Steam's picker…") : "", false, game);
      const path = action === "steam" || game ? current?.game_directory
        : action === "browse" ? current?.path || current?.directory
          : action === "browse-folder" ? current?.directory : undefined;
      const message = { channel, action, requestId, ...(path ? { path } : {}) };
      const failed = () => {
        if (pending?.requestId !== requestId || !live()) return;
        pending = null;
        clearTimeout(timer);
        setBusy(false);
        showStatus(say("A janela do Companion não respondeu.", "The Companion window did not respond."), true, game);
      };
      timer = setTimeout(failed, 120000);
      try {
        if (file) bridge.postMessageWithAdditionalObjects(message, [file]);
        else bridge.postMessage(message);
      } catch {
        failed();
      }
    }

    function onNativeMessage({ data }) {
      if (!live() || !pending || data?.channel !== channel || data.requestId !== pending.requestId
          || data.type !== (pending.action === "steam" ? "steam" : "selection")) return;
      const { game } = pending;
      clearTimeout(timer);
      pending = null;
      setBusy(false);
      if (data.error) showStatus(data.error, true, game);
      else if (!data.path) showStatus("", false, game);
      else if (data.type === "steam") showStatus(say("Caminho copiado. Na Steam, clique em Procurar, cole o caminho e confirme.",
        "Path copied. In Steam, click Browse, paste the path and confirm."));
      else void apply(game ? "game" : "manual", data.path);
    }

    select("#save-source-scan").addEventListener("click", () => void apply("auto"), { signal });
    catalogScan.addEventListener("click", () => void scanCatalog(), { signal });
    select("#save-source-folder")?.addEventListener("click", () => selectNative("browse-folder"), { signal });
    select("#save-source-browse")?.addEventListener("click", () => selectNative("browse"), { signal });
    select("#save-source-game-folder")?.addEventListener("click", () => selectNative("browse-game-folder"), { signal });
    select("#save-source-steam")?.addEventListener("click", () => selectNative("steam"), { signal });
    select("#save-source-manual")?.addEventListener("submit", event => {
      event.preventDefault();
      const path = input.value.trim();
      if (path) void apply("manual", path);
    }, { signal });
    select("#save-source-game-form")?.addEventListener("submit", event => {
      event.preventDefault();
      const path = gameInput.value.trim();
      if (path) void apply("game", path);
    }, { signal });

    if (zone) {
      const files = event => event.dataTransfer?.types.includes("Files");
      zone.addEventListener("dragenter", event => {
        if (!files(event)) return;
        event.preventDefault();
        dragDepth++;
        if (!busy) zone.dataset.active = "true";
      }, { signal });
      zone.addEventListener("dragover", event => {
        if (!files(event)) return;
        event.preventDefault();
        event.dataTransfer.dropEffect = busy ? "none" : "copy";
      }, { signal });
      zone.addEventListener("dragleave", event => {
        if (!dragDepth) return;
        dragDepth = Math.max(0, dragDepth - 1);
        if (!dragDepth) delete zone.dataset.active;
      }, { signal });
      zone.addEventListener("drop", event => {
        event.preventDefault();
        dragDepth = 0;
        delete zone.dataset.active;
        if (busy) return;
        const dropped = event.dataTransfer?.files;
        if (dropped?.length !== 1) {
          showStatus(say("Arraste um único arquivo de save.", "Drop one save file."), true);
          return;
        }
        selectNative("drop", dropped[0]);
      }, { signal });
    }

    if (desktop) bridge.addEventListener("message", onNativeMessage);
    window.addEventListener("millennium:catalog-search", updateCatalog, { signal });
    mounted = {
      element,
      dispose() {
        controller.abort();
        clearTimeout(timer);
        if (desktop) bridge.removeEventListener?.("message", onNativeMessage);
      },
    };
    setBusy(true);
    showStatus(say("Consultando o local do save…", "Checking the save location…"));
    void api(endpoint, { cache: "no-store", signal }).then(data => {
      if (!live()) return;
      showSource(data);
      showStatus(data.save_error || "", Boolean(data.save_error));
    }).catch(error => {
      if (error.name !== "AbortError") showStatus(error.message, true);
    }).finally(() => {
      if (live()) setBusy(false);
    });
  }

  return { mount };
})();
