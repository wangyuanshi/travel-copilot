# 在本机用 VS Code 运行和调试

云端 `/workspace` **不是**你电脑上的目录。要在本地调试，需要先把仓库克隆到本机，再用 VS Code 打开**仓库根目录**（能同时看到 `gateway/` 和 `web/` 的那一层）。

---

## 0. 先把代码拿到电脑上

1. 回到这次 Cloud Agent 页面，点 **Create repo**，创建一个真正的 Git 仓库。
2. 复制仓库地址（HTTPS 或 SSH）。
3. 在本机选一个**不要含中文和空格**的路径，例如：
   - Windows：`D:\dev\travel-ai`
   - macOS：`~/dev/travel-ai`

```bash
git clone <你的仓库地址> travel-ai
cd travel-ai
```

用 VS Code：**文件 → 打开文件夹**，选中刚 clone 出来的 `travel-ai`（不要只打开 `web` 或只打开 `gateway`）。

---

## 1. 安装本机软件

| 软件 | 版本 | 说明 |
| --- | --- | --- |
| [Python](https://www.python.org/downloads/) | **3.11 或 3.12** | Windows 安装时务必勾选 **Add python.exe to PATH** |
| [Node.js LTS](https://nodejs.org/) | **20 或 22** | 会带上 npm |
| [Git](https://git-scm.com/download) | 任意较新版 | clone 用 |
| [VS Code](https://code.visualstudio.com/) | 最新稳定版 |  |

打开终端检查：

```bash
python --version
# Windows 若失败再试：py -3 --version
node --version
npm --version
git --version
```

---

## 2. 安装 VS Code 扩展

打开本仓库后，右下角若提示 **“安装推荐扩展”**，点安装。否则到扩展市场安装：

- Python（`ms-python.python`）
- Python Debugger（`ms-python.debugpy`）
- Pylance（`ms-python.vscode-pylance`）

---

## 3. 创建虚拟环境并装依赖

在 VS Code 里打开终端（`` Ctrl+` ``，macOS 为 `` Control+` ``）。确认当前目录是仓库根目录。

**Windows（PowerShell）：**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -r gateway\requirements.txt
cd web
npm install
cd ..
```

若提示无法加载脚本，先执行一次：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**macOS / Linux：**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r gateway/requirements.txt
cd web && npm install && cd ..
```

然后在 VS Code 命令面板（`Ctrl+Shift+P` / `Cmd+Shift+P`）运行：

**Python: Select Interpreter** → 选 `.venv` 里的解释器  
（Windows 类似 `.\.venv\Scripts\python.exe`，Mac 类似 `./.venv/bin/python`）。

---

## 4. 用 VS Code 一键调试

仓库已包含 `.vscode/launch.json`。

1. 左侧点 **运行和调试**（或 `Ctrl+Shift+D` / `Cmd+Shift+D`）。
2. 顶部下拉框选 **「全栈调试（网关 + 工作台）」**。
3. 按绿色三角或 **F5**。

会拉起两个进程：

| 服务 | 地址 | 代码 |
| --- | --- | --- |
| AI 网关 FastAPI | http://127.0.0.1:18766/docs | `gateway/` |
| 计调工作台 Next.js | http://127.0.0.1:43123 | `web/` |

浏览器打开 **http://127.0.0.1:43123** 。若工作台提示连不上网关，说明网关还没起来，等终端里出现 `Uvicorn running on http://127.0.0.1:18766` 后刷新。

也可以分开启动：

- **调试：AI 网关 (FastAPI)** — 只跑后端，可在 Python 里断点
- **调试：工作台 (Next.js)** — 只跑前端
- **调试：网关单测** — 调试 `gateway/tests`

---

## 5. 怎么打断点

### 调试 Python（行程匹配、算价、审核）

推荐在这些文件打断点：

- `gateway/app/pipeline.py` — 六个 AI 步骤入口
- `gateway/app/algorithm/pricing.py` — 自有价 / 检索价 / 空价
- `gateway/app/algorithm/quoting.py` — 毛利计算
- `gateway/app/api.py` — HTTP 接口

红色圆点打在行号左侧，用工作台点「运行 AI-4」等按钮触发请求，断点命中后可看变量。

**注意：** 调试配置没有开 `--reload`。改完 Python 代码要 **停止调试再 F5**，否则还在跑旧进程。

### 调试前端

在 `web/src/components/workbench.tsx` 里打断点。`node-terminal` 启动的 Next.js 会把服务端/编译期日志打在终端；浏览器里点按钮即可走到对应 `run()` / `api.post`。

若要调试浏览器 DOM，再单独启动配置 **「调试：浏览器打开工作台」**（需已安装 Edge；没有 Edge 可把 `launch.json` 里 `"type": "msedge"` 改成 `"chrome"`）。

---

## 6. 不用调试器、只命令行跑

两个终端，都先 `cd` 到仓库根目录。

终端 1：

```bash
# 先激活 .venv
python -m uvicorn app.main:app --app-dir gateway --reload --host 127.0.0.1 --port 18766
```

终端 2：

```bash
cd web
npm run dev
```

跑测试：

```bash
cd gateway
python -m pytest -q
```

---

## 7. 常见问题

**只打开了 `web` 文件夹**  
调试配置找不到 `gateway`。必须打开仓库根目录。

**`python` 不是内部或外部命令**  
Python 没进 PATH。重装并勾选 Add to PATH，或用 `py -3`。

**端口被占用**  
改占用 18766 / 43123 的进程，或在任务管理器结束旧的 `python` / `node`。前端反代写死了网关 `http://127.0.0.1:18766`，只改前端端口可以，只改网关端口还要改 `web/next.config.ts`。

**工作台空白或 toast「无法连接 AI 网关」**  
网关没启动，或防火墙拦了本机回环（少见）。先打开 http://127.0.0.1:18766/health ，应返回 `{"ok": true, ...}`。

**断点是灰色、永不命中**  
解释器没选 `.venv`，或打在不会执行的分支。先在 `gateway/app/main.py` 的 `health` 函数打一个点，浏览器访问 `/health` 验证调试链路。

**Windows 上 npm 很慢**  
换官方源或执行 `npm install --registry https://registry.npmmirror.com`。

---

## 8. 建议的第一次验证

1. F5 全栈调试。  
2. 打开 http://127.0.0.1:43123 。  
3. 点样例 **上海家庭 · 云南8日**。  
4. 依次运行 AI-1 ～ AI-6。  
5. 在 `pipeline.py` 的 `calculate_cost` 打断点，再点「运行 AI-4」，确认能停住。
