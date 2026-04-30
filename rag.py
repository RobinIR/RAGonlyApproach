from multiprocessing import context

from sentence_transformers import SentenceTransformer
from graph import vector_search, expand_graph_context
import requests
from config import *
import traceback
import json 

try:
    model = SentenceTransformer("all-MiniLM-L6-v2")
    print("✅ Embedding model loaded")
except Exception as e:
    print("❌ Embedding model load failed:", str(e))
    model = None


# ---------------------------
# LLM CALL
# ---------------------------
def call_llm(prompt):
    try:
        if LLM_PROVIDER == "ollama":
            res = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": True
                },
                stream=True,
                timeout=300
            )

            if res.status_code != 200:
                raise ValueError(f"Ollama error: {res.text}")

            output = ""

            for line in res.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode("utf-8"))
                        output += data.get("response", "")
                    except json.JSONDecodeError:
                        continue  # skip malformed chunks safely

            return output if output else "No response from model"

        else:
            return "LLM provider not configured"

    except Exception as e:
        print("❌ LLM ERROR:", traceback.format_exc())
        return "Error generating response"


# ---------------------------
# MAIN RAG PIPELINE
# ---------------------------
def ask_question(question):
    try:
        if not model:
            raise ValueError("Embedding model not loaded")

        if not question.strip():
            return "Please ask a valid question"

        print(f"🔍 Question: {question}")

        # 1. Embedding
        q_emb = model.encode(question).tolist()

        # 2. Vector search
        vector_results = vector_search(q_emb)
        print(f"📊 Vector results: {len(vector_results)}")

        # 3. Graph expansion
        graph_results = []
        for v in vector_results:
            expanded = expand_graph_context(v)
            graph_results.extend(expanded)

        print(f"🔗 Graph results: {len(graph_results)}")

        # 4. Combine context
        all_context = list(set(vector_results + graph_results))

        if not all_context:
            return "No relevant information found in the database."

        context = "\n".join(all_context[:3])  # limit context

        # 5. Prompt
        # You are a document assistant.
        # Use ONLY the context below.
        prompt = f"""

Context:
{context}

Question:
{question}

Answer clearly:
"""

        # 6. LLM call
        answer = call_llm(prompt)

        return answer

    except Exception as e:
        print("❌ RAG ERROR:", traceback.format_exc())
        return "Something went wrong while processing your question."