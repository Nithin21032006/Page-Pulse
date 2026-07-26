from backend.parser import parse_html

def test_parse_html_standard():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>My Website</title>
        <meta name="description" content="This is my website.">
    </head>
    <body>
        <h1>Welcome</h1>
        <p>This is a paragraph with some content words.</p>
        <img src="image1.jpg">
        <img src="image2.jpg" alt="My image">
    </body>
    </html>
    """
    result = parse_html(html)
    assert result["title"] == "My Website"
    assert result["meta_description"] == "This is my website."
    assert result["h1_count"] == 1
    assert result["images_missing_alt"] == 1
    # Title "My Website" (2) + Body "Welcome This is a paragraph with some content words." (9) = 11 words
    assert result["word_count"] == 11

def test_parse_html_missing_tags():
    html = """
    <html>
    <body>
        <p>No title or meta here.</p>
    </body>
    </html>
    """
    result = parse_html(html)
    assert result["title"] is None
    assert result["meta_description"] is None
    assert result["h1_count"] == 0
    assert result["images_missing_alt"] == 0
    assert result["word_count"] == 5

def test_parse_html_multiple_h1_and_images():
    html = """
    <html>
    <body>
        <h1>Title One</h1>
        <h1>Title Two</h1>
        <img src="img1.png" alt="   ">
        <img src="img2.png" alt="">
        <img src="img3.png">
        <img src="img4.png" alt="Valid alt text">
    </body>
    </html>
    """
    result = parse_html(html)
    assert result["h1_count"] == 2
    # alt="   " (empty/whitespace), alt="" (empty), no alt are all missing alt
    assert result["images_missing_alt"] == 3

def test_parse_html_strips_scripts_and_styles():
    html = """
    <html>
    <head>
        <title>Test Page</title>
        <style>
            body { background: red; }
            h1 { color: blue; }
        </style>
        <script>
            console.log("Ignore me!");
        </script>
        <noscript>
            Ignore this text too.
        </noscript>
    </head>
    <body>
        <h1>Hello World</h1>
        <p>Visible content here.</p>
    </body>
    </html>
    """
    result = parse_html(html)
    assert result["title"] == "Test Page"
    # Word count should only include visible text: "Test Page Hello World Visible content here."
    # Words: ['Test', 'Page', 'Hello', 'World', 'Visible', 'content', 'here'] -> 7 words
    assert result["word_count"] == 7

def test_parse_html_headings_outline():
    html = """
    <html>
    <body>
        <h2>Second Level</h2>
        <h1>Main Heading</h1>
        <h3>Third Level</h3>
        <h6>Six Level</h6>
    </body>
    </html>
    """
    result = parse_html(html)
    outline = result["headings_outline"]
    assert len(outline) == 4
    assert outline[0] == {"tag": "h2", "text": "Second Level"}
    assert outline[1] == {"tag": "h1", "text": "Main Heading"}
    assert outline[2] == {"tag": "h3", "text": "Third Level"}
    assert outline[3] == {"tag": "h6", "text": "Six Level"}

def test_parse_html_links_categorization():
    html = """
    <html>
    <body>
        <a href="/about-us">Internal relative</a>
        <a href="https://example.com/contact">Internal absolute</a>
        <a href="https://google.com/search">External</a>
        <a href="mailto:info@example.com">Email link</a>
        <a href="#top">Anchor link</a>
    </body>
    </html>
    """
    result = parse_html(html, base_url="https://example.com/home")
    links_data = result["links"]
    assert links_data["total_count"] == 5
    assert links_data["internal_count"] == 4  # relative, example.com, mailto, anchor
    assert links_data["external_count"] == 1  # google.com
    
    lst = links_data["list"]
    assert lst[0]["href"] == "https://example.com/about-us"
    assert lst[0]["type"] == "internal"
    assert lst[2]["href"] == "https://google.com/search"
    assert lst[2]["type"] == "external"

def test_parse_html_media_accessibility():
    html = """
    <html>
    <body>
        <img src="logo.png" alt="Company Logo">
        <img src="/assets/banner.jpg" alt="   ">
    </body>
    </html>
    """
    result = parse_html(html, base_url="https://example.com")
    media = result["media"]
    assert media["total_count"] == 2
    assert media["missing_alt_count"] == 1
    
    lst = media["list"]
    assert lst[0]["src"] == "https://example.com/logo.png"
    assert lst[0]["alt"] == "Company Logo"
    assert lst[0]["has_alt"] is True
    
    assert lst[1]["src"] == "https://example.com/assets/banner.jpg"
    assert lst[1]["alt"] is None
    assert lst[1]["has_alt"] is False

def test_parse_html_seo_scoring():
    # Good SEO page: title present (len 20), meta present (len 60), 1 H1, images have alt, word count > 300
    html = f"""
    <html>
    <head>
        <title>Sleek Auditing Tool</title>
        <meta name="description" content="{"a" * 80}">
    </head>
    <body>
        <h1>Audit Dashboard</h1>
        <p>{"word " * 310}</p>
        <img src="ok.png" alt="Valid alt tag">
    </body>
    </html>
    """
    result = parse_html(html)
    assert result["seo_score"] == 100

