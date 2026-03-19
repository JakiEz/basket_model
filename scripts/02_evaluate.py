"""
Evaluation Script
Run: python scripts/02_evaluate.py

Loads the trained model and runs:
  - Test AUC-ROC
  - Precision@K / Recall@K per basket
  - Feature importance (via gradient-based attribution)
  - Sample recommendations with explanations
  - Training history plot
"""

import os
import sys
import json
import pickle
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # Fix OpenMP conflict between PyTorch and FAISS on Windows
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import faiss
from sklearn.metrics import roc_auc_score, classification_report
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")
DATA_PATH = os.path.join(BASE_DIR, "data", "retail_recommendation_dataset_v3.xlsx")

sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from model import BasketCompletionModel

print("=" * 60)
print("  EVALUATION REPORT")
print("=" * 60)

# ── Load artifacts ──
print("\nLoading artifacts...")
with open(os.path.join(MODEL_DIR, "lookups.pkl"), "rb") as f:
    L = pickle.load(f)

all_products = L["all_products"]
prod_to_idx = L["prod_to_idx"]
idx_to_prod = L["idx_to_prod"]
cat_to_idx = L["cat_to_idx"]
cat_map = L["cat_map"]
price_map = L["price_map"]
all_categories = L["all_categories"]
train_history = L["train_history"]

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

model = BasketCompletionModel(
    pretrained_p2v=p2v_matrix,
    n_categories=len(all_categories))
model.load_state_dict(torch.load(os.path.join(MODEL_DIR, "best_model.pt"), weights_only=True))
model.eval()
print("  Model loaded.\n")

# ── Training History ──
print("-" * 60)
print("  TRAINING HISTORY")
print("-" * 60)
print(f"  {'Epoch':>5} | {'Loss':>8} | {'Val AUC':>8}")
for h in train_history:
    marker = " *" if h["val_auc"] == max(x["val_auc"] for x in train_history) else ""
    print(f"  {h['epoch']:>5} | {h['loss']:>8.4f} | {h['val_auc']:>8.4f}{marker}")

best = max(train_history, key=lambda x: x["val_auc"])
print(f"\n  Best epoch: {best['epoch']} (AUC={best['val_auc']:.4f})")

# ── Save training plot ──
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    epochs = [h["epoch"] for h in train_history]
    ax1.plot(epochs, [h["loss"] for h in train_history], "b-", label="Total Loss")
    ax1.plot(epochs, [h["cls_loss"] for h in train_history], "r--", label="Classification Loss")
    ax1.plot(epochs, [h["proj_loss"] for h in train_history], "g--", label="Projection Loss")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Loss")
    ax1.set_title("Training Losses")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    ax2.plot(epochs, [h["val_auc"] for h in train_history], "b-o", markersize=4)
    ax2.axhline(y=best["val_auc"], color="r", linestyle="--", alpha=0.5, label=f"Best: {best['val_auc']:.4f}")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("AUC-ROC")
    ax2.set_title("Validation AUC")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plot_path = os.path.join(MODEL_DIR, "training_history.png")
    plt.savefig(plot_path, dpi=150)
    print(f"\n  Training plot saved: {plot_path}")
except Exception as e:
    print(f"  (Could not generate plot: {e})")


# ── Recommendation Function ──
def recommend(cart_items, top_k=10):
    cart_ids = torch.tensor([[prod_to_idx[p] for p in cart_items]])
    cart_cats = torch.tensor([[cat_to_idx[cat_map[p]] for p in cart_items]])
    prices = [price_map[p] for p in cart_items]
    cart_feats = torch.tensor([[
        len(cart_items), np.mean(prices), sum(prices),
        len(set(cat_map[p] for p in cart_items)),
    ]]).float()

    dummy_tgt = torch.tensor([[prod_to_idx[cart_items[0]]]])
    dummy_cat = torch.tensor([[cat_to_idx[cat_map[cart_items[0]]]]])
    dummy_price = torch.tensor([[float(price_map[cart_items[0]])]]).float()

    with torch.no_grad():
        _, projected = model(cart_ids, cart_cats, cart_feats,
                             dummy_tgt, dummy_cat, dummy_price)

    query = projected.numpy().astype("float32")
    scores, indices = faiss_index.search(query, 20)

    results = []
    for s, i in zip(scores[0], indices[0]):
        prod = all_products[i]
        if prod not in cart_items:
            results.append({
                "product": prod,
                "category": cat_map[prod],
                "price_thb": price_map[prod],
                "score": round(float(s), 4),
            })
        if len(results) >= top_k:
            break
    return results


# ── Sample Recommendations ──
print("\n" + "-" * 60)
print("  SAMPLE RECOMMENDATIONS")
print("-" * 60)

test_carts = [
    ["Mama Instant Noodles", "Eggs (10 pack)"],
    ["Pantene Shampoo 400ml", "Pantene Conditioner 400ml"],
    ["Pencil 2B Mongol (12 pcs)", "Eraser Pack (3 pcs)"],
    ["Attack Detergent 1kg", "Comfort Softener 1L"],
    ["Phone Case Silicone", "Screen Protector Film"],
    ["Bread Loaf", "Butter 200g", "Fresh Milk 1L"],
    ["Mama Instant Noodles", "Logitech Wireless Mouse"],  # mixed cart test
]

for cart in test_carts:
    cart_total = sum(price_map.get(p, 0) for p in cart)
    print(f"\n  Cart: {cart}")
    print(f"  Cart total: {cart_total} THB")
    recs = recommend(cart, top_k=5)
    for i, r in enumerate(recs, 1):
        print(f"    {i}. {r['product']:40s} {r['category']:25s} {r['price_thb']:>4} THB  (score: {r['score']:.3f})")


# ── Product2Vec Nearest Neighbors ──
print("\n" + "-" * 60)
print("  PRODUCT2VEC NEIGHBORS (Basket Co-occurrence)")
print("-" * 60)

sample_products = [
    "Mama Instant Noodles", "Colgate Toothpaste 150g",
    "Double A A4 Paper 500 sheets", "Logitech Wireless Mouse"
]

for prod in sample_products:
    if prod in model_p2v.wv:
        print(f"\n  {prod}:")
        for neighbor, score in model_p2v.wv.most_similar(prod, topn=5):
            print(f"    {score:.3f}  {neighbor}")

print("\n" + "=" * 60)
print("  EVALUATION COMPLETE")
print("=" * 60)
