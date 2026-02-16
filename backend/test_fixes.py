import requests
import json

BASE_URL = "http://127.0.0.1:8000/api/v1"

def test_ingest_url():
    print("Testing Ingest URL...")
    url = f"{BASE_URL}/ingest/url"
    payload = {
        "url": "https://github.com/nareshsrinivas/gaming-safezone.git",
        "source_type": "github"
    }
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        if response.status_code == 200:
            print("SUCCESS: Ingest URL passed.")
        else:
            print("FAILURE: Ingest URL failed.")
    except Exception as e:
        print(f"ERROR: {e}")

def test_ingest_file():
    print("\nTesting Ingest File...")
    url = f"{BASE_URL}/ingest/file"
    files = {'file': ('test.txt', 'This is a test file content for embedding verification.')}
    try:
        response = requests.post(url, files=files)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        if response.status_code == 200:
            print("SUCCESS: Ingest File passed.")
        else:
            print("FAILURE: Ingest File failed.")
    except Exception as e:
        print(f"ERROR: {e}")

def test_query():
    print("\nTesting Query...")
    # Using 'search' endpoint based on user report "PSOT /api/v1/query/search"
    # Wait, user reported POST /api/v1/query/ AND POST /api/v1/query/search
    # Let's check query.py route definition if possible, but assuming standard /search or /
    
    # Try /query/search first as per typical usage
    url = f"{BASE_URL}/query/search" 
    payload = {
        "question": "test query",
        "top_k": 3
    }
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 404:
             # Try /query/
             url = f"{BASE_URL}/query/"
             response = requests.post(url, json=payload)
             
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        if response.status_code == 200:
             print("SUCCESS: Query passed.")
        else:
             print("FAILURE: Query failed.")

    except Exception as e:
        print(f"ERROR: {e}")

def test_status(source_id):
    print(f"\nTesting Status for source {source_id}...")
    url = f"{BASE_URL}/ingest/status/{source_id}"
    try:
        response = requests.get(url, timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"ERROR: {e}")

def test_delete(source_id):
    print(f"\nTesting Delete source {source_id}...")
    url = f"{BASE_URL}/repo/{source_id}"
    try:
        response = requests.delete(url)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        if response.status_code == 200:
             print("SUCCESS: Delete passed.")
        else:
             print("FAILURE: Delete failed.")
    except Exception as e:
        print(f"ERROR: {e}")

def test_greeting():
    print("\nTesting Greeting...")
    url = f"{BASE_URL}/query/"  # Ensure using the main query endpoint, not search
    payload = {
        "question": "Hi",
        "top_k": 3
    }
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json().get('answer', 'No answer')}")
        if response.status_code == 200:
             print("SUCCESS: Greeting passed.")
        else:
             print("FAILURE: Greeting failed.")
    except Exception as e:
        print(f"ERROR: {e}")

def test_general_question():
    print("\nTesting General Question...")
    url = f"{BASE_URL}/query/"
    payload = {
        "question": "What is Python?",
        "top_k": 3
    }
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response (Snippet): {response.json().get('answer', 'No answer')[:100]}...")
        if response.status_code == 200:
             print("SUCCESS: General Question passed.")
        else:
             print("FAILURE: General Question failed.")
    except Exception as e:
        print(f"ERROR: {e}")

def main():
    # test_ingest_url()
    # test_status(1) 
    # test_ingest_file() 
    test_greeting()
    test_general_question()
    # test_query()
    # test_delete(1)

if __name__ == "__main__":
    main()
