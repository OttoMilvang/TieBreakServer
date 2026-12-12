// Small helpers shared by the Gacrux calculator pages.

export const $ = id => document.getElementById(id);

// Escape text for use in HTML
export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, ch => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]
  ));
}

// Status line (#status): kind is "error" or "info"
export function showStatus(kind, title, messages = []) {
  const box = $("status");
  const list = messages.length ? "<ul>" + messages.map(m => `<li>${esc(m)}</li>`).join("") + "</ul>" : "";
  box.className = "status " + kind;
  box.innerHTML = `<strong>${esc(title)}</strong>${list}`;
  box.hidden = false;
}

export function clearStatus() {
  $("status").hidden = true;
}

export function showError(err) {
  if (err && err.code !== undefined && Array.isArray(err.messages)) {
    showStatus("error", err.code ? `Error ${err.code}` : "Error", err.messages);
  } else {
    showStatus("error", "Error", [(err && err.message) || String(err)]);
    console.error(err);
  }
}

// File input (#file) and drop zone (#dropzone): calls onFile(file)
export function setupFileInput(onFile) {
  const drop = $("dropzone");
  $("file").addEventListener("change", e => onFile(e.target.files[0]));
  ["dragenter", "dragover"].forEach(type => drop.addEventListener(type, e => {
    e.preventDefault();
    drop.classList.add("over");
  }));
  ["dragleave", "drop"].forEach(type => drop.addEventListener(type, e => {
    e.preventDefault();
    drop.classList.remove("over");
  }));
  drop.addEventListener("drop", e => onFile(e.dataTransfer.files[0]));
}
