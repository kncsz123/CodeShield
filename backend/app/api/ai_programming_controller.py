from flask import Blueprint, request, jsonify
from utils.auth import token_required
from services.ai_programming.InitGraph import init_graph_service
from services.ai_programming.TabComplete import tab_complete_service
from services.ai_programming.AiAsk import ai_ask_service

ai_prog_bp = Blueprint('ai_prog', __name__)


def _parse_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ('true', '1', 'yes', 'y', 'on')
    return bool(value)


@ai_prog_bp.route('/init_graph', methods=['POST'])
@token_required
def init_graph(current_user_id):
    """
    初始化图数据库与向量库控制层
    """
    try:
        data = request.json
        project_path = data.get('project_path')

        if not project_path:
            return jsonify({'code': 400, 'msg': '项目路径不能为空'}), 400

        # 调用服务层，传入用户ID和项目路径
        return init_graph_service(current_user_id, project_path)
    except Exception as e:
        # 全局异常捕获
        return jsonify({'code': 500, 'msg': f'服务器内部错误: {str(e)}'}), 500


@ai_prog_bp.route('/tab_complete', methods=['POST'])
@token_required
def tab_complete(current_user_id):
    """
    TAB 智能补全控制层
    """
    try:
        data = request.json
        project_path = data.get('project_path')
        file_path = data.get('file_path')
        current_code = data.get('current_code')
        cursor_code = data.get('cursor_code')  # 光标前的代码上下文

        if not all([project_path, file_path, current_code, cursor_code]):
            return jsonify({'code': 400, 'msg': '参数缺失'}), 400

        # 调用服务层
        return tab_complete_service(current_user_id, project_path, file_path, current_code, cursor_code)

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'服务器内部错误: {str(e)}'}), 500


@ai_prog_bp.route('/ai_ask', methods=['POST'])
@token_required
def ai_ask(current_user_id):
    """
    AI 询问控制层
    """
    try:
        data = request.json or {}
        project_path = data.get('project_path')
        file_path = data.get('file_path')
        question = data.get('question')
        current_code = data.get('current_code')
        thinking_enabled = _parse_bool(data.get('thinking_enabled'), False)
        stream = _parse_bool(data.get('stream'), False)

        if not all([project_path, question]):
            return jsonify(
                {'code': 400, 'msg': '参数缺失: project_path, question 均为必填项'}), 400

        # 调用服务层
        return ai_ask_service(
            current_user_id,
            project_path,
            question,
            file_path=file_path,
            current_code=current_code,
            thinking_enabled=thinking_enabled,
            stream=stream
        )

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'服务器内部错误: {str(e)}'}), 500
