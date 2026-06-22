// ── Constants ────────────────────────────────────────────────────────────────
const API_BASE = "";

// ── DOM refs ─────────────────────────────────────────────────────────────────
const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const uploadStatus = document.getElementById("uploadStatus");
const refreshDocsBtn = document.getElementById("refreshDocsBtn");
const documentList = document.getElementById("documentList");
const questionInput = document.getElementById("questionInput");
const askBtn = document.getElementById("askBtn");
const answerStatus = document.getElementById("answerStatus");
const answerContainer = document.getElementById("answerContainer");
const answerText = document.getElementById("answerText");
const answerMeta = document.getElementById("answerMeta");
const citationsList = document.getElementById("citationsList");
const demoQ1 = document.getElementById("demoQ1");
const demoQ2 = document.getElementById("demoQ2");

// ── Helpers ──────────────────────────────────────────────────────────────────

/** Thin wrapper around fetch that sets JSON headers and handles errors. */
async function apiFetch(url, options = {}) {
  const res = await fetch(API_BASE + url, options);
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail || `Request failed (${res.status})`);
  }
  if (res.status === 204) return null;
  return res.json();
}

/** Show a short-lived status message. */
function showStatus(el, message, type) {
  el.textContent = message;
  el.className = `mt-3 text-sm font-medium ${type === "error" ? "text-red-600" : "text-emerald-600"}`;
  el.classList.remove("hidden");
  // auto-hide success messages after 4s
  if (type === "success") {
    setTimeout(() => el.classList.add("hidden"), 4000);
  }
}

/** Toggle button disabled state + spinner text. */
function setLoading(btn, loading) {
  btn.disabled = loading;
}

// ── Document list ────────────────────────────────────────────────────────────

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  return (bytes / 1024).toFixed(1) + " KB";
}

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}

async function loadDocuments() {
  try {
    const docs = await apiFetch("/documents?limit=50");
    renderDocuments(docs);
  } catch (err) {
    documentList.innerHTML = `<p class="text-sm text-red-500">Failed to load documents: ${err.message}</p>`;
  }
}

function renderDocuments(docs) {
  if (!docs || docs.length === 0) {
    documentList.innerHTML = `<p class="text-sm text-gray-400">No documents yet. Upload one above.</p>`;
    return;
  }

  documentList.innerHTML = docs
    .map(
      (doc) => `
    <div class="flex items-start justify-between border border-gray-100 rounded-lg p-4 bg-gray-50/50">
      <div class="min-w-0 flex-1 mr-3">
        <p class="text-sm font-medium text-gray-900 truncate" title="${escapeHtml(doc.filename)}">${escapeHtml(doc.filename)}</p>
        <div class="flex flex-wrap gap-x-3 gap-y-0.5 mt-1 text-xs text-gray-500">
          <span class="inline-flex items-center px-1.5 py-0.5 rounded-full text-xs font-medium ${doc.status === "processed" ? "bg-emerald-100 text-emerald-700" : "bg-yellow-100 text-yellow-700"}">${escapeHtml(doc.status)}</span>
          <span>${escapeHtml(doc.content_type)}</span>
          <span>${formatBytes(doc.file_size_bytes)}</span>
          <span>${doc.chunk_count} chunk${doc.chunk_count !== 1 ? "s" : ""}</span>
          <span>${formatDate(doc.created_at)}</span>
        </div>
      </div>
      <button
        onclick="deleteDocument('${doc.id}', '${escapeAttr(doc.filename)}')"
        class="shrink-0 text-red-500 hover:text-red-700 text-xs font-medium transition-colors"
      >
        Delete
      </button>
    </div>`,
    )
    .join("");
}

async function deleteDocument(id, filename) {
  if (!confirm(`Delete "${filename}"? This will also delete all its chunks.`))
    return;
  try {
    await apiFetch(`/documents/${id}`, { method: "DELETE" });
    showStatus(uploadStatus, `Deleted "${filename}".`, "success");
    await loadDocuments();
  } catch (err) {
    showStatus(uploadStatus, `Delete failed: ${err.message}`, "error");
  }
}

// ── Upload ───────────────────────────────────────────────────────────────────

async function uploadDocument() {
  const file = fileInput.files[0];
  if (!file) {
    showStatus(uploadStatus, "Please select a file first.", "error");
    return;
  }

  setLoading(uploadBtn, true);
  showStatus(uploadStatus, "Uploading...", "info");
  uploadStatus.className = "mt-3 text-sm text-gray-500";

  try {
    const formData = new FormData();
    formData.append("file", file);
    await apiFetch("/documents", { method: "POST", body: formData });
    showStatus(uploadStatus, `Uploaded "${file.name}".`, "success");
    fileInput.value = "";
    await loadDocuments();
  } catch (err) {
    showStatus(uploadStatus, `Upload failed: ${err.message}`, "error");
  } finally {
    setLoading(uploadBtn, false);
  }
}

// ── Ask ──────────────────────────────────────────────────────────────────────

async function askQuestion() {
  const question = questionInput.value.trim();
  if (!question) {
    showStatus(answerStatus, "Please type a question.", "error");
    return;
  }

  setLoading(askBtn, true);
  showStatus(answerStatus, "Thinking...", "info");
  answerStatus.className = "mt-3 text-sm text-gray-500";
  answerContainer.classList.add("hidden");

  try {
    const data = await apiFetch("/answers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        top_k: 5,
        max_distance: 0.8,
        retrieval_mode: "hybrid",
      }),
    });
    renderAnswer(data);
    answerStatus.classList.add("hidden");
  } catch (err) {
    showStatus(answerStatus, `Request failed: ${err.message}`, "error");
  } finally {
    setLoading(askBtn, false);
  }
}

function renderAnswer(data) {
  answerContainer.classList.remove("hidden");

  // Answer text or fallback
  if (data.answer) {
    answerText.textContent = data.answer;
    answerText.className =
      "text-sm text-gray-700 leading-relaxed bg-gray-50 rounded-lg p-4";
  } else {
    answerText.textContent =
      data.fallback_reason || "No answer could be generated.";
    answerText.className =
      "text-sm text-yellow-700 italic bg-yellow-50 rounded-lg p-4";
  }

  // Meta info
  let metaHtml = "";
  if (data.confidence != null) {
    metaHtml += `<p>Confidence: ${(data.confidence * 100).toFixed(0)}%</p>`;
  }
  if (data.reasoning_summary) {
    metaHtml += `<p>Reasoning: ${escapeHtml(data.reasoning_summary)}</p>`;
  }
  metaHtml += `<p>Retrieved chunks: ${data.retrieved_chunks} &middot; Used: ${data.used_chunks}</p>`;
  if (data.fallback_reason && !data.answer) {
    metaHtml += `<p class="text-yellow-600 font-medium">Fallback: ${escapeHtml(data.fallback_reason)}</p>`;
  }
  answerMeta.innerHTML = metaHtml;

  // Citations
  if (data.citations && data.citations.length > 0) {
    citationsList.innerHTML = data.citations
      .map(
        (c) => `
      <div class="border border-gray-200 rounded-lg p-3 bg-gray-50/70">
        <div class="flex items-center gap-2 mb-1">
          <span class="inline-flex items-center justify-center w-5 h-5 rounded-full bg-indigo-100 text-indigo-700 text-xs font-bold">${c.source_number}</span>
          <span class="text-sm font-medium text-gray-800 truncate">${escapeHtml(c.document_filename)}</span>
        </div>
        <div class="text-xs text-gray-500 space-x-3">
          <span>Chunk #${c.chunk_index}</span>
          <span>Distance: ${c.distance.toFixed(3)}</span>
          <span>Similarity: ${c.similarity.toFixed(3)}</span>
        </div>
      </div>`,
      )
      .join("");
  } else {
    citationsList.innerHTML = `<p class="text-xs text-gray-400">No citations available.</p>`;
  }
}

// ── HTML escaping ────────────────────────────────────────────────────────────

function escapeHtml(str) {
  const div = document.createElement("div");
  div.appendChild(document.createTextNode(str));
  return div.innerHTML;
}

function escapeAttr(str) {
  return str.replace(/'/g, "\\'");
}

// ── Event listeners ──────────────────────────────────────────────────────────

uploadBtn.addEventListener("click", uploadDocument);
refreshDocsBtn.addEventListener("click", loadDocuments);
askBtn.addEventListener("click", askQuestion);

demoQ1.addEventListener("click", () => {
  questionInput.value = "What is the refund period?";
});
demoQ2.addEventListener("click", () => {
  questionInput.value = "How long does standard shipping take?";
});

questionInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    askQuestion();
  }
});

// ── Init ─────────────────────────────────────────────────────────────────────

loadDocuments();
