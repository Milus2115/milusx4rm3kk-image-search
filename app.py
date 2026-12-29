
import json
import os
from io import BytesIO

import gradio as gr
import numpy as np
import requests
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

MODEL_NAME = "openai/clip-vit-base-patch32"
CATALOG_FILE = "products.json"

model = None
processor = None
catalog_embeddings = None
catalog_signature = None


def load_model():
    global model, processor

    if model is None:
        processor = CLIPProcessor.from_pretrained(MODEL_NAME)
        model = CLIPModel.from_pretrained(MODEL_NAME)
        model.eval()

    return model, processor


def get_embedding(image):
    model, processor = load_model()

    inputs = processor(
        images=image.convert("RGB"),
        return_tensors="pt"
    )

    with torch.no_grad():
        features = model.get_image_features(**inputs)

    features = features / features.norm(
        p=2, dim=-1, keepdim=True
    )

    return features.cpu().numpy()[0]


def load_catalog():
    if not os.path.exists(CATALOG_FILE):
        return []

    with open(CATALOG_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def prepare_catalog():
    global catalog_embeddings, catalog_signature

    products = load_catalog()
    signature = tuple(
        (p.get("image"), p.get("url"), p.get("name"))
        for p in products
    )

    if signature == catalog_signature:
        return products

    embeddings = []
    valid_products = []

    for product in products:
        image_url = product.get("image")

        if not image_url:
            continue

        try:
            response = requests.get(
                image_url,
                timeout=15,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            response.raise_for_status()

            image = Image.open(
                BytesIO(response.content)
            ).convert("RGB")

            embeddings.append(get_embedding(image))
            valid_products.append(product)

        except Exception as error:
            print("Nie udało się pobrać zdjęcia:", error)

    catalog_embeddings = (
        np.array(embeddings)
        if embeddings else np.empty((0, 512))
    )

    catalog_signature = signature

    return valid_products


def search_products(image):
    if image is None:
        return {"error": "Prześlij zdjęcie."}

    products = prepare_catalog()

    if not products or catalog_embeddings is None or len(catalog_embeddings) == 0:
        return {
            "message": "Baza produktów jest jeszcze pusta.",
            "results": []
        }

    try:
        query_embedding = get_embedding(image)

        scores = catalog_embeddings @ query_embedding

        best_indices = np.argsort(scores)[::-1][:5]

        results = []

        for index in best_indices:
            product = products[index]

            results.append({
                "name": product.get("name", "Produkt"),
                "url": product.get("url", ""),
                "similarity": round(
                    float(scores[index]) * 100, 2
                )
            })

        return {"results": results}

    except Exception as error:
        return {"error": str(error)}


demo = gr.Interface(
    fn=search_products,
    inputs=gr.Image(type="pil", label="Prześlij zdjęcie produktu"),
    outputs=gr.JSON(label="Znalezione produkty"),
    title="MILUSX4RM3KK REPS - Image Search",
    description="Wyszukiwarka podobnych produktów na podstawie zdjęcia."
)

if __name__ == "__main__":
    demo.launch()
