// Busca textual: consulta /api/buscar (pipeline/servir.py) e voa até o nó do resultado.
(function () {
  const $ = (id) => document.getElementById(id);
  const lista = $("busca-lista");
  let seq = 0;

  const esc = (t) =>
    String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  // O servidor marca o termo com « »; escapa o resto e converte as marcas em <mark>.
  const destacar = (t) => esc(t).replace(/«/g, "<mark>").replace(/»/g, "</mark>");

  function msg(texto) {
    lista.innerHTML = `<div class="busca-msg">${esc(texto)}</div>`;
    lista.classList.add("on");
  }

  function voarPara(arquivo) {
    const i = NODES.findIndex((n) => n.arquivo === arquivo);
    if (i < 0 || !nodePoints) return false;
    const pos = nodePoints.geometry.attributes.position;
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const r = Math.hypot(x, y, z) || 1;
    targetSpherical.theta = Math.atan2(z, x);
    targetSpherical.phi = Math.max(0.2, Math.min(Math.PI - 0.2, Math.acos(y / r)));
    targetSpherical.radius = Math.min(35, r + 7);
    openPanel(i);
    return true;
  }

  async function buscar() {
    const q = $("busca-q").value.trim();
    if (!q) return lista.classList.remove("on");
    const p = new URLSearchParams({ q });
    for (const [k, id] of [["corpo", "busca-corpo"], ["de", "busca-de"], ["ate", "busca-ate"]]) {
      const v = $(id).value.trim();
      if (v) p.set(k, v);
    }
    const meu = ++seq;
    let r, dados;
    try {
      r = await fetch("/api/buscar?" + p);
      dados = await r.json();
    } catch (e) {
      return msg("servidor de busca indisponível (use pipeline/servir.py)");
    }
    if (meu !== seq) return;
    if (!r.ok) return msg(dados.erro || "erro na busca");
    if (!dados.length) return msg("nenhum resultado");
    lista.innerHTML = "";
    for (const d of dados) {
      const el = document.createElement("div");
      el.className = "busca-item";
      el.innerHTML =
        `<div class="busca-tit">${esc(d.titulo)}</div>` +
        `<div class="busca-meta">${esc(d.data || "s/ data")} · ${esc(d.corpo)}${d.historico ? " · histórico" : ""}</div>` +
        `<div class="busca-trecho">${destacar(d.snippet)}</div>`;
      const existe = !d.historico && NODES.some((n) => n.arquivo === d.arquivo);
      if (!existe) el.classList.add("sem-no");
      el.dataset.arquivo = d.arquivo;
      el.addEventListener("click", () => existe && voarPara(d.arquivo));
      lista.appendChild(el);
    }
    lista.classList.add("on");
  }

  const painel = $("busca-painel");
  const caixa = $("busca-box");

  function ocultarPainel() {
    painel.classList.add("oculto");
  }

  function mostrarPainel() {
    painel.classList.remove("oculto");
  }

  $("busca-fechar").addEventListener("click", (e) => {
    e.stopPropagation();
    ocultarPainel();
    $("busca-q").focus();
  });

  $("busca-q").addEventListener("input", mostrarPainel);

  caixa.addEventListener("keydown", (e) => {
    e.stopPropagation();
    if (e.key === "Escape") {
      e.preventDefault();
      const focoNoPainel = painel.contains(e.target);
      ocultarPainel();
      if (focoNoPainel) $("busca-q").focus();
      return;
    }
    if (e.key === "Enter" && e.target.matches("#busca-q, #busca-de, #busca-ate")) {
      mostrarPainel();
      buscar();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || painel.classList.contains("oculto")) return;
    if (!$("hud").classList.contains("visible")) return;
    if (caixa.contains(e.target)) return;
    e.preventDefault();
    ocultarPainel();
  });

  $("busca-corpo").addEventListener("change", buscar);
})();
