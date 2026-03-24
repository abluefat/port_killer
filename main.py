import os
import platform
import subprocess
import re
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from typing import Dict, Optional
import ctypes


class JavaPortKillerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Java端口占用检测工具")
        self.root.geometry("800x600")
        self.root.resizable(True, True)

        # 设置窗口图标（可选，注释掉也能运行）
        try:
            if platform.system().lower() == "windows":
                self.root.iconbitmap(default="")  # 可替换为.ico文件路径
            else:
                pass
        except:
            pass

        # 管理员权限检查（Windows）
        self.check_admin_rights()

        # 初始化变量
        self.occupied_ports = {}  # 存储被占用的端口信息
        self.java_ports = [8080, 9201, 9202, 9203, 9204, 9205, 9206, 9207, 9208, 9209]

        # 创建UI界面
        self.create_widgets()

    def check_admin_rights(self):
        """检查是否有管理员/root权限"""
        is_admin = False
        os_type = self.get_os_type()

        try:
            if os_type == "windows":
                is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                is_admin = os.geteuid() == 0

            if not is_admin:
                messagebox.showwarning("权限警告",
                                       "当前没有管理员/root权限，可能无法终止进程！\n建议以管理员身份运行本程序。")
        except:
            pass

    def get_os_type(self) -> str:
        """获取操作系统类型"""
        os_name = platform.system().lower()
        if os_name == "windows":
            return "windows"
        elif os_name in ["linux", "darwin"]:
            return "unix"
        else:
            raise NotImplementedError(f"不支持的操作系统: {os_name}")

    def check_port_occupation(self, port: int) -> Optional[Dict[str, str]]:
        """检测指定端口的占用情况"""
        os_type = self.get_os_type()
        result = None

        try:
            if os_type == "windows":
                cmd = f"netstat -ano | findstr :{port}"
                output = subprocess.check_output(cmd, shell=True, text=True, encoding='gbk')

                pattern = re.compile(r':{}.*?(\d+)$'.format(port), re.MULTILINE)
                matches = pattern.findall(output)
                if matches:
                    pid = matches[-1]
                    cmd_name = f"tasklist | findstr {pid}"
                    name_output = subprocess.check_output(cmd_name, shell=True, text=True, encoding='gbk')
                    process_name = name_output.split()[0] if name_output else "未知进程"
                    result = {"pid": pid, "process_name": process_name}

            else:
                cmd = f"lsof -i :{port} -t"
                pid = subprocess.check_output(cmd, shell=True, text=True).strip()

                if pid:
                    cmd_name = f"ps -p {pid} -o comm="
                    process_name = subprocess.check_output(cmd_name, shell=True, text=True).strip()
                    result = {"pid": pid, "process_name": process_name}

        except subprocess.CalledProcessError:
            pass
        except Exception as e:
            self.log_message(f"检测端口 {port} 时出错: {e}")

        return result

    def kill_process(self, pid: str, port: int) -> bool:
        """终止指定PID的进程"""
        os_type = self.get_os_type()

        try:
            if os_type == "windows":
                subprocess.run(f"taskkill /F /PID {pid}", shell=True, check=True)
            else:
                subprocess.run(f"kill -9 {pid}", shell=True, check=True)

            self.log_message(f"✅ 成功终止端口 {port} 的进程 (PID: {pid})")
            return True

        except subprocess.CalledProcessError as e:
            self.log_message(f"❌ 终止端口 {port} 的进程失败 (PID: {pid}): {e}")
            messagebox.showerror("错误", f"终止进程失败: {e}")
            return False

    def create_widgets(self):
        """创建界面组件"""
        # 1. 顶部配置区
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)

        # 端口列表标签
        ttk.Label(top_frame, text="检测端口列表:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)

        # 端口输入框
        self.port_entry = ttk.Entry(top_frame, width=50)
        self.port_entry.grid(row=0, column=1, padx=5, pady=5)
        self.port_entry.insert(0, ",".join(map(str, self.java_ports)))

        # 检测按钮
        check_btn = ttk.Button(top_frame, text="开始检测端口", command=self.check_all_ports)
        check_btn.grid(row=0, column=2, padx=10, pady=5)

        # 2. 结果展示区
        middle_frame = ttk.Frame(self.root, padding="10")
        middle_frame.pack(fill=tk.BOTH, expand=True)

        # 结果表格
        columns = ("端口号", "占用状态", "PID", "进程名", "操作")
        self.tree = ttk.Treeview(middle_frame, columns=columns, show="headings", height=10)

        # 设置列标题和宽度
        self.tree.heading("端口号", text="端口号")
        self.tree.heading("占用状态", text="占用状态")
        self.tree.heading("PID", text="PID")
        self.tree.heading("进程名", text="进程名")
        self.tree.heading("操作", text="操作")

        self.tree.column("端口号", width=80)
        self.tree.column("占用状态", width=100)
        self.tree.column("PID", width=80)
        self.tree.column("进程名", width=200)
        self.tree.column("操作", width=100)

        # 滚动条
        tree_scroll = ttk.Scrollbar(middle_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 3. 日志区
        log_frame = ttk.Frame(self.root, padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(log_frame, text="操作日志:").pack(anchor=tk.W)
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)

        # 4. 底部按钮区
        bottom_frame = ttk.Frame(self.root, padding="10")
        bottom_frame.pack(fill=tk.X)

        kill_all_btn = ttk.Button(bottom_frame, text="终止所有占用进程", command=self.kill_all_processes)
        kill_all_btn.pack(side=tk.LEFT, padx=5)

        clear_log_btn = ttk.Button(bottom_frame, text="清空日志", command=self.clear_log)
        clear_log_btn.pack(side=tk.LEFT, padx=5)

        exit_btn = ttk.Button(bottom_frame, text="退出程序", command=self.root.quit)
        exit_btn.pack(side=tk.RIGHT, padx=5)

    def log_message(self, message):
        """添加日志信息"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def clear_log(self):
        """清空日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def check_all_ports(self):
        """检测所有指定端口"""
        # 清空之前的结果
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.occupied_ports.clear()
        self.log_message("开始检测端口占用情况...")

        # 获取用户输入的端口列表
        port_input = self.port_entry.get().strip()
        try:
            ports = [int(p.strip()) for p in port_input.split(",") if p.strip()]
            if not ports:
                raise ValueError("端口列表不能为空")
        except ValueError as e:
            messagebox.showerror("输入错误", f"端口格式错误: {e}\n请输入以逗号分隔的数字，如 8080,8005,9090")
            return

        # 检测每个端口
        for port in ports:
            self.log_message(f"检测端口 {port}...")
            occupation = self.check_port_occupation(port)

            if occupation:
                status = "已占用"
                pid = occupation["pid"]
                process_name = occupation["process_name"]
                self.occupied_ports[port] = occupation

                # 添加终止按钮
                kill_btn = ttk.Button(self.root, text="终止进程",
                                      command=lambda p=port, pid=pid: self.kill_specific_process(p, pid))
                self.tree.insert("", tk.END, values=(port, status, pid, process_name, ""))
                # 将按钮嵌入到表格中
                self.tree.set(self.tree.get_children()[-1], "操作", "")
                self.tree.window_create(self.tree.get_children()[-1], column="操作", window=kill_btn)
            else:
                status = "未占用"
                pid = ""
                process_name = ""
                self.tree.insert("", tk.END, values=(port, status, pid, process_name, ""))

        self.log_message("端口检测完成！")

        if not self.occupied_ports:
            messagebox.showinfo("检测完成", "所有检测的端口均未被占用！")

    def kill_specific_process(self, port: int, pid: str):
        """终止指定端口的进程"""
        if messagebox.askyesno("确认", f"确定要终止端口 {port} 的进程 (PID: {pid}) 吗？"):
            if self.kill_process(pid, port):
                # 更新表格状态
                for item in self.tree.get_children():
                    values = self.tree.item(item, "values")
                    if values[0] == str(port):
                        self.tree.item(item, values=(port, "已终止", pid, values[3], ""))
                # 从占用列表中移除
                if port in self.occupied_ports:
                    del self.occupied_ports[port]

    def kill_all_processes(self):
        """终止所有占用进程"""
        if not self.occupied_ports:
            messagebox.showinfo("提示", "没有被占用的端口需要终止！")
            return

        if messagebox.askyesno("确认", "确定要终止所有被占用端口的进程吗？"):
            for port, info in list(self.occupied_ports.items()):
                if self.kill_process(info["pid"], port):
                    # 更新表格状态
                    for item in self.tree.get_children():
                        values = self.tree.item(item, "values")
                        if values[0] == str(port):
                            self.tree.item(item, values=(port, "已终止", info["pid"], values[3], ""))
                    del self.occupied_ports[port]

            self.log_message("所有占用进程终止操作完成！")
            messagebox.showinfo("完成", "所有可终止的进程已处理完毕！")


def main():
    """主函数"""
    try:
        root = tk.Tk()
        app = JavaPortKillerGUI(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("程序错误", f"程序运行出错: {e}")


if __name__ == "__main__":
    main()