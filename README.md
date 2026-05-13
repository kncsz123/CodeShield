# CodeShield

CodeShield 是一个面向代码安全与 AI 辅助编程场景的后端项目，目标是构建类似 Cursor 的智能编程辅助能力，并结合代码脆弱性分析、代码知识图谱与向量检索，实现对项目代码的理解、检索、审计与修复建议生成。

当前仓库主要包含后端服务实现，采用 Flask 提供 HTTP API，围绕用户管理、文件管理、AI 编程辅助、项目图谱初始化、单文件/项目级漏洞检测与漏洞修复等能力进行模块化组织。

## 一、项目定位

本项目定位为：

> 基于 GraphRAG 与大语言模型的 AI 辅助编程和代码脆弱性分析系统。

核心能力包括：

- 用户注册、登录与 JWT 鉴权
- 文件与目录的创建、读取、保存、删除、移动、重命名
- 项目代码结构解析与知识图谱构建
- 项目代码语义切块与向量库写入
- AI 编程问答与代码补全
- 单文件漏洞检测
- 项目级漏洞扫描
- 漏洞 CWE 分类与 CVSS 风险评级
- 漏洞修复代码与修复说明生成

## 二、技术栈

### 1. 后端框架

- Flask
- Blueprint 路由模块化
- PyMySQL
- python-dotenv
- JWT 鉴权

### 2. 大语言模型

当前代码中通过 `LLMUtil` 调用智谱 GLM 接口：

- 默认模型：`glm-5.1`
- 调用地址：`https://open.bigmodel.cn/api/paas/v4/chat/completions`
- 主要用于：
  - AI 编程问答
  - 代码补全
  - 漏洞检测
  - 漏洞修复建议生成

### 3. GraphRAG 相关组件

项目中已实现 GraphRAG 基础能力：

- 使用 `tree-sitter` 解析代码结构
- 使用 `ChromaDB` 存储代码语义切块
- 使用 `Neo4j` 存储项目结构图谱
- 使用图谱与向量库为 AI 编程和安全分析提供上下文基础

### 4. 数据存储

- MySQL：用户数据存储
- ChromaDB：代码片段向量存储
- Neo4j：代码结构知识图谱存储

## 三、项目目录结构

```text
CodeShield/
├── backend/
│   ├── app/
│   │   ├── api/                         # API 控制层
│   │   │   ├── ai_programming_controller.py
│   │   │   ├── file_controller.py
│   │   │   ├── user_controller.py
│   │   │   └── vulnerability_controller.py
│   │   ├── services/                    # 业务服务层
│   │   │   ├── ai_programming/          # AI 编程辅助服务
│   │   │   ├── file/                    # 文件管理服务
│   │   │   ├── user/                    # 用户管理服务
│   │   │   └── vulnerability_detection/ # 漏洞检测与修复服务
│   │   ├── utils/                       # 工具模块
│   │   │   ├── auth.py                  # JWT 鉴权
│   │   │   ├── chroma_util.py           # ChromaDB 工具
│   │   │   ├── db_util.py               # MySQL 连接工具
│   │   │   ├── llm_util.py              # 大模型调用工具
│   │   │   ├── neo4j_util.py            # Neo4j 图数据库工具
│   │   │   ├── project_walker.py        # 项目文件遍历工具
│   │   │   ├── security_rating.py       # CWE/CVSS 风险评级工具
│   │   │   └── tree_sitter_util.py      # 代码 AST 解析工具
│   │   └── app.py                       # Flask 应用入口
│   └── tests/
│       └── test_neo4j_connection.py     # Neo4j 连接测试
├── .env                                 # 环境变量配置
├── Dockerfile
├── pytest.ini
├── requirements.txt
└── README.md
```

## 四、核心功能模块

### 1. 用户管理模块

对应文件：

- `backend/app/api/user_controller.py`
- `backend/app/services/user/Register.py`
- `backend/app/services/user/Login.py`
- `backend/app/utils/auth.py`

功能说明：

- 用户注册
- 用户登录
- 密码 SHA-256 哈希存储
- 登录成功后返回 JWT Token
- 需要鉴权的接口通过请求头 `Authorization: Bearer <token>` 访问

接口前缀：

```text
/UserManagement
```

主要接口：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/UserManagement/Register` | 用户注册 |
| POST | `/UserManagement/Login` | 用户登录 |

注册请求示例：

```json
{
  "username": "admin",
  "password": "123456"
}
```

登录成功返回示例：

```json
{
  "code": 200,
  "msg": "登录成功",
  "token": "<jwt-token>"
}
```

### 2. 文件管理模块

对应文件：

- `backend/app/api/file_controller.py`
- `backend/app/services/file/`

功能说明：

- 遍历目录
- 读取文件
- 创建文件
- 创建文件夹
- 删除文件
- 删除文件夹
- 移动文件
- 保存文件
- 重命名文件

接口前缀：

```text
/FileManagement
```

主要接口：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/FileManagement/FileTraversal` | 遍历目录 |
| POST | `/FileManagement/ReadFile` | 读取文件 |
| POST | `/FileManagement/CreateFile` | 创建文件 |
| POST | `/FileManagement/CreateFolder` | 创建文件夹 |
| POST | `/FileManagement/DeleteFile` | 删除文件 |
| POST | `/FileManagement/DeleteFolder` | 删除文件夹 |
| POST | `/FileManagement/MoveFile` | 移动文件 |
| POST | `/FileManagement/SaveFile` | 保存文件 |
| POST | `/FileManagement/RenameFile` | 重命名文件 |

读取文件请求示例：

```json
{
  "path": "D:/project/main.py"
}
```

保存文件请求示例：

```json
{
  "path": "D:/project/main.py",
  "content": "print('hello')"
}
```

### 3. AI 辅助编程模块

对应文件：

- `backend/app/api/ai_programming_controller.py`
- `backend/app/services/ai_programming/InitGraph.py`
- `backend/app/services/ai_programming/TabComplete.py`
- `backend/app/services/ai_programming/AiAsk.py`

接口前缀：

```text
/AIPrograming
```

主要能力：

#### 3.1 初始化项目图谱与向量库

接口：

```text
POST /AIPrograming/init_graph
```

功能流程：

1. 校验项目路径是否存在
2. 清理 Neo4j 中该项目的旧图谱数据
3. 遍历项目代码文件
4. 使用 Tree-sitter 对代码进行语义切块
5. 将代码片段写入 ChromaDB
6. 使用 Tree-sitter 提取类、函数、导入、调用等结构
7. 将代码结构写入 Neo4j

请求示例：

```json
{
  "project_path": "D:/project/demo"
}
```

#### 3.2 TAB 智能代码补全

接口：

```text
POST /AIPrograming/tab_complete
```

请求参数：

```json
{
  "project_path": "D:/project/demo",
  "file_path": "D:/project/demo/main.py",
  "current_code": "完整当前文件代码",
  "cursor_code": "光标前代码上下文"
}
```

#### 3.3 AI 编程问答

接口：

```text
POST /AIPrograming/ai_ask
```

请求参数：

```json
{
  "project_path": "D:/project/demo",
  "file_path": "D:/project/demo/main.py",
  "question": "请解释这段代码的作用",
  "current_code": "当前文件代码"
}
```

## 五、代码脆弱性分析模块

对应文件：

- `backend/app/api/vulnerability_controller.py`
- `backend/app/services/vulnerability_detection/FileDetection.py`
- `backend/app/services/vulnerability_detection/ProjectDetection.py`
- `backend/app/services/vulnerability_detection/FileRepair.py`
- `backend/app/utils/security_rating.py`

接口前缀：

```text
/VulnerabilityDetection
```

### 1. 单文件漏洞检测

接口：

```text
POST /VulnerabilityDetection/FileDetection
```

功能说明：

- 接收单文件代码内容
- 调用大语言模型进行安全审计
- 要求模型返回 JSON 数组
- 自动补充 CWE 分类
- 自动根据 CVSS 分数计算中文/英文风险等级
- 按风险分值倒序返回漏洞列表

当前检测范围包括：

- SQL 注入
- XSS 跨站脚本
- 命令执行
- 路径遍历
- 权限绕过
- 不安全加密
- 硬编码密钥
- 资源未释放

请求示例：

```json
{
  "project_path": "D:/project/demo",
  "file_path": "D:/project/demo/app.py",
  "file_content": "query = 'SELECT * FROM users WHERE id=' + user_id"
}
```

返回数据结构示例：

```json
{
  "code": 200,
  "msg": "文件漏洞检测完成",
  "data": {
    "project_path": "D:/project/demo",
    "file_path": "D:/project/demo/app.py",
    "total_vulns": 1,
    "statistics": {
      "Critical": 0,
      "High": 1,
      "Medium": 0,
      "Low": 0
    },
    "vulnerabilities": [
      {
        "line_number": "1",
        "vuln_name": "SQL注入",
        "cwe_code": "CWE-89",
        "cvss_score": 8.1,
        "risk_level_en": "High",
        "risk_level_zh": "高危",
        "description": "用户输入被直接拼接到 SQL 语句中",
        "exploit_method": "攻击者可构造恶意参数篡改查询逻辑"
      }
    ]
  }
}
```

### 2. 项目级漏洞扫描

接口：

```text
POST /VulnerabilityDetection/ProjectDetection
```

功能说明：

- 递归遍历项目代码文件
- 支持 `.py`、`.js`、`.java`、`.go`、`.c`、`.cpp`、`.php`、`.cs` 等后缀
- 使用线程池并发扫描文件
- 汇总漏洞数量、风险等级分布、CWE 分布
- 输出项目整体安全评级

请求示例：

```json
{
  "project_path": "D:/project/demo"
}
```

返回摘要字段：

```json
{
  "summary": {
    "total_files_scanned": 10,
    "total_vulnerable_files": 2,
    "total_vulnerabilities": 5,
    "overall_rating": "高危",
    "risk_distribution": {
      "Critical": 0,
      "High": 2,
      "Medium": 3,
      "Low": 0
    },
    "cwe_distribution": {
      "CWE-89 (SQL注入)": 2
    }
  }
}
```

### 3. 单条漏洞修复

接口：

```text
POST /VulnerabilityDetection/FileVulnerabilityRepair
```

功能说明：

- 接收原始代码和漏洞详情
- 调用大语言模型生成修复后的完整代码
- 返回修复原理说明
- 输出结构化 JSON，便于前端直接展示或替换代码

请求示例：

```json
{
  "project_path": "D:/project/demo",
  "file_path": "D:/project/demo/app.py",
  "original_code": "query = 'SELECT * FROM users WHERE id=' + user_id",
  "vulnerability_details": {
    "line_number": "1",
    "vuln_name": "SQL注入",
    "cwe_code": "CWE-89",
    "cvss_score": 8.1,
    "risk_level_zh": "高危",
    "description": "用户输入被直接拼接到 SQL 语句中"
  }
}
```

## 六、GraphRAG 实现梳理

当前项目中的 GraphRAG 主要体现在两个层面：

### 1. 向量检索层：ChromaDB

对应文件：

- `backend/app/utils/chroma_util.py`

实现内容：

- 根据项目路径生成唯一集合名
- 将代码切块写入 ChromaDB
- 支持根据查询文本检索相似代码片段
- 每个向量片段保存 `file_path` 和 `project_path` 元数据

核心流程：

```text
项目代码文件
  ↓
Tree-sitter 语义切块
  ↓
代码片段向量化
  ↓
写入 ChromaDB
  ↓
AI 问答/补全/分析时检索相似代码上下文
```

### 2. 代码知识图谱层：Neo4j

对应文件：

- `backend/app/utils/neo4j_util.py`
- `backend/app/utils/tree_sitter_util.py`

当前图谱节点包括：

- `File`：代码文件
- `Class`：类
- `Function`：函数/方法
- `Module`：导入模块

当前图谱关系包括：

- `CONTAINS_CLASS`：文件包含类
- `DEFINES_FUNCTION`：文件定义函数
- `BELONGS_TO_CLASS`：函数属于类
- `INHERITS`：类继承关系
- `CALLS`：函数调用关系
- `IMPORTS_FROM`：文件导入模块

核心流程：

```text
项目代码文件
  ↓
Tree-sitter AST 解析
  ↓
提取类、函数、参数、导入、调用关系
  ↓
写入 Neo4j
  ↓
形成项目代码结构图谱
```

### 3. Tree-sitter 代码解析能力

对应文件：

- `backend/app/utils/tree_sitter_util.py`

当前主要解析 Python 代码结构，提取内容包括：

- 类名
- 父类
- 函数名
- 方法所属类
- 函数参数
- 函数内部调用
- import / from import 语句
- 起止行号

如果 Tree-sitter 初始化失败，语义切块会降级为按行切块。

## 七、风险评级与 CWE 映射

对应文件：

- `backend/app/utils/security_rating.py`

当前内置常见漏洞到 CWE 的映射，例如：

| 漏洞类型 | CWE |
| --- | --- |
| SQL注入 | CWE-89 |
| 跨站脚本XSS | CWE-79 |
| 路径遍历漏洞 | CWE-22 |
| 命令注入 | CWE-78 |
| 代码注入 | CWE-94 |
| 硬编码密钥 | CWE-798 |
| 不安全的加密算法 | CWE-327 |
| 资源未释放 | CWE-459 |

CVSS 3.1 风险等级划分：

| 分值范围 | 等级 | 中文风险 |
| --- | --- | --- |
| 0.0 | None | 无风险 |
| 0.1 - 3.9 | Low | 低危 |
| 4.0 - 6.9 | Medium | 中危 |
| 7.0 - 8.9 | High | 高危 |
| 9.0 - 10.0 | Critical | 严重 |

## 八、环境配置

### 1. Python 环境

建议使用 Python 3.10 或以上版本。

创建虚拟环境：

```bash
python -m venv .venv
```

Windows PowerShell 激活：

```bash
.\.venv\Scripts\Activate.ps1
```

安装依赖：

```bash
pip install -r requirements.txt
```

### 2. 环境变量

项目通过 `.env` 读取数据库配置，建议配置以下变量：

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=code_shield
DB_CHARSET=utf8mb4
GLM_API_KEY=your_glm_api_key
```

注意：API Key、数据库密码等敏感信息不应提交到公开仓库。

### 3. MySQL 数据库

当前用户模块依赖 `users` 表，基础建表示例：

```sql
CREATE DATABASE IF NOT EXISTS code_shield DEFAULT CHARACTER SET utf8mb4;

USE code_shield;

CREATE TABLE IF NOT EXISTS users (
  id INT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL UNIQUE,
  password VARCHAR(128) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4. Neo4j

当前代码默认连接：

```text
bolt://localhost:7687
```

默认用户名：

```text
neo4j
```

请根据本地 Neo4j 实际密码修改 `backend/app/utils/neo4j_util.py` 中的连接配置，或后续改造为从环境变量读取。

### 5. Tree-sitter

当前 `tree_sitter_util.py` 中默认加载：

```text
build/my-languages.so
```

使用前需要确保已经编译对应语言的 Tree-sitter 动态库。当前代码主要按 Python 解析逻辑实现。

## 九、启动项目

进入后端应用目录：

```bash
cd backend/app
```

启动 Flask 服务：

```bash
python app.py
```

默认服务地址：

```text
http://127.0.0.1:5000
```

应用启动时会检查 MySQL 数据库连接。

## 十、测试

当前包含 Neo4j 连接测试：

```bash
pytest backend/tests/test_neo4j_connection.py
```

测试内容包括：

- Neo4j 连通性验证
- 节点创建与查询
- 关系查询

## 十一、接口鉴权说明

除注册和登录接口外，其他主要接口都需要 JWT Token。

请求头格式：

```text
Authorization: Bearer <token>
```

如果 Token 缺失或无效，接口会返回：

```json
{
  "code": 401,
  "msg": "Token is missing"
}
```

或：

```json
{
  "code": 401,
  "msg": "Token is invalid"
}
```

## 十二、当前代码注意事项

根据当前仓库代码，存在以下需要后续完善的点：

1. `requirements.txt` 中包含 FastAPI、Uvicorn 等依赖，但当前实际入口使用的是 Flask。
2. 当前代码使用了 `flask`、`pymysql`、`pyjwt`、`requests`、`py2neo` 等库，建议确认这些依赖已加入 `requirements.txt`。
3. `vulnerability_controller.py` 中调用了 `project_detection_service` 和 `file_vulnerability_repair_service`，需要确保已正确导入对应服务函数。
4. `FileDetection.py` 与 `FileRepair.py` 中构造的用户 Prompt 当前没有实际拼接完整源代码内容，建议补充 `file_content` 和 `original_code` 到 Prompt 中。
5. `auth.py` 与 `app.py` 中存在不同的密钥配置，建议统一改为从 `.env` 中读取。
6. `llm_util.py` 中存在默认 API Key，建议移除硬编码密钥并完全使用环境变量。
7. `neo4j_util.py` 中 Neo4j 账号密码目前是硬编码，建议改为环境变量配置。
8. Tree-sitter 当前默认加载 `build/my-languages.so`，部署前需要补充编译步骤或提供自动初始化脚本。
9. README 中描述的是当前后端代码实现；前端 Web IDE、Monaco Editor、Element Plus 等内容尚未在当前仓库中体现。

## 十三、后续优化方向

### 1. 工程化优化

- 统一 Flask/FastAPI 技术路线
- 补齐 `requirements.txt` 实际依赖
- 使用环境变量管理所有密钥与连接信息
- 增加数据库迁移脚本
- 增加 Docker Compose 管理 MySQL、Neo4j、后端服务

### 2. GraphRAG 能力增强

- 将漏洞知识库、CWE、CVE、修复模式纳入 Neo4j
- 将漏洞样本、修复前后代码对写入 ChromaDB
- 在漏洞检测时融合：
  - 静态分析结果
  - 相似漏洞案例
  - 图谱中的 CWE/CVE/修复知识
  - 当前项目代码上下文

### 3. 漏洞检测增强

- 接入 Semgrep / Bandit 等静态分析工具
- 增加污点分析能力
- 增加误报确认与反馈学习机制
- 支持 HTML/PDF 安全报告导出

### 4. 前端能力建设

- 使用 Vue 3 + TypeScript 构建 Web IDE
- 集成 Monaco Editor
- 实现文件树、编辑器、AI 聊天面板、漏洞标记、代码 Diff 对比
- 支持一键应用修复建议

## 十四、项目总结

CodeShield 当前已经具备 AI 代码安全分析系统的核心后端雏形：

- 通过 Flask 提供模块化 API
- 通过 MySQL 完成用户体系
- 通过 JWT 完成接口鉴权
- 通过 Tree-sitter 解析项目代码结构
- 通过 ChromaDB 建立代码语义向量库
- 通过 Neo4j 建立项目代码知识图谱
- 通过大语言模型完成漏洞检测、风险说明与修复建议生成

整体架构为后续扩展完整的 AI 辅助编程 IDE、GraphRAG 安全分析引擎和自动化安全报告系统奠定了基础。
