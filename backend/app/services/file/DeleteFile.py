import os
from flask import jsonify


def delete_file_service(path):
    """
    删除指定路径的文件。
    """
    try:
        if not os.path.exists(path):
            return jsonify({'code': 404, 'msg': '文件不存在'}), 404
        if not os.path.isfile(path):
            return jsonify({'code': 400, 'msg': '指定路径不是文件'}), 400

        os.remove(path)
        return jsonify({'code': 200, 'msg': f'文件 "{os.path.basename(path)}" 删除成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'文件删除失败: {str(e)}'}), 400

