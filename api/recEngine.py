import os
import sys
import time
import pickle
from typing import Optional, List
from datetime import datetime

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import numpy as np
import torch
import torch.nn.functional as F
import faiss

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client
from dotenv import load_dotenv

# ── Paths ──
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

from model import BasketCompletionModel

# ── Load environment variables ──
load_dotenv(os.path.join(BASE_DIR, ".env"))

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing Supabase credentials in .env file")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── Load model artifacts (once at startup) ──
print("Loading model artifacts...")
start = time.time()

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

print(f"Model loaded in {time.time() - start:.1f}s  ({len(all_products)} products, FAISS: {faiss_index.ntotal})")

# ── Load product IDs from Supabase (for transaction FK) ──
print("Loading product IDs from Supabase...")
product_id_map = {}
try:
    resp = supabase.table("products").select("id,product_name").execute()
    product_id_map = {row["product_name"]: row["id"] for row in resp.data}
    print(f"  Mapped {len(product_id_map)} product IDs")
except Exception as e:
    print(f"  Warning: Could not load product IDs: {e}")

# ── FastAPI app ──
app = FastAPI(title="POS AI Recommendation Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def assign_tier(source_items, rec_product):
    """Assign recommendation tier based on category and price relationships."""
    rec_cat = cat_map.get(rec_product, "")
    rec_price = price_map.get(rec_product, 0)
    cart_cats = set(cat_map.get(p, "") for p in source_items)
    cart_avg_price = np.mean([price_map.get(p, 0) for p in source_items])

    if rec_cat in cart_cats and rec_price > cart_avg_price * 1.3:
        return "upsell"
    elif rec_cat in cart_cats:
        return "complementary"
    elif rec_price <= 50:
        return "impulse"
    else:
        return "cross_sell"


def run_inference(cart_items):
    """Run the two-tower model on the full basket. Returns ranked recommendations."""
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
        # Average pooling at inference (no target for attention)
        cart_p = model.prod_embed(cart_ids)
        cart_pooled = cart_p.mean(dim=1)
        cart_c = model.cat_embed(cart_cats).mean(dim=1)
        cart_in = torch.cat([cart_pooled, cart_c, cart_feats], dim=1)
        cart_vec = model.cart_tower(cart_in)
        projected = model.projection(cart_vec)
        projected = F.normalize(projected, dim=1)

    # FAISS search
    query = projected.numpy().astype("float32")
    scores, indices = faiss_index.search(query, 20)

    recs = []
    for s, i in zip(scores[0], indices[0]):
        if i < len(all_products):
            prod = all_products[i]
            if prod not in valid_cart:
                recs.append({
                    "product_name": prod,
                    "category": cat_map.get(prod, ""),
                    "price_thb": price_map.get(prod, 0),
                    "score": round(float(s), 4),
                    "tier": assign_tier(valid_cart, prod),
                })
        if len(recs) >= 10:
            break

    return recs


@app.get("/health")
def health_check():
    """Simple health check endpoint."""
    return {"status": "healthy", "products_loaded": len(all_products)}


@app.get("/recommend")
def get_recommendations(
    basket: str = Query(..., description="Comma-separated product names"),
    hour: int = Query(..., description="Hour of the day (0-23)"),
    customer_id: str = Query(None, description="Optional loyalty ID"),
    top_k: int = Query(3, description="Number of recommendations to return"),
):
    """
    Real-time basket-aware inference using the two-tower model.
    Full pipeline: Product2Vec → Cart Tower → Projection → FAISS search.
    """
    items = [item.strip() for item in basket.split(",")]

    # Validate products
    valid = [p for p in items if p in prod_to_idx]
    invalid = [p for p in items if p not in prod_to_idx]

    if not valid:
        raise HTTPException(status_code=400, detail=f"No valid products found. Invalid: {invalid}")

    start = time.time()
    recs = run_inference(valid)
    inference_ms = round((time.time() - start) * 1000, 1)

    return {
        "basket_analyzed": valid,
        "invalid_items": invalid if invalid else None,
        "context": {"hour": hour, "customer_id": customer_id},
        "recommendations": recs[:top_k],
        "inference_ms": inference_ms,
    }


class TransactionRequest(BaseModel):
    transaction_id: str
    customer_id: Optional[str] = None
    cart_items: List[str]
    quantities: Optional[List[int]] = None
    hour_of_day: int
    day_of_week: str
    is_weekend: bool = False


@app.post("/transaction")
def log_transaction(req: TransactionRequest):
    """
    Receives basket data from the POS front end.
    Saves to cold storage (transactions + baskets) for future retraining.
    """
    # Validate products
    valid_items = [p for p in req.cart_items if p in prod_to_idx]
    if not valid_items:
        raise HTTPException(status_code=400, detail="No valid products in cart")

    quantities = req.quantities or [1] * len(req.cart_items)
    cart_categories = list(set(cat_map.get(p, "") for p in valid_items))
    cart_prices = [price_map.get(p, 0) for p in valid_items]
    basket_total = sum(p * q for p, q in zip(cart_prices, quantities))

    now = datetime.now().isoformat()

    # 1. Save each item to transactions table
    transaction_rows = []
    for i, item in enumerate(req.cart_items):
        qty = quantities[i] if i < len(quantities) else 1
        unit_price = price_map.get(item, 0)
        transaction_rows.append({
            "transaction_id": req.transaction_id,
            "customer_id": req.customer_id,
            "transaction_datetime": now,
            "day_of_week": req.day_of_week,
            "is_weekend": req.is_weekend,
            "hour_of_day": req.hour_of_day,
            "product_id": product_id_map.get(item),
            "product_name": item,
            "product_category": cat_map.get(item, ""),
            "unit_price_thb": unit_price,
            "quantity": qty,
            "line_total_thb": unit_price * qty,
            "basket_size": len(req.cart_items),
            "basket_total_thb": basket_total,
        })

    # 2. Save basket summary to baskets table
    basket_row = {
        "transaction_id": req.transaction_id,
        "customer_id": req.customer_id,
        "transaction_datetime": now,
        "day_of_week": req.day_of_week,
        "is_weekend": req.is_weekend,
        "hour_of_day": req.hour_of_day,
        "num_items": len(req.cart_items),
        "num_categories": len(cart_categories),
        "basket_total_thb": basket_total,
        "all_products": req.cart_items,
        "all_categories": cart_categories,
    }

    try:
        supabase.table("transactions").insert(transaction_rows).execute()
        supabase.table("baskets").insert(basket_row).execute()
        return {
            "status": "Transaction saved",
            "transaction_id": req.transaction_id,
            "items_saved": len(transaction_rows),
            "basket_total_thb": basket_total,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class FeedbackRequest(BaseModel):
    transaction_id: str
    customer_id: Optional[str] = None
    cart_items: List[str]
    product_name: str
    score: Optional[float] = None
    tier: Optional[str] = None
    was_purchased: bool
    hour_of_day: Optional[int] = None
    day_of_week: Optional[str] = None


@app.post("/feedback")
def log_feedback(req: FeedbackRequest):
    """Logs recommendation outcomes to cold storage for retraining."""
    data = {
        "transaction_id": req.transaction_id,
        "customer_id": req.customer_id,
        "cart_items": req.cart_items,
        "recommended_product": req.product_name,
        "score": req.score,
        "tier": req.tier,
        "was_purchased": req.was_purchased,
        "hour_of_day": req.hour_of_day,
        "day_of_week": req.day_of_week,
    }
    try:
        supabase.table("recommendation_feedback").insert(data).execute()
        return {"status": "Feedback logged"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
