import requests
import json

# The endpoint we built
url = "http://localhost:8000/debug/pdf-upload"

# Replace this with a path to a real PDF on your computer
pdf_path = r"C:\path\to\your\real_file.pdf" 

print(f"Sending {pdf_path} to backend...")

try:
    with open(pdf_path, "rb") as f:
        files = {"file": f}
        response = requests.post(url, files=files)
        
    if response.status_code == 200:
        data = response.json()
        print("\n=== SUCCESS ===")
        print(f"Filename: {data['filename']}")
        print(f"Total Pages: {data['total_pages']}")
        print(f"Total Chunks Generated: {data['num_chunks']}")
        print("\n=== FIRST CHUNK PREVIEW ===")
        print(data['preview_first_chunk'])
    else:
        print(f"\nError: Server returned status code {response.status_code}")
        print(response.text)

except Exception as e:
    print(f"\nCould not connect to server: {e}")