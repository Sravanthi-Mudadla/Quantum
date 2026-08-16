# LegalAI Quantum Search Advantage

This document gives a quick, non-web explanation of why **Grover-based Quantum AI Search** in LegalAI is stronger than a classical search baseline.

## Core Difference

Classical search checks entries one-by-one, while Grover's algorithm amplifies the probability of correct matches using quantum operations.

- Classical complexity: `O(N)`
- Grover complexity: `O(sqrt(N/M))`
- `N` = total searchable chunks
- `M` = matching chunks

For large legal corpora, this gives a clear scaling advantage.

## Practical Comparison

Example with `N = 1024` chunks and `M = 1` match:

- Classical checks: ~1024
- Grover iterations: ~25
- Relative improvement: ~40x fewer search steps

As `N` grows, the gap increases in favor of quantum search.

## Why This Matters for LegalAI

- Faster retrieval for large legal documents
- Better scaling with corpus size
- Strong foundation for advanced legal intelligence workflows
- Better user trust when results are found faster and with high confidence

## Branding Message

**LegalAI Quantum Search** is built for scale:  
from linear search effort to near square-root search effort.

## Run a Live Comparison

Use:

`python compare_search_algorithms.py`

Optional custom values:

`python compare_search_algorithms.py --items 4096 --matches 2`
