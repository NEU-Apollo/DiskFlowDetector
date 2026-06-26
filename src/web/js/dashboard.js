/* 仪表盘逻辑：磁盘环、统计、趋势图、分布图、文件列表 */

let trendChart = null;
let categoryChart = null;
let currentPeriod = 'day';

// 文件列表状态
const fileState = { page: 0, limit: 20, search: '', category: '', sort_by: 'size', include_ignored: true };

/* ---------- 标签切换 ---------- */
function setupTabs() {
    document.querySelectorAll('[data-tab]').forEach((el) => {
        el.addEventListener('click', (e) => {
            const tab = el.dataset.tab;
            if (!document.getElementById(tab)) return;
            e.preventDefault();
            document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
            document.querySelectorAll('.tab').forEach((t) => {
                if (t.dataset.tab === tab) t.classList.add('active');
            });
            document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
            document.getElementById(tab).classList.add('active');
            if (tab === 'files') loadFiles();
        });
    });
}

/* ---------- 磁盘环 + 渐变 ---------- */
function injectGradient() {
    const svg = document.querySelector('.ring');
    if (!svg || svg.querySelector('#grad')) return;
    const ns = 'http://www.w3.org/2000/svg';
    const defs = document.createElementNS(ns, 'defs');
    const grad = document.createElementNS(ns, 'linearGradient');
    grad.id = 'grad';
    grad.setAttribute('x1', '0'); grad.setAttribute('y1', '0');
    grad.setAttribute('x2', '1'); grad.setAttribute('y2', '1');
    [['0%', '#6366F1'], ['100%', '#8B5CF6']].forEach(([o, c]) => {
        const s = document.createElementNS(ns, 'stop');
        s.setAttribute('offset', o); s.setAttribute('stop-color', c);
        grad.appendChild(s);
    });
    defs.appendChild(grad);
    svg.insertBefore(defs, svg.firstChild);
}

function renderDisk(disk) {
    const pct = disk.percent || 0;
    document.getElementById('diskPercent').textContent = pct + '%';
    document.getElementById('diskUsedText').textContent =
        `${humanSize(disk.used)} / ${humanSize(disk.total)}`;
    document.getElementById('diskUsed').textContent = humanSize(disk.used);
    document.getElementById('diskFree').textContent = humanSize(disk.free);
    document.getElementById('diskTotal').textContent = humanSize(disk.total);

    const circ = 2 * Math.PI * 78;
    const fg = document.getElementById('ringFg');
    fg.style.strokeDasharray = circ;
    fg.style.strokeDashoffset = circ * (1 - pct / 100);
    // 颜色随使用率变化
    let color = '#10B981';
    if (pct >= 90) color = '#EF4444';
    else if (pct >= 75) color = '#F59E0B';
    else if (pct >= 50) color = '#6366F1';
    fg.style.stroke = color;
}

/* ---------- 统计卡 ---------- */
function renderSummary(s) {
    countUp(document.getElementById('statTotal'), s.total_count);
    countUp(document.getElementById('statWeek'), s.week_new_count);
    document.getElementById('statSize').textContent = humanSize(s.total_size);
    document.getElementById('statTopCat').textContent = s.top_category || '-';
    renderDisk(s.disk);
}

/* ---------- 趋势图 ---------- */
async function loadTrend() {
    const data = await API.get(`/trend?period=${currentPeriod}&days=90`);
    const labels = data.map((d) => d.bucket);
    const sizes = data.map((d) => +(d.size / 1024 ** 3).toFixed(2));
    const counts = data.map((d) => d.count);

    const ctx = document.getElementById('trendChart');
    if (trendChart) trendChart.destroy();
    const grad = ctx.getContext('2d').createLinearGradient(0, 0, 0, 240);
    grad.addColorStop(0, 'rgba(99,102,241,.45)');
    grad.addColorStop(1, 'rgba(99,102,241,0)');

    trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: '新增体积 (GB)', data: sizes, borderColor: '#8B5CF6',
                    backgroundColor: grad, fill: true, tension: .4, borderWidth: 2,
                    pointRadius: 3, pointBackgroundColor: '#A78BFA', yAxisID: 'y',
                },
                {
                    label: '新增数量', data: counts, borderColor: '#06B6D4',
                    backgroundColor: 'transparent', tension: .4, borderWidth: 2,
                    pointRadius: 3, pointBackgroundColor: '#06B6D4', yAxisID: 'y1',
                },
            ],
        },
        options: chartCommonOptions(true),
    });
}

function chartCommonOptions(dual) {
    const grid = { color: 'rgba(148,163,184,.08)' };
    const ticks = { color: '#94A3B8', font: { size: 11 } };
    const opt = {
        responsive: true, maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
            legend: { labels: { color: '#CBD5E1', usePointStyle: true, font: { size: 12 } } },
            tooltip: {
                backgroundColor: '#1E293B', borderColor: '#334155', borderWidth: 1,
                titleColor: '#F1F5F9', bodyColor: '#CBD5E1', padding: 12, cornerRadius: 10,
            },
        },
        scales: {
            x: { grid, ticks },
            y: { grid, ticks, position: 'left', title: { display: true, text: 'GB', color: '#94A3B8' } },
        },
    };
    if (dual) {
        opt.scales.y1 = { grid: { drawOnChartArea: false }, ticks, position: 'right', title: { display: true, text: '数量', color: '#94A3B8' } };
    }
    return opt;
}

/* ---------- 类型分布 ---------- */
async function loadCategories() {
    const data = await API.get('/categories');
    const labels = data.map((d) => d.category);
    const sizes = data.map((d) => d.size);
    const colors = labels.map(catColor);

    const ctx = document.getElementById('categoryChart');
    if (categoryChart) categoryChart.destroy();
    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: { labels, datasets: [{ data: sizes, backgroundColor: colors, borderColor: '#0F172A', borderWidth: 2 }] },
        options: {
            responsive: true, cutout: '62%',
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1E293B', padding: 12, cornerRadius: 10,
                    callbacks: { label: (c) => `${c.label}: ${humanSize(c.raw)}` },
                },
            },
        },
    });

    const legend = document.getElementById('categoryLegend');
    if (!data.length) { legend.innerHTML = '<div class="empty">暂无数据</div>'; return; }
    legend.innerHTML = data.map((d) => `
        <div class="row" data-cat="${d.category}">
            <span class="name"><i class="swatch" style="background:${catColor(d.category)}"></i>${d.category}</span>
            <span class="val">${d.count} 个 · ${humanSize(d.size)}</span>
        </div>`).join('');
    legend.querySelectorAll('.row').forEach((row) => {
        row.addEventListener('click', () => {
            fileState.category = row.dataset.cat;
            fileState.page = 0;
            document.getElementById('categoryFilter').value = row.dataset.cat;
            switchToFiles();
        });
    });
}

/* ---------- Top 文件 ---------- */
async function loadTopFiles() {
    const { items } = await API.get('/files/top?n=10');
    const wrap = document.getElementById('topFiles');
    if (!items.length) { wrap.innerHTML = '<div class="empty">暂无大文件记录，点击"立即扫描"开始检测</div>'; return; }
    wrap.innerHTML = items.map((f, i) => `
        <div class="fp-row" title="${f.path}">
            <span class="fp-rank">${i + 1}</span>
            <span class="fp-tag">${f.category}</span>
            <div class="fp-info">
                <div class="fp-name">${baseName(f.path)}</div>
                <div class="fp-path">${f.path}</div>
            </div>
            <span class="fp-size">${humanSize(f.size)}</span>
        </div>`).join('');
}

/* ---------- 文件列表 ---------- */
function switchToFiles() {
    document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
    document.querySelector('.tab[data-tab="files"]').classList.add('active');
    document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
    document.getElementById('files').classList.add('active');
    loadFiles();
}

async function loadFiles() {
    const q = new URLSearchParams({
        search: fileState.search, category: fileState.category,
        sort_by: fileState.sort_by, order: 'desc',
        include_ignored: fileState.include_ignored,
        limit: fileState.limit, offset: fileState.page * fileState.limit,
    });
    if (!fileState.category) q.delete('category');
    if (!fileState.search) q.delete('search');
    const data = await API.get('/files?' + q.toString());
    const body = document.getElementById('filesBody');
    if (!data.items.length) {
        body.innerHTML = '<tr><td colspan="6"><div class="empty">没有匹配的大文件</div></td></tr>';
    } else {
        body.innerHTML = data.items.map((f) => `
            <tr class="${f.ignored ? 'row-ignored' : ''}">
                <td class="td-name" title="${f.path}">
                    <div class="n">${baseName(f.path)}${f.ignored ? '<span class="tag-ignored">已忽略</span>' : ''}</div>
                    <div class="p">${f.path}</div>
                </td>
                <td><span class="badge">${f.category}</span></td>
                <td class="size-cell">${humanSize(f.size)}</td>
                <td>${fmtTime(f.first_seen)}</td>
                <td><span class="badge ${f.discovered_by === 'fsevents' ? 'fs' : ''}">${f.discovered_by === 'fsevents' ? '实时' : '扫描'}</span></td>
                <td>
                    <button class="icon-btn ignore" title="${f.ignored ? '取消忽略' : '忽略'}" data-ignore="${f.id}" data-state="${f.ignored ? 1 : 0}">${f.ignored ? '↩' : '🚫'}</button>
                    <button class="icon-btn" title="删除记录" data-del="${f.id}">🗑</button>
                </td>
            </tr>`).join('');
        body.querySelectorAll('[data-del]').forEach((b) =>
            b.addEventListener('click', () => removeFile(b.dataset.del)));
        body.querySelectorAll('[data-ignore]').forEach((b) =>
            b.addEventListener('click', () => toggleIgnore(b.dataset.ignore, b.dataset.state === '1')));
    }
    const totalPages = Math.max(1, Math.ceil(data.total / fileState.limit));
    document.getElementById('pageInfo').textContent =
        `第 ${fileState.page + 1} / ${totalPages} 页 · 共 ${data.total} 个`;
    document.getElementById('prevPage').disabled = fileState.page === 0;
    document.getElementById('nextPage').disabled = fileState.page >= totalPages - 1;
}

async function removeFile(id) {
    try { await API.del('/files/' + id); toast('已删除记录', 'ok'); loadFiles(); refreshDashboard(); }
    catch (e) { toast('删除失败', 'err'); }
}
async function toggleIgnore(id, currentlyIgnored) {
    const next = !currentlyIgnored;
    try {
        await API.post(`/files/${id}/ignore?ignored=${next}`);
        toast(next ? '已忽略' : '已取消忽略', 'ok');
        loadFiles(); refreshDashboard();
    } catch (e) { toast('操作失败', 'err'); }
}

/* ---------- 分类下拉填充 ---------- */
async function fillCategoryFilter() {
    const data = await API.get('/categories');
    const sel = document.getElementById('categoryFilter');
    sel.innerHTML = '<option value="">全部类型</option>' +
        data.map((d) => `<option value="${d.category}">${d.category} (${d.count})</option>`).join('');
}

/* ---------- 扫描 ---------- */
async function triggerScan() {
    const btn = document.getElementById('scanBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spin"></span> 扫描中...';
    try {
        const r = await API.post('/scan');
        toast(`扫描完成：新增 ${r.new || 0}，更新 ${r.updated || 0}`, 'ok');
        await refreshAll();
    } catch (e) {
        toast('扫描失败：' + e.message, 'err');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<span class="scan-dot"></span> 立即扫描';
    }
}

/* ---------- 刷新 ---------- */
async function refreshDashboard() {
    try {
        const s = await API.get('/summary');
        renderSummary(s);
        await Promise.all([loadCategories(), loadTopFiles()]);
    } catch (e) { console.error(e); }
}
async function refreshAll() {
    await refreshDashboard();
    await loadTrend();
    await fillCategoryFilter();
    if (document.getElementById('files').classList.contains('active')) loadFiles();
}

/* ---------- 初始化 ---------- */
document.addEventListener('DOMContentLoaded', async () => {
    injectGradient();
    setupTabs();

    document.getElementById('scanBtn').addEventListener('click', triggerScan);

    document.getElementById('trendSeg').querySelectorAll('.seg-btn').forEach((b) => {
        b.addEventListener('click', () => {
            document.querySelectorAll('#trendSeg .seg-btn').forEach((x) => x.classList.remove('active'));
            b.classList.add('active');
            currentPeriod = b.dataset.period;
            loadTrend();
        });
    });

    // 文件列表交互
    let searchTimer;
    document.getElementById('searchInput').addEventListener('input', (e) => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => { fileState.search = e.target.value; fileState.page = 0; loadFiles(); }, 350);
    });
    document.getElementById('categoryFilter').addEventListener('change', (e) => {
        fileState.category = e.target.value; fileState.page = 0; loadFiles();
    });
    document.getElementById('sortSelect').addEventListener('change', (e) => {
        fileState.sort_by = e.target.value; fileState.page = 0; loadFiles();
    });
    document.getElementById('toggleIgnored').addEventListener('change', (e) => {
        fileState.include_ignored = e.target.checked; fileState.page = 0; loadFiles();
    });
    document.getElementById('prevPage').addEventListener('click', () => { if (fileState.page > 0) { fileState.page--; loadFiles(); } });
    document.getElementById('nextPage').addEventListener('click', () => { fileState.page++; loadFiles(); });

    // 支持从其它页面（如设置页）通过 ?view=files 直接打开大文件列表视图。
    // 必须在任何 await 之前完成视图切换，否则 refreshAll 的网络等待期间会先
    // 显示默认的仪表盘，await 结束后才跳到列表，造成「先闪一下仪表盘」的观感。
    if (new URLSearchParams(location.search).get('view') === 'files') {
        switchToFiles();
    }

    await refreshAll();

    // 每 30 秒自动刷新仪表盘；若正停留在大文件列表视图，也一并刷新列表，
    // 这样文件被删除/新增后无需手动切换标签即可看到变化。
    setInterval(() => {
        refreshDashboard();
        if (document.getElementById('files').classList.contains('active')) loadFiles();
    }, 30000);
});
