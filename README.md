# Page Pulse 🌐🩺

Page Pulse is a sleek, modern web page analyzer and SEO auditor. It parses any given URL and evaluates key SEO indicators, head tags outline, internal/external links status, page speed estimation, and image accessibility (alt attributes), presenting them in a beautiful glassmorphic dashboard.

## Features
- 📊 **SEO Scoring**: Quick analysis score based on page accessibility, title/meta tags, headings structure, and image alt tags.
- 🌳 **Heading Outline**: Displays full heading tag structure ($H_1$–$H_6$) check for visual outline audit.
- 🔗 **Links Auditor**: Identifies internal and external links, highlighting total anchor counts.
- 🖼️ **Media Accessibility Check**: Analyzes alt-text status for images with immediate visual feedback.
- ⚡ **Lightweight and Fast**: Asynchronous fetching using HTTPX and BeautifulSoup4, with a modern FastAPI backend.

## Getting Started

### Prerequisites
- Python 3.8+
- Modern Web Browser

### 1. Set Up Backend
Navigate to the `backend/` directory, create a virtual environment, install dependencies, and run the FastAPI server:

```bash
cd backend
python -m venv venv
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API will be available at `http://127.0.0.1:8000`. You can inspect the interactive docs at `http://127.0.0.1:8000/docs`.

### 2. Run Frontend
Simply open the `frontend/index.html` file in any modern web browser. It connects directly to the local backend API.
