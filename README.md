# Git Commit Tracker

Git提交记录统计工具 - 用于统计和分析本地Git仓库提交记录的桌面应用程序。

## 功能特性

- 多项目路径管理和Git仓库扫描
- 基于用户和时间范围的提交过滤
- 详细的提交记录解析和统计分析
- 多格式报告生成（HTML、PDF、Excel）
- 直观的图形用户界面

## 安装

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

```bash
# 启动GUI应用
python -m git_commit_tracker.main

# 或者使用命令行
git-commit-tracker
```

## 开发

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest

# 运行带覆盖率的测试
pytest --cov=src/git_commit_tracker

# 运行属性测试
pytest tests/property/
```

## 项目结构

```
git-commit-tracker/
├── src/
│   └── git_commit_tracker/
│       ├── models/           # 数据模型
│       ├── parsers/          # Git解析器
│       ├── scanner/          # 项目扫描器
│       ├── filters/          # 过滤器
│       ├── statistics/       # 统计引擎
│       ├── reports/          # 报告生成器
│       ├── gui/              # 图形界面
│       └── utils/            # 工具函数
├── tests/
│   ├── unit/                 # 单元测试
│   └── property/             # 属性测试
├── templates/                # 报告模板
└── docs/                     # 文档
```

## 许可证

MIT License
