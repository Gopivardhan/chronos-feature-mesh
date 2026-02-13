#!/usr/bin/env python3
"""
Automatic Debugging and Health Verification Script

This script:
1. Starts the FastAPI server in a subprocess
2. Waits for the server to become ready
3. Runs comprehensive health checks
4. Executes the full test suite
5. Performs integration tests against the live API
6. Reports SUCCESS or FAILURE with detailed diagnostics

Usage:
    python run_auto_debug.py
"""

import sys
import time
import subprocess
import requests
import json
from pathlib import Path
from typing import Dict, Any, Tuple


# Configuration
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 8000
BASE_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"
API_PREFIX = "/api/v1"
STARTUP_TIMEOUT = 30  # seconds
HEALTH_CHECK_INTERVAL = 1  # seconds


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(message: str):
    """Print a formatted header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{message.center(70)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}\n")


def print_success(message: str):
    """Print a success message."""
    print(f"{Colors.GREEN}✓ {message}{Colors.END}")


def print_error(message: str):
    """Print an error message."""
    print(f"{Colors.RED}✗ {message}{Colors.END}")


def print_warning(message: str):
    """Print a warning message."""
    print(f"{Colors.YELLOW}⚠ {message}{Colors.END}")


def print_info(message: str):
    """Print an info message."""
    print(f"{Colors.BLUE}ℹ {message}{Colors.END}")


def start_server() -> subprocess.Popen:
    """
    Start the FastAPI server in a subprocess.
    
    Returns:
        Subprocess handle
    """
    print_info("Starting FastAPI server...")
    
    # Start server with uvicorn
    process = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "app.main:app",
            "--host", SERVER_HOST,
            "--port", str(SERVER_PORT),
            "--log-level", "error"
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    return process


def wait_for_server(timeout: int = STARTUP_TIMEOUT) -> bool:
    """
    Wait for the server to become ready.
    
    Args:
        timeout: Maximum time to wait in seconds
        
    Returns:
        True if server is ready, False otherwise
    """
    print_info(f"Waiting for server to start (timeout: {timeout}s)...")
    
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            response = requests.get(f"{BASE_URL}/", timeout=2)
            if response.status_code == 200:
                elapsed = time.time() - start_time
                print_success(f"Server ready in {elapsed:.2f}s")
                return True
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(HEALTH_CHECK_INTERVAL)
    
    print_error(f"Server failed to start within {timeout}s")
    return False


def run_health_checks() -> Tuple[bool, Dict[str, Any]]:
    """
    Run comprehensive health checks against the API.
    
    Returns:
        Tuple of (success, results)
    """
    print_header("RUNNING HEALTH CHECKS")
    
    results = {}
    all_passed = True
    
    # Test 1: Health endpoint
    print_info("Testing /health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}{API_PREFIX}/health", timeout=5)
        if response.status_code == 200:
            health_data = response.json()
            print_success(f"Health check passed: {health_data['status']}")
            print_info(f"  Version: {health_data['version']}")
            print_info(f"  Features registered: {health_data['features_registered']}")
            print_info(f"  Cache backend: {health_data['cache_backend']}")
            results['health'] = {'status': 'passed', 'data': health_data}
        else:
            print_error(f"Health check failed: {response.status_code}")
            results['health'] = {'status': 'failed', 'code': response.status_code}
            all_passed = False
    except Exception as e:
        print_error(f"Health check error: {str(e)}")
        results['health'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    # Test 2: List features
    print_info("\nTesting /features/list endpoint...")
    try:
        response = requests.get(f"{BASE_URL}{API_PREFIX}/features/list", timeout=5)
        if response.status_code == 200:
            features_data = response.json()
            num_features = features_data.get('total_features', 0)
            print_success(f"Feature list retrieved: {num_features} features")
            results['features_list'] = {'status': 'passed', 'count': num_features}
        else:
            print_error(f"Feature list failed: {response.status_code}")
            results['features_list'] = {'status': 'failed', 'code': response.status_code}
            all_passed = False
    except Exception as e:
        print_error(f"Feature list error: {str(e)}")
        results['features_list'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    # Test 3: Feature lineage
    print_info("\nTesting /lineage/{feature_name} endpoint...")
    try:
        response = requests.get(
            f"{BASE_URL}{API_PREFIX}/lineage/user_credit_score",
            timeout=5
        )
        if response.status_code == 200:
            lineage_data = response.json()
            print_success(f"Lineage retrieved for: {lineage_data['feature_name']}")
            print_info(f"  Direct dependencies: {lineage_data['dependencies']['direct']}")
            results['lineage'] = {'status': 'passed', 'data': lineage_data}
        else:
            print_error(f"Lineage check failed: {response.status_code}")
            results['lineage'] = {'status': 'failed', 'code': response.status_code}
            all_passed = False
    except Exception as e:
        print_error(f"Lineage check error: {str(e)}")
        results['lineage'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    # Test 4: Compute features
    print_info("\nTesting /features/compute endpoint...")
    try:
        payload = {
            "entity_ids": ["test_user_001", "test_user_002"],
            "feature_names": ["user_age", "user_credit_score", "risk_category"],
            "context": {
                "date_of_birth": "1990-05-15",
                "payment_history": [95, 98, 92, 100, 88]
            }
        }
        
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/features/compute",
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            compute_data = response.json()
            features = compute_data.get('features', {})
            metadata = compute_data.get('metadata', {})
            
            print_success(f"Feature computation successful")
            print_info(f"  Entities processed: {len(features)}")
            print_info(f"  Cache hits: {metadata.get('cache_hits', 0)}")
            print_info(f"  Cache misses: {metadata.get('cache_misses', 0)}")
            print_info(f"  Computation time: {metadata.get('computation_time_ms', 0)}ms")
            
            # Validate results
            for entity_id, entity_features in features.items():
                if 'user_credit_score' in entity_features:
                    score = entity_features['user_credit_score']
                    if 300 <= score <= 850:
                        print_info(f"  {entity_id} credit score: {score:.2f} ✓")
                    else:
                        print_warning(f"  {entity_id} credit score out of range: {score}")
            
            results['compute'] = {'status': 'passed', 'data': compute_data}
        else:
            print_error(f"Feature computation failed: {response.status_code}")
            print_error(f"  Response: {response.text}")
            results['compute'] = {'status': 'failed', 'code': response.status_code}
            all_passed = False
    except Exception as e:
        print_error(f"Feature computation error: {str(e)}")
        results['compute'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    # Test 5: Cache hit test (second computation should hit cache)
    print_info("\nTesting cache behavior...")
    try:
        # First computation
        response1 = requests.post(
            f"{BASE_URL}{API_PREFIX}/features/compute",
            json=payload,
            timeout=10
        )
        
        if response1.status_code == 200:
            metadata1 = response1.json().get('metadata', {})
            misses1 = metadata1.get('cache_misses', 0)
            
            # Second computation (should hit cache)
            response2 = requests.post(
                f"{BASE_URL}{API_PREFIX}/features/compute",
                json=payload,
                timeout=10
            )
            
            if response2.status_code == 200:
                metadata2 = response2.json().get('metadata', {})
                hits2 = metadata2.get('cache_hits', 0)
                
                if hits2 > 0:
                    print_success(f"Cache working correctly (hits: {hits2})")
                    results['cache'] = {'status': 'passed', 'hits': hits2}
                else:
                    print_warning("Cache not hitting as expected")
                    results['cache'] = {'status': 'warning', 'hits': hits2}
            else:
                print_error("Second computation failed")
                results['cache'] = {'status': 'failed'}
                all_passed = False
        else:
            print_error("First computation failed")
            results['cache'] = {'status': 'failed'}
            all_passed = False
    except Exception as e:
        print_error(f"Cache test error: {str(e)}")
        results['cache'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    return all_passed, results


def run_unit_tests() -> Tuple[bool, str]:
    """
    Run the pytest test suite.
    
    Returns:
        Tuple of (success, output)
    """
    print_header("RUNNING UNIT TESTS")
    
    print_info("Executing pytest...")
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        print(result.stdout)
        
        if result.returncode == 0:
            print_success("All unit tests passed")
            return True, result.stdout
        else:
            print_error("Some unit tests failed")
            print(result.stderr)
            return False, result.stdout + "\n" + result.stderr
            
    except subprocess.TimeoutExpired:
        print_error("Unit tests timed out")
        return False, "Tests timed out after 60 seconds"
    except Exception as e:
        print_error(f"Error running unit tests: {str(e)}")
        return False, str(e)


def run_integration_tests() -> Tuple[bool, Dict[str, Any]]:
    """
    Run integration tests against the live API.
    
    Returns:
        Tuple of (success, results)
    """
    print_header("RUNNING INTEGRATION TESTS")
    
    results = {}
    all_passed = True
    
    # Test 1: Invalid feature name
    print_info("Testing error handling for invalid feature...")
    try:
        payload = {
            "entity_ids": ["test"],
            "feature_names": ["nonexistent_feature"],
            "context": {}
        }
        
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/features/compute",
            json=payload,
            timeout=5
        )
        
        if response.status_code == 400:
            print_success("Invalid feature correctly rejected")
            results['invalid_feature'] = {'status': 'passed'}
        else:
            print_error(f"Expected 400, got {response.status_code}")
            results['invalid_feature'] = {'status': 'failed'}
            all_passed = False
    except Exception as e:
        print_error(f"Error: {str(e)}")
        results['invalid_feature'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    # Test 2: Invalid lineage request
    print_info("\nTesting error handling for invalid lineage request...")
    try:
        response = requests.get(
            f"{BASE_URL}{API_PREFIX}/lineage/nonexistent_feature",
            timeout=5
        )
        
        if response.status_code == 404:
            print_success("Invalid lineage request correctly rejected")
            results['invalid_lineage'] = {'status': 'passed'}
        else:
            print_error(f"Expected 404, got {response.status_code}")
            results['invalid_lineage'] = {'status': 'failed'}
            all_passed = False
    except Exception as e:
        print_error(f"Error: {str(e)}")
        results['invalid_lineage'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    # Test 3: Empty batch request
    print_info("\nTesting empty batch request...")
    try:
        payload = {
            "entity_ids": [],
            "feature_names": [],
            "context": {}
        }
        
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/features/compute",
            json=payload,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            if len(data['features']) == 0:
                print_success("Empty batch handled correctly")
                results['empty_batch'] = {'status': 'passed'}
            else:
                print_error("Empty batch returned unexpected data")
                results['empty_batch'] = {'status': 'failed'}
                all_passed = False
        else:
            print_error(f"Expected 200, got {response.status_code}")
            results['empty_batch'] = {'status': 'failed'}
            all_passed = False
    except Exception as e:
        print_error(f"Error: {str(e)}")
        results['empty_batch'] = {'status': 'error', 'message': str(e)}
        all_passed = False
    
    return all_passed, results


def generate_report(
    health_passed: bool,
    health_results: Dict[str, Any],
    unit_tests_passed: bool,
    integration_passed: bool,
    integration_results: Dict[str, Any]
) -> bool:
    """
    Generate final report.
    
    Returns:
        True if all tests passed, False otherwise
    """
    print_header("FINAL REPORT")
    
    # Summary
    all_passed = health_passed and unit_tests_passed and integration_passed
    
    if all_passed:
        print(f"\n{Colors.BOLD}{Colors.GREEN}{'*' * 70}")
        print(f"{'SUCCESS: ALL CHECKS PASSED'.center(70)}")
        print(f"{'*' * 70}{Colors.END}\n")
    else:
        print(f"\n{Colors.BOLD}{Colors.RED}{'*' * 70}")
        print(f"{'FAILURE: SOME CHECKS FAILED'.center(70)}")
        print(f"{'*' * 70}{Colors.END}\n")
    
    # Detailed results
    print("Results Summary:")
    print(f"  Health Checks: {'PASSED' if health_passed else 'FAILED'}")
    print(f"  Unit Tests:    {'PASSED' if unit_tests_passed else 'FAILED'}")
    print(f"  Integration:   {'PASSED' if integration_passed else 'FAILED'}")
    
    print("\nHealth Check Details:")
    for check_name, check_result in health_results.items():
        status = check_result.get('status', 'unknown')
        symbol = "✓" if status == 'passed' else "✗"
        print(f"  {symbol} {check_name}: {status}")
    
    print("\nIntegration Test Details:")
    for test_name, test_result in integration_results.items():
        status = test_result.get('status', 'unknown')
        symbol = "✓" if status == 'passed' else "✗"
        print(f"  {symbol} {test_name}: {status}")
    
    return all_passed


def main():
    """Main execution function."""
    print_header("CHRONOS-FEATURE-MESH AUTO-DEBUG SCRIPT")
    
    server_process = None
    overall_success = False
    
    try:
        # Step 1: Start server
        server_process = start_server()
        
        # Step 2: Wait for server
        if not wait_for_server():
            print_error("Server startup failed")
            return 1
        
        # Step 3: Run health checks
        health_passed, health_results = run_health_checks()
        
        # Step 4: Run unit tests
        unit_tests_passed, _ = run_unit_tests()
        
        # Step 5: Run integration tests
        integration_passed, integration_results = run_integration_tests()
        
        # Step 6: Generate report
        overall_success = generate_report(
            health_passed,
            health_results,
            unit_tests_passed,
            integration_passed,
            integration_results
        )
        
    except KeyboardInterrupt:
        print_warning("\nInterrupted by user")
        return 130
    
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        # Cleanup: Stop server
        if server_process:
            print_info("\nStopping server...")
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
                print_success("Server stopped")
            except subprocess.TimeoutExpired:
                print_warning("Force killing server...")
                server_process.kill()
                server_process.wait()
    
    return 0 if overall_success else 1


if __name__ == "__main__":
    sys.exit(main())
