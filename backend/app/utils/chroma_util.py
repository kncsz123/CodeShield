import chromadb
from chromadb.utils import embedding_functions
import hashlib
import os
from pathlib import Path

CHROMA_CACHE_DIR = Path("D:/chroma_cache/chroma/onnx_models/all-MiniLM-L6-v2")
CHROMA_CACHE_DIR.mkdir(parents=True, exist_ok=True)
embedding_functions.ONNXMiniLM_L6_V2.DOWNLOAD_PATH = CHROMA_CACHE_DIR

client = chromadb.PersistentClient(path="./chroma_db_data")
emb_fn = embedding_functions.DefaultEmbeddingFunction()


class ChromaUtil:
    @staticmethod
    def _get_collection_name(project_path):
        """根据项目路径生成唯一的 ChromaDB 集合名称"""
        clean_path = project_path.replace(os.sep, '_').replace(':', '_').replace('.', '_')
        return "proj_" + hashlib.md5(clean_path.encode()).hexdigest()

    @staticmethod
    def clear_project_collection(project_path):
        """清除该项目在 ChromaDB 中的旧向量数据"""
        collection_name = ChromaUtil._get_collection_name(project_path)
        try:
            client.delete_collection(name=collection_name)
            print(f"Cleared ChromaDB collection: {collection_name}")
        except Exception:
            pass

    @staticmethod
    def clear_file_chunks(project_path, file_path):
        """清除指定文件在 ChromaDB 中的旧向量块。"""
        collection_name = ChromaUtil._get_collection_name(project_path)
        try:
            collection = client.get_collection(name=collection_name, embedding_function=emb_fn)
            collection.delete(where={"file_path": file_path})
            print(f"Cleared ChromaDB chunks for file: {file_path}")
            return True
        except Exception as e:
            print(f"Error clearing ChromaDB chunks for file {file_path}: {e}")
            return False

    @staticmethod
    def save_chunks(project_path, file_path, chunks):
        """将代码切块存入向量库（单文件）"""
        collection_name = ChromaUtil._get_collection_name(project_path)
        collection = client.get_or_create_collection(name=collection_name, embedding_function=emb_fn)

        import time
        base_id = f"{file_path}_{int(time.time())}_"
        ids = [f"{base_id}{i}" for i in range(len(chunks))]
        metadatas = [{"file_path": file_path, "project_path": project_path} for _ in chunks]

        valid_chunks = [chunk for chunk in chunks if chunk.strip()]
        valid_metadatas = [meta for chunk, meta in zip(chunks, metadatas) if chunk.strip()]
        valid_ids = [id_val for chunk, id_val in zip(chunks, ids) if chunk.strip()]

        if not valid_chunks:
            return True

        try:
            collection.add(documents=valid_chunks, metadatas=valid_metadatas, ids=valid_ids)
            return True
        except Exception as e:
            print(f"Error adding to ChromaDB: {e}")
            return False

    @staticmethod
    def save_chunks_batch(project_path, all_chunks, all_file_paths):
        """将多个文件的代码切块批量一次性写入向量库"""
        collection_name = ChromaUtil._get_collection_name(project_path)
        collection = client.get_or_create_collection(name=collection_name, embedding_function=emb_fn)

        import time
        ts = int(time.time())
        ids = [f"{fp}_{ts}_{i}" for i, fp in enumerate(all_file_paths)]
        metadatas = [{"file_path": fp, "project_path": project_path} for fp in all_file_paths]

        batch_size = 200
        total = len(all_chunks)
        try:
            for start in range(0, total, batch_size):
                end = min(start + batch_size, total)
                collection.add(
                    documents=all_chunks[start:end],
                    metadatas=metadatas[start:end],
                    ids=ids[start:end]
                )
            print(f"ChromaDB batch saved {total} chunks for {project_path}")
            return True
        except Exception as e:
            print(f"Error batch adding to ChromaDB: {e}")
            return False

    @staticmethod
    def query_similar_code(project_path, query_text, n_results=5):
        """
        从 ChromaDB 检索与查询文本语义相似的代码片段
        """
        collection_name = ChromaUtil._get_collection_name(project_path)
        try:
            collection = client.get_collection(name=collection_name, embedding_function=emb_fn)
            results = collection.query(
                query_texts=[query_text],
                n_results=n_results,
                include=['documents', 'metadatas', 'distances']
            )

            # 整理结果
            similar_chunks = []
            if results and results['documents']:
                for i in range(len(results['documents'][0])):
                    chunk = results['documents'][0][i]
                    metadata = results['metadatas'][0][i]
                    distance = results['distances'][0][i]
                    similar_chunks.append({
                        "code_chunk": chunk,
                        "file_path": metadata.get('file_path'),
                        "project_path": metadata.get('project_path'),
                        "distance": distance
                    })
            return similar_chunks
        except Exception as e:
            print(f"Error querying ChromaDB: {e}")
            return []

