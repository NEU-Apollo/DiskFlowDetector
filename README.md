# DiskFlowDetector

> macOS 磁盘空间流失检测工具 —— 实时监控系统中新增的大文件，告诉你磁盘空间在**什么时间**、被**哪些文件**消耗了。

DiskFlowDetector 是一款常驻 macOS 菜单栏的工具，结合 **FSEvents 实时监听** 与 **定时全盘扫描** 双重机制，自动发现 ≥ 阈值（默认 5GB，可自定义）的大文件，并通过现代化的 Web 仪表盘展示磁盘总览、趋势图表和分类统计。

## ✨ 功能特性

- 🍎 **菜单栏常驻**：以图标形式驻留菜单栏，点击即可打开管理界面
- ⚡ **实时监控**：基于 macOS FSEvents，秒级捕捉新增/修改的大文件
- 🔁 **定时全盘扫描**：周期性扫描作为兜底，确保不漏报
- 📊 **数据仪表盘**：磁盘使用环形图、统计卡片、趋势折线图、类型分布饼图
- 📁 **大文件列表**：支持搜索、按类型筛选、排序、分页、忽略/删除
- ⚙️ **灵活配置**：阈值、扫描目录、排除目录均可在配置文件或 Web 界面调整
- 🗂️ **历史记录**：SQLite 本地存储，记录首次发现时间，30 天自动清理
- 🎨 **精美界面**：深色主题 + 玻璃拟态 + 微动画

## 🏗️ 技术栈

| 层 | 技术 |
|----|------|
| 菜单栏 GUI | PySide6 (QSystemTrayIcon) |
| 文件监控 | watchdog (底层 macOS FSEvents) |
| Web 服务 | FastAPI + Uvicorn |
| 数据库 | SQLite3 |
| 前端 | 原生 HTML/CSS/JS + Chart.js |
| 配置 | PyYAML |
| 包管理 | uv |
| 打包 | py2app |

## 📦 安装与运行

### 前置要求

- macOS
- [uv](https://github.com/astral-sh/uv)（包管理工具）

### 开发模式运行

```bash
# 1. 创建虚拟环境
uv venv --python 3.9

# 2. 安装依赖
uv pip install -e .

# 3. 启动（菜单栏 GUI 模式）
./run.sh

# 或：无界面后台模式（不依赖 PySide6，浏览器访问）
.venv/bin/python -m src.app --headless
```

启动后，控制台会输出 Web 界面地址（随机端口，如 `http://127.0.0.1:8xxx`）。
- **GUI 模式**：点击菜单栏图标 → "打开管理界面"
- **headless 模式**：在浏览器中打开输出的地址

> 注意：PySide6 体积较大，首次安装耗时较长。若仅需后台 + Web 功能，可不安装 PySide6，使用 `--headless` 模式。

## ⚙️ 配置

配置文件位于 `config/config.yaml`，Web 设置页可动态调整并写回该文件：

```yaml
threshold_bytes: 5368709120   # 大文件阈值（字节），默认 5GB
scan_paths:                   # 扫描目录
  - "~"
exclude_paths:                # 排除目录（绝对路径或目录名片段）
  - "/System"
  - "/private/var"
  - ".git"
  - "node_modules"
scan_interval_seconds: 3600   # 全盘扫描间隔（秒）
retention_days: 30            # 数据保留天数
host: "127.0.0.1"
port: 0                       # 0 = 随机可用端口
```

## 🖥️ 打包为 .app

```bash
# 一键打包
bash build_scripts/build_app.sh
```

生成的应用位于 `build_scripts/dist/DiskFlowDetector.app`，可双击启动或拖入 `/Applications`。

> 打包后的应用为菜单栏应用（`LSUIElement`），不会在 Dock 中显示图标。

## 🧪 测试

```bash
.venv/bin/python -m pytest tests/ -v
```

## 📂 项目结构

```
DiskFlowDetector/
├── src/
│   ├── app.py              # 应用入口与菜单栏托盘
│   ├── monitor/            # FSEvents 监听 + 全盘扫描 + 调度
│   ├── storage/            # SQLite 封装、DAO、模型
│   ├── config/             # 配置加载与管理
│   ├── api/                # FastAPI 服务与路由
│   ├── web/                # 前端页面（HTML/CSS/JS）
│   └── utils/              # 工具函数
├── config/config.yaml      # 默认配置
├── data/                   # SQLite 数据库存储目录
├── tests/                  # 单元/集成测试
├── build_scripts/          # py2app 打包脚本
├── pyproject.toml          # 项目依赖（uv）
└── run.sh                  # 开发启动脚本
```

## 🔍 工作原理

1. **实时层**：`watchdog` 监听配置目录的文件事件，新增/修改文件若 ≥ 阈值，立即记录（来源标记为"实时"）
2. **扫描层**：调度器按 `scan_interval_seconds` 全盘扫描，发现遗漏的大文件，并标记已删除的文件（来源标记为"扫描"）
3. **存储层**：所有大文件记录写入 SQLite，保留首次发现时间，便于追溯"何时被消耗"
4. **展现层**：FastAPI 同时提供 REST API 与静态前端，浏览器实时查看

## 📄 License

MIT
