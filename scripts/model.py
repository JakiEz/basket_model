"""
Two-Tower Basket Completion Model
- Product2Vec embeddings (64-dim, from basket co-occurrence)
- Cart Tower with attention pooling
- Target Tower for candidate products
- Scorer (training only)
- Projection layer (basket space 64-dim -> text space 384-dim)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class BasketCompletionModel(nn.Module):
    def __init__(self, pretrained_p2v, n_categories,
                 text_embed_dim=384, cat_dim=8,
                 hidden=128, tower_out=64):
        super().__init__()
        p2v_dim = pretrained_p2v.shape[1]

        self.prod_embed = nn.Embedding.from_pretrained(
            torch.FloatTensor(pretrained_p2v), freeze=False)
        self.cat_embed = nn.Embedding(n_categories, cat_dim)

        self.attn_query = nn.Linear(p2v_dim, 32)
        self.attn_key = nn.Linear(p2v_dim, 32)

        cart_in = p2v_dim + cat_dim + 4
        self.cart_tower = nn.Sequential(
            nn.Linear(cart_in, hidden), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(hidden, tower_out))

        tgt_in = p2v_dim + cat_dim + 1
        self.target_tower = nn.Sequential(
            nn.Linear(tgt_in, hidden), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(hidden, tower_out))

        self.scorer = nn.Sequential(
            nn.Linear(tower_out * 2, tower_out), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(tower_out, 1), nn.Sigmoid())

        self.projection = nn.Sequential(
            nn.Linear(tower_out, hidden), nn.ReLU(),
            nn.Linear(hidden, text_embed_dim))

    def attention_pool(self, cart_embeds, target_embed):
        Q = self.attn_query(target_embed).unsqueeze(1)
        K = self.attn_key(cart_embeds)
        scores = torch.bmm(Q, K.transpose(1, 2))
        weights = F.softmax(scores, dim=-1)
        pooled = torch.bmm(weights, cart_embeds)
        return pooled.squeeze(1)

    def forward(self, cart_prod_ids, cart_cat_ids, cart_feats,
                target_prod_id, target_cat_id, target_price,
                target_text_embed=None):
        cart_p = self.prod_embed(cart_prod_ids)
        tgt_p = self.prod_embed(target_prod_id).squeeze(1)

        cart_pooled = self.attention_pool(cart_p, tgt_p)
        cart_c = self.cat_embed(cart_cat_ids).mean(dim=1)
        tgt_c = self.cat_embed(target_cat_id).squeeze(1)

        cart_in = torch.cat([cart_pooled, cart_c, cart_feats], dim=1)
        cart_vec = self.cart_tower(cart_in)

        tgt_in = torch.cat([tgt_p, tgt_c, target_price], dim=1)
        tgt_vec = self.target_tower(tgt_in)

        combined = torch.cat([cart_vec, tgt_vec], dim=1)
        score = self.scorer(combined).squeeze(1)

        projected = self.projection(cart_vec)
        projected = F.normalize(projected, dim=1)

        return score, projected


def compute_loss(score, projected, label, target_text_embed,
                 cls_weight=1.0, proj_weight=0.5):
    cls_loss = F.binary_cross_entropy(score, label)
    pos_mask = label == 1
    if pos_mask.sum() > 0:
        cos_sim = F.cosine_similarity(
            projected[pos_mask], target_text_embed[pos_mask], dim=1)
        proj_loss = (1 - cos_sim).mean()
    else:
        proj_loss = torch.tensor(0.0)
    total = cls_weight * cls_loss + proj_weight * proj_loss
    return total, cls_loss, proj_loss
