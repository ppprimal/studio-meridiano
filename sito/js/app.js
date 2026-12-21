/* Studio Meridiano - logica comune alle pagine */
const API_URL = "http://127.0.0.1:5001";

// Evidenzia la voce di nav corrispondente alla pagina corrente
function setActiveNav() {
  const path = window.location.pathname;
  const file = path.split("/").pop() || "index.html";
  document.querySelectorAll(".nav-links a").forEach((a) => {
    const href = a.getAttribute("href");
    if (href === file || (file === "index.html" && href === "index.html")) {
      a.classList.add("active");
    }
  });
}

// Valida email semplice
function validaEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function mostraEsito(id, tipo, testo) {
  const el = document.getElementById(id);
  el.className = "field-hint " + (tipo === "ok" ? "ok" : "err");
  el.textContent = testo;
  el.style.display = "block";
}

function nascondiEsito(id) {
  const el = document.getElementById(id);
  if (el) el.style.display = "none";
}

async function inviaForm(formId, endpoint, campi, esitoId, redirectMsg) {
  const form = document.getElementById(formId);
  const btn = form.querySelector("button[type='submit']");
  const testoBtnOrig = btn.textContent;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    nascondiEsito(esitoId);

    const dati = {};
    campi.forEach((c) => {
      const el = form.elements[c];
      dati[c] = el ? el.value.trim() : "";
    });

    // Validazione base
    let mancanti = [];
    if (!dati.nome) mancanti.push("Nome");
    if (!dati.email) mancanti.push("Email");
    if (!validaEmail(dati.email)) mancanti.push("Email valida");

    if (mancanti.length) {
      mostraEsito(esitoId, "err", "Compila correttamente: " + mancanti.join(", "));
      return;
    }

    btn.disabled = true;
    btn.textContent = "Invio in corso...";

    try {
      const res = await fetch(API_URL + endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dati),
      });
      const body = await res.json();

      if (res.ok && body.esito === "ok") {
        mostraEsito(esitoId, "ok", body.messaggio || "Inviato con successo.");
        form.reset();
        if (redirectMsg) {
          setTimeout(() => alert(redirectMsg), 300);
        }
      } else {
        mostraEsito(esitoId, "err", body.errore || "Errore durante l'invio.");
      }
    } catch (err) {
      mostraEsito(esitoId, "err", "Impossibile contattare il server. Assicurati che l'API sia attiva su " + API_URL);
      console.error(err);
    } finally {
      btn.disabled = false;
      btn.textContent = testoBtnOrig;
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setActiveNav();
});
