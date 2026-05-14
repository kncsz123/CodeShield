import json
import os
from flask import jsonify, Response
from utils.chroma_util import ChromaUtil
from utils.neo4j_util import Neo4jUtil
from utils.llm_util import LLMUtil
from utils.db_util import DBUtil

# 初始化 LLM 客户端，使用 GLM 模型
llm_client = LLMUtil()


def _build_current_file_context(file_path=None, current_code=None):
    context_parts = []

    if file_path:
        context_parts.append(f"当前用户所在文件路径：{file_path}")

    if current_code:
        context_parts.append(f"""【当前文件或用户选中代码】
```
{current_code}
```""")

    if not context_parts:
        return "未提供当前文件上下文。请基于项目图谱和相关代码检索结果回答，不要假设用户问题一定来自当前打开文件。"

    return "\n\n".join(context_parts)


def _sse_event(event, data):
    payload = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


def _build_ai_ask_context(project_path, question, file_path=None, current_code=None):
    # --- 1. Chroma 语义检索 ---
    chroma_results = ChromaUtil.query_similar_code(project_path, question, n_results=10)

    chroma_code_context = ""
    if chroma_results:
        chroma_code_context = "【相关代码片段】\n"
        for i, res in enumerate(chroma_results):
            chroma_code_context += f"--- {os.path.basename(res['file_path'])} (相似度: {1 - res['distance']:.2f}) ---\n"
            chroma_code_context += res['code_chunk'] + "\n\n"

    # --- 2. GraphRAG 图检索 ---
    project_file_structure = Neo4jUtil.get_project_file_structure(project_path)
    project_structure_str = "项目文件结构:\n"
    for p, info in project_file_structure.items():
        project_structure_str += f"- {os.path.basename(p)}: Classes={', '.join(info['classes']) if info['classes'] else '无'}, Functions={', '.join(info['functions']) if info['functions'] else '无'}\n"

    function_calls = Neo4jUtil.get_function_call_relationships(project_path)
    call_graph_str = "函数调用关系:\n"
    for call in function_calls:
        call_graph_str += f"- {call['caller_name']} (in {os.path.basename(call['caller_file'])}) calls {call['callee_name']} (in {os.path.basename(call['callee_file'])})\n"
    if not function_calls:
        call_graph_str += "无明显函数调用关系。\n"

    module_dependencies = Neo4jUtil.get_module_dependencies(project_path)
    imports_str = "模块导入依赖:\n"
    for dep in module_dependencies:
        imports_str += f"- {os.path.basename(dep['file_path'])} imports {dep['module_name']} via '{dep['import_statement']}'\n"
    if not module_dependencies:
        imports_str += "无明显模块导入依赖。\n"

    neo4j_graph_context = f"【项目结构】\n{project_structure_str}\n{call_graph_str}\n{imports_str}"

    system_prompt = """
    你是一名资深开发工程师，基于用户提问、项目代码图谱和向量检索上下文，解答代码相关问题。
    请结合本项目实际代码结构、函数逻辑、调用关系作答，不脱离项目现有代码。
    如果用户没有提供当前文件代码，请基于项目图谱和相关代码片段回答。
    如果用户问题涉及具体文件、类、函数或接口，请优先从检索上下文中定位，不要默认问题一定来自当前打开文件。
    解释通俗易懂，可搭配代码片段举例说明。
    若涉及代码优化、逻辑纠错，给出具体修改方案和原因。
    禁止编造项目不存在的接口、函数、逻辑。
    输出条理清晰的文字解答，并提供必要的代码示例。
    """

    current_file_context = _build_current_file_context(file_path, current_code)

    prompt_template = f"""
    {neo4j_graph_context}

    {chroma_code_context}

    【当前上下文】
    {current_file_context}

    用户问题：{question}
    """

    full_code_context_for_db = f"{neo4j_graph_context}\n\n{chroma_code_context}\n\n当前上下文:\n{current_file_context}"

    return system_prompt, prompt_template, full_code_context_for_db


def _save_ai_chat_record_safely(user_id, project_path, question, answer, code_context):
    try:
        DBUtil.save_ai_chat_record(user_id, project_path, question, answer, code_context)
        return None
    except Exception as save_error:
        print(f"保存 AI 对话记录失败: {save_error}")
        return str(save_error)


def _stream_ai_answer(user_id, project_path, question, system_prompt, prompt_template,
                      full_code_context_for_db, thinking_enabled=False):
    answer_parts = []
    yield _sse_event('start', {
        'code': 200,
        'msg': 'AI 流式回答开始',
        'question': question,
        'thinking_enabled': bool(thinking_enabled)
    })

    try:
        for chunk in llm_client.stream_completion(
            prompt_template,
            system_prompt=system_prompt,
            temperature=0.7,
            thinking_enabled=bool(thinking_enabled)
        ):
            if not chunk:
                continue
            answer_parts.append(chunk)
            yield _sse_event('message', {'content': chunk})

        answer = ''.join(answer_parts)
        save_warning = None
        if answer:
            save_warning = _save_ai_chat_record_safely(
                user_id,
                project_path,
                question,
                answer,
                full_code_context_for_db
            )

        yield _sse_event('done', {
            'code': 200,
            'msg': 'AI 流式回答完成',
            'answer': answer,
            'question': question,
            'thinking_enabled': bool(thinking_enabled),
            'save_warning': save_warning
        })
    except Exception as e:
        print(f"AI 流式询问服务出错: {e}")
        yield _sse_event('error', {
            'code': 500,
            'msg': f'AI 流式询问失败: {str(e)}'
        })


def ai_ask_service(user_id, project_path, question, file_path=None, current_code=None,
                   thinking_enabled=False, stream=False):
    """
    AI 询问服务：
    执行 Chroma 语义检索、Neo4j 图检索，构造 Prompt，调用 LLM，并保存问答记录。
    file_path、current_code 为可选参数，支持用户询问项目任意位置的代码。
    stream=True 时返回 text/event-stream 格式的 SSE 流式响应。
    """
    try:
        system_prompt, prompt_template, full_code_context_for_db = _build_ai_ask_context(
            project_path,
            question,
            file_path=file_path,
            current_code=current_code
        )

        print("--- LLM Prompt ---")
        print(prompt_template)
        print("------------------")

        if stream:
            return Response(
                _stream_ai_answer(
                    user_id,
                    project_path,
                    question,
                    system_prompt,
                    prompt_template,
                    full_code_context_for_db,
                    thinking_enabled=thinking_enabled
                ),
                mimetype='text/event-stream',
                headers={
                    'Cache-Control': 'no-cache',
                    'X-Accel-Buffering': 'no'
                }
            )

        # --- 普通非流式调用 ---
        answer = llm_client.get_completion(
            prompt_template,
            system_prompt=system_prompt,
            temperature=0.7,
            thinking_enabled=bool(thinking_enabled)
        )

        if not answer:
            return jsonify({'code': 500, 'msg': 'AI 未能生成有效回答'}), 500

        save_warning = _save_ai_chat_record_safely(
            user_id,
            project_path,
            question,
            answer,
            full_code_context_for_db
        )

        return jsonify({
            'code': 200,
            'msg': 'AI 回答成功',
            'answer': answer,
            'question': question,
            'thinking_enabled': bool(thinking_enabled),
            'stream': False,
            'save_warning': save_warning
        }), 200

    except ConnectionError as ce:
        return jsonify({'code': 500, 'msg': f'数据库连接错误: {str(ce)}'}), 500
    except Exception as e:
        print(f"AI 询问服务出错: {e}")
        return jsonify({'code': 500, 'msg': f'AI 询问失败: {str(e)}'}), 500
