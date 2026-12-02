"use strict";

const CampaignArt = (() => {
  const images = new Map();
  const pt = (one, two) => prefs.lang === "en" ? two : one;
  let loaded = false;
  let pending;
  let preview;

  function background(index, variant) {
    const custom = images.get(index)?.[variant];
    const frame = companionAssetRoot + "art/frame-" + Number(index) + ".webp";
    if (typeof custom === "string" && /^\/api\/campaign\/art\/[0-5]\/(tile|hero)\?v=[a-f0-9]{20}$/.test(custom)) {
      return ' style="--chapter-art:url(\'' + custom + '\')"';
    }
    if (variant === "tile") return ' style="--chapter-art:url(\'' + frame + '\')"';
    return ' data-banner="wide" style="--chapter-art:url(\'' + companionAssetRoot + 'art/banner-' + Number(index)
      + '.webp\');--chapter-subject:url(\'' + companionAssetRoot + 'art/subject-' + Number(index) + '.webp\')"';
  }
  function controls(index) {
    if (!host) return "";
    return '<button type="button" class="button small frame-action" data-frame-import="' + index + '">'
      + esc(images.has(index) ? pt("Trocar quadro", "Change frame") : pt("Importar quadro", "Import frame")) + '</button>';
  }
  function credits(index) {
    const info = images.get(index);
    if (!info) return "";
    const lines = [info.episode, info.time, info.source].filter(Boolean);
    return lines.length ? '<p class="frame-credits">' + lines.map(esc).join(" · ") + '</p>' : "";
  }
  function forgetPreview() {
    if (preview) URL.revokeObjectURL(preview);
    preview = null;
  }
  function slider(variant, direction, initial) {
    const text = direction === "x" ? pt("Horizontal", "Horizontal") : pt("Vertical", "Vertical");
    return '<label>' + esc(text) + '<input type="range" min="0" max="100" step="1" name="' + variant + '-' + direction
      + '" value="' + initial + '" data-frame-position="' + variant + '"></label>';
  }
  function open(index) {
    const info = images.get(index) || {};
    const textField = (key, ptText, enText, maxLength) => '<label class="field"><span>' + esc(pt(ptText, enText)) + '</span><input name="'
      + key + '" maxlength="' + maxLength + '" value="' + esc(info[key] || "") + '"></label>';
    showDialog(dialogTop("campaign") + '<h2>' + esc(pt("Quadro da campanha", "Campaign frame")) + '</h2><p class="muted">'
      + esc(showcaseSeries[index]) + '</p><form id="campaign-frame-form" data-index="' + index + '">'
      + '<label class="field"><span>' + esc(pt("Imagem local", "Local image")) + '</span><input type="file" required name="image" accept="image/png,image/jpeg,image/webp"></label>'
      + '<div class="frame-previews">' + [["tile", pt("Galeria", "Gallery")], ["hero", pt("Cabeçalho", "Header")]].map(([variant, title]) =>
        '<fieldset><legend>' + esc(title) + '</legend><img data-frame-preview="' + variant + '" hidden alt="">'
        + slider(variant, "x", 50) + slider(variant, "y", 45) + '</fieldset>').join("") + '</div>'
      + '<div class="frame-credits-form">' + textField("episode", "Episódio", "Episode", 100)
      + textField("time", "Minuto", "Time stamp", 32) + textField("source", "Origem", "Source", 240) + '</div>'
      + '<p role="alert" class="error" data-frame-error></p><div class="actions"><button class="button primary" type="submit">'
      + esc(pt("Salvar quadro", "Save frame")) + '</button>'
      + (info.revision ? '<button class="button" type="button" data-frame-reset="' + index + '">'
        + esc(pt("Restaurar quadro inicial", "Restore initial frame")) + '</button>' : "") + '</div></form>', "campaign");
  }
  function refreshPreview(form) {
    for (const img of form.querySelectorAll("[data-frame-preview]")) {
      const key = img.dataset.framePreview;
      img.style.objectPosition = form.elements[key + "-x"].value + "% " + form.elements[key + "-y"].value + "%";
    }
  }
  document.addEventListener("change", event => {
    const input = event.target;
    const form = input.closest("#campaign-frame-form");
    if (!form || input.name !== "image") return;
    forgetPreview();
    if (input.files[0]) preview = URL.createObjectURL(input.files[0]);
    for (const img of form.querySelectorAll("[data-frame-preview]")) {
      img.hidden = !preview;
      if (preview) img.src = preview;
      else img.removeAttribute("src");
    }
    refreshPreview(form);
  });
  document.addEventListener("input", event => {
    if (event.target.dataset.framePosition) refreshPreview(event.target.closest("form"));
  });
  document.addEventListener("click", async event => {
    const trigger = event.target.closest("[data-frame-import], [data-frame-reset]");
    if (!trigger) return;
    if (trigger.dataset.frameImport != null) { open(Number(trigger.dataset.frameImport)); return; }
    const index = Number(trigger.dataset.frameReset);
    if (!window.confirm(pt("Restaurar o quadro inicial desta campanha?", "Restore the initial frame for this campaign?"))) return;
    trigger.disabled = true;
    try {
      await api("/api/campaign/art/" + index, { method: "DELETE" });
      images.delete(index);
      closeDialog();
      render();
    } catch (error) {
      trigger.disabled = false;
      trigger.closest("form").querySelector("[data-frame-error]").textContent = error.message;
    }
  });
  document.addEventListener("submit", async event => {
    const form = event.target;
    if (form.id !== "campaign-frame-form") return;
    event.preventDefault();
    const errorLine = form.querySelector("[data-frame-error]");
    const file = form.elements.image.files[0];
    if (!file || file.size > 8 * 1024 * 1024) { errorLine.textContent = pt("Selecione uma imagem de até 8 MB.", "Select an image up to 8 MB."); return; }
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    errorLine.textContent = "";
    try {
      const encoded = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = reject;
        reader.readAsDataURL(file);
      });
      const index = Number(form.dataset.index);
      const body = { image: encoded, episode: form.elements.episode.value, time: form.elements.time.value, source: form.elements.source.value };
      for (const variant of ["tile", "hero"]) body[variant] = {
        x: Number(form.elements[variant + "-x"].value), y: Number(form.elements[variant + "-y"].value),
      };
      images.set(index, await api("/api/campaign/art/" + index, { method: "PUT", body }));
      closeDialog();
      render();
      showToast(pt("Quadro atualizado", "Frame updated"));
    } catch (error) {
      errorLine.textContent = error.message || pt("Não foi possível importar a imagem.", "Could not import the image.");
      submit.disabled = false;
    }
  });
  document.getElementById("detail").addEventListener("close", forgetPreview);
  function load(refresh = false) {
    if (pending) return pending;
    if (loaded && !refresh) return Promise.resolve();
    pending = api("/api/campaign/art").then(result => {
      images.clear();
      for (const item of result.items) images.set(item.series, item);
      loaded = true;
    }).finally(() => { pending = null; });
    return pending;
  }
  return { background, controls, credits, load };
})();
