"""
Complete Training Pipeline
Run: python scripts/01_train_pipeline.py

Steps:
  1. Load dataset
  2. Data preprocessing (product descriptions for unbiased text embeddings)
  3. Train Product2Vec on baskets
  4. Generate text embeddings + build FAISS (using descriptions, not names)
  5. Prepare training pairs + feature engineering
  6. Time-based train/val/test split
  7. Build PyTorch datasets
  8. Train Two-Tower model with dual loss
  9. Evaluate on test set
  10. Save everything
"""

import os
import sys
import json
import random
import pickle
import warnings
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # Fix OpenMP conflict between PyTorch and FAISS on Windows
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ── Rich console for pretty output ──
try:
    from rich.console import Console
    from rich.table import Table as RichTable
    from rich.panel import Panel
    from rich.progress import track
    from rich import print as rprint
    console = Console()
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    class console:
        @staticmethod
        def print(*a, **k): print(*a)
        @staticmethod
        def rule(t=""): print(f"\n{'='*60}\n  {t}\n{'='*60}")

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "retail_recommendation_dataset_v3.xlsx")
MODEL_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(MODEL_DIR, exist_ok=True)


def step_banner(num, title):
    if HAS_RICH:
        console.rule(f"[bold cyan]Step {num}: {title}[/]")
    else:
        console.rule(f"Step {num}: {title}")


# ═══════════════════════════════════════════════════
# STEP 1: LOAD DATA
# ═══════════════════════════════════════════════════
step_banner(1, "Load Dataset")

# Check for v4 (large CSV) first, then fall back to v3 (xlsx)
V4_BASKETS = os.path.join(BASE_DIR, "data", "baskets_v4.csv")
V4_TRAINING = os.path.join(BASE_DIR, "data", "training_pairs_v4.csv")
V4_REF = os.path.join(BASE_DIR, "data", "reference_data_v4.xlsx")

if os.path.exists(V4_BASKETS) and os.path.exists(V4_TRAINING):
    print("  Found v4 dataset (large CSV files)")
    df_baskets = pd.read_csv(V4_BASKETS)
    df_train_raw = pd.read_csv(V4_TRAINING)
    if os.path.exists(V4_REF):
        df_catalog = pd.read_excel(V4_REF, sheet_name="Product_Catalog")
    else:
        df_catalog = pd.read_excel(DATA_PATH, sheet_name="Product_Catalog")
else:
    print("  Using v3 dataset (xlsx)")
    print("  Tip: Run 'python scripts/05_generate_large_dataset.py' for 100K baskets")
    df_baskets = pd.read_excel(DATA_PATH, sheet_name="Baskets")
    df_train_raw = pd.read_excel(DATA_PATH, sheet_name="Basket_Completion_Training")
    df_catalog = pd.read_excel(DATA_PATH, sheet_name="Product_Catalog")

price_map = dict(zip(df_catalog["product_name"], df_catalog["unit_price_thb"]))
cat_map = dict(zip(df_catalog["product_name"], df_catalog["category"]))
all_products = sorted(df_catalog["product_name"].tolist())
all_categories = sorted(df_catalog["category"].unique().tolist())
prod_to_idx = {p: i for i, p in enumerate(all_products)}
idx_to_prod = {i: p for p, i in prod_to_idx.items()}
cat_to_idx = {c: i for i, c in enumerate(all_categories)}

print(f"  Baskets:    {len(df_baskets):,}")
print(f"  Training:   {len(df_train_raw):,}")
print(f"  Products:   {len(all_products)}")
print(f"  Categories: {len(all_categories)}")


# ═══════════════════════════════════════════════════
# STEP 2: DATA PREPROCESSING
# ═══════════════════════════════════════════════════
step_banner(2, "Data Preprocessing (Product Descriptions)")

DESC_PATH = os.path.join(BASE_DIR, "data", "product_catalog_with_descriptions.xlsx")

if os.path.exists(DESC_PATH):
    df_desc = pd.read_excel(DESC_PATH)
    desc_map = dict(zip(df_desc["product_name"], df_desc["description"]))
    brand_map = dict(zip(df_desc["product_name"], df_desc["brand"]))
    subcat_map = dict(zip(df_desc["product_name"], df_desc["subcategory"]))
    print(f"  Loaded {len(desc_map)} product descriptions")
    print(f"  Avg description length: {sum(len(v) for v in desc_map.values()) // len(desc_map)} chars")
    print(f"  Subcategories: {len(set(subcat_map.values()))}")
    print()
    print("  WHY: Text embeddings use functional descriptions, not product names.")
    print("  This removes name bias (e.g., 'Mama Noodles' won't cluster near 'Spaghetti'")
    print("  just because both contain noodle-related words).")
    print("  Instead, descriptions explain WHAT the product is and HOW it's used,")
    print("  so the sentence transformer places them by function and shopping context.")
    print()
    print("  Sample:")
    for name in list(desc_map.keys())[:2]:
        print(f"    {name}:")
        print(f"    '{desc_map[name][:100]}...'")
else:
    desc_map = {}
    brand_map = {}
    subcat_map = {}
    print("  WARNING: product_catalog_with_descriptions.xlsx not found!")
    print("  Run: python scripts/04_generate_product_descriptions.py")
    print("  Falling back to product names (name bias will affect text embeddings)")

# Validate: every product in catalog should have a description
missing = [p for p in all_products if p not in desc_map]
if missing:
    print(f"\n  WARNING: {len(missing)} products missing descriptions:")
    for m in missing[:5]:
        print(f"    - {m}")
    print("  These will use basic name+category fallback for text embedding.")
else:
    print(f"\n  All {len(all_products)} products have descriptions.")


# ═══════════════════════════════════════════════════
# STEP 3: TRAIN PRODUCT2VEC
# ═══════════════════════════════════════════════════
step_banner(3, "Train Product2Vec")

from gensim.models import Word2Vec

basket_sentences = []
for _, row in df_baskets.iterrows():
    products = json.loads(row["all_products"])
    if len(products) >= 2:
        random.shuffle(products)
        basket_sentences.append(products)

print(f"  Training on {len(basket_sentences)} baskets...")

model_p2v = Word2Vec(
    sentences=basket_sentences,
    vector_size=64,
    window=10,
    min_count=3,
    sg=1,
    negative=10,
    epochs=30,
    seed=42,
    workers=4,
)

p2v_path = os.path.join(MODEL_DIR, "product2vec.model")
model_p2v.save(p2v_path)
print(f"  Saved: {p2v_path}")

# Verify
print("\n  Top 5 similar to 'Mama Instant Noodles':")
for prod, score in model_p2v.wv.most_similar("Mama Instant Noodles", topn=5):
    print(f"    {score:.3f}  {prod}")

# Build P2V matrix
p2v_matrix = np.zeros((len(all_products), 64), dtype=np.float32)
for prod, idx in prod_to_idx.items():
    if prod in model_p2v.wv:
        p2v_matrix[idx] = model_p2v.wv[prod]
    else:
        p2v_matrix[idx] = np.random.randn(64).astype(np.float32) * 0.1

print(f"  P2V matrix: {p2v_matrix.shape}")


# ═══════════════════════════════════════════════════
# STEP 3: TEXT EMBEDDINGS + FAISS
# ═══════════════════════════════════════════════════
step_banner(4, "Text Embeddings + FAISS Index (Description-Based)")

from sentence_transformers import SentenceTransformer
import faiss

print("  Loading sentence transformer...")
embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

# Load rich product descriptions (no name bias)
DESC_PATH = os.path.join(BASE_DIR, "data", "product_catalog_with_descriptions.xlsx")
if os.path.exists(DESC_PATH):
    df_desc = pd.read_excel(DESC_PATH)
    desc_map = dict(zip(df_desc["product_name"], df_desc["description"]))
    print(f"  Loaded {len(desc_map)} product descriptions")
    print("  Using FUNCTIONAL descriptions (no name bias)")
else:
    desc_map = {}
    print("  WARNING: product_catalog_with_descriptions.xlsx not found")
    print("  Run: python scripts/04_generate_product_descriptions.py")
    print("  Falling back to product names (not recommended)")

product_texts = []
for _, row in df_catalog.iterrows():
    name = row["product_name"]
    if name in desc_map:
        # Use rich functional description - this is what FAISS searches
        text = desc_map[name]
    else:
        # Fallback: basic product info
        text = (f"{name} | {row['category']} | "
                f"{row['price_tier']} | price {row['unit_price_thb']} THB")
    product_texts.append(text)

print("  Generating 384-dim text embeddings from descriptions...")
text_embeddings = embedder.encode(product_texts, normalize_embeddings=True)
np.save(os.path.join(MODEL_DIR, "text_embeddings.npy"), text_embeddings)
print(f"  Text embeddings: {text_embeddings.shape}")

print("  Building FAISS index...")
faiss_index = faiss.IndexFlatIP(384)
faiss_index.add(text_embeddings.astype("float32"))
faiss.write_index(faiss_index, os.path.join(MODEL_DIR, "product_text_index.faiss"))
print(f"  FAISS index: {faiss_index.ntotal} products")


# ═══════════════════════════════════════════════════
# STEP 4: PREPARE TRAINING PAIRS
# ═══════════════════════════════════════════════════
step_banner(5, "Prepare Training Pairs + Features")

df_train_raw["cart_items_list"] = df_train_raw["cart_items"].apply(json.loads)
df_train_raw["cart_categories_list"] = df_train_raw["cart_categories"].apply(json.loads)
df_train_raw["target_idx"] = df_train_raw["recommended_product"].map(prod_to_idx)

def build_cart_features(row):
    cart = row["cart_items_list"]
    cart_prices = [price_map.get(p, 0) for p in cart]
    return [
        len(cart),
        np.mean(cart_prices) if cart_prices else 0,
        sum(cart_prices),
        len(set(cat_map.get(p, "") for p in cart)),
    ]

cart_features = np.array(
    df_train_raw.apply(build_cart_features, axis=1).tolist(),
    dtype=np.float32)
print(f"  Cart features: {cart_features.shape}")
print(f"  Positive samples: {(df_train_raw['label']==1).sum():,}")
print(f"  Negative samples: {(df_train_raw['label']==0).sum():,}")


# ═══════════════════════════════════════════════════
# STEP 5: TIME-BASED SPLIT
# ═══════════════════════════════════════════════════
step_banner(6, "Train / Validation / Test Split (Time-Based)")

txn_dates = df_baskets.set_index("transaction_id")["transaction_datetime"]
df_train_raw["txn_date"] = df_train_raw["transaction_id"].map(txn_dates)

mask_neg = df_train_raw["transaction_id"] == "NEGATIVE"
df_train_raw.loc[mask_neg, "txn_date"] = pd.to_datetime(
    np.random.choice(pd.date_range("2024-01-01", "2025-06-30"), size=mask_neg.sum()))
df_train_raw["txn_date"] = pd.to_datetime(df_train_raw["txn_date"])

train_end = "2025-03-31"
val_end = "2025-05-31"

train_mask = df_train_raw["txn_date"] <= train_end
val_mask = (df_train_raw["txn_date"] > train_end) & (df_train_raw["txn_date"] <= val_end)
test_mask = df_train_raw["txn_date"] > val_end

print(f"  Train: {train_mask.sum():>6,}  (Jan 2024 - Mar 2025)")
print(f"  Val:   {val_mask.sum():>6,}  (Apr - May 2025)")
print(f"  Test:  {test_mask.sum():>6,}  (Jun 2025)")


# ═══════════════════════════════════════════════════
# STEP 6: BUILD PYTORCH DATASETS
# ═══════════════════════════════════════════════════
step_banner(7, "Build PyTorch Datasets")

import torch
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from dataset import BasketDataset, create_loaders

train_ds = BasketDataset(df_train_raw[train_mask], cart_features[train_mask.values],
    text_embeddings, prod_to_idx, cat_to_idx, cat_map, price_map)
val_ds = BasketDataset(df_train_raw[val_mask], cart_features[val_mask.values],
    text_embeddings, prod_to_idx, cat_to_idx, cat_map, price_map)
test_ds = BasketDataset(df_train_raw[test_mask], cart_features[test_mask.values],
    text_embeddings, prod_to_idx, cat_to_idx, cat_map, price_map)

train_loader, val_loader, test_loader = create_loaders(train_ds, val_ds, test_ds, batch_size=256)

print(f"  Train batches: {len(train_loader)}")
print(f"  Val batches:   {len(val_loader)}")
print(f"  Test batches:  {len(test_loader)}")


# ═══════════════════════════════════════════════════
# STEP 7: TRAIN THE MODEL
# ═══════════════════════════════════════════════════
step_banner(8, "Train Two-Tower Model")

from model import BasketCompletionModel, compute_loss
from sklearn.metrics import roc_auc_score

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"  Device: {device}")

model = BasketCompletionModel(
    pretrained_p2v=p2v_matrix,
    n_categories=len(all_categories),
    text_embed_dim=384,
    cat_dim=8,
    hidden=128,
    tower_out=64,
).to(device)

n_params = sum(p.numel() for p in model.parameters())
print(f"  Parameters: {n_params:,}")

optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-5)
scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
    optimizer, mode="max", patience=3, factor=0.5)

best_val_auc = 0
patience_counter = 0
max_patience = 7
train_history = []

print("\n  Training...\n")
print(f"  {'Epoch':>5} | {'Loss':>8} | {'CLS Loss':>8} | {'Proj Loss':>9} | {'Val AUC':>8} | {'LR':>10} | Status")
print(f"  {'-'*5} | {'-'*8} | {'-'*8} | {'-'*9} | {'-'*8} | {'-'*10} | {'-'*15}")

for epoch in range(50):
    # Train
    model.train()
    epoch_loss, epoch_cls, epoch_proj, n_batches = 0, 0, 0, 0

    for batch in train_loader:
        batch = [b.to(device) for b in batch]
        carts_p, carts_c, feats, tgt_p, tgt_c, tgt_price, tgt_text, labels = batch

        score, projected = model(carts_p, carts_c, feats, tgt_p, tgt_c, tgt_price)
        loss, cls_l, proj_l = compute_loss(score, projected, labels, tgt_text)

        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()

        epoch_loss += loss.item()
        epoch_cls += cls_l.item()
        epoch_proj += proj_l.item()
        n_batches += 1

    # Validate
    model.eval()
    val_scores, val_labels = [], []
    with torch.no_grad():
        for batch in val_loader:
            batch = [b.to(device) for b in batch]
            carts_p, carts_c, feats, tgt_p, tgt_c, tgt_price, tgt_text, labels = batch
            score, _ = model(carts_p, carts_c, feats, tgt_p, tgt_c, tgt_price)
            val_scores.extend(score.cpu().numpy())
            val_labels.extend(labels.cpu().numpy())

    val_auc = roc_auc_score(val_labels, val_scores)
    scheduler.step(val_auc)
    lr = optimizer.param_groups[0]["lr"]

    avg_loss = epoch_loss / n_batches
    avg_cls = epoch_cls / n_batches
    avg_proj = epoch_proj / n_batches

    status = ""
    if val_auc > best_val_auc:
        best_val_auc = val_auc
        patience_counter = 0
        torch.save(model.state_dict(), os.path.join(MODEL_DIR, "best_model.pt"))
        status = "* BEST *"
    else:
        patience_counter += 1

    print(f"  {epoch+1:>5} | {avg_loss:>8.4f} | {avg_cls:>8.4f} | {avg_proj:>9.4f} | {val_auc:>8.4f} | {lr:>10.6f} | {status}")

    train_history.append({
        "epoch": epoch + 1, "loss": avg_loss, "cls_loss": avg_cls,
        "proj_loss": avg_proj, "val_auc": val_auc, "lr": lr})

    if patience_counter >= max_patience:
        print(f"\n  Early stopping at epoch {epoch+1}")
        break

# Load best
model.load_state_dict(torch.load(os.path.join(MODEL_DIR, "best_model.pt"), weights_only=True))
print(f"\n  Best validation AUC: {best_val_auc:.4f}")


# ═══════════════════════════════════════════════════
# STEP 8: EVALUATE ON TEST SET
# ═══════════════════════════════════════════════════
step_banner(9, "Evaluate on Test Set")

model.eval()
test_scores, test_labels = [], []
with torch.no_grad():
    for batch in test_loader:
        batch = [b.to(device) for b in batch]
        carts_p, carts_c, feats, tgt_p, tgt_c, tgt_price, tgt_text, labels = batch
        score, _ = model(carts_p, carts_c, feats, tgt_p, tgt_c, tgt_price)
        test_scores.extend(score.cpu().numpy())
        test_labels.extend(labels.cpu().numpy())

test_auc = roc_auc_score(test_labels, test_scores)
print(f"  Test AUC-ROC: {test_auc:.4f}")

# Per-basket Precision@K / Recall@K
from collections import defaultdict

df_test = df_train_raw[test_mask].reset_index(drop=True)
cart_groups = defaultdict(list)
for i, (s, l) in enumerate(zip(test_scores, test_labels)):
    cart_key = df_test.iloc[i]["cart_items"]
    cart_groups[cart_key].append((s, l))

for k in [3, 5, 10]:
    precs, recs = [], []
    for cart, items in cart_groups.items():
        items.sort(key=lambda x: -x[0])
        top_k = items[:k]
        n_rel = sum(1 for _, l in top_k if l == 1)
        total_rel = sum(1 for _, l in items if l == 1)
        if total_rel > 0:
            precs.append(n_rel / k)
            recs.append(n_rel / total_rel)
    print(f"  Precision@{k:>2}: {np.mean(precs):.4f}   Recall@{k:>2}: {np.mean(recs):.4f}")


# ═══════════════════════════════════════════════════
# STEP 9: SAVE EVERYTHING
# ═══════════════════════════════════════════════════
step_banner(10, "Save All Artifacts")

lookups = {
    "all_products": all_products,
    "all_categories": all_categories,
    "prod_to_idx": prod_to_idx,
    "idx_to_prod": idx_to_prod,
    "cat_to_idx": cat_to_idx,
    "cat_map": cat_map,
    "price_map": price_map,
    "product_texts": product_texts,
    "train_history": train_history,
    "test_auc": test_auc,
    "best_val_auc": best_val_auc,
}
with open(os.path.join(MODEL_DIR, "lookups.pkl"), "wb") as f:
    pickle.dump(lookups, f)

print(f"  models/best_model.pt")
print(f"  models/product2vec.model")
print(f"  models/text_embeddings.npy")
print(f"  models/product_text_index.faiss")
print(f"  models/lookups.pkl")

print(f"\n  All done! Best AUC: {best_val_auc:.4f}")
print(f"  Run 'python scripts/02_evaluate.py' for detailed evaluation")
print(f"  Run 'python app/demo_app.py' for interactive demo")
