/* The invitation stays in the host browser. Nayuki's bundled encoder runs locally. */
const DeviceQR = (() => {
  const quietZone = 4;

  function render(address, { lang } = {}) {
    if (!address || typeof qrcodegen === "undefined") return "";
    const code = qrcodegen.QrCode.encodeText(address, qrcodegen.QrCode.Ecc.MEDIUM);
    const fullSize = code.size + 2 * quietZone;
    const modules = [];
    for (let y = 0; y < code.size; y++) {
      for (let x = 0; x < code.size; x++) {
        if (code.getModule(x, y)) modules.push(`M${x + quietZone} ${y + quietZone}h1v1h-1z`);
      }
    }
    const en = lang === "en";
    const title = en ? "Pairing QR code" : "QR Code de pareamento";
    const instruction = en ? "Connect your phone to the same Wi-Fi and scan with its camera."
      : "Conecte o celular ao mesmo Wi-Fi e escaneie com a câmera.";
    const pixels = fullSize * 5;
    return `<figure class="device-qr"><svg viewBox="0 0 ${fullSize} ${fullSize}" width="${pixels}" height="${pixels}"
      xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${title}" shape-rendering="crispEdges">
      <rect width="${fullSize}" height="${fullSize}" fill="#fff"/>
      <path fill="#000" d="${modules.join("")}"/>
      </svg><figcaption>${instruction}</figcaption></figure>`;
  }

  return { render };
})();
