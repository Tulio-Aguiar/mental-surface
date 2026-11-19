// ── Mental Surface — Hand Input Patch ────────────────────────────────────────
// Adicionar ao FINAL do main.js existente.
// Lê window.HandState a cada frame e alimenta o raycaster e a câmera,
// em paralelo ao mouse. Nenhuma linha do código original é alterada.

(function initHandInput() {
  // Estado interno do módulo
  let prevPinching = false;
  let handDragActive = false;
  let handDragStartTheta = 0;
  let handDragStartPhi = 0;
  let handDragOrigin = null; // {x, y} em NDC quando o drag começou
  let pinchCooldown = 0;     // ms — evita cliques duplos

  // Vetor Three.js reutilizável para o raycaster das mãos
  const handMouse = new THREE.Vector2();

  function tickHandInput() {
    requestAnimationFrame(tickHandInput);

    const hs = window.HandState;
    if (!hs || !hs.active) return;

    // ── Pointer / Hover ─────────────────────────────────────────────────────
    if (hs.pointer && !resizingPanel) {
      handMouse.x = hs.pointer.x;
      handMouse.y = hs.pointer.y;

      raycaster.setFromCamera(handMouse, camera);
      const hits = raycaster.intersectObjects(nodesMesh.filter((m) => m.visible));
      if (hits.length > 0) {
        hoveredNode = hits[0].object;
        const d = hoveredNode.userData;
        // Converte NDC de volta para pixels para posicionar o tooltip
        const px = ((hs.pointer.x + 1) / 2) * innerWidth;
        const py = ((-hs.pointer.y + 1) / 2) * innerHeight;
        document.getElementById("tt-title").textContent = d.title;
        document.getElementById("tt-meta").textContent = d.connections + " conexões";
        document.getElementById("tooltip").style.left = px + "px";
        document.getElementById("tooltip").style.top = py + "px";
        document.getElementById("tooltip").classList.add("visible");
      } else {
        // Só limpa o hover se o mouse também não está sobre um nó
        // (para não conflitar quando ambos estão ativos)
        if (!hoveredNode || !isMouseHovering()) {
          hoveredNode = null;
          document.getElementById("tooltip").classList.remove("visible");
        }
      }
    }

    // ── Pinça → Clique ──────────────────────────────────────────────────────
    const justPinched = hs.pinching && !prevPinching;
    if (justPinched && pinchCooldown <= 0) {
      if (hoveredNode) {
        openPanel(hoveredNode);
      } else {
        closePanel();
      }
      pinchCooldown = 600; // ms de cooldown após um clique
    }
    prevPinching = hs.pinching;
    if (pinchCooldown > 0) pinchCooldown -= 16; // ~1 frame a 60fps

    // ── Mão esquerda → Drag orbital ─────────────────────────────────────────
    // Usa a posição do pulso esquerdo (landmark 0) para rotacionar a câmera.
    // Começa o drag quando a mão esquerda aparece, termina quando some.
    if (hs.leftHand && !panelOpen) {
      const wrist = hs.leftHand[0];
      // Converte para NDC
      const nx = -(wrist.x * 2 - 1);
      const ny = -(wrist.y * 2 - 1);

      if (!handDragActive) {
        // Inicia o drag — registra origem
        handDragActive = true;
        handDragOrigin = { x: nx, y: ny };
        handDragStartTheta = targetSpherical.theta;
        handDragStartPhi = targetSpherical.phi;
      } else {
        // Continua o drag — calcula delta desde a origem
        const dx = nx - handDragOrigin.x;
        const dy = ny - handDragOrigin.y;
        targetSpherical.theta = handDragStartTheta - dx * 3.5;
        targetSpherical.phi = Math.max(
          0.2,
          Math.min(Math.PI - 0.2, handDragStartPhi + dy * 2.5)
        );
      }
    } else {
      handDragActive = false;
      handDragOrigin = null;
    }

    // ── Zoom por distância entre mãos ────────────────────────────────────────
    if (hs.zoomDelta !== 0) {
      targetSpherical.radius = Math.max(
        4,
        Math.min(35, targetSpherical.radius - hs.zoomDelta * 0.3)
      );
    }
  }

  // Verifica se o mouse (não as mãos) está sobre um nó — evita conflito de hover
  function isMouseHovering() {
    if (!mouse) return false;
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(nodesMesh.filter((m) => m.visible));
    return hits.length > 0;
  }

  tickHandInput();
})();
