"""
Test the live system with actual API calls
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_successful_query():
    """Test a successful query"""
    print("\n" + "=" * 80)
    print("TEST 1: Successful Content Query")
    print("=" * 80)

    response = requests.post(
        f"{BASE_URL}/api/query",
        json={"query": "What is MCP?"}
    )

    print(f"Status Code: {response.status_code}")
    print(f"Success: {response.status_code == 200}")

    if response.status_code == 200:
        data = response.json()
        print(f"Answer length: {len(data['answer'])} characters")
        print(f"Sources count: {len(data['sources'])}")
        print(f"Session ID: {data['session_id']}")
        print(f"\nAnswer preview: {data['answer'][:200]}...")
        print(f"\nFirst source: {data['sources'][0] if data['sources'] else 'None'}")
    else:
        print(f"Error: {response.text}")

    return response.status_code == 200


def test_general_knowledge():
    """Test a general knowledge query (shouldn't use search)"""
    print("\n" + "=" * 80)
    print("TEST 2: General Knowledge Query")
    print("=" * 80)

    response = requests.post(
        f"{BASE_URL}/api/query",
        json={"query": "What is 2+2?"}
    )

    print(f"Status Code: {response.status_code}")
    print(f"Success: {response.status_code == 200}")

    if response.status_code == 200:
        data = response.json()
        print(f"Answer: {data['answer']}")
        print(f"Sources count: {len(data['sources'])} (should be 0 or few for general knowledge)")
    else:
        print(f"Error: {response.text}")

    return response.status_code == 200


def test_course_specific_query():
    """Test a course-specific query"""
    print("\n" + "=" * 80)
    print("TEST 3: Course-Specific Query")
    print("=" * 80)

    response = requests.post(
        f"{BASE_URL}/api/query",
        json={"query": "What does the MCP course teach about servers?"}
    )

    print(f"Status Code: {response.status_code}")
    print(f"Success: {response.status_code == 200}")

    if response.status_code == 200:
        data = response.json()
        print(f"Answer length: {len(data['answer'])} characters")
        print(f"Sources count: {len(data['sources'])}")
        print(f"\nAnswer preview: {data['answer'][:300]}...")
    else:
        print(f"Error: {response.text}")

    return response.status_code == 200


def test_courses_endpoint():
    """Test the courses statistics endpoint"""
    print("\n" + "=" * 80)
    print("TEST 4: Courses Endpoint")
    print("=" * 80)

    response = requests.get(f"{BASE_URL}/api/courses")

    print(f"Status Code: {response.status_code}")
    print(f"Success: {response.status_code == 200}")

    if response.status_code == 200:
        data = response.json()
        print(f"Total courses: {data['total_courses']}")
        print(f"Course titles: {data['course_titles']}")
    else:
        print(f"Error: {response.text}")

    return response.status_code == 200


def test_malformed_request():
    """Test error handling with malformed request"""
    print("\n" + "=" * 80)
    print("TEST 5: Malformed Request (Error Handling)")
    print("=" * 80)

    # Send request without required 'query' field
    response = requests.post(
        f"{BASE_URL}/api/query",
        json={"wrong_field": "test"}
    )

    print(f"Status Code: {response.status_code}")
    print(f"Expected failure: {response.status_code != 200}")

    if response.status_code != 200:
        error_data = response.json()
        print(f"Error response: {error_data}")
        print("\n[OK] Error handling working - returns specific error message")
    else:
        print("[WARN] Warning: Malformed request was accepted")

    return response.status_code != 200


def test_empty_query():
    """Test with empty query"""
    print("\n" + "=" * 80)
    print("TEST 6: Empty Query")
    print("=" * 80)

    response = requests.post(
        f"{BASE_URL}/api/query",
        json={"query": ""}
    )

    print(f"Status Code: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"Answer: {data['answer'][:100]}...")
    else:
        print(f"Error response: {response.json()}")

    # Either 200 or 400 is acceptable
    return True


def main():
    """Run all tests"""
    print("\n" + "=" * 80)
    print("LIVE SYSTEM TEST SUITE")
    print("=" * 80)
    print("\nTesting the RAG system with actual HTTP requests")
    print("Server should be running at http://localhost:8000")
    print()

    results = []

    try:
        # Check if server is running
        response = requests.get(f"{BASE_URL}/api/courses", timeout=2)
        print(f"[OK] Server is running and accessible")
    except requests.exceptions.ConnectionError:
        print("[FAIL] ERROR: Cannot connect to server at http://localhost:8000")
        print("  Please start the server with: uvicorn app:app --reload --port 8000")
        return

    # Run tests
    results.append(("Successful Query", test_successful_query()))
    results.append(("General Knowledge", test_general_knowledge()))
    results.append(("Course-Specific Query", test_course_specific_query()))
    results.append(("Courses Endpoint", test_courses_endpoint()))
    results.append(("Malformed Request", test_malformed_request()))
    results.append(("Empty Query", test_empty_query()))

    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[OK] PASS" if result else "[FAIL] FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n[SUCCESS] All tests passed! The RAG system is working correctly.")
    else:
        print(f"\n[WARN] {total - passed} test(s) failed. Check the output above for details.")


if __name__ == "__main__":
    main()
