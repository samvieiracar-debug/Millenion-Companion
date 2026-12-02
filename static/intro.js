"use strict";

const Intro = (() => {
  function show() {
    if (prefs.skipIntro) return;
    const dialog = $("intro");
    const video = dialog.querySelector("video");
    const skip = dialog.querySelector("[data-intro-skip]");
    const sound = dialog.querySelector("[data-intro-sound]");
    const play = dialog.querySelector("[data-intro-play]");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const previousFocus = document.activeElement;
    let loadingTimer;
    let started = false;
    let staticTimer;

    skip.textContent = t("skipIntroNow");
    sound.textContent = t("enableIntroSound");
    play.textContent = t("playIntro");
    sound.hidden = reduced;
    dialog.showModal();

    function finish() {
      if (dialog.open) dialog.close();
    }

    function begin() {
      play.hidden = true;
      void video.play().catch(() => {
        if (dialog.open) play.hidden = false;
      });
    }

    skip.addEventListener("click", finish);
    dialog.addEventListener("cancel", event => {
      event.preventDefault();
      finish();
    });
    dialog.addEventListener("close", () => {
      clearTimeout(loadingTimer);
      clearTimeout(staticTimer);
      dialog.removeAttribute("data-scarab-playing");
      video.pause();
      if (video.hasAttribute("src")) {
        video.removeAttribute("src");
        video.load();
      }
      if (previousFocus && previousFocus !== document.body && previousFocus.isConnected) {
        previousFocus.focus({ preventScroll: true });
      } else {
        $("view").focus({ preventScroll: true });
      }
    }, { once: true });

    if (reduced) {
      loadingTimer = setTimeout(finish, 850);
      return;
    }

    video.addEventListener("playing", () => {
      started = true;
      dialog.setAttribute("data-scarab-playing", "");
      clearTimeout(loadingTimer);
    }, { once: true });
    video.addEventListener("ended", finish, { once: true });
    video.addEventListener("error", () => {
      dialog.removeAttribute("data-scarab-playing");
      if (dialog.open) staticTimer = setTimeout(finish, 850);
    }, { once: true });
    play.addEventListener("click", begin);
    sound.addEventListener("click", () => {
      video.muted = !video.muted;
      sound.setAttribute("aria-pressed", String(!video.muted));
      sound.textContent = t(video.muted ? "enableIntroSound" : "disableIntroSound");
      if (video.paused) begin();
    });
    video.muted = true;
    video.src = companionAssetRoot + "media/intro-scarab.webm";
    loadingTimer = setTimeout(() => {
      if (!started && play.hidden && dialog.open) dialog.close();
    }, 5000);
    begin();
  }

  return { show };
})();
