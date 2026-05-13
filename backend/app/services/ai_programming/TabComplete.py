import os
from flask import jsonify
from utils.chroma_util import ChromaUtil
from utils.neo4j_util import Neo4jUtil
from utils.llm_util import LLMUtil

# 初始化 LLM 客户端
llm_client = LLMUtil()


def _clean_completion(completion, cursor_code):
    """去掉模型误返回的光标前已有上下文，只保留新增补全部分。"""
    completion = (completion or "").strip("\n")
    cursor_code = (cursor_code or "").strip("\n")

    if not completion or not cursor_code:
        return completion

    if completion.startswith(cursor_code):
        return completion[len(cursor_code):].lstrip("\n")

    cursor_tail = cursor_code[-1000:]
    idx = completion.find(cursor_tail)
    if idx != -1:
        return completion[idx + len(cursor_tail):].lstrip("\n")

    cursor_lines = cursor_code.splitlines()
    completion_lines = completion.splitlines()
    max_overlap = min(len(cursor_lines), len(completion_lines))
    for overlap in range(max_overlap, 0, -1):
        if completion_lines[:overlap] == cursor_lines[-overlap:]:
            return "\n".join(completion_lines[overlap:]).lstrip("\n")

    return completion


def tab_complete_service(user_id, project_path, file_path, current_code, cursor_code):
    """
    TAB 智能补全服务：
    结合 ChromaDB 相似代码检索、Neo4j 图谱结构检索，构造 Prompt 调用 LLM 生成补全。
    """
    try:
        # --- 1. 从 ChromaDB 检索相似代码片段 ---
        # 使用光标前的代码作为查询上下文，查找语义相似的代码
        chroma_results = ChromaUtil.query_similar_code(project_path, cursor_code, n_results=5)

        chroma_code_context = ""
        if chroma_results:
            chroma_code_context = "【相似代码参考】\n"
            for i, res in enumerate(chroma_results):
                chroma_code_context += f"--- {os.path.basename(res['file_path'])} (相似度: {1 - res['distance']:.2f}) ---\n"
                chroma_code_context += res['code_chunk'] + "\n\n"

        # --- 2. 从 Neo4j 检索项目内可用的函数/类/导入等信息 (GraphRAG) ---

        # 获取当前文件定义的函数
        file_functions = Neo4jUtil.get_functions_in_file(file_path)

        # 获取项目内可调用的函数 (简化版，获取所有项目函数)
        project_callable_functions = Neo4jUtil.get_callable_functions_in_project(project_path, file_path)

        # 合并并去重函数信息
        all_functions_info = {}
        for func_record in file_functions + project_callable_functions:
            func_signature = f"{func_record['function_name']}({', '.join(func_record['params'])})"
            all_functions_info[func_signature] = f"定义于: {os.path.basename(func_record['file_path'])}"

        neo4j_functions_context = ""
        if all_functions_info:
            neo4j_functions_context = "【项目内真实可用函数】\n"
            for signature, defined_at in all_functions_info.items():
                neo4j_functions_context += f"- {signature} ({defined_at})\n"

        # --- 3. 构造 Prompt 给 LLM ---
        prompt = f"""
        你是代码补全助手。

        {neo4j_functions_context}

        {chroma_code_context}

        【当前文件完整代码，仅供理解上下文，禁止原样输出】
        ```
        {current_code}
        ```

        【光标前已有代码，禁止重复输出】
        ```
        {cursor_code}
        ```

        现在光标停在【光标前已有代码】的末尾。
        你的任务是只生成光标之后需要新增插入的代码。
        严禁重复输出【光标前已有代码】中的任何内容。
        严禁输出整个文件、整个函数、已有 import、已有类定义、已有方法签名。
        如果只需要补全函数体的一部分，就只输出缺失的几行。
        只返回可直接插入光标位置的增量代码片段，不要解释，不要额外markdown，严格匹配当前文件编程语言、代码缩进、项目已有编码风格，优先复用项目内已定义的函数、类、变量，不凭空引入外部未导入依赖，补全逻辑简洁规范，无冗余代码，符合常规工程开发写法。
        """

        print("--- LLM Prompt ---")
        print(prompt)
        print("------------------")

        # --- 4. 调用 LLM ---
        completion = llm_client.get_completion(prompt)
        completion = _clean_completion(completion, cursor_code)

        # --- 5. 返回补全代码 ---
        return jsonify({
            'code': 200,
            'msg': '补全成功',
            'completion': completion
        }), 200

    except Exception as e:
        print(f"TAB 补全服务出错: {e}")
        return jsonify({'code': 500, 'msg': f'TAB 补全失败: {str(e)}'}), 500
