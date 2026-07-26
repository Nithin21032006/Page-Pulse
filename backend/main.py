from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
import httpx
import time
import socket
import ipaddress
import urllib.parse

from backend.parser import parse_html


app = FastAPI(
    title="Page Pulse API",
    description="A web page auditing API",
    version="1.0.0"
)


# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuditRequest(BaseModel):
    url: HttpUrl


def is_safe_url(url: str) -> bool:
    """
    Validates that a URL does not resolve to a loopback, private,
    or link-local IP address to prevent SSRF attacks.
    """
    try:
        parsed = urllib.parse.urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return False
            
        # Try to parse hostname directly as an IP address
        try:
            ip = ipaddress.ip_address(hostname)
            return ip.is_global
        except ValueError:
            # Resolve DNS hostname to its target IPs
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_str = item[4][0]
                ip = ipaddress.ip_address(ip_str)
                if not ip.is_global:
                    return False
            return True
    except Exception:
        return False


@app.get("/")
def root():
    return {
        "message": "Page Pulse API is running"
    }


@app.post("/api/audit")
async def audit_page(request: AuditRequest):

    url = str(request.url)

    # 1. SSRF Protection
    if not is_safe_url(url):
        raise HTTPException(
            status_code=400,
            detail="The URL is unsafe to audit (resolves to private or loopback IP range)."
        )

    # Start timer
    start_time = time.perf_counter()
    MAX_SIZE_LIMIT = 2 * 1024 * 1024  # 2 MB size limit

    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=10.0
        ) as client:

            # 2. Streaming response to check content size chunk-by-chunk
            async with client.stream(
                "GET",
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 "
                        "(compatible; PagePulse/1.0)"
                    )
                }
            ) as response:

                # Check Content-Type
                content_type = response.headers.get(
                    "content-type",
                    ""
                ).lower()

                if "text/html" not in content_type:
                    raise HTTPException(
                        status_code=415,
                        detail="The provided URL does not return an HTML page."
                    )

                # Check Content-Length header first if present (early exit)
                content_length = response.headers.get("content-length")
                if content_length and int(content_length) > MAX_SIZE_LIMIT:
                    raise HTTPException(
                        status_code=413,
                        detail="The target website content is too large (exceeds 2 MB limit)."
                    )

                body_chunks = []
                bytes_read = 0
                
                async for chunk in response.aiter_bytes():
                    bytes_read += len(chunk)
                    if bytes_read > MAX_SIZE_LIMIT:
                        raise HTTPException(
                            status_code=413,
                            detail="The target website content is too large (exceeds 2 MB limit)."
                        )
                    body_chunks.append(chunk)

                # Decode html with fallback
                encoding = response.encoding or "utf-8"
                html_text = b"".join(body_chunks).decode(encoding, errors="replace")

    except HTTPException as e:
        # Propagate custom HTTP exceptions directly
        raise e

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="The target website took too long to respond."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to the target website."
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred."
        )

    # Calculate response time
    response_time_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2
    )

    # Parse HTML
    try:
        parsed_data = parse_html(html_text, base_url=url)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to parse the webpage."
        )

    # Return final report
    return {
        "url": url,
        "status": response.status_code,
        "response_time_ms": response_time_ms,
        **parsed_data
    }
