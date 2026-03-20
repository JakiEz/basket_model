"""
Push Model Predictions to Hot Storage (Supabase)
Run: python scripts/06_push_to_hot_storage.py

This script:
  1. Loads the trained model + artifacts
  2. For each product, creates a single-item cart
  3. Runs inference (Cart Tower → Projection → FAISS)
  4. Merges co-occurrence/confidence scores from training_pairs
  5. Assigns tier (upsell/cross_sell/complementary/impulse/bundle)
  6. Upserts results into recommendation_cache table
"""

import os
import sys
import pickle
import json
from datetime import datetime, timedelta

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import numpy as np
import torch
import torch.nn.functional as F
import faiss

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

from model import BasketCompletionModel
from dotenv import load_dotenv
from supabase import create_client

load_dotenv(os.path.join(BASE_DIR, ".env"))

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing Supabase credentials in .env file")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── Load model artifacts ──
print("Loading model artifacts...")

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

print(f"  Products: {len(all_products)}")
print(f"  FAISS index: {faiss_index.ntotal}")

# ── Load co-occurrence scores from cold storage ──
print("\nFetching training_pairs from cold storage...")
co_scores = {}
try:
    response = supabase.table("training_pairs").select(
        "cart_items,recommended_product,co_occurrence_score,confidence_score"
    ).eq("label", True).execute()

    for row in response.data:
        cart_items = row["cart_items"]
        if isinstance(cart_items, str):
            cart_items = json.loads(cart_items)
        for item in cart_items:
            key = (item, row["recommended_product"])
            co_scores[key] = {
                "co_occurrence_score": row.get("co_occurrence_score", 0),
                "confidence_score": row.get("confidence_score", 0),
            }
    print(f"  Loaded {len(co_scores)} co-occurrence pairs")
except Exception as e:
    print(f"  Warning: Could not fetch training_pairs: {e}")
    print("  Continuing without co-occurrence scores...")


def assign_tier(source_product, rec_product):
    """Assign recommendation tier based on category and price relationships."""
    src_cat = cat_map.get(source_product, "")
    rec_cat = cat_map.get(rec_product, "")
    src_price = price_map.get(source_product, 0)
    rec_price = price_map.get(rec_product, 0)

    if src_cat == rec_cat and rec_price > src_price * 1.3:
        return "upsell"
    elif src_cat == rec_cat:
        return "complementary"
    elif rec_price <= 50:
        return "impulse"
    elif src_cat != rec_cat:
        return "cross_sell"
    else:
        return "bundle"


def run_inference_for_cart(cart_items):
    """Run the model inference for a given cart, return top recommendations."""
    valid_cart = [p for p in cart_items if p in prod_to_idx]
    if not valid_cart:
        return []

    cart_ids = torch.tensor([[prod_to_idx[p] for p in valid_cart]])
    cart_cats = torch.tensor([[cat_to_idx[cat_map[p]] for p in valid_cart]])
    prices = [price_map[p] for p in valid_cart]
    cart_feats = torch.tensor([[
        len(valid_cart),
        np.mean(prices),
        sum(prices),
        len(set(cat_map[p] for p in valid_cart)),
    ]]).float()

    with torch.no_grad():
        cart_p = model.prod_embed(cart_ids)
        cart_pooled = cart_p.mean(dim=1)
        cart_c = model.cat_embed(cart_cats).mean(dim=1)
        cart_in = torch.cat([cart_pooled, cart_c, cart_feats], dim=1)
        cart_vec = model.cart_tower(cart_in)
        projected = model.projection(cart_vec)
        projected = F.normalize(projected, dim=1)

    query = projected.numpy().astype("float32")
    scores, indices = faiss_index.search(query, 20)

    recs = []
    for s, i in zip(scores[0], indices[0]):
        if i < len(all_products):
            prod = all_products[i]
            if prod not in valid_cart:
                recs.append({"product": prod, "score": float(s)})
        if len(recs) >= 10:
            break

    return recs


# ── Generate recommendations for every product ──
MODEL_VERSION = datetime.now().strftime("%Y-%m-%d_v1")
EXPIRES_AT = (datetime.now() + timedelta(days=7)).isoformat()
BATCH_SIZE = 50

print(f"\nGenerating recommendations for {len(all_products)} products...")
print(f"  Model version: {MODEL_VERSION}")
print(f"  Expires at: {EXPIRES_AT}")

all_rows = []

for i, source_product in enumerate(all_products):
    recs = run_inference_for_cart([source_product])

    for rec in recs:
        rec_product = rec["product"]
        key = (source_product, rec_product)
        co_data = co_scores.get(key, {})

        row = {
            "source_product": source_product,
            "source_category": cat_map.get(source_product, ""),
            "recommended_product": rec_product,
            "recommended_category": cat_map.get(rec_product, ""),
            "recommended_price_thb": price_map.get(rec_product, 0),
            "model_score": round(rec["score"], 6),
            "co_occurrence_score": co_data.get("co_occurrence_score"),
            "confidence_score": co_data.get("confidence_score"),
            "tier": assign_tier(source_product, rec_product),
            "hour_bucket": None,  # NULL = valid for all hours
            "model_version": MODEL_VERSION,
            "expires_at": EXPIRES_AT,
        }
        all_rows.append(row)

    if (i + 1) % 20 == 0:
        print(f"  Processed {i + 1}/{len(all_products)} products ({len(all_rows)} recommendations)")

print(f"\nTotal recommendations: {len(all_rows)}")

# ── Push to Supabase ──
print(f"\nUpserting to recommendation_cache in batches of {BATCH_SIZE}...")

success_count = 0
error_count = 0

for i in range(0, len(all_rows), BATCH_SIZE):
    batch = all_rows[i:i + BATCH_SIZE]
    try:
        supabase.table("recommendation_cache").upsert(
            batch,
            on_conflict="source_product,recommended_product,hour_bucket"
        ).execute()
        success_count += len(batch)
    except Exception as e:
        error_count += len(batch)
        print(f"  Error at batch {i // BATCH_SIZE}: {e}")

print(f"\nDone!")
print(f"  Upserted: {success_count}")
print(f"  Errors:   {error_count}")
print(f"\n  recEngine.py is now ready to serve from recommendation_cache")
