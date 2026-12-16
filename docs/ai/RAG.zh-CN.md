# RAG 流程：文本切片、Embedding 与向量检索

[English](RAG.md)

本文说明 MyPrivateAI 如何为 PDF 建索引和检索。检索与其他模型调用的关系见 [AI 设计](AI_DESIGN.zh-CN.md)。参数是项目默认值，不是行业强制标准；之后可以根据文档类型和检索效果调整。

## 1. 从 PDF 到切片

1. PyMuPDF 在本机逐页提取 PDF 文本，并保留从 1 开始的页码。
2. 项目自己的 Python 函数 `chunk_pages` 按字符数切片，不依赖专门的切片库。
3. 每片目标长度为 900 个字符，前后切片约重叠 120 个字符；优先在空格或换行处断开，且不会跨 PDF 页。
4. SQLite 保存每片的正文、文档 ID、页码、切片序号和字符偏移量。

切片没有唯一标准。固定字符数简单，但不等于模型 token 数；句子/段落切分更自然，token 切分更贴近模型上下文限制，递归切分则会按段落、句子、字符等边界逐级尝试。后续可按语义、页/章节结构或 token 数自定义。切得太大会降低检索定位精度，太小则上下文不足；重叠可减少边界处信息丢失，但会增加存储和重复检索。

## 2. 什么是 Embedding

Embedding 模型把一段文字转换为一列数字（向量）。语义相近的文字通常会落在向量空间的相近位置。文档切片和用户问题必须使用兼容的 embedding 模型/向量维度，才能比较。

MyPrivateAI 将 Embedding 模型与聊天模型分开配置。默认使用 OpenAI Embeddings API 的 `text-embedding-3-small`，并通过 Responses API 生成回答。两者都可以改用 Ollama 在本地运行。[本地模型](LOCAL_MODELS.zh-CN.md)

## 3. 向量库保存什么

SQLite 是文本和文档关系的权威存储，保存原文切片及页码等字段。Chroma 是本地持久化的向量索引，每条记录关联：

- ID：由文档 ID 和切片序号组成，便于幂等更新、删除。
- Embedding：切片对应的浮点数向量。
- Metadata：文档 ID、切片序号、页码、字符偏移等可过滤字段。
- Document：可选的文本副本，方便检索返回时展示匹配片段。

将原文留在 SQLite，Chroma 保存一份用于检索的文本副本，可以直接返回证据片段；删除文档时两边都要清理，避免孤儿索引。SQLite 和 Chroma 都保存在配置的数据目录中，不放进 Git 仓库。

代码上，[`vector_index.py`](../../backend/app/retrieval/vector_index.py) 定义 `VectorIndex` 接口：`indexed_ids`、`upsert`、`delete` 和 `search`。本地 SQLite 安装由 [`chroma_vectors.py`](../../backend/app/retrieval/chroma_vectors.py) 用 Chroma 实现；设置了 `MYPRIVATEAI_DATABASE_URL` 时由 [`postgres_vectors.py`](../../backend/app/retrieval/postgres_vectors.py) 用 pgvector 实现。[`vector_store.py`](../../backend/app/retrieval/vector_store.py) 在 `_index()` 里选择实现，并负责共用的步骤：读取切片、生成向量、更新文档状态。`search` 接收一个生成查询向量的函数，只有当前用户确实有已索引的向量时才会调用，所以空文档库不会发起 embedding 请求。

## 4. 查询流程和结果

1. 用同一个 embedding 模型把问题转换成查询向量。
2. Chroma 按向量距离从近到远找最相似的 top-k 条记录，可按文档 ID 等 metadata 过滤。
3. 检索结果含 ID、距离、metadata，以及请求时选择返回的文本；距离越小通常表示越近，但它不是“答案正确概率”。
4. 问答把片段按 [1]、[2] 编号并附文档名和页码，交给聊天模型，返回带引用的答案。[代码](../../backend/app/rag/service.py)

Chroma 的 `query` 执行相似度排序；`get` 则按 ID 或过滤条件读取记录，不进行语义排名。Python 客户端通常将批量结果按字段分组，例如 `ids`、`documents`、`metadatas`、`distances`，每个字段内又按查询分组。

## 5. 状态

- 已实现：本地 PDF 提取、按页切片、切片存储、Chroma 或 pgvector 索引、按用户过滤，以及带引用的回答。Assistant 的 `search_documents` 工具使用同一套检索。
- 使用托管服务时，问题和检索片段会发送给该服务，问答界面会提示这一点。
- 尚未实现：扫描件（OCR）、关键词混合检索、重排序和检索评估集。

## 参考

- [OpenAI Embeddings API](https://platform.openai.com/docs/api-reference/embeddings/create)
- [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses/create)
- [Chroma 持久化客户端与查询](https://docs.trychroma.com/docs/querying-collections/query-and-get)
