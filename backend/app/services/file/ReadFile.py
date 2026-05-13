from flask import jsonify

def read_service(path):
    """读取文件内容"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'code': 200, 'content': content}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'读取失败: {str(e)}'}), 400
