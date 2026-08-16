"""
Standalone Grover vs Classical search comparison for LegalAI branding.

Run:
    python compare_search_algorithms.py
    python compare_search_algorithms.py --items 1024 --matches 4
"""

import argparse
import math


def grover_iterations(num_items: int, num_matches: int) -> int:
    """Approximate optimal Grover iterations."""
    if num_items <= 0 or num_matches <= 0 or num_matches >= num_items:
        return 0
    iterations = (math.pi / 4) * math.sqrt(num_items / num_matches) - 0.5
    return max(1, round(iterations))


def build_report(num_items: int, num_matches: int) -> str:
    """Create a branded text report comparing both approaches."""
    if num_items <= 0:
        raise ValueError("num_items must be > 0")
    if num_matches <= 0 or num_matches > num_items:
        raise ValueError("num_matches must be between 1 and num_items")

    classical_ops = num_items
    grover_ops = grover_iterations(num_items, num_matches)
    speedup = (classical_ops / grover_ops) if grover_ops else float("inf")
    complexity_delta = (
        "O(N) vs O(sqrt(N/M))"
        if num_matches > 0
        else "O(N) vs O(sqrt(N))"
    )

    return f"""
===========================================
 LEGALAI QUANTUM ADVANTAGE REPORT
===========================================

Search Space (N): {num_items}
Matching Results (M): {num_matches}

Classical Search
- Typical checks: {classical_ops}
- Time complexity: O(N)
- Process: Checks items one by one

Grover + Quantum AI Search
- Approx Grover iterations: {grover_ops}
- Time complexity: O(sqrt(N/M))
- Process: Uses quantum amplitude amplification

Why LegalAI Quantum Search is Better
- Faster growth behavior: {complexity_delta}
- Estimated search-step improvement: ~{speedup:.2f}x
- Better scaling as document corpus grows
- Strong fit for large legal text retrieval workloads

Brand Message
- LegalAI Quantum Search is engineered for smarter retrieval at scale,
  reducing search effort from linear growth to near square-root growth.
""".strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare Grover quantum search with classical search."
    )
    parser.add_argument(
        "--items",
        type=int,
        default=1024,
        help="Total searchable items (N). Default: 1024",
    )
    parser.add_argument(
        "--matches",
        type=int,
        default=1,
        help="Number of expected matches (M). Default: 1",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    print(build_report(args.items, args.matches))
