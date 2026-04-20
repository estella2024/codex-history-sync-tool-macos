#!/usr/bin/env python3
"""
Codex History Sync Tool - macOS GUI
基于 tkinter 的原生 macOS 图形界面
"""

import json
import subprocess
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk
from typing import Any, Dict, Optional


class CodexSyncUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Codex 历史同步工具")
        self.root.geometry("900x750")
        self.root.minsize(900, 750)

        self.backend_path = Path(__file__).parent / "sync_backend.py"
        self.latest_state: Optional[Dict[str, Any]] = None
        self.backup_map: Dict[str, str] = {}
        self.is_busy = False

        self._setup_styles()
        self._create_ui()
        self._refresh_state()

    def _setup_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("aqua")
        except tk.TclError:
            pass

    def _create_ui(self) -> None:
        main_frame = ttk.Frame(self.root, padding="12")
        main_frame.grid(row=0, column=0, sticky="nsew")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(6, weight=1)

        title_label = ttk.Label(main_frame, text="Codex 历史同步工具", font=("Helvetica", 18, "bold"))
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 10), sticky="w")

        warning_label = ttk.Label(
            main_frame,
            text="⚠️  建议先关闭 Codex Desktop 再做同步或恢复",
            foreground="red",
        )
        warning_label.grid(row=1, column=0, columnspan=4, sticky="w", pady=(0, 10))

        self.provider_label = ttk.Label(main_frame, text="当前 provider: 加载中...", font=("Helvetica", 11))
        self.provider_label.grid(row=2, column=0, columnspan=4, sticky="w", pady=2)

        self.model_label = ttk.Label(main_frame, text="当前模型: 加载中...", font=("Helvetica", 11))
        self.model_label.grid(row=3, column=0, columnspan=4, sticky="w", pady=2)

        self.summary_label = ttk.Label(main_frame, text="线程总数: 加载中...", font=("Helvetica", 11))
        self.summary_label.grid(row=4, column=0, columnspan=4, sticky="w", pady=2)

        self.path_label = ttk.Label(main_frame, text="数据库: 加载中...", font=("Helvetica", 9), foreground="gray")
        self.path_label.grid(row=5, column=0, columnspan=4, sticky="w", pady=2)

        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(12, 12))
        button_frame.columnconfigure((0, 1, 2, 3), weight=1)

        self.refresh_btn = ttk.Button(button_frame, text="🔄 刷新状态", command=self._on_refresh)
        self.refresh_btn.grid(row=0, column=0, padx=4, sticky="ew")

        self.sync_btn = ttk.Button(button_frame, text="✨ 一键同步到当前", command=self._on_sync)
        self.sync_btn.grid(row=0, column=1, padx=4, sticky="ew")

        self.backup_btn = ttk.Button(button_frame, text="💾 手动备份", command=self._on_backup)
        self.backup_btn.grid(row=0, column=2, padx=4, sticky="ew")

        self.open_backups_btn = ttk.Button(button_frame, text="📁 打开备份目录", command=self._on_open_backups)
        self.open_backups_btn.grid(row=0, column=3, padx=4, sticky="ew")

        content_frame = ttk.Frame(main_frame)
        content_frame.grid(row=7, column=0, columnspan=4, sticky="nsew", pady=(0, 12))
        content_frame.columnconfigure((0, 1), weight=1)
        content_frame.rowconfigure(0, weight=1)

        providers_frame = ttk.LabelFrame(content_frame, text="Provider 统计", padding="8")
        providers_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        providers_frame.rowconfigure(0, weight=1)
        providers_frame.columnconfigure(0, weight=1)

        self.providers_tree = ttk.Treeview(
            providers_frame, columns=("count", "current"), height=8, show="tree headings"
        )
        self.providers_tree.column("#0", width=140)
        self.providers_tree.column("count", width=60)
        self.providers_tree.column("current", width=40)
        self.providers_tree.heading("#0", text="Provider")
        self.providers_tree.heading("count", text="线程数")
        self.providers_tree.heading("current", text="当前")

        scrollbar1 = ttk.Scrollbar(providers_frame, orient="vertical", command=self.providers_tree.yview)
        self.providers_tree.configure(yscrollcommand=scrollbar1.set)

        self.providers_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar1.grid(row=0, column=1, sticky="ns")

        backups_frame = ttk.LabelFrame(content_frame, text="备份列表", padding="8")
        backups_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        backups_frame.rowconfigure(0, weight=1)
        backups_frame.columnconfigure(0, weight=1)

        self.backups_listbox = tk.Listbox(backups_frame, height=8, font=("Monaco", 9))
        scrollbar2 = ttk.Scrollbar(backups_frame, orient="vertical", command=self.backups_listbox.yview)
        self.backups_listbox.configure(yscrollcommand=scrollbar2.set)

        self.backups_listbox.grid(row=0, column=0, sticky="nsew")
        scrollbar2.grid(row=0, column=1, sticky="ns")

        backup_button_frame = ttk.Frame(backups_frame)
        backup_button_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        backup_button_frame.columnconfigure((0, 1), weight=1)

        self.restore_btn = ttk.Button(backup_button_frame, text="恢复选中备份", command=self._on_restore_selected)
        self.restore_btn.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        self.restore_latest_btn = ttk.Button(backup_button_frame, text="恢复最新备份", command=self._on_restore_latest)
        self.restore_latest_btn.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        log_frame = ttk.LabelFrame(main_frame, text="日志", padding="8")
        log_frame.grid(row=8, column=0, columnspan=4, sticky="nsew", pady=(0, 0))
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_box = scrolledtext.ScrolledText(log_frame, height=8, font=("Monaco", 9), state="disabled")
        self.log_box.grid(row=0, column=0, sticky="nsew")

    def _append_log(self, message: str) -> None:
        self.log_box.config(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{timestamp}] {message}\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def _invoke_backend(self, *args: str) -> Optional[Dict[str, Any]]:
        result = None
        try:
            result = subprocess.run(
                ["python3", str(self.backend_path), "--json"] + list(args),
                capture_output=True,
                text=True,
                timeout=120,
            )
            if not (result.stdout or "").strip():
                stderr = (result.stderr or "").strip()
                raise RuntimeError(stderr or "后端没有返回任何内容")

            data = json.loads(result.stdout)
            if result.returncode != 0 or not data.get("ok"):
                raise RuntimeError(data.get("error", "后端执行失败"))
            return data
        except json.JSONDecodeError as e:
            out = (result.stdout if result is not None else "") or ""
            raise RuntimeError(f"后端 JSON 解析失败: {str(e)}\n{out}") from e
        except subprocess.TimeoutExpired as e:
            raise RuntimeError("后端执行超时") from e
        except FileNotFoundError as e:
            raise RuntimeError(f"后端脚本不存在: {self.backend_path}") from e

    def _apply_state_to_ui(self) -> None:
        if not self.latest_state:
            return
        st = self.latest_state
        self.provider_label.config(text=f"当前 provider: {st['current_provider']}")
        model = st.get("current_model") or "未读取到"
        self.model_label.config(text=f"当前模型: {model}")

        movable = st["movable_threads"]
        total = st["total_threads"]
        self.summary_label.config(text=f"线程总数: {total}   可同步到当前 provider 的线程: {movable}")

        self.path_label.config(text=f"数据库: {st['db_path']}")

        self.providers_tree.delete(*self.providers_tree.get_children())
        for item in st["provider_counts"]:
            provider = item["provider"]
            count = item["count"]
            is_current = "是" if provider == st["current_provider"] else ""
            self.providers_tree.insert("", "end", text=provider, values=(count, is_current))

        self.backups_listbox.delete(0, tk.END)
        self.backup_map = {}
        for backup in st["backups"]:
            label = f"{backup['modified_at']}    {backup['name']}"
            self.backup_map[label] = backup["path"]
            self.backups_listbox.insert(tk.END, label)

        self._append_log(
            f"状态已刷新。当前 provider={st['current_provider']}，可同步线程={movable}。"
        )

    def _refresh_state(self) -> None:
        try:
            self.latest_state = self._invoke_backend("status")
            self._apply_state_to_ui()
        except Exception as e:
            messagebox.showerror("刷新失败", str(e))
            self._append_log(f"刷新失败: {str(e)}")

    def _on_refresh(self) -> None:
        if self.is_busy:
            return

        def worker() -> None:
            try:
                data = self._invoke_backend("status")
                self.root.after(0, lambda: self._finish_refresh_ok(data))
            except Exception as e:
                self.root.after(0, lambda err=e: self._finish_refresh_err(err))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_refresh_ok(self, data: Dict[str, Any]) -> None:
        self.latest_state = data
        self._apply_state_to_ui()

    def _finish_refresh_err(self, err: BaseException) -> None:
        messagebox.showerror("刷新失败", str(err))
        self._append_log(f"刷新失败: {str(err)}")

    def _on_sync(self) -> None:
        if self.is_busy:
            return

        if not self.latest_state:
            self._refresh_state()

        if not self.latest_state:
            return

        if self.latest_state["movable_threads"] <= 0:
            messagebox.showinfo("无需同步", "当前已经全部归到正在使用的 provider 下面了。")
            self._append_log("同步跳过：没有需要迁移的线程。")
            return

        message = (
            f"将会把其他 provider 的线程统一归到当前 provider:\n"
            f"{self.latest_state['current_provider']}\n\n"
            f"本次预计移动线程数: {self.latest_state['movable_threads']}\n\n"
            f"建议先关闭 Codex Desktop。"
        )

        if not messagebox.askokcancel("确认同步", message):
            self._append_log("用户取消了同步。")
            return

        def sync_thread() -> None:
            self.root.after(0, self._begin_busy)

            try:
                result = self._invoke_backend("sync")
                self.root.after(0, lambda: self._after_sync_success(result))
            except Exception as e:
                self.root.after(0, lambda: self._after_sync_error(e))

        threading.Thread(target=sync_thread, daemon=True).start()

    def _after_sync_success(self, result: Dict[str, Any]) -> None:
        try:
            self._append_log(f"同步完成。已更新 SQLite 行数: {result['updated_rows']}。")
            self._append_log(f"同步前: {self._format_counts(result['before_counts'])}")
            self._append_log(f"同步后: {self._format_counts(result['after_counts'])}")
            self._append_log(f"备份目录: {result['backup_path']}")
            self._refresh_state()
            messagebox.showinfo("同步完成", "同步完成。若左侧历史列表没有立刻刷新，重开一次 Codex 即可。")
        finally:
            self._end_busy()

    def _after_sync_error(self, err: BaseException) -> None:
        try:
            messagebox.showerror("同步失败", str(err))
            self._append_log(f"同步失败: {str(err)}")
        finally:
            self._end_busy()

    def _on_backup(self) -> None:
        if self.is_busy:
            return

        def backup_thread() -> None:
            self.root.after(0, self._begin_busy)
            try:
                result = self._invoke_backend("backup")
                self.root.after(0, lambda: self._after_backup_success(result))
            except Exception as e:
                self.root.after(0, lambda: self._after_backup_error(e))

        threading.Thread(target=backup_thread, daemon=True).start()

    def _after_backup_success(self, result: Dict[str, Any]) -> None:
        try:
            self._append_log(f"手动备份完成: {result['backup_path']}")
            self._refresh_state()
        finally:
            self._end_busy()

    def _after_backup_error(self, err: BaseException) -> None:
        try:
            messagebox.showerror("备份失败", str(err))
            self._append_log(f"备份失败: {str(err)}")
        finally:
            self._end_busy()

    def _on_open_backups(self) -> None:
        if not self.latest_state:
            self._refresh_state()

        if not self.latest_state:
            return

        backup_dir = self.latest_state["backup_dir"]
        Path(backup_dir).mkdir(parents=True, exist_ok=True)

        subprocess.run(["open", backup_dir], check=False)
        self._append_log(f"已打开备份目录: {backup_dir}")

    def _on_restore_selected(self) -> None:
        if not self.backups_listbox.curselection():
            messagebox.showwarning("未选择备份", "先在右侧选一个备份。")
            return

        selected_index = self.backups_listbox.curselection()[0]
        selected_label = self.backups_listbox.get(selected_index)
        backup_path = self.backup_map[selected_label]

        message = (
            f"将会恢复这个备份：\n{backup_path}\n\n"
            f"恢复前会再自动生成一份安全备份。"
        )

        if not messagebox.askokcancel("确认恢复", message):
            self._append_log("用户取消了恢复。")
            return

        self._restore_backup(backup_path)

    def _on_restore_latest(self) -> None:
        if not messagebox.askokcancel(
            "确认恢复最新备份",
            "将会恢复最新备份，并在恢复前再做一次安全备份。",
        ):
            self._append_log("用户取消了恢复最新备份。")
            return

        self._restore_backup(None)

    def _restore_backup(self, backup_path: Optional[str]) -> None:
        def restore_thread() -> None:
            self.root.after(0, self._begin_busy)
            try:
                args = ["restore"]
                if backup_path:
                    args.extend(["--backup", backup_path])
                result = self._invoke_backend(*args)
                self.root.after(0, lambda: self._after_restore_success(result))
            except Exception as e:
                self.root.after(0, lambda: self._after_restore_error(e))

        threading.Thread(target=restore_thread, daemon=True).start()

    def _after_restore_success(self, result: Dict[str, Any]) -> None:
        try:
            self._append_log(f"恢复完成。来源备份: {result['restored_from']}")
            self._append_log(f"恢复前安全备份: {result['safety_backup']}")
            self._refresh_state()
            messagebox.showinfo("恢复完成", "恢复完成。建议重开一次 Codex 再看历史列表。")
        finally:
            self._end_busy()

    def _after_restore_error(self, err: BaseException) -> None:
        try:
            messagebox.showerror("恢复失败", str(err))
            self._append_log(f"恢复失败: {str(err)}")
        finally:
            self._end_busy()

    def _begin_busy(self) -> None:
        self.is_busy = True
        self._disable_buttons()

    def _end_busy(self) -> None:
        self.is_busy = False
        self._enable_buttons()

    def _disable_buttons(self) -> None:
        for btn in [
            self.refresh_btn,
            self.sync_btn,
            self.backup_btn,
            self.open_backups_btn,
            self.restore_btn,
            self.restore_latest_btn,
        ]:
            btn.config(state="disabled")

    def _enable_buttons(self) -> None:
        for btn in [
            self.refresh_btn,
            self.sync_btn,
            self.backup_btn,
            self.open_backups_btn,
            self.restore_btn,
            self.restore_latest_btn,
        ]:
            btn.config(state="normal")

    @staticmethod
    def _format_counts(counts: Any) -> str:
        if not counts:
            return "无"
        return ", ".join(f"{item['provider']}={item['count']}" for item in counts)


def main() -> None:
    root = tk.Tk()
    CodexSyncUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
