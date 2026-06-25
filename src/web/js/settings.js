/* 设置页逻辑 */

const GB = 1024 ** 3;
let scanPaths = [];
let excludePaths = [];

function renderPathList(listEl, arr, onRemove) {
    if (!arr.length) {
        listEl.innerHTML = '<div class="empty">暂无</div>';
        return;
    }
    listEl.innerHTML = arr.map((p, i) => `
        <li>
            <span>${p}</span>
            <button class="rm" data-i="${i}" title="移除">✕</button>
        </li>`).join('');
    listEl.querySelectorAll('.rm').forEach((b) =>
        b.addEventListener('click', () => onRemove(+b.dataset.i)));
}

function renderScanPaths() {
    renderPathList(document.getElementById('scanPathList'), scanPaths, (i) => {
        scanPaths.splice(i, 1); renderScanPaths();
    });
}
function renderExcludePaths() {
    renderPathList(document.getElementById('excludePathList'), excludePaths, (i) => {
        excludePaths.splice(i, 1); renderExcludePaths();
    });
}

function syncThreshold(gb) {
    document.getElementById('thresholdSlider').value = Math.min(50, Math.round(gb));
    document.getElementById('thresholdInput').value = gb;
    document.getElementById('thresholdLabel').textContent = gb.toFixed(1) + ' GB';
}

async function loadSettings() {
    const s = await API.get('/settings');
    syncThreshold(s.threshold_bytes / GB);
    scanPaths = [...s.scan_paths];
    excludePaths = [...s.exclude_paths];
    document.getElementById('scanInterval').value = s.scan_interval_seconds;
    document.getElementById('retentionDays').value = s.retention_days;
    renderScanPaths();
    renderExcludePaths();
}

async function saveSettings() {
    const gb = parseFloat(document.getElementById('thresholdInput').value) || 5;
    const payload = {
        threshold_bytes: Math.round(gb * GB),
        scan_paths: scanPaths,
        exclude_paths: excludePaths,
        scan_interval_seconds: parseInt(document.getElementById('scanInterval').value) || 3600,
        retention_days: parseInt(document.getElementById('retentionDays').value) || 30,
    };
    try {
        await API.put('/settings', payload);
        toast('设置已保存', 'ok');
    } catch (e) {
        toast('保存失败：' + e.message, 'err');
    }
}

document.addEventListener('DOMContentLoaded', async () => {
    await loadSettings();

    const slider = document.getElementById('thresholdSlider');
    const input = document.getElementById('thresholdInput');
    slider.addEventListener('input', () => syncThreshold(parseFloat(slider.value)));
    input.addEventListener('input', () => {
        const v = parseFloat(input.value) || 1;
        document.getElementById('thresholdSlider').value = Math.min(50, Math.round(v));
        document.getElementById('thresholdLabel').textContent = v.toFixed(1) + ' GB';
    });

    document.getElementById('addScanPath').addEventListener('click', () => {
        const el = document.getElementById('newScanPath');
        const v = el.value.trim();
        if (v && !scanPaths.includes(v)) { scanPaths.push(v); renderScanPaths(); el.value = ''; }
    });
    document.getElementById('addExcludePath').addEventListener('click', () => {
        const el = document.getElementById('newExcludePath');
        const v = el.value.trim();
        if (v && !excludePaths.includes(v)) { excludePaths.push(v); renderExcludePaths(); el.value = ''; }
    });

    document.getElementById('saveBtn').addEventListener('click', saveSettings);

    document.getElementById('scanNowBtn').addEventListener('click', async (e) => {
        const btn = e.target;
        btn.disabled = true; btn.textContent = '扫描中...';
        try {
            const r = await API.post('/scan');
            toast(`扫描完成：新增 ${r.new || 0}`, 'ok');
        } catch (err) { toast('扫描失败', 'err'); }
        finally { btn.disabled = false; btn.textContent = '立即扫描'; }
    });

    document.getElementById('clearBtn').addEventListener('click', async () => {
        if (!confirm('确定清空所有大文件记录？此操作不可恢复。')) return;
        try { await API.del('/files'); toast('已清空所有记录', 'ok'); }
        catch (e) { toast('清空失败', 'err'); }
    });
});
