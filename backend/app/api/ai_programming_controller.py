from flask import Blueprint, request, jsonify, Response, stream_with_context
import json
from utils.auth import token_required
from services.ai_programming.InitGraph import init_graph_service
from services.ai_programming.TabComplete import tab_complete_service
from services.ai_programming.AiAsk import ai_ask_service
from services.ai_programming.UpdateFileGraph import update_file_graph_service
from utils.db_util import DBUtil

ai_prog_bp = Blueprint('ai_prog', __name__)


def _parse_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ('true', '1', 'yes', 'y', 'on')
    return bool(value)

def _sse_error(message, code=400):
    payload = {
        'code': code,
        'type': 'error',
        'percent': 0,
        'stage': 'validate_params',
        'message': message,
        'msg': message
    }
    data = f"event: error\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
    return Response(
        stream_with_context(iter([data])),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )

@ai_prog_bp.route('/init_graph', methods=['POST'])
@token_required
def init_graph(current_user_id):
    """
    初始化图数据库与向量库控制层
    """
    try:
        data = request.json or {}
        project_path = data.get('project_path')

        if not project_path:
            return _sse_error('项目路径不能为空', 400)

        return init_graph_service(current_user_id, project_path)
    except Exception as e:
        return _sse_error(f'服务器内部错误: {str(e)}', 500)


@ai_prog_bp.route('/update_file_graph', methods=['POST'])
@token_required
def update_file_graph(current_user_id):
    """
    单文件图谱和向量块增量更新控制层
    """
    try:
        data = request.json or {}
        project_path = data.get('project_path')
        file_path = data.get('file_path')
        file_content = data.get('file_content')

        if not all([project_path, file_path]):
            return jsonify({'code': 400, 'msg': '参数缺失: project_path, file_path 均为必填项'}), 400

        return update_file_graph_service(current_user_id, project_path, file_path, file_content)

    except Exception as e:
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
        cursor_code = data.get('cursor_code')
        stream = _parse_bool(data.get('stream'), False)

        if not all([project_path, file_path, current_code, cursor_code]):
            return jsonify({'code': 400, 'msg': '参数缺失'}), 400

        return tab_complete_service(
            current_user_id,
            project_path,
            file_path,
            current_code,
            cursor_code,
            stream=stream
        )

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


@ai_prog_bp.route('/ai_chat_records', methods=['GET', 'POST'])
@token_required
def ai_chat_records(current_user_id):
    """
    查询当前用户在指定项目下的 AI 对话记录。
    """
    try:
        data = request.get_json(silent=True) or {}
        project_path = data.get('project_path') or request.args.get('project_path')

        if not project_path:
            return jsonify({'code': 400, 'msg': '参数缺失: project_path 是必填项'}), 400

        records = DBUtil.get_ai_chat_records(current_user_id, project_path)
        for record in records:
            created_at = record.get('created_at')
            if created_at is not None:
                record['created_at'] = created_at.strftime('%Y-%m-%d %H:%M:%S')

        return jsonify({
            'code': 200,
            'msg': '查询成功',
            'data': {
                'user_id': current_user_id,
                'project_path': project_path,
                'total': len(records),
                'records': records
            }
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'查询 AI 对话记录失败: {str(e)}'}), 500


