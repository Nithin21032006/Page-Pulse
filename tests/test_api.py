import pytest
import httpx
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from backend.main import app

client = TestClient(app)

# Helper mock classes for httpx stream
class MockResponse:
    def __init__(self, headers, content_chunks, status_code=200, encoding="utf-8"):
        self.headers = headers
        self.content_chunks = content_chunks
        self.status_code = status_code
        self.encoding = encoding

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    async def aiter_bytes(self):
        for chunk in self.content_chunks:
            yield chunk

class MockClient:
    def __init__(self, mock_response):
        self.mock_response = mock_response

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    def stream(self, method, url, **kwargs):
        return self.mock_response


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Page Pulse API is running"}


def test_audit_ssrf_blocked_localhost():
    response = client.post("/api/audit", json={"url": "http://localhost"})
    assert response.status_code == 400
    assert "unsafe" in response.json()["detail"]


def test_audit_ssrf_blocked_loopback():
    response = client.post("/api/audit", json={"url": "http://127.0.0.1"})
    assert response.status_code == 400
    assert "unsafe" in response.json()["detail"]


def test_audit_ssrf_blocked_private_ip():
    response = client.post("/api/audit", json={"url": "http://192.168.1.1"})
    assert response.status_code == 400
    assert "unsafe" in response.json()["detail"]


def test_audit_invalid_url():
    # Missing protocol
    response = client.post("/api/audit", json={"url": "not-a-valid-url"})
    assert response.status_code == 422


@patch("httpx.AsyncClient")
def test_audit_success(mock_async_client):
    headers = {"content-type": "text/html; charset=utf-8"}
    chunks = [b"<html><head><title>Success</title></head><body><h1>Hello World</h1></body></html>"]
    mock_res = MockResponse(headers, chunks)
    mock_async_client.return_value = MockClient(mock_res)

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 200
    
    data = response.json()
    assert data["url"] == "https://example.com/"
    assert data["status"] == 200
    assert data["title"] == "Success"
    assert data["h1_count"] == 1
    assert data["word_count"] == 3  # Success Hello World
    assert "seo_score" in data
    assert data["headings_outline"] == [{"tag": "h1", "text": "Hello World"}]
    assert data["links"]["total_count"] == 0
    assert data["media"]["total_count"] == 0


@patch("httpx.AsyncClient")
def test_audit_non_html(mock_async_client):
    headers = {"content-type": "application/json"}
    chunks = [b'{"status": "not html"}']
    mock_res = MockResponse(headers, chunks)
    mock_async_client.return_value = MockClient(mock_res)

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 415
    assert "does not return an HTML page" in response.json()["detail"]


@patch("httpx.AsyncClient")
def test_audit_too_large(mock_async_client):
    headers = {"content-type": "text/html"}
    # Greater than 2 MB
    chunks = [b"a" * (3 * 1024 * 1024)]
    mock_res = MockResponse(headers, chunks)
    mock_async_client.return_value = MockClient(mock_res)

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 413
    assert "too large" in response.json()["detail"]


@patch("httpx.AsyncClient")
def test_audit_timeout(mock_async_client):
    class TimeoutClient:
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
        def stream(self, method, url, **kwargs):
            class BadStream:
                async def __aenter__(self):
                    raise httpx.TimeoutException("Request timed out")
                async def __aexit__(self, exc_type, exc_val, exc_tb):
                    pass
            return BadStream()

    mock_async_client.return_value = TimeoutClient()

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 504
    assert "took too long to respond" in response.json()["detail"]


@patch("httpx.AsyncClient")
def test_audit_request_error(mock_async_client):
    class ErrorClient:
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
        def stream(self, method, url, **kwargs):
            class BadStream:
                async def __aenter__(self):
                    raise httpx.RequestError("DNS resolution failed")
                async def __aexit__(self, exc_type, exc_val, exc_tb):
                    pass
            return BadStream()

    mock_async_client.return_value = ErrorClient()

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 502
    assert "Could not connect" in response.json()["detail"]
