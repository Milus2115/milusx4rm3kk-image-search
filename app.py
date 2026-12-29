
import os
import json
import requests
import imagehash

from io import BytesIO
from PIL import Image, UnidentifiedImageError
from flask import Flask, request, jsonify

app = Flask(__name__)

CATALOG_FILE = "products.json"
MAX_IMAGE_SIZE = 8 * 1024 * 1024
MAX_RESULTS = 5

app.config["MAX_CONTENT_LENGTH"] = MAX_IMAGE_SIZE


def load_products():
    try:
        with open(CATALOG_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def calculate_hash(image):
    image = image.convert("RGB")
    image.thumbnail((500, 500))
    return imagehash.phash(image)


def download_product_image(url):
    response = requests.get(
        url,
        timeout=20,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Referer": "https://www.farfetch.com/"
        }
    )

    response.raise_for_status()

    if len(response.content) > MAX_IMAGE_SIZE:
        raise ValueError("Zdjęcie produktu jest za duże.")

    image = Image.open(BytesIO(response.content))
    image.load()
    return image


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "name": "MILUSX4RM3KK Image Search",
        "message": "Wyszukiwarka zdjęć działa."
    })


@app.route("/products", methods=["GET"])
def products():
    return jsonify(load_products())


@app.route("/search", methods=["POST"])
def search():
    if "image" not in request.files:
        return jsonify({"error": "Nie przesłano zdjęcia."}), 400

    uploaded = request.files["image"]

    if not uploaded.filename:
        return jsonify({"error": "Nieprawidłowy plik."}), 400

    try:
        query_image = Image.open(uploaded.stream)
        query_hash = calculate_hash(query_image)
    except (UnidentifiedImageError, OSError):
        return jsonify({"error": "Nie można odczytać tego zdjęcia."}), 400

    results = []
    errors = []

    for product in load_products():
        if not isinstance(product, dict):
            continue

        image_url = product.get("image")
        product_url = product.get("url")
        name = product.get("name", "Produkt")

        if not image_url or not product_url:
            errors.append({
                "product": name,
                "error": "Brakuje linku do zdjęcia lub produktu."
            })
            continue

        try:
            product_image = download_product_image(image_url)
            product_hash = calculate_hash(product_image)

            distance = query_hash - product_hash
            similarity = round((1 - distance / 64) * 100, 2)

            results.append({
                "name": name,
                "image": image_url,
                "url": product_url,
                "similarity": similarity
            })

        except Exception as error:
            errors.append({
                "product": name,
                "error": str(error)[:300]
            })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return jsonify({
        "status": "success",
        "count": len(results),
        "results": results[:MAX_RESULTS],
        "diagnostics": errors
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
