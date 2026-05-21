# LocalAI Assistant

> 🤖 一个智能的本地文件管理和AI助手系统，支持离线运行和多格式文件搜索

[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform: Windows/Linux/macOS](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()

## 📋 简介

**LocalAI Assistant** 是一个功能强大的本地文件管理和智能助手工具。它结合了高效的文件索引系统和离线AI引擎，让你能够快速搜索、管理和分析本地文件，同时支持数学计算、文本处理、系统信息查询等多种功能。

### 核心特性

- 🔍 **智能文件搜索** - 支持全文搜索、模糊匹配、多条件过滤
- 🤖 **离线AI助手** - 无需网络连接，本地运行AI功能
- 📁 **文件索引系统** - 快速索引和管理大量本地文件
- 💾 **SQLite数据库** - 高效的数据存储和查询
- 🎨 **主题支持** - 深色/浅色主题自由切换
- 📊 **文件统计** - 详细的文件统计和分析
- 🔗 **多格式支持** - 支持 Word、Excel、PDF、文本等多种格式
- ⚡ **高性能** - 异步加载，不阻塞UI

## 🚀 快速开始

### 系统要求

- Python 3.7 或更高版本
- Windows / Linux / macOS
- 2GB+ 可用磁盘空间

### 安装步骤

1. **克隆或下载项目**
   ```bash
   git clone https://github.com/yourusername/LocalAI-Assistant.git
   cd LocalAI-Assistant
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **运行程序**
   ```bash
   python run.py
   ```

## 📁 项目结构

```
LocalAI-Assistant/
├── run.py                      # 主启动脚本（依赖检查和初始化）
├── local_file_manager.py       # 核心功能模块（UI + 文件管理）
├── offline_engine.py           # 离线智能处理引擎
├── requirements.txt            # Python依赖配置
├── file_index.db              # SQLite数据库（运行时生成）
└── README.md                  # 项目说明文档
```

## 🎯 主要功能

### 1. 文件管理
- 添加和管理本地文件夹
- 自动索引文件内容
- 快速搜索和定位文件
- 文件类型分类

### 2. AI助手
- 数学计算（支持复杂表达式）
- 时间查询和转换
- 单位转换
- 文本处理
- 系统信息查询

### 3. 用户界面
- 直观的Tkinter GUI
- 实时搜索结果
- 聊天式交互
- 可自定义主题

## 📦 依赖包

| 包名 | 版本 | 用途 |
|------|------|------|
| requests | >=2.25.1 | HTTP请求库 |
| psutil | >=5.8.0 | 系统信息获取 |
| python-docx | >=0.8.11 | Word文档处理 |
| openpyxl | >=3.0.9 | Excel文件处理 |
| xlrd | >=2.0.1 | Excel读取 |
| PyPDF2 | >=3.0.0 | PDF处理 |
| pywin32 | >=305 | Windows API（仅Windows） |

## 💡 使用示例

### 启动程序
```bash
python run.py
```

### 主要操作
1. **添加文件夹** - 点击"添加文件夹"按钮选择要索引的目录
2. **搜索文件** - 在搜索框输入关键词，实时显示匹配结果
3. **AI对话** - 在输入框输入问题，获取AI回复
4. **主题切换** - 在设置中选择深色或浅色主题

## 🔧 配置

### API KEY 配置
程序支持天行API机器人功能，可在设置中配置API KEY：
- 访问 https://www.tianapi.com/ 注册获取
- 在程序中的"API KEY配置"中输入你的KEY

### 数据库
- 数据库文件：`file_index.db`
- 自动创建和维护
- 支持WAL模式提高并发性能

## 🎨 界面特性

- **深色主题** - 护眼的深色界面
- **浅色主题** - 清爽的浅色界面
- **响应式设计** - 自适应窗口大小
- **实时反馈** - 即时的搜索和操作反馈

## 📝 开发说明

### 项目架构

```
LocalAI Assistant
├── UI层 (Tkinter)
│   └── LocalFileManager 类
├── 业务逻辑层
│   ├── 文件索引系统
│   ├── 搜索引擎
│   └── 数据库管理
└── AI引擎层
    └── OfflineEngine 类
```

### 扩展功能

可以通过修改 `offline_engine.py` 来扩展AI功能：
- 添加新的问答对
- 实现自定义处理逻辑
- 集成其他AI模型

## 🐛 常见问题

**Q: 程序启动很慢？**
A: 首次启动会进行文件索引，这是正常的。后续启动会快得多。

**Q: 如何清空索引？**
A: 删除 `file_index.db` 文件，重启程序会重新创建。

**Q: 支持哪些文件格式？**
A: 支持 .txt, .doc, .docx, .xls, .xlsx, .pdf 等常见格式。

## 📄 许可证

本项目采用 **MIT License** 开源许可证。详见 [LICENSE](LICENSE) 文件。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

如有问题或建议，欢迎通过以下方式联系：
- 提交 GitHub Issue
- 发送邮件至 your-email@example.com

---

**Made with ❤️ by LocalAI Team**
