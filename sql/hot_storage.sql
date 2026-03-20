-- ============================================
-- HOT STORAGE TABLE (Supabase)
-- Pre-computed recommendations from the model
-- Queried by recEngine.py at request time
-- ============================================

-- This can live in the same Supabase instance or a separate one
-- depending on your performance needs

CREATE TABLE IF NOT EXISTS recommendation_cache (
    id uuid DEFAULT gen_random_uuid() PRIMARY KEY,

    -- Input: what triggered this recommendation
    source_product text NOT NULL,        -- product in cart that generated this rec
    source_category text NOT NULL,

    -- Output: what we recommend
    recommended_product text NOT NULL,
    recommended_category text NOT NULL,
    recommended_price_thb numeric,

    -- Scores from the model
    model_score float8 NOT NULL,         -- FAISS similarity score from two-tower projection
    co_occurrence_score float8,          -- from training_pairs (co-purchase frequency)
    confidence_score float8,             -- from training_pairs

    -- Recommendation strategy tier
    tier text NOT NULL DEFAULT 'complementary',
    -- Tiers: 'upsell', 'cross_sell', 'complementary', 'impulse', 'bundle'

    -- Context (optional time-based weighting)
    hour_bucket int4,                    -- NULL = all hours, or 0-23 for time-specific

    -- Freshness
    model_version text,                  -- e.g. '2026-03-21_v1' to track which training run
    expires_at timestamptz,              -- TTL: batch job sets this, recEngine can filter
    created_at timestamptz DEFAULT now(),

    -- Prevent duplicates
    UNIQUE(source_product, recommended_product, hour_bucket)
);

-- Fast lookups by cart items (this is the hot path)
CREATE INDEX IF NOT EXISTS idx_cache_source ON recommendation_cache(source_product);
CREATE INDEX IF NOT EXISTS idx_cache_score ON recommendation_cache(model_score DESC);
CREATE INDEX IF NOT EXISTS idx_cache_tier ON recommendation_cache(tier);
CREATE INDEX IF NOT EXISTS idx_cache_expires ON recommendation_cache(expires_at);

-- Enable Row Level Security if needed
-- ALTER TABLE recommendation_cache ENABLE ROW LEVEL SECURITY;
