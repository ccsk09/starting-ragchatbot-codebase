"""
Test runner script for RAG system diagnostics
"""
import sys
import pytest
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

def run_all_tests():
    """Run all tests with verbose output"""
    print("=" * 80)
    print("RUNNING RAG SYSTEM DIAGNOSTIC TESTS")
    print("=" * 80)
    print()

    # Run tests with detailed output
    pytest_args = [
        str(Path(__file__).parent),
        "-v",  # Verbose
        "-s",  # Show print statements
        "--tb=short",  # Short traceback
        "-m", "not integration",  # Skip integration tests by default
    ]

    return pytest.main(pytest_args)


def run_integration_tests():
    """Run integration tests (requires API key)"""
    print("=" * 80)
    print("RUNNING INTEGRATION TESTS (requires API key)")
    print("=" * 80)
    print()

    pytest_args = [
        str(Path(__file__).parent),
        "-v",
        "-s",
        "--tb=short",
        "-m", "integration",
    ]

    return pytest.main(pytest_args)


if __name__ == "__main__":
    # Run unit tests
    exit_code = run_all_tests()

    if len(sys.argv) > 1 and sys.argv[1] == "--integration":
        print("\n" + "=" * 80)
        print("NOW RUNNING INTEGRATION TESTS...")
        print("=" * 80 + "\n")
        integration_code = run_integration_tests()
        exit_code = exit_code or integration_code

    sys.exit(exit_code)
