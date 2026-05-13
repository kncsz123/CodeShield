import os
from flask import jsonify
from utils.tree_sitter_util import TreeSitterUtil
from utils.chroma_util import ChromaUtil
from utils.neo4j_util import Neo4jUtil
from utils.project_walker import ProjectWalker


def init_graph_service(user_id, project_path):
    if not os.path.exists(project_path):
        return jsonify({'code': 404, 'msg': '项目路径不存在'}), 404

    try:
        Neo4jUtil.clear_project_graph(project_path)
        ChromaUtil.clear_project_collection(project_path)

        all_chunks = []
        all_chunk_file_paths = []

        for file_path in ProjectWalker.get_code_files(project_path):
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

                if not content.strip():
                    continue

                chunks = TreeSitterUtil.chunk_code_semantically(content, max_lines=100, file_path=file_path)
                for chunk in chunks:
                    if chunk.strip():
                        all_chunks.append(chunk)
                        all_chunk_file_paths.append(file_path)

                structures = TreeSitterUtil.parse_code(content, file_path=file_path)
                Neo4jUtil.create_structure_node(project_path, file_path, structures)

            except Exception as e:
                print(f"处理文件 {file_path} 时出错: {e}")

        if all_chunks:
            ChromaUtil.save_chunks_batch(project_path, all_chunks, all_chunk_file_paths)

        return jsonify({
            "code": 200,
            "msg": "项目向量库 + 知识图谱 初始化完成",
            "chroma_status": "ok",
            "neo4j_status": "ok"
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'初始化过程中出错: {str(e)}'}), 500
