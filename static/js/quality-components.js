// quality-components.js — the per-component Quality Score screens.
//
// One page per Quality Score part (Completeness, Rule Compliance, Consistency)
// plus Confidence. Each page lists EVERY hospital-month in the user's scope, so
// a component can be reviewed across the network instead of one report at a
// time. Values come from /quality-components/{component}; nothing is computed
// here beyond sorting, filtering and the summary of the visible rows.
import { apiGet } from './api.js';
import { __ } from './i18n.js';
import { screenUrl } from './newtab.js';

const PAGES = {
    'quality-completeness': 'completeness',
    'quality-compliance': 'compliance',
    'quality-consistency': 'consistency',
    'quality-confidence': 'confidence',
};

// The component keys PAGES maps to — a caller may pass either form.
const PAGE_KEY_LIST = Object.keys(PAGES).map(function(k) { return PAGES[k]; });

const LEVEL_META = {
    on_target: { label: 'On target', color: '#2e7d32' },
    watch: { label: 'Watch', color: '#e65100' },
    below: { label: 'Below target', color: '#c62828' },
    high: { label: 'High', color: '#2e7d32' },
    medium: { label: 'Medium', color: '#e65100' },
    low: { label: 'Low', color: '#c62828' },
    critical: { label: 'Critical', color: '#8e0000' },
};

const LEVEL_ORDER = { critical: 0, below: 0, low: 1, watch: 1, medium: 2, on_target: 3, high: 3 };

const _state = {};

function esc(v) {
    return String(v == null ? '' : v)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function _stateFor(key) {
    if (!_state[key]) {
        _state[key] = { data: null, month: 'all', hospital: 'all', declining: false, query: '', sortKey: 'value', sortDir: 'asc' };
    }
    return _state[key];
}

// ``type`` picks the renderer, ``get`` maps a column to a value the row does
// not expose under the same key (e.g. low+critical counts).
function _columns(key) {
    const base = [
        { k: 'hospital', label: 'Hospital', type: 'hospital' },
        { k: 'month', label: 'Month', type: 'text' },
        { k: 'value', label: key === 'confidence' ? 'Confidence' : 'Value', type: 'value' },
        { k: 'delta', label: 'Change vs previous month', type: 'delta' },
    ];
    // Completeness, Consistency and Confidence screens: keep only the core
    // columns and add the hospital's average value across all months.
    if (key === 'completeness' || key === 'consistency' || key === 'confidence') {
        // The average is the hospital's mean over the rows in view, so its label
        // says which months it covers instead of always claiming "all months".
        const filtered = _stateFor(key).month !== 'all';
        return base.concat([
            { k: 'avg',
              label: filtered ? 'Avg (filtered months)' : 'Avg (all months)',
              type: 'num',
              get: function(r) {
                const m = (_stateFor(key).hospitalAvg || {});
                return m[r.hospital] == null ? null : m[r.hospital];
              } },
        ]);
    }
    return base.concat([
        { k: 'gap', label: 'Vs target', type: 'gap' },
        { k: 'level', label: 'Status', type: 'level' },
        { k: 'overall_score', label: 'Overall score', type: 'num' },
        { k: 'confidence', label: 'Confidence', type: 'num' },
    ]);
}

// The change column is derived from the payload itself: a row's value minus the
// same hospital's previous available month. No extra request is needed, and a
// hospital whose first shown month has no predecessor keeps a null change so it
// renders "—" instead of a misleading 0.
function _seriesByHospital(data) {
    const series = {};
    (data.rows || []).forEach(function(r) {
        if (r.value == null || !r.hospital || !r.month) return;
        if (!series[r.hospital]) series[r.hospital] = {};
        series[r.hospital][r.month] = Number(r.value);
    });
    return series;
}

function _prevMonth(month) {
    const parts = String(month || '').split('-');
    let year = Number(parts[0]);
    let m = Number(parts[1]);
    if (!year || !m) return null;
    m -= 1;
    if (m === 0) { year -= 1; m = 12; }
    return year + '-' + (m < 10 ? '0' + m : String(m));
}

// Returns the change AND the month it is measured against: a hospital whose
// records are 2025-06 and 2026-11 must not present that 17-month jump as an
// ordinary month-over-month move, so the cell names the comparison month
// whenever it is not the calendar predecessor.
function _deltaFor(row, series) {
    if (row.value == null || !row.hospital || !row.month) return null;
    const months = Object.keys(series[row.hospital] || {})
        .filter(function(m) { return m < row.month; })
        .sort();
    if (!months.length) return null;
    const base = months[months.length - 1];
    const previous = series[row.hospital][base];
    return {
        value: Math.round((Number(row.value) - previous) * 10) / 10,
        base: base,
    };
}

function _filteredRows(rows, st) {
    const q = st.query.trim().toLowerCase();
    return rows.filter(function(r) {
        if (st.month !== 'all' && r.month !== st.month) return false;
        if (st.hospital !== 'all' && r.hospital !== st.hospital) return false;
        if (st.declining && !(r.delta < 0)) return false;
        if (q && String(r.hospital || '').toLowerCase().indexOf(q) === -1) return false;
        return true;
    });
}

function _sortValue(row, col) {
    if (col.type === 'level') return LEVEL_ORDER[row.level] == null ? 9 : LEVEL_ORDER[row.level];
    if (col.get) return col.get(row);
    return row[col.k];
}

function _sortRows(rows, st, cols) {
    const dir = st.sortDir === 'asc' ? 1 : -1;
    const col = cols.find(function(c) { return c.k === st.sortKey; }) || cols[0];
    return rows.slice().sort(function(a, b) {
        const av = _sortValue(a, col);
        const bv = _sortValue(b, col);
        if (av == null && bv == null) return 0;
        if (av == null) return 1;
        if (bv == null) return -1;
        if (typeof av === 'string' || typeof bv === 'string') {
            return String(av).localeCompare(String(bv)) * dir;
        }
        return (av - bv) * dir;
    });
}

function _summary(rows, key) {
    const isConfidence = key === 'confidence';
    let sum = 0;
    let valued = 0;
    let good = 0;
    let bad = 0;
    const hospitals = {};
    rows.forEach(function(r) {
        if (r.value != null) { sum += r.value; valued += 1; }
        if (isConfidence) {
            if (r.level === 'high') good += 1;
            else if (r.level === 'low' || r.level === 'critical') bad += 1;
        } else if (r.level === 'on_target') {
            good += 1;
        } else if (r.level === 'below') {
            bad += 1;
        }
        hospitals[r.hospital_id] = true;
    });
    return {
        average: valued ? Math.round((sum / valued) * 10) / 10 : null,
        good: good,
        bad: bad,
        count: rows.length,
        hospitals: Object.keys(hospitals).length,
    };
}

function _card(value, label, color) {
    return '<div class="kpi-card" style="padding:0.6rem 0.8rem;">'
        + '<div class="value" style="color:' + (color || 'var(--text-primary)') + ';">' + value + '</div>'
        + '<div class="label" data-i18n="' + esc(label) + '">' + esc(label) + '</div>'
        + '</div>';
}

function _levelBadge(level) {
    const meta = LEVEL_META[level];
    if (!meta) return '<span style="color:var(--text-muted);">—</span>';
    return '<span style="display:inline-flex;align-items:center;gap:0.3rem;font-size:0.75rem;color:'
        + meta.color + ';"><span style="width:7px;height:7px;border-radius:50%;background:'
        + meta.color + ';display:inline-block;"></span>'
        + '<span data-i18n="' + esc(meta.label) + '">' + esc(meta.label) + '</span></span>';
}

// Completeness and consistency can explain a row: the missing indicators and
// the failed rules behind the number. Such a row opens a lazy detail row.
function _explainable(key) {
    return key === 'completeness' || key === 'consistency';
}

function _detailId(row) {
    return String(row.hospital_id) + '|' + String(row.month);
}

function _isOpen(key, id) {
    const st = _stateFor(key);
    return !!(st.open && st.open[id]);
}

function _valueCell(row, key) {
    let body;
    if (row.applicable === false) {
        // An empty denominator is "nothing was required", not 0%: saying 0%
        // would report a complete failure for a month with no applicable
        // indicator, and would drag the averages down with it.
        body = '<span style="color:var(--text-muted);" title="'
            + esc(__('No required indicator applies to this month')) + '">N/A</span>';
    } else if (row.value == null) {
        body = '<span style="color:var(--text-muted);">—</span>';
    } else {
        const meta = LEVEL_META[row.level];
        const color = meta ? meta.color : 'var(--accent-blue)';
        const width = Math.max(0, Math.min(100, Number(row.value)));
        body = '<div style="display:flex;align-items:center;gap:0.45rem;min-width:110px;">'
            + '<strong style="color:' + color + ';min-width:44px;">' + esc(row.value) + '%</strong>'
            + '<div class="progress-bar" style="flex:1;height:5px;margin:0;">'
            + '<div class="progress-bar-fill" style="width:' + width + '%;background:' + color + ';"></div>'
            + '</div></div>';
    }
    if (row.stale) {
        // The stored number predates a scoring or severity-weight change; say
        // so on the row instead of letting it look as current as its neighbour.
        const why = row.recomputed_value != null
            ? __('stored value differs from its rule rows under the current severity weights')
            : __('stored under an earlier scoring configuration');
        body += ' <span title="' + esc(why) + '" aria-label="' + esc(why)
            + '" style="color:#e65100;font-size:0.72rem;">&#9888;</span>';
    }
    if (!_explainable(key) || !row.month || row.hospital_id == null) return body;
    const id = _detailId(row);
    return '<button type="button" data-qc-detail="' + esc(id) + '" aria-expanded="'
        + (_isOpen(key, id) ? 'true' : 'false') + '" title="'
        + esc(__('Show what makes this number')) + '" '
        + 'style="display:block;width:100%;padding:0;border:0;background:none;font:inherit;'
        + 'color:inherit;cursor:pointer;text-align:start;">' + body + '</button>';
}

function _gapCell(gap) {
    if (gap == null) return '<span style="color:var(--text-muted);">—</span>';
    const color = gap >= 0 ? '#2e7d32' : (gap >= -10 ? '#e65100' : '#c62828');
    return '<span style="color:' + color + ';font-weight:600;">' + (gap > 0 ? '+' : '') + esc(gap) + '</span>';
}

function _deltaCell(row) {
    const delta = row.delta;
    if (delta == null) return '<span style="color:var(--text-muted);">—</span>';
    const consecutive = !row.delta_base || _prevMonth(row.month) === row.delta_base;
    const suffix = (!consecutive && delta !== 0)
        ? ' <span style="color:var(--text-muted);font-weight:400;font-size:0.7rem;">vs '
            + esc(row.delta_base) + '</span>'
        : '';
    if (delta === 0) {
        return '<span style="color:var(--text-muted);font-weight:600;">0'
            + (consecutive ? '' : ' ' + suffix) + '</span>';
    }
    const up = delta > 0;
    const color = up ? '#2e7d32' : '#c62828';
    return '<span style="color:' + color + ';font-weight:600;white-space:nowrap;">'
        + (up ? '&#9650; ' : '&#9660; ') + (up ? '+' : '') + esc(delta) + suffix + '</span>';
}

// Each row drills into the hospital-month report the Quality Reports screen
// already knows how to open: screenUrl builds that screen's deep link, which
// applyBootScreen hands to openQualityReportFor. A row whose QualityScore row
// is missing (no valid report card) stays plain text.
function _reportLink(row) {
    if (!row.hospital) return '<span style="color:var(--text-muted);">—</span>';
    if (row.overall_score == null) return esc(row.hospital);
    const href = screenUrl('quality', { hospital: row.hospital, month: row.month });
    return '<a href="' + esc(href) + '" target="_blank" rel="noopener" '
        + 'title="' + esc(__('Open the Quality Report')) + '" '
        + 'style="color:var(--accent-blue);text-decoration:none;">'
        + esc(row.hospital)
        + ' <span style="font-size:0.7rem;opacity:0.7;" aria-hidden="true">&#8599;</span></a>';
}

function _cell(row, col, key) {
    if (col.type === 'hospital') return _reportLink(row);
    if (col.type === 'value') return _valueCell(row, key);
    if (col.type === 'level') return _levelBadge(row.level);
    if (col.type === 'gap') return _gapCell(row.gap);
    if (col.type === 'delta') return _deltaCell(row);
    const v = col.get ? col.get(row) : row[col.k];
    if (v == null) return '<span style="color:var(--text-muted);">—</span>';
    return col.type === 'num' ? esc(v) + '%' : esc(v);
}

function _completenessDetailHtml(d) {
    let html = '<div style="font-size:0.75rem;line-height:1.6;color:var(--text-secondary);">';
    if (d.applicable === false) {
        html += '<div style="color:var(--text-muted);">'
            + esc(__('N/A — no required indicator applies to this month')) + '</div>';
    }
    html += '<div><strong style="color:var(--text-primary);">' + esc(d.filled) + '</strong> '
        + esc(__('of')) + ' ' + esc(d.required) + ' '
        + esc(__('required indicators filled')) + '</div>';
    if (d.optional_filled) {
        html += '<div style="color:var(--text-muted);">' + esc(d.optional_filled) + ' '
            + esc(__('optional indicator value(s) also count toward the numerator'))
            + '</div>';
    }
    if (d.missing && d.missing.length) {
        html += '<div style="margin-top:0.25rem;"><strong style="color:var(--accent-red);">'
            + esc(d.missing.length) + ' ' + esc(__('missing required indicator(s)'))
            + ':</strong> '
            + d.missing.map(function(m) {
                return '<span title="' + esc(m.name) + '">' + esc(m.code) + '</span>';
            }).join(', ')
            + '</div>';
    } else {
        html += '<div style="margin-top:0.25rem;">'
            + esc(__('No required indicator is missing.')) + '</div>';
    }
    if (d.denominator != null) {
        // The denominator, spelled out: required − covered-by-total, beside the
        // disabled counts that kept indicators out of it.
        html += '<div style="margin-top:0.2rem;color:var(--text-muted);">'
            + esc(__('Denominator')) + ': ' + esc(d.denominator)
            + ' = ' + esc(d.required) + ' ' + esc(__('required'))
            + ' − ' + esc(d.covered_by_total) + ' ' + esc(__('covered by a total'))
            + ' · ' + esc(d.manual_disabled) + ' ' + esc(__('disabled manually'))
            + ' · ' + esc(d.auto_disabled) + ' ' + esc(__('auto-disabled (never reported)'))
            + '</div>';
    }
    return html + '</div>';
}

function _consistencyDetailHtml(d) {
    let html = '<div style="font-size:0.75rem;line-height:1.6;color:var(--text-secondary);">';
    if (d.recomputed_value != null && d.recomputed_value !== d.stored_value) {
        html += '<div style="color:#e65100;">' + esc(__('Under the current severity weights this month would be'))
            + ' ' + esc(d.recomputed_value) + '% (' + esc(__('stored')) + ' '
            + esc(d.stored_value) + '%)</div>';
    }
    html += '<div><strong style="color:var(--text-primary);">' + esc(d.rules_failed)
        + '</strong> ' + esc(__('of')) + ' ' + esc(d.rules_total) + ' '
        + esc(__('rules failed')) + ' — ' + esc(__('failed weight')) + ' '
        + '<strong style="color:var(--accent-red);">' + esc(d.failed_weight) + '</strong> '
        + esc(__('of')) + ' ' + esc(d.total_weight) + '</div>';
    if (d.severities && d.severities.length) {
        html += '<div style="margin-top:0.2rem;color:var(--text-muted);">'
            + d.severities.map(function(s) {
                return esc(s.severity) + ': ' + esc(s.failed) + '/' + esc(s.rules);
            }).join(' · ') + '</div>';
    }
    if (d.failed && d.failed.length) {
        html += '<ul style="margin:0.35rem 0 0;padding-inline-start:1.1rem;">'
            + d.failed.map(function(f) {
                return '<li><strong>' + esc(f.code) + '</strong> ' + esc(f.name || '')
                    + ' <span style="color:var(--text-muted);">(' + esc(f.severity)
                    + ' · ' + esc(__('weight')) + ' ' + esc(f.weight) + ')</span>'
                    + (f.details ? '<div style="color:var(--text-muted);">'
                        + esc(f.details) + '</div>' : '')
                    + '</li>';
            }).join('')
            + '</ul>';
    }
    return html + '</div>';
}

function _detailHtml(key, entry) {
    if (!entry || entry.loading) {
        return '<span style="color:var(--text-muted);font-size:0.75rem;">'
            + '<span class="spinner"></span> ' + esc(__('Loading...')) + '</span>';
    }
    if (entry.error) {
        return '<span style="color:var(--accent-red);font-size:0.75rem;">'
            + esc(entry.error) + '</span>';
    }
    const d = entry.data || {};
    if (d.available === false) {
        return '<span style="color:var(--text-muted);font-size:0.75rem;">'
            + esc(d.reason || __('No explanation available.')) + '</span>';
    }
    return key === 'completeness' ? _completenessDetailHtml(d) : _consistencyDetailHtml(d);
}

function _toggleDetail(root, key, id) {
    const st = _stateFor(key);
    if (!st.open) st.open = {};
    if (st.open[id]) {
        delete st.open[id];
        _paint(root, key);
        return;
    }
    st.open[id] = { loading: true };
    _paint(root, key);
    const parts = String(id).split('|');
    apiGet('/quality-components/' + key + '/detail?hospital_id='
        + encodeURIComponent(parts[0]) + '&month=' + encodeURIComponent(parts[1]))
        .then(function(d) {
            st.open[id] = { data: d };
            _paint(root, key);
        })
        .catch(function(err) {
            st.open[id] = { error: err && err.message ? err.message
                : __('Unable to load this component') };
            _paint(root, key);
        });
}

// ── network trend ───────────────────────────────────────────────────
// One point per month: the average of the rows in view for that month. It
// separates "every hospital had a bad month" from "one hospital slid for a
// year" without introducing any new scoring.
const _trendCharts = {};

function _paintTrend(root, key, rows) {
    const host = root.querySelector('[data-qc-trend]');
    if (!host) return;
    if (_trendCharts[key]) {
        _trendCharts[key].destroy();
        delete _trendCharts[key];
    }
    const byMonth = {};
    rows.forEach(function(r) {
        if (r.value == null || !r.month) return;
        if (!byMonth[r.month]) byMonth[r.month] = { sum: 0, n: 0 };
        byMonth[r.month].sum += Number(r.value);
        byMonth[r.month].n += 1;
    });
    const months = Object.keys(byMonth).sort();
    if (months.length < 2) {
        // A single month is not a trend; an empty card would just be noise.
        host.innerHTML = '';
        return;
    }
    const values = months.map(function(m) {
        return Math.round((byMonth[m].sum / byMonth[m].n) * 10) / 10;
    });
    // Zoom the Y axis to the data. A fixed 0-100 axis makes a 92%→88% slide look
    // like a flat line, which is exactly the change a reviewer needs to see.
    // The window is padded around the data, kept at least 10 points wide so
    // rounding noise is not blown up, and never leaves 0-100.
    const lo = Math.min.apply(null, values);
    const hi = Math.max.apply(null, values);
    const pad = Math.max((hi - lo) * 0.25, 0.5);
    let yMin = Math.max(0, Math.floor(lo - pad));
    let yMax = Math.min(100, Math.ceil(hi + pad));
    if (yMax - yMin < 10) {
        const mid = (yMin + yMax) / 2;
        yMin = Math.max(0, Math.round(mid - 5));
        yMax = Math.min(100, yMin + 10);
    }
    host.innerHTML = '<div class="card" style="padding:0.5rem 0.7rem;margin-bottom:0.8rem;">'
        + '<div style="font-size:0.75rem;color:var(--text-secondary);margin-bottom:0.3rem;" '
        + 'data-i18n="' + esc(__('Network average by month')) + '">'
        + esc(__('Network average by month')) + ' <span style="color:var(--text-muted);">'
        + esc(__('axis')) + ' ' + esc(yMin) + '–' + esc(yMax) + '%</span></div>'
        + '<div style="height:140px;position:relative;"><canvas data-qc-trend-canvas></canvas></div>'
        + '</div>';
    const canvas = host.querySelector('[data-qc-trend-canvas]');
    if (!canvas || typeof window.Chart === 'undefined') return;
    const label = key === 'confidence' ? 'Confidence'
        : (key === 'compliance' ? 'Rule Compliance'
            : (key === 'consistency' ? 'Consistency' : 'Completeness'));
    _trendCharts[key] = new window.Chart(canvas, {
        type: 'line',
        data: {
            labels: months,
            datasets: [{
                label: __(label),
                data: values,
                borderColor: '#1565c0',
                backgroundColor: 'rgba(21,101,192,0.12)',
                borderWidth: 2,
                pointRadius: 2,
                tension: 0.3,
                fill: true,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { min: yMin, max: yMax, ticks: { font: { size: 9 } } },
                x: { ticks: { font: { size: 9 }, maxRotation: 0, autoSkip: true } },
            },
        },
    });
}

function _paint(root, key) {
    const st = _stateFor(key);
    const data = st.data;
    if (!data) return;
    const series = _seriesByHospital(data);
    const withDelta = (data.rows || []).map(function(r) {
        const change = _deltaFor(r, series);
        return Object.assign({}, r, {
            delta: change ? change.value : null,
            delta_base: change ? change.base : null,
        });
    });
    const rows = _filteredRows(withDelta, st);
    // The average follows the filters: it is the hospital's mean across the
    // hospital-months actually in view, so the column cannot contradict the
    // table beneath it when a month, hospital or the declining filter is on.
    const avgMap = {};
    const avgCounts = {};
    rows.forEach(function(r) {
        if (r.value == null || !r.hospital) return;
        if (!avgMap[r.hospital]) { avgMap[r.hospital] = 0; avgCounts[r.hospital] = 0; }
        avgMap[r.hospital] += Number(r.value);
        avgCounts[r.hospital] += 1;
    });
    Object.keys(avgMap).forEach(function(h) {
        avgMap[h] = avgCounts[h] ? Math.round((avgMap[h] / avgCounts[h]) * 10) / 10 : null;
    });
    st.hospitalAvg = avgMap;
    const cols = _columns(key);
    const sorted = _sortRows(rows, st, cols);
    // What the table shows, kept for the CSV export so both agree exactly.
    _lastView[key] = { cols: cols, rows: sorted };
    const summary = _summary(rows, key);
    _paintTrend(root, key, rows);

    const summaryEl = root.querySelector('[data-qc-summary]');
    if (summaryEl) {
        const avgText = summary.average == null ? '—' : summary.average + '%';
        // Completeness, Consistency and Confidence carry no graded cards (no
        // target bands, no confidence levels): only the average, how many
        // hospital-months were loaded and how many hospitals they cover.
        const simpleCards = (key === 'completeness' || key === 'consistency'
            || key === 'confidence');
        const goodLabel = 'On target';
        const badLabel = 'Below target';
        summaryEl.innerHTML =
            _card(avgText, 'Average')
            + (simpleCards ? '' : _card(summary.good, goodLabel, '#2e7d32'))
            + (simpleCards ? '' : _card(summary.bad, badLabel, '#c62828'))
            + _card(summary.count, 'Hospital-months')
            + _card(summary.hospitals, 'Hospitals');
    }

    const countEl = root.querySelector('[data-qc-count]');
    if (countEl) {
        countEl.textContent = sorted.length + ' / ' + (data.rows || []).length;
    }

    const tableEl = root.querySelector('[data-qc-table]');
    if (!tableEl) return;
    if (!sorted.length) {
        tableEl.innerHTML = '<div class="card" style="padding:1.5rem;text-align:center;color:var(--text-muted);">'
            + '<div style="font-size:1.5rem;margin-bottom:0.4rem;opacity:0.4;">&#128202;</div>'
            + '<div data-i18n="No results match the current filters.">No results match the current filters.</div>'
            + '</div>';
        if (typeof window.applyLang === 'function') window.applyLang();
        return;
    }

    let html = '<div class="card" style="padding:0.4rem 0.6rem;overflow-x:auto;">'
        + '<table style="width:100%;border-collapse:collapse;font-size:0.78rem;">'
        + '<thead><tr style="border-bottom:2px solid var(--border-default);text-align:start;color:var(--text-secondary);">';
    cols.forEach(function(col) {
        const active = st.sortKey === col.k;
        const arrow = active ? (st.sortDir === 'asc' ? ' \u25B2' : ' \u25BC') : '';
        html += '<th scope="col" data-sort="' + col.k + '" title="' + esc(__('Sort by') + ' ' + col.label)
            + '" style="padding:0.4rem;cursor:pointer;white-space:nowrap;text-align:start;'
            + (active ? 'color:var(--accent-blue);' : '') + '">'
            + '<span data-i18n="' + esc(col.label) + '">' + esc(col.label) + '</span>' + arrow + '</th>';
    });
    html += '</tr></thead><tbody>';
    sorted.forEach(function(row) {
        html += '<tr style="border-bottom:1px solid var(--border-default);">';
        cols.forEach(function(col) {
            html += '<td style="padding:0.35rem 0.4rem;">' + _cell(row, col, key) + '</td>';
        });
        html += '</tr>';
        const id = _detailId(row);
        if (st.open && st.open[id]) {
            html += '<tr><td colspan="' + cols.length + '" style="padding:0.45rem 0.6rem 0.7rem;'
                + 'background:var(--bg-elevated);border-bottom:1px solid var(--border-default);">'
                + _detailHtml(key, st.open[id]) + '</td></tr>';
        }
    });
    html += '</tbody></table></div>';
    tableEl.innerHTML = html;
    if (typeof window.applyLang === 'function') window.applyLang();
}

// ── shareable filters ────────────────────────────────────────────────
// The screen's filters live in the URL under ``qc_*`` keys: the shell already
// routes on ?screen=, so a namespaced prefix keeps an investigation link
// ("consistency, this hospital, declining only") intact without colliding with
// the boot parameters main.js reads.
const URL_KEYS = {
    month: 'qc_month',
    hospital: 'qc_hospital',
    declining: 'qc_declining',
    query: 'qc_q',
};

function _readUrlFilters(key, data) {
    const st = _stateFor(key);
    let params;
    try {
        params = new URLSearchParams(window.location.search || '');
    } catch (e) {
        return;
    }
    const month = params.get(URL_KEYS.month);
    const hospital = params.get(URL_KEYS.hospital);
    const query = params.get(URL_KEYS.query);
    const declining = params.get(URL_KEYS.declining);
    st.month = (month && (data.months || []).indexOf(month) !== -1) ? month : 'all';
    // Only accept a hospital this payload actually lists: a link from another
    // user's scope must not leave the select blank.
    const known = {};
    (data.rows || []).forEach(function(r) { if (r.hospital) known[r.hospital] = true; });
    st.hospital = (hospital && known[hospital]) ? hospital : 'all';
    st.declining = declining === '1' || declining === 'true';
    st.query = query || '';
}

function _writeUrlFilters(key) {
    const st = _stateFor(key);
    try {
        const url = new URL(window.location.href);
        const setOrDrop = function(param, value, empty) {
            if (value && value !== empty) url.searchParams.set(param, value);
            else url.searchParams.delete(param);
        };
        setOrDrop(URL_KEYS.month, st.month, 'all');
        setOrDrop(URL_KEYS.hospital, st.hospital, 'all');
        setOrDrop(URL_KEYS.query, String(st.query || '').trim(), '');
        if (st.declining) url.searchParams.set(URL_KEYS.declining, '1');
        else url.searchParams.delete(URL_KEYS.declining);
        window.history.replaceState({}, '', url.toString());
    } catch (e) { /* history unavailable — filters still work in-page */ }
}

// ── CSV export ──────────────────────────────────────────────────────
// Exports the rows the table is showing (same filters, same order) rather than
// the whole payload, so what lands in Excel is what the reviewer just looked at.
const _lastView = {};

function _csvCell(value) {
    const s = value == null ? '' : String(value);
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

function _csvFor(key) {
    const view = _lastView[key];
    if (!view) return null;
    const header = view.cols.map(function(c) { return _csvCell(c.label); }).join(',');
    const lines = view.rows.map(function(r) {
        return view.cols.map(function(c) {
            if (c.type === 'hospital') return _csvCell(r.hospital);
            if (c.type === 'value') {
                if (r.applicable === false) return _csvCell('N/A');
                return _csvCell(r.value == null ? '' : r.value);
            }
            if (c.type === 'delta') return _csvCell(r.delta == null ? '' : r.delta);
            if (c.type === 'level') return _csvCell((LEVEL_META[r.level] || {}).label || '');
            if (c.type === 'gap') return _csvCell(r.gap == null ? '' : r.gap);
            const v = c.get ? c.get(r) : r[c.k];
            return _csvCell(v == null ? '' : v);
        }).join(',');
    });
    return [header].concat(lines).join('\r\n');
}

function _downloadCsv(key) {
    const csv = _csvFor(key);
    if (csv == null) return;
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.href = url;
    link.download = 'quality-' + key + '-' + new Date().toISOString().slice(0, 10) + '.csv';
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(function() { URL.revokeObjectURL(url); }, 0);
}

function _shell(root, key, data) {
    const st = _stateFor(key);
    const isConfidence = key === 'confidence';
    const weight = data.weight == null ? null : Math.round(data.weight * 1000) / 10;
    const notes = [];
    if (weight != null) notes.push(__('Weight in the Quality Score') + ': ' + weight + '%');
    if (key !== 'completeness' && key !== 'consistency' && data.target != null) notes.push(__('Target') + ': ' + data.target + '%');
    if (data.excluded_failed) {
        notes.push(data.excluded_failed + ' ' + __('failed analysis row(s) excluded'));
    }
    if (data.stale_rows) {
        notes.push(data.stale_rows + ' ' + __('row(s) computed under an earlier configuration — re-analysis pending'));
    }
    const months = (data.months || []).slice().sort().reverse();
    const hospitals = [];
    const seenHospitals = {};
    (data.rows || []).forEach(function(r) {
        if (!r.hospital || seenHospitals[r.hospital]) return;
        seenHospitals[r.hospital] = true;
        hospitals.push(r.hospital);
    });
    hospitals.sort();
    root.innerHTML =
        '<div style="display:flex;flex-wrap:wrap;gap:0.4rem;align-items:center;margin-bottom:0.7rem;'
        + 'font-size:0.78rem;color:var(--text-secondary);">'
        + '<span data-i18n="' + esc(data.label) + '">' + esc(data.label) + '</span>'
        + (notes.length ? '<span style="color:var(--text-muted);">·</span><span>'
            + notes.map(esc).join(' · ') + '</span>' : '')
        + '</div>'
        + '<div style="font-size:0.78rem;color:var(--text-muted);margin-bottom:0.8rem;">'
        + '<span data-i18n="' + esc(data.description) + '">' + esc(data.description) + '</span></div>'
        + '<div data-qc-summary style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));'
        + 'gap:0.6rem;margin-bottom:1rem;"></div>'
        + '<div data-qc-trend></div>'
        + '<div class="card" style="padding:0.55rem 0.75rem;margin-bottom:0.8rem;">'
        + '<div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;">'
        + '<label for="qcMonth-' + key + '" style="font-size:0.75rem;color:var(--text-secondary);" data-i18n="Month">Month</label>'
        + '<select id="qcMonth-' + key + '" data-qc-filter="month" style="font-size:0.78rem;padding:0.2rem 0.4rem;">'
        + '<option value="all" data-i18n="All months">All months</option>'
        + months.map(function(m) { return '<option value="' + esc(m) + '">' + esc(m) + '</option>'; }).join('')
        + '</select>'
        + '<label for="qcHospital-' + key + '" style="font-size:0.75rem;color:var(--text-secondary);" data-i18n="Hospital">Hospital</label>'
        + '<select id="qcHospital-' + key + '" data-qc-filter="hospital" style="font-size:0.78rem;padding:0.2rem 0.4rem;max-width:220px;">'
        + '<option value="all" data-i18n="All hospitals">All hospitals</option>'
        + hospitals.map(function(h) { return '<option value="' + esc(h) + '">' + esc(h) + '</option>'; }).join('')
        + '</select>'
        + '<label style="display:inline-flex;align-items:center;gap:0.3rem;font-size:0.75rem;'
        + 'color:var(--text-secondary);cursor:pointer;">'
        + '<input type="checkbox" data-qc-filter="declining" style="margin:0;">'
        + '<span data-i18n="Declining only">Declining only</span></label>'
        + '<input data-qc-filter="search" type="text" value="' + esc(st.query) + '" '
        + 'placeholder="' + esc(__('Search hospital')) + '" aria-label="' + esc(__('Search hospital'))
        + '" style="font-size:0.78rem;padding:0.25rem 0.5rem;min-width:180px;border:1px solid var(--border-default);'
        + 'border-radius:4px;background:var(--bg-elevated);color:var(--text-primary);">'
        + '<button type="button" data-qc-export style="margin-inline-start:auto;font-size:0.75rem;'
        + 'padding:0.22rem 0.6rem;border:1px solid var(--border-default);border-radius:4px;'
        + 'background:var(--bg-elevated);color:var(--text-primary);cursor:pointer;">'
        + esc(__('Export CSV')) + '</button>'
        + '<span style="font-size:0.72rem;color:var(--text-muted);" data-qc-count></span>'
        + '</div></div>'
        + '<div data-qc-table></div>'
        + '<div style="font-size:0.68rem;color:var(--text-muted);margin-top:0.5rem;" data-i18n="'
        + esc(isConfidence
            ? 'Confidence is a separate reliability score, not a weighted part of the Quality Score.'
            : 'Values are the stored Quality Score components; completeness is recalculated at read time.')
        + '">'
        + esc(isConfidence
            ? 'Confidence is a separate reliability score, not a weighted part of the Quality Score.'
            : 'Values are the stored Quality Score components; completeness is recalculated at read time.')
        + '</div>';
    // Restore this screen's own filters from the URL (or the defaults) and
    // reflect them back into the controls the shell just rendered.
    _readUrlFilters(key, data);
    const monthSel = root.querySelector('[data-qc-filter="month"]');
    if (monthSel) monthSel.value = st.month;
    const hospitalSel = root.querySelector('[data-qc-filter="hospital"]');
    if (hospitalSel) hospitalSel.value = st.hospital;
    const decliningBox = root.querySelector('[data-qc-filter="declining"]');
    if (decliningBox) decliningBox.checked = st.declining;
    const searchBox = root.querySelector('[data-qc-filter="search"]');
    if (searchBox) searchBox.value = st.query;
    _paint(root, key);
}

function _bind(root, key) {
    if (root.dataset.qcBound === '1') return;
    root.dataset.qcBound = '1';
    root.addEventListener('change', function(e) {
        if (e.target.matches('[data-qc-filter="month"]')) {
            _stateFor(key).month = e.target.value;
        } else if (e.target.matches('[data-qc-filter="hospital"]')) {
            _stateFor(key).hospital = e.target.value;
        } else if (e.target.matches('[data-qc-filter="declining"]')) {
            _stateFor(key).declining = e.target.checked;
        } else {
            return;
        }
        _writeUrlFilters(key);
        _paint(root, key);
    });
    root.addEventListener('input', function(e) {
        if (!e.target.matches('[data-qc-filter="search"]')) return;
        _stateFor(key).query = e.target.value;
        _writeUrlFilters(key);
        _paint(root, key);
    });
    root.addEventListener('click', function(e) {
        if (e.target.closest('[data-qc-export]')) {
            e.preventDefault();
            _downloadCsv(key);
            return;
        }
        const trigger = e.target.closest('[data-qc-detail]');
        if (trigger) {
            e.preventDefault();
            _toggleDetail(root, key, trigger.getAttribute('data-qc-detail'));
            return;
        }
        const th = e.target.closest('th[data-sort]');
        if (!th) return;
        const st = _stateFor(key);
        const k = th.getAttribute('data-sort');
        if (st.sortKey === k) {
            st.sortDir = st.sortDir === 'asc' ? 'desc' : 'asc';
        } else {
            st.sortKey = k;
            st.sortDir = 'asc';
        }
        _paint(root, key);
    });
}

async function _load(root, key) {
    const st = _stateFor(key);
    try {
        const data = await apiGet('/quality-components/' + key);
        st.data = data;
        _shell(root, key, data);
    } catch (err) {
        root.innerHTML = '<div class="card" style="padding:1.5rem;text-align:center;color:var(--accent-red);">'
            + esc(err && err.message ? err.message : __('Unable to load this component'))
            + '</div>';
    }
}

/**
 * Mount one component page inside any container. ``key`` is either the
 * component key (completeness, compliance, …) or the tab name that owns it.
 * The merged Validation Result screen uses this to show the compliance view in
 * one of its own sub-tabs.
 */
export function mountQualityComponent(root, key) {
    const compKey = PAGE_KEY_LIST.indexOf(key) !== -1 ? key : PAGES[key];
    if (!root || !compKey) return;
    if (root.dataset.qcMounted === '1') return;
    root.dataset.qcMounted = '1';
    // The container ships its own spinner; replace it once data arrives.
    _bind(root, compKey);
    _load(root, compKey);
}

/**
 * Mount the component page that is currently active. Called from main.js when
 * one of the four quality-component tabs is opened.
 */
export function initQualityComponents() {
    const pane = document.querySelector('.tab-content.active');
    if (!pane) return;
    // The pane id carries the loader's ``tab-`` prefix (tab-quality-completeness);
    // PAGES is keyed by the tab name switchTab uses, so drop it before lookup.
    const key = PAGES[String(pane.id || '').replace(/^tab-/, '')];
    if (!key) return;
    mountQualityComponent(pane.querySelector('[data-qc-component]'), key);
}
