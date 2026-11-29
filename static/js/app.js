/**
 * AI Text Summarizer — Frontend JavaScript
 * Handles all UI interactions and API communication.
 */

'use strict';

// ═══════════════════════════ Constants ══════════════════════════════════════
const API = {
  summarizeText:     '/api/summarize/text',
  summarizeDocument: '/api/summarize/document',
  history:           '/api/history',
  health:            '/api/health',
};

// ═══════════════════════════ State ══════════════════════════════════════════
let currentPage      = 1;
const PER_PAGE       = 8;
let selectedTextLen  = 'medium';
let selectedDocLen   = 'medium';
let selectedFile     = null;

// ═══════════════════════════ Init ═══════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
  applyStoredTheme();
  checkApiHealth();
  loadDashboardStats();
  bindAll();
});

// ═══════════════════════════ Navigation ════════════════════════════════════
function showSection(name) {
  document.querySelectorAll('.page-section').forEach(s => s.classList.remove('active'));
  const target = document.getElementById(name);
  if (target) {
    target.classList.add('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  if (name === 'history') loadHistory();
  document.getElementById('navLinks').classList.remove('open');
}

function setActiveNav(el) {
  document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
  if (el) el.classList.add('active');
}

// ═══════════════════════════ Bind Events ════════════════════════════════════
function bindAll() {
  // Dark-mode toggle
  document.getElementById('themeToggle').addEventListener('click', toggleTheme);

  // Mobile nav toggle
  document.getElementById('mobileToggle').addEventListener('click', () => {
    document.getElementById('navLinks').classList.toggle('open');
  });

  // Text input word count
  const textInput = document.getElementById('textInput');
  textInput.addEventListener('input', () => {
    const wc = countWords(textInput.value);
    const countEl = document.getElementById('inputWordCount');
    if (wc === 0) {
      countEl.textContent = '0 words (min 30)';
      countEl.style.color = '';
    } else if (wc < 30) {
      countEl.textContent = `${wc} / 30 words min`;
      countEl.style.color = '#f59e0b';
    } else {
      countEl.textContent = `${wc} words (ready)`;
      countEl.style.color = '#10b981';
    }
  });

  // Length selectors — text
  document.querySelectorAll('.length-btn:not(.doc-len)').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.length-btn:not(.doc-len)').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      selectedTextLen = btn.dataset.length;
    });
  });

  // Length selectors — document
  document.querySelectorAll('.length-btn.doc-len').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.length-btn.doc-len').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      selectedDocLen = btn.dataset.length;
    });
  });

  // Text summarise
  document.getElementById('summarizeTextBtn').addEventListener('click', handleTextSummarize);

  // Clear text
  document.getElementById('clearTextBtn').addEventListener('click', () => {
    document.getElementById('textInput').value = '';
    const countEl = document.getElementById('inputWordCount');
    countEl.textContent = '0 words (min 30)';
    countEl.style.color = '';
    document.getElementById('textOutputPanel').style.display = 'none';
  });

  // Copy text summary
  document.getElementById('copyTextBtn').addEventListener('click', () => {
    copyToClipboard(document.getElementById('textSummaryOutput').textContent);
  });

  // Download text summary
  document.getElementById('downloadTextBtn').addEventListener('click', () => {
    downloadTxt(document.getElementById('textSummaryOutput').textContent, 'summary.txt');
  });

  // Upload zone
  const uploadZone = document.getElementById('uploadZone');
  const fileInput  = document.getElementById('fileInput');
  uploadZone.addEventListener('click', () => fileInput.click());
  uploadZone.addEventListener('dragover', e => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
  uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
  uploadZone.addEventListener('drop', e => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleFileSelect(file);
  });
  fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) handleFileSelect(fileInput.files[0]);
  });

  // Remove file
  document.getElementById('removeFileBtn').addEventListener('click', () => {
    clearFileSelection();
  });

  // Summarise document
  document.getElementById('summarizeDocBtn').addEventListener('click', handleDocSummarize);

  // Copy doc summary
  document.getElementById('copyDocBtn').addEventListener('click', () => {
    copyToClipboard(document.getElementById('docSummaryOutput').textContent);
  });

  // Download doc summary
  document.getElementById('downloadDocBtn').addEventListener('click', () => {
    downloadTxt(document.getElementById('docSummaryOutput').textContent, 'document_summary.txt');
  });

  // Clear history
  document.getElementById('clearHistoryBtn').addEventListener('click', async () => {
    if (!confirm('Clear all summary history? This cannot be undone.')) return;
    try {
      const res = await fetch(API.history, { method: 'DELETE' });
      const data = await res.json();
      if (data.success) { showToast('History cleared', 'success'); loadHistory(); loadDashboardStats(); }
      else showToast(data.error || 'Failed to clear history', 'error');
    } catch { showToast('Network error', 'error'); }
  });
}

// ═══════════════════════════ Text Summarization ═════════════════════════════
async function handleTextSummarize() {
  const text = document.getElementById('textInput').value.trim();
  if (!text) { showToast('Please enter some text first.', 'warning'); return; }
  if (countWords(text) < 30) { showToast('Please enter at least 30 words.', 'warning'); return; }

  showLoading('textLoading');
  try {
    const res = await fetch(API.summarizeText, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, length: selectedTextLen }),
    });
    const data = await res.json();

    if (!res.ok || data.error) {
      showToast(data.error || 'Summarization failed.', 'error');
      return;
    }

    // Populate output
    document.getElementById('textSummaryOutput').textContent = data.summary;
    document.getElementById('textOrigWords').textContent = data.original_words;
    document.getElementById('textSumWords').textContent  = data.summary_words;
    document.getElementById('textReduction').textContent = `${data.reduction_percent}%`;
    document.getElementById('textOutputPanel').style.display = 'block';
    document.getElementById('textOutputPanel').scrollIntoView({ behavior: 'smooth', block: 'start' });

    showToast('Summary generated!', 'success');
    loadDashboardStats();
  } catch (err) {
    showToast('Network error. Is the backend running?', 'error');
    console.error(err);
  } finally {
    hideLoading('textLoading');
  }
}

// ═══════════════════════════ Document Summarization ═════════════════════════
function handleFileSelect(file) {
  const allowed = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'];
  const ext = file.name.split('.').pop().toLowerCase();
  if (!['pdf', 'docx', 'txt'].includes(ext)) {
    showToast('Unsupported file type. Use PDF, DOCX, or TXT.', 'error');
    return;
  }
  selectedFile = file;

  // Show file info
  document.getElementById('uploadZone').style.display = 'none';
  document.getElementById('fileInfo').style.display = 'block';
  document.getElementById('fileName').textContent = file.name;
  document.getElementById('fileSize').textContent = formatBytes(file.size);
  document.getElementById('fileIcon').className = `fas ${ext === 'pdf' ? 'fa-file-pdf' : ext === 'docx' ? 'fa-file-word' : 'fa-file-alt'}`;
  document.getElementById('summarizeDocBtn').disabled = false;
}

function clearFileSelection() {
  selectedFile = null;
  document.getElementById('fileInput').value = '';
  document.getElementById('uploadZone').style.display = 'block';
  document.getElementById('fileInfo').style.display = 'none';
  document.getElementById('summarizeDocBtn').disabled = true;
  document.getElementById('docOutputPanel').style.display = 'none';
}

async function handleDocSummarize() {
  if (!selectedFile) { showToast('Please select a file first.', 'warning'); return; }

  const formData = new FormData();
  formData.append('file', selectedFile);
  formData.append('length', selectedDocLen);

  showLoading('docLoading');
  try {
    const res = await fetch(API.summarizeDocument, { method: 'POST', body: formData });
    const data = await res.json();

    if (!res.ok || data.error) {
      showToast(data.error || 'Document summarization failed.', 'error');
      return;
    }

    document.getElementById('docSummaryOutput').textContent = data.summary;
    document.getElementById('docOrigWords').textContent = data.original_words;
    document.getElementById('docSumWords').textContent  = data.summary_words;
    document.getElementById('docReduction').textContent = `${data.reduction_percent}%`;
    document.getElementById('docOutputPanel').style.display = 'block';
    document.getElementById('docOutputPanel').scrollIntoView({ behavior: 'smooth', block: 'start' });

    showToast(`"${data.filename}" summarized!`, 'success');
    loadDashboardStats();
  } catch (err) {
    showToast('Network error. Is the backend running?', 'error');
    console.error(err);
  } finally {
    hideLoading('docLoading');
  }
}

// ═══════════════════════════ History ════════════════════════════════════════
async function loadHistory(page = 1) {
  currentPage = page;
  const list = document.getElementById('historyList');
  list.innerHTML = '<div class="empty-state"><i class="fas fa-spinner fa-spin"></i><p>Loading…</p></div>';

  try {
    const res  = await fetch(`${API.history}?page=${page}&per_page=${PER_PAGE}`);
    const data = await res.json();

    document.getElementById('historyCount').textContent =
      data.total ? `${data.total} summar${data.total !== 1 ? 'ies' : 'y'}` : '';

    if (!data.summaries || data.summaries.length === 0) {
      list.innerHTML = `
        <div class="empty-state">
          <i class="fas fa-clock-rotate-left"></i>
          <p>No summaries yet. Generate one to see it here!</p>
        </div>`;
      document.getElementById('pagination').innerHTML = '';
      return;
    }

    list.innerHTML = data.summaries.map(s => buildHistoryCard(s)).join('');

    // Bind delete buttons
    list.querySelectorAll('.del-btn').forEach(btn => {
      btn.addEventListener('click', () => deleteSummary(parseInt(btn.dataset.id)));
    });

    // Build pagination
    const totalPages = Math.ceil(data.total / PER_PAGE);
    renderPagination(totalPages);
  } catch (err) {
    list.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><p>Failed to load history.</p></div>';
    console.error(err);
  }
}

function buildHistoryCard(s) {
  const isDoc  = s.source_type === 'document';
  const badge  = isDoc ? 'badge-doc' : 'badge-text';
  const label  = isDoc ? '📄 Document' : '📝 Text';
  const fname  = s.filename ? `<span class="history-filename">${escHtml(s.filename)}</span>` : '';
  return `
    <div class="history-item">
      <div class="history-item-header">
        <div class="history-meta">
          <span class="history-badge ${badge}">${label}</span>
          ${fname}
          <span class="history-time">${formatDate(s.created_at)}</span>
        </div>
        <div class="history-actions">
          <button class="icon-btn" title="Copy summary" onclick="copyToClipboard(${JSON.stringify(s.summary)})"><i class="fas fa-copy"></i></button>
          <button class="icon-btn" title="Download" onclick="downloadTxt(${JSON.stringify(s.summary)}, 'summary_${s.id}.txt')"><i class="fas fa-download"></i></button>
          <button class="icon-btn danger del-btn" data-id="${s.id}" title="Delete"><i class="fas fa-trash"></i></button>
        </div>
      </div>
      <div class="history-summary">${escHtml(s.summary)}</div>
      <div class="history-stats">
        <span class="history-stat">📝 ${s.original_words} words → ${s.summary_words} words</span>
        <span class="history-stat">🗜 ${s.reduction_percent}% reduction</span>
        <span class="history-stat">📏 ${capitalize(s.length_option)}</span>
      </div>
    </div>`;
}

async function deleteSummary(id) {
  if (!confirm('Delete this summary?')) return;
  try {
    const res = await fetch(`${API.history}/${id}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.success) { showToast('Deleted', 'success'); loadHistory(currentPage); loadDashboardStats(); }
    else showToast(data.error || 'Delete failed', 'error');
  } catch { showToast('Network error', 'error'); }
}

function renderPagination(total) {
  const el = document.getElementById('pagination');
  if (total <= 1) { el.innerHTML = ''; return; }
  let html = '';
  for (let i = 1; i <= total; i++) {
    html += `<button class="page-btn${i === currentPage ? ' active' : ''}" onclick="loadHistory(${i})">${i}</button>`;
  }
  el.innerHTML = html;
}

// ═══════════════════════════ Dashboard Stats ════════════════════════════════
async function loadDashboardStats() {
  try {
    const res  = await fetch(`${API.history}?page=1&per_page=1000`);
    const data = await res.json();
    if (!data.success) return;

    const all  = data.summaries || [];
    const total = data.total || 0;
    const docs  = all.filter(s => s.source_type === 'document').length;
    const avgRed = total
      ? (all.reduce((acc, s) => acc + s.reduction_percent, 0) / all.length).toFixed(1) + '%'
      : '—';

    document.getElementById('statTotal').textContent   = total;
    document.getElementById('statDocs').textContent    = docs;
    document.getElementById('statReduction').textContent = avgRed;
  } catch {}
}

// ═══════════════════════════ Health Check ═══════════════════════════════════
async function checkApiHealth() {
  const el = document.getElementById('modelStatus');
  try {
    const res  = await fetch(API.health);
    const data = await res.json();
    el.textContent = data.model_loaded ? 'Ready ✓' : 'Extractive';
  } catch {
    el.textContent = 'Offline';
  }
}

// ═══════════════════════════ Dark Mode ══════════════════════════════════════
function toggleTheme() {
  const html  = document.documentElement;
  const dark  = html.getAttribute('data-theme') === 'dark';
  const next  = dark ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  document.getElementById('themeIcon').className = next === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
}

function applyStoredTheme() {
  const theme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', theme);
  document.getElementById('themeIcon').className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
}

// ═══════════════════════════ Loading Overlay ════════════════════════════════
function showLoading(id) { document.getElementById(id).style.display = 'grid'; }
function hideLoading(id) { document.getElementById(id).style.display = 'none'; }

// ═══════════════════════════ Toast Notifications ════════════════════════════
let _toastTimer;
function showToast(msg, type = 'info') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className   = `toast ${type} show`;
  clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => el.classList.remove('show'), 3500);
}

// ═══════════════════════════ Utility Helpers ════════════════════════════════
function copyToClipboard(text) {
  navigator.clipboard.writeText(text)
    .then(() => showToast('Copied to clipboard!', 'success'))
    .catch(() => showToast('Copy failed', 'error'));
}

function downloadTxt(text, filename) {
  const blob = new Blob([text], { type: 'text/plain' });
  const url  = URL.createObjectURL(blob);
  const a    = Object.assign(document.createElement('a'), { href: url, download: filename });
  a.click();
  URL.revokeObjectURL(url);
  showToast('Downloaded!', 'success');
}

function countWords(str) {
  return str.trim() ? str.trim().split(/\s+/).length : 0;
}

function formatBytes(bytes) {
  if (bytes < 1024)        return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(str) {
  if (!str) return '';
  const d = new Date(str.replace(' ', 'T'));
  return isNaN(d) ? str : d.toLocaleString();
}

function capitalize(str) {
  return str ? str[0].toUpperCase() + str.slice(1) : '';
}

function escHtml(str) {
  const div = document.createElement('div');
  div.appendChild(document.createTextNode(str));
  return div.innerHTML;
}
