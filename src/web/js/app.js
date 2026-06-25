/* 公共工具：API 请求、格式化、Toast、时钟 */

const API = {
    async get(path) {
        const r = await fetch('/api' + path);
        if (!r.ok) throw new Error(await r.text());
        return r.json();
    },
    async put(path, body) {
        const r = await fetch('/api' + path, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        if (!r.ok) throw new Error(await r.text());
        return r.json();
    },
    async post(path) {
        const r = await fetch('/api' + path, { method: 'POST' });
        if (!r.ok) throw new Error(await r.text());
        return r.json();
    },
    async del(path) {
        const r = await fetch('/api' + path, { method: 'DELETE' });
        if (!r.ok) throw new Error(await r.text());
        return r.json();
    },
};

function humanSize(bytes) {
    if (!bytes || bytes < 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB'];
    let i = 0, n = bytes;
    while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
    return (i === 0 ? n : n.toFixed(2)) + ' ' + units[i];
}

function fmtTime(iso) {
    if (!iso) return '-';
    const d = new Date(iso);
    if (isNaN(d)) return iso;
    const p = (x) => String(x).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

function baseName(path) {
    if (!path) return '';
    const parts = path.split('/');
    return parts[parts.length - 1] || path;
}

let toastTimer = null;
function toast(msg, type = '') {
    const el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.className = 'toast show ' + type;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.className = 'toast ' + type; }, 2600);
}

function countUp(el, target, suffix = '') {
    if (!el) return;
    const start = Number(el.dataset.count || 0);
    const dur = 700;
    const t0 = performance.now();
    function step(now) {
        const p = Math.min(1, (now - t0) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        const val = Math.round(start + (target - start) * eased);
        el.textContent = val + suffix;
        if (p < 1) requestAnimationFrame(step);
        else el.dataset.count = target;
    }
    requestAnimationFrame(step);
}

// 时钟
function startClock() {
    const el = document.getElementById('clock');
    if (!el) return;
    const tick = () => {
        const d = new Date();
        const p = (x) => String(x).padStart(2, '0');
        el.textContent = `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
    };
    tick();
    setInterval(tick, 1000);
}

// 类型 -> 颜色
const CAT_COLORS = {
    '视频': '#6366F1', '音频': '#8B5CF6', '镜像/安装包': '#06B6D4',
    '压缩包': '#F59E0B', '虚拟机': '#EF4444', '文档': '#10B981',
    '数据库': '#A78BFA', '数据': '#22D3EE', '图片': '#F472B6',
    '缓存': '#FB923C', '下载': '#34D399', '开发工具': '#818CF8',
    '应用数据': '#2DD4BF', 'Docker': '#60A5FA', '日志': '#94A3B8',
    '其他': '#64748B',
};
function catColor(cat) { return CAT_COLORS[cat] || '#64748B'; }

document.addEventListener('DOMContentLoaded', startClock);
