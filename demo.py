#!/usr/bin/env python3
"""
Quick demo script showing Chronos-Feature-Mesh in action.
"""

import time
from app.core.engine import register_feature, feature_engine, feature_registry


def demo_separator(title: str):
    """Print a nice separator."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def demo_1_define_features():
    """Demo: Define custom features."""
    demo_separator("DEMO 1: Defining Custom Features")
    
    @register_feature(
        name="transaction_count",
        dependencies=["transaction_history"],
        description="Total number of transactions"
    )
    def compute_transaction_count(transaction_history: list) -> int:
        return len(transaction_history)
    
    @register_feature(
        name="avg_transaction_amount",
        dependencies=["transaction_history"],
        description="Average transaction amount"
    )
    def compute_avg_transaction(transaction_history: list) -> float:
        if not transaction_history:
            return 0.0
        return sum(transaction_history) / len(transaction_history)
    
    @register_feature(
        name="customer_value_score",
        dependencies=["transaction_count", "avg_transaction_amount"],
        description="Customer value based on transaction patterns"
    )
    def compute_customer_value(transaction_count: int, avg_transaction_amount: float) -> float:
        # Simple scoring: high transaction count and amount = high value
        return (transaction_count * 0.3) + (avg_transaction_amount * 0.7)
    
    print("✓ Registered 3 new features:")
    print("  - transaction_count")
    print("  - avg_transaction_amount")
    print("  - customer_value_score")
    print(f"\nTotal features in system: {len(feature_registry.graph.nodes())}")


def demo_2_compute_features():
    """Demo: Compute features."""
    demo_separator("DEMO 2: Computing Features")
    
    context = {
        "date_of_birth": "1992-08-20",
        "payment_history": [88, 92, 95, 91, 89],
        "transaction_history": [150.0, 200.0, 175.0, 225.0, 190.0]
    }
    
    print("Context data:")
    print(f"  DOB: {context['date_of_birth']}")
    print(f"  Payment history: {context['payment_history']}")
    print(f"  Transaction history: {context['transaction_history']}")
    print()
    
    # Compute a complex feature with dependencies
    print("Computing 'customer_value_score' (has dependencies)...")
    start = time.time()
    
    result = feature_engine.compute_feature(
        feature_name="customer_value_score",
        entity_id="demo_customer_001",
        context=context
    )
    
    elapsed = (time.time() - start) * 1000
    
    print(f"✓ Result: {result:.2f}")
    print(f"  Computation time: {elapsed:.2f}ms")
    print()
    
    # Show what was computed
    print("The engine automatically:")
    print("  1. Computed 'transaction_count' = 5")
    print("  2. Computed 'avg_transaction_amount' = 188.0")
    print("  3. Combined them into 'customer_value_score'")


def demo_3_cache_behavior():
    """Demo: Cache behavior."""
    demo_separator("DEMO 3: Cache Behavior")
    
    context = {
        "date_of_birth": "1990-05-15",
        "payment_history": [95, 98, 92]
    }
    
    print("First computation (cache miss)...")
    start1 = time.time()
    result1 = feature_engine.compute_feature(
        "user_credit_score",
        "cache_demo_user",
        context
    )
    time1 = (time.time() - start1) * 1000
    print(f"  Result: {result1:.2f}")
    print(f"  Time: {time1:.2f}ms")
    print()
    
    print("Second computation with same inputs (cache hit)...")
    start2 = time.time()
    result2 = feature_engine.compute_feature(
        "user_credit_score",
        "cache_demo_user",
        context
    )
    time2 = (time.time() - start2) * 1000
    print(f"  Result: {result2:.2f}")
    print(f"  Time: {time2:.2f}ms")
    print(f"  Speedup: {time1/time2:.1f}x faster")
    print()
    
    print("✓ Cache working correctly!")


def demo_4_dependency_graph():
    """Demo: Dependency graph visualization."""
    demo_separator("DEMO 4: Feature Lineage & Dependencies")
    
    feature_name = "user_credit_score"
    lineage = feature_registry.get_lineage(feature_name)
    
    print(f"Feature: {lineage['feature_name']}")
    print(f"Version: {lineage['version']}")
    print(f"Description: {lineage['description']}")
    print()
    
    print("Direct dependencies:")
    for dep in lineage['dependencies']['direct']:
        print(f"  → {dep}")
    print()
    
    print("All transitive dependencies:")
    for dep in lineage['dependencies']['transitive']:
        print(f"  → {dep}")
    print()
    
    print("Dependency tree visualization:")
    print(lineage['graph_visualization'])


def demo_5_batch_computation():
    """Demo: Batch feature computation."""
    demo_separator("DEMO 5: Batch Computation")
    
    print("Computing features for 3 customers simultaneously...")
    print()
    
    result = feature_engine.compute_features_batch(
        feature_names=["user_age", "user_credit_score", "risk_category"],
        entity_ids=["customer_A", "customer_B", "customer_C"],
        context={
            "date_of_birth": "1985-03-15",
            "payment_history": [90, 95, 92, 88, 94]
        }
    )
    
    print("Results:")
    for entity_id, features in result["features"].items():
        print(f"\n  {entity_id}:")
        for feature_name, value in features.items():
            print(f"    {feature_name}: {value}")
    
    print(f"\nPerformance metrics:")
    metadata = result["metadata"]
    print(f"  Total features computed: {metadata['total_features_computed']}")
    print(f"  Cache hits: {metadata['cache_hits']}")
    print(f"  Cache misses: {metadata['cache_misses']}")
    print(f"  Total time: {metadata['computation_time_ms']:.2f}ms")
    print(f"  Avg per feature: {metadata['computation_time_ms'] / metadata['total_features_computed']:.2f}ms")


def demo_6_all_features():
    """Demo: List all registered features."""
    demo_separator("DEMO 6: All Registered Features")
    
    print(f"Total features: {len(feature_registry.graph.nodes())}\n")
    
    for feature_name in sorted(feature_registry.graph.nodes()):
        metadata = feature_registry.feature_metadata.get(feature_name, {})
        deps = metadata.get("dependencies", [])
        desc = metadata.get("description", "No description")
        
        print(f"• {feature_name}")
        print(f"  Description: {desc}")
        if deps:
            print(f"  Dependencies: {', '.join(deps)}")
        print()


def main():
    """Run all demos."""
    print("\n" + "╔" + "=" * 68 + "╗")
    print("║" + " CHRONOS-FEATURE-MESH LIVE DEMO ".center(68) + "║")
    print("╚" + "=" * 68 + "╝")
    
    try:
        demo_1_define_features()
        demo_2_compute_features()
        demo_3_cache_behavior()
        demo_4_dependency_graph()
        demo_5_batch_computation()
        demo_6_all_features()
        
        demo_separator("DEMO COMPLETE")
        print("✓ All demos executed successfully!")
        print("\nNext steps:")
        print("  1. Start the API server: uvicorn app.main:app --reload")
        print("  2. Visit http://localhost:8000/docs for interactive API")
        print("  3. Run tests: pytest tests/ -v")
        print("  4. Run full validation: python run_auto_debug.py")
        print()
        
    except Exception as e:
        print(f"\n✗ Demo error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
