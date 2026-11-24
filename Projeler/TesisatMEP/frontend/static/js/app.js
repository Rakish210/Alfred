/* TesisatMEP — tek sayfalık arayüz mantığı.
 * Kural: hiçbir kullanıcı metni bu dosyaya gömülmez; tüm metinler tr.json
 * üzerinden t() ile alınır. Modül alan tanımları da yine tr.json'dadır.
 */
'use strict';

const state = {
  lang: {},
  modules: [],
  project: null,
  activeModule: null,
  inputs: {},
  results: {},
  lastResult: null,
  charts: {},
  templates: [],
  materials: [],
  toastTimer: null,
};

/* --------------------------------------------------------------------------
 * Ortak yardımcılar
 * ------------------------------------------------------------------------ */
function el(id) {
  return document.getElementById(id);
}

function t(key, params) {
  let node = state.lang;
  for (const part of String(key).split('.')) {
    if (node === null || typeof node !== 'object') return key;
    node = node[part];
  }
  if (typeof node !== 'string') return key;
  if (!params) return node;
  return node.replace(/\{(\w+)\}/g, (whole, name) => (
    Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : whole
  ));
}

function norm(value) {
  return String(value === undefined || value === null ? '' : value).toLocaleLowerCase('tr').trim();
}

function formatValue(value) {
  if (typeof value === 'number' && !Number.isInteger(value)) {
    return String(Number(value.toFixed(4)));
  }
  return value === undefined || value === null ? '' : String(value);
}

function dictText(value) {
  if (!value || typeof value !== 'object') return '';
  return Object.entries(value)
    .map(([key, item]) => key + ': ' + formatValue(item))
    .join(', ');
}

function applyI18n(root) {
  const scope = root || document;
  scope.querySelectorAll('[data-i18n]').forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  scope.querySelectorAll('[data-i18n-placeholder]').forEach((node) => {
    node.placeholder = t(node.dataset.i18nPlaceholder);
  });
  scope.querySelectorAll('[data-i18n-aria-label]').forEach((node) => {
    node.setAttribute('aria-label', t(node.dataset.i18nAriaLabel));
  });
  document.title = t('app.title');
}

function toast(key, kind, params) {
  const node = el('toast');
  node.textContent = t(key, params);
  node.className = 'fixed bottom-5 right-5 z-50 max-w-sm rounded-md px-4 py-3 '
    + 'text-sm font-medium shadow-lg text-white '
    + (kind === 'error' ? 'bg-red-700' : 'bg-navy-800');
  if (state.toastTimer) clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => node.classList.add('hidden'), 3500);
}

async function api(path, options) {
  const response = await fetch(path, Object.assign(
    { headers: { 'Content-Type': 'application/json' } },
    options || {},
  ));
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : String(response.status));
  }
  return response.json();
}

function postJson(path, payload) {
  return api(path, { method: 'POST', body: JSON.stringify(payload) });
}

/* --------------------------------------------------------------------------
 * Proje ve modül durumu
 * ------------------------------------------------------------------------ */
function newProject() {
  return {
    meta: {
      name: t('app.title'),
      revision: 'A',
      author: 'Alfred',
      created_at: new Date().toISOString(),
      assumptions: {},
    },
    scenarios: {},
    active: 'default',
  };
}

function moduleKey(name) {
  return String(name === undefined || name === null ? '' : name).toLowerCase();
}

function moduleDef(name) {
  const key = moduleKey(name);
  const modules = state.lang.modules || {};
  return modules[key] || null;
}

function defaultInputs(name) {
  const def = moduleDef(name);
  const values = {};
  if (!def) return values;
  (def.fields || []).forEach((field) => {
    values[field.key] = field.default;
  });
  return values;
}

function currentResult() {
  const scenario = el('scenario-select').value;
  return state.results[scenario] || state.lastResult || null;
}

/* --------------------------------------------------------------------------
 * Ağaç ve sekmeler
 * ------------------------------------------------------------------------ */
function moduleButton(name, label) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'tab-btn text-left';
  button.textContent = label;
  button.dataset.module = name;
  button.addEventListener('click', () => selectModule(name));
  return button;
}

function renderModuleList() {
  const list = el('module-list');
  const tabs = el('module-tabs');
  list.replaceChildren();
  tabs.replaceChildren();
  state.modules.forEach((name) => {
    const def = moduleDef(name);
    const label = def ? def.label : name;
    const item = document.createElement('li');
    item.appendChild(moduleButton(name, label));
    list.appendChild(item);
    tabs.appendChild(moduleButton(name, label));
  });
}

function renderScenarioSelect() {
  const select = el('scenario-select');
  const names = Object.keys(state.project.scenarios).filter((name) => name !== 'default');
  const selected = state.project.active || 'default';
  select.replaceChildren();
  const base = document.createElement('option');
  base.value = 'default';
  base.textContent = t('tree.defaultScenario');
  select.appendChild(base);
  names.forEach((name) => {
    const option = document.createElement('option');
    option.value = name;
    option.textContent = name;
    select.appendChild(option);
  });
  select.value = names.includes(selected) ? selected : 'default';
}

function renderTree() {
  el('project-name-tree').textContent = state.project.meta.name;
  const list = el('scenario-tree');
  list.replaceChildren();
  Object.keys(state.project.scenarios).forEach((name) => {
    const item = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'tab-btn w-full block truncate text-left';
    button.textContent = name;
    button.addEventListener('click', () => selectScenario(name));
    item.appendChild(button);
    list.appendChild(item);
  });
  if (!list.children.length) {
    const item = document.createElement('li');
    item.className = 'text-xs text-slate-500';
    item.textContent = t('tree.empty');
    list.appendChild(item);
  }
  renderScenarioSelect();
}

function markActiveTabs() {
  const nodes = document.querySelectorAll('#module-tabs [data-module], #module-list [data-module]');
  nodes.forEach((node) => {
    node.setAttribute('aria-selected', node.dataset.module === state.activeModule ? 'true' : 'false');
  });
}

function selectScenario(name) {
  const scenario = state.project.scenarios[name];
  if (!scenario) return;
  state.project.active = name;
  selectModule(scenario.module, scenario.inputs);
  renderTree();
}

function selectModule(name, inputs) {
  const def = moduleDef(name);
  if (!def) return;
  state.activeModule = moduleKey(name);
  el('module-description').textContent = def.description || '';
  state.inputs = Object.assign(defaultInputs(state.activeModule), inputs || {});
  renderForm();
  markActiveTabs();
}

/* --------------------------------------------------------------------------
 * Form
 * ------------------------------------------------------------------------ */
function buildInput(spec, value) {
  const input = document.createElement('input');
  input.id = 'field-' + spec.key;
  input.name = spec.key;
  input.className = 'field-input';
  input.type = spec.type === 'number' ? 'number' : 'text';
  input.value = value === undefined || value === null ? '' : String(value);
  if (spec.type === 'number') {
    if (spec.min !== undefined) input.min = String(spec.min);
    if (spec.max !== undefined) input.max = String(spec.max);
    if (spec.step !== undefined) input.step = String(spec.step);
  }
  return input;
}

function buildSelect(spec, value) {
  const select = document.createElement('select');
  select.id = 'field-' + spec.key;
  select.name = spec.key;
  select.className = 'field-input';
  const options = spec.options || [];
  if (!options.length) {
    const option = document.createElement('option');
    option.textContent = t('form.noOptions');
    select.appendChild(option);
  }
  options.forEach((optionText) => {
    const option = document.createElement('option');
    option.value = optionText;
    option.textContent = optionText;
    select.appendChild(option);
  });
  select.value = value === undefined || value === null ? (spec.default || '') : String(value);
  return select;
}

function buildField(spec, value) {
  const wrap = document.createElement('div');
  const label = document.createElement('label');
  label.className = 'field-label';
  label.htmlFor = 'field-' + spec.key;
  label.textContent = spec.label;
  const input = spec.type === 'select' ? buildSelect(spec, value) : buildInput(spec, value);
  const unit = document.createElement('span');
  unit.className = 'field-unit';
  unit.textContent = spec.unit || '';
  wrap.appendChild(label);
  wrap.appendChild(input);
  wrap.appendChild(unit);
  return wrap;
}

function renderForm() {
  const form = el('module-form');
  form.replaceChildren();
  const def = moduleDef(state.activeModule);
  if (!def) {
    const note = document.createElement('p');
    note.className = 'col-span-full text-sm text-slate-600';
    note.textContent = t('form.chooseModule');
    form.appendChild(note);
    return;
  }
  (def.fields || []).forEach((spec) => {
    form.appendChild(buildField(spec, state.inputs[spec.key]));
  });
}

function collectInputs() {
  const def = moduleDef(state.activeModule);
  if (!def) return null;
  const values = {};
  let valid = true;
  (def.fields || []).forEach((spec) => {
    const input = el('field-' + spec.key);
    if (!input) return;
    let value = input.value;
    if (spec.type === 'number') {
      const number = Number(value);
      if (value === '' || !Number.isFinite(number)) {
        input.setAttribute('aria-invalid', 'true');
        valid = false;
        return;
      }
      input.removeAttribute('aria-invalid');
      value = number;
    }
    values[spec.key] = value;
  });
  if (!valid) toast('messages.inputError', 'error');
  return valid ? values : null;
}

/* --------------------------------------------------------------------------
 * Hesaplama ve senaryo işlemleri
 * ------------------------------------------------------------------------ */
function setBusy(flag) {
  ['calc-btn', 'report-btn', 'cad-btn', 'add-scenario', 'save-scenario-btn'].forEach((id) => {
    el(id).disabled = flag;
  });
}

async function calculate() {
  const inputs = collectInputs();
  if (!inputs) return;
  const scenario = el('scenario-select').value || 'default';
  setBusy(true);
  try {
    const result = await postJson('/api/calculate', {
      module: state.activeModule,
      inputs: inputs,
      scenario: scenario,
      units: el('unit-select').value,
    });
    state.results[scenario] = result;
    state.lastResult = result;
    state.project.scenarios[scenario] = {
      name: scenario,
      module: state.activeModule,
      inputs: inputs,
    };
    state.project.active = scenario;
    renderTree();
    renderResult(result);
    toast('messages.calculateSuccess', 'success');
  } catch (error) {
    toast('messages.calculateError', 'error');
  } finally {
    setBusy(false);
  }
}

async function addScenario() {
  const name = el('scenario-name').value.trim();
  if (!name) {
    toast('messages.noScenarioName', 'error');
    return;
  }
  const inputs = collectInputs();
  if (!inputs) return;
  try {
    const project = await postJson('/api/scenario', {
      name: name,
      module: state.activeModule,
      inputs: inputs,
    });
    state.project = project;
    state.project.active = name;
    state.inputs = inputs;
    el('scenario-name').value = '';
    renderTree();
    renderForm();
    toast('messages.scenarioSuccess', 'success');
  } catch (error) {
    toast('messages.scenarioError', 'error');
  }
}

async function generateReport(format) {
  if (!currentResult()) {
    toast('messages.noResult', 'error');
    return;
  }
  try {
    const response = await fetch('/api/report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ format: format, project: state.project, results: state.results }),
    });
    if (!response.ok) {
      toast(response.status === 400 ? 'messages.unsupportedFormat' : 'messages.reportError', 'error');
      return;
    }
    downloadBlob(await response.blob(), format);
    toast(format === 'dxf' ? 'messages.cadSent' : 'messages.reportSuccess', 'success');
  } catch (error) {
    toast('messages.reportError', 'error');
  }
}

function downloadBlob(blob, format) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  const extension = (state.lang.formats[format] || {}).ext || format;
  link.href = url;
  link.download = 'tesisatmep-' + format + '.' + extension;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

/* --------------------------------------------------------------------------
 * Sonuç tabloları
 * ------------------------------------------------------------------------ */
function emptyRow(span, text) {
  const row = document.createElement('tr');
  const cell = document.createElement('td');
  cell.colSpan = span;
  cell.className = 'text-slate-500';
  cell.textContent = text;
  row.appendChild(cell);
  return row;
}

function fillRow(target, values) {
  const row = document.createElement('tr');
  values.forEach((value) => {
    const cell = document.createElement('td');
    cell.textContent = value === undefined || value === null ? '' : String(value);
    row.appendChild(cell);
  });
  target.appendChild(row);
}

function renderResultTable(result) {
  const body = el('results-body');
  body.replaceChildren();
  const rows = (result && result.results) || [];
  if (!rows.length) {
    body.appendChild(emptyRow(5, t('results.empty')));
    return;
  }
  rows.forEach((row) => {
    fillRow(body, [row.parameter, formatValue(row.value), row.unit, row.standard, row.note]);
  });
}

function renderSteps(result) {
  const body = el('steps-body');
  body.replaceChildren();
  const steps = (result && result.steps) || [];
  if (!steps.length) {
    body.appendChild(emptyRow(3, t('results.stepsEmpty')));
    return;
  }
  steps.forEach((step) => {
    fillRow(body, [step.name, step.formula, dictText(step.outputs)]);
  });
}

function renderBom(result) {
  const body = el('bom-body');
  body.replaceChildren();
  const items = (result && result.bom) || [];
  if (!items.length) {
    body.appendChild(emptyRow(5, t('results.bomEmpty')));
    return;
  }
  items.forEach((item) => {
    fillRow(body, [item.name, item.material, item.unit, formatValue(item.quantity), item.standard]);
  });
}

function buildIssueItem(issue) {
  const item = document.createElement('li');
  const level = norm(issue.severity) === 'error' ? 'error' : 'warning';
  item.className = level === 'error' ? 'issue-error' : 'issue-warning';
  const main = document.createElement('p');
  main.textContent = t('results.severity.' + level) + ': ' + (issue.message || '');
  item.appendChild(main);
  if (issue.suggestion) {
    const note = document.createElement('p');
    note.className = 'text-xs mt-1';
    note.textContent = t('results.suggestion') + ': ' + issue.suggestion;
    item.appendChild(note);
  }
  return item;
}

function renderIssueItems(target, issues) {
  target.replaceChildren();
  if (!issues.length) {
    const item = document.createElement('li');
    item.className = 'text-xs text-slate-500';
    item.textContent = t('results.issueEmpty');
    target.appendChild(item);
    return;
  }
  issues.forEach((issue) => target.appendChild(buildIssueItem(issue)));
}

function renderIssues(result) {
  renderIssueItems(el('issues-list'), (result && result.issues) || []);
  renderIssueItems(el('checks-list'), (result && result.checks) || []);
}

/* --------------------------------------------------------------------------
 * Önizleme kartları
 * ------------------------------------------------------------------------ */
function findCardRow(card, rows, used) {
  for (const token of card.match || []) {
    const hit = rows.find((row, index) => (
      !used.has(index) && norm(row.parameter).includes(norm(token))
    ));
    if (hit) return hit;
  }
  return null;
}

function inputCardRow(card) {
  const value = state.inputs[card.inputFallback];
  if (value === undefined || value === null || value === '') return null;
  return { parameter: card.label, value: Number(value), unit: card.inputUnit || '' };
}

function buildCard(card, row) {
  const box = document.createElement('dl');
  box.className = 'preview-card';
  const term = document.createElement('dt');
  term.textContent = card.label;
  const detail = document.createElement('dd');
  if (row) {
    detail.textContent = formatValue(row.value) + (row.unit ? ' ' + row.unit : '');
    detail.title = String(row.parameter || '');
  } else {
    detail.textContent = t('preview.noData');
  }
  box.appendChild(term);
  box.appendChild(detail);
  return box;
}

function renderPreview(result) {
  const wrap = el('preview-cards');
  wrap.replaceChildren();
  if (!result) {
    const note = document.createElement('p');
    note.className = 'col-span-2 text-xs text-slate-500';
    note.textContent = t('preview.empty');
    wrap.appendChild(note);
    return;
  }
  const cards = (state.lang.preview && state.lang.preview.cards) || [];
  const rows = result.results || [];
  const used = new Set();
  cards.forEach((card) => {
    const matched = findCardRow(card, rows, used);
    if (matched) used.add(rows.indexOf(matched));
    const row = matched || (card.inputFallback ? inputCardRow(card) : null);
    wrap.appendChild(buildCard(card, row));
  });
}

/* --------------------------------------------------------------------------
 * Grafikler — yalnızca hesaplanmış değerleri çizer
 * ------------------------------------------------------------------------ */
function chartOptions(xLabel, yLabel, linearX) {
  const xAxis = { title: { display: true, text: xLabel }, grid: { color: '#e2e8f0' } };
  if (linearX) xAxis.type = 'linear';
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: xAxis,
      y: {
        title: { display: true, text: yLabel },
        grid: { color: '#e2e8f0' },
        beginAtZero: true,
      },
    },
  };
}

function emptyChart(message) {
  return {
    type: 'bar',
    data: { labels: [], datasets: [{ label: message, data: [] }] },
    options: { responsive: true, maintainAspectRatio: false },
  };
}

function drawChart(id, config) {
  if (state.charts[id]) {
    state.charts[id].destroy();
    delete state.charts[id];
  }
  const canvas = el(id);
  state.charts[id] = new Chart(canvas.getContext('2d'), config);
}

function findFirstMatch(rows, tokens) {
  return rows.find((row) => (
    Number.isFinite(Number(row.value))
    && (tokens || []).some((token) => norm(row.parameter).includes(norm(token)))
  )) || null;
}

function drawPumpChart() {
  const conf = (state.lang.charts || {}).pump || {};
  const points = [];
  Object.entries(state.results).forEach(([scenario, result]) => {
    const rows = (result && result.results) || [];
    const flow = findFirstMatch(rows, conf.matchFlow);
    const head = findFirstMatch(rows, conf.matchHead);
    if (flow && head) points.push({ x: Number(flow.value), y: Number(head.value), name: scenario });
  });
  if (!points.length) {
    drawChart('chart-pump', emptyChart(t('charts.pump.empty')));
    return;
  }
  points.sort((left, right) => left.x - right.x);
  drawChart('chart-pump', {
    type: 'scatter',
    data: {
      datasets: [{
        label: conf.title,
        data: points.map((point) => ({ x: point.x, y: point.y, scenario: point.name })),
        backgroundColor: '#c4651b',
        borderColor: '#a45012',
        pointRadius: 6,
      }],
    },
    options: chartOptions(conf.x, conf.y, true),
  });
}

function collectStepSeries(result, limit) {
  const series = [];
  const steps = (result && result.steps) || [];
  for (const step of steps) {
    const outputs = step.outputs || {};
    for (const [key, value] of Object.entries(outputs)) {
      const number = Number(value);
      if (Number.isFinite(number) && series.length < limit) {
        series.push({ label: step.name + ' · ' + key, value: number });
      }
    }
    if (series.length >= limit) break;
  }
  return series;
}

function drawLossChart(result) {
  const conf = (state.lang.charts || {}).loss || {};
  const series = collectStepSeries(result, conf.limit || 12);
  if (!series.length) {
    drawChart('chart-loss', emptyChart(t('charts.loss.empty')));
    return;
  }
  drawChart('chart-loss', {
    type: 'bar',
    data: {
      labels: series.map((item) => item.label),
      datasets: [{
        label: conf.y,
        data: series.map((item) => item.value),
        backgroundColor: '#1d4e6f',
        borderColor: '#173b56',
        borderWidth: 1,
      }],
    },
    options: chartOptions(conf.x, conf.y),
  });
}

function drawDuctChart() {
  const conf = (state.lang.charts || {}).duct || {};
  const width = Number(state.inputs[conf.widthKey]);
  const height = Number(state.inputs[conf.heightKey]);
  if (!Number.isFinite(width) || !Number.isFinite(height)) {
    drawChart('chart-duct', emptyChart(t('charts.duct.empty')));
    return;
  }
  drawChart('chart-duct', {
    type: 'bar',
    data: {
      labels: [conf.widthLabel, conf.heightLabel],
      datasets: [{
        label: conf.y,
        data: [width, height],
        backgroundColor: ['#1d4e6f', '#c4651b'],
      }],
    },
    options: chartOptions(conf.x, conf.y),
  });
}

function renderCharts() {
  if (typeof Chart === 'undefined') {
    console.error(t('messages.chartError'));
    return;
  }
  try {
    drawPumpChart();
    drawLossChart(currentResult());
    drawDuctChart();
  } catch (error) {
    console.error(t('messages.chartError'), error);
  }
}

/* --------------------------------------------------------------------------
 * Sonuç ekranı ve başlangıç
 * ------------------------------------------------------------------------ */
function renderResult(result) {
  el('result-meta').textContent = t('results.moduleLabel') + ': ' + (result.module || '-')
    + ' | ' + t('results.scenarioLabel') + ': ' + (result.scenario || '-');
  renderResultTable(result);
  renderSteps(result);
  renderBom(result);
  renderIssues(result);
  renderPreview(result);
  renderCharts();
}

function renderAll() {
  renderTree();
  renderForm();
  renderResultTable(state.lastResult);
  renderSteps(state.lastResult);
  renderBom(state.lastResult);
  renderIssues(state.lastResult);
  renderPreview(state.lastResult);
  renderCharts();
  markActiveTabs();
}

function renderFormatOptions() {
  const select = el('report-format');
  select.replaceChildren();
  Object.entries(state.lang.formats || {}).forEach(([key, value]) => {
    const option = document.createElement('option');
    option.value = key;
    option.textContent = value.label;
    select.appendChild(option);
  });
}

function bindEvents() {
  el('menu-toggle').addEventListener('click', () => {
    el('sidebar').classList.toggle('sidebar-open');
  });
  el('calc-btn').addEventListener('click', calculate);
  el('report-btn').addEventListener('click', () => generateReport(el('report-format').value || 'pdf'));
  el('cad-btn').addEventListener('click', () => generateReport('dxf'));
  el('add-scenario').addEventListener('click', addScenario);
  el('save-scenario-btn').addEventListener('click', addScenario);
  el('reset-btn').addEventListener('click', () => {
    if (!state.activeModule) return;
    state.inputs = defaultInputs(state.activeModule);
    renderForm();
  });
  el('scenario-select').addEventListener('change', (event) => selectScenario(event.target.value));
  renderFormatOptions();
}

async function loadSupportData() {
  const [templates, materials] = await Promise.all([
    api('/api/templates').catch(() => {
      toast('messages.templatesError', 'error');
      return [];
    }),
    api('/api/materials').catch(() => {
      toast('messages.materialsError', 'error');
      return [];
    }),
  ]);
  state.templates = templates;
  state.materials = materials;
  el('template-count').textContent = String(templates.length);
  el('material-count').textContent = String(materials.length);
}

async function loadModules() {
  try {
    state.modules = await api('/api/modules');
  } catch (error) {
    toast('messages.modulesError', 'error');
    state.modules = Object.keys(state.lang.modules || {});
  }
  renderModuleList();
}

async function init() {
  try {
    const response = await fetch('/static/lang/tr.json');
    if (!response.ok) throw new Error('messages.langError');
    state.lang = await response.json();
  } catch (error) {
    console.error('messages.langError', error);
    return;
  }
  applyI18n(document);
  state.project = newProject();
  bindEvents();
  await Promise.all([loadModules(), loadSupportData()]);
  selectModule(state.modules[0]);
  renderAll();
}

document.addEventListener('DOMContentLoaded', init);
