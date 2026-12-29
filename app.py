
import os
import json
from flask import Flask, request, jsonify

app = Flask(__name__)

CATALOG_FILE = "products.json"


def load_products():
    if not os.path.exists(CATALOG_FILE):
        return []

    try:
        with open(CATALOG_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        return []


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "name": "MILUSX4RM3KK Image Search",
        "message": "Wyszukiwarka działa."
    })


@app.route("/products", methods=["GET"])
def products():
    return jsonify(load_products())


@app.route("/search", methods=["POST"])
def search():
    if "image" not in request.files:
        return jsonify({"error": "Nie przesłano zdjęcia."}), 400

    image = request.files["image"]

    if not image.filename:
        return jsonify({"error": "Nieprawidłowy plik."}), 400

    return jsonify({
        "status": "received",
        "message": "Zdjęcie odebrane. Wyszukiwanie AI dodamy w kolejnym etapie.",
        "filename": image.filename,
        "results": []
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
