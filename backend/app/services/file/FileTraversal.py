import os
from flask import jsonify


def traversal_service(path):
    """递归遍历文件夹结构"""
    if not os.path.exists(path):
        return jsonify({'code': 404, 'msg': '路径不存在'}), 404

    def get_nodes(current_path):
        nodes = []
        for item in os.listdir(current_path):
            full_path = os.path.join(current_path, item)
            node = {"name": item, "path": full_path}
            if os.path.isdir(full_path):
                node["type"] = "folder"
                node["children"] = get_nodes(full_path)
            else:
                node["type"] = "file"
            nodes.append(node)
        return nodes

    result = get_nodes(path)
    return jsonify({'code': 200, 'data': result}), 200
