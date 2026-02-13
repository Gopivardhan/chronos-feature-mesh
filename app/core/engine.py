"""
Core Feature Graph Engine with Graph-Based Lazy Evaluation.

This module implements the unique logic of Chronos-Feature-Mesh:
- Feature registration with dependency tracking
- DAG-based dependency resolution
- Lazy evaluation with intelligent caching
- Circular dependency detection
"""

import hashlib
import json
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from functools import wraps
import networkx as nx
from app.core.config import settings

# Initialize Redis client
if settings.use_fake_redis:
    from fakeredis import FakeRedis
    redis_client = FakeRedis(decode_responses=True)
else:
    import redis
    redis_client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        password=settings.redis_password,
        decode_responses=True
    )


class FeatureRegistry:
    """
    Global registry for all registered features.
    Maintains the dependency graph and compute functions.
    """
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self.compute_functions: Dict[str, Callable] = {}
        self.feature_metadata: Dict[str, Dict[str, Any]] = {}
        
    def register(
        self,
        name: str,
        dependencies: List[str],
        compute_fn: Callable,
        version: str = "1.0.0",
        description: str = ""
    ):
        """
        Register a feature with its dependencies and compute function.
        
        Args:
            name: Unique feature identifier
            dependencies: List of feature names this feature depends on
            compute_fn: Function that computes the feature value
            version: Feature version for cache invalidation
            description: Human-readable description
        """
        # Add node to graph
        self.graph.add_node(name, version=version, description=description)
        
        # Add edges for dependencies
        for dep in dependencies:
            self.graph.add_edge(dep, name)
        
        # Store compute function
        self.compute_functions[name] = compute_fn
        
        # Store metadata
        self.feature_metadata[name] = {
            "version": version,
            "dependencies": dependencies,
            "description": description
        }
        
        # Validate no circular dependencies
        self._detect_circular_dependencies(name)
        
    def _detect_circular_dependencies(self, feature_name: str):
        """
        Detect circular dependencies in the feature graph.
        Raises ValueError if a cycle is detected.
        """
        try:
            # NetworkX will raise exception if cycles exist
            cycles = list(nx.simple_cycles(self.graph))
            if cycles:
                cycle_str = " -> ".join(cycles[0] + [cycles[0][0]])
                raise ValueError(
                    f"Circular dependency detected: {cycle_str}"
                )
        except nx.NetworkXNoCycle:
            pass  # No cycles, all good
            
    def get_dependencies(self, feature_name: str, transitive: bool = False) -> List[str]:
        """
        Get dependencies for a feature.
        
        Args:
            feature_name: Name of the feature
            transitive: If True, return all transitive dependencies
            
        Returns:
            List of dependency feature names
        """
        if feature_name not in self.graph:
            raise ValueError(f"Feature '{feature_name}' not registered")
            
        if transitive:
            # Get all ancestors (transitive dependencies)
            return list(nx.ancestors(self.graph, feature_name))
        else:
            # Get direct dependencies only
            return list(self.graph.predecessors(feature_name))
    
    def get_dependents(self, feature_name: str) -> List[str]:
        """Get all features that depend on this feature."""
        if feature_name not in self.graph:
            raise ValueError(f"Feature '{feature_name}' not registered")
        return list(self.graph.successors(feature_name))
    
    def get_topological_order(self, features: List[str]) -> List[str]:
        """
        Get topological ordering of features for computation.
        Returns features in dependency order (leaves first).
        """
        # Create subgraph with only requested features and their dependencies
        all_features = set()
        for feature in features:
            all_features.add(feature)
            all_features.update(self.get_dependencies(feature, transitive=True))
        
        subgraph = self.graph.subgraph(all_features)
        
        # Return topological sort (reversed because we want dependencies first)
        return list(nx.topological_sort(subgraph))
    
    def get_lineage(self, feature_name: str) -> Dict[str, Any]:
        """
        Get complete lineage information for a feature.
        """
        if feature_name not in self.graph:
            raise ValueError(f"Feature '{feature_name}' not registered")
        
        direct_deps = self.get_dependencies(feature_name, transitive=False)
        transitive_deps = self.get_dependencies(feature_name, transitive=True)
        dependents = self.get_dependents(feature_name)
        
        # Build visualization string
        def build_tree(node: str, visited: Set[str], depth: int = 0) -> str:
            if depth > 5 or node in visited:  # Prevent deep recursion
                return ""
            visited.add(node)
            
            indent = "  " * depth
            result = f"{indent}{node}\n"
            
            deps = self.get_dependencies(node, transitive=False)
            for dep in deps:
                result += build_tree(dep, visited, depth + 1)
            
            return result
        
        visualization = build_tree(feature_name, set())
        
        return {
            "feature_name": feature_name,
            "version": self.feature_metadata[feature_name]["version"],
            "description": self.feature_metadata[feature_name]["description"],
            "dependencies": {
                "direct": direct_deps,
                "transitive": transitive_deps
            },
            "dependents": dependents,
            "graph_visualization": visualization.strip()
        }


# Global feature registry instance
feature_registry = FeatureRegistry()


def register_feature(
    name: str,
    dependencies: List[str] = None,
    version: str = "1.0.0",
    description: str = ""
):
    """
    Decorator to register a feature computation function.
    
    Usage:
        @register_feature(name="user_age", dependencies=["date_of_birth", "current_date"])
        def compute_user_age(date_of_birth: str, current_date: str) -> int:
            # Computation logic
            return age
    
    Args:
        name: Unique feature name
        dependencies: List of feature names this feature depends on
        version: Feature version string (used for cache invalidation)
        description: Human-readable description
    """
    if dependencies is None:
        dependencies = []
    
    def decorator(func: Callable) -> Callable:
        # Register the feature
        feature_registry.register(
            name=name,
            dependencies=dependencies,
            compute_fn=func,
            version=version,
            description=description
        )
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator


class FeatureEngine:
    """
    Main feature computation engine with lazy evaluation and caching.
    """
    
    def __init__(self, registry: FeatureRegistry):
        self.registry = registry
        self.cache_hits = 0
        self.cache_misses = 0
        
    def _generate_cache_key(
        self,
        feature_name: str,
        entity_id: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Generate a unique cache key based on feature name, entity, and context.
        Includes version hash for cache invalidation.
        """
        metadata = self.registry.feature_metadata[feature_name]
        version = metadata["version"]
        
        # Create deterministic hash of context
        context_str = json.dumps(context, sort_keys=True)
        context_hash = hashlib.md5(context_str.encode()).hexdigest()[:8]
        
        return f"{settings.cache_prefix}{feature_name}:v{version}:{entity_id}:{context_hash}"
    
    def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """Retrieve value from Redis cache."""
        try:
            value = redis_client.get(cache_key)
            if value is not None:
                self.cache_hits += 1
                return json.loads(value)
            self.cache_misses += 1
            return None
        except Exception as e:
            print(f"Cache retrieval error: {e}")
            self.cache_misses += 1
            return None
    
    def _set_in_cache(self, cache_key: str, value: Any, ttl: int = None):
        """Store value in Redis cache with TTL."""
        try:
            ttl = ttl or settings.cache_ttl
            redis_client.setex(
                cache_key,
                ttl,
                json.dumps(value)
            )
        except Exception as e:
            print(f"Cache storage error: {e}")
    
    def compute_feature(
        self,
        feature_name: str,
        entity_id: str,
        context: Dict[str, Any],
        computed_values: Dict[str, Any] = None
    ) -> Any:
        """
        Compute a single feature value with lazy evaluation.
        
        Args:
            feature_name: Name of feature to compute
            entity_id: Entity identifier
            context: Additional context data (raw inputs)
            computed_values: Previously computed values in this request
            
        Returns:
            Computed feature value
        """
        if computed_values is None:
            computed_values = {}
        
        # Check if already computed in this request
        if feature_name in computed_values:
            return computed_values[feature_name]
        
        # Check cache
        cache_key = self._generate_cache_key(feature_name, entity_id, context)
        cached_value = self._get_from_cache(cache_key)
        if cached_value is not None:
            computed_values[feature_name] = cached_value
            return cached_value
        
        # Get dependencies
        dependencies = self.registry.get_dependencies(feature_name, transitive=False)
        
        # Recursively compute dependencies
        dep_values = {}
        for dep in dependencies:
            if dep in context:
                # Use raw context value if available
                dep_values[dep] = context[dep]
            else:
                # Recursively compute dependency
                dep_values[dep] = self.compute_feature(
                    dep, entity_id, context, computed_values
                )
        
        # Get compute function
        compute_fn = self.registry.compute_functions[feature_name]
        
        # Compute feature value
        try:
            value = compute_fn(**dep_values)
        except Exception as e:
            raise RuntimeError(
                f"Error computing feature '{feature_name}': {str(e)}"
            ) from e
        
        # Cache the result
        self._set_in_cache(cache_key, value)
        
        # Store in computed values
        computed_values[feature_name] = value
        
        return value
    
    def compute_features_batch(
        self,
        feature_names: List[str],
        entity_ids: List[str],
        context: Dict[str, Any]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Compute multiple features for multiple entities efficiently.
        
        Args:
            feature_names: List of features to compute
            entity_ids: List of entity identifiers
            context: Shared context data
            
        Returns:
            Dictionary mapping entity_id -> {feature_name -> value}
        """
        start_time = time.time()
        
        # Reset metrics
        self.cache_hits = 0
        self.cache_misses = 0
        
        results = {}
        
        for entity_id in entity_ids:
            entity_results = {}
            computed_values = {}
            
            for feature_name in feature_names:
                value = self.compute_feature(
                    feature_name,
                    entity_id,
                    context,
                    computed_values
                )
                entity_results[feature_name] = value
            
            results[entity_id] = entity_results
        
        computation_time_ms = (time.time() - start_time) * 1000
        
        return {
            "features": results,
            "metadata": {
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "computation_time_ms": round(computation_time_ms, 2),
                "total_features_computed": len(entity_ids) * len(feature_names)
            }
        }


# Global feature engine instance
feature_engine = FeatureEngine(feature_registry)


# ============================================================================
# EXAMPLE FEATURE DEFINITIONS (Demonstrate the system)
# ============================================================================

@register_feature(
    name="current_timestamp",
    dependencies=[],
    version="1.0.0",
    description="Current Unix timestamp"
)
def compute_current_timestamp() -> int:
    """Leaf feature: current timestamp."""
    return int(time.time())


@register_feature(
    name="user_age",
    dependencies=["date_of_birth", "current_timestamp"],
    version="1.0.0",
    description="User age in years"
)
def compute_user_age(date_of_birth: str, current_timestamp: int) -> int:
    """Compute user age from date of birth."""
    from datetime import datetime
    
    try:
        dob = datetime.fromisoformat(date_of_birth)
        current = datetime.fromtimestamp(current_timestamp)
        age = (current - dob).days // 365
        return max(0, age)  # Ensure non-negative
    except Exception:
        return 0


@register_feature(
    name="payment_score",
    dependencies=["payment_history"],
    version="1.0.0",
    description="Normalized payment score from history"
)
def compute_payment_score(payment_history: List[float]) -> float:
    """Compute payment score from payment history."""
    if not payment_history:
        return 0.0
    
    avg_payment = sum(payment_history) / len(payment_history)
    # Normalize to 0-100 scale
    return min(max(avg_payment, 0), 100)


@register_feature(
    name="user_credit_score",
    dependencies=["user_age", "payment_score"],
    version="1.0.0",
    description="Computed credit score based on age and payment history"
)
def compute_credit_score(user_age: int, payment_score: float) -> float:
    """
    Compute credit score using age and payment score.
    Demonstrates multi-level dependency resolution.
    """
    base_score = 300
    
    # Age contributes up to 200 points
    age_bonus = min(user_age * 3, 200)
    
    # Payment score contributes up to 350 points
    payment_bonus = payment_score * 3.5
    
    total_score = base_score + age_bonus + payment_bonus
    
    # Credit scores typically range from 300-850
    return min(max(total_score, 300), 850)


@register_feature(
    name="risk_category",
    dependencies=["user_credit_score"],
    version="1.0.0",
    description="Risk category based on credit score"
)
def compute_risk_category(user_credit_score: float) -> str:
    """Categorize risk based on credit score."""
    if user_credit_score >= 750:
        return "low"
    elif user_credit_score >= 650:
        return "medium"
    elif user_credit_score >= 550:
        return "high"
    else:
        return "very_high"
