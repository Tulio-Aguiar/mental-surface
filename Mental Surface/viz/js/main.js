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
let NODES = [],
  EDGES = [];
let activeCorpus = "personal_brain";
let scene, camera, renderer, raycaster, mouse;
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
// Cena: um único THREE.Points (nós) e um único LineSegments (arestas), com atributos por vértice.
let nodePoints = null,
  edgeLines = null;
let nodePos = null; // Float32Array n*3 (posição atual de cada nó)
let nodeColor = null; // Float32Array n*3
let nodeSize = null; // Float32Array n (tamanho desenhado = raio base * escala animada)
let nodeOpacity = null; // Float32Array n
let nodeBaseSize = null; // raio base por nó (cresce com o grau)
let nodeBaseOpacity = null;
let nodeScales = null; // escala animada por nó (pulso e hover/seleção)
let nodeVisibleFlags = null; // Uint8Array: passa nos filtros de cor e na busca
let nodeDegree = null;
let ADJ = []; // lista de adjacência pré-calculada: ADJ[i] = [{ n: vizinho, e: índice da aresta, w: peso }]
let edgePos = null; // Float32Array E*6
let edgeColorBase = null; // Float32Array E*8 (RGBA x 2 vértices)
let edgeColorDim = null; // idem, com todas as arestas esmaecidas (estado de destaque)
let edgeColorAttr = null;
let pointUniforms = null;

const FOV = 55;
const REF_ARESTAS = 181178; // grafo denso de referência para o brilho das arestas
const EDGE_CURADA = [0.0, 1.0, 0.95];
const EDGE_NORMAL = [0.7, 0.63, 0.47];

const POINT_VERT = `
  attribute vec3 aColor;
  attribute float aSize;
  attribute float aOpacity;
  uniform float uScale;
  varying vec3 vColor;
  varying float vOpacity;
  #include <fog_pars_vertex>
  void main() {
    vColor = aColor;
    vOpacity = aOpacity;
    vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
    gl_PointSize = aSize * uScale / -mvPosition.z;
    gl_Position = projectionMatrix * mvPosition;
    #include <fog_vertex>
  }`;
const POINT_FRAG = `
  varying vec3 vColor;
  varying float vOpacity;
  #include <fog_pars_fragment>
  void main() {
    float d = length(gl_PointCoord - 0.5);
    if (d > 0.5) discard;
    gl_FragColor = vec4(vColor, vOpacity * smoothstep(0.5, 0.44, d));
    #include <fog_fragment>
  }`;

function updatePointScale() {
  // diâmetro em pixels de uma esfera de raio r a distância d: r * H / (d * tan(fov/2))
  if (pointUniforms) {
    pointUniforms.uScale.value =
      renderer.domElement.height / Math.tan((FOV * Math.PI) / 360);
  }
}

function eventoNaInterfaceDeBusca(evento) {
  const alvo = evento.target;
  return alvo instanceof Element && Boolean(alvo.closest("[data-busca-ui]"));
}

function pixelsDaRoda(evento, lista) {
  if (evento.deltaMode === WheelEvent.DOM_DELTA_LINE) return evento.deltaY * 16;
  if (evento.deltaMode === WheelEvent.DOM_DELTA_PAGE) {
    return evento.deltaY * lista.clientHeight;
  }
  return evento.deltaY;
}

function conterRodaDaBusca(evento) {
  if (!eventoNaInterfaceDeBusca(evento)) return;
  evento.stopPropagation();
  const alvo = evento.target;
  if (!(alvo instanceof Element) || alvo.closest("#busca-lista")) return;
  if (!alvo.closest("#busca-box")) return;
  const lista = document.getElementById("busca-lista");
  if (!lista || !lista.classList.contains("on")) return;
  evento.preventDefault();
  lista.scrollTop += pixelsDaRoda(evento, lista);
}

function initThree() {
  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x080810, 0.016);

  camera = new THREE.PerspectiveCamera(FOV, innerWidth / innerHeight, 0.1, 200);
  updateCamera();

  renderer = new THREE.WebGLRenderer({
    canvas: document.getElementById("canvas"),
    antialias: true,
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.setClearColor(0x080810, 1);

  raycaster = new THREE.Raycaster();
  raycaster.params.Points.threshold = 0.15; // em unidades do mapa (raio dos nós: 0,06 a 0,18)
  mouse = new THREE.Vector2();

  window.addEventListener("resize", () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
    updatePointScale();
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
      if (eventoNaInterfaceDeBusca(e)) return;
      targetSpherical.radius = Math.max(
        4,
        Math.min(35, targetSpherical.radius + e.deltaY * 0.02),
      );
    },
    { passive: true },
  );

  for (const el of document.querySelectorAll("[data-busca-ui]")) {
    el.addEventListener("wheel", conterRodaDaBusca, { passive: false });
  }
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
let searchRegex = null; // regex da busca atual (montada uma vez por consulta)

function nodeVisible(i) {
  const cor = NODES[i].cor || "default";
  if (!activeFilters.has(cor)) return false;
  if (!searchRegex) return true;
  return (
    searchRegex.test(NODES[i].titulo || "") ||
    searchRegex.test(NODES[i].conteudo || "")
  );
}

function colorOf(i) {
  return COLOR_MAP[NODES[i].cor] || COLOR_MAP.default;
}

function disposeScene() {
  for (const o of [nodePoints, edgeLines]) {
    if (!o) continue;
    scene.remove(o);
    o.geometry.dispose();
    o.material.dispose();
  }
  nodePoints = edgeLines = null;
}

function edgeColors(e, ativa, destaque) {
  // RGBA de um vértice. Sem destaque: curadas em ciano; demais com brilho proporcional ao peso e à raridade
  // das arestas. Com destaque: arestas do nó selecionado acesas, o resto esmaecido.
  if (e.curado) return [...EDGE_CURADA, destaque ? (ativa ? 1.0 : 0.5) : 1.0];
  if (destaque) {
    return ativa ? [0.85, 0.72, 0.42, e.weight * 0.85] : [0.4, 0.4, 0.4, 0.03];
  }
  const alfa = Math.min(0.3, 0.044 * (REF_ARESTAS / Math.max(EDGES.length, 1)) * e.weight);
  return [...EDGE_NORMAL, alfa];
}

function buildScene(topo) {
  disposeScene();
  const n = NODES.length;

  // adjacência e grau, calculados uma vez
  ADJ = Array.from({ length: n }, () => []);
  EDGES.forEach((e, idx) => {
    ADJ[e.source].push({ n: e.target, e: idx, w: e.weight });
    ADJ[e.target].push({ n: e.source, e: idx, w: e.weight });
  });
  nodeDegree = ADJ.map((a) => a.length);
  const maxConn = Math.max(...nodeDegree) || 1;

  nodePos = new Float32Array(n * 3);
  nodeColor = new Float32Array(n * 3);
  nodeSize = new Float32Array(n);
  nodeOpacity = new Float32Array(n);
  nodeBaseSize = new Float32Array(n);
  nodeBaseOpacity = new Float32Array(n);
  nodeScales = new Float32Array(n).fill(1);
  nodeVisibleFlags = new Uint8Array(n).fill(1);
  getPositions(topo).forEach((p, i) => p.toArray(nodePos, i * 3));
  for (let i = 0; i < n; i++) {
    const t = nodeDegree[i] / maxConn;
    nodeBaseSize[i] = 0.06 + t * 0.12;
    nodeBaseOpacity[i] = 0.75 + t * 0.25;
    nodeSize[i] = nodeBaseSize[i];
    nodeOpacity[i] = nodeBaseOpacity[i];
    const c = colorOf(i);
    nodeColor.set([c.r, c.g, c.b], i * 3);
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(nodePos, 3));
  geo.setAttribute("aColor", new THREE.BufferAttribute(nodeColor, 3));
  geo.setAttribute("aSize", new THREE.BufferAttribute(nodeSize, 1).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute("aOpacity", new THREE.BufferAttribute(nodeOpacity, 1).setUsage(THREE.DynamicDrawUsage));
  pointUniforms = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uScale: { value: 1 } }]);
  nodePoints = new THREE.Points(
    geo,
    new THREE.ShaderMaterial({
      uniforms: pointUniforms,
      vertexShader: POINT_VERT,
      fragmentShader: POINT_FRAG,
      transparent: true,
      depthWrite: false,
      fog: true,
    }),
  );
  nodePoints.frustumCulled = false;
  nodePoints.renderOrder = 1; // nós por cima das arestas
  updatePointScale();

  // arestas: um LineSegments, 2 vértices por aresta
  const m = EDGES.length;
  edgePos = new Float32Array(m * 6);
  edgeColorBase = new Float32Array(m * 8);
  edgeColorDim = new Float32Array(m * 8);
  EDGES.forEach((e, idx) => {
    edgeColorBase.set([...edgeColors(e, false, false), ...edgeColors(e, false, false)], idx * 8);
    edgeColorDim.set([...edgeColors(e, false, true), ...edgeColors(e, false, true)], idx * 8);
  });
  const egeo = new THREE.BufferGeometry();
  egeo.setAttribute("position", new THREE.BufferAttribute(edgePos, 3).setUsage(THREE.DynamicDrawUsage));
  edgeColorAttr = new THREE.BufferAttribute(new Float32Array(edgeColorBase), 4).setUsage(THREE.DynamicDrawUsage);
  egeo.setAttribute("color", edgeColorAttr);
  edgeLines = new THREE.LineSegments(
    egeo,
    new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false }),
  );
  edgeLines.frustumCulled = false;
  updateEdgePositions();

  scene.add(edgeLines);
  scene.add(nodePoints);
  hoveredNode = selectedNode = null;
  nodePoints.geometry.computeBoundingSphere();
  updateVisibility();
  document.getElementById("stat-topo").textContent = topo;
  document
    .querySelectorAll(".topo-btn")
    .forEach((b) => b.classList.toggle("active", b.dataset.topo === topo));
}

function updateEdgePositions() {
  for (let k = 0; k < EDGES.length; k++) {
    const a = EDGES[k].source * 3,
      b = EDGES[k].target * 3,
      o = k * 6;
    edgePos[o] = nodePos[a];
    edgePos[o + 1] = nodePos[a + 1];
    edgePos[o + 2] = nodePos[a + 2];
    edgePos[o + 3] = nodePos[b];
    edgePos[o + 4] = nodePos[b + 1];
    edgePos[o + 5] = nodePos[b + 2];
  }
  edgeLines.geometry.attributes.position.needsUpdate = true;
}

// Opacidade dos nós conforme filtros (0 = oculto) e destaque do nó selecionado (vizinhos em 1, resto em 0,08).
function applyNodeState() {
  const vizinhos = selectedNode === null ? null : new Set([selectedNode, ...ADJ[selectedNode].map((a) => a.n)]);
  for (let i = 0; i < NODES.length; i++) {
    nodeOpacity[i] = !nodeVisibleFlags[i] ? 0 : vizinhos ? (vizinhos.has(i) ? 1.0 : 0.08) : nodeBaseOpacity[i];
  }
  nodePoints.geometry.attributes.aOpacity.needsUpdate = true;
}

function updateVisibility() {
  const q = searchQuery.toLowerCase();
  searchRegex = q ? new RegExp(`\\b${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "i") : null;
  for (let i = 0; i < NODES.length; i++) nodeVisibleFlags[i] = nodeVisible(i) ? 1 : 0;
  applyNodeState();
}

// ── Topology transition ───────────────────────────────────────────────────────
function transitionTo(topo) {
  if (topo === currentTopo) return;
  currentTopo = topo;
  const oldPos = new Float32Array(nodePos);
  const newPos = new Float32Array(NODES.length * 3);
  getPositions(topo).forEach((p, i) => p.toArray(newPos, i * 3));
  const dur = 1200,
    start = performance.now();
  function tick(now) {
    const t = Math.min((now - start) / dur, 1);
    const e = t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
    for (let k = 0; k < nodePos.length; k++) nodePos[k] = oldPos[k] + (newPos[k] - oldPos[k]) * e;
    nodePoints.geometry.attributes.position.needsUpdate = true;
    updateEdgePositions();
    if (t < 1) {
      requestAnimationFrame(tick);
    } else {
      nodePoints.geometry.computeBoundingSphere();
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

// ── Seleção (raycaster em Points) ─────────────────────────────────────────────
// Devolve o índice do nó visível mais próximo da câmera sob o ponteiro (ndc: THREE.Vector2), ou null.
function pickNode(ndc) {
  if (!nodePoints) return null;
  raycaster.setFromCamera(ndc, camera);
  const hit = raycaster.intersectObject(nodePoints).find((h) => nodeVisibleFlags[h.index]);
  return hit ? hit.index : null;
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
      hoveredNode = pickNode(mouse);
      if (hoveredNode !== null) {
        document.getElementById("tt-title").textContent = NODES[hoveredNode].titulo;
        document.getElementById("tt-meta").textContent =
          nodeDegree[hoveredNode] + " conexões";
        document.getElementById("tooltip").style.left = latestMouse.x + "px";
        document.getElementById("tooltip").style.top = latestMouse.y + "px";
        document.getElementById("tooltip").classList.add("visible");
        document.body.style.cursor = "pointer";
      } else {
        document.getElementById("tooltip").classList.remove("visible");
        document.body.style.cursor = "crosshair";
      }
    });
  }
}

function onCanvasClick() {
  if (mouseMovedAfterDown) return;
  if (hoveredNode === null) {
    closePanel();
    return;
  }
  openPanel(hoveredNode);
}

// ── Panel ─────────────────────────────────────────────────────────────────────
function openPanel(index) {
  selectedNode = index;
  document.getElementById("panel-title").textContent = NODES[index].titulo;
  document.getElementById("panel-meta").textContent =
    nodeDegree[index] + " conexões semânticas";
  document.getElementById("panel-content").textContent =
    NODES[index].conteudo || "(sem conteúdo)";
  const cor = NODES[index].cor || "default";
  document
    .querySelectorAll(".color-btn")
    .forEach((b) => b.classList.toggle("active", b.dataset.col === cor));
  document.getElementById("color-desc").textContent =
    COLOR_LABELS[cor] || "padrão";
  renderNeighbors(index);
  atualizarExplorar(index);
  document.getElementById("panel").classList.add("open");
  panelOpen = true;
  highlightNeighbors(index);
}

// ── Botão Explorar (ADR-003) ──────────────────────────────────────────────────
// O id do documento vem do index.json gerado por pipeline/gerar_explorar.py (arquivo .md -> id).
// Em psi_connections o corpo de origem sai do 'source' do nó.
const CORPO_DA_ORIGEM = {
  personal_brain: "personal_brain",
  claude: "brain_with_claude",
  chatgpt: "brain_with_others",
};
const INDICES_EXPLORAR = {};

function indiceExplorar(corpo) {
  INDICES_EXPLORAR[corpo] ??= fetch(`data/explorar/${corpo}/index.json`)
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .catch((e) => {
      delete INDICES_EXPLORAR[corpo]; // tenta de novo no próximo clique
      console.warn(`Explorar indisponível para ${corpo}:`, e.message);
      return {};
    });
  return INDICES_EXPLORAR[corpo];
}

async function atualizarExplorar(nodeIndex) {
  const link = document.getElementById("panel-explorar");
  link.hidden = true;
  const no = NODES[nodeIndex];
  const corpo = activeCorpus === "psi_connections" ? CORPO_DA_ORIGEM[no.source] : activeCorpus;
  if (!corpo) return;
  const id = (await indiceExplorar(corpo))[no.arquivo];
  if (!id || NODES[selectedNode] !== no) return; // outro nó foi aberto enquanto o índice carregava
  link.href = `explorar.html?corpo=${corpo}&id=${id}`;
  link.hidden = false;
}

function renderNeighbors(nodeIndex) {
  const container = document.getElementById("panel-neighbors");
  const top = [...ADJ[nodeIndex]].sort((a, b) => b.w - a.w).slice(0, 5);
  if (top.length === 0) {
    container.innerHTML = "";
    return;
  }
  container.innerHTML =
    `<div class="neighbors-label">vizinhos semânticos</div>` +
    top
      .map((a) => {
        const pct = Math.round(a.w * 100);
        return `<div class="neighbor-item" data-index="${a.n}">
        <span class="neighbor-weight">${pct}%</span>
        <span class="neighbor-title">${NODES[a.n].titulo}</span>
      </div>`;
      })
      .join("");
  container.querySelectorAll(".neighbor-item").forEach((item) => {
    item.addEventListener("click", () => {
      openPanel(parseInt(item.dataset.index));
      document.querySelector(".panel-body").scrollTop = 0;
    });
  });
}

function closePanel() {
  document.getElementById("panel").classList.remove("open");
  panelOpen = false;
  selectedNode = null;
  clearHighlight();
}

// Destaque pela lista de adjacência: nós vizinhos acesos e arestas do nó selecionado em destaque.
function highlightNeighbors(nodeIndex) {
  selectedNode = nodeIndex;
  applyNodeState();
  edgeColorAttr.array.set(edgeColorDim);
  for (const { e } of ADJ[nodeIndex]) {
    edgeColorAttr.array.set(
      [...edgeColors(EDGES[e], true, true), ...edgeColors(EDGES[e], true, true)],
      e * 8,
    );
  }
  edgeColorAttr.needsUpdate = true;
}

function clearHighlight() {
  if (!nodePoints) return;
  selectedNode = null;
  applyNodeState();
  edgeColorAttr.array.set(edgeColorBase);
  edgeColorAttr.needsUpdate = true;
}

document.getElementById("panel-close").addEventListener("click", closePanel);

document.querySelectorAll(".color-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (selectedNode === null) return;
    const col = btn.dataset.col;
    NODES[selectedNode].cor = col;
    const c = COLOR_MAP[col] || COLOR_MAP.default;
    nodeColor.set([c.r, c.g, c.b], selectedNode * 3);
    nodePoints.geometry.attributes.aColor.needsUpdate = true;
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
  const count = nodeVisibleFlags ? nodeVisibleFlags.reduce((soma, v) => soma + v, 0) : 0;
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
  if (nodePoints) {
    const t = performance.now() * 0.001;
    for (let i = 0; i < nodeSize.length; i++) {
      if (!nodeVisibleFlags[i]) {
        nodeSize[i] = 0;
        continue;
      }
      const pulse = 1 + Math.sin(t * 0.8 + i * 0.4) * 0.04;
      const target = i === hoveredNode || i === selectedNode ? 1.7 : pulse;
      nodeScales[i] += (target - nodeScales[i]) * 0.12;
      nodeSize[i] = nodeBaseSize[i] * nodeScales[i];
    }
    nodePoints.geometry.attributes.aSize.needsUpdate = true;
  }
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
