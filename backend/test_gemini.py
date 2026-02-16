import google.generativeai as genai
import os
import asyncio

# key from user
KEY = "AIzaSyBYwiF_o6abWdWu_E-86rGFAKIwYzePtJU"

async def test_gemini():
    with open("gemini_result.txt", "w", encoding="utf-8") as f:
        f.write(f"Testing Gemini with key: {KEY[:5]}...\n")
        try:
            genai.configure(api_key=KEY)
            
            models_to_test = ['gemini-flash-latest', 'gemini-pro-latest', 'gemini-1.5-flash-latest']
            
            for m_name in models_to_test:
                f.write(f"\nTesting {m_name}...\n")
                try:
                    model = genai.GenerativeModel(m_name)
                    response = await model.generate_content_async("Say Hello")
                    f.write(f"SUCCESS with {m_name}: {response.text}\n")
                    break
                except Exception as e:
                    f.write(f"FAILED with {m_name}: {e}\n")
            
        except Exception as e:
            f.write(f"Error: {e}\n")

if __name__ == "__main__":
    asyncio.run(test_gemini())
