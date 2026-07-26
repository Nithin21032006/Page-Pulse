import re
import urllib.parse
from bs4 import BeautifulSoup


def parse_html(html: str, base_url: str = None) -> dict:
    """
    Parse HTML content and extract page audit information, headings outline,
    links categorization, media accessibility details, and calculate SEO score.
    """

    soup = BeautifulSoup(html, "html.parser")

    # 1. Page title
    title = None
    if soup.title:
        title = soup.title.get_text(strip=True) or None

    # 2. Meta description
    meta_description = None
    meta_tag = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "description"}
    )
    if meta_tag:
        meta_description = meta_tag.get("content")

    # 3. Headings Outline (H1 - H6)
    headings_outline = []
    heading_tags = soup.find_all(re.compile(r"^h[1-6]$", re.IGNORECASE))
    for tag in heading_tags:
        headings_outline.append({
            "tag": tag.name.lower(),
            "text": tag.get_text(separator=" ", strip=True) or "[Empty Heading]"
        })
    h1_count = sum(1 for h in headings_outline if h["tag"] == "h1")

    # 4. Links Auditor
    base_hostname = None
    if base_url:
        try:
            base_hostname = urllib.parse.urlparse(str(base_url)).hostname
            if base_hostname:
                base_hostname = base_hostname.lower()
        except Exception:
            pass

    links_list = []
    internal_count = 0
    external_count = 0

    for a_tag in soup.find_all("a", href=True):
        href = a_tag.get("href", "").strip()
        if not href:
            continue
        text = a_tag.get_text(separator=" ", strip=True) or "[No Text]"
        
        # Resolve href
        resolved_url = href
        link_type = "internal"
        
        if base_url:
            try:
                resolved_url = urllib.parse.urljoin(base_url, href)
                parsed_resolved = urllib.parse.urlparse(resolved_url)
                resolved_scheme = parsed_resolved.scheme.lower()
                resolved_hostname = parsed_resolved.hostname
                
                if resolved_scheme in ("http", "https") and resolved_hostname:
                    resolved_hostname = resolved_hostname.lower()
                    if (
                        resolved_hostname == base_hostname or 
                        resolved_hostname.endswith("." + base_hostname) or 
                        base_hostname.endswith("." + resolved_hostname)
                    ):
                        link_type = "internal"
                        internal_count += 1
                    else:
                        link_type = "external"
                        external_count += 1
                else:
                    # Non-http schemes (mailto, tel, javascript, etc.) or fragment links
                    link_type = "internal"
                    internal_count += 1
            except Exception:
                link_type = "internal"
                internal_count += 1
        else:
            parsed_href = urllib.parse.urlparse(href)
            if parsed_href.scheme in ("http", "https"):
                link_type = "external"
                external_count += 1
            else:
                link_type = "internal"
                internal_count += 1
                
        links_list.append({
            "href": resolved_url,
            "text": text,
            "type": link_type
        })

    # 5. Media Accessibility
    images_list = []
    images_missing_alt = 0
    for img_tag in soup.find_all("img"):
        src = img_tag.get("src", "").strip()
        if base_url and src:
            try:
                src = urllib.parse.urljoin(base_url, src)
            except Exception:
                pass
        alt = img_tag.get("alt")
        # If alt is present but empty or whitespace only, it is missing alt text
        has_alt = bool(alt and alt.strip())
        if not has_alt:
            images_missing_alt += 1
            
        images_list.append({
            "src": src or "[No source]",
            "alt": alt.strip() if has_alt else None,
            "has_alt": has_alt
        })

    # 6. Word Count (Remove script, style, noscript tags before extraction)
    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    text = soup.get_text(separator=" ", strip=True)
    words = re.findall(r"\b[\w'-]+\b", text)
    word_count = len(words)

    # 7. Calculate SEO Score (0 - 100)
    title_score = 0
    if title:
        title_score += 15
        if 10 <= len(title) <= 60:
            title_score += 5

    meta_score = 0
    if meta_description:
        meta_score += 15
        if 50 <= len(meta_description) <= 160:
            meta_score += 5

    h1_score = 0
    if h1_count == 1:
        h1_score = 15
    elif h1_count > 1:
        h1_score = 10

    images_score = 0
    total_images = len(images_list)
    if total_images == 0:
        images_score = 25
    else:
        images_score = round(((total_images - images_missing_alt) / total_images) * 25)

    word_count_score = 0
    if word_count >= 300:
        word_count_score = 20
    elif 100 <= word_count < 300:
        word_count_score = 10
    elif 0 < word_count < 100:
        word_count_score = 5

    seo_score = title_score + meta_score + h1_score + images_score + word_count_score

    return {
        "title": title,
        "meta_description": meta_description,
        "h1_count": h1_count,
        "images_missing_alt": images_missing_alt,
        "word_count": word_count,
        "headings_outline": headings_outline,
        "links": {
            "total_count": len(links_list),
            "internal_count": internal_count,
            "external_count": external_count,
            "list": links_list
        },
        "media": {
            "total_count": total_images,
            "missing_alt_count": images_missing_alt,
            "list": images_list
        },
        "seo_score": seo_score
    }

