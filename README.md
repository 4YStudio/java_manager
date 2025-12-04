# Java Version Manager (Pro)

一个基于 PyQt6 的跨平台 Java 版本管理器，提供直观的图形界面来管理和切换不同版本的 JDK。

## ✨ 特性

- 🎯 **自动扫描** - 自动扫描系统上的所有 JDK 安装
- 🖥️ **图形界面** - 现代化的深色主题界面
- 🔄 **一键切换** - 快速切换不同版本的 JDK
- 📋 **详细信息** - 显示厂商、版本号、路径等详细信息
- 🔧 **多Shell支持** - 支持 Bash、Zsh、Fish 等多种 Shell
- 💾 **配置备份** - 自动备份原有配置文件
- 📁 **手动添加** - 支持手动添加 JDK 路径

## 📋 系统要求

- **操作系统**: Linux (Ubuntu/Debian/CentOS 等)
- **Python**: Python 3.8+
- **依赖**: PyQt6

## 🚀 快速开始

### 方法一：直接运行源代码

1. 克隆或下载项目
2. 安装依赖：
   ```bash
   pip install PyQt6
   ```
3. 运行程序：
   ```bash
   python main.py
   ```

### 方法二：使用构建脚本（推荐）

项目提供了自动构建脚本，可以打包成独立的可执行文件：

```bash
# 给予执行权限
chmod +x build.sh

# 运行构建脚本
./build.sh

# 运行生成的可执行文件
./dist/JavaVersionManager
```

## 📁 项目结构

```
java_manager/
├── main.py              # 主程序文件
├── build.sh             # 构建脚本
└── README.md            # 项目说明文档
```

## 🎮 使用方法

### 1. 启动程序
运行程序后，界面会自动扫描系统上的 JDK 安装。

### 2. 查看 JDK 列表
程序会显示所有发现的 JDK，包括：
- **厂商** (Vendor): OpenJDK、Oracle、Azul Zulu 等
- **版本号** (Version): Java 版本号
- **路径** (Path): JDK 安装路径
- **详细信息**: 版本详细信息

### 3. 切换 JDK 版本
1. 在表格中选择要使用的 JDK 版本
2. 点击"应用选中版本"按钮
3. 程序会自动更新你的 Shell 配置文件
4. 按照提示重新加载配置或打开新终端

### 4. 手动添加 JDK
如果自动扫描没有找到你的 JDK，可以：
1. 点击"手动选择目录"按钮
2. 选择包含 `bin/java` 文件的 JDK 根目录

## 🔧 技术细节

### 扫描路径
程序会自动扫描以下常见 JDK 安装路径：
- `/usr/lib/jvm`
- `/usr/java`
- `/opt`
- `/usr/local/java`
- `~/.jdks`
- `~/.sdkman/candidates/java`
- `~/.asdf/installs/java`
- `~/snap`

### 支持的 Shell
- **Bash**: `~/.bashrc`
- **Zsh**: `~/.zshrc`
- **Fish**: `~/.config/fish/config.fish`
- **其他**: `~/.profile`

### 配置更新机制
程序使用标记块的方式更新 Shell 配置：
```bash
# === JAVA MANAGER START ===
export JAVA_HOME="/path/to/jdk"
export PATH="$JAVA_HOME/bin:$PATH"
# === JAVA MANAGER END ===
```

## 🐛 故障排除

### 常见问题

**Q: 程序没有找到我的 JDK**
A: 尝试使用"手动选择目录"功能，或检查 JDK 是否安装在标准路径。

**Q: 配置更新后不生效**
A: 需要重新加载 Shell 配置或打开新的终端窗口。

**Q: 权限错误**
A: 确保对 Shell 配置文件有写入权限。

### 手动操作
如果自动配置失败，可以手动设置：

1. 查看当前 JAVA_HOME:
   ```bash
   echo $JAVA_HOME
   ```

2. 临时设置（仅当前终端有效）:
   ```bash
   export JAVA_HOME="/path/to/your/jdk"
   export PATH="$JAVA_HOME/bin:$PATH"
   ```

3. 永久设置（添加到 Shell 配置文件）:
   ```bash
   echo 'export JAVA_HOME="/path/to/your/jdk"' >> ~/.bashrc
   echo 'export PATH="$JAVA_HOME/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc
   ```

## 🤝 贡献

欢迎提交 Issue 和 Pull Request 来改进这个项目！

## 📄 许可证

本项目采用 MIT 许可证。

## 🙏 致谢

感谢以下开源项目：
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) - 强大的 Python GUI 框架
- [PyInstaller](https://www.pyinstaller.org/) - Python 应用打包工具

---

**注意**: 使用前请确保备份重要的配置文件。