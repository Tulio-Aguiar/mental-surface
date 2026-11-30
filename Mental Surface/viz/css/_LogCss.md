# Log da rolagem da busca

## Resumo

A roda do mouse e do trackpad deixa de aproximar ou afastar o globo quando o ponteiro está sobre a interface de busca. O zoom da cena continua só com o ponteiro fora desses elementos e com o gesto das duas mãos. Com o ponteiro sobre o campo textual, o seletor de corpo ou os campos de período, a roda move a lista de resultados. Com o ponteiro sobre a própria lista, a rolagem nativa continua e para no topo e no fim, sem passar o excesso para o globo. A aparência da barra de rolagem não mudou.

## Interface marcada

### O quê

A caixa de busca superior e o bloco da busca textual passam a ser a interface de busca para a roda.

### Por quê

O zoom estava no `document` e reagia a qualquer roda, inclusive com o ponteiro em cima dos campos.

### Como

Antes, `viz/index.html` linhas 57 e 70:

```html
<div class="hud-search">
```

```html
<div id="busca-box">
```

Depois, `viz/index.html` linhas 57 e 70:

```html
<div class="hud-search" data-busca-ui>
```

```html
<div id="busca-box" data-busca-ui>
```

## Decisão única e zoom

### O quê

`eventoNaInterfaceDeBusca` devolve verdadeiro quando `event.target` está dentro de `[data-busca-ui]`. O listener de zoom no `document` retorna cedo nesse caso e não chama `preventDefault`. O zoom por distância entre as mãos não foi alterado.

### Por quê

Havia um único listener de `wheel`, em `document`, com `{ passive: true }`. Ele já ignorava o painel do nó e, no resto, somava `deltaY` ao raio da câmera. Não havia listener de `wheel` em `window`, no canvas nem em `main-hand-patch.js`.

### Como

Antes, `viz/js/main.js` linhas 262 a 272:

```javascript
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
```

Depois, `viz/js/main.js` linhas 222 a 245 e 287 a 302:

```javascript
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
```

```javascript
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
```

## Rolagem da lista

### O quê

Sobre `#busca-q`, `#busca-corpo`, `#busca-de` e `#busca-ate`, a roda desloca `#busca-lista` quando a lista está aberta. Sobre a lista, o navegador rola o conteúdo. No topo e no fim, o excesso não segue para o globo.

### Por quê

O campo e os filtros não são o elemento que rola. Sem encaminhar `deltaY`, a roda nesses pontos só servia ao zoom. No fim da lista, o mesmo evento subia até o `document` e ainda movia o globo.

### Como

O encaminhamento está em `conterRodaDaBusca`, linhas 235 a 245 de `viz/js/main.js`, citado acima. `stopPropagation` impede o listener do `document` de receber o evento. `preventDefault` só entra fora de `#busca-lista`, para o seletor não trocar de opção no lugar da lista. Dentro de `#busca-lista` o padrão do navegador permanece.

No CSS, `viz/css/style.css`:

Antes, linhas 739 a 742 e 749 a 756:

```css
#busca-resultados {
  display: none;
  position: relative;
  min-height: 0;
}
```

```css
#busca-lista {
  min-height: 0;
  flex: 1 1 auto;
  overflow-y: auto;
  background: var(--surface);
  border: 1px solid var(--rim);
  display: none;
}
```

Depois, linhas 739 a 758:

```css
#busca-resultados {
  display: none;
  position: relative;
  min-height: 0;
  overscroll-behavior: contain;
}
#busca-painel:has(#busca-lista.on) #busca-resultados {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
}
#busca-lista {
  min-height: 0;
  flex: 1 1 auto;
  overflow-y: auto;
  overscroll-behavior: contain;
  background: var(--surface);
  border: 1px solid var(--rim);
  display: none;
}
```

`overflow-y: auto` já existia. Nenhuma regra da barra de rolagem foi acrescentada.

## Tabela

| Arquivo | Linhas | Propósito |
|---|---|---|
| `viz/index.html` | 57, 70 | Marca a busca superior e o bloco textual com `data-busca-ui` |
| `viz/js/main.js` | 222 a 245 | Decide se a roda está na busca e rola a lista a partir dos campos |
| `viz/js/main.js` | 287 a 302 | Ignora o zoom nessa interface e registra o listener nos dois contêineres |
| `viz/css/style.css` | 743, 754 | `overscroll-behavior: contain` no painel e na lista. A lista mantém `overflow-y: auto` |

## Como reverter

1. Em `viz/index.html` linha 57, voltar para `<div class="hud-search">`.
2. Em `viz/index.html` linha 70, voltar para `<div id="busca-box">`.
3. Em `viz/js/main.js`, apagar as funções `eventoNaInterfaceDeBusca`, `pixelsDaRoda` e `conterRodaDaBusca` (linhas 222 a 245).
4. No listener `wheel` do `document` (linhas 287 a 298), apagar a linha `if (eventoNaInterfaceDeBusca(e)) return;`.
5. Apagar o `for` das linhas 300 a 302.
6. Em `viz/css/style.css`, apagar `overscroll-behavior: contain;` das linhas 743 e 754.
7. Apagar este arquivo, `viz/css/_LogCss.md`.
