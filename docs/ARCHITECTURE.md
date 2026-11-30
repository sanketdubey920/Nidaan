# NIDAAN Architecture & Complexity

## Data Flow

```text
Synthetic CSV (de-identified)
  -> core/redaction.py (FR-1: PII scrubbed before any processing)
  -> core/normalize.py (FR-2: Devanagari->Roman, phonetic collapse, lexicon.yaml tags)
  -> core/features.py  (TF-IDF char n-grams 2-5 + 2x concept tags)
  -> Blocking by (district, ward, service_category)
       |-- core/dedup.py     (FR-3: cosine >= 0.80, 14d, salted-HMAC distinct count)
       |-- core/cases.py     (FR-4: agglomerative clustering, >=3 distinct, <=45d)
       |-- core/causes.py    (FR-5: hybrid rules + logistic regression + playbook.yaml)
       |-- core/priority.py  (FR-7: 4-factor transparent score)
  -> core/integrity.py (FR-6: boomerang, force-closure, template, mismatch, k-anon n>=5)
  -> core/alerts.py    (FR-8, 9, 16, 17: EWMA burst, Escalation Radar, lag hint, silent areas)
  -> core/impact.py    (FR-11: 8w pre/post DiD with matched control ward)
  -> core/replay.py    (FR-12: time-travel replay vs 30-pending manual baseline)
  -> FastAPI + Jinja2  (FR-10, 13, 14, 15, 18, 19)
```

## Big-O Efficiency Analysis

Let $N$ be total complaints (~600), $B$ be number of `(district, ward, service_category)` blocks, and $m = N/B$ be average block size (~10–25):

- **PII Redaction & Normalisation**: $O(N \cdot L)$ where $L$ is average text length.
- **TF-IDF + Concept Features**: $O(N \cdot L)$ sparse construction; L2-normalised dense projection for fast dot-product similarity.
- **Near-Duplicate & Agglomerative Clustering**: Blocking reduces all-pairs $O(N^2)$ to $O(B \cdot m^2)$ — roughly a $B\times$ speedup (~40x on 20 wards x 3 services).
- **EWMA Burst Alerts**: $O(N + W \cdot D)$ where $W$ is ward-service series and $D$ is days (182).
- **Startup & Latency**: Computed once at FastAPI startup and cached in `EngineState`; typical API `GET` latency is under 10 ms (well within the 300 ms budget).
