// Página Explorar (ADR-003): lê data/explorar/<corpo>/<id>.json (ms.explorar/1) e apresenta.
// Não segmenta nada: os parágrafos, números e hashes vêm prontos da pipeline.
"use strict";

const CORPOS = {
  personal_brain: "Personal Brain",
  brain_with_claude: "Brain with Claude",
  brain_with_others: "Brain with Others",
};

const el = (tag, classe, texto) => {
  const n = document.createElement(tag);
  if (classe) n.className = classe;
  if (texto !== undefined) n.textContent = texto;
  return n;
};
const porId = (id) => document.getElementById(id);

// ── Markdown ────────────────────────────────────────────────────
const escapar = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

marked.use({
  renderer: {
    // HTML escrito no meio do texto aparece como texto, em vez de sumir na sanitização.
    html: ({ text }) => escapar(text),
    // Imagem não é carregada (evita pedidos a servidores de fora): fica o texto alternativo.
    image: ({ text }) => escapar(text ? `[imagem: ${text}]` : "[imagem]"),
  },
});

// Cada parágrafo é desenhado à parte; as definições de link ([ref]: url) valem para o turno todo.
function markdown(md, quebras, links) {
  const bloco = el("div", "conteudo");
  const opcoes = { ...marked.defaults, breaks: quebras };
  const lexer = new marked.Lexer(opcoes);
  Object.assign(lexer.tokens.links, links);
  bloco.innerHTML = DOMPurify.sanitize(marked.parser(lexer.lex(md), opcoes), {
    FORBID_TAGS: ["img", "picture", "video", "audio", "source", "style", "form", "button"],
    FORBID_ATTR: ["style", "id", "name"],
  });
  bloco.querySelectorAll("a[href]").forEach((a) => {
    a.target = "_blank";
    a.rel = "noopener noreferrer";
  });
  bloco.querySelectorAll("pre code").forEach((c) => hljs.highlightElement(c));
  return bloco;
}

// ── Turnos ──────────────────────────────────────────────────────
// "r1.t03" + 2 -> âncora "r1-t03-p02", rótulo "§R1.T03.P02"
const dois = (n) => String(n).padStart(2, "0");
const ancoraDe = (turno, n) => `${turno.replace(".", "-")}-p${dois(n)}`;
// Com &u= (uuid da mensagem) o endereço sobrevive a renumerações, mesmo com parágrafos repetidos.
const fragmento = (turno, p) => `#${ancoraDe(turno.id, p.n)}&h=${p.h}${turno.uuid ? `&u=${turno.uuid}` : ""}`;

function hora(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
}

function dia(iso) {
  if (!iso) return "";
  const d = new Date(iso.length === 10 ? `${iso}T12:00:00` : iso);
  return isNaN(d) ? "" : d.toLocaleDateString("pt-BR", { day: "numeric", month: "short", year: "numeric" });
}

function turnoEl(turno, tipo) {
  const secao = el("section", `turno ${turno.papel}`);
  const rotulo = el("span", "rotulo", [`§${turno.id.toUpperCase()}`, turno.autor, hora(turno.quando)].filter(Boolean).join(" · "));
  rotulo.id = turno.id.replace(".", "-");
  if (turno.quando) rotulo.title = dia(turno.quando);
  const corpo = el("div", "corpo");
  const links = marked.lexer(turno.paragrafos.map((p) => p.md).join("\n\n")).links;
  for (const p of turno.paragrafos) {
    const par = el("div", "paragrafo");
    par.id = ancoraDe(turno.id, p.n);
    const a = el("a", "ancora", `§${turno.id.toUpperCase()}.P${dois(p.n)}`);
    a.href = fragmento(turno, p);
    par.append(a, markdown(p.md, tipo === "conversa", links));
    corpo.append(par);
  }
  secao.append(rotulo, corpo);
  return secao;
}

// ── Ramos alternativos ──────────────────────────────────────────
function ramosEl(ramos) {
  const caixa = el("div", "ramos");
  const rotulo = ramos.length === 1 ? "1 ramo alternativo" : `${ramos.length} ramos alternativos`;
  const botao = el("button", "", rotulo);
  botao.type = "button";
  botao.setAttribute("aria-expanded", "false");
  const lista = el("div", "ramos");
  lista.hidden = true;
  ramos.forEach((r) => {
    const ramo = el("div", "ramo");
    ramo.append(el("h2", "", `Ramo ${r.id.toUpperCase()}`), ...r.turnos.map((t) => turnoEl(t, "conversa")));
    lista.append(ramo);
  });
  botao.addEventListener("click", () => abrirRamos(caixa, lista.hidden));
  caixa.append(botao, lista);
  return caixa;
}

function abrirRamos(caixa, abrir) {
  caixa.lastElementChild.hidden = !abrir;
  caixa.firstElementChild.setAttribute("aria-expanded", String(abrir));
}

// ── Documento ───────────────────────────────────────────────────
function desenhar(doc) {
  document.title = `${doc.titulo} · Explorar`;
  porId("titulo").textContent = doc.titulo;
  const ramos = doc.ramos_alternativos || [];
  const selos = [CORPOS[doc.corpo], doc.tipo, doc.id];
  if (ramos.length) selos.push(doc.ramo_principal === "ativo" ? "ramo ativo" : "ramo mais recente");
  porId("selos").replaceChildren(...selos.map((s, i) => el("span", i === 2 ? "mono" : "", s)));
  const n = doc.turnos.length;
  porId("resumo").textContent = [
    dia(doc.criado_em),
    `${n} ${n === 1 ? "turno" : "turnos"}`,
    [...new Set(doc.turnos.map((t) => t.autor))].join(" e "),
  ].filter(Boolean).join(" · ");

  // Cada grupo de ramos entra logo depois do turno onde diverge; null = desde o começo.
  const porPonto = new Map();
  for (const r of ramos) porPonto.set(r.diverge_de, [...(porPonto.get(r.diverge_de) || []), r]);
  const itens = [];
  const inserir = (ponto) => {
    if (porPonto.has(ponto)) itens.push(ramosEl(porPonto.get(ponto)));
    porPonto.delete(ponto);
  };
  inserir(null);
  for (const t of doc.turnos) {
    itens.push(turnoEl(t, doc.tipo));
    if (t.uuid) inserir(t.uuid);
  }
  [...porPonto.keys()].forEach(inserir); // ponto não encontrado: vai para o fim
  porId("turnos").replaceChildren(...itens);

  porId("fim").textContent = n ? (doc.tipo === "conversa" ? "Fim da conversa" : "Fim do texto") : "Sem texto visível.";
  porId("origem-arquivo").textContent = `viz/data/explorar/${doc.corpo}/${doc.id}.json`;
  porId("documento").hidden = false;
}

// ── Endereço (#t03-p02&h=07bd52e1) ──────────────────────────────
// Ordem do ADR: turno (uuid, quando vier em &u=) + parágrafo + h; o mesmo h em qualquer turno;
// início do turno, com aviso.
function resolver(doc) {
  porId("aviso").hidden = true;
  document.querySelector(".paragrafo.alvo")?.classList.remove("alvo");
  const [ancora, ...resto] = location.hash.slice(1).split("&");
  const m = /^((?:r\d+-)?t\d+)(?:-p(\d+))?$/.exec(ancora);
  if (!m) return;
  const params = new URLSearchParams(resto.join("&"));
  const h = params.get("h");
  const uuid = params.get("u");
  const idTurno = m[1].replace("-", ".");
  const n = Number(m[2]);
  const turnos = [...doc.turnos, ...(doc.ramos_alternativos || []).flatMap((r) => r.turnos)];
  const turno = turnos.find((t) => (uuid ? t.uuid === uuid : t.id === idTurno));

  let alvo = turno?.paragrafos.find((p) => p.n === n && (!h || p.h === h));
  let dono = turno;
  if (!alvo && h) {
    alvo = turno?.paragrafos.find((p) => p.h === h); // mudou de posição dentro da mesma mensagem
  }
  if (!alvo && h) {
    dono = turnos.find((t) => t.paragrafos.some((p) => p.h === h));
    alvo = dono?.paragrafos.find((p) => p.h === h);
  }
  const elemento = alvo
    ? porId(ancoraDe(dono.id, alvo.n))
    : porId((turno || doc.turnos.find((t) => t.id === idTurno))?.id.replace(".", "-") || "");
  if (!alvo && m[2]) avisar("O trecho mudou desde que este endereço foi criado.");
  if (!elemento) return;
  const caixa = elemento.closest(".ramos")?.parentElement;
  if (caixa) abrirRamos(caixa, true);
  if (alvo) elemento.classList.add("alvo");
  elemento.scrollIntoView({ block: "start" });
}

function avisar(texto) {
  porId("aviso").textContent = texto;
  porId("aviso").hidden = false;
}

// ── Menu ────────────────────────────────────────────────────────
function menu(aberto) {
  porId("menu").hidden = !aberto;
  porId("menu-abrir").hidden = aberto;
  porId("menu-abrir").setAttribute("aria-expanded", String(aberto));
}
porId("menu-abrir").addEventListener("click", () => menu(true));
porId("menu-recolher").addEventListener("click", () => menu(false));
addEventListener("keydown", (e) => e.key === "Escape" && menu(false));

// ── Carga ───────────────────────────────────────────────────────
async function iniciar() {
  const params = new URLSearchParams(location.search);
  const corpo = params.get("corpo");
  const id = params.get("id");
  if (!Object.hasOwn(CORPOS, corpo) || !/^[0-9a-f]{8}$/.test(id || "")) {
    return avisar("Endereço incompleto: abra esta página pelo botão Explorar.");
  }
  let doc;
  try {
    const resposta = await fetch(`data/explorar/${corpo}/${id}.json`);
    if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
    doc = await resposta.json();
  } catch (e) {
    return avisar(`Documento não carregado (${e.message}). Gere os dados com pipeline/gerar_explorar.py.`);
  }
  desenhar(doc);
  resolver(doc);
  addEventListener("hashchange", () => resolver(doc));
}
iniciar();
