"""
Comprehensive test suite for the Chronos-Feature-Mesh feature store engine.

Tests cover:
- Feature registration and dependency tracking
- Circular dependency detection
- Cache behavior (hits and misses)
- Lazy evaluation logic
- Multi-level dependency resolution
- Edge cases and error handling
"""

import pytest
import time
import networkx as nx
from unittest.mock import patch, MagicMock
from app.core.engine import (
    FeatureRegistry,
    FeatureEngine,
    register_feature,
    feature_registry,
    feature_engine,
    redis_client
)


class TestFeatureRegistry:
    """Test the FeatureRegistry class."""
    
    def test_feature_registration(self):
        """Test basic feature registration."""
        registry = FeatureRegistry()
        
        def compute_fn(x):
            return x * 2
        
        registry.register(
            name="test_feature",
            dependencies=["input_x"],
            compute_fn=compute_fn,
            version="1.0.0",
            description="Test feature"
        )
        
        assert "test_feature" in registry.graph
        assert "input_x" in registry.graph
        assert registry.compute_functions["test_feature"] == compute_fn
        assert registry.feature_metadata["test_feature"]["version"] == "1.0.0"
    
    def test_circular_dependency_detection(self):
        """Test that circular dependencies are detected and raise an error."""
        registry = FeatureRegistry()
        
        # Create a circular dependency: A -> B -> C -> A
        registry.register(
            name="feature_a",
            dependencies=["feature_b"],
            compute_fn=lambda x: x
        )
        
        registry.register(
            name="feature_b",
            dependencies=["feature_c"],
            compute_fn=lambda x: x
        )
        
        # This should raise ValueError due to circular dependency
        with pytest.raises(ValueError, match="Circular dependency detected"):
            registry.register(
                name="feature_c",
                dependencies=["feature_a"],
                compute_fn=lambda x: x
            )
    
    def test_self_circular_dependency(self):
        """Test that a feature depending on itself is detected."""
        registry = FeatureRegistry()
        
        with pytest.raises(ValueError, match="Circular dependency detected"):
            registry.register(
                name="self_dep",
                dependencies=["self_dep"],
                compute_fn=lambda x: x
            )
    
    def test_get_dependencies_direct(self):
        """Test getting direct dependencies only."""
        registry = FeatureRegistry()
        
        registry.register("leaf", [], lambda: 1)
        registry.register("parent", ["leaf"], lambda x: x * 2)
        registry.register("grandparent", ["parent"], lambda x: x * 3)
        
        direct_deps = registry.get_dependencies("grandparent", transitive=False)
        assert direct_deps == ["parent"]
    
    def test_get_dependencies_transitive(self):
        """Test getting all transitive dependencies."""
        registry = FeatureRegistry()
        
        registry.register("leaf", [], lambda: 1)
        registry.register("parent", ["leaf"], lambda x: x * 2)
        registry.register("grandparent", ["parent"], lambda x: x * 3)
        
        transitive_deps = registry.get_dependencies("grandparent", transitive=True)
        assert set(transitive_deps) == {"parent", "leaf"}
    
    def test_get_dependents(self):
        """Test getting features that depend on a given feature."""
        registry = FeatureRegistry()
        
        registry.register("base", [], lambda: 1)
        registry.register("derived1", ["base"], lambda x: x * 2)
        registry.register("derived2", ["base"], lambda x: x * 3)
        
        dependents = registry.get_dependents("base")
        assert set(dependents) == {"derived1", "derived2"}
    
    def test_topological_order(self):
        """Test topological ordering of features."""
        registry = FeatureRegistry()
        
        registry.register("a", [], lambda: 1)
        registry.register("b", [], lambda: 2)
        registry.register("c", ["a", "b"], lambda x, y: x + y)
        registry.register("d", ["c"], lambda x: x * 2)
        
        order = registry.get_topological_order(["d"])
        
        # 'a' and 'b' should come before 'c', and 'c' before 'd'
        assert order.index("a") < order.index("c")
        assert order.index("b") < order.index("c")
        assert order.index("c") < order.index("d")
    
    def test_lineage(self):
        """Test complete lineage retrieval."""
        registry = FeatureRegistry()
        
        registry.register("a", [], lambda: 1, description="Base feature A")
        registry.register("b", ["a"], lambda x: x * 2, description="Derived B")
        registry.register("c", ["b"], lambda x: x * 3, description="Derived C")
        
        lineage = registry.get_lineage("c")
        
        assert lineage["feature_name"] == "c"
        assert lineage["description"] == "Derived C"
        assert "b" in lineage["dependencies"]["direct"]
        assert set(lineage["dependencies"]["transitive"]) == {"a", "b"}
        assert len(lineage["graph_visualization"]) > 0


class TestFeatureEngine:
    """Test the FeatureEngine class."""
    
    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Setup and teardown for each test."""
        # Clear Redis cache before each test
        redis_client.flushdb()
        yield
        # Clear cache after test
        redis_client.flushdb()
    
    def test_cache_key_generation(self):
        """Test that cache keys are generated correctly and consistently."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        registry.register("test_feature", [], lambda: 42, version="1.0.0")
        
        key1 = engine._generate_cache_key(
            "test_feature",
            "entity_1",
            {"param": "value"}
        )
        
        key2 = engine._generate_cache_key(
            "test_feature",
            "entity_1",
            {"param": "value"}
        )
        
        # Same inputs should produce same key
        assert key1 == key2
        
        # Different entity should produce different key
        key3 = engine._generate_cache_key(
            "test_feature",
            "entity_2",
            {"param": "value"}
        )
        assert key1 != key3
    
    def test_cache_hit_and_miss(self):
        """Test that caching works correctly (cache hits and misses)."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        # Track how many times compute function is called
        call_count = {"count": 0}
        
        def expensive_compute():
            call_count["count"] += 1
            return 42
        
        registry.register("expensive_feature", [], expensive_compute)
        
        # First call: cache miss
        result1 = engine.compute_feature("expensive_feature", "entity_1", {})
        assert result1 == 42
        assert call_count["count"] == 1
        assert engine.cache_misses == 1
        assert engine.cache_hits == 0
        
        # Reset metrics
        engine.cache_hits = 0
        engine.cache_misses = 0
        
        # Second call with same inputs: cache hit
        result2 = engine.compute_feature("expensive_feature", "entity_1", {})
        assert result2 == 42
        assert call_count["count"] == 1  # Should not call compute function again
        assert engine.cache_hits == 1
        assert engine.cache_misses == 0
    
    def test_cache_invalidation_by_version(self):
        """Test that cache is invalidated when feature version changes."""
        registry1 = FeatureRegistry()
        engine = FeatureEngine(registry1)
        
        registry1.register("versioned_feature", [], lambda: 1, version="1.0.0")
        
        # Compute with version 1.0.0
        result1 = engine.compute_feature("versioned_feature", "entity_1", {})
        assert result1 == 1
        
        # Create new registry with different version
        registry2 = FeatureRegistry()
        engine2 = FeatureEngine(registry2)
        
        registry2.register("versioned_feature", [], lambda: 2, version="2.0.0")
        
        # Should recompute due to version change
        result2 = engine2.compute_feature("versioned_feature", "entity_1", {})
        assert result2 == 2
    
    def test_lazy_evaluation_with_dependencies(self):
        """Test that dependencies are lazily evaluated."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        call_log = []
        
        def compute_a():
            call_log.append("a")
            return 10
        
        def compute_b(a):
            call_log.append("b")
            return a * 2
        
        def compute_c(b):
            call_log.append("c")
            return b + 5
        
        registry.register("a", [], compute_a)
        registry.register("b", ["a"], compute_b)
        registry.register("c", ["b"], compute_c)
        
        result = engine.compute_feature("c", "entity_1", {})
        
        # Should compute in order: a, b, c
        assert result == 25
        assert call_log == ["a", "b", "c"]
    
    def test_context_override(self):
        """Test that context values can override dependency computation."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        call_count = {"count": 0}
        
        def compute_dependency():
            call_count["count"] += 1
            return 10
        
        def compute_feature(dependency):  # Fixed: parameter name must match dependency name
            return dependency * 2
        
        registry.register("dependency", [], compute_dependency)
        registry.register("feature", ["dependency"], compute_feature)
        
        # Provide dependency value in context - should not compute it
        result = engine.compute_feature(
            "feature",
            "entity_1",
            {"dependency": 20}  # Override
        )
        
        assert result == 40  # 20 * 2
        assert call_count["count"] == 0  # Should not call compute_dependency
    
    def test_multi_level_dependencies(self):
        """Test features with multiple levels of dependencies."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        registry.register("a", [], lambda: 2)
        registry.register("b", [], lambda: 3)
        registry.register("c", ["a", "b"], lambda a, b: a + b)
        registry.register("d", ["c"], lambda c: c * 2)
        registry.register("e", ["d"], lambda d: d + 10)
        
        result = engine.compute_feature("e", "entity_1", {})
        
        # a=2, b=3, c=5, d=10, e=20
        assert result == 20
    
    def test_batch_computation(self):
        """Test batch feature computation for multiple entities."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        registry.register("double", ["input"], lambda input: input * 2)
        
        result = engine.compute_features_batch(
            feature_names=["double"],
            entity_ids=["e1", "e2", "e3"],
            context={"input": 5}
        )
        
        assert result["features"]["e1"]["double"] == 10
        assert result["features"]["e2"]["double"] == 10
        assert result["features"]["e3"]["double"] == 10
        assert "metadata" in result
        assert result["metadata"]["total_features_computed"] == 3
    
    def test_computation_error_handling(self):
        """Test that computation errors are properly handled."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        def buggy_compute():
            raise ValueError("Intentional error")
        
        registry.register("buggy_feature", [], buggy_compute)
        
        with pytest.raises(RuntimeError, match="Error computing feature"):
            engine.compute_feature("buggy_feature", "entity_1", {})
    
    def test_cache_metadata_tracking(self):
        """Test that cache hits and misses are tracked correctly."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        registry.register("f1", [], lambda: 1)
        registry.register("f2", [], lambda: 2)
        
        # Batch compute
        result = engine.compute_features_batch(
            feature_names=["f1", "f2"],
            entity_ids=["e1", "e2"],
            context={}
        )
        
        # First batch: all misses
        assert result["metadata"]["cache_misses"] > 0
        
        # Second batch: all hits
        result2 = engine.compute_features_batch(
            feature_names=["f1", "f2"],
            entity_ids=["e1", "e2"],
            context={}
        )
        
        assert result2["metadata"]["cache_hits"] > 0


class TestRegisteredFeatures:
    """Test the pre-registered example features."""
    
    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Clear cache before and after each test."""
        redis_client.flushdb()
        yield
        redis_client.flushdb()
    
    def test_user_age_computation(self):
        """Test user_age feature computation."""
        result = feature_engine.compute_feature(
            "user_age",
            "test_user",
            {
                "date_of_birth": "1990-01-01",
                "current_timestamp": 1704067200  # 2024-01-01
            }
        )
        
        # Age should be approximately 34 years
        assert 33 <= result <= 35
    
    def test_payment_score_computation(self):
        """Test payment_score feature computation."""
        result = feature_engine.compute_feature(
            "payment_score",
            "test_user",
            {
                "payment_history": [80, 90, 85, 95]
            }
        )
        
        # Average is 87.5, capped at 100
        assert result == 87.5
    
    def test_credit_score_computation(self):
        """Test multi-level credit_score computation."""
        result = feature_engine.compute_feature(
            "user_credit_score",
            "test_user",
            {
                "date_of_birth": "1990-01-01",
                "current_timestamp": 1704067200,  # 2024-01-01
                "payment_history": [90, 95, 92, 88]
            }
        )
        
        # Credit score should be reasonable (300-850)
        assert 300 <= result <= 850
        assert isinstance(result, (int, float))
    
    def test_risk_category_computation(self):
        """Test risk_category feature computation."""
        # Test with high credit score
        result_low_risk = feature_engine.compute_feature(
            "risk_category",
            "test_user",
            {
                "date_of_birth": "1985-01-01",
                "current_timestamp": 1704067200,
                "payment_history": [95, 98, 97, 99]
            }
        )
        
        assert result_low_risk in ["low", "medium", "high", "very_high"]
    
    def test_complete_feature_chain(self):
        """Test computing the complete feature dependency chain."""
        context = {
            "date_of_birth": "1988-06-15",
            "current_timestamp": int(time.time()),
            "payment_history": [85, 90, 88, 92, 87]
        }
        
        # Compute all features in the chain
        result = feature_engine.compute_features_batch(
            feature_names=["user_age", "payment_score", "user_credit_score", "risk_category"],
            entity_ids=["user_complete_test"],
            context=context
        )
        
        features = result["features"]["user_complete_test"]
        
        # Verify all features were computed
        assert "user_age" in features
        assert "payment_score" in features
        assert "user_credit_score" in features
        assert "risk_category" in features
        
        # Verify reasonable values
        assert features["user_age"] > 0
        assert 0 <= features["payment_score"] <= 100
        assert 300 <= features["user_credit_score"] <= 850
        assert features["risk_category"] in ["low", "medium", "high", "very_high"]


class TestDecorator:
    """Test the @register_feature decorator."""
    
    def test_decorator_registration(self):
        """Test that decorator properly registers features."""
        # Create a new registry for this test
        test_registry = FeatureRegistry()
        
        # Manually add to this registry (simulate decorator)
        def my_feature(x):
            return x * 3
        
        test_registry.register(
            name="decorated_feature",
            dependencies=["x"],
            compute_fn=my_feature
        )
        
        assert "decorated_feature" in test_registry.graph
        assert test_registry.compute_functions["decorated_feature"] == my_feature
    
    def test_decorator_preserves_function(self):
        """Test that decorator preserves the original function."""
        original_function_called = {"called": False}
        
        @register_feature(name="preserve_test", dependencies=[])
        def test_func():
            original_function_called["called"] = True
            return 123
        
        # Call the decorated function directly
        result = test_func()
        
        assert result == 123
        assert original_function_called["called"] is True


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Clear cache before and after each test."""
        redis_client.flushdb()
        yield
        redis_client.flushdb()
    
    def test_empty_context(self):
        """Test computation with empty context."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        registry.register("no_deps", [], lambda: 42)
        
        result = engine.compute_feature("no_deps", "entity", {})
        assert result == 42
    
    def test_empty_payment_history(self):
        """Test payment_score with empty payment history."""
        result = feature_engine.compute_feature(
            "payment_score",
            "test_user",
            {"payment_history": []}
        )
        
        assert result == 0.0
    
    def test_future_date_of_birth(self):
        """Test user_age with future date of birth."""
        result = feature_engine.compute_feature(
            "user_age",
            "test_user",
            {
                "date_of_birth": "2050-01-01",
                "current_timestamp": int(time.time())
            }
        )
        
        # Should return 0 for future DOB
        assert result == 0
    
    def test_large_batch_computation(self):
        """Test batch computation with many entities."""
        registry = FeatureRegistry()
        engine = FeatureEngine(registry)
        
        registry.register("simple", [], lambda: 1)
        
        entity_ids = [f"entity_{i}" for i in range(100)]
        
        result = engine.compute_features_batch(
            feature_names=["simple"],
            entity_ids=entity_ids,
            context={}
        )
        
        assert len(result["features"]) == 100
        assert result["metadata"]["total_features_computed"] == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
