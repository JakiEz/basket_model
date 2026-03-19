# Basket Completion Recommendation Model

A Two-Tower neural network that predicts what products a customer might want to add to their shopping cart, using Product2Vec (basket co-occurrence) for training and FAISS (text embeddings) for product discovery.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate the large dataset (100K baskets, 173 products, 10 categories)
python scripts/05_generate_large_dataset.py

# 3. Run the full training pipeline
python scripts/01_train_pipeline.py

# 4. Generate cluster visualization data
python scripts/03_generate_clusters.py

# 5. Launch the interactive demo app
python app/demo_app.py

# 6. Open in browser:
#    http://localhost:5000          (recommendation demo)
#    http://localhost:5000/clusters (embedding cluster explorer)
```

## Dataset Options

| Dataset | Products | Baskets | Training Pairs | Run |
|---------|----------|---------|----------------|-----|
| v3 (included) | 85 | 6,000 | 39K | Works out of the box |
| v4 (generate) | 173 | 100,000 | 443K | `python scripts/05_generate_large_dataset.py` |

The training pipeline auto-detects v4 CSV files. If not found, it falls back to v3 xlsx.

## Project Structure

```
basket_model/
├── data/
│   └── retail_recommendation_dataset_v3.xlsx   # THB dataset (85 products, 6000 baskets)
├── models/                                      # Saved after training
│   ├── product2vec.model                        # Gensim Word2Vec
│   ├── best_model.pt                            # PyTorch Two-Tower model
│   ├── text_embeddings.npy                      # 384-dim sentence transformer vectors
│   ├── product_text_index.faiss                 # FAISS index
│   └── lookups.pkl                              # Product/category mappings
├── scripts/
│   ├── model.py                                 # Model architecture (PyTorch)
│   ├── dataset.py                               # PyTorch Dataset + DataLoader
│   ├── 01_train_pipeline.py                     # Full training pipeline
│   └── 02_evaluate.py                           # Evaluation metrics
├── app/
│   ├── demo_app.py                              # Flask web app for interactive demo
│   └── templates/
│       └── index.html                           # Web UI
├── docs/                                        # Architecture reports (docx)
├── requirements.txt
└── README.md
```

## Pipeline Steps

| Step | Script | What It Does |
|------|--------|-------------|
| 1 | `01_train_pipeline.py` | Loads data → trains Product2Vec → generates text embeddings → builds FAISS → trains Two-Tower model → evaluates → saves everything |
| 2 | `02_evaluate.py` | Loads saved model, runs full evaluation with visualizations |
| 3 | `demo_app.py` | Interactive web app: pick products → see recommendations live |

## Architecture

- **Product2Vec**: 64-dim embeddings trained on basket co-occurrence (Gensim Word2Vec)
- **Cart Tower**: Attention pooling + Dense(76→128→64) with ReLU + Dropout
- **Target Tower**: Dense(73→128→64) with ReLU + Dropout
- **Scorer**: Dense(128→64→1) + Sigmoid (training only)
- **Projection**: Dense(64→128→384) maps basket space → text space for FAISS
- **FAISS**: 384-dim text embeddings from sentence transformer for product discovery

## Adding New Products

```python
from scripts.model import BasketCompletionModel
# Just add text embedding to FAISS - instantly searchable
python -c "
from sentence_transformers import SentenceTransformer
import faiss, numpy as np
embedder = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
index = faiss.read_index('models/product_text_index.faiss')
emb = embedder.encode(['Healthy Boy Soy Sauce 300ml | Food & Beverages | budget | price 25 THB'], normalize_embeddings=True)
index.add(emb.astype('float32'))
faiss.write_index(index, 'models/product_text_index.faiss')
"
```
