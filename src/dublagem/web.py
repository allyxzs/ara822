"""UI-objeto: SALA DE ADR.

Sala escura de estúdio: tela grande de projeção com a fala atual e
contagem regressiva 3-2-1 (beeps visuais), estante de falas à direita
(clicável, com selo de sincronia), fones pendurados na parede e o
roteiro de papel sobre a estante de leitura. Sem CDN, sem fonte externa.
"""
import json

from . import core


def pagina_html():
    dados = json.dumps(core.demo(), ensure_ascii=False)
    return """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 822 · Dublagem — sala de ADR</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;background:#0d1015;color:#f2ead8;
    font-family:Georgia,'Times New Roman',serif;
    background-image:repeating-linear-gradient(90deg,#0d1015 0 46px,#11161f 46px 92px)}
  header{padding:16px 26px 6px;display:flex;flex-wrap:wrap;gap:16px;align-items:baseline}
  h1{margin:0;font-size:28px;letter-spacing:.03em}
  h1 small{display:block;font-size:14px;font-style:italic;font-weight:normal;color:#9fb0c3}
  #placar{font-family:'Courier New',monospace;background:#1c222d;border:1px solid #2a3242;
    padding:8px 14px;font-size:14px}
  #no-ar{font-family:'Courier New',monospace;color:#ff6b5e;border:2px solid #ff6b5e;
    padding:4px 12px;border-radius:4px;letter-spacing:.25em;visibility:hidden}
  #no-ar.aceso{visibility:visible;box-shadow:0 0 18px #ff6b5e88}
  main{display:grid;grid-template-columns:1fr 340px;gap:22px;padding:14px 26px 26px}
  @media(max-width:920px){main{grid-template-columns:1fr}}
  /* tela de projeção */
  #tela{position:relative;background:linear-gradient(180deg,#232c3d,#161c28);
    border:10px solid #05070a;border-radius:6px;min-height:380px;
    box-shadow:0 0 60px #7fb3d533, inset 0 0 80px #000a;
    display:flex;flex-direction:column;justify-content:center;align-items:center;
    text-align:center;padding:30px 40px;overflow:hidden}
  #contagem{position:absolute;inset:0;display:none;align-items:center;justify-content:center;
    font-size:190px;font-weight:bold;color:#f2c879;text-shadow:0 0 40px #f2c87988;
    background:#000c;font-family:'Courier New',monospace}
  #tela-personagem{font-family:'Courier New',monospace;letter-spacing:.3em;color:#7fb3d5;font-size:15px}
  #tela-fala{font-size:36px;line-height:1.35;margin:16px 0 10px;max-width:640px}
  #tela-original{font-style:italic;color:#9fb0c3;font-size:17px}
  #tela-tc{font-family:'Courier New',monospace;color:#f2c879;margin-top:18px;font-size:16px}
  .selo{display:inline-block;font-family:'Courier New',monospace;font-size:12px;
    padding:2px 9px;border-radius:10px;color:#14181f;font-weight:bold}
  .selo.ok{background:#3f9e6b}.selo.longa{background:#d64541;color:#fff}.selo.curta{background:#e0a458}
  #onda{display:flex;gap:3px;align-items:flex-end;height:44px;margin-top:20px}
  #onda i{display:block;width:5px;background:#7fb3d5;border-radius:2px;transition:height .12s}
  /* estante de leitura com o roteiro */
  #estante-leitura{background:#f7efdb;color:#2b2118;padding:16px 20px;margin-top:18px;
    transform:perspective(700px) rotateX(9deg);box-shadow:0 14px 24px #000a;
    font-family:'Courier New',monospace;font-size:14.5px;line-height:1.55}
  #estante-leitura .sugestao{color:#b3271e}
  .controles{display:flex;gap:10px;margin-top:16px;flex-wrap:wrap}
  .controles button{background:#1c222d;color:#f2ead8;border:1px solid #3a465c;
    padding:11px 18px;font-family:'Courier New',monospace;font-size:15px;cursor:pointer;border-radius:4px}
  .controles button:hover{border-color:#f2c879}
  #btn-gravar{background:#b3271e;border-color:#b3271e;color:#fff}
  /* estante de falas + fones */
  aside{position:relative}
  #fones{position:absolute;top:-6px;right:6px;width:86px;filter:drop-shadow(2px 4px 4px #000)}
  aside h2{margin:4px 0 10px;font-size:19px;color:#f2c879}
  .prateleira{border-bottom:6px solid #3a2c1c;margin-bottom:14px;padding-bottom:8px}
  .fala-item{display:block;width:100%;text-align:left;background:#1c222d;color:#f2ead8;
    border:1px solid #2a3242;border-left:5px solid #3f9e6b;padding:8px 11px;margin:6px 0;
    cursor:pointer;font-family:inherit;font-size:14px}
  .fala-item:hover{border-color:#f2c879}
  .fala-item.ativa{background:#26314a;border-color:#f2c879}
  .fala-item.longa{border-left-color:#d64541}.fala-item.curta{border-left-color:#e0a458}
  .fala-item small{font-family:'Courier New',monospace;color:#9fb0c3;display:block;margin-top:2px}
  footer{padding:0 26px 22px;color:#9fb0c3;font-style:italic}
  a{color:#f2c879}
</style></head><body>
<header>
  <h1>ARA 822 · Dublagem<small>sala de ADR — vozes, sincronia labial e localização de mídia</small></h1>
  <div id="placar">carregando a sessão…</div>
  <div id="no-ar">NO AR</div>
</header>
<main>
  <section>
    <div id="tela">
      <div id="contagem">3</div>
      <div id="tela-personagem">—</div>
      <div id="tela-fala">Escolha uma fala na estante.</div>
      <div id="tela-original"></div>
      <div id="onda" aria-hidden="true"></div>
      <div id="tela-tc"></div>
    </div>
    <div id="estante-leitura">Roteiro da sessão sobre a estante de leitura.</div>
    <div class="controles">
      <button id="btn-anterior">◀ fala anterior</button>
      <button id="btn-gravar">● contagem e gravar</button>
      <button id="btn-proxima">próxima fala ▶</button>
    </div>
  </section>
  <aside>
    <svg id="fones" viewBox="0 0 100 110" aria-label="Fones pendurados na parede">
      <path d="M14 78 V52 a36 36 0 0 1 72 0 V78" fill="none" stroke="#3a465c" stroke-width="9"/>
      <rect x="4" y="66" width="22" height="38" rx="9" fill="#26314a" stroke="#7fb3d5" stroke-width="2"/>
      <rect x="74" y="66" width="22" height="38" rx="9" fill="#26314a" stroke="#7fb3d5" stroke-width="2"/>
      <path d="M85 104 q-4 6 -14 4" fill="none" stroke="#3a465c" stroke-width="4"/>
      <circle cx="50" cy="8" r="5" fill="#f2c879"/>
    </svg>
    <h2>Estante de falas</h2>
    <div id="estante"></div>
  </aside>
</main>
<footer>Tudo local, em 127.0.0.1 — nenhuma voz sai desta máquina.
Mapa de falas: <a href="/api/grafico.svg">/api/grafico.svg</a> ·
dados: <a href="/api/demo">/api/demo</a></footer>
<script>
const DADOS = __DADOS__;
let atual = 0;
const $ = id => document.getElementById(id);
const onda = $('onda');
for (let i = 0; i < 36; i++) onda.appendChild(document.createElement('i'));
let ondaTimer = null;
function animarOnda(segundos){
  clearInterval(ondaTimer);
  const barras = onda.children; let t = 0;
  ondaTimer = setInterval(() => {
    t += 0.12;
    for (let i = 0; i < barras.length; i++)
      barras[i].style.height = (6 + Math.abs(Math.sin(t * 3 + i * 0.7)) * 36) + 'px';
    if (t > segundos) { clearInterval(ondaTimer);
      for (const b of barras) b.style.height = '6px'; }
  }, 120);
}
function mostrar(i){
  atual = Math.max(0, Math.min(DADOS.falas.length - 1, i));
  const a = DADOS.falas[atual];
  $('tela-personagem').textContent = a.personagem.toUpperCase() +
    ' · voz de ' + (DADOS.elenco[a.personagem] || 'a escalar');
  $('tela-fala').textContent = '“' + a.traducao + '”';
  $('tela-original').textContent = a.original;
  $('tela-tc').innerHTML = a.timecode + ' · ' + a.duracao.toFixed(1).replace('.', ',') +
    's · ' + a.cpsTraducao.toFixed(1).replace('.', ',') + ' cps · razão ' +
    a.razao.toFixed(2).replace('.', ',') + ' <span class="selo ' + a.status + '">' +
    a.status.toUpperCase() + '</span>';
  $('estante-leitura').innerHTML = '<strong>Fala #' + a.indice + '</strong> — ' +
    a.traducao + (a.sugestao
      ? '<br><span class="sugestao">enxugamento sugerido: ' + a.sugestao + '</span>' : '');
  document.querySelectorAll('.fala-item').forEach((el, j) =>
    el.classList.toggle('ativa', j === atual));
}
function montarEstante(){
  const estante = $('estante');
  let prateleira = null, personagem = null;
  DADOS.falas.forEach((a, i) => {
    if (a.personagem !== personagem) {
      personagem = a.personagem;
      prateleira = document.createElement('div');
      prateleira.className = 'prateleira';
      prateleira.innerHTML = '<h2>' + personagem + '</h2>';
      estante.appendChild(prateleira);
    }
    const b = document.createElement('button');
    b.className = 'fala-item ' + a.status;
    b.innerHTML = '#' + a.indice + ' ' + a.traducao +
      '<small>' + a.timecode + ' · ' + a.cpsTraducao.toFixed(1).replace('.', ',') +
      ' cps · ' + a.status + '</small>';
    b.onclick = () => mostrar(i);
    prateleira.appendChild(b);
  });
}
$('btn-anterior').onclick = () => mostrar(atual - 1);
$('btn-proxima').onclick = () => mostrar(atual + 1);
$('btn-gravar').onclick = () => {
  const contagem = $('contagem'), noAr = $('no-ar');
  let n = 3;
  contagem.style.display = 'flex'; contagem.textContent = n;
  const passo = setInterval(() => {
    n--;
    if (n > 0) { contagem.textContent = n; return; }
    clearInterval(passo);
    contagem.style.display = 'none';
    noAr.classList.add('aceso');
    animarOnda(DADOS.falas[atual].duracao);
    setTimeout(() => noAr.classList.remove('aceso'),
               DADOS.falas[atual].duracao * 1000);
  }, 750);
};
const r = DADOS.resumo;
$('placar').textContent = DADOS.titulo + ' — ' + r.falas + ' falas · ' + r.ok +
  ' ok · ' + r.longas + ' longas · ' + r.curtas + ' curtas · ' +
  DADOS.takes.totalTakes + ' takes';
montarEstante(); mostrar(0);
</script></body></html>""".replace("__DADOS__", dados)
