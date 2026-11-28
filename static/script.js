const $ = (id) => document.getElementById(id);

const input = $("input");
const output = $("output");
const highlight = $("highlight");
const statusEl = $("status");

function updateCount() {
  const w = input.value.trim() ? input.value.trim().split(/\s+/).length : 0;
  $("in-count").textContent = w + (w === 1 ? " word" : " words");
}
input.addEventListener("input", updateCount);

// example chips
document.querySelectorAll(".chip").forEach((chip) => {
  chip.onclick = () => {
    input.value = chip.dataset.ex;
    updateCount();
    input.focus();
    runCorrect();
  };
});

$("clear-btn").onclick = () => {
  input.value = "";
  updateCount();
  output.value = "";
  highlight.innerHTML = "";
  $("stats").innerHTML = "";
  $("changes-wrap").classList.add("hidden");
  $("changes").querySelector("tbody").innerHTML = "";
  $("copy-btn").disabled = true;
  $("download-btn").disabled = true;
  statusEl.textContent = "";
  input.focus();
};

$("correct-btn").onclick = runCorrect;

async function runCorrect() {
  const text = input.value.trim();
  if (!text) { input.focus(); return; }

  statusEl.innerHTML = '<span class="spinner"></span>Correcting…';
  $("correct-btn").disabled = true;

  try {
    const res = await fetch("/api/correct", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Request failed");

    output.value = data.corrected;
    highlight.innerHTML = data.highlight || "(no changes)";
    renderStats(data.stats);
    renderChanges(data.changes);

    $("copy-btn").disabled = false;
    $("download-btn").disabled = false;
    statusEl.textContent = "Done ✓";
  } catch (e) {
    statusEl.textContent = "Error: " + e.message;
  } finally {
    $("correct-btn").disabled = false;
  }
}

function renderStats(s) {
  if (!s) { $("stats").innerHTML = ""; return; }
  $("stats").innerHTML = `
    <div class="stat"><b>${s.words}</b><span>words</span></div>
    <div class="stat"><b>${s.spelling}</b><span>spelling fixes</span></div>
    <div class="stat"><b>${s.grammar}</b><span>grammar fixes</span></div>`;
  const badge = $("engine-badge");
  const ai = (s.engine || "").toLowerCase().includes("ai");
  badge.innerHTML = '<span class="dot"></span>' +
    (ai ? "AI/ML T5 · active" : "engine: " + (s.engine || "—"));
  badge.classList.toggle("ready", ai);
}

function renderChanges(changes) {
  const tbody = $("changes").querySelector("tbody");
  tbody.innerHTML = "";
  if (!changes || !changes.length) {
    $("changes-wrap").classList.add("hidden");
    return;
  }
  changes.forEach((c, i) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${i + 1}</td>
      <td><span class="tag">${c.type}</span></td>
      <td><span class="del">${escapeHtml(c.from)}</span></td>
      <td><span class="ins">${escapeHtml(c.to)}</span></td>`;
    tbody.appendChild(tr);
  });
  $("changes-wrap").classList.remove("hidden");
}

function escapeHtml(s) {
  return (s || "").replace(/[&<>"']/g, (m) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

$("copy-btn").onclick = async () => {
  await navigator.clipboard.writeText(output.value);
  $("copy-btn").textContent = "✓ Copied";
  setTimeout(() => ($("copy-btn").textContent = "⧉ Copy"), 1200);
};

$("download-btn").onclick = () => {
  const blob = new Blob([output.value], { type: "text/plain" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "corrected_text.txt";
  a.click();
  URL.revokeObjectURL(a.href);
};

// engine status on load
fetch("/api/status").then(r => r.json()).then(s => {
  const badge = $("engine-badge");
  if (s.ml && s.ml.ready) {
    badge.innerHTML = '<span class="dot"></span>AI/ML T5 · ready';
    badge.classList.add("ready");
  } else if (s.ml) {
    badge.innerHTML = '<span class="dot"></span>AI/ML T5 · loads on first use';
  }
}).catch(() => {});

updateCount();
