-- ============================================
-- COLD STORAGE UPDATES (Supabase)
-- Run these in Supabase SQL Editor
-- ============================================

-- 1. Add customer_id to baskets (links to profiles for personalization)
ALTER TABLE baskets
ADD COLUMN IF NOT EXISTS customer_id text;

-- 2. Link transactions.product_id → products.id
ALTER TABLE transactions
ADD CONSTRAINT fk_transactions_product
FOREIGN KEY (product_id) REFERENCES products(id);

-- 3. Recommendation feedback table (learning loop)
CREATE TABLE IF NOT EXISTS recommendation_feedback (
    id uuid DEFAULT gen_random_uuid() PRIMARY KEY,
    transaction_id text NOT NULL,
    customer_id text,
    cart_items jsonb NOT NULL,           -- what was in the cart
    recommended_product text NOT NULL,   -- what we recommended
    recommended_category text,
    score float8,                        -- model score at time of recommendation
    tier text,                           -- upsell/cross-sell/etc
    was_purchased bool NOT NULL DEFAULT false,
    was_displayed bool NOT NULL DEFAULT true,
    hour_of_day int4,
    day_of_week text,
    created_at timestamptz DEFAULT now()
);

-- Index for analytics queries
CREATE INDEX IF NOT EXISTS idx_feedback_product ON recommendation_feedback(recommended_product);
CREATE INDEX IF NOT EXISTS idx_feedback_purchased ON recommendation_feedback(was_purchased);
CREATE INDEX IF NOT EXISTS idx_feedback_created ON recommendation_feedback(created_at);
