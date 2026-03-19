"""
PyTorch Dataset and DataLoader for basket completion training.
Handles variable-length carts via padding in collate_fn.
"""

import torch
from torch.utils.data import Dataset, DataLoader
from torch.nn.utils.rnn import pad_sequence
import numpy as np


class BasketDataset(Dataset):
    def __init__(self, df, cart_features, text_embeddings,
                 prod_to_idx, cat_to_idx, cat_map, price_map):
        self.df = df.reset_index(drop=True)
        self.cart_features = cart_features
        self.text_embeddings = text_embeddings
        self.prod_to_idx = prod_to_idx
        self.cat_to_idx = cat_to_idx
        self.cat_map = cat_map
        self.price_map = price_map

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        cart = row['cart_items_list']
        target = row['recommended_product']

        cart_prod_ids = torch.tensor(
            [self.prod_to_idx.get(p, 0) for p in cart], dtype=torch.long)
        cart_cat_ids = torch.tensor(
            [self.cat_to_idx.get(self.cat_map.get(p, ''), 0) for p in cart], dtype=torch.long)

        tgt_prod_id = torch.tensor(
            [self.prod_to_idx.get(target, 0)], dtype=torch.long)
        tgt_cat_id = torch.tensor(
            [self.cat_to_idx.get(self.cat_map.get(target, ''), 0)], dtype=torch.long)
        tgt_price = torch.tensor(
            [float(self.price_map.get(target, 0))], dtype=torch.float32)

        feats = torch.tensor(self.cart_features[idx], dtype=torch.float32)

        tgt_text = torch.tensor(
            self.text_embeddings[self.prod_to_idx.get(target, 0)], dtype=torch.float32)

        label = torch.tensor(float(row['label']), dtype=torch.float32)

        return (cart_prod_ids, cart_cat_ids, feats,
                tgt_prod_id, tgt_cat_id, tgt_price,
                tgt_text, label)


def collate_fn(batch):
    (carts_p, carts_c, feats, tgt_p, tgt_c,
     tgt_price, tgt_text, labels) = zip(*batch)

    carts_p = pad_sequence(carts_p, batch_first=True, padding_value=0)
    carts_c = pad_sequence(carts_c, batch_first=True, padding_value=0)

    return (
        carts_p,
        carts_c,
        torch.stack(feats),
        torch.stack(tgt_p),
        torch.stack(tgt_c),
        torch.stack(tgt_price),
        torch.stack(tgt_text),
        torch.stack(labels),
    )


def create_loaders(train_ds, val_ds, test_ds, batch_size=256):
    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True, collate_fn=collate_fn)
    val_loader = DataLoader(
        val_ds, batch_size=512, shuffle=False, collate_fn=collate_fn)
    test_loader = DataLoader(
        test_ds, batch_size=512, shuffle=False, collate_fn=collate_fn)
    return train_loader, val_loader, test_loader
