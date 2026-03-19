This directory stores trained model artifacts after running:
  python scripts/01_train_pipeline.py

Files generated:
  - best_model.pt              PyTorch model weights
  - product2vec.model          Gensim Word2Vec
  - text_embeddings.npy        384-dim sentence transformer vectors
  - product_text_index.faiss   FAISS index
  - lookups.pkl                Product/category mappings
  - training_history.png       Loss/AUC plots
