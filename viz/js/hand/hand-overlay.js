// ── Mental Surface — Hand Overlay ────────────────────────────────────────────
// Canvas overlay que renderiza os efeitos visuais das mãos sobre o Three.js.
// Lê window.HandState a cada frame. Completamente independente do main.js.

(function initHandOverlay() {
  const canvas = document.createElement("canvas");
  canvas.style.cssText =
    "position:fixed;inset:0;z-index:10;pointer-events:none;";
  document.body.appendChild(canvas);

  const ctx = canvas.getContext("2d");

  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  // Conexões anatômicas da mão MediaPipe (21 landmarks)
  const CONNECTIONS = [
    [0, 1], [1, 2], [2, 3], [3, 4],       // polegar
    [0, 5], [5, 6], [6, 7], [7, 8],       // indicador
    [5, 9], [9, 10], [10, 11], [11, 12],  // médio
    [9, 13], [13, 14], [14, 15], [15, 16],// anelar
    [13, 17], [17, 18], [18, 19], [19, 20],// mínimo
    [0, 17],                               // palma
  ];

  // Pontas dos dedos (para as strings cat's cradle)
  const FINGERTIPS = [4, 8, 12, 16, 20];

  function lm(landmarks, i, w, h) {
    // landmarks são normalizados 0→1; espelha X para coincidir com a imagem espelhada
    return {
      x: (1 - landmarks[i].x) * w,
      y: landmarks[i].y * h,
    };
  }

  function drawHand(landmarks, color, w, h) {
    if (!landmarks) return;

    // Conexões anatômicas — glow suave
    ctx.save();
    ctx.shadowBlur = 8;
    ctx.shadowColor = color;
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2;
    ctx.globalAlpha = 0.45;
    CONNECTIONS.forEach(([a, b]) => {
      const pa = lm(landmarks, a, w, h);
      const pb = lm(landmarks, b, w, h);
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pb.x, pb.y);
      ctx.stroke();
    });
    ctx.restore();

    // Joints — pontos luminosos
    landmarks.forEach((_, i) => {
      const p = lm(landmarks, i, w, h);
      const isTip = FINGERTIPS.includes(i);
      const r = isTip ? 4 : 2.5;

      ctx.save();
      ctx.shadowBlur = isTip ? 16 : 8;
      ctx.shadowColor = color;
      ctx.fillStyle = isTip ? "#ffffff" : color;
      ctx.globalAlpha = isTip ? 0.9 : 0.6;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    });
  }

  function drawStrings(leftLandmarks, rightLandmarks, w, h) {
    if (!leftLandmarks || !rightLandmarks) return;

    const leftTips = FINGERTIPS.map((i) => lm(leftLandmarks, i, w, h));
    const rightTips = FINGERTIPS.map((i) => lm(rightLandmarks, i, w, h));

    // Distância média entre palmas — controla cor/espessura das strings
    const lWrist = lm(leftLandmarks, 0, w, h);
    const rWrist = lm(rightLandmarks, 0, w, h);
    const dist = Math.sqrt(
      (lWrist.x - rWrist.x) ** 2 + (lWrist.y - rWrist.y) ** 2
    );
    const maxDist = w * 0.6;
    const t = Math.min(dist / maxDist, 1); // 0 = mãos juntas, 1 = mãos separadas

    // Gradiente de cor: cyan (juntas) → magenta → amarelo (separadas)
    const r = Math.round(t < 0.5 ? t * 2 * 255 : 255);
    const g = Math.round(t < 0.5 ? 255 * (1 - t * 2) : 255 * (t - 0.5) * 2);
    const b = Math.round(t < 0.5 ? 255 : 255 * (1 - (t - 0.5) * 2));
    const stringColor = `rgb(${r},${g},${b})`;
    const thickness = Math.max(0.5, 2.5 - t * 1.5);

    leftTips.forEach((lp, i) => {
      const rp = rightTips[i];

      // String principal
      ctx.save();
      ctx.shadowBlur = 18;
      ctx.shadowColor = stringColor;
      ctx.strokeStyle = stringColor;
      ctx.lineWidth = thickness;
      ctx.globalAlpha = 0.7;

      // Curva elástica leve via quadraticCurveTo com ponto de controle deslocado
      const mx = (lp.x + rp.x) / 2;
      const my = (lp.y + rp.y) / 2 + t * 20; // sag proporcional à distância
      ctx.beginPath();
      ctx.moveTo(lp.x, lp.y);
      ctx.quadraticCurveTo(mx, my, rp.x, rp.y);
      ctx.stroke();
      ctx.restore();

      // Partículas na junção quando as mãos estão próximas (pinça cruzada)
      if (t < 0.08) {
        for (let p = 0; p < 6; p++) {
          const angle = Math.random() * Math.PI * 2;
          const rad = Math.random() * 18;
          ctx.save();
          ctx.globalAlpha = Math.random() * 0.8;
          ctx.fillStyle = stringColor;
          ctx.shadowBlur = 12;
          ctx.shadowColor = stringColor;
          ctx.beginPath();
          ctx.arc(mx + Math.cos(angle) * rad, my + Math.sin(angle) * rad, 1.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        }
      }
    });
  }

  // Indicador de pinça — círculo pulsante na ponta do indicador direito
  function drawPinchIndicator(landmarks, w, h) {
    if (!landmarks || !window.HandState.pinching) return;
    const tip = lm(landmarks, 8, w, h);
    const pulse = 0.5 + 0.5 * Math.sin(Date.now() * 0.012);

    ctx.save();
    ctx.shadowBlur = 25;
    ctx.shadowColor = "rgba(200,169,110,1)";
    ctx.strokeStyle = "rgba(200,169,110,0.9)";
    ctx.lineWidth = 1.5;
    ctx.globalAlpha = 0.6 + 0.4 * pulse;
    ctx.beginPath();
    ctx.arc(tip.x, tip.y, 12 + pulse * 6, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // ── Loop de renderização ───────────────────────────────────────────────────
  function drawFrame() {
    requestAnimationFrame(drawFrame);

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!window.HandState || !window.HandState.active) return;

    const w = canvas.width;
    const h = canvas.height;

    const left = window.HandState.leftHand;
    const right = window.HandState.rightHand;

    // Mão esquerda — ciano
    drawHand(left, "rgba(0, 220, 255, 0.85)", w, h);
    // Mão direita — magenta
    drawHand(right, "rgba(255, 50, 200, 0.85)", w, h);
    // Strings entre as pontas dos dedos
    drawStrings(left, right, w, h);
    // Indicador de pinça
    drawPinchIndicator(right, w, h);
  }

  drawFrame();
})();
