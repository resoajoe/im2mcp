/**
 * im2mcp.js — Browser SDK
 *
 * Provides two things:
 *
 *   1. resolve(address)       — convert an im: address to an MCP endpoint URL.
 *   2. Im2MCPWidget(options)  — mount a self-contained chat widget on any page.
 *
 * The widget talks to a running im2mcp client backend (client.py).
 * It has no external dependencies and requires no build step.
 *
 * Usage — drop-in widget:
 *
 *   <script type="module">
 *     import { Im2MCPWidget } from './im2mcp.js';
 *     new Im2MCPWidget({
 *       container: document.getElementById('chat'),
 *       api:       'http://127.0.0.1:3000',
 *       address:   'im:hello@localhost',   // optional pre-fill
 *       theme:     'light',                // 'light' | 'dark' | 'auto'
 *       accent:    '#0066cc',              // any CSS colour
 *     });
 *   </script>
 *
 * Usage — resolver only:
 *
 *   import { resolve, IMResolverError } from './im2mcp.js';
 *   const url = resolve('im:hello@localhost');
 *   // → 'http://localhost:8000/mcp/hello'
 *
 * MIT License — Copyright (c) 2026 Joe Cox
 */

'use strict';

// ── Resolver ──────────────────────────────────────────────────────────────────

const DEMO_PORT = 8000;
const PUBLIC_DEMO_ENDPOINTS = {
  'compare.ac': 'https://compare.ac/api/mcp',
};

// Mirrors the Python regex: alphanumeric + _ - . in local-part; DNS labels for host.
const IM_RE = /^im:([A-Za-z0-9][A-Za-z0-9_.\-]*[A-Za-z0-9]|[A-Za-z0-9])@([A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?)*)$/;

export class IMResolverError extends Error {
  constructor(message) {
    super(message);
    this.name = 'IMResolverError';
  }
}

/**
 * Convert an im: address to an MCP endpoint URL.
 *
 * @param {string} address  — e.g. "im:hello@localhost"
 * @param {object} [opts]
 * @param {boolean} [opts.allowRemote=false]  — allow non-localhost hosts
 *                                              (URL construction only, no connection made)
 * @returns {string} MCP endpoint URL
 * @throws {IMResolverError}
 */
export function resolve(address, { allowRemote = false } = {}) {
  if (typeof address !== 'string') throw new IMResolverError('Address must be a string.');
  address = address.trim();
  if (!address.startsWith('im:')) throw new IMResolverError("Address must start with 'im:'.");

  const m = IM_RE.exec(address);
  if (!m) throw new IMResolverError(
    `Invalid IM address '${address}'. Expected format: im:name@host`
  );

  const local = m[1];
  const host  = m[2].toLowerCase();

  if (local.includes('..')) throw new IMResolverError('Path traversal in local part is not allowed.');

  if (!allowRemote && host !== 'localhost') throw new IMResolverError(
    `Connections to '${host}' are not permitted. Only 'localhost' is allowed.`
  );

  return host === 'localhost'
    ? `http://${host}:${DEMO_PORT}/mcp/${local}`
    : `https://${host}/mcp/${local}`;
}

/**
 * Demo resolver: permits the explicit PUBLIC_DEMO_ENDPOINTS allowlist plus
 * localhost. Use this for the demo client; use resolve() for the strict
 * convention. Returns the endpoint the server publishes, not a guessed path.
 *
 * @param {string} address
 * @returns {string}
 */
export function resolveDemo(address) {
  if (typeof address === 'string') {
    const m = IM_RE.exec(address.trim());
    if (m) {
      const host = m[2].toLowerCase();
      if (PUBLIC_DEMO_ENDPOINTS[host]) return PUBLIC_DEMO_ENDPOINTS[host];
    }
  }
  return resolve(address);
}

// ── Widget ────────────────────────────────────────────────────────────────────

const WIDGET_CSS = `
:host {
  display: flex;
  flex-direction: column;
  height: 100%;
  font-family: system-ui, -apple-system, sans-serif;
  --w-bg:          var(--im2mcp-bg,          #ffffff);
  --w-fg:          var(--im2mcp-fg,          #111111);
  --w-muted:       var(--im2mcp-muted,       #666666);
  --w-border:      var(--im2mcp-border,      #dddddd);
  --w-input-bg:    var(--im2mcp-input-bg,    #fafafa);
  --w-bubble-user: var(--im2mcp-accent,      #111111);
  --w-bubble-ai:   var(--im2mcp-bubble-ai,   #f4f4f4);
  --w-tool-bg:     var(--im2mcp-tool-bg,     #f9f9f9);
  --w-tool-border: var(--im2mcp-tool-border, #e0e0e0);
  --w-radius:      var(--im2mcp-radius,      10px);
  --w-mono:        ui-monospace, monospace;
  box-sizing: border-box;
  background: var(--w-bg);
  color: var(--w-fg);
  border: 1px solid var(--w-border);
  border-radius: var(--w-radius);
  overflow: hidden;
}
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

.address-bar {
  display: flex;
  gap: 6px;
  padding: 10px 12px;
  border-bottom: 1px solid var(--w-border);
  flex-shrink: 0;
}
input {
  flex: 1;
  font-family: var(--w-mono);
  font-size: 0.85rem;
  padding: 6px 10px;
  border: 1px solid var(--w-border);
  border-radius: var(--w-radius);
  background: var(--w-input-bg);
  color: var(--w-fg);
  outline: none;
}
input:focus { border-color: var(--w-bubble-user); }
input:disabled { opacity: 0.5; }

button {
  font-family: system-ui, -apple-system, sans-serif;
  font-size: 0.8rem;
  padding: 6px 12px;
  border-radius: var(--w-radius);
  border: 1px solid var(--w-border);
  cursor: pointer;
  white-space: nowrap;
  transition: opacity 0.15s;
}
button:disabled { opacity: 0.4; cursor: default; }
.connect-btn {
  background: var(--w-bubble-user);
  color: var(--w-bg);
  border-color: var(--w-bubble-user);
  font-weight: 600;
}
.disconnect-btn {
  background: transparent;
  color: var(--w-muted);
  display: none;
}

.status {
  padding: 4px 12px;
  font-size: 0.72rem;
  font-family: var(--w-mono);
  color: var(--w-muted);
  border-bottom: 1px solid var(--w-border);
  min-height: 22px;
  flex-shrink: 0;
}
.status.error { color: #c0392b; }

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.placeholder {
  margin: auto;
  text-align: center;
  color: var(--w-muted);
  font-size: 0.82rem;
}
.placeholder .icon { font-size: 1.6rem; margin-bottom: 6px; }
.placeholder code {
  font-family: var(--w-mono);
  font-size: 0.75rem;
  padding: 1px 4px;
  background: var(--w-border);
  border-radius: 4px;
}

.bubble {
  max-width: 82%;
  padding: 8px 12px;
  border-radius: var(--w-radius);
  font-size: 0.85rem;
  line-height: 1.5;
  word-break: break-word;
}
.bubble.user {
  align-self: flex-end;
  background: var(--w-bubble-user);
  color: var(--w-bg);
}
.bubble.assistant {
  align-self: flex-start;
  background: var(--w-bubble-ai);
  color: var(--w-fg);
}
.thinking {
  align-self: flex-start;
  color: var(--w-muted);
  font-size: 0.75rem;
  font-style: italic;
}
details.tool-call {
  align-self: flex-start;
  max-width: 92%;
  border: 1px solid var(--w-tool-border);
  border-radius: var(--w-radius);
  background: var(--w-tool-bg);
  overflow: hidden;
  font-size: 0.75rem;
}
details.tool-call summary {
  padding: 5px 10px;
  cursor: pointer;
  color: var(--w-muted);
  font-family: var(--w-mono);
  list-style: none;
}
details.tool-call summary::before { content: "▶ "; font-size: 0.55rem; }
details.tool-call[open] summary::before { content: "▼ "; }
details.tool-call pre {
  padding: 6px 10px;
  border-top: 1px solid var(--w-tool-border);
  font-family: var(--w-mono);
  font-size: 0.7rem;
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--w-fg);
}

.input-area {
  display: flex;
  gap: 6px;
  padding: 10px 12px;
  border-top: 1px solid var(--w-border);
  flex-shrink: 0;
}
textarea {
  flex: 1;
  font-family: system-ui, -apple-system, sans-serif;
  font-size: 0.85rem;
  padding: 6px 10px;
  border: 1px solid var(--w-border);
  border-radius: var(--w-radius);
  background: var(--w-input-bg);
  color: var(--w-fg);
  outline: none;
  resize: none;
  height: 36px;
  max-height: 100px;
  overflow-y: auto;
}
textarea:focus { border-color: var(--w-bubble-user); }
textarea:disabled { opacity: 0.5; }
.send-btn {
  background: var(--w-bubble-user);
  color: var(--w-bg);
  border-color: var(--w-bubble-user);
  font-weight: 600;
}
`;

const WIDGET_HTML = `
<div class="address-bar">
  <input type="text" placeholder="im:hello@localhost"
         autocomplete="off" spellcheck="false" aria-label="IM address">
  <button class="connect-btn">Connect</button>
  <button class="disconnect-btn">Disconnect</button>
</div>
<div class="status" aria-live="polite"></div>
<div class="messages" role="log" aria-live="polite"></div>
<div class="input-area">
  <textarea placeholder="Say something…" maxlength="4000"
            rows="1" disabled aria-label="Message"></textarea>
  <button class="send-btn" disabled>Send</button>
</div>
`;

export class Im2MCPWidget {
  /**
   * @param {object} options
   * @param {HTMLElement} options.container  — element to mount the widget into
   * @param {string}  [options.api]          — im2mcp backend URL (default: http://127.0.0.1:3000)
   * @param {string}  [options.address]      — pre-fill the address bar
   * @param {string}  [options.theme]        — 'light' | 'dark' | 'auto' (default: 'auto')
   * @param {string}  [options.accent]       — accent/button colour (any CSS colour)
   * @param {string}  [options.borderRadius] — border radius (e.g. '8px')
   */
  constructor({ container, api = 'http://127.0.0.1:3000', address = '',
                theme = 'auto', accent = null, borderRadius = null } = {}) {
    if (!container) throw new Error('Im2MCPWidget requires a container element.');
    this._api      = api;
    this._session  = null;
    this._history  = [];

    // Build shadow DOM so widget styles never leak into the host page.
    const shadow = container.attachShadow({ mode: 'open' });
    const style  = document.createElement('style');
    style.textContent = WIDGET_CSS;
    const root = document.createElement('div');
    root.style.cssText = 'display:contents';
    root.innerHTML = WIDGET_HTML;  // static template string — no user data
    shadow.append(style, root);

    // Apply theme.
    this._applyTheme(shadow, theme, accent, borderRadius);

    // Wire up refs.
    this._input    = shadow.querySelector('input');
    this._connectBtn    = shadow.querySelector('.connect-btn');
    this._disconnectBtn = shadow.querySelector('.disconnect-btn');
    this._status   = shadow.querySelector('.status');
    this._messages = shadow.querySelector('.messages');
    this._textarea = shadow.querySelector('textarea');
    this._sendBtn  = shadow.querySelector('.send-btn');

    if (address) this._input.value = address;
    this._showPlaceholder();
    this._bindEvents();
  }

  _applyTheme(shadow, theme, accent, borderRadius) {
    const host = shadow.host;
    const dark = theme === 'dark' ||
      (theme === 'auto' && window.matchMedia('(prefers-color-scheme: dark)').matches);
    if (dark) {
      host.style.setProperty('--im2mcp-bg',         '#0e0e0e');
      host.style.setProperty('--im2mcp-fg',         '#f0f0f0');
      host.style.setProperty('--im2mcp-muted',      '#888888');
      host.style.setProperty('--im2mcp-border',     '#2a2a2a');
      host.style.setProperty('--im2mcp-input-bg',   '#1a1a1a');
      host.style.setProperty('--im2mcp-bubble-ai',  '#1c1c1c');
      host.style.setProperty('--im2mcp-tool-bg',    '#161616');
      host.style.setProperty('--im2mcp-tool-border','#2a2a2a');
      if (!accent) host.style.setProperty('--im2mcp-accent', '#f0f0f0');
    }
    if (accent)       host.style.setProperty('--im2mcp-accent', accent);
    if (borderRadius) host.style.setProperty('--im2mcp-radius', borderRadius);
  }

  _setStatus(text, isError = false) {
    this._status.textContent = text;
    this._status.className   = 'status' + (isError ? ' error' : '');
  }

  _showPlaceholder() {
    this._messages.textContent = '';
    const wrap = document.createElement('div');
    wrap.className = 'placeholder';
    const icon = document.createElement('div');
    icon.className = 'icon';
    icon.textContent = '💬';
    const p = document.createElement('p');
    p.textContent = 'Enter an IM address and press Connect.';
    const p2 = document.createElement('p');
    p2.style.marginTop = '4px';
    const code = document.createElement('code');
    code.textContent = this._input.placeholder;
    p2.appendChild(code);
    wrap.append(icon, p, p2);
    this._messages.appendChild(wrap);
  }

  _addBubble(role, text) {
    const div = document.createElement('div');
    div.className = `bubble ${role}`;
    div.textContent = text;
    this._messages.appendChild(div);
    this._messages.scrollTop = this._messages.scrollHeight;
    return div;
  }

  _addToolCall(tool, args, result) {
    const details  = document.createElement('details');
    details.className = 'tool-call';
    const summary  = document.createElement('summary');
    summary.textContent = `tool: ${tool}`;
    const pre = document.createElement('pre');
    pre.textContent = 'args:   ' + JSON.stringify(args, null, 2) + '\nresult: ' + result;
    details.append(summary, pre);
    this._messages.appendChild(details);
    this._messages.scrollTop = this._messages.scrollHeight;
  }

  _addThinking() {
    const div = document.createElement('div');
    div.className = 'thinking';
    div.textContent = 'thinking…';
    this._messages.appendChild(div);
    this._messages.scrollTop = this._messages.scrollHeight;
    return div;
  }

  _setConnected(connected) {
    this._input.disabled               = connected;
    this._connectBtn.style.display     = connected ? 'none' : '';
    this._disconnectBtn.style.display  = connected ? 'inline-block' : 'none';
    this._textarea.disabled            = !connected;
    this._sendBtn.disabled             = !connected;
    if (!connected) this._textarea.value = '';
  }

  async _post(path, data) {
    const ctrl  = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 60000);
    try {
      const r = await fetch(this._api + path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
        signal: ctrl.signal,
      });
      return r.json();
    } finally {
      clearTimeout(timer);
    }
  }

  async connect(address) {
    address = address || this._input.value.trim();
    if (!address) return;
    this._connectBtn.disabled = true;
    this._setStatus('Connecting…');
    try {
      const res = await this._post('/api/connect', { address });
      if (!res.ok) { this._setStatus(res.error, true); return; }
      this._session = res.session_id;
      this._history = [];
      this._messages.textContent = '';
      this._setConnected(true);
      this._textarea.focus();
      const names = res.tools.map(t => t.name).join(', ');
      this._setStatus(`Connected · ${res.mcp_url} · tools: ${names || 'none'}`);
      this._addBubble('assistant',
        `Connected to ${address}.\n` +
        (res.tools.length ? `Available tools: ${names}.` : 'No tools discovered.'));
      this.dispatchEvent('connect', { address, tools: res.tools });
    } catch (err) {
      this._setStatus('Network error: ' + err.message, true);
    } finally {
      this._connectBtn.disabled = false;
    }
  }

  async disconnect() {
    if (!this._session) return;
    this._disconnectBtn.disabled = true;
    try { await this._post('/api/disconnect', { session_id: this._session }); } catch (_) {}
    this._session = null;
    this._history = [];
    this._setConnected(false);
    this._setStatus('Disconnected.');
    this._showPlaceholder();
    this._disconnectBtn.disabled = false;
    this.dispatchEvent('disconnect', {});
  }

  async send(text) {
    text = text || this._textarea.value.trim();
    if (!text || !this._session) return;
    this._textarea.value = '';
    this._sendBtn.disabled = true;
    this._textarea.disabled = true;
    this._addBubble('user', text);
    const thinking = this._addThinking();
    try {
      const res = await this._post('/api/chat', {
        session_id: this._session,
        message: text,
        history: this._history,
      });
      thinking.remove();
      if (!res.ok) {
        this._setStatus(res.error, true);
        this._addBubble('assistant', '⚠ ' + res.error);
        return;
      }
      for (const tc of res.tool_calls || []) this._addToolCall(tc.tool, tc.arguments, tc.result);
      this._addBubble('assistant', res.reply || '(empty response)');
      this._history = res.messages || [];
      this.dispatchEvent('message', { text, reply: res.reply, toolCalls: res.tool_calls });
    } catch (err) {
      thinking.remove();
      this._setStatus('Network error: ' + err.message, true);
      this._addBubble('assistant', '⚠ Network error.');
    } finally {
      this._sendBtn.disabled = false;
      this._textarea.disabled = false;
      this._textarea.focus();
    }
  }

  // Simple event emitter.
  _listeners = {};
  on(event, fn) {
    (this._listeners[event] = this._listeners[event] || []).push(fn);
    return this;
  }
  dispatchEvent(event, detail) {
    (this._listeners[event] || []).forEach(fn => fn(detail));
  }

  _bindEvents() {
    this._connectBtn.addEventListener('click',    () => this.connect());
    this._disconnectBtn.addEventListener('click', () => this.disconnect());
    this._sendBtn.addEventListener('click',       () => this.send());
    this._input.addEventListener('keydown', e => { if (e.key === 'Enter') this.connect(); });
    this._textarea.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); this.send(); }
    });
  }
}
