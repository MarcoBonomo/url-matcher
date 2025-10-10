URL Matcher - README
A powerful Streamlit application for intelligent URL matching and 404 redirect management with category-specific detection.

🌟 Features
Two Matching Modes
1. Web-migrations URL Matching (e.g., DCE1 → DCE2)
Perfect for website migrations and content restructuring
Matches URLs using a weighted scoring system:
URL similarity: 40%
Page Title similarity: 30%
H1 similarity: 30%
Adjustable match threshold (0.0 - 1.0)
2. Enhanced PDP → PLP 404-Matching
Advanced 404 fixing for e-commerce sites
Category-specific matching ensures product relevance
Two matching strategies:
Parent → Child Architecture (DCS, DCE1)
Flat Architecture (DCX, DCE2)
🚀 Key Capabilities
Category-Specific Detection
Automatically identifies and matches products within the same category:

Iluma, Iluma i, Terea, Bonds, Lil, Delia, Zyn
Veev, Veev One, Veev Now
Works across multiple languages (EN, IT, ES, FR, DE, RU, JP, AR)
Smart Matching Strategies
Parent → Child Architecture:

Parent directory matching with category filtering
Language-aware URL matching
Partial match detection (confidence ≤ 0.98)
Confidence scoring for match quality
Flat Architecture:

H1 counter detection (e.g., "Products (25)")
PLP identification via bracket numbers
Category-based PLP assignment
Enhanced Output
📊 Auto-sorted by confidence (high to low)
⚠️ Partial match flags
📈 Category-level statistics
🌍 Language detection
⏱️ Performance metrics (time, URLs/second)
📋 Installation

# Clone the repository
git clone <repository-url>

# Install dependencies
pip install streamlit pandas

# Run the application
streamlit run url_matcher.py
💡 Usage
Web-migrations Matching
Upload Files

Dataset A (original URLs)
Dataset B (new URLs)
Supports CSV, XLSX, XLS formats
Map Columns

URL (required)
Page Title (optional)
H1 (optional)
Configure

Set match threshold (default: 0.3)
Process

Click "Start Migrations Matching"
Download results as CSV
Enhanced 404 Matching
Upload Files

404 URLs dataset (broken links)
Existing URLs dataset (working pages)
Map Columns

URL (required)
Title & H1 (optional but recommended for better category detection)
Choose Strategy

Parent → Child: Best for hierarchical site structures
Flat Architecture: Best for flat URL structures with PLP counters
Process & Download

Review category statistics
Export matched redirects
📊 Output Format
Migrations Matching

Original URL, Destination URL, Match Score
404 Matching (Parent → Child)

404 URL, Redirect To, Status, Match Type, Confidence, Language, Category, Category Matches Available, Parent URL
404 Matching (Flat Architecture)

404 URL, Redirect To, Status, Match Type, Confidence, Original Category, Matched Category, PLP H1, Product Count, Language
🎯 Match Statuses
✅ MATCHED: High confidence match (>0.98 for Parent → Child)
⚠️ PARTIAL MATCH: Good match but lower confidence (≤0.98)
❌ NO MATCH: No suitable match found
🔧 Technical Details
Category Detection
Uses URL, title, and H1 content to identify product categories with support for:

English, Italian, Spanish, French, German
Russian, Japanese, Arabic (transliterated)
Language Detection
Extracts ISO 639-1 language codes from URL paths (e.g., /it/, /en/, /fr/)

Performance
Processes hundreds of URLs per second
Real-time performance metrics
Efficient category filtering
📝 Example Use Cases
Site Migration: Match old URLs to new site structure
404 Cleanup: Redirect broken product pages to category pages
E-commerce Restructuring: Maintain SEO value during catalog reorganization
Multi-language Sites: Category-aware matching across language versions
⚠️ Important Notes
Always verify column mappings before processing
H1 column required for Flat Architecture strategy
Higher confidence scores indicate better matches
Category detection works best with complete URL, title, and H1 data
🤝 Contributing
Contributions welcome! Please ensure:

Code follows existing patterns
New features include documentation
Test with sample datasets
📄 License
[MIT]

