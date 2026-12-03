"use strict";

window.DesktopUpdate = (() => {
  const bridge = window.chrome?.webview;
  const native = typeof bridge?.postMessage === "function" && typeof bridge?.addEventListener === "function";
  const channel = "millennium-update";
  const copy = {
    title: ["Atualizações do Companion", "Companion updates"],
    installed: ["Versão do Companion", "Companion version"],
    check: ["Verificar agora", "Check now"],
    advanced: ["Avançado", "Advanced"],
    source: ["Repositório de atualizações", "Update repository"],
    sourceHelp: ["Use um repositório público do GitHub. As atualizações vêm dos instaladores MSI publicados em Releases.",
      "Use a public GitHub repository. Updates come from the MSI installers published in Releases."],
    save: ["Salvar fonte", "Save source"],
    reset: ["Restaurar padrão", "Reset to default"],
    idle: ["Preparando a verificação…", "Preparing the update check…"],
    checking: ["Verificando atualizações…", "Checking for updates…"],
    current: ["Você já tem a versão mais recente disponível.", "You already have the latest available version."],
    no_release: ["Este repositório ainda não tem uma release publicada.", "This repository has no published release yet."],
    repository_unavailable: ["Confira se o endereço do repositório está correto e se ele está público.",
      "Check that the repository address is correct and that it is public."],
    no_installer: ["A release não inclui um MSI x64 do Millennium Companion.", "The release does not include a Millennium Companion x64 MSI."],
    unverified: ["O instalador da release está sem dados de verificação válidos.", "The release installer has no valid verification data."],
    rate_limited: ["O GitHub atingiu o limite de consultas. Tente mais tarde ou abra a página de versões.",
      "GitHub's request limit was reached. Try again later or open the releases page."],
    check_failed: ["A verificação falhou. Tente novamente ou abra a página de versões.",
      "The check failed. Try again or open the releases page."],
    releasesPage: ["Abrir página de versões", "Open releases page"],
    unavailable: ["Não foi possível verificar atualizações.", "Could not check for updates."],
    invalid_repository: ["Use um endereço https://github.com/dono/repositorio ou digite dono/repositorio.",
      "Use an https://github.com/owner/repository URL or enter owner/repository."],
    save_failed: ["Não foi possível salvar a fonte de atualizações.", "Could not save the update source."],
    available: ["Atualização {version} disponível", "Update {version} available"],
    availableWithoutTag: ["Atualização disponível", "Update available"],
    explanation: ["O Companion fecha após baixar e verificar o arquivo. Depois você confirma no instalador.",
      "Companion closes after downloading and verifying the file. You then confirm in the installer."],
    install: ["Baixar e atualizar", "Download and update"],
    downloading: ["Baixando atualização…", "Downloading update…"],
    launching: ["Abrindo o instalador…", "Opening the installer…"],
    invalid_installer: ["O MSI não passou na verificação. Confira o arquivo publicado na release.",
      "The MSI did not pass verification. Check the file published in the release."],
    download_failed: ["Não foi possível baixar o instalador. Tente novamente.", "Could not download the installer. Try again."],
    dismiss: ["Agora não", "Not now"],
  };
  let current;
  let draft = "";
  let dismissed = "";
  const label = key => copy[key]?.[document.documentElement.lang.startsWith("en") ? 1 : 0] || "";
  const busy = () => ["checking", "downloading", "launching"].includes(current?.status);
  const releaseKey = () => current ? current.repository + "|" + (current.latest || "") : "";
  const action = (name, text, style = "") => '<button type="button" class="button ' + style
    + '" data-desktop-update-action="' + name + '">' + esc(label(text)) + '</button>';
  const message = () => {
    const status = current?.status || "idle";
    return label(current?.error || (status === "available" && !current.latest ? "availableWithoutTag" : status))
      .replace("{version}", current?.latest || "");
  };

  function settings() {
    if (!native) return "";
    return '<section class="panel desktop-update-settings"><h2>' + esc(label("title")) + '</h2>'
      + '<p id="desktop-update-version" class="status-text"></p><p id="desktop-update-state" role="status" class="status-text"></p>'
      + '<div class="actions">' + action("check", "check") + '<span id="desktop-update-settings-action"></span></div>'
      + '<details class="desktop-update-advanced" data-detail-key="desktop-update-source"><summary>'
      + esc(label("advanced")) + '</summary><form id="desktop-update-form"><label for="desktop-update-repository">'
      + esc(label("source")) + '</label><input id="desktop-update-repository" name="repository" maxlength="250"'
      + ' inputmode="url" spellcheck="false" autocomplete="off" aria-describedby="desktop-update-source-help">'
      + '<p id="desktop-update-source-help" class="status-text">' + esc(label("sourceHelp")) + '</p>'
      + '<div class="actions"><button class="button" type="submit">' + esc(label("save")) + '</button>'
      + action("reset", "reset") + '</div></form></details></section>';
  }

  function syncSettings() {
    const form = document.getElementById("desktop-update-form");
    if (!form) return;
    form.elements.repository.value = draft;
    for (const control of form.elements) control.disabled = !current || busy();
    document.querySelector('.desktop-update-settings [data-desktop-update-action="check"]').disabled = !current || busy();
    document.getElementById("desktop-update-version").textContent = current?.installed
      ? label("installed") + " · " + current.installed : "";
    document.getElementById("desktop-update-state").textContent = message();
    const target = document.getElementById("desktop-update-settings-action");
    let markup = "";
    if (current?.status === "available") {
      markup = action("install", "install", "primary");
    } else if (["rate_limited", "unavailable"].includes(current?.status)) {
      markup = '<a class="button" href="' + esc(current.repository + '/releases/latest')
        + '">' + esc(label("releasesPage")) + '</a>';
    }
    if (target.innerHTML !== markup) target.innerHTML = markup;
  }

  function refresh() {
    if (!native) return;
    const banner = document.getElementById("desktop-update-banner");
    const status = current?.status;
    const showing = ["downloading", "launching"].includes(status) || status === "available" && releaseKey() !== dismissed;
    banner.hidden = !showing;
    if (!showing) {
      banner.replaceChildren();
      return;
    }
    if (status === "downloading" && banner.querySelector("progress")) {
      banner.querySelector("progress").value = current.percent ?? 0;
      return;
    }
    const markup = '<div><strong>' + esc(message()) + '</strong>'
      + (status === "available" && !current.error ? '<p>' + esc(label("explanation")) + '</p>' : '') + '</div>'
      + (status === "available" ? '<div class="actions">' + action("install", "install", "primary")
          + action("dismiss", "dismiss") + '</div>'
        : status === "downloading" ? '<progress max="100" value="' + Number(current.percent ?? 0)
          + '" aria-label="' + esc(label("downloading")) + '"></progress>' : "");
    if (banner.innerHTML !== markup) banner.innerHTML = markup;
  }

  function send(action, data = {}) {
    if (native) bridge.postMessage({channel, action, ...data});
  }

  function start() {
    if (!native) return;
    bridge.addEventListener("message", ({data}) => {
      if (data?.channel !== channel || data.type !== "state") return;
      if (!current || data.repository !== current.repository) draft = data.repository;
      current = data;
      syncSettings();
      refresh();
    });
    document.addEventListener("input", event => {
      if (event.target.id === "desktop-update-repository") draft = event.target.value;
    });
    document.addEventListener("submit", event => {
      if (event.target.id !== "desktop-update-form") return;
      event.preventDefault();
      send("save", { repository: draft });
    });
    document.addEventListener("click", event => {
      const control = event.target.closest("[data-desktop-update-action]");
      if (!control || control.disabled) return;
      const requested = control.dataset.desktopUpdateAction;
      if (requested === "dismiss") {
        dismissed = releaseKey();
        refresh();
        return;
      }
      if (requested === "reset") draft = current.defaultRepository;
      if (requested === "install") dismissed = "";
      send(requested);
    });
    send("get");
  }

  return { settings, syncSettings, refresh, start };
})();
