(() => {
  "use strict";

  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let active;

  function reset() {
    active?.querySelector(".card-tilt-surface")?.classList.remove("is-tilted");
    active = null;
  }

  document.addEventListener("pointermove", event => {
    if (event.pointerType !== "mouse" || reducedMotion.matches) return;
    const area = event.target.closest("[data-card-tilt]");
    if (area !== active) reset();
    if (!area) return;
    const surface = area.querySelector(".card-tilt-surface");
    if (!surface || surface.querySelector(".booster-flip")?.getAnimations().some(animation => animation.playState === "running")) return;

    const {left, top, width, height} = area.getBoundingClientRect();
    const x = (event.clientX - left) / width;
    const y = (event.clientY - top) / height;
    surface.style.setProperty("--tilt-x", `${(0.5 - y) * 20}deg`);
    surface.style.setProperty("--tilt-y", `${(x - 0.5) * 24}deg`);
    surface.style.setProperty("--shine-x", `${x * 100}%`);
    surface.style.setProperty("--shine-y", `${y * 100}%`);
    surface.classList.add("is-tilted");
    active = area;
  });

  document.addEventListener("pointerout", event => {
    if (active?.contains(event.target) && !active.contains(event.relatedTarget)) reset();
  });
  window.addEventListener("blur", reset);
  reducedMotion.addEventListener("change", reset);
})();
