---
name: CodeShield - 基于GraphRAG和LLM的代码脆弱性分析系统
overview: 构建一个完整的系统，利用GraphRAG（图增强检索生成）技术和大语言模型，实现代码辅助编程和脆弱性分析。系统包含：代码知识图谱构建、GraphRAG检索引擎、多维度漏洞分析、LLM智能推理、以及现代化Web界面。
todos:
  - id: "1"
    content: 项目基础设施：修复requirements.txt依赖冲突，配置项目结构，设置config系统
    status: completed
  - id: "2"
    content: 代码解析引擎：实现tree-sitter多语言AST解析，提取代码结构信息(函数/类/导入/调用关系)
    status: completed
  - id: "3"
    content: 知识图谱模块：实现Neo4j图数据库交互，将代码结构映射为知识图谱(节点+边)
    status: completed
  - id: "4"
    content: 向量存储模块：使用ChromaDB实现代码片段的向量化存储和语义检索
    status: pending
  - id: "5"
    content: GraphRAG引擎：结合图检索+向量检索，实现上下文感知的代码检索增强生成
    status: pending
  - id: "6"
    content: 漏洞分析引擎：集成Bandit静态分析+自定义规则引擎，实现多维度代码脆弱性检测
    status: pending
  - id: "7"
    content: LLM推理层：封装OpenAI/Anthropic API，实现代码分析、漏洞解释、修复建议生成
    status: pending
  - id: "8"
    content: FastAPI后端：实现完整的REST API，包括代码上传/分析/查询/报告等端点
    status: pending
  - id: "9"
    content: 前端界面：构建现代化Web UI，集成代码编辑器和分析结果可视化
    status: pending
  - id: "10"
    content: 数据库模型与迁移：SQLAlchemy模型定义，Alembic迁移脚本
    status: pending
  - id: "11"
    content: 测试与文档：编写单元测试，完善README和API文档
    status: pending
isProject: false
---

## 系统架构

### 核心模块

1. **代码解析引擎** - 使用tree-sitter解析多语言代码AST，提取函数、类、依赖关系
2. **知识图谱构建** - 将代码结构映射到Neo4j图数据库，建立节点(函数/类/变量)和边(调用/继承/依赖)
3. **GraphRAG检索引擎** - 基于图的检索增强生成，结合向量检索(ChromaDB)和图遍历(Neo4j)
4. **漏洞分析引擎** - 集成Bandit静态分析+LLM深度推理，检测SQL注入/XSS/命令注入等
5. **LLM推理层** - 支持OpenAI和Anthropic模型，进行代码理解和安全分析
6. **REST API层** - FastAPI后端，提供所有功能的API接口
7. **前端界面** - 现代化Web UI，代码编辑器+分析结果可视化

### 技术栈

- **后端**: FastAPI + SQLAlchemy + Alembic
- **图数据库**: Neo4j
- **向量数据库**: ChromaDB
- **代码解析**: tree-sitter
- **静态分析**: Bandit
- **LLM**: OpenAI API + Anthropic API + LangChain
- **前端**: HTML/CSS/JS (内嵌Monaco Editor)

