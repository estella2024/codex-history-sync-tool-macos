# Codex History Sync Tool for macOS

本仓库是 [GODGOD126/codex-history-sync-tool](https://github.com/GODGOD126/codex-history-sync-tool) 的 **macOS 图形界面变体**：`sync_backend.py` 与上游 **main 分支保持一致**（仅作格式整理），在 Windows 上请直接使用原版仓库与 `launch_ui.ps1`。

一个用于在不同 Provider/账号间重新挂载（Re-mounting）Codex 本地历史记录的同步工具。

当你切换 API、provider 或登录方式之后，Codex Desktop 有时会出现「本地历史明明还在，但侧边栏看不到」的情况。这个工具会检查本机的本地历史数据库，并把旧线程重新挂到当前正在使用的 `model_provider` 下面。

## 这个工具能做什么

- 查看当前本机 Codex 历史线程属于哪些 provider
- 一键把旧 provider 下的线程同步到当前 provider
- 在同步前自动备份数据库
- 从备份恢复数据库
- 提供 macOS 图形界面（`launch_ui.py`，基于 tkinter）

## 适用场景

- 你切换了不同 API
- 你切换了不同 provider
- 你切换了登录方式
- 你确认本地历史文件还在，但 Codex Desktop 左侧历史列表变空了

## 技术边界说明

- 非数据恢复工具：若本地 state_5.sqlite 文件已被物理删除或损坏，本工具无法找回任何对话。
- 仅限元数据修改：工具仅修改数据库中的 model_provider 字段，不涉及对话内容的抓取或重建。

## 运行环境（macOS）

- macOS 10.14+
- Python 3.10+（与上游 `sync_backend.py` 语法一致；若使用更早版本需自行调整类型标注）
- 本机存在 Codex Desktop 本地数据目录，通常是 `~/.codex`

## 快速使用

### 图形界面

```bash
chmod +x ./launch_gui.sh
./launch_gui.sh
```

或直接：

```bash
python3 launch_ui.py
```

### 查看当前状态

```bash
python3 sync_backend.py --json status
```

### 执行同步

```bash
python3 sync_backend.py --json sync
```

### 手动创建备份

```bash
python3 sync_backend.py --json backup
```

### 从最新备份恢复

```bash
python3 sync_backend.py --json restore
```

### 指定备份文件恢复

```bash
python3 sync_backend.py --json restore --backup /path/to/state_5.sqlite.xxx.bak
```

### 指定 Codex 目录

```bash
python3 sync_backend.py --codex-home /path/to/.codex --json status
```

## 备份说明

- 每次同步前都会自动创建一份备份
- 每次恢复前也会先创建一份安全备份
- 备份默认保存在 `~/.codex/history_sync_backups`（文件形如 `state_5.sqlite.pre-sync.YYYYMMDD-HHMMSS.bak`）

## 使用建议

- 最稳妥的做法是先关闭 Codex Desktop，再执行同步或恢复
- 如果同步完成后历史列表没有立刻刷新，重开一次 Codex Desktop 即可

## 项目文件

- `sync_backend.py`：后端同步、备份、恢复逻辑（与 [上游仓库](https://github.com/GODGOD126/codex-history-sync-tool) 同源）
- `launch_ui.py`：macOS 图形界面
- `launch_gui.sh`：启动脚本

## 免责声明

这个工具直接操作本机 Codex 的本地状态数据库。虽然已经做了自动备份，但仍建议你在使用前先理解它的作用，并自行确认本地数据目录状态。

## 许可证

MIT License（见 `LICENSE`）。
