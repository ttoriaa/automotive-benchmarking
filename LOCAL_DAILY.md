# 懂车帝充电日报

Mac 的独立 Chrome 配置保存在用户的 Library/Application Support/DongchediDaily/profile。首次采集需要在这个窗口登录懂车帝。登录过期后重新执行交互采集。采集器只上传当天的车型列、参数和采集时间。GitHub Pages 发布筛选后的日报，仓库读者可看到原始车型快照。

在仓库目录使用 Python 3.11、Google Chrome 和 GitHub CLI。安装定时任务前请先合并工作流并确认有 main 分支写入权限。建议使用固定目录，避免移动仓库或虚拟环境。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install requests python-dotenv playwright
gh auth login --hostname github.com --web
.venv/bin/python scripts/local_snapshot.py collect
.venv/bin/python scripts/local_snapshot.py retry --upload
.venv/bin/python scripts/install_mac_daily.py
```

每天 Mac 本地时间 09:00 采集，需保持用户会话和网络可用。工作流按上海日期校验。上传失败时可在当天重复执行 retry --upload，已存在的同名快照不会被覆盖。每次上传在 main 新建 snapshots/YYYY-MM-DD.json，触发 Pages 构建。手动重跑只使用当天快照。每天上海时间 11:00 计划检查到数，遇到缺失或校验失败会在 Actions 标红。通知到达方式取决于 GitHub 个人通知设置。

采集范围由 2026-06-15 基准文件的车系 ID 确定。全部车系须返回参数，筛选价格超过 20 万元的纯电车型，保留至少 50 款且至少有一项可用快充时间。展示页面列出的年款，可能含历史款。每批独立构建，跨日增减不能据此判断。预览单车系可运行 `python scripts/browser_daily.py 20041 --output preview`。

日志在用户 Library/Application Support/DongchediDaily 下的 daily.log 和 errors.log。停用时执行 `launchctl bootout gui/$(id -u)/com.ttoriaa.dongchedi-daily` 并移走用户 Library/LaunchAgents 下同名 plist 文件。停止本机计划后，云端缺数检查仍会运行。
