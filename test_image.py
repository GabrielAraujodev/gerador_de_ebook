
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=api_key)

async def test_image():
    try:
        model = genai.GenerativeModel("gemini-2.5-flash-image")
        prompt = "A futuristic city in 2026, cyberpunk style"
        print(f"Testing {model.model_name}...")
        response = await model.generate_content_async(prompt)
        print("Response received.")
        print(f"Parts: {len(response.candidates[0].content.parts)}")
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                print(f"Found image data! Mime type: {part.inline_data.mime_type}")
            else:
                print(f"Text: {part.text[:100]}...")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_image())
