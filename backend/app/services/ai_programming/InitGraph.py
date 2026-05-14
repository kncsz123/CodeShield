import json
import os
from flask import Response, jsonify, stream_with_context
from utils.tree_sitter_util import TreeSitterUtil
from utils.chroma_util import ChromaUtil
from utils.neo4j_util import Neo4jUtil
from utils.project_walker import ProjectWalker


def _sse(event, payload):
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def init_graph_service(user_id, project_path):
    def generate():
        try:
            yield _sse('progress', {
                'code': 200,
                'type': 'start',
                'percent': 0,
                'stage': 'validate_params',
                'message': '开始初始化项目向量库和知识图谱'
            })

            if not os.path.exists(project_path):
                yield _sse('error', {
                    'code': 404,
                    'type': 'error',
                    'percent': 0,
                    'stage': 'validate_params',
                    'message': '项目路径不存在',
                    'msg': '项目路径不存在'
                })
                return

            yield _sse('progress', {
                'code': 200,
                'type': 'progress',
                'percent': 8,
                'stage': 'check_existing_graph',
                'message': '正在检查项目图谱是否已存在'
            })

            if Neo4jUtil.project_graph_exists(project_path):
                yield _sse('result', {
                    'code': 200,
                    'type': 'done',
                    'percent': 100,
                    'stage': 'done',
                    'message': '该项目图谱已存在，跳过初始化',
                    'msg': '该项目图谱已存在，跳过初始化',
                    'chroma_status': 'skipped',
                    'neo4j_status': 'skipped',
                    'project_path': project_path
                })
                return

            yield _sse('progress', {
                'code': 200,
                'type': 'progress',
                'percent': 15,
                'stage': 'clear_chroma',
                'message': '正在清理旧的项目向量集合'
            })
            ChromaUtil.clear_project_collection(project_path)

            yield _sse('progress', {
                'code': 200,
                'type': 'progress',
                'percent': 25,
                'stage': 'scan_files',
                'message': '正在扫描项目代码文件'
            })
            code_files = list(ProjectWalker.get_code_files(project_path))
            total_files = len(code_files)

            all_chunks = []
            all_chunk_file_paths = []

            if total_files == 0:
                yield _sse('progress', {
                    'code': 200,
                    'type': 'progress',
                    'percent': 75,
                    'stage': 'parse_files',
                    'message': '未扫描到可处理的代码文件'
                })
            else:
                for index, file_path in enumerate(code_files, start=1):
                    percent = 25 + int(index / total_files * 50)
                    yield _sse('progress', {
                        'code': 200,
                        'type': 'progress',
                        'percent': percent,
                        'stage': 'parse_files',
                        'message': f'正在解析文件 {index}/{total_files}: {os.path.basename(file_path)}',
                        'file_path': file_path,
                        'current': index,
                        'total': total_files
                    })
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
                        yield _sse('progress', {
                            'code': 200,
                            'type': 'progress',
                            'percent': percent,
                            'stage': 'parse_files',
                            'message': f'处理文件失败，已跳过: {file_path}，原因: {str(e)}',
                            'file_path': file_path
                        })

            yield _sse('progress', {
                'code': 200,
                'type': 'progress',
                'percent': 82,
                'stage': 'save_vectors',
                'message': f'正在写入向量库，共 {len(all_chunks)} 个代码块'
            })
            if all_chunks:
                ChromaUtil.save_chunks_batch(project_path, all_chunks, all_chunk_file_paths)

            yield _sse('result', {
                'code': 200,
                'type': 'done',
                'percent': 100,
                'stage': 'done',
                'message': '项目向量库 + 知识图谱 初始化完成',
                'msg': '项目向量库 + 知识图谱 初始化完成',
                'chroma_status': 'ok',
                'neo4j_status': 'ok',
                'chunks_count': len(all_chunks),
                'files_count': total_files
            })
        except Exception as e:
            yield _sse('error', {
                'code': 500,
                'type': 'error',
                'percent': 100,
                'stage': 'error',
                'message': f'初始化过程中出错: {str(e)}',
                'msg': f'初始化过程中出错: {str(e)}'
            })

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )
