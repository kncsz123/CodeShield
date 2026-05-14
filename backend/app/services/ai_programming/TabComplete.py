import json
import os
from flask import jsonify, Response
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


def _sse_event(event, data):
    payload = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


def _build_prompt_from_context(neo4j_functions_context, chroma_code_context, current_code, cursor_code):
    return f"""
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


def _get_chroma_context(project_path, cursor_code):
    chroma_results = ChromaUtil.query_similar_code(project_path, cursor_code, n_results=5)

    chroma_code_context = ""
    if chroma_results:
        chroma_code_context = "【相似代码参考】\n"
        for i, res in enumerate(chroma_results):
            chroma_code_context += f"--- {os.path.basename(res['file_path'])} (相似度: {1 - res['distance']:.2f}) ---\n"
            chroma_code_context += res['code_chunk'] + "\n\n"
    return chroma_code_context


def _get_neo4j_context(project_path, file_path):
    file_functions = Neo4jUtil.get_functions_in_file(file_path)
    project_callable_functions = Neo4jUtil.get_callable_functions_in_project(project_path, file_path)

    all_functions_info = {}
    for func_record in file_functions + project_callable_functions:
        func_signature = f"{func_record['function_name']}({', '.join(func_record['params'])})"
        all_functions_info[func_signature] = f"定义于: {os.path.basename(func_record['file_path'])}"

    neo4j_functions_context = ""
    if all_functions_info:
        neo4j_functions_context = "【项目内真实可用函数】\n"
        for signature, defined_at in all_functions_info.items():
            neo4j_functions_context += f"- {signature} ({defined_at})\n"
    return neo4j_functions_context


def _generate_tab_completion(project_path, file_path, current_code, cursor_code):
    chroma_code_context = _get_chroma_context(project_path, cursor_code)
    neo4j_functions_context = _get_neo4j_context(project_path, file_path)
    prompt = _build_prompt_from_context(neo4j_functions_context, chroma_code_context, current_code, cursor_code)

    print("--- LLM Prompt ---")
    print(prompt)
    print("------------------")

    completion = llm_client.get_completion(prompt)
    return _clean_completion(completion, cursor_code)


def _stream_tab_complete(project_path, file_path, current_code, cursor_code):
    try:
        yield _sse_event('progress', {
            'code': 200,
            'percent': 10,
            'stage': 'validate_params',
            'message': '参数校验完成'
        })

        yield _sse_event('progress', {
            'code': 200,
            'percent': 25,
            'stage': 'chroma_search',
            'message': '正在检索相似代码'
        })
        chroma_code_context = _get_chroma_context(project_path, cursor_code)

        yield _sse_event('progress', {
            'code': 200,
            'percent': 45,
            'stage': 'graph_search',
            'message': '正在检索项目函数/类信息'
        })
        neo4j_functions_context = _get_neo4j_context(project_path, file_path)

        yield _sse_event('progress', {
            'code': 200,
            'percent': 60,
            'stage': 'build_prompt',
            'message': '正在构造 Prompt'
        })
        prompt = _build_prompt_from_context(neo4j_functions_context, chroma_code_context, current_code, cursor_code)

        print("--- LLM Prompt ---")
        print(prompt)
        print("------------------")

        yield _sse_event('progress', {
            'code': 200,
            'percent': 80,
            'stage': 'llm_generate',
            'message': '正在调用模型生成补全'
        })
        completion = llm_client.get_completion(prompt)
        completion = _clean_completion(completion, cursor_code)

        yield _sse_event('result', {
            'code': 200,
            'msg': '补全完成',
            'percent': 100,
            'stage': 'done',
            'message': '补全完成',
            'completion': completion
        })
    except Exception as e:
        print(f"TAB 流式补全服务出错: {e}")
        yield _sse_event('error', {
            'code': 500,
            'msg': f'TAB 补全失败: {str(e)}',
            'stage': 'error',
            'message': 'TAB 补全失败'
        })


def tab_complete_service(user_id, project_path, file_path, current_code, cursor_code, stream=False):
    """
    TAB 智能补全服务：
    结合 ChromaDB 相似代码检索、Neo4j 图谱结构检索，构造 Prompt 调用 LLM 生成补全。
    stream=True 时返回 text/event-stream 格式的 SSE 阶段进度流。
    """
    try:
        if stream:
            return Response(
                _stream_tab_complete(project_path, file_path, current_code, cursor_code),
                mimetype='text/event-stream',
                headers={
                    'Cache-Control': 'no-cache',
                    'X-Accel-Buffering': 'no'
                }
            )

        completion = _generate_tab_completion(project_path, file_path, current_code, cursor_code)

        return jsonify({
            'code': 200,
            'msg': '补全成功',
            'completion': completion
        }), 200

    except Exception as e:
        print(f"TAB 补全服务出错: {e}")
        return jsonify({'code': 500, 'msg': f'TAB 补全失败: {str(e)}'}), 500
