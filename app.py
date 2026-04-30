from flask import Flask, render_template, request, jsonify
from rag import ask_question
from ingest import ingest_pdf
import uuid
import os
import traceback

app = Flask(__name__, template_folder='./templates', static_folder='./static')
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    try:
        if "file" not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files["file"]

        if file.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        # UNIQUE filename
        filename = str(uuid.uuid4()) + ".pdf"
        path = os.path.join(UPLOAD_FOLDER, filename)

        file.save(path)

        print("📁 Saved file:", path)

        # 🔍 DEBUG HEADER
        with open(path, "rb") as f:
            print("📄 Header:", f.read(10))

        chunks = ingest_pdf(path)

        return jsonify({"message": f"Graph created with {chunks} chunks"})

    except Exception as e:
        print("❌ UPLOAD ERROR:", traceback.format_exc())
        return jsonify({"error": str(e)}), 500



@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()

        if not data or "question" not in data:
            return jsonify({"error": "No question provided"}), 400

        question = data["question"]

        answer = ask_question(question)

        return jsonify({"answer": answer})

    except Exception as e:
        print("❌ CHAT ERROR:", traceback.format_exc())
        return jsonify({
            "error": str(e)
        }), 500


if __name__ == "__main__":
    app.run(debug=True)