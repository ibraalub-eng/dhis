// app.js — Resilient bootstrap: one broken module should NOT block the whole app.
import { API, apiGet, apiPost, apiPut, uploadedData, clearApiCache } from './api.js';
// Register window.showWhyPopup globally — the Why buttons in tables, heatmap
// cells and the drilldown call it via inline onclick without module scope.
import { showWhyPopup } from './explain.js';
window.showWhyPopup = showWhyPopup;
import { toggleLang, __, translateDOM, currentLang } from './i18n.js';
import { _saveUIState, _restoreUIState, showLoader, hideLoader, SwitchTab, switchTab, applyBootScreen, _tabInited } from './main.js';
import { renderSidebar } from './renderSidebar.js';

// Attach core functions immediately (no await needed)
window.API = API;
window.uploadedData = uploadedData;
window.apiGet = apiGet;
window.apiPost = apiPost;
window.apiPut = apiPut;
window.clearApiCache = clearApiCache;
window.toggleLang = toggleLang;
window.__ = __;
window.translateDOM = translateDOM;
window.currentLang = currentLang;
window.showLoader = showLoader;
window.hideLoader = hideLoader;
window._saveUIState = _saveUIState;
window._restoreUIState = _restoreUIState;
window._tabInited = _tabInited;
window.SwitchTab = SwitchTab;
window.switchTab = switchTab;
window.applyBootScreen = applyBootScreen;
window.renderSidebar = renderSidebar;

// Re-export for other modules
export { showLoader, hideLoader, SwitchTab, switchTab, __, API, apiGet, apiPost, apiPut };

// ── Stub: will be replaced by dynamic imports ──
const _stubs = {};
// Stubs must be VISIBLE, not silent: a kept-open SPA tab running pre-update
// JS hits these for functions that did not exist when the tab loaded (e.g. a
// new button's handler). The console.warn alone reads as "the button is
// broken" — surface a refresh hint instead.
function _stub(name) {
  const fn = function() {
    console.warn('[app] Module not loaded:', name);
    try {
      import('./toast.js').then(m => m.toastWarning(
        'This page was loaded before a recent update — refresh it (Ctrl+F5) and try again.', 6000
      ));
    } catch (e) { /* toast unavailable — console warning stands */ }
  };
  // Callers that need the REAL module (e.g. upload.js waiting for
  // refreshSavedFiles after a reload straight onto a screen) must be able to
  // tell the placeholder from the bound function without invoking it.
  fn.__isStub = true;
  return fn;
}

// Placeholders — replaced async by _loadModules()
window.confirmImport = _stub('confirmImport');
window.cancelPreview = _stub('cancelPreview');
window.initUploadTab = _stub('initUploadTab');
window.displayResults = _stub('displayResults');
window.filterPriorityTable = _stub('filterPriorityTable');
window.filterQualityReports = _stub('filterQualityReports');
window.rerenderVal = _stub('rerenderVal');
window.rerenderAnom = _stub('rerenderAnom');
window.loadQualityReports = _stub('loadQualityReports');
window.openQualityReportFor = _stub('openQualityReportFor');
window.initQualityComponents = _stub('initQualityComponents');
window.loadOutliers = _stub('loadOutliers');
window.loadRuleFailures = _stub('loadRuleFailures');
window.exportOutliersCSV = _stub('exportOutliersCSV');
window.exportRuleFailuresCSV = _stub('exportRuleFailuresCSV');
window.loadLayered = _stub('loadLayered');
window.layeredFilterChange = _stub('layeredFilterChange');
window.layeredPage = _stub('layeredPage');
window.exportLayeredCSV = _stub('exportLayeredCSV');
window.layeredTrendToggle = _stub('layeredTrendToggle');
window.recomputeStaleLayered = _stub('recomputeStaleLayered');
window.loadAlerts = _stub('loadAlerts');
window.updateAlertBadge = _stub('updateAlertBadge');
window.refreshSavedFiles = _stub('refreshSavedFiles');
window.toggleAllSaved = _stub('toggleAllSaved');
window.analyzeSelectedSaved = _stub('analyzeSelectedSaved');
window.analyzeSingleSaved = _stub('analyzeSingleSaved');
window.downloadSingleSaved = _stub('downloadSingleSaved');
window.deleteSelectedSaved = _stub('deleteSelectedSaved');
window.updateSingleSaved = _stub('updateSingleSaved');
window.deleteSingleSaved = _stub('deleteSingleSaved');
window.loadAllSettings = _stub('loadAllSettings');
window.saveAllSettings = _stub('saveAllSettings');
window.reanalyzeAll = _stub('reanalyzeAll');
window.showSettingsTab = _stub('showSettingsTab');
window.saveAiSettings = _stub('saveAiSettings');
window.loadAiSettings = _stub('loadAiSettings');
window.onAiProviderChange = _stub('onAiProviderChange');
window.loadRulesManager = _stub('loadRulesManager');
window.saveRulesManager = _stub('saveRulesManager');
window.initRootCause = _stub('initRootCause');
window.initDashboard = _stub('initDashboard');
window.loadRootCause = _stub('loadRootCause');
window.loadDashboard = _stub('loadDashboard');
window.updateWeightDisplay = _stub('updateWeightDisplay');
window.updateCfgDisplay = _stub('updateCfgDisplay');
window.updateCfgVal = _stub('updateCfgVal');
window.loadRankingTable = _stub('loadRankingTable');
window.showHospitalScorecard = _stub('showHospitalScorecard');
window.closeScorecard = _stub('closeScorecard');
window.goRootCause = _stub('goRootCause');
window.renderRcTimelineChart = _stub('renderRcTimelineChart');
window.initTrends = _stub('initTrends');
window.initCompare = _stub('initCompare');
window.filterComparison = _stub('filterComparison');
window.loadClinical = _stub('loadClinical');
window.initClinical = _stub('initClinical');
window.openRootCauseForHospital = _stub('openRootCauseForHospital');
window.loadTrends = _stub('loadTrends');
window.loadComparison = _stub('loadComparison');
window.loadMLClusters = _stub('loadMLClusters');
window.switchAnalysisSubtab = _stub('switchAnalysisSubtab');
window.loadGovComparison = _stub('loadGovComparison');
window.loadIndicatorComparison = _stub('loadIndicatorComparison');
window.loadTimePeriodComparison = _stub('loadTimePeriodComparison');
window.loadPerformanceLevels = _stub('loadPerformanceLevels');
window.initAnalysis = _stub('initAnalysis');
window.runAnalysis = _stub('runAnalysis');
window.applyReportFilter = _stub('applyReportFilter');
window.openBatchDetail = _stub('openBatchDetail');
window.showRuleFailureDetail = _stub('showRuleFailureDetail');
window.showModal = _stub('showModal');
window.closeModal = _stub('closeModal');
// The detail modal's ✕ button uses inline onclick="closeModal()". If its owner
// module (clinical.js) failed to load, the stub only logs and the modal can
// never be dismissed — the X "sometimes does nothing". This safety net closes
// it directly, so the ✕ ALWAYS works even when the module is broken.
window.closeModal = window.closeModal || function() {};
(function () {
  var _realCloseModal = null;
  Object.defineProperty(window, 'closeModal', {
    configurable: true,
    get: function () { return _realCloseModal || _defaultCloseModal; },
    set: function (fn) { _realCloseModal = fn; }
  });
  function _defaultCloseModal() {
    var dm = document.getElementById('detailModal');
    if (dm) dm.classList.remove('show');
    var canvas = document.getElementById('kpiDrilldownChart');
    if (canvas && typeof Chart !== 'undefined' && typeof Chart.getChart === 'function') {
      try { var chart = Chart.getChart(canvas); if (chart) chart.destroy(); } catch (e) { /* non-fatal */ }
    }
  }
})();
window.expandAllTree = _stub('expandAllTree');
window.collapseAllTree = _stub('collapseAllTree');
window.initIndicatorTree = _stub('initIndicatorTree');
window.loadIndicatorTree = _stub('loadIndicatorTree');
window.initIndicatorGroups = _stub('initIndicatorGroups');
window.refreshIndicatorGroups = _stub('refreshIndicatorGroups');
window.initIndicators = _stub('initIndicators');
window.openIndicatorBuilder = _stub('openIndicatorBuilder');
window.closeIndicatorBuilder = _stub('closeIndicatorBuilder');
window.saveIndicator = _stub('saveIndicator');
window.validateIndicatorDraft = _stub('validateIndicatorDraft');
window.closeIndicatorDrawer = _stub('closeIndicatorDrawer');
window.toggleIndicatorActive = _stub('toggleIndicatorActive');
window.deleteIndicator = _stub('deleteIndicator');
window.recomputeIndicators = _stub('recomputeIndicators');
window.openIndicatorForCode = _stub('openIndicatorForCode');
window.openGroupModal = _stub('openGroupModal');
window.closeGroupModal = _stub('closeGroupModal');
window.saveGroupModal = _stub('saveGroupModal');
window.closeMembersModal = _stub('closeMembersModal');
window.igClearMonths = _stub('igClearMonths');
window.igPreviewImpact = _stub('igPreviewImpact');
window.closeImpactModal = _stub('closeImpactModal');
window.saveTreeConfig = _stub('saveTreeConfig');
window.removeTreeData = _stub('removeTreeData');
window.undoTreeData = _stub('undoTreeData');
window.dismissTreeUndo = _stub('dismissTreeUndo');
window.esc = _stub('esc');
window._vbDragStart = _stub('_vbDragStart');
window._vbDragOver = _stub('_vbDragOver');
window._vbDragEnter = _stub('_vbDragEnter');
window._vbDragLeave = _stub('_vbDragLeave');
window._vbDrop = _stub('_vbDrop');
window._vbRemoveFromZone = _stub('_vbRemoveFromZone');
window._vbOnPaletteSearch = _stub('_vbOnPaletteSearch');
window._vbOnFactorChange = _stub('_vbOnFactorChange');
window._vbOnGeFactorChange = _stub('_vbOnGeFactorChange');
window._vbOnOpChange = _stub('_vbOnOpChange');
window._vbFormulaAddOp = _stub('_vbFormulaAddOp');
window._vbFormulaAddNum = _stub('_vbFormulaAddNum');
window._vbFormulaAddIndicator = _stub('_vbFormulaAddIndicator');
window._vbFormulaRemove = _stub('_vbFormulaRemove');
window._vbFormulaClear = _stub('_vbFormulaClear');
window._vbFormulaTextChange = _stub('_vbFormulaTextChange');
window._vbDropFormula = _stub('_vbDropFormula');
window.ruleExprTemplate = _stub('ruleExprTemplate');
window.toggleExprHelp = _stub('toggleExprHelp');
window.openRuleModal = _stub('openRuleModal');
window.closeRuleModal = _stub('closeRuleModal');
window.saveRule = _stub('saveRule');
window.deleteRule = _stub('deleteRule');
window.testRuleForHospital = _stub('testRuleForHospital');
window.validateAndSaveRule = _stub('validateAndSaveRule');
window.initAudit = _stub('initAudit');
window.loadAudit = _stub('loadAudit');
window.downloadAuditJSON = _stub('downloadAuditJSON');
window.downloadAuditCSV = _stub('downloadAuditCSV');
window.loadHospitalsTab = _stub('loadHospitalsTab');

// ── Load modules async (non-blocking, replaces stubs) ──
function _bind(mod, name) {
  if (mod && typeof mod[name] === 'function') window[name] = mod[name];
  else console.warn('[app] bind skipped: ' + name + ' not exported by its module');
}
function _val(mod, name) { return mod ? mod[name] : undefined; }

async function _loadModules() {
  const mods = [
    ['upload',      () => import('./upload.js')],
    ['quality-alerts', () => import('./quality-alerts.js')],
    ['quality-components', () => import('./quality-components.js')],
    ['outliers',    () => import('./outliers.js')],
    ['layered',    () => import('./layered.js')],
    ['alerts',      () => import('./alerts.js')],
    ['savedFiles',  () => import('./saved_files.js')],
    ['settings',    () => import('./settings.js')],
    ['validation',  () => import('./validation.js')],
    ['clinical',    () => import('./clinical.js')],
    ['tree',        () => import('./tree.js')],
    ['indicatorGroups', () => import('./indicator-groups.js')],
    ['indicators', () => import('./indicators.js')],
    ['directionCoverage', () => import('./direction-coverage.js')],
    ['rules',       () => import('./rules.js')],
    ['audit',       () => import('./audit.js')],
    ['hospitals',   () => import('./hospitals.js')],
    ['userGuide',   () => import('./user-guide.js')],
  ];

  const loaded = [];
  const failed = [];

  for (const [label, fn] of mods) {
    try {
      const mod = await fn();
      loaded.push(label);
      _bindAll(mod, label);
    } catch (err) {
      failed.push(label + ': ' + err.message);
      console.warn('[app] Module failed: ' + label, err.message);
    }
  }

  // Store status for debug panel
  window._moduleStatus = { loaded, failed };

  if (failed.length > 0) {
    console.warn('[app] ' + failed.length + ' module(s) failed to load: ' + failed.join(', '));
  }
}

function _bindAll(mod, label) {
  if (!mod) return;
  switch (label) {
    case 'upload':
      _bind(mod, 'confirmImport'); _bind(mod, 'cancelPreview'); _bind(mod, 'initUploadTab');
      _bind(mod, 'displayResults');
      _bind(mod, 'filterPriorityTable'); _bind(mod, 'filterQualityReports');
      _bind(mod, 'rerenderVal'); _bind(mod, 'rerenderAnom'); _bind(mod, 'loadQualityReports');
      _bind(mod, 'openQualityReportFor');
      break;
    case 'directionCoverage':
      _bind(mod, 'initDirectionCoverage'); _bind(mod, 'loadDirectionCoverage');
      _bind(mod, 'directionCoverageFilterChanged');
      _bind(mod, 'directionCoverageToggleAllSuggested');
      _bind(mod, 'applyDirectionCoverage'); _bind(mod, 'rescanAfterDirections');
      break;
    case 'outliers':
      _bind(mod, 'loadOutliers'); _bind(mod, 'loadRuleFailures');
      _bind(mod, 'exportOutliersCSV'); _bind(mod, 'exportRuleFailuresCSV');
      _bind(mod, 'outlierLegend'); _bind(mod, 'togglePeerPopover');
      break;
    case 'quality-alerts':
      _bind(mod, 'initQualityAlerts'); _bind(mod, 'loadQualityAlerts');
      _bind(mod, 'qualityAlertsFilterChanged'); _bind(mod, 'qualityAlertsPage');
      _bind(mod, 'qualityAlertsPageSizeChanged');
      _bind(mod, 'qualityAlertsFilterChangedDebounced');
      _bind(mod, 'qualityAlertsTogglePerspective');
      _bind(mod, 'qualityAlertsToggleVeryHighScope');
      _bind(mod, 'qualityAlertsToggleComparisonCategory');
      _bind(mod, 'scanQualityAlerts'); _bind(mod, 'recomputeStaleQualityAlerts');
      _bind(mod, 'openQualityAlert');
      _bind(mod, 'setQualityAlertStatus'); _bind(mod, 'addQualityAlertNote');
      _bind(mod, 'exportQualityAlertsCSV');
      break;
    case 'quality-components':
      _bind(mod, 'initQualityComponents');
      break;
    case 'layered':
      _bind(mod, 'loadLayered'); _bind(mod, 'layeredFilterChange');
      _bind(mod, 'layeredPage'); _bind(mod, 'exportLayeredCSV');
      _bind(mod, 'layeredTrendToggle'); _bind(mod, 'recomputeStaleLayered');
      break;
    case 'alerts':
      _bind(mod, 'loadAlerts'); _bind(mod, 'updateAlertBadge');
      break;
    case 'savedFiles':
      _bind(mod, 'refreshSavedFiles'); _bind(mod, 'toggleAllSaved');
      _bind(mod, 'analyzeSelectedSaved'); _bind(mod, 'analyzeSingleSaved');
      _bind(mod, 'deleteSelectedSaved');
      _bind(mod, 'downloadSingleSaved');
      _bind(mod, 'updateSingleSaved'); _bind(mod, 'deleteSingleSaved');
      break;
    case 'settings':
      _bind(mod, 'loadAllSettings'); _bind(mod, 'saveAllSettings'); _bind(mod, 'reanalyzeAll');
      _bind(mod, 'showSettingsTab'); _bind(mod, 'saveAiSettings'); _bind(mod, 'loadAiSettings');
      _bind(mod, 'onAiProviderChange'); _bind(mod, 'loadRulesManager'); _bind(mod, 'saveRulesManager');
      _bind(mod, 'initRootCause'); _bind(mod, 'initDashboard'); _bind(mod, 'initSystemInfo');
      _bind(mod, 'recalcDashboard');
      _bind(mod, 'loadRootCause'); _bind(mod, 'loadDashboard');
      _bind(mod, 'updateWeightDisplay'); _bind(mod, 'updateCfgDisplay'); _bind(mod, 'updateCfgVal');
      _bind(mod, 'loadRankingTable'); _bind(mod, 'showHospitalScorecard');
      _bind(mod, 'closeScorecard'); _bind(mod, 'goRootCause'); _bind(mod, 'renderRcTimelineChart');
      break;
    case 'validation':
      _bind(mod, 'initTrends'); _bind(mod, 'initCompare'); _bind(mod, 'filterComparison');
      _bind(mod, 'loadClinical'); _bind(mod, 'initClinical');
      _bind(mod, 'openRootCauseForHospital'); _bind(mod, 'loadTrends');
      _bind(mod, 'loadComparison'); _bind(mod, 'loadMLClusters');
      _bind(mod, 'switchAnalysisSubtab'); _bind(mod, 'initAnalysis');
      _bind(mod, 'loadGovComparison'); _bind(mod, 'loadIndicatorComparison');
      _bind(mod, 'loadTimePeriodComparison'); _bind(mod, 'loadPerformanceLevels');
      break;
    case 'clinical':
      _bind(mod, 'runAnalysis'); _bind(mod, 'applyReportFilter');
      _bind(mod, 'openBatchDetail'); _bind(mod, 'showRuleFailureDetail');
      _bind(mod, 'showModal'); _bind(mod, 'closeModal');
      break;
    case 'tree':
      _bind(mod, 'expandAllTree'); _bind(mod, 'collapseAllTree');
      _bind(mod, 'initIndicatorTree'); _bind(mod, 'loadIndicatorTree');
      _bind(mod, 'saveTreeConfig'); _bind(mod, 'esc');
      _bind(mod, 'removeTreeData');
      _bind(mod, 'undoTreeData'); _bind(mod, 'dismissTreeUndo');
      _bind(mod, 'previewNeverReported');
      _bind(mod, 'previewOptionalSuggestions');
      break;
    case 'indicatorGroups':
      _bind(mod, 'initIndicatorGroups'); _bind(mod, 'refreshIndicatorGroups');
      _bind(mod, 'openGroupModal'); _bind(mod, 'closeGroupModal');
      _bind(mod, 'saveGroupModal'); _bind(mod, 'closeMembersModal');
      _bind(mod, 'igOnScopeChange'); _bind(mod, 'igRenderTreePicker'); _bind(mod, 'igClearMonths');
      _bind(mod, 'igExpandAllPicker'); _bind(mod, 'igCollapseAllPicker');
      _bind(mod, 'igCheckVisible'); _bind(mod, 'igUncheckAll');
      _bind(mod, 'igAddCheckedMembers'); _bind(mod, 'igRemoveMember');
      _bind(mod, 'igMoveMember'); _bind(mod, 'igToggleGroup');
      _bind(mod, 'igOpenMembers'); _bind(mod, 'igEditGroup');
      _bind(mod, 'igDeleteGroup'); _bind(mod, 'igPreviewImpact');
      _bind(mod, 'closeImpactModal');
      break;
    case 'indicators':
      _bind(mod, 'initIndicators');
      _bind(mod, 'openIndicatorBuilder'); _bind(mod, 'closeIndicatorBuilder');
      _bind(mod, 'saveIndicator'); _bind(mod, 'validateIndicatorDraft');
      _bind(mod, 'closeIndicatorDrawer'); _bind(mod, 'toggleIndicatorActive');
      _bind(mod, 'deleteIndicator'); _bind(mod, 'recomputeIndicators');
      _bind(mod, 'openIndicatorForCode');
      break;
    case 'rules':
      _bind(mod, '_vbDragStart'); _bind(mod, '_vbDragOver'); _bind(mod, '_vbDragEnter');
      _bind(mod, '_vbDragLeave'); _bind(mod, '_vbDrop'); _bind(mod, '_vbRemoveFromZone');
      _bind(mod, '_vbOnPaletteSearch'); _bind(mod, '_vbOnFactorChange');
      _bind(mod, '_vbOnGeFactorChange'); _bind(mod, '_vbOnOpChange');
      // The formula builder's chips and operator toolbar call these through
      // inline onclick/onchange, so they must exist on window.
      _bind(mod, '_vbFormulaAddOp'); _bind(mod, '_vbFormulaAddNum');
      _bind(mod, '_vbFormulaAddIndicator'); _bind(mod, '_vbFormulaRemove');
      _bind(mod, '_vbFormulaClear'); _bind(mod, '_vbFormulaTextChange');
      _bind(mod, '_vbDropFormula');
      _bind(mod, 'ruleExprTemplate'); _bind(mod, 'toggleExprHelp');
      _bind(mod, 'openRuleModal'); _bind(mod, 'closeRuleModal');
      _bind(mod, 'saveRule'); _bind(mod, 'deleteRule');
      _bind(mod, 'testRuleForHospital'); _bind(mod, 'validateAndSaveRule');
      _bind(mod, 'applyRuleNameSuggestion');
      break;
    case 'audit':
      _bind(mod, 'initAudit'); _bind(mod, 'loadAudit');
      _bind(mod, 'downloadAuditJSON'); _bind(mod, 'downloadAuditCSV');
      break;
    case 'userGuide':
      _bind(mod, 'initUserGuide'); _bind(mod, 'loadUserGuide');
      break;
    case 'hospitals':
      _bind(mod, 'loadHospitalsTab');
      break;
  }
}

// Start loading modules immediately (non-blocking)
// ── Platform name: editable from System Control ──
// /dashboard already renders the saved name and subtitle into the HTML (see
// _bake_platform_text in app/main.py), so no fetch is needed on load. This
// function is only the "apply without reload" path used right after Save in
// System Control → Analysis Control, and it never touches data-i18n keys: a
// custom name is not a translation key, so the attribute is removed when one
// is shown and restored when the field is cleared back to the default.
function applyPlatformName(name, subtitle) {
  const clean = (name || '').trim();
  const sub = (subtitle || '').trim();
  const span = document.getElementById('headerTitle');
  const subEl = document.getElementById('headerSubtitle');
  if (!clean) {
    // Empty = System Control cleared the field: restore the bilingual title.
    document.title = __('Maternal & Neonatal Data Quality System');
    if (span) {
      span.setAttribute('data-i18n', 'Maternal & Neonatal Data Quality System');
      span.textContent = __('Maternal & Neonatal Data Quality System');
    }
  } else {
    if (span) {
      span.removeAttribute('data-i18n');  // a custom name is not a translation key
      span.textContent = clean;
    }
    document.title = clean;
  }
  if (subEl) {
    if (!sub) {
      subEl.setAttribute('data-i18n', 'Maternal & Neonatal Health Indicators Analysis');
      subEl.textContent = __('Maternal & Neonatal Health Indicators Analysis');
    } else {
      subEl.removeAttribute('data-i18n');
      subEl.textContent = sub;
    }
  }
}
window.applyPlatformName = applyPlatformName;

_loadModules();

// ── Version badge: show which build/commit this deploy is running ──
async function _loadVersionBadge() {
  try {
    const vb = document.getElementById('version-badge');
    if (!vb) return;
    const v = await apiGet('/api/version', { noCache: true });
    if (v && v.build) {
      vb.textContent = 'v' + (v.version || '0.1.0') + ' · ' + v.build;
      vb.title = (v.render ? 'Render deploy ' : 'Local build ') + '— commit ' + v.build;
      vb.style.display = 'inline-block';
    }
  } catch (e) {
    // Non-fatal: hide badge if endpoint unavailable
  }
}

// ── New-build notifier ─────────────────────────────────────────────
// ES modules load once per page load, so code deployed after the page was
// opened stays invisible until a manual refresh — which users discover only
// by weird bugs ("this needs F5"). Poll /api/version: its build stamp is
// the latest mtime of the static tree, so a code change flips it. On change
// show a one-time toast with a Reload button; the ?v= fingerprint rewrite
// guarantees the reload picks up everything fresh.
let _pageBuild = null;
async function _checkForNewBuild() {
  try {
    const v = await apiGet('/api/version', { noCache: true });
    const b = v && v.build;
    if (!b) return false;
    if (_pageBuild === null) { _pageBuild = b; return false; }
    return b !== _pageBuild;
  } catch (e) {
    return false; // endpoint hiccup (e.g. mid-deploy) must never nag
  }
}
let _newBuildNoticed = false;
function _startBuildPolling() {
  setInterval(async function () {
    if (_newBuildNoticed || !document.body) return;
    if (await _checkForNewBuild()) {
      _newBuildNoticed = true;
      const toast = document.createElement('div');
      toast.style.cssText = 'position:fixed;bottom:14px;left:50%;transform:translateX(-50%);z-index:3200;display:flex;align-items:center;gap:0.6rem;'
        + 'background:var(--bg-surface,#fff);color:var(--text-primary,#222);border:1px solid var(--border-default,#ccc);'
        + 'border-radius:8px;padding:0.5rem 0.8rem;box-shadow:0 6px 24px rgba(0,0,0,0.25);font-size:0.8rem;';
      toast.innerHTML = '<span>\uD83D\uDD04 ' + __('Newer version deployed — refresh to load it') + '</span>'
        + '<button style="background:var(--accent-blue,#1565c0);color:#fff;border:none;border-radius:6px;padding:0.25rem 0.7rem;font-size:0.75rem;cursor:pointer;">'
        + __('Reload') + '</button>';
      toast.querySelector('button').onclick = function () { location.reload(); };
      document.body.appendChild(toast);
    }
  }, 120000);
}
_startBuildPolling();

// ── Global error boundary ──
window.addEventListener('error', function(e) {
  console.error('[app] Uncaught error:', e.message, e.filename, e.lineno);
});
window.addEventListener('unhandledrejection', function(e) {
  console.error('[app] Unhandled promise rejection:', e.reason);
});

// ── Bootstrap: runs immediately, doesn't wait for modules ──
(async function bootstrap() {
  try {
    const _token = localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
    _loadVersionBadge();
    if (!_token) {
        const lp = document.getElementById('login-page');
        if (lp) lp.style.display = 'flex';
        const hdr = document.querySelector('.header');
        if (hdr) hdr.style.display = 'none';
        const cc = document.querySelector('.container');
        if (cc) cc.style.display = 'none';
        return;
    }

    showLoader('Authenticating...');

    // Safety: always hide loader after 5s even if checkAuth hangs
    var _loaderTimeout = setTimeout(function() { hideLoader(); }, 5000);

    let authenticated = false;
    if (typeof checkAuth === 'function') {
        authenticated = await checkAuth();
    } else {
        authenticated = true;
    }

    clearTimeout(_loaderTimeout);
    hideLoader();

    if (!authenticated) return;

    const rs = document.getElementById('resultsSection');
    if (rs) rs.classList.remove('hidden');

    // Call function when module loads (retry up to 30 times = ~3s)
    function _whenReady(fn, name, retries) {
        retries = retries || 30;
        if (typeof fn === 'function' && fn.toString().indexOf('Module not loaded') === -1) {
            fn();
        } else if (retries > 0) {
            setTimeout(function() { _whenReady(fn, name, retries - 1); }, 100);
        }
    }
    _whenReady(refreshSavedFiles, 'refreshSavedFiles');
    localStorage.removeItem('lastTab');
    // `?screen=<tab>` (opened by a modal button in another tab) boots on that
    // screen; a plain load still lands on the dashboard.
    renderSidebar().then(function() { applyBootScreen(); });
  } catch (err) {
    console.error('[app] Bootstrap error:', err);
    hideLoader();
    const lp = document.getElementById('login-page');
    if (lp) lp.style.display = 'flex';
  }
})();
