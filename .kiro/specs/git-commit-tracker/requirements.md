# Requirements Document

## Introduction

Git提交记录统计工具是一个用于统计和分析本地Git仓库提交记录的桌面应用程序。该工具主要用于为劳动仲裁提供详细的工作证明，通过分析Git提交历史生成专业的工作记录报告。

## Glossary

- **Git_Repository**: 包含.git文件夹的项目目录，存储版本控制历史
- **Commit_Record**: Git仓库中的单次提交记录，包含作者、时间、消息等信息
- **Statistics_Engine**: 负责解析和统计Git提交数据的核心组件
- **GUI_Interface**: 图形用户界面，提供用户交互功能
- **Report_Generator**: 负责生成统计报告的组件
- **Project_Scanner**: 扫描和识别指定目录下Git仓库的组件

## Requirements

### Requirement 1: 项目路径管理

**User Story:** 作为用户，我希望能够指定和管理多个项目文件夹路径，以便统计不同项目的Git提交记录。

#### Acceptance Criteria

1. WHEN 用户添加项目路径时，THE System SHALL 验证路径是否存在且包含.git文件夹
2. WHEN 用户添加重复路径时，THE System SHALL 防止重复添加并提示用户
3. THE GUI_Interface SHALL 显示已添加的项目路径列表
4. WHEN 用户删除项目路径时，THE System SHALL 从列表中移除该路径
5. THE System SHALL 支持添加至少10个不同的项目路径

### Requirement 2: Git用户过滤

**User Story:** 作为用户，我希望能够指定特定的Git提交用户，以便只统计指定用户的提交记录。

#### Acceptance Criteria

1. THE GUI_Interface SHALL 提供用户名输入功能
2. WHEN 用户指定Git用户名时，THE Statistics_Engine SHALL 只统计该用户的提交记录
3. THE System SHALL 支持多个用户名的同时过滤
4. WHEN 未指定用户名时，THE System SHALL 统计所有用户的提交记录
5. THE System SHALL 验证用户名格式的有效性

### Requirement 3: 时间范围过滤

**User Story:** 作为用户，我希望能够指定提交时间范围，以便统计特定时间段内的工作记录。

#### Acceptance Criteria

1. THE GUI_Interface SHALL 提供开始日期和结束日期的选择功能
2. WHEN 用户设置时间范围时，THE Statistics_Engine SHALL 只统计该时间段内的提交记录
3. WHEN 开始日期晚于结束日期时，THE System SHALL 显示错误提示并阻止统计
4. THE System SHALL 支持日期格式验证
5. WHEN 未设置时间范围时，THE System SHALL 统计所有时间的提交记录

### Requirement 4: Git提交记录解析

**User Story:** 作为开发者，我希望系统能够准确解析Git提交记录，以便提供可靠的统计数据。

#### Acceptance Criteria

1. THE Statistics_Engine SHALL 解析每个提交的作者信息、提交时间、提交消息和文件变更
2. WHEN 解析Git仓库时，THE System SHALL 处理所有分支的提交记录
3. THE System SHALL 正确处理合并提交和普通提交
4. WHEN 遇到损坏的Git仓库时，THE System SHALL 记录错误并继续处理其他仓库
5. THE Statistics_Engine SHALL 提取提交的统计信息（添加行数、删除行数、修改文件数）

### Requirement 5: 统计报告生成

**User Story:** 作为用户，我希望能够生成详细的统计报告，以便为劳动仲裁提供工作证明。

#### Acceptance Criteria

1. THE Report_Generator SHALL 生成包含提交总数、时间分布、项目分布的统计报告
2. THE System SHALL 将报告输出到用户指定的目录
3. THE Report_Generator SHALL 支持多种输出格式（HTML、PDF、Excel）
4. WHEN 生成报告时，THE System SHALL 包含详细的提交列表和汇总统计
5. THE Report_Generator SHALL 在报告中包含生成时间和统计参数信息

### Requirement 6: 图形用户界面

**User Story:** 作为用户，我希望通过直观的图形界面操作工具，以便轻松完成统计任务。

#### Acceptance Criteria

1. THE GUI_Interface SHALL 提供清晰的项目路径管理界面
2. THE GUI_Interface SHALL 提供用户友好的日期选择控件
3. THE GUI_Interface SHALL 显示统计进度和状态信息
4. WHEN 统计完成时，THE GUI_Interface SHALL 显示结果摘要
5. THE GUI_Interface SHALL 提供帮助文档和使用说明

### Requirement 7: 错误处理和日志

**User Story:** 作为用户，我希望系统能够妥善处理错误情况，以便了解处理过程中的问题。

#### Acceptance Criteria

1. WHEN 遇到无效路径时，THE System SHALL 显示清晰的错误消息
2. THE System SHALL 记录详细的操作日志到日志文件
3. WHEN Git命令执行失败时，THE System SHALL 捕获错误并继续处理
4. THE System SHALL 在界面上显示处理进度和错误状态
5. THE System SHALL 提供日志查看功能供用户诊断问题

### Requirement 8: 性能和可用性

**User Story:** 作为用户，我希望工具能够高效处理大量提交记录，以便快速获得统计结果。

#### Acceptance Criteria

1. THE System SHALL 在处理大型仓库时保持响应性
2. THE GUI_Interface SHALL 提供取消长时间运行操作的功能
3. THE System SHALL 支持并行处理多个Git仓库
4. WHEN 处理超过1000个提交时，THE System SHALL 显示进度指示器
5. THE System SHALL 在30秒内完成中等规模项目（少于500个提交）的统计
