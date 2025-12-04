import sys
import os
import shutil
import subprocess
import re
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QTableWidget, QTableWidgetItem, 
                             QFileDialog, QMessageBox, QGroupBox, QHeaderView, 
                             QAbstractItemView, QMenu, QProgressBar, QSplitter,QStyle)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QClipboard, QAction, QColor, QBrush, QFont, QIcon

# --- 样式表 (Dark Theme) ---
STYLESHEET = """
QWidget {
    background-color: #2b2b2b;
    color: #e0e0e0;
    font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    font-size: 14px;
}
QGroupBox {
    border: 1px solid #555;
    border-radius: 5px;
    margin-top: 20px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 3px 0 3px;
    color: #88c0d0;
}
QTableWidget {
    background-color: #333;
    border: 1px solid #555;
    gridline-color: #444;
    selection-background-color: #3b4252;
    selection-color: #eceff4;
}
QHeaderView::section {
    background-color: #434c5e;
    color: white;
    padding: 5px;
    border: 1px solid #4c566a;
}
QPushButton {
    background-color: #4c566a;
    border: 1px solid #434c5e;
    border-radius: 4px;
    padding: 6px 12px;
    color: white;
}
QPushButton:hover {
    background-color: #5e81ac;
}
QPushButton:pressed {
    background-color: #3b4252;
}
QPushButton#ApplyBtn {
    background-color: #a3be8c; /* Green */
    color: #2e3440;
    font-weight: bold;
}
QPushButton#ApplyBtn:hover {
    background-color: #8fbcbb;
}
QProgressBar {
    border: 1px solid #555;
    border-radius: 4px;
    text-align: center;
}
QProgressBar::chunk {
    background-color: #88c0d0;
}
"""

class JavaScannerWorker(QThread):
    """后台线程：负责扫描 JDK 并解析版本信息"""
    progress_signal = pyqtSignal(str) # 更新状态栏文字
    result_signal = pyqtSignal(list)  # 返回发现的 JDK 列表

    def run(self):
        found_jdks = []
        seen_paths = set()

        # 扩展扫描路径
        scan_roots = [
            "/usr/lib/jvm",
            "/usr/java",
            "/opt",
            "/usr/local/java",
            os.path.expanduser("~/.jdks"),
            os.path.expanduser("~/.sdkman/candidates/java"),
            os.path.expanduser("~/.asdf/installs/java"),
            os.path.expanduser("~/snap"),
        ]

        self.progress_signal.emit("正在初始化扫描...")
        
        for root in scan_roots:
            if not os.path.exists(root):
                continue
            
            # 使用 os.walk 进行有限深度的扫描 (避免扫描整个硬盘)
            # max_depth 控制扫描深度，防止太慢
            root_depth = root.rstrip(os.sep).count(os.sep)
            
            for dirpath, dirnames, filenames in os.walk(root):
                current_depth = dirpath.rstrip(os.sep).count(os.sep)
                if current_depth - root_depth > 2: 
                    # 清空 dirnames 以停止递归
                    del dirnames[:] 
                    continue

                if "bin" in dirnames:
                    java_bin = os.path.join(dirpath, "bin", "java")
                    if os.path.exists(java_bin) and os.access(java_bin, os.X_OK):
                        
                        # 解析真实路径 (处理软链接)
                        real_path = os.path.realpath(dirpath)
                        if real_path in seen_paths:
                            continue
                        seen_paths.add(real_path)

                        self.progress_signal.emit(f"解析中: {dirpath}")
                        info = self.get_java_info(java_bin)
                        if info:
                            info['path'] = real_path
                            found_jdks.append(info)
        
        self.result_signal.emit(found_jdks)

    def get_java_info(self, bin_path):
        """运行 java -version 获取版本信息"""
        try:
            # 使用 subprocess 获取 stderr 输出 (Java 版本信息通常在 stderr)
            result = subprocess.run([bin_path, "-version"], capture_output=True, text=True, timeout=3)
            output = result.stderr + result.stdout
            
            # 简单的正则解析
            version_match = re.search(r'version "([^"]+)"', output)
            version = version_match.group(1) if version_match else "Unknown"
            
            # 尝试识别厂商
            vendor = "Unknown"
            if "OpenJDK" in output: vendor = "OpenJDK"
            elif "Java(TM)" in output: vendor = "Oracle"
            elif "Zulu" in output: vendor = "Azul Zulu"
            elif "Corretto" in output: vendor = "Amazon Corretto"
            elif "GraalVM" in output: vendor = "GraalVM"
            
            # 提取大版本号用于排序 (例如 1.8 -> 8, 17.0.1 -> 17)
            major_ver = 0
            if version.startswith("1."):
                major_ver = int(version.split('.')[1])
            elif version != "Unknown":
                major_ver = int(version.split('.')[0])

            return {
                "version": version,
                "vendor": vendor,
                "major": major_ver,
                "raw_output": output.split('\n')[0] # 第一行作为描述
            }
        except Exception:
            return None

class JavaManagerQt(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Java Version Manager (Pro)")
        self.resize(950, 650)
        self.current_shell_file = self.detect_shell_config()
        self.current_java_home = os.environ.get('JAVA_HOME', '')
        
        self.init_ui()
        
        # 自动开始扫描
        self.start_scan()

    def detect_shell_config(self):
        shell = os.environ.get('SHELL', '')
        home = os.path.expanduser("~")
        if 'zsh' in shell:
            return os.path.join(home, '.zshrc')
        elif 'bash' in shell:
            return os.path.join(home, '.bashrc')
        elif 'fish' in shell:
             return os.path.join(home, '.config/fish/config.fish')
        else:
            return os.path.join(home, '.profile') # Fallback

    def init_ui(self):
        # 应用 Dark Theme
        self.setStyleSheet(STYLESHEET)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # 1. 顶部状态区域
        top_layout = QHBoxLayout()
        
        # 当前状态 Group
        status_group = QGroupBox("当前环境")
        status_vbox = QVBoxLayout()
        
        self.lbl_config = QLabel(f"配置文件: <span style='color:#88c0d0'>{self.current_shell_file}</span>")
        self.lbl_config.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        
        current_display = self.current_java_home if self.current_java_home else "未设置"
        self.lbl_current = QLabel(f"JAVA_HOME: <span style='color:#a3be8c; font-weight:bold'>{current_display}</span>")
        self.lbl_current.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        
        status_vbox.addWidget(self.lbl_config)
        status_vbox.addWidget(self.lbl_current)
        status_group.setLayout(status_vbox)
        
        top_layout.addWidget(status_group)
        main_layout.addLayout(top_layout)

        # 2. 中间表格区域
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["厂商 (Vendor)", "版本号 (Version)", "路径 (Path)", "详细信息"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        
        # 调整列宽
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        
        main_layout.addWidget(self.table)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0) # Indeterminate mode
        self.progress_bar.hide()
        main_layout.addWidget(self.progress_bar)

        # 3. 底部按钮区域
        btn_layout = QHBoxLayout()
        
        self.btn_scan = QPushButton("重新深度扫描")
        self.btn_scan.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.btn_scan.clicked.connect(self.start_scan)
        
        self.btn_add = QPushButton("手动选择目录")
        self.btn_add.clicked.connect(self.add_manual_path)
        
        self.btn_apply = QPushButton("应用选中版本")
        self.btn_apply.setObjectName("ApplyBtn")
        self.btn_apply.clicked.connect(self.apply_version)
        self.btn_apply.setMinimumHeight(40)
        
        btn_layout.addWidget(self.btn_scan)
        btn_layout.addWidget(self.btn_add)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        
        main_layout.addLayout(btn_layout)
        self.setLayout(main_layout)

    def start_scan(self):
        self.table.setRowCount(0)
        self.btn_scan.setEnabled(False)
        self.progress_bar.show()
        
        self.worker = JavaScannerWorker()
        self.worker.progress_signal.connect(lambda s: self.progress_bar.setFormat(s))
        self.worker.result_signal.connect(self.on_scan_finished)
        self.worker.start()

    def on_scan_finished(self, jdks):
        self.btn_scan.setEnabled(True)
        self.progress_bar.hide()
        
        # 按版本号倒序排列 (最新的在最上面)
        jdks.sort(key=lambda x: x['major'], reverse=True)
        
        for jdk in jdks:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # Vendor
            item_vendor = QTableWidgetItem(jdk['vendor'])
            # 高亮 OpenJDK 和 Oracle
            if jdk['vendor'] == "Oracle":
                item_vendor.setForeground(QBrush(QColor("#bf616a"))) # Red
            elif jdk['vendor'] == "OpenJDK":
                item_vendor.setForeground(QBrush(QColor("#ebcb8b"))) # Yellow
                
            self.table.setItem(row, 0, item_vendor)
            
            # Version
            item_ver = QTableWidgetItem(jdk['version'])
            item_ver.setFont(QFont("Monospace"))
            self.table.setItem(row, 1, item_ver)
            
            # Path
            item_path = QTableWidgetItem(jdk['path'])
            item_path.setToolTip(jdk['path'])
            self.table.setItem(row, 2, item_path)

            # Raw Info
            item_raw = QTableWidgetItem(jdk['raw_output'])
            item_raw.setForeground(QBrush(QColor("#888")))
            self.table.setItem(row, 3, item_raw)

        if self.table.rowCount() == 0:
             QMessageBox.information(self, "结果", "未找到 JDK，请尝试手动添加。")

    def show_context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item: return
        
        row = item.row()
        path = self.table.item(row, 2).text()
        
        menu = QMenu()
        action_copy = QAction("复制路径", self)
        action_copy.triggered.connect(lambda: QApplication.clipboard().setText(path))
        
        action_open = QAction("在文件管理器中打开", self)
        action_open.triggered.connect(lambda: self.open_file_manager(path))
        
        menu.addAction(action_copy)
        menu.addAction(action_open)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def open_file_manager(self, path):
        try:
            subprocess.Popen(['xdg-open', path])
        except Exception as e:
            print(e)

    def add_manual_path(self):
        path = QFileDialog.getExistingDirectory(self, "选择 JDK 根目录 (包含 bin/java)")
        if path:
            bin_java = os.path.join(path, "bin", "java")
            if os.path.exists(bin_java):
                # 可以在这里复用 Worker 的逻辑，这里简化处理
                row = self.table.rowCount()
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem("Manual"))
                self.table.setItem(row, 1, QTableWidgetItem("Unknown"))
                self.table.setItem(row, 2, QTableWidgetItem(path))
                self.table.setItem(row, 3, QTableWidgetItem("手动添加"))
                self.table.selectRow(row)
            else:
                QMessageBox.warning(self, "无效路径", "该路径下未找到 bin/java")

    def apply_version(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择一个版本")
            return

        row = selected_rows[0].row()
        java_path = self.table.item(row, 2).text()
        
        # 1. 备份
        self.backup_config()
        
        # 2. 写入
        if self.write_shell_config(java_path):
            self.show_success_dialog(java_path)
        else:
            QMessageBox.critical(self, "错误", f"无法写入 {self.current_shell_file}，请检查权限。")

    def backup_config(self):
        if os.path.exists(self.current_shell_file):
            backup_path = f"{self.current_shell_file}.bak_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            try:
                shutil.copy(self.current_shell_file, backup_path)
                print(f"Backed up to {backup_path}")
            except Exception as e:
                print(f"Backup failed: {e}")

    def write_shell_config(self, java_path):
        """写入配置，支持 Bash 和 Zsh。Fish 需要不同的语法，这里重点优化 Bash/Zsh"""
        
        # Fish shell 处理 (简单实现)
        if self.current_shell_file.endswith("fish"):
             # Fish 语法不同，这里仅作占位，实际需用 set -Ux JAVA_HOME ...
             QMessageBox.information(self, "Fish Shell", "暂不支持自动修改 Fish 配置，请手动设置:\n" + 
                                     f"set -Ux JAVA_HOME {java_path}\n" + 
                                     "set -Ux PATH $JAVA_HOME/bin $PATH")
             return True

        start_marker = "# === JAVA MANAGER START ==="
        end_marker = "# === JAVA MANAGER END ==="
        
        new_block = [
            f"{start_marker}\n",
            f"export JAVA_HOME=\"{java_path}\"\n",
            "export PATH=\"$JAVA_HOME/bin:$PATH\"\n",
            f"{end_marker}\n"
        ]

        try:
            lines = []
            if os.path.exists(self.current_shell_file):
                with open(self.current_shell_file, 'r') as f:
                    lines = f.readlines()

            final_lines = []
            skip = False
            for line in lines:
                if start_marker in line: skip = True
                if not skip: final_lines.append(line)
                if end_marker in line: skip = False

            if final_lines and not final_lines[-1].endswith('\n'):
                final_lines.append('\n')

            final_lines.extend(new_block)

            with open(self.current_shell_file, 'w') as f:
                f.writelines(final_lines)
            return True
        except Exception as e:
            print(f"Write Error: {e}")
            return False

    def show_success_dialog(self, java_path):
        cmd = f"source {self.current_shell_file}"
        QApplication.clipboard().setText(cmd)
        
        msg = QMessageBox(self)
        msg.setWindowTitle("配置已更新")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(f"<h3>JAVA_HOME 已设置为:</h3><p style='color:#a3be8c'>{java_path}</p>")
        msg.setInformativeText("配置将在<b>新打开的终端</b>中生效。<br>当前终端请粘贴运行以下命令:")
        msg.setDetailedText(cmd)
        
        # 自定义按钮
        btn_copy = msg.addButton("复制命令并关闭", QMessageBox.ButtonRole.AcceptRole)
        msg.setDefaultButton(btn_copy)
        
        msg.exec()
        self.lbl_current.setText(f"JAVA_HOME: <span style='color:#a3be8c'>{java_path}</span> (Pending)")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = JavaManagerQt()
    window.show()
    sys.exit(app.exec())