// ── Constants ────────────────────────────────────────────────────────────────
const COLOR_MAP = {
  default: { r: 0.91, g: 0.83, b: 0.69 },
  blue: { r: 0.48, g: 0.7, b: 0.83 },
  green: { r: 0.49, g: 0.79, b: 0.6 },
  red: { r: 0.83, g: 0.48, b: 0.48 },
};
const COLOR_LABELS = {
  default: "padrão",
  blue: "entrada comum",
  green: "revisitar",
  red: "pensamento importante",
};

// Chave única das classificações de cor (compartilhada entre os corpos, por arquivo).
// Mantém o valor histórico "ms_personal_brain_colors".
const COLORS_KEY = "ms_personal_brain_colors";

// ── State ────────────────────────────────────────────────────────────────────
let nodeScales = [];
let NODES = [],
  EDGES = [];
let activeCorpus = "personal_brain";
let scene, camera, renderer, raycaster, mouse;
let nodesMesh = [],
  edgesLine;
let currentTopo = "distributed";
let searchQuery = "";
let activeFilters = new Set(["default", "blue", "green", "red"]);

// map interaction
let isDragging = false;
let mouseMovedAfterDown = false;
let prevMouse = { x: 0, y: 0 };
let spherical = { theta: 0, phi: Math.PI / 2.5, radius: 18 };
let targetSpherical = { theta: 0, phi: Math.PI / 2.5, radius: 18 };
let hoveredNode = null,
  selectedNode = null,
  panelOpen = false;

// panel resize
let resizingPanel = false;
let resizeStartX = 0;
let resizeStartW = 0;

// ── Export colors ─────────────────────────────────────────────────────────────
function exportColors() {
  const payload = NODES.map((n) => ({
    arquivo: n.arquivo,
    cor: n.cor || "default",
  }));
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "colors.json";
  a.click();
  URL.revokeObjectURL(url);
}

document.getElementById("save-colors").addEventListener("click", exportColors);

// ── Data loading ──────────────────────────────────────────────────────────────
async function loadData(corpus) {
  activeCorpus = corpus;
  const base = `data/${corpus}`;
  try {
    const [nr, er] = await Promise.all([
      fetch(`${base}/nodes.json`),
      fetch(`${base}/edges.json`),
    ]);
    NODES = await nr.json();
    EDGES = await er.json();
  } catch {
    console.error(`Falha ao carregar ${base}/nodes.json e edges.json`);
    alert(`Não foi possível carregar os dados de "${corpus}". Abra a visualização por um servidor local (ex.: python -m http.server dentro de viz/).`);
    return false;
  }
  document.getElementById("stat-nodes").textContent = NODES.length;
  document.getElementById("stat-edges").textContent = EDGES.length;
  document.getElementById("loading").classList.add("hidden");
  await migrarCoresSalvas();
  loadColorsFromStorage();
  return true;
}

// ── LocalStorage ──────────────────────────────────────────────────────────────
// Migração única (2026-11-19): as cores salvas usam nomes antigos de arquivo; data/renomeacoes.json
// (gerado por pipeline/gerar_renomeacoes.py) mapeia antigo -> novo. Só traduz chaves presentes no mapa.
// Qualquer falha deixa o localStorage como está e avisa no console; nada é apagado.
const MIGRACAO_CORES_FLAG = "ms_colors_migrated_2026-11-19";

async function migrarCoresSalvas() {
  try {
    const saved = localStorage.getItem(COLORS_KEY);
    if (!saved || localStorage.getItem(MIGRACAO_CORES_FLAG)) return;
    const resp = await fetch("data/renomeacoes.json");
    if (!resp.ok) throw new Error(`HTTP ${resp.status} ao ler data/renomeacoes.json`);
    const mapa = await resp.json();
    const colors = JSON.parse(saved);
    if (!Array.isArray(colors) || mapa === null || typeof mapa !== "object") {
      throw new Error("formato inesperado em cores salvas ou no mapa de renomeações");
    }
    const traduzidas = colors.map((c) =>
      Object.hasOwn(mapa, c.arquivo) ? { ...c, arquivo: mapa[c.arquivo] } : c,
    );
    localStorage.setItem(`${COLORS_KEY}_pre_migracao`, saved);
    localStorage.setItem(COLORS_KEY, JSON.stringify(traduzidas));
    localStorage.setItem(MIGRACAO_CORES_FLAG, "1");
  } catch (e) {
    console.warn("Migração de cores não aplicada (nada foi alterado):", e);
  }
}

function loadColorsFromStorage() {
  const saved = localStorage.getItem(COLORS_KEY);
  if (!saved) return;
  try {
    const colors = JSON.parse(saved);
    if (!Array.isArray(colors)) throw new Error("as cores salvas não são uma lista");
    colors.forEach(({ arquivo, cor }) => {
      const node = NODES.find((n) => n.arquivo === arquivo);
      if (node) node.cor = cor;
    });
  } catch (e) {
    // Cores vazias; o valor salvo não é apagado (e é copiado antes que um novo salvamento o sobrescreva).
    console.warn("Cores salvas ilegíveis; seguindo sem cores:", e);
    if (!localStorage.getItem(`${COLORS_KEY}_corrompido`)) {
      localStorage.setItem(`${COLORS_KEY}_corrompido`, saved);
    }
  }
}

function saveColorsToStorage() {
  const payload = NODES.map((n) => ({
    arquivo: n.arquivo,
    cor: n.cor || "default",
  }));
  localStorage.setItem(COLORS_KEY, JSON.stringify(payload));
}

function saveSessionToStorage() {
  localStorage.setItem(
    "ms_session",
    JSON.stringify({
      topo: currentTopo,
      corpus: activeCorpus,
      bodyOpen: document.getElementById("hud").classList.contains("visible"),
    }),
  );
}

function loadSessionFromStorage() {
  const saved = localStorage.getItem("ms_session");
  if (!saved) return;
  const { topo, corpus, bodyOpen } = JSON.parse(saved);
  if (bodyOpen && corpus) {
    currentTopo = topo || "distributed";
    enterCorpus(corpus);
  }
}

// ── Three.js init ─────────────────────────────────────────────────────────────
function initThree() {
  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x080810, 0.016);

  camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 200);
  updateCamera();

  renderer = new THREE.WebGLRenderer({
    canvas: document.getElementById("canvas"),
    antialias: true,
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.setClearColor(0x080810, 1);

  raycaster = new THREE.Raycaster();
  mouse = new THREE.Vector2();
  scene.add(new THREE.AmbientLight(0xffffff, 0.1));

  window.addEventListener("resize", () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });

  const cv = document.getElementById("canvas");
  cv.addEventListener("mousedown", (e) => {
    if (resizingPanel) return;
    isDragging = true;
    mouseMovedAfterDown = false;
    prevMouse = { x: e.clientX, y: e.clientY };
  });
  cv.addEventListener("click", onCanvasClick);

  document.addEventListener("mouseup", () => {
    isDragging = false;
  });
  document.addEventListener("mousemove", onMouseMove);

  document.addEventListener(
    "wheel",
    (e) => {
      if (document.getElementById("panel").contains(e.target)) return;
      targetSpherical.radius = Math.max(
        4,
        Math.min(35, targetSpherical.radius + e.deltaY * 0.02),
      );
    },
    { passive: true },
  );
}

// ── Topology positions ────────────────────────────────────────────────────────
function getPositions(topo) {
  if (topo === "distributed") {
    const xs = NODES.map((n) => n.x);
    const ys = NODES.map((n) => n.y);
    const zs = NODES.map((n) => n.z);
    const cx = (Math.max(...xs) + Math.min(...xs)) / 2;
    const cy = (Math.max(...ys) + Math.min(...ys)) / 2;
    const cz = (Math.max(...zs) + Math.min(...zs)) / 2;
    const maxR =
      Math.max(
        ...NODES.map((n) =>
          Math.sqrt((n.x - cx) ** 2 + (n.y - cy) ** 2 + (n.z - cz) ** 2),
        ),
      ) || 1;
    return NODES.map(
      (n) =>
        new THREE.Vector3(
          ((n.x - cx) / maxR) * 8,
          ((n.y - cy) / maxR) * 8,
          ((n.z - cz) / maxR) * 8,
        ),
    );
  }
  if (topo === "decentralized") {
    const n = NODES.length,
      g = Math.PI * (3 - Math.sqrt(5)),
      r = 7;
    return NODES.map((_, i) => {
      const y = 1 - (i / (n - 1)) * 2;
      const rr = Math.sqrt(1 - y * y);
      const t = g * i;
      return new THREE.Vector3(
        Math.cos(t) * rr * r,
        y * r,
        Math.sin(t) * rr * r,
      );
    });
  }
  // centralized
  const n = NODES.length - 1,
    g = Math.PI * (3 - Math.sqrt(5)),
    r = 7;
  const pos = [new THREE.Vector3(0, 0, 0)];
  for (let i = 0; i < n; i++) {
    const y = 1 - (i / Math.max(n - 1, 1)) * 2;
    const rr = Math.sqrt(Math.max(0, 1 - y * y));
    const t = g * i;
    pos.push(
      new THREE.Vector3(
        Math.cos(t) * rr * r * 0.9,
        y * r * 0.9,
        Math.sin(t) * rr * r * 0.9,
      ),
    );
  }
  return pos;
}

// ── Scene build ───────────────────────────────────────────────────────────────
function nodeVisible(mesh) {
  const cor = mesh.userData.cor || "default";
  if (!activeFilters.has(cor)) return false;
  if (!searchQuery) return true;
  const q = searchQuery.toLowerCase();
  const regex = new RegExp(
    `\\b${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`,
    "i",
  );
  return (
    regex.test(mesh.userData.title || "") ||
    regex.test(mesh.userData.content || "")
  );
}

function buildScene(topo) {
  nodesMesh.forEach((m) => scene.remove(m));
  nodesMesh = [];
  nodeScales = [];
  if (edgesLine) scene.remove(edgesLine);

  const positions = getPositions(topo);
  const connCount = new Array(NODES.length).fill(0);
  EDGES.forEach((e) => {
    connCount[e.source]++;
    connCount[e.target]++;
  });
  const maxConn = Math.max(...connCount) || 1;

  NODES.forEach((node, i) => {
    const t = connCount[i] / maxConn;
    const size = 0.06 + t * 0.12;
    const geo = new THREE.SphereGeometry(size, 10, 10);
    const cor = node.cor || "default";
    const c = COLOR_MAP[cor] || COLOR_MAP.default;
    const mat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(c.r, c.g, c.b),
      transparent: true,
      opacity: 0.75 + t * 0.25,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.copy(positions[i]);
    mesh.userData = {
      index: i,
      title: node.titulo,
      content: node.conteudo || "",
      connections: connCount[i],
      cor,
    };
    scene.add(mesh);
    nodesMesh.push(mesh);
    nodeScales.push(1.0);
  });

  rebuildEdges(positions);
  rebuildEdgesCuradas(positions);
  updateVisibility();
  document.getElementById("stat-topo").textContent = topo;
  document
    .querySelectorAll(".topo-btn")
    .forEach((b) => b.classList.toggle("active", b.dataset.topo === topo));
}

function rebuildEdges(positions) {
  if (edgesLine) scene.remove(edgesLine);
  const verts = [],
    cols = [];
  EDGES.forEach((e) => {
    const p1 = positions ? positions[e.source] : nodesMesh[e.source].position;
    const p2 = positions ? positions[e.target] : nodesMesh[e.target].position;
    verts.push(p1.x, p1.y, p1.z, p2.x, p2.y, p2.z);
    if (e.curado) {
      cols.push(0.0, 1.0, 0.95, 0.9, 0.0, 1.0, 0.95, 0.9);
    } else {
      const a = e.weight * 0.22;
      cols.push(0.7, 0.63, 0.47, a, 0.7, 0.63, 0.47, a);
    }
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(cols, 4));
  edgesLine = new THREE.LineSegments(
    geo,
    new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.2,
    }),
  );
  scene.add(edgesLine);
}

function updateVisibility() {
  nodesMesh.forEach((mesh) => {
    mesh.visible = nodeVisible(mesh);
  });
}

// ── Topology transition ───────────────────────────────────────────────────────
function transitionTo(topo) {
  if (topo === currentTopo) return;
  currentTopo = topo;
  const oldPos = nodesMesh.map((m) => m.position.clone());
  const newPos = getPositions(topo);
  const dur = 1200,
    start = performance.now();
  function tick(now) {
    const t = Math.min((now - start) / dur, 1);
    const e = t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
    nodesMesh.forEach((m, i) =>
      m.position.lerpVectors(oldPos[i], newPos[i], e),
    );
    rebuildEdges(null);
    rebuildEdgesCuradas(null);
    if (t < 1) {
      requestAnimationFrame(tick);
    } else {
      document.getElementById("stat-topo").textContent = topo;
      document
        .querySelectorAll(".topo-btn")
        .forEach((b) => b.classList.toggle("active", b.dataset.topo === topo));
    }
  }
  requestAnimationFrame(tick);
}

// ── Camera ────────────────────────────────────────────────────────────────────
function updateCamera() {
  const { theta, phi, radius } = spherical;
  camera.position.set(
    radius * Math.sin(phi) * Math.cos(theta),
    radius * Math.cos(phi),
    radius * Math.sin(phi) * Math.sin(theta),
  );
  camera.lookAt(0, 0, 0);
}

// ── Map mouse events ──────────────────────────────────────────────────────────

let raycastScheduled = false;
let latestMouse = { x: 0, y: 0 };

function onMouseMove(e) {
  if (resizingPanel) return;

  mouse.x = (e.clientX / innerWidth) * 2 - 1;
  mouse.y = (e.clientY / innerHeight) * -2 + 1;
  latestMouse = { x: e.clientX, y: e.clientY };

  if (isDragging) {
    mouseMovedAfterDown = true;
    const dx = e.clientX - prevMouse.x;
    const dy = e.clientY - prevMouse.y;
    targetSpherical.theta -= dx * 0.008;
    targetSpherical.phi = Math.max(
      0.2,
      Math.min(Math.PI - 0.2, targetSpherical.phi - dy * 0.008),
    );
    prevMouse = { x: e.clientX, y: e.clientY };
    return;
  }

  if (!document.getElementById("hud").classList.contains("visible")) return;

  if (!raycastScheduled) {
    raycastScheduled = true;
    requestAnimationFrame(() => {
      raycastScheduled = false;
      raycaster.setFromCamera(mouse, camera);
      const hits = raycaster.intersectObjects(
        nodesMesh.filter((m) => m.visible),
      );
      if (hits.length > 0) {
        hoveredNode = hits[0].object;
        const d = hoveredNode.userData;
        document.getElementById("tt-title").textContent = d.title;
        document.getElementById("tt-meta").textContent =
          d.connections + " conexões";
        document.getElementById("tooltip").style.left = latestMouse.x + "px";
        document.getElementById("tooltip").style.top = latestMouse.y + "px";
        document.getElementById("tooltip").classList.add("visible");
        document.body.style.cursor = "pointer";
      } else {
        hoveredNode = null;
        document.getElementById("tooltip").classList.remove("visible");
        document.body.style.cursor = "crosshair";
      }
    });
  }
}

function onCanvasClick() {
  if (mouseMovedAfterDown) return;
  if (!hoveredNode) {
    closePanel();
    return;
  }
  openPanel(hoveredNode);
}

// ── Panel ─────────────────────────────────────────────────────────────────────
function openPanel(mesh) {
  selectedNode = mesh;
  const d = mesh.userData;
  document.getElementById("panel-title").textContent = d.title;
  document.getElementById("panel-meta").textContent =
    d.connections + " conexões semânticas";
  document.getElementById("panel-content").textContent =
    d.content || "(sem conteúdo)";
  const cor = NODES[d.index].cor || "default";
  document
    .querySelectorAll(".color-btn")
    .forEach((b) => b.classList.toggle("active", b.dataset.col === cor));
  document.getElementById("color-desc").textContent =
    COLOR_LABELS[cor] || "padrão";
  renderNeighbors(d.index);
  document.getElementById("panel").classList.add("open");
  panelOpen = true;
  highlightNeighbors(d.index);
}

function renderNeighbors(nodeIndex) {
  const container = document.getElementById("panel-neighbors");
  const neighbors = [];
  EDGES.forEach((e) => {
    if (e.source === nodeIndex)
      neighbors.push({ index: e.target, weight: e.weight });
    if (e.target === nodeIndex)
      neighbors.push({ index: e.source, weight: e.weight });
  });
  neighbors.sort((a, b) => b.weight - a.weight);
  const top = neighbors.slice(0, 5);
  if (top.length === 0) {
    container.innerHTML = "";
    return;
  }
  container.innerHTML =
    `<div class="neighbors-label">vizinhos semânticos</div>` +
    top
      .map((n) => {
        const node = NODES[n.index];
        const pct = Math.round(n.weight * 100);
        return `<div class="neighbor-item" data-index="${n.index}">
        <span class="neighbor-weight">${pct}%</span>
        <span class="neighbor-title">${node.titulo}</span>
      </div>`;
      })
      .join("");
  container.querySelectorAll(".neighbor-item").forEach((item) => {
    item.addEventListener("click", () => {
      const idx = parseInt(item.dataset.index);
      const mesh = nodesMesh[idx];
      if (mesh) {
        openPanel(mesh);
        document.querySelector(".panel-body").scrollTop = 0;
      }
    });
  });
}

function closePanel() {
  document.getElementById("panel").classList.remove("open");
  panelOpen = false;
  selectedNode = null;
  clearHighlight();
}

function highlightNeighbors(nodeIndex) {
  const neighbors = new Set();
  neighbors.add(nodeIndex);
  EDGES.forEach((e) => {
    if (e.source === nodeIndex) neighbors.add(e.target);
    if (e.target === nodeIndex) neighbors.add(e.source);
  });

  nodesMesh.forEach((mesh, i) => {
    if (neighbors.has(i)) {
      mesh.material.opacity = 1.0;
      mesh.material.color.setRGB(
        ...Object.values(COLOR_MAP[mesh.userData.cor] || COLOR_MAP.default),
      );
    } else {
      mesh.material.opacity = 0.08;
    }
  });

  if (edgesLine) scene.remove(edgesLine);
  const verts = [],
    cols = [];
  EDGES.forEach((e) => {
    const p1 = nodesMesh[e.source].position;
    const p2 = nodesMesh[e.target].position;
    verts.push(p1.x, p1.y, p1.z, p2.x, p2.y, p2.z);
    const isActive = e.source === nodeIndex || e.target === nodeIndex;
    if (e.curado && isActive) {
      cols.push(0.0, 1.0, 0.95, 1.0, 0.0, 1.0, 0.95, 1.0);
    } else if (e.curado) {
      cols.push(0.0, 1.0, 0.95, 0.5, 0.0, 1.0, 0.95, 0.5);
    } else {
      const a = isActive ? e.weight * 0.85 : 0.03;
      const r = isActive ? 0.85 : 0.4;
      const g = isActive ? 0.72 : 0.4;
      const b = isActive ? 0.42 : 0.4;
      cols.push(r, g, b, a, r, g, b, a);
    }
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(cols, 4));
  edgesLine = new THREE.LineSegments(
    geo,
    new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 1,
    }),
  );
  scene.add(edgesLine);
}

function clearHighlight() {
  const connCount = new Array(NODES.length).fill(0);
  EDGES.forEach((e) => {
    connCount[e.source]++;
    connCount[e.target]++;
  });
  const maxConn = Math.max(...connCount) || 1;

  nodesMesh.forEach((mesh, i) => {
    if (!mesh) return;
    const t = connCount[i] / maxConn;
    const cor = NODES[i] ? NODES[i].cor || "default" : "default";
    const c = COLOR_MAP[cor] || COLOR_MAP.default;
    mesh.material.color.setRGB(c.r, c.g, c.b);
    mesh.material.opacity = 0.75 + t * 0.25;
    mesh.visible = true;
  });

  const positions = getPositions(currentTopo);
  rebuildEdges(positions);
  rebuildEdgesCuradas(positions);
}

function rebuildEdgesCuradas(positions) {
  if (window.edgesLineCurada) scene.remove(window.edgesLineCurada);
  const verts = [];
  EDGES.forEach((e) => {
    if (!e.curado) return;
    const p1 = positions ? positions[e.source] : nodesMesh[e.source].position;
    const p2 = positions ? positions[e.target] : nodesMesh[e.target].position;
    verts.push(p1.x, p1.y, p1.z, p2.x, p2.y, p2.z);
  });
  if (verts.length === 0) return;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
  window.edgesLineCurada = new THREE.LineSegments(
    geo,
    new THREE.LineBasicMaterial({
      color: new THREE.Color(0.0, 1.0, 0.95),
      transparent: false,
      opacity: 1.0,
    }),
  );
  scene.add(window.edgesLineCurada);
}

document.getElementById("panel-close").addEventListener("click", closePanel);

document.querySelectorAll(".color-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (!selectedNode) return;
    const col = btn.dataset.col;
    const idx = selectedNode.userData.index;
    NODES[idx].cor = col;
    selectedNode.userData.cor = col;
    const c = COLOR_MAP[col] || COLOR_MAP.default;
    selectedNode.material.color.setRGB(c.r, c.g, c.b);
    document
      .querySelectorAll(".color-btn")
      .forEach((b) => b.classList.toggle("active", b.dataset.col === col));
    document.getElementById("color-desc").textContent =
      COLOR_LABELS[col] || "padrão";
    saveColorsToStorage();
  });
});

// ── Filter by color ───────────────────────────────────────────────────────────
let isolatedColor = null;

document.querySelectorAll(".legend-item[data-col]").forEach((item) => {
  item.addEventListener("click", () => {
    const col = item.dataset.col;
    if (isolatedColor === col) {
      isolatedColor = null;
      activeFilters = new Set(["default", "blue", "green", "red"]);
      document.querySelectorAll(".legend-item[data-col]").forEach((el) => {
        el.classList.remove("inactive");
      });
    } else {
      isolatedColor = col;
      activeFilters = new Set([col]);
      document.querySelectorAll(".legend-item[data-col]").forEach((el) => {
        el.classList.toggle("inactive", el.dataset.col !== col);
      });
    }
    updateVisibility();
  });
});

function updateSearchCount() {
  const el = document.getElementById("search-count");
  if (!searchQuery) {
    el.classList.remove("visible");
    return;
  }
  const count = nodesMesh.filter((m) => nodeVisible(m)).length;
  el.textContent = count;
  el.classList.add("visible");
}

// ── Search ────────────────────────────────────────────────────────────────────
document.getElementById("search-input").addEventListener("input", (e) => {
  searchQuery = e.target.value.trim();
  updateVisibility();
  updateSearchCount();
});
document.getElementById("search-clear").addEventListener("click", () => {
  document.getElementById("search-input").value = "";
  searchQuery = "";
  updateVisibility();
  updateSearchCount();
});
document
  .getElementById("search-input")
  .addEventListener("mousedown", (e) => e.stopPropagation());

// ── Panel resize ──────────────────────────────────────────────────────────────
const panelEl = document.getElementById("panel");
const handleEl = document.getElementById("panel-resize");

handleEl.addEventListener("mousedown", (e) => {
  if (!panelEl.classList.contains("open")) return;
  resizingPanel = true;
  resizeStartX = e.clientX;
  resizeStartW = panelEl.getBoundingClientRect().width;
  handleEl.classList.add("dragging");
  panelEl.style.transition = "none";
  document.body.style.cursor = "col-resize";
  document.body.style.userSelect = "none";
  e.preventDefault();
  e.stopPropagation();
});

window.addEventListener(
  "mousemove",
  (e) => {
    if (!resizingPanel) return;
    e.stopPropagation();
    const delta = resizeStartX - e.clientX;
    const newW = Math.min(
      Math.max(resizeStartW + delta, 320),
      window.innerWidth * 0.88,
    );
    panelEl.style.width = newW + "px";
    const scale = 1 + Math.max(0, (newW - 400) / 700);
    panelEl.style.setProperty(
      "--panel-font-scale",
      Math.min(scale, 1.5).toFixed(3),
    );
  },
  true,
);

window.addEventListener(
  "mouseup",
  () => {
    if (!resizingPanel) return;
    resizingPanel = false;
    isDragging = false;
    handleEl.classList.remove("dragging");
    panelEl.style.transition = "";
    document.body.style.cursor = "";
    document.body.style.userSelect = "";
  },
  true,
);

// ── Render loop ───────────────────────────────────────────────────────────────
function render() {
  requestAnimationFrame(render);
  spherical.theta += (targetSpherical.theta - spherical.theta) * 0.06;
  spherical.phi += (targetSpherical.phi - spherical.phi) * 0.06;
  spherical.radius += (targetSpherical.radius - spherical.radius) * 0.06;
  updateCamera();
  if (!isDragging && !panelOpen) targetSpherical.theta += 0.0003;
  const t = performance.now() * 0.001;
  nodesMesh.forEach((mesh, i) => {
    if (!mesh.visible) return;
    const pulse = 1 + Math.sin(t * 0.8 + i * 0.4) * 0.04;
    const target = mesh === hoveredNode || mesh === selectedNode ? 1.7 : pulse;
    nodeScales[i] =
      nodeScales[i] !== undefined
        ? nodeScales[i] + (target - nodeScales[i]) * 0.12
        : target;
    mesh.scale.setScalar(nodeScales[i]);
  });
  renderer.render(scene, camera);
}

// ── UI flow ───────────────────────────────────────────────────────────────────

const CORPUS_LABELS = {
  personal_brain: "Personal Brain",
  brain_with_claude: "Brain with Claude",
  psi_connections: "PsiConnections",
  brain_with_others: "Brain with Others",
};

async function enterCorpus(corpus) {
  document.getElementById("entry").classList.add("hidden");
  document.getElementById("loading").classList.remove("hidden");
  if (!(await loadData(corpus))) {
    document.getElementById("loading").classList.add("hidden");
    document.getElementById("entry").classList.remove("hidden");
    return;
  }
  document.getElementById("hud-corpus-name").textContent =
    CORPUS_LABELS[corpus] || corpus;
  setTimeout(() => {
    document.getElementById("hud").classList.add("visible");
    buildScene(currentTopo);
    saveSessionToStorage();
  }, 400);
}

document
  .getElementById("btn-personal")
  .addEventListener("click", () => enterCorpus("personal_brain"));
document
  .getElementById("btn-claude")
  .addEventListener("click", () => enterCorpus("brain_with_claude"));
document
  .getElementById("btn-others")
  .addEventListener("click", () => enterCorpus("brain_with_others"));
document
  .getElementById("btn-psi")
  .addEventListener("click", () => enterCorpus("psi_connections"));

document.getElementById("back-btn").addEventListener("click", () => {
  document.getElementById("hud").classList.remove("visible");
  closePanel();
  document.getElementById("tooltip").classList.remove("visible");
  localStorage.removeItem("ms_session");
  setTimeout(
    () => document.getElementById("entry").classList.remove("hidden"),
    200,
  );
});

document
  .querySelectorAll(".topo-btn")
  .forEach((b) =>
    b.addEventListener("click", () => transitionTo(b.dataset.topo)),
  );

// ── Contadores dos cartões de entrada ─────────────────────────────────────────
const COUNT_IDS = {
  personal_brain: "node-count-personal",
  brain_with_claude: "node-count-claude",
  brain_with_others: "node-count-others",
  psi_connections: "node-count-psi",
};

async function loadNodeCounts() {
  for (const [corpus, id] of Object.entries(COUNT_IDS)) {
    try {
      const nodes = await (await fetch(`data/${corpus}/nodes.json`)).json();
      document.getElementById(id).textContent = `${nodes.length} nós`;
    } catch {
      /* mantém o texto padrão do cartão */
    }
  }
}

// ── Boot ──────────────────────────────────────────────────────────────────────
initThree();
render();
loadSessionFromStorage();
loadNodeCounts();
