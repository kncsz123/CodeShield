import os
from flask import jsonify
from utils.tree_sitter_util import TreeSitterUtil
from utils.chroma_util import ChromaUtil
from utils.neo4j_util import Neo4jUtil


def _read_file_content(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()


def update_file_graph_service(user_id, project_path, file_path, file_content=None):
    """增量更新单个文件的 ChromaDB 向量块和 Neo4j 图谱节点。"""
    if not os.path.exists(project_path):
        return jsonify({'code': 404, 'msg': '项目路径不存在'}), 404

    if not file_path.startswith(project_path):
        return jsonify({'code': 400, 'msg': 'file_path 必须属于 project_path'}), 400

    if file_content is None:
        if not os.path.isfile(file_path):
            return jsonify({'code': 404, 'msg': '文件不存在，且未提供 file_content'}), 404
        file_content = _read_file_content(file_path)

    try:
        Neo4jUtil.clear_file_graph(project_path, file_path)
        ChromaUtil.clear_file_chunks(project_path, file_path)

        if not file_content.strip():
            return jsonify({
                'code': 200,
                'msg': '文件内容为空，已清除旧图谱和向量块',
                'project_path': project_path,
                'file_path': file_path,
                'chroma_status': 'cleared',
                'neo4j_status': 'cleared',
                'chunks_count': 0
            }), 200

        chunks = TreeSitterUtil.chunk_code_semantically(file_content, max_lines=100, file_path=file_path)
        valid_chunks = [chunk for chunk in chunks if chunk.strip()]
        chroma_ok = ChromaUtil.save_chunks(project_path, file_path, valid_chunks) if valid_chunks else True

        structures = TreeSitterUtil.parse_code(file_content, file_path=file_path)
        neo4j_ok = Neo4jUtil.create_structure_node(project_path, file_path, structures)

        return jsonify({
            'code': 200,
            'msg': '文件图谱和向量块增量更新完成',
            'project_path': project_path,
            'file_path': file_path,
            'chroma_status': 'ok' if chroma_ok else 'failed',
            'neo4j_status': 'ok' if neo4j_ok else 'failed',
            'chunks_count': len(valid_chunks)
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'文件图谱增量更新失败: {str(e)}'}), 500
