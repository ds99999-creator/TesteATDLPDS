let bloqueado = false;
function sleep(ms){ return new Promise(r => setTimeout(r, ms)); }

function confirmView(tipo){
  let emoji = "🙂";
  let title = "Obrigado!";
  let sub = "O seu feedback foi registado.";

  if (tipo === "Muito Satisfeito"){
    emoji = "😁";
    sub = "Ficamos muito felizes 😊";
  } else if (tipo === "Insatisfeito"){
    emoji = "🙁";
    sub = "Vamos melhorar com base no seu feedback.";
  }

  return `
    <div class="panel-confirm">
      <div class="panel-content">
        <div class="panel-emoji">${emoji}</div>
        <div class="panel-title">${title}</div>
        <p class="panel-sub">${sub}</p>
        <div class="ring" aria-hidden="true"></div>
      </div>
    </div>
  `;
}

async function handleTap(btn){
  if (bloqueado) return;
  bloqueado = true;

  const tipo = btn.dataset.value;
  const kiosk = document.getElementById("kiosk");
  if (!kiosk){ bloqueado = false; return; }
  kiosk.classList.add("is-busy");

  const rect = btn.getBoundingClientRect();

  // Painel fullscreen
  const panel = document.createElement("div");
  panel.className = `panel ${btn.className}`;
  panel.style.left = rect.left + "px";
  panel.style.top = rect.top + "px";
  panel.style.width = rect.width + "px";
  panel.style.height = rect.height + "px";
  document.body.appendChild(panel);

  btn.style.visibility = "hidden";

  // Enviar para backend
  fetch("/enviar", {
    method: "POST",
    headers: {"Content-Type":"application/json"},
    body: JSON.stringify({ satisfacao: tipo })
  }).catch(() => {});

  // Expandir
  const expand = panel.animate(
    [
      { left: rect.left+"px", top: rect.top+"px", width: rect.width+"px", height: rect.height+"px", borderRadius: "22px" },
      { left: "0px", top: "0px", width: "100vw", height: "100vh", borderRadius: "0px" }
    ],
    { duration: 520, easing: "cubic-bezier(.2,.9,.2,1)", fill: "forwards" }
  );
  await expand.finished;

  panel.innerHTML = confirmView(tipo);

  // Tempo de leitura
  await sleep(1200);

  // Fade do conteúdo
  panel.classList.add("is-leaving");
  await sleep(180);

  // Voltar (shrink suave)
  const shrink = panel.animate(
    [
      { left: "0px", top: "0px", width: "100vw", height: "100vh", borderRadius: "0px" },
      { left: rect.left+"px", top: rect.top+"px", width: rect.width+"px", height: rect.height+"px", borderRadius: "22px" }
    ],
    { duration: 420, easing: "cubic-bezier(.4,0,.2,1)", fill: "forwards" }
  );
  await shrink.finished;

  panel.remove();
  btn.style.visibility = "visible";
  kiosk.classList.remove("is-busy");

  await sleep(200);
  bloqueado = false;
}

document.addEventListener("DOMContentLoaded", () => {
  const tiles = document.querySelectorAll(".tile");
  if (!tiles || tiles.length === 0) return;
  tiles.forEach(b => b.addEventListener("click", () => handleTap(b)));
});
