"""
Example usage script demonstrating how to use Chronos-Feature-Mesh.

This script shows:
1. How to define custom features
2. How to compute features programmatically
3. How to interact with the API
"""

import requests
import json
from app.core.engine import register_feature, feature_engine


def example_feature_definition():
    """Example: Define a custom feature."""
    
    print("=" * 70)
    print("EXAMPLE 1: Defining Custom Features")
    print("=" * 70)
    print()
    
    # Define a simple feature
    @register_feature(
        name="user_lifetime_days",
        dependencies=["account_creation_date", "current_timestamp"],
        version="1.0.0",
        description="Days since account creation"
    )
    def compute_lifetime(account_creation_date: str, current_timestamp: int) -> int:
        from datetime import datetime
        creation = datetime.fromisoformat(account_creation_date)
        current = datetime.fromtimestamp(current_timestamp)
        return (current - creation).days
    
    # Define a feature that depends on the previous one
    @register_feature(
        name="user_loyalty_tier",
        dependencies=["user_lifetime_days"],
        version="1.0.0",
        description="Loyalty tier based on account age"
    )
    def compute_loyalty_tier(user_lifetime_days: int) -> str:
        if user_lifetime_days > 365 * 3:
            return "platinum"
        elif user_lifetime_days > 365:
            return "gold"
        elif user_lifetime_days > 180:
            return "silver"
        else:
            return "bronze"
    
    print("✓ Registered features: user_lifetime_days, user_loyalty_tier")
    print()


def example_programmatic_computation():
    """Example: Compute features programmatically (without API)."""
    
    print("=" * 70)
    print("EXAMPLE 2: Programmatic Feature Computation")
    print("=" * 70)
    print()
    
    import time
    
    # Compute a single feature
    context = {
        "date_of_birth": "1995-03-20",
        "payment_history": [98, 95, 100, 92, 97]
    }
    
    result = feature_engine.compute_feature(
        feature_name="user_credit_score",
        entity_id="example_user_001",
        context=context
    )
    
    print(f"User Credit Score: {result:.2f}")
    print()
    
    # Compute multiple features for multiple entities
    batch_result = feature_engine.compute_features_batch(
        feature_names=["user_age", "user_credit_score", "risk_category"],
        entity_ids=["user_001", "user_002", "user_003"],
        context=context
    )
    
    print("Batch Computation Results:")
    for entity_id, features in batch_result["features"].items():
        print(f"  {entity_id}:")
        for feature_name, value in features.items():
            print(f"    - {feature_name}: {value}")
    
    print()
    print("Metadata:")
    for key, value in batch_result["metadata"].items():
        print(f"  - {key}: {value}")
    print()


def example_api_usage():
    """Example: Use the REST API."""
    
    print("=" * 70)
    print("EXAMPLE 3: REST API Usage")
    print("=" * 70)
    print()
    
    BASE_URL = "http://localhost:8000/api/v1"
    
    print("NOTE: This requires the server to be running!")
    print("Start the server with: uvicorn app.main:app --reload")
    print()
    
    # Example API request
    example_request = {
        "entity_ids": ["customer_123", "customer_456"],
        "feature_names": ["user_age", "user_credit_score", "risk_category"],
        "context": {
            "date_of_birth": "1988-07-10",
            "payment_history": [90, 92, 95, 88, 91]
        }
    }
    
    print("Example API Request:")
    print(f"POST {BASE_URL}/features/compute")
    print(json.dumps(example_request, indent=2))
    print()
    
    try:
        response = requests.post(
            f"{BASE_URL}/features/compute",
            json=example_request,
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            print("API Response:")
            print(json.dumps(result, indent=2))
        else:
            print(f"API Error: {response.status_code}")
            print(response.text)
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to server. Make sure it's running!")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    print()


def example_lineage_query():
    """Example: Query feature lineage."""
    
    print("=" * 70)
    print("EXAMPLE 4: Feature Lineage Query")
    print("=" * 70)
    print()
    
    from app.core.engine import feature_registry
    
    feature_name = "user_credit_score"
    
    lineage = feature_registry.get_lineage(feature_name)
    
    print(f"Lineage for '{feature_name}':")
    print(f"  Version: {lineage['version']}")
    print(f"  Description: {lineage['description']}")
    print()
    print("  Direct Dependencies:")
    for dep in lineage['dependencies']['direct']:
        print(f"    - {dep}")
    print()
    print("  All Transitive Dependencies:")
    for dep in lineage['dependencies']['transitive']:
        print(f"    - {dep}")
    print()
    print("  Dependents (features that use this):")
    for dep in lineage['dependents']:
        print(f"    - {dep}")
    print()
    print("  Dependency Graph:")
    print(lineage['graph_visualization'])
    print()


def main():
    """Run all examples."""
    
    print()
    print("*" * 70)
    print("CHRONOS-FEATURE-MESH USAGE EXAMPLES")
    print("*" * 70)
    print()
    
    # Run examples
    example_feature_definition()
    example_programmatic_computation()
    example_lineage_query()
    example_api_usage()
    
    print("=" * 70)
    print("EXAMPLES COMPLETED")
    print("=" * 70)
    print()
    print("Next Steps:")
    print("  1. Define your own features using @register_feature")
    print("  2. Start the server: uvicorn app.main:app --reload")
    print("  3. Visit http://localhost:8000/docs for API documentation")
    print("  4. Run tests: pytest tests/ -v")
    print()


if __name__ == "__main__":
    main()
