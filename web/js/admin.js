(() => {
  'use strict';

  const state = {
    data: null,
    search: '',
    region: 'all',
    forest: 'all',
    status: 'all',
    view: 'cards', // 'cards' | 'table' | 'habits'
    activeTabs: {}, // charId -> 'character' | 'full' | 'bible' | 'json'
  };

  const els = {
    statsGrid: document.getElementById('statsGrid'),
    formulaPanel: document.getElementById('formulaPanel'),
    formulaText: document.getElementById('formulaText'),
    toggleFormulaBtn: document.getElementById('toggleFormulaBtn'),
    closeFormulaBtn: document.getElementById('closeFormulaBtn'),
    copyFormulaBtn: document.getElementById('copyFormulaBtn'),
    copyNegBtn: document.getElementById('copyNegBtn'),
    studioLink: document.getElementById('studioLink'),
    searchInput: document.getElementById('searchInput'),
    clearSearchBtn: document.getElementById('clearSearchBtn'),
    regionFilter: document.getElementById('regionFilter'),
    statusFilter: document.getElementById('statusFilter'),
    viewSwitcher: document.getElementById('viewSwitcher'),
    forestPills: document.getElementById('forestPills'),
    forestBanner: document.getElementById('forestBanner'),
    resultsSummary: document.getElementById('resultsSummary'),
    resetFiltersBtn: document.getElementById('resetFiltersBtn'),
    cardsView: document.getElementById('cardsView'),
    tableView: document.getElementById('tableView'),
    habitsView: document.getElementById('habitsView'),
    toast: document.getElementById('toast'),
  };

  let toastTimer = null;

  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => els.toast.classList.remove('show'), 2200);
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  async function copyText(text, label, triggerBtn) {
    if (!text) return;
    let ok = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(text);
        ok = true;
      } catch (_) {
        ok = false;
      }
    }
    if (!ok) {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      try {
        ok = document.execCommand('copy');
      } catch (_) {
        ok = false;
      }
      document.body.removeChild(ta);
    }

    if (ok) {
      showToast(`Copied ${label} to clipboard`);
      if (triggerBtn) {
        const prev = triggerBtn.textContent;
        triggerBtn.classList.add('copied');
        triggerBtn.textContent = '✓ Copied';
        setTimeout(() => {
          triggerBtn.classList.remove('copied');
          triggerBtn.textContent = prev;
        }, 1400);
      }
    } else {
      showToast('Could not copy automatically — please copy from the prompt box.');
    }
  }

  async function fetchWorldData() {
    // Prefer live /api/world when running inside `cms studio`, otherwise static data/world.json
    const candidates = window.location.pathname.endsWith('/admin')
      ? ['/api/world', 'data/world.json']
      : ['data/world.json', '/api/world'];

    let lastErr = null;
    for (const url of candidates) {
      try {
        const res = await fetch(url, { cache: 'no-store' });
        if (res.ok) {
          if (url === '/api/world') {
            els.studioLink.hidden = false;
            const readerLink = document.querySelector('a[href="index.html"]');
            if (readerLink) readerLink.setAttribute('href', '/preview/index.html');
          }
          return await res.json();
        }
      } catch (err) {
        lastErr = err;
      }
    }
    throw lastErr || new Error('Unable to load world.json or /api/world');
  }

  function getFilteredForests() {
    if (!state.data) return [];
    return state.data.forests.filter((f) => state.region === 'all' || f.group === state.region);
  }

  function getFilteredCharacters() {
    if (!state.data) return [];
    const q = state.search.trim().toLowerCase();
    return state.data.characters.filter((c) => {
      if (state.region !== 'all' && c.forest_group !== state.region) return false;
      if (state.forest !== 'all' && c.forest_slug !== state.forest) return false;
      if (state.status !== 'all' && c.status !== state.status) return false;
      if (!q) return true;

      const haystack = [
        c.id,
        c.title,
        c.species,
        c.species_label,
        c.names.hi,
        c.names.en,
        c.names.es,
        c.role,
        c.good_habits,
        c.relatable_quirk,
        c.signature_accessory,
        c.voice_style,
        c.forest_name,
        c.forest_region,
        c.forest_landmark,
        c.nano_banana_prompt,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }

  function getPromptForTab(charObj, tab) {
    switch (tab) {
      case 'full':
        return { text: charObj.full_composed_prompt, label: `${charObj.id} full scene prompt`, mono: false };
      case 'bible':
        return { text: charObj.visual_description, label: `${charObj.id} visual bible spec`, mono: false };
      case 'json':
        return {
          text: JSON.stringify(charObj.bundle_character_json, null, 2),
          label: `${charObj.id} bundle JSON`,
          mono: true,
        };
      case 'character':
      default:
        return { text: charObj.nano_banana_prompt, label: `${charObj.id} character prompt`, mono: false };
    }
  }

  function renderStats() {
    const s = state.data.stats;
    els.statsGrid.innerHTML = `
      <div class="stat-card">
        <div class="stat-value">${s.forest_count}</div>
        <div class="stat-label">Real Forests (${s.india_forest_count} India · ${s.world_forest_count} World)</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">${s.character_count}</div>
        <div class="stat-label">Canonical Animal Characters</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">${s.published_character_count}</div>
        <div class="stat-label">Published in Live Stories</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">${s.story_starter_count}</div>
        <div class="stat-label">Good-Habit Story Starters</div>
      </div>
    `;
    els.formulaText.textContent = state.data.master_prompt_formula || '';
  }

  function renderForestPills() {
    const forests = getFilteredForests();
    const allCount = forests.reduce((sum, f) => sum + f.character_count, 0);

    // Reset forest selection if current forest is hidden by region filter
    if (state.forest !== 'all' && !forests.some((f) => f.slug === state.forest)) {
      state.forest = 'all';
    }

    let html = `
      <button type="button" class="forest-pill ${state.forest === 'all' ? 'active' : ''}" data-forest="all">
        All Forests <span class="pill-count">${allCount}</span>
      </button>
    `;

    for (const f of forests) {
      const flag = f.group === 'india' ? '🇮🇳' : '🌍';
      html += `
        <button type="button" class="forest-pill ${state.forest === f.slug ? 'active' : ''}" data-forest="${escapeHtml(f.slug)}">
          <span>${flag}</span>
          <span>${escapeHtml(f.name)}</span>
          <span class="pill-count">${f.character_count}</span>
        </button>
      `;
    }
    els.forestPills.innerHTML = html;
  }

  function renderForestBanner() {
    if (state.forest === 'all' || state.view === 'habits') {
      els.forestBanner.hidden = true;
      return;
    }
    const forest = state.data.forests.find((f) => f.slug === state.forest);
    if (!forest) {
      els.forestBanner.hidden = true;
      return;
    }

    const hasTree = Boolean(forest.tree_svg);
    els.forestBanner.className = `forest-banner ${hasTree ? '' : 'no-tree'}`;
    els.forestBanner.hidden = false;

    els.forestBanner.innerHTML = `
      ${
        hasTree
          ? `<div class="forest-tree-box"><img src="${escapeHtml(forest.tree_svg)}" alt="${escapeHtml(forest.name)} tree illustration" /></div>`
          : ''
      }
      <div class="forest-banner-meta">
        <span class="badge ${forest.group === 'india' ? 'badge-india' : 'badge-world'}">
          ${forest.group === 'india' ? 'Indian Forest' : 'World Forest'} · ${escapeHtml(forest.region)}
        </span>
        <h2>${escapeHtml(forest.name)} — <em>${escapeHtml(forest.landmark)}</em></h2>
        <div class="forest-facts">
          <div><strong>Real Wildlife:</strong> ${escapeHtml(forest.wildlife)}</div>
          <div><strong>Visual Palette:</strong> ${escapeHtml(forest.visual_palette)}</div>
        </div>
        <div class="forest-prompt-box">
          <div class="prompt-header">
            <span class="prompt-label">Forest Setting &amp; Style Prompt (Nano Banana)</span>
            <button type="button" class="btn btn-teal btn-xs" data-copy-forest="${escapeHtml(forest.slug)}">
              Copy Forest Prompt
            </button>
          </div>
          <p class="prompt-text">${escapeHtml(forest.setting_prompt)}</p>
        </div>
      </div>
    `;
  }

  function renderCards(chars) {
    if (!chars.length) {
      els.cardsView.innerHTML = `
        <div class="empty-state">
          <h3>No matching characters found</h3>
          <p>Try clearing your search or switching forest/status filters.</p>
        </div>
      `;
      return;
    }

    els.cardsView.innerHTML = chars
      .map((c) => {
        const activeTab = state.activeTabs[c.id] || 'character';
        const promptObj = getPromptForTab(c, activeTab);
        const treeHtml = c.forest_tree_svg
          ? `<img src="${escapeHtml(c.forest_tree_svg)}" alt="" loading="lazy" />`
          : '🌿';

        return `
          <article class="char-card" data-char-id="${escapeHtml(c.id)}">
            <div class="char-top">
              <div class="char-title-group">
                <div class="mini-tree" title="${escapeHtml(c.forest_name)}">${treeHtml}</div>
                <div>
                  <h3>${escapeHtml(c.title)}</h3>
                  <div class="char-species">${escapeHtml(c.species)} · ${escapeHtml(c.forest_name)}</div>
                </div>
              </div>
              <div class="char-badges">
                <span class="badge ${c.status === 'published' ? 'badge-published' : 'badge-new'}">
                  ${c.status === 'published' ? 'Published' : 'New Roster'}
                </span>
                <button type="button" class="id-chip" data-copy-id="${escapeHtml(c.id)}" title="Copy character ID">
                  ${escapeHtml(c.id)}
                </button>
              </div>
            </div>

            <div class="names-strip">
              <div class="name-pill">
                <span class="name-lang">Hindi (HI)</span>
                <span class="name-val">${escapeHtml(c.names.hi || '—')}</span>
              </div>
              <div class="name-pill">
                <span class="name-lang">English (EN)</span>
                <span class="name-val">${escapeHtml(c.names.en || '—')}</span>
              </div>
              <div class="name-pill">
                <span class="name-lang">Spanish (ES)</span>
                <span class="name-val">${escapeHtml(c.names.es || '—')}</span>
              </div>
            </div>

            <div class="traits-list">
              <div class="trait-row">
                <span class="trait-key">Good Habits</span>
                <span class="habit-tag">${escapeHtml(c.good_habits)}</span>
              </div>
              <div class="trait-row">
                <span class="trait-key">Accessory</span>
                <span><span class="accessory-tag">${escapeHtml(c.signature_accessory || 'Canonical markings')}</span></span>
              </div>
              <div class="trait-row">
                <span class="trait-key">Role</span>
                <span>${escapeHtml(c.role)}</span>
              </div>
              ${
                c.relatable_quirk
                  ? `<div class="trait-row"><span class="trait-key">Kid Quirk</span><span>${escapeHtml(c.relatable_quirk)}</span></div>`
                  : ''
              }
              <div class="trait-row">
                <span class="trait-key">Voice Style</span>
                <span>${escapeHtml(c.voice_style)}</span>
              </div>
              ${
                c.catchphrase
                  ? `<div class="trait-row"><span class="trait-key">Catchphrase</span><span><em>"${escapeHtml(c.catchphrase)}"</em></span></div>`
                  : ''
              }
            </div>

            <div class="prompt-panel">
              <div class="prompt-tabs">
                <div class="tab-group" role="tablist">
                  <button type="button" class="tab-btn ${activeTab === 'character' ? 'active' : ''}" data-tab="character" data-char="${escapeHtml(c.id)}">Character Prompt</button>
                  <button type="button" class="tab-btn ${activeTab === 'full' ? 'active' : ''}" data-tab="full" data-char="${escapeHtml(c.id)}">Full Scene</button>
                  <button type="button" class="tab-btn ${activeTab === 'bible' ? 'active' : ''}" data-tab="bible" data-char="${escapeHtml(c.id)}">Visual Spec</button>
                  <button type="button" class="tab-btn ${activeTab === 'json' ? 'active' : ''}" data-tab="json" data-char="${escapeHtml(c.id)}">Bundle JSON</button>
                </div>
              </div>
              <pre class="prompt-preview ${promptObj.mono ? 'mono' : ''}">${escapeHtml(promptObj.text)}</pre>
              <div class="card-copy-bar">
                <button type="button" class="btn btn-primary btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="${activeTab}">
                  Copy ${activeTab === 'character' ? 'Character Prompt' : activeTab === 'full' ? 'Full Scene Prompt' : activeTab === 'bible' ? 'Visual Spec' : 'Bundle JSON'}
                </button>
                ${
                  activeTab !== 'full'
                    ? `<button type="button" class="btn btn-teal btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="full">Copy Full Scene</button>`
                    : `<button type="button" class="btn btn-teal btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="character">Copy Character Prompt</button>`
                }
                ${
                  activeTab !== 'json'
                    ? `<button type="button" class="btn btn-outline btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="json">Copy JSON</button>`
                    : `<button type="button" class="btn btn-outline btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="bible">Copy Visual Spec</button>`
                }
              </div>
            </div>
          </article>
        `;
      })
      .join('');
  }

  function renderTable(chars) {
    if (!chars.length) {
      els.tableView.innerHTML = `<div class="empty-state"><h3>No matching characters found</h3></div>`;
      return;
    }

    const rows = chars
      .map(
        (c) => `
        <tr>
          <td>
            <button type="button" class="id-chip" data-copy-id="${escapeHtml(c.id)}">${escapeHtml(c.id)}</button>
            <div style="margin-top:6px">
              <span class="badge ${c.status === 'published' ? 'badge-published' : 'badge-new'}">${c.status === 'published' ? 'Published' : 'New'}</span>
            </div>
          </td>
          <td>
            <strong>${escapeHtml(c.title)}</strong>
            <div class="muted">${escapeHtml(c.species)}</div>
            <div style="margin-top:4px;font-size:0.78rem;color:#9a4b00;font-weight:700">${escapeHtml(c.forest_name)}</div>
          </td>
          <td>
            <div><strong>HI:</strong> ${escapeHtml(c.names.hi || '—')}</div>
            <div><strong>EN:</strong> ${escapeHtml(c.names.en || '—')}</div>
            <div><strong>ES:</strong> ${escapeHtml(c.names.es || '—')}</div>
          </td>
          <td>
            <div class="habit-tag">${escapeHtml(c.good_habits)}</div>
            ${c.relatable_quirk ? `<div class="muted" style="margin-top:4px"><em>Quirk:</em> ${escapeHtml(c.relatable_quirk)}</div>` : ''}
            <div style="margin-top:6px"><span class="accessory-tag">${escapeHtml(c.signature_accessory)}</span></div>
          </td>
          <td>
            <div class="table-prompt-snippet" title="${escapeHtml(c.nano_banana_prompt)}">${escapeHtml(c.nano_banana_prompt)}</div>
          </td>
          <td>
            <div class="table-copy-stack">
              <button type="button" class="btn btn-primary btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="character">Copy Char Prompt</button>
              <button type="button" class="btn btn-teal btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="full">Copy Full Scene</button>
              <button type="button" class="btn btn-outline btn-xs" data-copy-char="${escapeHtml(c.id)}" data-copy-kind="json">Copy JSON</button>
            </div>
          </td>
        </tr>
      `
      )
      .join('');

    els.tableView.innerHTML = `
      <table class="admin-table">
        <thead>
          <tr>
            <th>ID &amp; Status</th>
            <th>Character &amp; Forest</th>
            <th>Names (HI / EN / ES)</th>
            <th>Good Habits, Quirk &amp; Accessory</th>
            <th>Nano Banana Prompt (Text-Free)</th>
            <th>Quick Copy</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  function renderHabitsMatrix() {
    const q = state.search.trim().toLowerCase();
    const rows = state.data.good_habits_matrix.filter((row) => {
      if (!q) return true;
      return `${row.habit} ${row.lead_characters} ${row.forest} ${row.story_ideas}`.toLowerCase().includes(q);
    });

    if (!rows.length) {
      els.habitsView.innerHTML = `<div class="empty-state"><h3>No matching habit story starters</h3></div>`;
      return;
    }

    els.habitsView.innerHTML = `
      <table class="admin-table">
        <thead>
          <tr>
            <th>Good Habit / Theme</th>
            <th>Lead Characters</th>
            <th>Forest Setting</th>
            <th>Story Idea Starter</th>
            <th>Inspect Cast</th>
          </tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (r) => `
            <tr>
              <td><strong class="habit-tag">${escapeHtml(r.habit)}</strong></td>
              <td>${escapeHtml(r.lead_characters)}</td>
              <td>${escapeHtml(r.forest)}</td>
              <td>${escapeHtml(r.story_ideas)}</td>
              <td>
                ${
                  r.lead_ids && r.lead_ids.length
                    ? `<button type="button" class="btn btn-soft btn-xs" data-jump-char="${escapeHtml(r.lead_ids[0])}">View Lead Prompt</button>`
                    : '—'
                }
              </td>
            </tr>
          `
            )
            .join('')}
        </tbody>
      </table>
    `;
  }

  function render() {
    if (!state.data) return;

    renderForestPills();
    renderForestBanner();

    const chars = getFilteredCharacters();
    const hasFilters = state.search.trim() !== '' || state.region !== 'all' || state.forest !== 'all' || state.status !== 'all';
    els.resetFiltersBtn.hidden = !hasFilters;
    els.clearSearchBtn.hidden = state.search.trim() === '';

    if (state.view === 'habits') {
      els.resultsSummary.textContent = `Showing Good Habits Story Matrix (${state.data.good_habits_matrix.length} themes)`;
      els.cardsView.hidden = true;
      els.tableView.hidden = true;
      els.habitsView.hidden = false;
      renderHabitsMatrix();
      return;
    }

    els.habitsView.hidden = true;
    els.resultsSummary.textContent = `Showing ${chars.length} of ${state.data.characters.length} characters`;

    if (state.view === 'cards') {
      els.cardsView.hidden = false;
      els.tableView.hidden = true;
      renderCards(chars);
    } else {
      els.cardsView.hidden = true;
      els.tableView.hidden = false;
      renderTable(chars);
    }
  }

  function bindEvents() {
    els.toggleFormulaBtn.addEventListener('click', () => {
      els.formulaPanel.hidden = !els.formulaPanel.hidden;
    });
    els.closeFormulaBtn.addEventListener('click', () => {
      els.formulaPanel.hidden = true;
    });
    els.copyFormulaBtn.addEventListener('click', (e) => {
      copyText(state.data.master_prompt_formula, 'Master Prompt Formula', e.currentTarget);
    });
    els.copyNegBtn.addEventListener('click', (e) => {
      copyText(state.data.negative_prompt, 'Negative Prompt', e.currentTarget);
    });

    els.searchInput.addEventListener('input', (e) => {
      state.search = e.target.value;
      render();
    });
    els.clearSearchBtn.addEventListener('click', () => {
      state.search = '';
      els.searchInput.value = '';
      render();
    });

    els.regionFilter.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-region]');
      if (!btn) return;
      state.region = btn.dataset.region;
      els.regionFilter.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b === btn));
      render();
    });

    els.statusFilter.addEventListener('change', (e) => {
      state.status = e.target.value;
      render();
    });

    els.viewSwitcher.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-view]');
      if (!btn) return;
      state.view = btn.dataset.view;
      els.viewSwitcher.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b === btn));
      render();
    });

    els.forestPills.addEventListener('click', (e) => {
      const pill = e.target.closest('[data-forest]');
      if (!pill) return;
      state.forest = pill.dataset.forest;
      render();
    });

    els.resetFiltersBtn.addEventListener('click', () => {
      state.search = '';
      state.region = 'all';
      state.forest = 'all';
      state.status = 'all';
      els.searchInput.value = '';
      els.statusFilter.value = 'all';
      els.regionFilter.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b.dataset.region === 'all'));
      render();
    });

    // Delegated click handler for copy buttons, tabs, forest copy, and habit jumps
    document.addEventListener('click', (e) => {
      const tabBtn = e.target.closest('[data-tab][data-char]');
      if (tabBtn) {
        const cid = tabBtn.dataset.char;
        state.activeTabs[cid] = tabBtn.dataset.tab;
        render();
        return;
      }

      const copyCharBtn = e.target.closest('[data-copy-char]');
      if (copyCharBtn) {
        const cid = copyCharBtn.dataset.copyChar;
        const kind = copyCharBtn.dataset.copyKind || 'character';
        const c = state.data.characters.find((item) => item.id === cid);
        if (c) {
          const payload = getPromptForTab(c, kind);
          copyText(payload.text, payload.label, copyCharBtn);
        }
        return;
      }

      const copyForestBtn = e.target.closest('[data-copy-forest]');
      if (copyForestBtn) {
        const slug = copyForestBtn.dataset.copyForest;
        const f = state.data.forests.find((item) => item.slug === slug);
        if (f) {
          copyText(f.setting_prompt, `${f.name} setting prompt`, copyForestBtn);
        }
        return;
      }

      const copyIdBtn = e.target.closest('[data-copy-id]');
      if (copyIdBtn) {
        copyText(copyIdBtn.dataset.copyId, `ID "${copyIdBtn.dataset.copyId}"`, copyIdBtn);
        return;
      }

      const jumpBtn = e.target.closest('[data-jump-char]');
      if (jumpBtn) {
        const cid = jumpBtn.dataset.jumpChar;
        state.view = 'cards';
        state.region = 'all';
        state.forest = 'all';
        state.status = 'all';
        state.search = cid;
        els.searchInput.value = cid;
        els.statusFilter.value = 'all';
        els.regionFilter.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b.dataset.region === 'all'));
        els.viewSwitcher.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b.dataset.view === 'cards'));
        render();
      }
    });
  }

  async function init() {
    bindEvents();
    try {
      state.data = await fetchWorldData();
      renderStats();
      render();
    } catch (err) {
      els.resultsSummary.textContent = 'Failed to load world data.';
      els.cardsView.innerHTML = `
        <div class="empty-state">
          <h3>Could not load StoryKids World data</h3>
          <p>${escapeHtml(err.message)}</p>
          <p>Run <code>.venv/bin/python -m cms build</code> or open via <code>.venv/bin/python -m cms studio</code>.</p>
        </div>
      `;
    }
  }

  init();
})();
