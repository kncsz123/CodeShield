from flask import jsonify


def save_file_service(path, content):
    """保存/覆盖文件内容"""
    try:
        if not path:
            return jsonify({'code': 400, 'msg': 'path 不能为空'}), 400
        if content is None:
            return jsonify({'code': 400, 'msg': 'content 不能为空'}), 400

        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return jsonify({'code': 200, 'msg': '保存成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': str(e)}), 400
