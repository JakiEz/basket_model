"""
Interactive Demo App
Run: python app/demo_app.py
Open: http://localhost:5000          (recommendation demo)
      http://localhost:5000/clusters (embedding cluster explorer)
"""

import os, sys, json, pickle
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # Fix OpenMP conflict between PyTorch and FAISS on Windows
import numpy as np
import torch
import torch.nn.functional as F
import faiss
from flask import Flask, render_template, request, jsonify

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from model import BasketCompletionModel

app = Flask(__name__)
print("Loading model artifacts...")
#pufh
with open(os.path.join(MODEL_DIR, "lookups.pkl"), "rb") as f:
    L = pickle.load(f)
all_products = L["all_products"]
prod_to_idx = L["prod_to_idx"]
cat_to_idx = L["cat_to_idx"]
cat_map = L["cat_map"]
price_map = L["price_map"]
all_categories = L["all_categories"]

text_embeddings = np.load(os.path.join(MODEL_DIR, "text_embeddings.npy"))
faiss_index = faiss.read_index(os.path.join(MODEL_DIR, "product_text_index.faiss"))

from gensim.models import Word2Vec
model_p2v = Word2Vec.load(os.path.join(MODEL_DIR, "product2vec.model"))

p2v_matrix = np.zeros((len(all_products), 64), dtype=np.float32)
for prod, idx in prod_to_idx.items():
    if prod in model_p2v.wv:
        p2v_matrix[idx] = model_p2v.wv[prod]
    else:
        p2v_matrix[idx] = np.random.randn(64).astype(np.float32) * 0.1

model = BasketCompletionModel(pretrained_p2v=p2v_matrix, n_categories=len(all_categories))
model.load_state_dict(torch.load(os.path.join(MODEL_DIR, "best_model.pt"), weights_only=True))
model.eval()
print("Ready!")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/clusters")
def clusters():
    return render_template("clusters.html")

@app.route("/api/products")
def get_products():
    return jsonify([{"name": p, "category": cat_map[p], "price": price_map[p]} for p in all_products])

@app.route("/api/cluster_data")
def get_cluster_data():
    path = os.path.join(MODEL_DIR, "cluster_data.json")
    if not os.path.exists(path):
        return jsonify({"error": "Run 'python scripts/03_generate_clusters.py' first"}), 404
    with open(path) as f:
        return jsonify(json.load(f))

@app.route("/api/recommend", methods=["POST"])
def recommend():
    data = request.json
    cart_items = data.get("cart", [])
    if not cart_items:
        return jsonify({"error": "Cart is empty"}), 400
    valid_cart = [p for p in cart_items if p in prod_to_idx]
    if not valid_cart:
        return jsonify({"error": "No valid products in cart"}), 400

    steps = []

    # Step 1: P2V lookup
    p2v_detail = {}
    for p in valid_cart:
        if p in model_p2v.wv:
            p2v_detail[p] = [round(v, 4) for v in model_p2v.wv[p][:6].tolist()] + ["..."]
    steps.append({"name": "Product2Vec Lookup", "description": "Each product embedded into 64-dim basket space", "detail": p2v_detail})

    # Step 2: Cart features
    cart_ids = torch.tensor([[prod_to_idx[p] for p in valid_cart]])
    cart_cats = torch.tensor([[cat_to_idx[cat_map[p]] for p in valid_cart]])
    prices = [price_map[p] for p in valid_cart]
    feats_raw = {"cart_size": len(valid_cart), "avg_price_thb": round(np.mean(prices), 1), "total_price_thb": round(sum(prices), 1), "num_categories": len(set(cat_map[p] for p in valid_cart))}
    cart_feats = torch.tensor([[feats_raw["cart_size"], feats_raw["avg_price_thb"], feats_raw["total_price_thb"], feats_raw["num_categories"]]]).float()
    steps.append({"name": "Cart Features", "description": "Numerical context about the cart", "detail": feats_raw})

    with torch.no_grad():
        # Step 3: Average pooling (no candidate at inference)
        cart_p = model.prod_embed(cart_ids)
        cart_pooled = cart_p.mean(dim=1)
        steps.append({"name": "Average Pooling (Inference)", "description": "No candidate product yet, so all cart items weighted equally. Attention pooling is used during training when we know the target.", "detail": {p: round(1.0 / len(valid_cart), 4) for p in valid_cart}})

        # Step 4: Cart Tower
        cart_c = model.cat_embed(cart_cats).mean(dim=1)
        cart_in = torch.cat([cart_pooled, cart_c, cart_feats], dim=1)
        cart_vec = model.cart_tower(cart_in)
        steps.append({"name": "Cart Tower Output", "description": "76-dim input compressed to 64-dim cart intent (basket space)", "detail": {"preview": [round(v, 4) for v in cart_vec.numpy()[0][:8].tolist()] + ["..."], "dims": 64}})

        # Step 5: Projection
        projected = model.projection(cart_vec)
        projected = F.normalize(projected, dim=1)
        steps.append({"name": "Projection to Text Space", "description": "64-dim basket intent transformed to 384-dim text space for FAISS", "detail": {"preview": [round(v, 4) for v in projected.numpy()[0][:8].tolist()] + ["..."], "dims": 384}})

    # Step 6: FAISS
    query = projected.numpy().astype("float32")
    scores, indices = faiss_index.search(query, 20)
    steps.append({"name": "FAISS Search", "description": f"Search {faiss_index.ntotal} text embeddings, return 20 nearest", "detail": {"index_size": faiss_index.ntotal, "returned": 20}})

    # Step 7: Filter
    recs = []
    for s, i in zip(scores[0], indices[0]):
        if i < len(all_products):
            prod = all_products[i]
            if prod not in valid_cart:
                recs.append({"product": prod, "category": cat_map[prod], "price_thb": int(price_map[prod]), "score": round(float(s), 4)})
            if len(recs) >= 10:
                break
    steps.append({"name": "Filter & Rank", "description": "Remove cart items, rank by score", "detail": {"before": 20, "after": len(recs)}})

    return jsonify({"cart": valid_cart, "cart_total_thb": sum(price_map[p] for p in valid_cart), "steps": steps, "recommendations": recs})

if __name__ == "__main__":
    app.run(debug=True, port=5001)
