#!/bin/bash

# --- 配置部分 ---
APP_NAME="JavaVersionManager"  # 生成的可执行文件名
MAIN_FILE="main.py"            # 入口文件
# ----------------

echo "=== 开始构建流程 ==="

# 1. 检查是否安装了 python3-venv
if ! dpkg -s python3-venv >/dev/null 2>&1; then
    echo "警告: 检测到可能未安装 python3-venv (Ubuntu/Debian)"
    echo "如果脚本失败，请运行: sudo apt install python3-venv"
fi

# 2. 创建并激活虚拟环境 (防止污染系统环境，且减小打包体积)
echo "--> 创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 3. 安装依赖
echo "--> 安装依赖 (PyQt6 和 PyInstaller)..."
pip install --upgrade pip
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    pip install PyQt6
fi
pip install pyinstaller

# 4. 执行打包
# 参数说明:
# --noconfirm: 不询问确认直接覆盖
# --onefile: 打包成单个可执行文件 (便于分发)
# --windowed: 运行时不显示控制台窗口 (GUI程序必备)
# --clean: 清理缓存
# --name: 指定输出文件名
echo "--> 开始使用 PyInstaller 打包..."
pyinstaller --noconfirm --onefile --windowed --clean --name "$APP_NAME" "$MAIN_FILE"

# 5. 收尾工作
echo "--> 清理临时文件..."
deactivate
rm -rf build/
rm -rf *.spec
# 可选：如果你想删除虚拟环境，取消下面这行的注释
# rm -rf venv/

echo "=========================================="
echo "✅ 打包完成！"
echo "可执行文件位于: dist/$APP_NAME"
echo "运行命令: ./dist/$APP_NAME"
echo "=========================================="