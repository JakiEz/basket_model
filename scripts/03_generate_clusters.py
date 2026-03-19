"""
Generate cluster data from both embedding spaces for visualization.
Run after training: python scripts/03_generate_clusters.py
"""

import os
import sys
import json
import pickle
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # Fix OpenMP conflict between PyTorch and FAISS on Windows
import numpy as np
import torch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")

sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from model import BasketCompletionModel

print("Loading artifacts...")
with open(os.path.join(MODEL_DIR, "lookups.pkl"), "rb") as f:
    L = pickle.load(f)

all_products = L["all_products"]
prod_to_idx = L["prod_to_idx"]
cat_to_idx = L["cat_to_idx"]
cat_map = L["cat_map"]
price_map = L["price_map"]
all_categories = L["all_categories"]

text_embeddings = np.load(os.path.join(MODEL_DIR, "text_embeddings.npy"))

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

print("Generating embeddings from each space...")

# Space 1: Product2Vec (raw, 64-dim)
p2v_vecs = p2v_matrix.copy()

# Space 2: Target Tower output (64-dim, learned)
target_tower_vecs = []
with torch.no_grad():
    for prod in all_products:
        pid = torch.tensor([[prod_to_idx[prod]]])
        cid = torch.tensor([[cat_to_idx[cat_map[prod]]]])
        price = torch.tensor([[float(price_map[prod])]])

        tgt_p = model.prod_embed(pid).squeeze(1)
        tgt_c = model.cat_embed(cid).squeeze(1)
        tgt_in = torch.cat([tgt_p, tgt_c, price], dim=1)
        tgt_vec = model.target_tower(tgt_in)
        target_tower_vecs.append(tgt_vec.numpy()[0])

target_tower_vecs = np.array(target_tower_vecs)

# Space 3: Text embeddings (384-dim, from sentence transformer)
text_vecs = text_embeddings.copy()

# Space 4: Projected text space (384-dim, from projection layer)
projected_vecs = []
with torch.no_grad():
    for i, prod in enumerate(all_products):
        pid = torch.tensor([[prod_to_idx[prod]]])
        cid = torch.tensor([[cat_to_idx[cat_map[prod]]]])
        price = torch.tensor([[float(price_map[prod])]])

        tgt_p = model.prod_embed(pid).squeeze(1)
        tgt_c = model.cat_embed(cid).squeeze(1)
        tgt_in = torch.cat([tgt_p, tgt_c, price], dim=1)
        tgt_vec = model.target_tower(tgt_in)

        # Use target tower output as a pseudo cart vector
        proj = model.projection(tgt_vec)
        proj = torch.nn.functional.normalize(proj, dim=1)
        projected_vecs.append(proj.numpy()[0])

projected_vecs = np.array(projected_vecs)

# Reduce all to 2D and 3D with t-SNE
from sklearn.manifold import TSNE

spaces = {
    "product2vec": p2v_vecs,
    "target_tower": target_tower_vecs,
    "text_embedding": text_vecs,
    "projected": projected_vecs,
}

cluster_data = {
    "products": [],
    "spaces": {},
}

for prod in all_products:
    cluster_data["products"].append({
        "name": prod,
        "category": cat_map[prod],
        "price": int(price_map[prod]),
    })

for space_name, vecs in spaces.items():
    print(f"  t-SNE for {space_name} ({vecs.shape})...")

    tsne_2d = TSNE(n_components=2, perplexity=15, random_state=42, max_iter=1000)
    coords_2d = tsne_2d.fit_transform(vecs)

    tsne_3d = TSNE(n_components=3, perplexity=15, random_state=42, max_iter=1000)
    coords_3d = tsne_3d.fit_transform(vecs)

    cluster_data["spaces"][space_name] = {
        "coords_2d": coords_2d.tolist(),
        "coords_3d": coords_3d.tolist(),
    }

out_path = os.path.join(MODEL_DIR, "cluster_data.json")
with open(out_path, "w") as f:
    json.dump(cluster_data, f)

print(f"\nSaved: {out_path}")
print(f"  {len(all_products)} products x 4 spaces x 2D/3D")
print("Run 'python app/demo_app.py' and go to /clusters")
