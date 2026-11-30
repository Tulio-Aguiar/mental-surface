// ── Mental Surface — Hand Tracker ────────────────────────────────────────────
// Módulo isolado. Inicializa MediaPipe Hands, publica estado em window.HandState.
// Não toca em nenhuma lógica Three.js existente.
//
// window.HandState = {
//   active: bool,          // câmera autorizada e rastreamento rodando
//   pointer: {x, y} | null,  // posição normalizada [-1,1] do indicador direito
//   pinching: bool,        // pinça direita (indicador + polegar)
//   leftHand: landmarks[] | null,  // 21 landmarks da mão esquerda (raw, normalizados 0-1)
//   rightHand: landmarks[] | null, // 21 landmarks da mão direita
//   zoomDelta: number,     // variação de distância entre mãos (para zoom)
// }

window.HandState = {
  active: false,
  pointer: null,
  pinching: false,
  leftHand: null,
  rightHand: null,
  zoomDelta: 0,
};

(function initHandTracker() {
  // ── Elementos DOM ──────────────────────────────────────────────────────────
  const video = document.createElement("video");
  video.style.cssText =
    "position:fixed;bottom:1rem;left:1rem;width:160px;height:90px;" +
    "z-index:300;border:1px solid rgba(200,169,110,0.2);border-radius:4px;" +
    "opacity:0.5;transition:opacity 0.3s;object-fit:cover;transform:scaleX(-1);";
  video.setAttribute("playsinline", "");
  video.muted = true;
  document.body.appendChild(video);

  // Botão para ativar/desativar
  const toggleBtn = document.createElement("button");
  toggleBtn.textContent = "☽ mãos";
  toggleBtn.style.cssText =
    "position:fixed;bottom:1rem;left:1rem;z-index:400;" +
    "background:rgba(8,8,16,0.85);border:1px solid rgba(200,169,110,0.3);" +
    "color:rgba(200,169,110,0.6);font-family:Inconsolata,monospace;" +
    "font-size:0.5rem;letter-spacing:0.25em;text-transform:uppercase;" +
    "padding:0.4rem 0.8rem;cursor:pointer;transition:all 0.2s;";
  toggleBtn.addEventListener("mouseenter", () => {
    toggleBtn.style.borderColor = "rgba(200,169,110,0.8)";
    toggleBtn.style.color = "rgba(200,169,110,1)";
  });
  toggleBtn.addEventListener("mouseleave", () => {
    toggleBtn.style.borderColor = "rgba(200,169,110,0.3)";
    toggleBtn.style.color = "rgba(200,169,110,0.6)";
  });
  document.body.appendChild(toggleBtn);

  let handsInstance = null;
  let cameraStream = null;
  let animFrame = null;
  let prevHandDist = null;
  let trackerActive = false;

  // ── Tradução de landmarks → HandState ─────────────────────────────────────
  function processResults(results) {
    window.HandState.leftHand = null;
    window.HandState.rightHand = null;
    window.HandState.pointer = null;
    window.HandState.pinching = false;
    window.HandState.zoomDelta = 0;

    if (!results.multiHandLandmarks || results.multiHandLandmarks.length === 0) {
      prevHandDist = null;
      return;
    }

    results.multiHandLandmarks.forEach((landmarks, i) => {
      // MediaPipe retorna "Left"/"Right" do ponto de vista da câmera (espelhado)
      const label = results.multiHandedness[i].label;
      // Como espelhamos o vídeo, inverte o label para perspectiva do usuário
      if (label === "Right") window.HandState.leftHand = landmarks;
      else window.HandState.rightHand = landmarks;
    });

    // Pointer: ponta do indicador direito (landmark 8), convertido para NDC [-1,1]
    if (window.HandState.rightHand) {
      const tip = window.HandState.rightHand[8]; // INDEX_FINGER_TIP
      // landmarks são normalizados 0→1 no espaço do vídeo (já espelhado no canvas)
      window.HandState.pointer = {
        x: -(tip.x * 2 - 1), // inverte X por conta do espelho
        y: -(tip.y * 2 - 1),
      };

      // Pinça: distância euclidiana entre indicador (8) e polegar (4)
      const thumb = window.HandState.rightHand[4];
      const dx = tip.x - thumb.x;
      const dy = tip.y - thumb.y;
      const dist = Math.sqrt(dx * dx + dy * dy);
      window.HandState.pinching = dist < 0.045;
    }

    // Zoom: distância entre centróides das duas mãos
    if (window.HandState.leftHand && window.HandState.rightHand) {
      const lWrist = window.HandState.leftHand[0];
      const rWrist = window.HandState.rightHand[0];
      const dx = lWrist.x - rWrist.x;
      const dy = lWrist.y - rWrist.y;
      const d = Math.sqrt(dx * dx + dy * dy);
      if (prevHandDist !== null) {
        window.HandState.zoomDelta = (d - prevHandDist) * 40; // escala para unidades de scroll
      }
      prevHandDist = d;
    } else {
      prevHandDist = null;
    }
  }

  // ── Loop de câmera ─────────────────────────────────────────────────────────
  function cameraLoop() {
    if (!trackerActive) return;
    if (video.readyState >= 2 && handsInstance) {
      handsInstance.send({ image: video }).catch(() => {});
    }
    animFrame = requestAnimationFrame(cameraLoop);
  }

  // ── Inicialização do MediaPipe ─────────────────────────────────────────────
  async function startTracker() {
    if (!window.Hands) {
      console.warn("[HandTracker] MediaPipe Hands não carregado ainda.");
      return;
    }

    handsInstance = new window.Hands({
      locateFile: (file) =>
        `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`,
    });

    handsInstance.setOptions({
      maxNumHands: 2,
      modelComplexity: 1,
      minDetectionConfidence: 0.7,
      minTrackingConfidence: 0.6,
    });

    handsInstance.onResults(processResults);

    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 360, facingMode: "user" },
      });
      video.srcObject = cameraStream;
      await video.play();

      trackerActive = true;
      window.HandState.active = true;
      video.style.display = "block";
      toggleBtn.textContent = "✕ mãos";
      toggleBtn.style.borderColor = "rgba(200,169,110,0.7)";
      toggleBtn.style.color = "rgba(200,169,110,1)";

      cameraLoop();
    } catch (err) {
      console.warn("[HandTracker] Câmera negada ou indisponível:", err.message);
      toggleBtn.textContent = "☽ mãos (negado)";
    }
  }

  function stopTracker() {
    trackerActive = false;
    window.HandState.active = false;
    window.HandState.pointer = null;
    window.HandState.pinching = false;
    window.HandState.leftHand = null;
    window.HandState.rightHand = null;

    if (animFrame) cancelAnimationFrame(animFrame);
    if (cameraStream) {
      cameraStream.getTracks().forEach((t) => t.stop());
      cameraStream = null;
    }
    video.style.display = "none";
    toggleBtn.textContent = "☽ mãos";
    toggleBtn.style.borderColor = "rgba(200,169,110,0.3)";
    toggleBtn.style.color = "rgba(200,169,110,0.6)";
  }

  // ── Toggle ─────────────────────────────────────────────────────────────────
  toggleBtn.addEventListener("click", () => {
    if (trackerActive) {
      stopTracker();
    } else {
      startTracker();
    }
  });

  // Esconde o vídeo inicialmente
  video.style.display = "none";
})();
