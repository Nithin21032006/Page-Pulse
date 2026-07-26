// If deploying frontend and backend separately, paste your live backend API URL here (e.g. "https://page-pulse-api.onrender.com")
const PRODUCTION_API_URL = "";

const API_URL = (
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1" ||
    window.location.protocol === "file:"
) ? (
    window.location.port === "8000" ? window.location.origin : "http://127.0.0.1:8000"
) : (PRODUCTION_API_URL || window.location.origin);

// State management for filtering
let allLinks = [];
let allImages = [];
let activeImageFilter = "all";

// Set up Tab Navigation
document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        // Remove active class from all buttons and panels
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
        
        // Add active class to current button and matching panel
        btn.classList.add("active");
        const tabId = btn.getAttribute("data-tab");
        document.getElementById(`panel-${tabId}`).classList.add("active");
    });
});

// Set up filter click handlers for mediachips
document.querySelectorAll(".filter-chip").forEach(chip => {
    chip.addEventListener("click", () => {
        document.querySelectorAll(".filter-chip").forEach(c => c.classList.remove("active"));
        chip.classList.add("active");
        activeImageFilter = chip.getAttribute("data-filter");
        filterImages();
    });
});

// Set up search and filter handlers for links
document.getElementById("linksSearchInput").addEventListener("input", filterLinks);
document.getElementById("linksTypeFilter").addEventListener("change", filterLinks);

async function auditPage() {
    const urlInput = document.getElementById("urlInput");
    const auditButton = document.getElementById("auditButton");
    const buttonText = document.getElementById("buttonText");
    const loader = document.getElementById("loader");
    const errorMessage = document.getElementById("errorMessage");
    const resultsSection = document.getElementById("resultsSection");

    const url = urlInput.value.trim();

    // Clear previous error
    errorMessage.classList.add("hidden");
    errorMessage.textContent = "";

    // Validate empty input
    if (!url) {
        showError("Please enter a website URL.");
        return;
    }

    // Validate URL protocol
    try {
        const parsedUrl = new URL(url);
        if (parsedUrl.protocol !== "http:" && parsedUrl.protocol !== "https:") {
            throw new Error();
        }
    } catch {
        showError("Please enter a valid URL starting with http:// or https://");
        return;
    }

    // Enter loading state
    auditButton.disabled = true;
    buttonText.textContent = "Analyzing Website...";
    loader.classList.remove("hidden");

    try {
        const response = await fetch(`${API_URL}/api/audit`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ url: url })
        });

        // Check if the response is not OK first
        if (!response.ok) {
            let errorMsg = "Failed to audit the webpage.";
            try {
                const errData = await response.json();
                errorMsg = errData.detail || errorMsg;
            } catch {
                errorMsg = `Server error (${response.status}): Failed to retrieve audit report.`;
            }
            throw new Error(errorMsg);
        }

        // Now safe to parse JSON
        const data = await response.json();

        // Display dashboard results
        displayResults(data);

    } catch (error) {
        showError(error.message || "Something went wrong. Please check your backend connection.");
    } finally {
        // Reset loading states
        auditButton.disabled = false;
        buttonText.textContent = "Audit Page";
        loader.classList.add("hidden");
    }
}

/* ==========================================================================
   DISPLAY DASHBOARD RESULTS
   ========================================================================== */
function displayResults(data) {
    const resultsSection = document.getElementById("resultsSection");

    // 1. Core Header Information
    const resultUrl = document.getElementById("resultUrl");
    resultUrl.textContent = data.url;
    resultUrl.href = data.url;

    const statusBadge = document.getElementById("statusBadge");
    statusBadge.textContent = `HTTP ${data.status}`;
    if (data.status >= 400) {
        statusBadge.classList.add("error-badge");
    } else {
        statusBadge.classList.remove("error-badge");
    }

    // 2. Global Diagnostics Statistics
    document.getElementById("responseTime").textContent = `${data.response_time_ms} ms`;
    document.getElementById("summaryWordCount").textContent = data.word_count;
    document.getElementById("summaryH1").textContent = data.h1_count > 0 ? `${data.h1_count} Found` : "Missing H1";
    document.getElementById("summaryAlt").textContent = data.media.missing_alt_count;

    // 3. Render SEO Score SVG Gauge
    const scoreVal = data.seo_score;
    document.getElementById("seoScoreVal").textContent = scoreVal;
    
    const circumference = 2 * Math.PI * 40; // 251.2
    const offset = circumference - (scoreVal / 100) * circumference;
    const gaugeFill = document.getElementById("gaugeFill");
    
    gaugeFill.style.strokeDashoffset = offset;
    
    // Dynamic color coding
    if (scoreVal < 50) {
        gaugeFill.style.stroke = "var(--danger)";
    } else if (scoreVal < 80) {
        gaugeFill.style.stroke = "var(--warning)";
    } else {
        gaugeFill.style.stroke = "var(--success)";
    }

    // 4. Panel 1: Overview Card Analytics
    
    // Title card
    document.getElementById("pageTitleText").textContent = data.title || "Not found";
    const titleBadge = document.getElementById("titleTagBadge");
    const titleAnalysis = document.getElementById("titleTagAnalysis");
    const titleLen = data.title ? data.title.length : 0;
    titleBadge.textContent = `Length: ${titleLen} characters`;
    
    if (titleLen === 0) {
        setBadgeState(titleBadge, "danger-badge");
        titleAnalysis.textContent = "No title tag was found. Title tags are highly critical for crawler discovery and search visibility.";
    } else if (titleLen >= 10 && titleLen <= 60) {
        setBadgeState(titleBadge, "success-badge");
        titleAnalysis.textContent = "Optimal length! A title between 10 and 60 characters displays fully in search engine snippets.";
    } else if (titleLen < 10) {
        setBadgeState(titleBadge, "warning-badge");
        titleAnalysis.textContent = "Your title tag is very short. Expand it to describe content context and target search keywords.";
    } else {
        setBadgeState(titleBadge, "warning-badge");
        titleAnalysis.textContent = "Your title exceeds 60 characters. It might get clipped in search engine results snippets.";
    }

    // Meta Description card
    document.getElementById("metaDescText").textContent = data.meta_description || "Not found";
    const descBadge = document.getElementById("metaDescBadge");
    const descAnalysis = document.getElementById("metaDescAnalysis");
    const descLen = data.meta_description ? data.meta_description.length : 0;
    descBadge.textContent = `Length: ${descLen} characters`;
    
    if (descLen === 0) {
        setBadgeState(descBadge, "danger-badge");
        descAnalysis.textContent = "No meta description tag was found. Describe the page content briefly to optimize click-through rate.";
    } else if (descLen >= 50 && descLen <= 160) {
        setBadgeState(descBadge, "success-badge");
        descAnalysis.textContent = "Optimal description length! Your snippet fits nicely within search engine desktop viewports.";
    } else if (descLen < 50) {
        setBadgeState(descBadge, "warning-badge");
        descAnalysis.textContent = "Your description is too short. Provide details describing this specific page to entice users.";
    } else {
        setBadgeState(descBadge, "warning-badge");
        descAnalysis.textContent = "Meta description exceeds 160 characters. Search engines will truncate it with trailing ellipses.";
    }

    // Word Count card
    document.getElementById("wordCountText").textContent = data.word_count;
    const wordBadge = document.getElementById("wordCountBadge");
    const wordAnalysis = document.getElementById("wordCountAnalysis");
    
    if (data.word_count >= 300) {
        setBadgeState(wordBadge, "success-badge");
        wordBadge.textContent = "Satisfactory Depth";
        wordAnalysis.textContent = "Good textual depth. Search indexing algorithms favor long-form informative pages.";
    } else if (data.word_count >= 100) {
        setBadgeState(wordBadge, "warning-badge");
        wordBadge.textContent = "Low Depth";
        wordAnalysis.textContent = "Low textual content. Try to expand page descriptions to prevent thin content classifications.";
    } else {
        setBadgeState(wordBadge, "danger-badge");
        wordBadge.textContent = "Very Thin Content";
        wordAnalysis.textContent = "Critical warning: Content is very thin. Verify if this page contains rich body text.";
    }

    // H1 Heading card
    document.getElementById("h1CountText").textContent = data.h1_count;
    const h1Badge = document.getElementById("h1CountBadge");
    const h1Analysis = document.getElementById("h1CountAnalysis");
    
    if (data.h1_count === 1) {
        setBadgeState(h1Badge, "success-badge");
        h1Badge.textContent = "Perfect Structure";
        h1Analysis.textContent = "The page has exactly one primary H1 heading element. Outstanding structure!";
    } else if (data.h1_count > 1) {
        setBadgeState(h1Badge, "warning-badge");
        h1Badge.textContent = "Structure Alert";
        h1Analysis.textContent = "Multiple H1 headings detected. Consolidate into a single H1 to clarify semantic hierarchies.";
    } else {
        setBadgeState(h1Badge, "danger-badge");
        h1Badge.textContent = "Missing H1";
        h1Analysis.textContent = "Critical: Primary heading H1 is missing. Headings structure anchors indexing hierarchies.";
    }

    // 5. Panel 2: Heading Outline List
    const outlineTree = document.getElementById("headingsOutlineTree");
    outlineTree.innerHTML = "";
    const outlineData = data.headings_outline || [];
    
    if (outlineData.length === 0) {
        outlineTree.innerHTML = `
            <div class="no-results-fallback">
                <span>🌳</span>
                <p>No headings structure outline parsed from the webpage.</p>
            </div>
        `;
    } else {
        outlineData.forEach(heading => {
            const item = document.createElement("div");
            item.className = `heading-tree-item tag-${heading.tag}`;
            
            const tagIndicator = document.createElement("span");
            tagIndicator.className = "heading-tag-indicator";
            tagIndicator.textContent = heading.tag;
            
            const tagText = document.createElement("span");
            tagText.className = "heading-tag-text";
            tagText.textContent = heading.text;
            
            item.appendChild(tagIndicator);
            item.appendChild(tagText);
            outlineTree.appendChild(item);
        });
    }

    // 6. Panel 3: Links Auditor Table Setup
    allLinks = data.links.list || [];
    document.getElementById("totalLinks").textContent = data.links.total_count;
    document.getElementById("internalLinks").textContent = data.links.internal_count;
    document.getElementById("externalLinks").textContent = data.links.external_count;
    
    // Reset filters
    document.getElementById("linksSearchInput").value = "";
    document.getElementById("linksTypeFilter").value = "all";
    renderLinksTable(allLinks);

    // 7. Panel 4: Media Compliance Alt Grid Setup
    allImages = data.media.list || [];
    document.getElementById("totalImagesCount").textContent = data.media.total_count;
    document.getElementById("missingAltCount").textContent = data.media.missing_alt_count;
    document.getElementById("goodAltCount").textContent = data.media.total_count - data.media.missing_alt_count;
    
    // Reset chips
    document.querySelectorAll(".filter-chip").forEach(c => c.classList.remove("active"));
    document.querySelector("[data-filter='all']").classList.add("active");
    activeImageFilter = "all";
    renderImagesGrid(allImages);

    // Display container and smooth scroll
    resultsSection.classList.remove("hidden");
    resultsSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}

// Utility to switch badge styling cleanly
function setBadgeState(element, className) {
    element.className = "info-badge"; // Reset classes
    element.classList.add(className);
}

/* ==========================================================================
   LINKS AUDIT TABLE RENDERER
   ========================================================================== */
function renderLinksTable(linksToRender) {
    const tbody = document.getElementById("linksTableBody");
    tbody.innerHTML = "";

    if (linksToRender.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="3" style="text-align: center; color: var(--text-secondary); padding: 40px 0;">
                    No links parsed matching search filters.
                </td>
            </tr>
        `;
        return;
    }

    linksToRender.forEach(link => {
        const tr = document.createElement("tr");

        const tdText = document.createElement("td");
        tdText.textContent = link.text;

        const tdUrl = document.createElement("td");
        const a = document.createElement("a");
        a.href = link.href;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = link.href;
        tdUrl.appendChild(a);

        const tdType = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = `tag-badge ${link.type}`;
        badge.textContent = link.type;
        tdType.appendChild(badge);

        tr.appendChild(tdText);
        tr.appendChild(tdUrl);
        tr.appendChild(tdType);
        tbody.appendChild(tr);
    });
}

function filterLinks() {
    const searchVal = document.getElementById("linksSearchInput").value.toLowerCase();
    const typeFilter = document.getElementById("linksTypeFilter").value;

    const filtered = allLinks.filter(link => {
        const matchesSearch = link.text.toLowerCase().includes(searchVal) || link.href.toLowerCase().includes(searchVal);
        const matchesType = typeFilter === "all" || link.type === typeFilter;
        return matchesSearch && matchesType;
    });

    renderLinksTable(filtered);
}

/* ==========================================================================
   MEDIA COMPLIANCE GRID RENDERER
   ========================================================================== */
function renderImagesGrid(imagesToRender) {
    const grid = document.getElementById("imagesChecklistGrid");
    grid.innerHTML = "";

    if (imagesToRender.length === 0) {
        grid.innerHTML = `
            <div class="no-results-fallback" style="grid-column: 1/-1;">
                <span>📷</span>
                <p>No images found matching criteria.</p>
            </div>
        `;
        return;
    }

    imagesToRender.forEach(img => {
        const card = document.createElement("div");
        card.className = "image-audit-card";

        // Preview Box
        const previewBox = document.createElement("div");
        previewBox.className = "image-preview-box";

        // Attempt preview if URL is absolute and HTTP-compliant
        if (img.src && img.src.startsWith("http")) {
            const previewImg = document.createElement("img");
            previewImg.src = img.src;
            previewImg.alt = img.alt || "Audit Preview";
            
            previewImg.onerror = () => {
                previewImg.style.display = "none";
                const fallback = document.createElement("div");
                fallback.className = "image-fallback";
                fallback.textContent = "📷";
                previewBox.appendChild(fallback);
            };
            
            previewBox.appendChild(previewImg);
        } else {
            const fallback = document.createElement("div");
            fallback.className = "image-fallback";
            fallback.textContent = "📷";
            previewBox.appendChild(fallback);
        }

        // Overlay status badge
        const overlay = document.createElement("div");
        overlay.className = "card-status-overlay";
        const badge = document.createElement("span");
        badge.className = `info-badge ${img.has_alt ? "success-badge" : "danger-badge"}`;
        badge.textContent = img.has_alt ? "Alt OK" : "Missing Alt";
        overlay.appendChild(badge);
        previewBox.appendChild(overlay);

        // Details Panel
        const details = document.createElement("div");
        details.className = "image-details-box";

        const srcLink = document.createElement("a");
        srcLink.href = img.src;
        srcLink.target = "_blank";
        srcLink.rel = "noopener noreferrer";
        srcLink.className = "image-src-link";
        srcLink.textContent = img.src || "[No Image Source]";
        details.appendChild(srcLink);

        const altPanel = document.createElement("div");
        altPanel.className = `alt-description-panel ${img.has_alt ? "has-alt" : "missing-alt"}`;

        const altSpan = document.createElement("span");
        altSpan.textContent = "Alt Text Content";
        altPanel.appendChild(altSpan);

        const altP = document.createElement("p");
        altP.textContent = img.has_alt ? img.alt : "No description provided (violates accessibility guidelines).";
        altPanel.appendChild(altP);

        altPanel.appendChild(altP);
        details.appendChild(altPanel);

        card.appendChild(previewBox);
        card.appendChild(details);
        grid.appendChild(card);
    });
}

function filterImages() {
    const filtered = allImages.filter(img => {
        if (activeImageFilter === "all") return true;
        if (activeImageFilter === "missing") return !img.has_alt;
        if (activeImageFilter === "good") return img.has_alt;
        return true;
    });
    renderImagesGrid(filtered);
}

/* ==========================================================================
   ERROR DISPLAY
   ========================================================================== */
function showError(message) {
    const errorMessage = document.getElementById("errorMessage");
    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
}

/* ==========================================================================
   ENTER KEY EVENT LISTENER
   ========================================================================== */
document.getElementById("urlInput").addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        auditPage();
    }
});
