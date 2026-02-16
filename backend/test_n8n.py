import requests
import json

def test_webhook():
    print("Testing n8n Webhook...")
    url = "http://localhost:5678/webhook/amkip-ingest"
    payload = {
        "url": "https://github.com/anthropics/anthropic-sdk-python"
    }
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("SUCCESS: Webhook accepted POST request.")
        elif response.status_code == 404:
            print("FAILURE: Webhook not found (Check if Active or URL correct).")
        elif response.status_code == 405:
            print("FAILURE: Method Not Allowed (Check if POST is supported).")
        else:
            print(f"FAILURE: Unexpected status code {response.status_code}")
            
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_webhook()
