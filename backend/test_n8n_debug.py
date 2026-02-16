import requests
import json

def debug_webhook():
    output = []
    output.append("Debugging n8n Webhook...")
    url = "http://localhost:5678/webhook/amkip-ingest"
    payload = {
        "url": "https://github.com/anthropics/anthropic-sdk-python"
    }
    
    output.append(f"Target URL: {url}")
    
    try:
        # Test 1: POST Request (No verify, Allow Redirects=False)
        output.append("\n--- Test 1: POST Request (No Redirects) ---")
        try:
            response = requests.post(url, json=payload, allow_redirects=False, timeout=5)
            output.append(f"Status Code: {response.status_code}")
            output.append(f"Headers: {dict(response.headers)}")
            
            if response.status_code in [301, 302, 307, 308]:
                output.append(f"REDIRECT DETECTED! Location: {response.headers.get('Location')}")
            elif response.status_code == 200:
                output.append("SUCCESS: POST accepted.")
            elif response.status_code == 404:
                output.append("FAILURE: 404 Not Found.")
            elif response.status_code == 405:
                output.append("FAILURE: 405 Method Not Allowed.")
            
            output.append(f"Body Preview: {response.text[:200]}")
            
        except requests.exceptions.ConnectionError:
            output.append("ERROR: Connection Refused. Is n8n running on port 5678?")

        # Test 2: GET Request
        output.append("\n--- Test 2: GET Request ---")
        try:
            response_get = requests.get(url, allow_redirects=False, timeout=5)
            output.append(f"Status Code: {response_get.status_code}")
        except:
            output.append("ERROR: Connection Refused.")

    except Exception as e:
        output.append(f"CRITICAL ERROR: {e}")

    with open("debug_output.txt", "w") as f:
        f.write("\n".join(output))
    print("Debug complete. Wrote to debug_output.txt")

if __name__ == "__main__":
    debug_webhook()
