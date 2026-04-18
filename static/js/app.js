/* ═══════════════════════════════════════════════════════════════
   CodeFlow AI — Frontend Application v2
   All features wired and working:
   - Parse & Flowchart generation
   - Natural Language → Code (AI)
   - AI Review, Tests, Explain, Optimize
   - Export SVG
   - Zoom controls
   - Examples modal
   - Settings / API key persistence
   ═══════════════════════════════════════════════════════════════ */

// ── State ──────────────────────────────────────────────────────
let editor;                         // CodeMirror instance
let currentMermaid = '';            // Current Mermaid source
let currentNodeData = {};           // Node meta from backend
let currentCode = '';               // Last parsed code text
let zoomLevel = 1;                  // Flowchart zoom factor

// API key from localStorage
let apiKey = localStorage.getItem('codeflow_api_key') || '';

// ── Example Programs ───────────────────────────────────────────
const EXAMPLES = [
    {
        name: '🔢 Prime Check',
        desc: 'Check if a number is prime',
        code: `#include <iostream>
using namespace std;
int main() {
    int n, flag = 1;
    cin >> n;
    for (int i = 2; i <= n / 2; i++) {
        if (n % i == 0) {
            flag = 0;
            break;
        }
    }
    if (flag == 1)
        cout << "Prime";
    else
        cout << "Not Prime";
    return 0;
}`
    },
    {
        name: '📐 Fibonacci',
        desc: 'Print first N Fibonacci numbers',
        code: `#include <iostream>
using namespace std;
int main() {
    int n, a = 0, b = 1, next;
    cin >> n;
    for (int i = 0; i < n; i++) {
        cout << a << " ";
        next = a + b;
        a = b;
        b = next;
    }
    return 0;
}`
    },
    {
        name: '🔃 Bubble Sort',
        desc: 'Sort array using bubble sort',
        code: `#include <iostream>
using namespace std;
int main() {
    int n;
    cin >> n;
    int arr[100];
    for (int i = 0; i < n; i++) cin >> arr[i];
    for (int i = 0; i < n - 1; i++) {
        for (int j = 0; j < n - i - 1; j++) {
            if (arr[j] > arr[j + 1]) {
                int temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
    for (int i = 0; i < n; i++) cout << arr[i] << " ";
    return 0;
}`
    },
    {
        name: '🧮 Factorial',
        desc: 'Compute factorial of N',
        code: `#include <iostream>
using namespace std;
int main() {
    int n;
    long long result = 1;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        result = result * i;
    }
    cout << result;
    return 0;
}`
    },
    {
        name: '🎓 Grade Calculator',
        desc: 'Assign letter grades using if-else',
        code: `#include <iostream>
using namespace std;
int main() {
    int marks;
    cin >> marks;
    if (marks >= 90) {
        cout << "A";
    } else if (marks >= 80) {
        cout << "B";
    } else if (marks >= 70) {
        cout << "C";
    } else if (marks >= 60) {
        cout << "D";
    } else {
        cout << "F";
    }
    return 0;
}`
    },
    {
        name: '➕ Sum with While',
        desc: 'Sum numbers until 0 is entered',
        code: `#include <iostream>
using namespace std;
int main() {
    int num, sum = 0;
    cin >> num;
    while (num != 0) {
        sum = sum + num;
        cin >> num;
    }
    cout << sum;
    return 0;
}`
    },
    {
        name: '📋 Do-While Menu',
        desc: 'Menu-driven program with do-while',
        code: `#include <iostream>
using namespace std;
int main() {
    int choice;
    do {
        cout << "1.Add 2.Sub 3.Exit: ";
        cin >> choice;
        if (choice == 1) {
            cout << "Add selected";
        } else if (choice == 2) {
            cout << "Sub selected";
        }
    } while (choice != 3);
    return 0;
}`
    },
    {
        name: '📅 Day of Week',
        desc: 'Day name using switch-case',
        code: `#include <iostream>
using namespace std;
int main() {
    int day;
    cin >> day;
    switch (day) {
        case 1:
            cout << "Monday";
            break;
        case 2:
            cout << "Tuesday";
            break;
        case 3:
            cout << "Wednesday";
            break;
        case 4:
            cout << "Thursday";
            break;
        case 5:
            cout << "Friday";
            break;
        default:
            cout << "Weekend";
            break;
    }
    return 0;
}`
    }
];

// ── Initialisation ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initEditor();
    initMermaid();
    initListeners();
    loadDefaultCode();
    updateApiKeyStatus();
});

function initEditor() {
    editor = CodeMirror.fromTextArea(document.getElementById('code-input'), {
        mode: 'text/x-c++src',
        theme: 'material-darker',
        lineNumbers: true,
        matchBrackets: true,
        autoCloseBrackets: true,
        indentUnit: 4,
        tabSize: 4,
        lineWrapping: true,
        extraKeys: {
            'Ctrl-Enter': handleParse,
            'Tab': (cm) => cm.execCommand('insertSoftTab'),
        },
    });
    editor.setSize('100%', '100%');
}

function initMermaid() {
    mermaid.initialize({
        startOnLoad: false,
        theme: 'dark',
        themeVariables: {
            darkMode: true,
            primaryColor: '#6366f1',
            primaryTextColor: '#e2e8f0',
            primaryBorderColor: '#4f46e5',
            lineColor: '#6366f1',
            secondaryColor: '#1e1b4b',
            tertiaryColor: '#0f172a',
            edgeLabelBackground: '#0f172a',
            fontFamily: 'Inter, sans-serif',
            fontSize: '13px',
            clusterBkg: '#0f172a',
        },
        flowchart: {
            useMaxWidth: false,
            htmlLabels: true,
            curve: 'basis',
            padding: 16,
        },
        securityLevel: 'loose',
    });
}

function initListeners() {
    // Main action buttons
    $('btn-parse').addEventListener('click', handleParse);
    $('btn-nl-generate').addEventListener('click', handleNLGenerate);
    $('btn-ai-review').addEventListener('click', handleAIReview);
    $('btn-ai-tests').addEventListener('click', handleAITests);
    $('btn-ai-explain').addEventListener('click', handleAIExplain);
    $('btn-ai-optimize').addEventListener('click', handleAIOptimize);

    // Clear editor button
    $('btn-clear').addEventListener('click', () => {
        if (editor.getValue().trim()) {
            editor.setValue('');
            editor.focus();
            toast('Editor cleared', 'info');
        }
    });

    // NL input — Enter to generate
    $('nl-input').addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleNLGenerate();
        }
    });

    // Settings modal
    $('btn-settings').addEventListener('click', () => showModal('settings-modal'));
    $('btn-close-settings').addEventListener('click', () => hideModal('settings-modal'));
    $('btn-save-key').addEventListener('click', saveApiKey);

    // Examples modal
    $('btn-examples').addEventListener('click', () => {
        renderExamples();
        showModal('examples-modal');
    });
    $('btn-close-examples').addEventListener('click', () => hideModal('examples-modal'));

    // Zoom buttons
    $('btn-zoom-in').addEventListener('click', () => setZoom(zoomLevel + 0.15));
    $('btn-zoom-out').addEventListener('click', () => setZoom(zoomLevel - 0.15));
    $('btn-zoom-reset').addEventListener('click', () => setZoom(1));

    // Export SVG
    $('btn-export-svg').addEventListener('click', exportSVG);

    // Tab switching
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // Close modals on backdrop click
    document.querySelectorAll('.modal-overlay').forEach(m => {
        m.addEventListener('click', e => { if (e.target === m) hideModal(m.id); });
    });

    // Keyboard shortcut: Ctrl+Enter to parse
    document.addEventListener('keydown', e => {
        if (e.ctrlKey && e.key === 'Enter') { e.preventDefault(); handleParse(); }
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal-overlay').forEach(m => {
                if (m.style.display !== 'none') hideModal(m.id);
            });
        }
    });

    // Restore saved API key to input field
    if (apiKey) {
        $('api-key-input').value = apiKey;
    }
}

function loadDefaultCode() {
    editor.setValue(EXAMPLES[0].code);
}

// ── Utility ────────────────────────────────────────────────────
function $(id) { return document.getElementById(id); }

function showModal(id) {
    $(id).style.display = 'flex';
    // Trap focus inside modal
    const focusable = $(id).querySelector('input, button');
    if (focusable) setTimeout(() => focusable.focus(), 50);
}

function hideModal(id) {
    $(id).style.display = 'none';
}

function showLoading(msg, sub) {
    $('loading-text').textContent = msg || 'Processing…';
    $('loading-sub').textContent = sub || '';
    $('loading-overlay').style.display = 'flex';
}

function hideLoading() {
    $('loading-overlay').style.display = 'none';
}

function toast(message, type = 'info') {
    const icons = { success: '✓', error: '✕', info: 'ℹ' };
    const t = document.createElement('div');
    t.className = `toast ${type}`;
    t.innerHTML = `<span style="font-weight:700;">${icons[type] || ''}</span> ${escHtml(message)}`;
    $('toast-container').appendChild(t);
    setTimeout(() => {
        t.style.animation = 'none';
        t.style.opacity = '0';
        t.style.transform = 'translateX(110px)';
        t.style.transition = 'all .3s';
        setTimeout(() => t.remove(), 300);
    }, 3800);
}

function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function switchTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(b =>
        b.classList.toggle('active', b.dataset.tab === tab));
    document.querySelectorAll('.tab-pane').forEach(p =>
        p.classList.toggle('active', p.id === `tab-${tab}`));
}

function setZoom(level) {
    zoomLevel = Math.max(0.25, Math.min(3.5, level));
    const el = $('flowchart-render');
    if (el) el.style.transform = `scale(${zoomLevel})`;
}

function updateApiKeyStatus() {
    if (apiKey) {
        $('header-status-text').textContent = 'AI Ready';
    } else {
        $('header-status-text').textContent = 'Set API Key';
    }
}

function saveApiKey() {
    const key = $('api-key-input').value.trim();
    if (!key) { toast('Please enter an API key', 'error'); return; }
    apiKey = key;
    localStorage.setItem('codeflow_api_key', key);

    const statusRow = $('key-status-row');
    const statusEl = $('key-status');
    statusRow.style.display = 'flex';
    statusEl.textContent = 'API key saved successfully!';
    statusEl.style.color = '#10b981';

    updateApiKeyStatus();
    toast('API key saved!', 'success');
    setTimeout(() => hideModal('settings-modal'), 900);
}

function exportSVG() {
    const svg = $('flowchart-render').querySelector('svg');
    if (!svg) { toast('Generate a flowchart first', 'error'); return; }
    const blob = new Blob([svg.outerHTML], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'codeflow-diagram.svg';
    a.click();
    URL.revokeObjectURL(url);
    toast('SVG exported!', 'success');
}

// ── Core: Parse & Generate ─────────────────────────────────────
async function handleParse() {
    const code = editor.getValue();
    if (!code.trim()) { toast('Please enter some code', 'error'); return; }
    currentCode = code;

    showLoading('Parsing & generating flowchart…', 'Building AST and TAC…');
    try {
        const res = await fetch('/api/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code }),
        });
        const data = await res.json();

        if (!data.success) {
            toast(data.error || 'Parse failed', 'error');
            return;
        }

        // Render flowchart
        await renderFlowchart(data.mermaid);
        currentNodeData = data.node_data || {};

        // Populate analysis tab
        renderAnalysis(data);

        // Populate TAC tab
        renderTAC(data.tac);

        // Show metrics
        renderMetrics(data.metrics);

        toast('Flowchart generated! ✓', 'success');
        switchTab('analysis');
    } catch (err) {
        toast('Network error: ' + err.message, 'error');
    } finally {
        hideLoading();
    }
}

// ── Render Mermaid Flowchart ───────────────────────────────────
async function renderFlowchart(mermaidCode) {
    currentMermaid = mermaidCode;
    const placeholder = $('flowchart-placeholder');
    const render = $('flowchart-render');

    render.innerHTML = '';

    try {
        const uniqueId = 'fc-' + Date.now();
        const { svg } = await mermaid.render(uniqueId, mermaidCode);
        render.innerHTML = svg;
        render.style.display = 'flex';
        placeholder.style.display = 'none';
        zoomLevel = 1;
        render.style.transform = 'scale(1)';
    } catch (err) {
        console.error('Mermaid render error:', err);
        render.innerHTML = `
            <div style="padding:20px;max-width:100%;">
                <div style="color:var(--rose);font-size:.82rem;font-weight:600;margin-bottom:8px;">⚠ Flowchart render error</div>
                <pre style="color:var(--text-dim);font-size:.75rem;white-space:pre-wrap;word-break:break-word;">${escHtml(String(err.message || err))}</pre>
                <details style="margin-top:12px;">
                    <summary style="color:var(--text-dim);font-size:.72rem;cursor:pointer;">View Mermaid source</summary>
                    <pre style="color:var(--text-dim);font-size:.72rem;margin-top:6px;white-space:pre-wrap;">${escHtml(mermaidCode)}</pre>
                </details>
            </div>`;
        render.style.display = 'flex';
        placeholder.style.display = 'none';
    }
}

// ── Render Analysis ────────────────────────────────────────────
function renderAnalysis(data) {
    let out = '';

    // Semantic results
    if (data.semantic_errors && data.semantic_errors.length) {
        out += '⚠️  SEMANTIC ERRORS:\n';
        data.semantic_errors.forEach(e => out += `   ❌ ${e}\n`);
        out += '\n';
    }
    if (data.semantic_warnings && data.semantic_warnings.length) {
        out += '⚡  WARNINGS:\n';
        data.semantic_warnings.forEach(w => out += `   ⚡ ${w}\n`);
        out += '\n';
    }
    if ((!data.semantic_errors || !data.semantic_errors.length) &&
        (!data.semantic_warnings || !data.semantic_warnings.length)) {
        out += '✅  Semantic analysis passed — no issues detected.\n\n';
    }

    // Tokens
    out += '── TOKENS ─────────────────────────────────────────\n';
    if (data.tokens && data.tokens.length) {
        const chunks = [];
        for (let i = 0; i < data.tokens.length; i += 8) {
            chunks.push(data.tokens.slice(i, i + 8).map(t => `${t.type}(${t.value})`).join('  '));
        }
        out += chunks.join('\n') + '\n\n';
    }

    // AST
    out += '── AST ─────────────────────────────────────────────\n';
    out += (data.ast_text || JSON.stringify(data.ast, null, 2)) + '\n';

    $('analysis-output').textContent = out;
}

// ── Render TAC ─────────────────────────────────────────────────
function renderTAC(lines) {
    if (!lines || !lines.length) {
        $('tac-output').textContent = 'No Three-Address Code generated for this program.';
        return;
    }
    $('tac-output').textContent = lines.join('\n');
}

// ── Render Metrics ─────────────────────────────────────────────
function renderMetrics(m) {
    if (!m) return;
    $('metrics-card').style.display = '';

    const score = m.health_score || 0;
    const scoreEl = $('health-score');
    scoreEl.textContent = `${score}/100`;

    if (score >= 80) {
        scoreEl.style.background = 'linear-gradient(135deg,#10b981,#22d3ee)';
    } else if (score >= 50) {
        scoreEl.style.background = 'linear-gradient(135deg,#f59e0b,#eab308)';
    } else {
        scoreEl.style.background = 'linear-gradient(135deg,#f43f5e,#ef4444)';
    }
    scoreEl.style.webkitBackgroundClip = 'text';
    scoreEl.style.webkitTextFillColor = 'transparent';

    const grid = $('metrics-grid');
    grid.innerHTML = '';
    const items = [
        { label: 'Complexity',  value: m.cyclomatic_complexity, icon: '🔀' },
        { label: 'Max Depth',   value: m.max_nesting_depth,      icon: '📏' },
        { label: 'Lines',       value: m.loc,                    icon: '📄' },
        { label: 'Variables',   value: m.variable_count,         icon: '📦' },
        { label: 'Loops',       value: m.loop_count,             icon: '🔁' },
        { label: 'Branches',    value: m.branch_count,           icon: '🌿' },
    ];
    items.forEach(it => {
        const d = document.createElement('div');
        d.className = 'metric-item';
        d.innerHTML = `
            <div class="metric-value">${it.value ?? '—'}</div>
            <div class="metric-label">${it.label}</div>`;
        grid.appendChild(d);
    });
}

// ── AI: Generate Code from Natural Language ────────────────────
async function handleNLGenerate() {
    const desc = $('nl-input').value.trim();
    if (!desc) { toast('Please describe what you want to generate', 'error'); return; }
    if (!apiKey) { showModal('settings-modal'); toast('Set your Gemini API key first', 'error'); return; }

    showLoading('AI is generating code…', 'This may take a few seconds');
    try {
        const res = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-API-Key': apiKey },
            body: JSON.stringify({ description: desc }),
        });
        const data = await res.json();

        if (!data.success) {
            toast(data.error || 'Code generation failed', 'error');
            return;
        }

        editor.setValue(data.code);
        toast('Code generated! Auto-parsing…', 'success');
        $('nl-input').value = '';

        // Auto-parse and generate flowchart
        await handleParse();
    } catch (err) {
        toast('Error: ' + err.message, 'error');
    } finally {
        hideLoading();
    }
}

// ── AI: Code Review ────────────────────────────────────────────
async function handleAIReview() {
    const code = editor.getValue();
    if (!code.trim()) { toast('No code to review', 'error'); return; }
    if (!apiKey) { showModal('settings-modal'); toast('Set your API key first', 'error'); return; }

    switchTab('review');
    $('review-output').innerHTML = '<div class="ai-output-empty"><div class="spinner" style="width:20px;height:20px;margin:0;"></div> AI is reviewing your code…</div>';
    showLoading('AI is reviewing your code…', 'Detecting bugs and issues');

    try {
        const res = await fetch('/api/review', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-API-Key': apiKey },
            body: JSON.stringify({ code }),
        });
        const data = await res.json();

        if (!data.success) { toast(data.error || 'Review failed', 'error'); return; }

        const container = $('review-output');

        if (!data.issues || !data.issues.length) {
            container.innerHTML = `
                <div class="issue-card severity-low">
                    <div class="issue-msg">✅ No issues found — your code looks clean and well-written!</div>
                </div>`;
            toast('Code review complete — no issues found!', 'success');
            return;
        }

        container.innerHTML = data.issues.map(iss => `
            <div class="issue-card severity-${escHtml(iss.severity || 'low')}">
                <div class="issue-header">
                    <span class="issue-type ${escHtml(iss.type || 'info')}">${escHtml(iss.type || 'info')}</span>
                    ${iss.line ? `<span class="issue-line">Line ${escHtml(String(iss.line))}</span>` : ''}
                    <span style="margin-left:auto;font-size:.68rem;color:var(--text-dim);text-transform:uppercase;letter-spacing:.04em;">${escHtml(iss.severity || 'low')}</span>
                </div>
                <div class="issue-msg">${escHtml(iss.message || '')}</div>
                ${iss.fix ? `<div class="issue-fix">💡 ${escHtml(iss.fix)}</div>` : ''}
            </div>
        `).join('');

        const highCount = data.issues.filter(i => i.severity === 'high').length;
        toast(`Found ${data.issues.length} issue(s)${highCount ? ` — ${highCount} critical` : ''}`, highCount ? 'error' : 'info');
    } catch (err) {
        toast('Error: ' + err.message, 'error');
        $('review-output').innerHTML = `<div class="ai-output-empty">Error: ${escHtml(err.message)}</div>`;
    } finally {
        hideLoading();
    }
}

// ── AI: Test Cases ─────────────────────────────────────────────
async function handleAITests() {
    const code = editor.getValue();
    if (!code.trim()) { toast('No code to test', 'error'); return; }
    if (!apiKey) { showModal('settings-modal'); toast('Set your API key first', 'error'); return; }

    switchTab('tests');
    $('tests-output').innerHTML = '<div class="ai-output-empty"><div class="spinner" style="width:20px;height:20px;margin:0;"></div> Generating test cases…</div>';
    showLoading('AI is generating test cases…', 'Creating normal, edge, and boundary tests');

    try {
        const res = await fetch('/api/tests', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-API-Key': apiKey },
            body: JSON.stringify({ code }),
        });
        const data = await res.json();

        if (!data.success) { toast(data.error || 'Test generation failed', 'error'); return; }

        const container = $('tests-output');

        if (!data.tests || !data.tests.length) {
            container.innerHTML = '<div class="test-card">No test cases generated for this code.</div>';
            return;
        }

        container.innerHTML = data.tests.map((t, i) => `
            <div class="test-card">
                <div class="test-header">
                    <span class="test-title">Test ${i + 1}</span>
                    <span class="test-type ${escHtml(t.type || 'normal')}">${escHtml(t.type || 'normal')}</span>
                </div>
                ${t.description ? `<div class="test-desc">${escHtml(t.description)}</div>` : ''}
                <div class="test-row">
                    <span><span class="test-label">Input:</span> <span class="test-value">${escHtml(t.input || '(none)')}</span></span>
                    <span><span class="test-label">Expected:</span> <span class="test-value">${escHtml(t.expected_output || '—')}</span></span>
                </div>
            </div>
        `).join('');

        toast(`Generated ${data.tests.length} test case(s)`, 'success');
    } catch (err) {
        toast('Error: ' + err.message, 'error');
        $('tests-output').innerHTML = `<div class="ai-output-empty">Error: ${escHtml(err.message)}</div>`;
    } finally {
        hideLoading();
    }
}

// ── AI: Explain Flowchart Nodes ────────────────────────────────
async function handleAIExplain() {
    const code = editor.getValue();
    if (!code.trim()) { toast('No code to explain', 'error'); return; }
    if (!apiKey) { showModal('settings-modal'); toast('Set your API key first', 'error'); return; }

    // Collect non-trivial labels from node_data
    const labels = Object.values(currentNodeData)
        .map(d => d.label)
        .filter(l => l && l.trim() && !['Start', 'End', ' ', ''].includes(l.trim()));

    if (!labels.length) {
        toast('Generate the flowchart first (click "Generate Flowchart")', 'error');
        return;
    }

    switchTab('explain');
    $('explain-output').innerHTML = '<div class="ai-output-empty"><div class="spinner" style="width:20px;height:20px;margin:0;"></div> Explaining flowchart nodes…</div>';
    showLoading('AI is explaining each node…', `Analysing ${labels.length} flowchart nodes`);

    try {
        const res = await fetch('/api/explain', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-API-Key': apiKey },
            body: JSON.stringify({ code, labels }),
        });
        const data = await res.json();

        if (!data.success) { toast(data.error || 'Explain failed', 'error'); return; }

        const container = $('explain-output');
        const expl = data.explanations || {};

        container.innerHTML = labels.map(lbl => `
            <div class="explain-card">
                <div class="explain-label">${escHtml(lbl)}</div>
                <div class="explain-text">${escHtml(expl[lbl] || 'No explanation available.')}</div>
            </div>
        `).join('');

        toast(`Explained ${labels.length} node(s)!`, 'success');
    } catch (err) {
        toast('Error: ' + err.message, 'error');
        $('explain-output').innerHTML = `<div class="ai-output-empty">Error: ${escHtml(err.message)}</div>`;
    } finally {
        hideLoading();
    }
}

// ── AI: Optimization Suggestions ──────────────────────────────
async function handleAIOptimize() {
    const code = editor.getValue();
    if (!code.trim()) { toast('No code to optimize', 'error'); return; }
    if (!apiKey) { showModal('settings-modal'); toast('Set your API key first', 'error'); return; }

    switchTab('optimize');
    $('optimize-output').innerHTML = '<div class="ai-output-empty"><div class="spinner" style="width:20px;height:20px;margin:0;"></div> Analysing code for optimizations…</div>';
    showLoading('AI is generating optimizations…', 'Checking performance, readability, and best practices');

    try {
        const res = await fetch('/api/optimize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-API-Key': apiKey },
            body: JSON.stringify({ code }),
        });
        const data = await res.json();

        if (!data.success) { toast(data.error || 'Optimization failed', 'error'); return; }

        const container = $('optimize-output');
        const opts = data.suggestions || [];

        if (!opts.length) {
            container.innerHTML = `
                <div class="optimize-card">
                    <div class="optimize-msg">✅ Your code is already well-optimized! No suggestions at this time.</div>
                </div>`;
            toast('Code looks optimal!', 'success');
            return;
        }

        container.innerHTML = opts.map(opt => `
            <div class="optimize-card">
                <div class="optimize-header">
                    <span class="optimize-category ${escHtml(opt.category || 'best_practice')}">${escHtml(opt.category || 'best practice')}</span>
                    <span class="optimize-impact">Impact: <strong style="color:var(--text-bright);">${escHtml(opt.impact || 'medium')}</strong></span>
                </div>
                <div class="optimize-msg">${escHtml(opt.message || String(opt))}</div>
                ${(opt.current || opt.improved) ? `
                    <div class="optimize-diff">
                        ${opt.current ? `<div class="optimize-before"><div class="diff-label">Before</div>${escHtml(opt.current)}</div>` : ''}
                        ${opt.improved ? `<div class="optimize-after"><div class="diff-label">After</div>${escHtml(opt.improved)}</div>` : ''}
                    </div>` : ''}
            </div>
        `).join('');

        toast(`Found ${opts.length} optimization(s)!`, 'success');
    } catch (err) {
        toast('Error: ' + err.message, 'error');
        $('optimize-output').innerHTML = `<div class="ai-output-empty">Error: ${escHtml(err.message)}</div>`;
    } finally {
        hideLoading();
    }
}

// ── Examples ───────────────────────────────────────────────────
function renderExamples() {
    const grid = $('examples-grid');
    grid.innerHTML = EXAMPLES.map((ex, i) => `
        <div class="example-card" data-idx="${i}" role="button" tabindex="0">
            <div class="example-name">${ex.name}</div>
            <div class="example-desc">${escHtml(ex.desc)}</div>
        </div>
    `).join('');

    grid.querySelectorAll('.example-card').forEach(card => {
        const activate = () => {
            const idx = parseInt(card.dataset.idx);
            editor.setValue(EXAMPLES[idx].code);
            hideModal('examples-modal');
            toast(`Loaded "${EXAMPLES[idx].name}"`, 'info');
        };
        card.addEventListener('click', activate);
        card.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') activate(); });
    });
}
