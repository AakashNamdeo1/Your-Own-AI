# VectorDB: HNSW + KD-Tree + RAG (Python)

An educational, locally hosted vector-search dashboard built with **Python, FastAPI, HTML/CSS/JavaScript, and Ollama**. Explore approximate HNSW search, exact KD-tree and brute-force search, visualize 16-dimensional demo vectors with 2D PCA, and ask questions about your own documents using local retrieval-augmented generation (RAG).

> This README describes the **current Python project**. The earlier C++/`main.cpp`/`httplib.h`/`index.html` build instructions do **not** apply to these files. The HNSW code is intended for learning and testing, not a production-grade vector database.

## Project files

```text
VectorDB/
├── main.py       # FastAPI app, vector indexes, Ollama integration, JSON persistence
├── frontend.py   # Original padhowithPratyush dashboard as an embedded HTML template
├── httplib.py          # Optional Python HTTP client/server compatibility module
├── .gitignore          # Excludes caches, local settings, generated data and build output
└── README.md           # This guide
```

**What runs what?** `main.py` imports `INDEX_HTML` from `frontend.py` and serves it at `/`. You start **only `main.py`**. The `httplib.py` module is retained for other scripts that use `httplib.Server` / `httplib.Client`; the FastAPI app does **not** require it. Store all files in the same directory. The file named `.gitignore` must have the leading dot, not `.txt`.

`vectordb_data.json` is created next to `main.py` when data is first changed. It is deliberately excluded by `.gitignore`. Do not commit private documents or secrets.

## Features

| Feature | Details |
|---|---|
| Demo data | 20 predefined 16D vectors covering CS, mathematics, food, and sports |
| Demo search | HNSW (approximate graph search), KD-tree, brute force |
| Distance metrics | Cosine **distance** (`1 - cosine similarity`), Euclidean, Manhattan |
| Visualization | 2D PCA scatter plot, category legend, selected matches and query vector bars |
| Benchmark | Median of repeated search timings, in microseconds |
| CRUD | Insert/delete demo vectors, insert/list/delete documents |
| Local RAG | Ollama `nomic-embed-text` embeddings, cosine retrieval of text chunks, `llama3.2` answer generation |
| Persistence | Local JSON with saved vectors, documents and embeddings |

**Important design distinction:** Demo points use a **keyword-based, educational 16D representation**. Stored documents use **real Ollama embeddings**, whose dimension depends on the selected model. The green document point on the demo plot is a linked **16D visualization proxy**, not the document's Ollama vector. Document-context retrieval currently performs **exact cosine ranking across stored chunks**; HNSW is used for the demo-vector index.

## Requirements

- Python **3.10+**
- FastAPI and Uvicorn (Pydantic is installed as a FastAPI dependency)
- Modern browser with JavaScript enabled
- **Optional for RAG:** [Ollama](https://ollama.com/) running on your computer, with the two models below

A C++ compiler, MSYS2, and `g++` are **not needed** for this Python version. Git is optional unless you plan to version-control your project.

## Quick start

**1. Put the files in one folder.** Use the filenames shown in the project tree. If you downloaded `gitignore_fixed.txt`, rename it to `.gitignore`.

**2. Create a virtual environment (recommended).**

```bash
python -m venv .venv
```

Activate it in **Windows PowerShell**:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or in **macOS/Linux**:

```bash
source .venv/bin/activate
```

**3. Install Python dependencies.**

```bash
python -m pip install fastapi uvicorn
```

**4. Start VectorDB.**

```bash
python main.py
```

**5. Open the dashboard:** <http://127.0.0.1:8080/>. API documentation is at <http://127.0.0.1:8080/docs>.

The **Search** tab and its demo algorithms work without Ollama. If the header says `OLLAMA OFFLINE`, only document embedding / AI answering are unavailable.

### Enable Ollama RAG (optional)

Install Ollama, then pull both models:

```bash
ollama pull nomic-embed-text
ollama pull llama3.2
```

Ensure the Ollama service is running. On installations where it is not started automatically, use:

```bash
ollama serve
```

If Ollama is already running, do **not** start a second server on the same port. Open the **DOCUMENTS** tab, enter a title and text, then click **EMBED & INSERT**. Go to **ASK AI**, enter a question, and review the answer and expandable source excerpts.

Document text is split into roughly **900-character chunks**, with **150-character overlap**; each chunk receives an Ollama embedding. One inserted document may contain several chunks. Its ID represents the whole document for deletion. The model's embedding dimension is detected dynamically rather than hard-coded as 768D.

## Dashboard walkthrough

1. **SEARCH:** Enter `binary tree`, `sushi`, or `basketball`; select HNSW/KD-TREE/BRUTE, a distance metric, and Top-K, then search. Inspect the 2D plot and ranked hits.
2. **INSERT DEMO VECTOR:** Add a description and category in the left panel. Delete returned demo vectors using the `×` control.
3. **BENCHMARK:** Compare the three algorithms for the entered query. Timings on only 20 vectors are illustrative, and approximate HNSW results can differ from exact search.
4. **DOCUMENTS:** Insert reference text with a title. Each document also gets one linked green proxy on the plot. Deleting the stored document removes its proxy; deleting that proxy also removes its document.
5. **ASK AI:** Ask a question about documents. The answer is generated locally using retrieved excerpts; open source chips to inspect the matched chunks. If no documents exist, the API returns an explanatory message.

The frontend and API are served from the **same origin**, so no separate frontend server or CORS configuration is necessary for local use.

## REST API

Base URL: `http://127.0.0.1:8080`

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/items` | Read demo vectors |
| GET | `/search?v=...&k=5&metric=cosine&algo=hnsw` | Search a 16D query vector |
| POST | `/insert` | Insert demo vector |
| DELETE | `/delete/{id}` | Delete a demo vector (also removes any linked document) |
| GET | `/benchmark?v=...&k=5&metric=cosine` | Algorithm timing comparison |
| GET | `/hnsw-info` | Demo HNSW layer counts and edges |
| GET | `/stats` | Demo dataset statistics |
| GET | `/status` | Ollama connectivity, model names, counts and document dimension |
| POST | `/doc/insert` | Embed and store a document |
| GET | `/doc/list` | List documents |
| DELETE | `/doc/delete/{id}` | Delete a document and its visualization proxy |
| GET | `/doc/search?q=...&k=3` | Retrieve matching document chunks |
| POST | `/doc/search` | Compatibility search using `{ "question": "...", "k": 3 }` |
| POST | `/doc/ask` | Retrieve source chunks and ask the local LLM |
| GET | `/docs` | Interactive OpenAPI docs |

The `metric` parameter supports `cosine`, `euclidean`, `manhattan`; `algo` supports `hnsw`, `kdtree`, `bruteforce`. Vector bodies must have **exactly 16 finite entries**.

### Example: insert a demo vector

```bash
curl -X POST http://127.0.0.1:8080/insert \
  -H "Content-Type: application/json" \
  -d '{"metadata":"Binary tree traversal","category":"cs","embedding":[0.8,0.8,0.8,0.8,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1]}'
```

### Example: insert a reference document

```bash
curl -X POST http://127.0.0.1:8080/doc/insert \
  -H "Content-Type: application/json" \
  -d '{"title":"Algorithms notes","text":"Binary search finds an item in a sorted array by repeatedly halving the search interval."}'
```

### Example: ask a question

```bash
curl -X POST http://127.0.0.1:8080/doc/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"How does binary search work?","k":3}'
```

These shell examples use Bash-style line continuations. In Windows PowerShell use `curl.exe` and place each command on one line, or use the Swagger UI at `/docs`.

The `/doc/ask` response includes `answer` plus `context` and `contexts` (compatibility alias). Each source has `docId`, `title`, `text`, and `distance`. A typical `/search` response contains `results` and `latencyUs`.

## Configuration

`main.py` accepts the following environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `HOST` | `127.0.0.1` | HTTP bind address |
| `PORT` | `8080` | HTTP port |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Local Ollama base URL |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `OLLAMA_GEN_MODEL` | `llama3.2` | Answer model |
| `VECTORDB_DATA` | `vectordb_data.json` next to backend | Storage file path |

For example, in PowerShell:

```powershell
$env:OLLAMA_GEN_MODEL = "llama3.2:1b"
python main.py
```

Download an alternative model with `ollama pull llama3.2:1b` before switching. **Do not change the embedding model after storing documents without migrating/re-embedding saved data.** A mismatch in dimensions is reported as an error; different embedding models with the same dimensions are also not interchangeable.

## Data and Git hygiene

The shipped `.gitignore` excludes `vectordb_data.json`, `*.tmp`, Python caches, virtual environments, `.env` files, logs, IDE metadata, and old C/C++ binaries. It **does not** ignore `main.py`, `frontend.py`, `httplib.py`, or this README.

`.gitignore` only affects **untracked** files. If `vectordb_data.json` was committed previously, remove it from Git tracking without deleting your local copy:

```bash
git rm --cached vectordb_data.json
```

The JSON database stores full document text and embeddings in readable form. Use non-sensitive notes for demonstrations, keep the server bound to localhost, and back up the file separately if you need to retain your data.

## Troubleshooting

| Symptom | Suggested check |
|---|---|
| `ModuleNotFoundError: fastapi` | Activate your virtual environment and install `fastapi uvicorn` |
| `ModuleNotFoundError: frontend` | Put `frontend.py` next to `main.py` |
| `OLLAMA OFFLINE` | Check that Ollama is running at the configured `OLLAMA_URL` |
| Embedding/generation fails despite online Ollama | Confirm both model names appear in `ollama list` |
| `409` embedding-dimension error | Use the original embedding model or re-embed your documents |
| `Address already in use` on port 8080 | Stop the other local server or change `PORT` |
| Search results differ by algorithm | HNSW is approximate; KD-tree and brute force serve as exact baselines |
| Doc insert takes longer than search | Ollama must compute embeddings for the chunks; check its service/model logs |
| Previously inserted data appears unexpectedly | Check the persistent `vectordb_data.json` or your `VECTORDB_DATA` setting |

## Implementation notes and limitations

- HNSW is a **small educational implementation**; its graph is rebuilt on demo-vector writes, and graph navigation uses Euclidean links before reranking candidates by the selected metric. Do not interpret the benchmark as a production performance claim.
- The KD-tree returns exact top-K search results for the supported metrics. For cosine it fully traverses the tree rather than using invalid axis-aligned pruning.
- Document chunks are searched by **exact cosine ranking**, not by the demo-vector HNSW graph.
- Generation currently returns a full answer, **not token streaming**. There is no typewriter animation claim.
- The local JSON file is suitable for learning, not for concurrent production deployments or handling sensitive documents.
- `httplib.py` is a separate best-effort Python compatibility layer, not a drop-in implementation of every `cpp-httplib` feature.

## License

The previous README described the project as MIT-licensed. To distribute it under MIT, add a `LICENSE` file containing the appropriate license text and copyright notice.
