import streamlit as st
import pandas as pd
from difflib import SequenceMatcher
from urllib.parse import urlparse
import io
import json
import time
from typing import List, Dict, Tuple
import re

def clean_text(text):
    """Clean text for comparison"""
    if pd.isna(text) or text is None:
        return ""
    return str(text).lower().strip()

def url_similarity(url1, url2):
    """Calculate URL similarity"""
    if pd.isna(url1) or pd.isna(url2):
        return 0.0
    
    url1_clean = clean_text(str(url1))
    url2_clean = clean_text(str(url2))
    
    if not url1_clean or not url2_clean:
        return 0.0
    
    return SequenceMatcher(None, url1_clean, url2_clean).ratio()

def text_similarity(text1, text2):
    """Calculate text similarity"""
    text1_clean = clean_text(text1)
    text2_clean = clean_text(text2)
    
    if not text1_clean or not text2_clean:
        return 0.0
    
    return SequenceMatcher(None, text1_clean, text2_clean).ratio()

def extract_product_category(url, title="", h1=""):
    """
    Extract product category from URL, title, or H1 to ensure same-category matching.
    Returns the detected category or None if not found.
    """
    combined_text = f"{url} {title} {h1}".lower()
    
    # Define product categories with their variations
    categories = {
        'iluma': ['iluma'],
        'iluma-i': ['iluma-i', 'iluma i'],
        'terea': ['terea'],
        'bonds': ['bonds'],
        'lil': ['lil'],
        'delia': ['delia'],
        'zyn': ['zyn'],
        'veev-one': ['veev-one', 'veev one'],
        'veev-now': ['veev-now', 'veev now'],
        'veev': ['veev']  # Keep this after specific veev variants
    }
    
    # Check for category matches (prioritize more specific categories first)
    for category, variations in categories.items():
        for variation in variations:
            if variation in combined_text:
                return category
    
    return None

def is_plp_by_h1_counter(h1):
    """
    Identify Product Listing Pages (PLPs) by looking for numbers in brackets in H1.
    Examples: "Products (6)", "Accessori IQOS (25)", "Items Available (12)"
    
    Returns: (is_plp: bool, count: int or None)
    """
    if pd.isna(h1) or h1 is None:
        return False, None
    
    h1_text = clean_text(str(h1))
    
    # Look for numbers in brackets/parentheses
    bracket_pattern = r'\((\d+)\)'
    matches = re.findall(bracket_pattern, h1_text)
    
    if matches:
        # Get the last number found (most likely to be product count)
        count = int(matches[-1])
        return True, count
    
    return False, None

def is_plp_by_smart_logic(url, title, h1, description):
    """
    Smart logic to identify Product Listing Pages (PLPs) using URL, title, H1 and description.
    Works across main languages: EN, IT, ES, RU, FR, DE, JP, Arabic
    
    Returns: (is_plp: bool, confidence: float, detection_method: str)
    """
    
    # Convert all inputs to lowercase strings for analysis
    url_text = clean_text(url)
    title_text = clean_text(title)
    h1_text = clean_text(h1)
    desc_text = clean_text(description)
    
    confidence = 0.0
    detection_methods = []
    
    # 1. URL Pattern Analysis - High confidence indicators
    url_plp_patterns = [
        # English
        r'/category/', r'/categories/', r'/shop/', r'/products/', r'/collection/',
        r'/browse/', r'/listing/', r'/catalog/', r'/search/', r'/filter/',
        r'/all-products/', r'/view-all/', r'/product-category/',
        
        # Italian
        r'/categoria/', r'/categorie/', r'/negozio/', r'/prodotti/', r'/collezione/',
        r'/sfoglia/', r'/elenco/', r'/catalogo/', r'/cerca/', r'/filtro/',
        r'/tutti-prodotti/', r'/vedi-tutto/',
        
        # Spanish
        r'/categoria/', r'/categorias/', r'/tienda/', r'/productos/', r'/coleccion/',
        r'/navegar/', r'/listado/', r'/catalogo/', r'/buscar/', r'/filtrar/',
        r'/todos-productos/', r'/ver-todo/',
        
        # French
        r'/categorie/', r'/categories/', r'/boutique/', r'/produits/', r'/collection/',
        r'/parcourir/', r'/liste/', r'/catalogue/', r'/rechercher/', r'/filtrer/',
        r'/tous-produits/', r'/voir-tout/',
        
        # German
        r'/kategorie/', r'/kategorien/', r'/shop/', r'/produkte/', r'/kollektion/',
        r'/durchsuchen/', r'/liste/', r'/katalog/', r'/suchen/', r'/filtern/',
        r'/alle-produkte/', r'/alle-anzeigen/',
        
        # Russian (transliterated)
        r'/kategoriya/', r'/kategorii/', r'/magazin/', r'/produkty/', r'/kollektsiya/',
        r'/prosmotr/', r'/spisok/', r'/katalog/', r'/poisk/', r'/filtr/',
        
        # Japanese (romanized)
        r'/category/', r'/shop/', r'/products/', r'/shouhin/', r'/ichiran/',
        r'/kensaku/', r'/subete/',
        
        # Arabic (transliterated)
        r'/qism/', r'/aqsam/', r'/matjar/', r'/muntajat/', r'/majmua/',
        r'/tasfih/', r'/qaima/', r'/katalog/', r'/bahth/',
    ]
    
    # Check URL patterns
    url_matches = sum(1 for pattern in url_plp_patterns if re.search(pattern, url_text))
    if url_matches > 0:
        confidence += 0.4
        detection_methods.append(f"URL_PATTERN({url_matches})")
    
    # 2. H1 Analysis - Check for numbers in parentheses like "(1)", "(25)", etc.
    h1_number_pattern = r'\(\d+\)'
    if re.search(h1_number_pattern, h1_text):
        confidence += 0.3
        detection_methods.append("H1_NUMBER_COUNT")
    
    # 3. Title and Description Analysis - Plural/Range indicators
    plp_keywords_multilang = {
        # English
        'en': ['products', 'items', 'collection', 'range', 'selection', 'categories', 
               'all', 'browse', 'shop', 'catalog', 'results', 'filters', 'showing'],
        
        # Italian
        'it': ['prodotti', 'articoli', 'collezione', 'gamma', 'selezione', 'categorie',
               'tutti', 'sfoglia', 'negozio', 'catalogo', 'risultati', 'filtri', 'mostra'],
        
        # Spanish
        'es': ['productos', 'articulos', 'coleccion', 'gama', 'seleccion', 'categorias',
               'todos', 'navegar', 'tienda', 'catalogo', 'resultados', 'filtros', 'mostrando'],
        
        # French
        'fr': ['produits', 'articles', 'collection', 'gamme', 'selection', 'categories',
               'tous', 'parcourir', 'boutique', 'catalogue', 'resultats', 'filtres', 'affichage'],
        
        # German
        'de': ['produkte', 'artikel', 'kollektion', 'sortiment', 'auswahl', 'kategorien',
               'alle', 'durchsuchen', 'shop', 'katalog', 'ergebnisse', 'filter', 'anzeige'],
        
        # Russian
        'ru': ['produkty', 'tovary', 'kollektsiya', 'assortiment', 'vybor', 'kategorii',
               'vse', 'prosmotr', 'magazin', 'katalog', 'rezultaty', 'filtry', 'pokazat'],
        
        # Japanese (romanized)
        'jp': ['shouhin', 'seihin', 'korekushon', 'shurui', 'sentaku', 'kategori',
               'subete', 'ichiran', 'shoppu', 'katarogu', 'kekka', 'firuta'],
        
        # Arabic (transliterated)
        'ar': ['muntajat', 'ashya', 'majmua', 'tanwi', 'ikhtiyar', 'aqsam',
               'jamii', 'tasfih', 'matjar', 'katalog', 'nataij', 'tasnih']
    }
    
    # Combine title and description for analysis
    combined_text = f"{title_text} {desc_text}"
    
    # Check for plural/range keywords in any language
    keyword_matches = 0
    for lang, keywords in plp_keywords_multilang.items():
        for keyword in keywords:
            if keyword in combined_text:
                keyword_matches += 1
    
    if keyword_matches > 0:
        confidence += min(0.25, keyword_matches * 0.05)  # Cap at 0.25, increment by 0.05
        detection_methods.append(f"KEYWORDS({keyword_matches})")
    
    # 4. Plural Detection - Advanced pattern matching
    plural_patterns = [
        # English plurals
        r'\b\w+s\b', r'\b\w+ies\b', r'\b\w+es\b',
        # Italian plurals  
        r'\b\w+i\b', r'\b\w+e\b',
        # Spanish plurals
        r'\b\w+os\b', r'\b\w+as\b',
        # French plurals
        r'\b\w+s\b', r'\b\w+x\b',
        # German plurals
        r'\b\w+e\b', r'\b\w+er\b', r'\b\w+en\b',
    ]
    
    plural_count = 0
    for pattern in plural_patterns:
        plural_count += len(re.findall(pattern, combined_text))
    
    # Normalize plural score (more plurals = higher PLP likelihood)
    if plural_count > 5:  # Threshold for significant plural usage
        confidence += 0.15
        detection_methods.append(f"PLURALS({plural_count})")
    
    # 5. Range/Number indicators
    range_patterns = [
        r'\b\d+\s*-\s*\d+\b',  # "1-25", "10 - 50"
        r'\bfrom\s+\d+\b', r'\bda\s+\d+\b', r'\bde\s+\d+\b',  # "from 10", "da 5", "de 20"
        r'\bover\s+\d+\b', r'\boltre\s+\d+\b', r'\bmás\s+de\s+\d+\b',  # "over 100", "oltre 50"
        r'\b\d+\+\b',  # "25+"
        r'\btotal\b', r'\btotale\b', r'\btotal\b', r'\binsgesamt\b'  # total indicators
    ]
    
    range_matches = sum(1 for pattern in range_patterns if re.search(pattern, combined_text))
    if range_matches > 0:
        confidence += 0.2
        detection_methods.append(f"RANGES({range_matches})")
    
    # 6. URL Structure Analysis - PLPs typically have shorter, more generic paths
    url_segments = [seg for seg in url_text.split('/') if seg]
    if len(url_segments) <= 5 and any(seg in ['shop', 'category', 'products', 'negozio', 'categoria', 
                                              'prodotti', 'tienda', 'productos', 'boutique', 'produits'] 
                                     for seg in url_segments):
        confidence += 0.1
        detection_methods.append("URL_STRUCTURE")
    
    # 7. Special PLP indicators in title/H1
    special_plp_indicators = [
        # English
        'shop all', 'view all', 'browse', 'collection', 'catalog', 
        # Italian
        'vedi tutto', 'sfoglia tutto', 'collezione completa', 'catalogo',
        # Spanish  
        'ver todo', 'navegar todo', 'colección completa', 'catálogo',
        # French
        'voir tout', 'parcourir tout', 'collection complète', 'catalogue',
        # German
        'alle anzeigen', 'durchsuchen', 'vollständige kollektion', 'katalog',
        # Universal
        'sale', 'ofertas', 'saldi', 'soldes', 'angebote'
    ]
    
    special_matches = sum(1 for indicator in special_plp_indicators 
                         if indicator in f"{title_text} {h1_text}")
    if special_matches > 0:
        confidence += 0.15
        detection_methods.append(f"SPECIAL_INDICATORS({special_matches})")
    
    # Final decision logic
    is_plp = confidence >= 0.3
    detection_method = " + ".join(detection_methods) if detection_methods else "NO_INDICATORS"
    
    return is_plp, min(confidence, 1.0), detection_method

def calculate_match_score(row_a, row_b, url_col_a, url_col_b, title_col_a=None, title_col_b=None, h1_col_a=None, h1_col_b=None):
    """Calculate match score based on available columns"""
    
    # URL similarity (always 40%)
    url_sim = url_similarity(row_a.get(url_col_a), row_b.get(url_col_b))
    
    # Initialize similarities
    title_sim = 0.0
    h1_sim = 0.0
    
    # Calculate title similarity if both columns exist and have data
    if (title_col_a and title_col_b and 
        title_col_a in row_a and title_col_b in row_b and 
        pd.notna(row_a.get(title_col_a)) and pd.notna(row_b.get(title_col_b))):
        title_sim = text_similarity(row_a.get(title_col_a), row_b.get(title_col_b))
    
    # Calculate H1 similarity if both columns exist and have data
    if (h1_col_a and h1_col_b and 
        h1_col_a in row_a and h1_col_b in row_b and 
        pd.notna(row_a.get(h1_col_a)) and pd.notna(row_b.get(h1_col_b))):
        h1_sim = text_similarity(row_a.get(h1_col_a), row_b.get(h1_col_b))
    
    # Calculate weighted score: URL 40%, Title 30%, H1 30%
    total_score = (url_sim * 0.4) + (title_sim * 0.3) + (h1_sim * 0.3)
    
    return round(total_score, 3)

def find_matches(df_a, df_b, url_col_a, url_col_b, title_col_a=None, title_col_b=None, h1_col_a=None, h1_col_b=None, threshold=0.3):
    """Find best matches between datasets"""
    
    results = []
    
    for idx_a, row_a in df_a.iterrows():
        best_match_url = None
        best_match_score = 0.0
        
        # Get original URL
        original_url = str(row_a.get(url_col_a, ''))
        
        # Find best match in dataset B
        for idx_b, row_b in df_b.iterrows():
            score = calculate_match_score(row_a, row_b, url_col_a, url_col_b, title_col_a, title_col_b, h1_col_a, h1_col_b)
            
            if score > best_match_score and score >= threshold:
                best_match_score = score
                best_match_url = str(row_b.get(url_col_b, ''))
        
        # Determine final destination URL
        if best_match_url:
            destination_url = best_match_url
            match_score = best_match_score
        else:
            destination_url = "NO MATCH FOUND"
            match_score = 0.0
        
        results.append({
            'Original URL': original_url,
            'Destination URL': destination_url,
            'Match Score': match_score
        })
    
    return pd.DataFrame(results)

def extract_language_from_url(url):
    """Extract language code from URL"""
    if not url or pd.isna(url):
        return None
    
    url = str(url).lower()
    parsed = urlparse(url)
    path_parts = parsed.path.strip('/').split('/')
    
    # Common language codes (ISO 639-1)
    language_codes = {
        'en', 'it', 'de', 'fr', 'es', 'pt', 'nl', 'ru', 'ja', 'ko', 
        'zh', 'ar', 'hi', 'tr', 'pl', 'sv', 'da', 'no', 'fi', 'cs',
        'hu', 'ro', 'bg', 'hr', 'sk', 'sl', 'et', 'lv', 'lt', 'el',
        'he', 'th', 'vi', 'id', 'ms', 'tl', 'sw', 'ca', 'eu', 'gl'
    }
    
    # Check if first path segment is a language code
    if path_parts and len(path_parts[0]) == 2 and path_parts[0] in language_codes:
        return path_parts[0]
    
    return None

def get_parent_directory_url(url):
    """
    Extract parent directory URL from a given URL with improved logic
    
    Examples:
    https://it.iqos.com/it/servizi/assistenza/iqos-iluma-dispositivi-faqs
    -> https://it.iqos.com/it/servizi/assistenza/
    
    https://it.iqos.com/it/shop-online/acquista-iluma/accessori-iluma/iluma-cover-laterale-alluminio
    -> https://it.iqos.com/it/shop-online/acquista-iluma/accessori-iluma/
    """
    if not url or pd.isna(url):
        return None, None
    
    url = str(url).strip()
    
    # Parse the URL
    try:
        parsed = urlparse(url)
        path = parsed.path.rstrip('/')
        
        # If there's no path or only root path, return None
        if not path or path == '/':
            return None, None
        
        # Split path and remove last segment
        path_parts = path.split('/')
        if len(path_parts) <= 2:  # ['', 'it'] for example
            return None, None
        
        # Remove the last part and reconstruct (parent directory)
        parent_path = '/'.join(path_parts[:-1]) + '/'
        parent_url = f"{parsed.scheme}://{parsed.netloc}{parent_path}"
        
        # Remove one more level for upper parent directory
        upper_parent_url = None
        if len(path_parts) > 3:  # Ensure we have enough levels
            upper_parent_path = '/'.join(path_parts[:-2]) + '/'
            upper_parent_url = f"{parsed.scheme}://{parsed.netloc}{upper_parent_path}"
        
        return parent_url, upper_parent_url
        
    except Exception:
        return None, None

def find_parent_directory_matches(df_404s, df_existing, url_col_404, url_col_existing, title_col_404=None, title_col_existing=None, h1_col_404=None, h1_col_existing=None):
    """
    Enhanced parent directory matching with category-specific logic
    Always matches products with the same category of products
    """
    matches = []
    
    # Create a set of existing URLs for faster lookup
    existing_urls_set = set(df_existing[url_col_existing].astype(str).str.lower())
    existing_urls_dict = {url.lower(): url for url in df_existing[url_col_existing].astype(str)}
    
    for idx, row in df_404s.iterrows():
        original_url = str(row.get(url_col_404, ''))
        original_title = str(row.get(title_col_404, '')) if title_col_404 else ''
        original_h1 = str(row.get(h1_col_404, '')) if h1_col_404 else ''
        
        # Extract category from 404 URL
        original_category = extract_product_category(original_url, original_title, original_h1)
        
        # A) Language folder matching
        original_lang = extract_language_from_url(original_url)
        
        parent_url, upper_parent_url = get_parent_directory_url(original_url)
        
        match_found = False
        match_type = "NO MATCH"
        final_url = "NO MATCH"
        confidence = 0.0
        
        # B) Category-specific matching - Filter existing URLs by category first
        category_filtered_urls = set()
        if original_category:
            for existing_url in existing_urls_set:
                existing_row = df_existing[df_existing[url_col_existing].str.lower() == existing_url].iloc[0]
                existing_title = str(existing_row.get(title_col_existing, '')) if title_col_existing else ''
                existing_h1 = str(existing_row.get(h1_col_existing, '')) if h1_col_existing else ''
                
                existing_category = extract_product_category(existing_url, existing_title, existing_h1)
                
                # Only include URLs from the same category
                if existing_category == original_category:
                    category_filtered_urls.add(existing_url)
        else:
            # If no category detected, use all URLs
            category_filtered_urls = existing_urls_set
        
        # C) Parent directory match logic with category filtering
        if parent_url:
            parent_url_lower = parent_url.lower()
            parent_lang = extract_language_from_url(parent_url)
            
            # Check if parent directory exists, language matches, and category matches
            if parent_url_lower in category_filtered_urls:
                if original_lang is None or parent_lang is None or original_lang == parent_lang:
                    match_found = True
                    match_type = "PARENT_DIRECTORY_CATEGORY_MATCH"
                    final_url = existing_urls_dict[parent_url_lower]
                    confidence = 0.95
            
            # If parent not found, try upper parent directory with category filtering
            if not match_found and upper_parent_url:
                upper_parent_url_lower = upper_parent_url.lower()
                upper_parent_lang = extract_language_from_url(upper_parent_url)
                
                if upper_parent_url_lower in category_filtered_urls:
                    if original_lang is None or upper_parent_lang is None or original_lang == upper_parent_lang:
                        match_found = True
                        match_type = "UPPER_PARENT_DIRECTORY_CATEGORY_MATCH"
                        final_url = existing_urls_dict[upper_parent_url_lower]
                        confidence = 0.85
            
            # If still no match, try language-specific matching with similarity within category
            if not match_found and original_lang:
                best_similarity = 0.0
                best_match = None
                
                for existing_url in category_filtered_urls:
                    existing_lang = extract_language_from_url(existing_url)
                    
                    # Only match URLs with the same language and category
                    if existing_lang == original_lang:
                        similarity = SequenceMatcher(None, parent_url_lower, existing_url).ratio()
                        if similarity > best_similarity and similarity > 0.7:
                            best_similarity = similarity
                            best_match = existing_url
                
                if best_match:
                    match_found = True
                    match_type = "PARENT_SIMILAR_LANG_CATEGORY_MATCH"
                    final_url = existing_urls_dict[best_match]
                    confidence = best_similarity
        
        matches.append({
            'original_url': original_url,
            'parent_url': parent_url,
            'upper_parent_url': upper_parent_url,
            'destination_url': final_url,
            'match_type': match_type,
            'confidence': confidence,
            'original_language': original_lang,
            'original_category': original_category,
            'category_matches_available': len(category_filtered_urls)
        })
    
    return matches

def find_h1_counter_matches(df_404s, df_existing, url_col_404, url_col_existing, h1_col_existing, title_col_404=None, h1_col_404=None):
    """
    H1s Product Counter matching strategy.
    Looks for PLPs that have numbers in brackets in H1, then matches 404s with same category PLPs.
    """
    matches = []
    
    # Step 1: Find all PLPs using H1 counter detection
    plp_candidates = []
    for idx, row in df_existing.iterrows():
        h1 = str(row.get(h1_col_existing, ''))
        is_plp, count = is_plp_by_h1_counter(h1)
        
        if is_plp:
            url = str(row.get(url_col_existing, ''))
            title = str(row.get('title', '')) if 'title' in row else ''
            
            # Extract category for this PLP
            category = extract_product_category(url, title, h1)
            
            plp_candidates.append({
                'url': url,
                'h1': h1,
                'title': title,
                'count': count,
                'category': category,
                'language': extract_language_from_url(url)
            })
    
    # Step 2: Match each 404 URL with appropriate PLP from same category
    for idx, row in df_404s.iterrows():
        original_url = str(row.get(url_col_404, ''))
        original_title = str(row.get(title_col_404, '')) if title_col_404 else ''
        original_h1 = str(row.get(h1_col_404, '')) if h1_col_404 else ''
        original_lang = extract_language_from_url(original_url)
        
        # Extract category from 404 URL
        original_category = extract_product_category(original_url, original_title, original_h1)
        
        match_found = False
        best_match = None
        best_score = 0.0
        
        # Find best matching PLP with same category and language
        for plp in plp_candidates:
            score = 0.0
            
            # Category match is mandatory
            if original_category and plp['category'] == original_category:
                score += 0.6  # High score for category match
                
                # Language match bonus
                if original_lang and plp['language'] == original_lang:
                    score += 0.3
                
                # URL similarity bonus
                url_sim = url_similarity(original_url, plp['url'])
                score += url_sim * 0.1
                
                if score > best_score:
                    best_score = score
                    best_match = plp
                    match_found = True
        
        # If no category match found, try any PLP with same language
        if not match_found and original_lang:
            for plp in plp_candidates:
                if plp['language'] == original_lang:
                    score = 0.4  # Lower score for no category match
                    url_sim = url_similarity(original_url, plp['url'])
                    score += url_sim * 0.2
                    
                    if score > best_score:
                        best_score = score
                        best_match = plp
                        match_found = True
        
        # Prepare result
        if match_found and best_score > 0.5:  # Minimum threshold
            matches.append({
                'original_url': original_url,
                'destination_url': best_match['url'],
                'match_type': 'H1_COUNTER_PLP_MATCH',
                'confidence': best_score,
                'original_category': original_category,
                'matched_category': best_match['category'],
                'plp_h1': best_match['h1'],
                'plp_count': best_match['count'],
                'original_language': original_lang
            })
        else:
            matches.append({
                'original_url': original_url,
                'destination_url': 'NO MATCH FOUND',
                'match_type': 'NO MATCH',
                'confidence': 0.0,
                'original_category': original_category,
                'matched_category': None,
                'plp_h1': None,
                'plp_count': None,
                'original_language': original_lang
            })
    
    return matches, len(plp_candidates)


def load_file(uploaded_file):
    """Load uploaded file"""
    try:
        if uploaded_file.name.endswith('.csv'):
            return pd.read_csv(uploaded_file)
        elif uploaded_file.name.endswith(('.xlsx', '.xls')):
            return pd.read_excel(uploaded_file)
        else:
            st.error("Unsupported file format")
            return None
    except Exception as e:
        st.error(f"Error loading file: {str(e)}")
        return None

def main():
    # Page config
    st.set_page_config(page_title="URL Matchmaker 💘 + Enhanced 404 Matcher 🤖", layout="wide")
    
    # Sidebar content - removed OpenAI API key section
    with st.sidebar:
        st.markdown("""
        # 🔍 URL Matchmaker + Enhanced 404 Matcher!
        
        **Two powerful tools in one:**
        
        **A) Web-migrations URL Matching (e.g. DCE1 > DCE2)**
        
        **B) Enhanced PDP > PLP 404-Matching with smart-logic**
        
        ---
        """)
        
        st.markdown("⚙️ **Migrations Matching Settings:**")
        threshold = st.slider("Match Threshold", 0.0, 1.0, 0.3, 0.05)
        
        st.markdown("""
        ---
        
        # 🎯 Matching Logic:
        
        ## Migrations: 🔗 URL: 40% 📋 Meta Title: 30% 📝 H1: 30%
        
        ## 404 Matching: 🤖 Smart Category-Specific Detection + Parent Directory Logic
        
        Our scientific love formula for URL compatibility! 💘
        """)
    
    # Main content
    st.title("🔗 URL Matchmaker 💘 + Enhanced 404 Matcher 🤖")
    
    # Mode selection
    matching_mode = st.radio(
        "Choose Matching Mode:",
        ["Web-migrations URL Matching (e.g. DCE1 > DCE2)", "Enhanced PDP > PLP 404-Matching"],
        help="Migrations: Best for website migrations. Enhanced: Best for e-commerce 404 fixing with category-specific matching."
    )
    
    if matching_mode == "Web-migrations URL Matching (e.g. DCE1 > DCE2)":
        st.markdown("Automatically matches old URLs to new ones during website migrations by comparing URL structure, titles, and headings. Please use 'Enhanced PDP > PLP 404-Matching' for 404 mapping.")
        
        # File upload for classic matching
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📁 Dataset A (Original)")
            file_a = st.file_uploader("Upload Dataset A", type=['csv', 'xlsx', 'xls'], key="classic_file_a")
        
        with col2:
            st.subheader("📁 Dataset B (Destination)")
            file_b = st.file_uploader("Upload Dataset B", type=['csv', 'xlsx', 'xls'], key="classic_file_b")
        
        # Important notice
        st.markdown("""
        ---
        <div style="border: 2px solid #ffa500; padding: 15px; border-radius: 8px; background-color: #fffaf0; margin: 15px 0;">
            <p style="color: #cc8800; margin: 0; font-size: 16px; font-weight: 500;">
                🚨 IMPORTANT NOTICE: Check your column mappings below like your life depends on it! One wrong match and this 'super advanced' app will crash harder than a Windows 95 computer. We built smart algorithms, not a mind reader! 🤖💥
            </p>
        </div>
        
        ---
        """, unsafe_allow_html=True)
        
        # Process files for classic matching
        if file_a and file_b:
            df_a = load_file(file_a)
            df_b = load_file(file_b)
            
            if df_a is not None and df_b is not None:
                st.success(f"✅ Loaded: Dataset A ({len(df_a)} rows) | Dataset B ({len(df_b)} rows)")
                
                # Column mapping
                st.subheader("🔧 Column Mapping")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**Dataset A**")
                    url_col_a = st.selectbox("URL", df_a.columns, key="classic_url_a")
                    title_col_a = st.selectbox("Page Title", ["None"] + list(df_a.columns), key="classic_title_a")
                    h1_col_a = st.selectbox("H1", ["None"] + list(df_a.columns), key="classic_h1_a")
                
                with col2:
                    st.markdown("**Dataset B**")
                    url_col_b = st.selectbox("URL", df_b.columns, key="classic_url_b")
                    title_col_b = st.selectbox("Page Title", ["None"] + list(df_b.columns), key="classic_title_b")
                    h1_col_b = st.selectbox("H1", ["None"] + list(df_b.columns), key="classic_h1_b")
                
                # Convert "None" selections to None
                title_col_a = None if title_col_a == "None" else title_col_a
                h1_col_a = None if h1_col_a == "None" else h1_col_a
                title_col_b = None if title_col_b == "None" else title_col_b
                h1_col_b = None if h1_col_b == "None" else h1_col_b
                
                # Match button
                if st.button("🚀 Start Migrations Matching", type="primary"):
                    with st.spinner("Finding matches..."):
                        results_df = find_matches(
                            df_a, df_b, url_col_a, url_col_b, 
                            title_col_a, title_col_b, h1_col_a, h1_col_b, threshold
                        )
                    
                    # Display results
                    st.subheader("📊 Results")
                    
                    # Summary metrics
                    total_urls = len(results_df)
                    matched_urls = len(results_df[results_df['Match Score'] > 0])
                    
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Total URLs", total_urls)
                    col2.metric("Matched URLs", matched_urls)
                    col3.metric("No Matches", total_urls - matched_urls)
                    
                    # Results table
                    st.dataframe(results_df, use_container_width=True)
                    
                    # Download button
                    csv_buffer = io.StringIO()
                    results_df.to_csv(csv_buffer, index=False)
                    csv_data = csv_buffer.getvalue()
                    
                    st.download_button(
                        label="📥 Download Results (CSV)",
                        data=csv_data,
                        file_name=f"url_matches_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
        else:
            st.info("👆 Drop files & watch magic! ✨")
    
    else:  # Enhanced PDP > PLP 404-Matching mode
        st.markdown("**Enhanced 404 matching with category-specific detection. Ensures Iluma matches with Iluma, Terea with Terea, etc.**")
        
        # File upload for Enhanced matching - Updated for 404 matching
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📁 404 URLs Dataset")
            file_404s = st.file_uploader("Upload 404/Broken URLs", type=['csv', 'xlsx', 'xls'], key="enhanced_404_file")
        
        with col2:
            st.subheader("📁 Existing URLs Dataset")
            file_existing = st.file_uploader("Upload Working/Existing URLs", type=['csv', 'xlsx', 'xls'], key="enhanced_existing_file")
        
        # Process files for Enhanced 404 matching
        if file_404s and file_existing:
            df_404s = load_file(file_404s)
            df_existing = load_file(file_existing)
            
            if df_404s is not None and df_existing is not None:
                st.success(f"✅ Loaded: 404 URLs ({len(df_404s)} rows) | Existing URLs ({len(df_existing)} rows)")
                
                # Column mapping for Enhanced 404 matching
                st.subheader("🔧 Column Mapping")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**404 URLs Dataset**")
                    url_col_404 = st.selectbox("URL", df_404s.columns, key="enhanced_url_404")
                    title_col_404 = st.selectbox("Page Title", ["None"] + list(df_404s.columns), key="enhanced_title_404")
                    h1_col_404 = st.selectbox("H1", ["None"] + list(df_404s.columns), key="enhanced_h1_404")
                
                with col2:
                    st.markdown("**Existing URLs Dataset**")
                    url_col_existing = st.selectbox("URL", df_existing.columns, key="enhanced_url_existing")
                    title_col_existing = st.selectbox("Page Title", ["None"] + list(df_existing.columns), key="enhanced_title_existing")
                    h1_col_existing = st.selectbox("H1", ["None"] + list(df_existing.columns), key="enhanced_h1_existing")
                
                # Convert "None" selections to None
                title_col_404 = None if title_col_404 == "None" else title_col_404
                title_col_existing = None if title_col_existing == "None" else title_col_existing
                h1_col_404 = None if h1_col_404 == "None" else h1_col_404
                h1_col_existing = None if h1_col_existing == "None" else h1_col_existing
                
                # Advanced matching options
                st.subheader("🎯 Matching Strategy")
                matching_strategy = st.radio(
                    "Choose matching approach:",
                    ["Parent > Child Architecture (DCS, DCE1)", "Flat Architecture (DCX, DCE2)"],
                    help="Parent > Child: Matches with parent folders, category-specific. Flat Architecture: Finds PLPs with numbers in H1 brackets like 'Products (25)' and matches by category."
                )
                
                # Match button for 404 matching
                if st.button("🚀 Start Enhanced PDP > PLP 404-Matching", type="primary"):
                    # START TIME TRACKING
                    start_time = time.time()
                    
                    if matching_strategy == "Parent > Child Architecture (DCS, DCE1)":
                        # Enhanced Parent Directory Matching with category-specific logic
                        st.subheader("🔍 Enhanced PDP > PLP 404-Matching with Category Detection")
                        with st.spinner("🔗 Finding parent directory matches with category-specific logic..."):
                            parent_matches = find_parent_directory_matches(
                                df_404s, df_existing, url_col_404, url_col_existing,
                                title_col_404, title_col_existing, h1_col_404, h1_col_existing
                            )
                        
                        # END TIME TRACKING
                        end_time = time.time()
                        total_time = end_time - start_time
                        urls_per_second = len(df_404s) / total_time if total_time > 0 else 0
                        
                        # Output results
                        st.subheader("📊 Final Enhanced PDP > PLP 404-Matching Results")
                        
                        # Prepare final results
                        final_results = []
                        category_stats = {}
                        for match in parent_matches:
                            # ENHANCEMENT 1: Apply PARTIAL MATCH logic for Parent > Child Architecture
                            if match['match_type'] != 'NO MATCH':
                                if match['confidence'] <= 0.98:
                                    status = "⚠️ PARTIAL MATCH"
                                else:
                                    status = "✅ MATCHED"
                            else:
                                status = "❌ NO MATCH"
                            
                            # Track category stats
                            cat = match.get('original_category', 'Unknown')
                            if cat not in category_stats:
                                category_stats[cat] = {'total': 0, 'matched': 0}
                            category_stats[cat]['total'] += 1
                            if status in ["✅ MATCHED", "⚠️ PARTIAL MATCH"]:
                                category_stats[cat]['matched'] += 1
                            
                            final_results.append({
                                '404 URL': match['original_url'],
                                'Redirect To': match['destination_url'],
                                'Status': status,
                                'Match Type': match['match_type'],
                                'Confidence': f"{match['confidence']:.2f}" if match['confidence'] > 0 else "0.00",
                                'Language': match['original_language'] if match['original_language'] else 'N/A',
                                'Category': match.get('original_category', 'N/A'),
                                'Category Matches Available': match.get('category_matches_available', 0),
                                'Parent URL': match['parent_url'] if match['parent_url'] else 'N/A'
                            })
                        
                        if final_results:
                            results_df = pd.DataFrame(final_results)
                            
                            # ENHANCEMENT 1: Sort by confidence level (high to low)
                            # Convert confidence column to numeric for sorting
                            results_df['Confidence_Numeric'] = pd.to_numeric(results_df['Confidence'])
                            results_df = results_df.sort_values('Confidence_Numeric', ascending=False)
                            results_df = results_df.drop('Confidence_Numeric', axis=1)  # Remove temporary column
                            
                            # Summary metrics with timing
                            total_404s = len(results_df)
                            successful_matches = len(results_df[results_df['Status'].isin(['✅ MATCHED', '⚠️ PARTIAL MATCH'])])
                            
                            col1, col2, col3, col4, col5, col6 = st.columns(6)
                            with col1:
                                st.metric("Total 404s", total_404s)
                            with col2:
                                st.metric("✅ Matched", successful_matches)
                            with col3:
                                match_rate = round((successful_matches / total_404s) * 100, 1) if total_404s > 0 else 0
                                st.metric("Match Rate", f"{match_rate}%")
                            with col4:
                                categories_detected = len([k for k in category_stats.keys() if k != 'Unknown'])
                                st.metric("Categories Detected", categories_detected)
                            with col5:
                                st.metric("⏱️ Total Time", f"{total_time:.2f}s")
                            with col6:
                                st.metric("🚀 URLs/Second", f"{urls_per_second:.1f}")
                            
                            # Category breakdown
                            st.success("📊 **Category Matching Breakdown:**")
                            for category, stats in category_stats.items():
                                if category != 'Unknown' or stats['total'] > 0:
                                    cat_rate = round((stats['matched'] / stats['total']) * 100, 1) if stats['total'] > 0 else 0
                                    st.write(f"**{category}**: {stats['matched']}/{stats['total']} matched ({cat_rate}%)")
                            
                            # Results table
                            st.dataframe(results_df, use_container_width=True)
                            
                            # Download results
                            csv = results_df.to_csv(index=False)
                            st.download_button(
                                label="📥 Download Enhanced PDP > PLP 404-Matching Results (CSV)",
                                data=csv,
                                file_name=f"404_matches_category_specific_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                mime="text/csv"
                            )
                    
                    elif matching_strategy == "Flat Architecture (DCX, DCE2)":
                        # H1s Product Counter matching
                        st.subheader("🔢 H1s Product Counter Matching")
                        
                        if not h1_col_existing:
                            st.error("H1 column is required for Flat Architecture (DCX, DCE2) matching strategy")
                        else:
                            with st.spinner("🔍 Finding PLPs with H1 counters and matching by category..."):
                                h1_matches, plp_count = find_h1_counter_matches(
                                    df_404s, df_existing, url_col_404, url_col_existing, h1_col_existing,
                                    title_col_404, h1_col_404
                                )
                            
                            # END TIME TRACKING
                            end_time = time.time()
                            total_time = end_time - start_time
                            urls_per_second = len(df_404s) / total_time if total_time > 0 else 0
                            
                            st.success(f"🎯 **Found {plp_count} PLPs with H1 counters (numbers in brackets)**")
                            
                            # Output results
                            st.subheader("📊 H1 Counter Matching Results")
                            
                            # Prepare final results
                            final_results = []
                            category_stats = {}
                            
                            for match in h1_matches:
                                status = "✅ MATCHED" if match['match_type'] != 'NO MATCH' else "❌ NO MATCH"
                                
                                # Track category stats
                                cat = match.get('original_category', 'Unknown')
                                if cat not in category_stats:
                                    category_stats[cat] = {'total': 0, 'matched': 0}
                                category_stats[cat]['total'] += 1
                                if status == "✅ MATCHED":
                                    category_stats[cat]['matched'] += 1
                                
                                final_results.append({
                                    '404 URL': match['original_url'],
                                    'Redirect To': match['destination_url'],
                                    'Status': status,
                                    'Match Type': match['match_type'],
                                    'Confidence': f"{match['confidence']:.2f}" if match['confidence'] > 0 else "0.00",
                                    'Original Category': match.get('original_category', 'N/A'),
                                    'Matched Category': match.get('matched_category', 'N/A'),
                                    'PLP H1': match.get('plp_h1', 'N/A'),
                                    'Product Count': match.get('plp_count', 'N/A'),
                                    'Language': match.get('original_language', 'N/A')
                                })
                            
                            if final_results:
                                results_df = pd.DataFrame(final_results)
                                
                                # ENHANCEMENT 1: Sort by confidence level (high to low)
                                # Convert confidence column to numeric for sorting
                                results_df['Confidence_Numeric'] = pd.to_numeric(results_df['Confidence'])
                                results_df = results_df.sort_values('Confidence_Numeric', ascending=False)
                                results_df = results_df.drop('Confidence_Numeric', axis=1)  # Remove temporary column
                                
                                # Summary metrics with timing
                                total_404s = len(results_df)
                                successful_matches = len(results_df[results_df['Status'] == '✅ MATCHED'])
                                
                                col1, col2, col3, col4, col5, col6 = st.columns(6)
                                with col1:
                                    st.metric("Total 404s", total_404s)
                                with col2:
                                    st.metric("✅ Matched", successful_matches)
                                with col3:
                                    match_rate = round((successful_matches / total_404s) * 100, 1) if total_404s > 0 else 0
                                    st.metric("Match Rate", f"{match_rate}%")
                                with col4:
                                    st.metric("PLPs Found", plp_count)
                                with col5:
                                    st.metric("⏱️ Total Time", f"{total_time:.2f}s")
                                with col6:
                                    st.metric("🚀 URLs/Second", f"{urls_per_second:.1f}")
                                
                                # Category breakdown
                                st.success("📊 **Category Matching Breakdown:**")
                                for category, stats in category_stats.items():
                                    if category != 'Unknown' or stats['total'] > 0:
                                        cat_rate = round((stats['matched'] / stats['total']) * 100, 1) if stats['total'] > 0 else 0
                                        st.write(f"**{category}**: {stats['matched']}/{stats['total']} matched ({cat_rate}%)")
                                
                                # Results table
                                st.dataframe(results_df, use_container_width=True)
                                
                                # Download results
                                csv = results_df.to_csv(index=False)
                                st.download_button(
                                    label="📥 Download H1 Counter Matching Results",
                                    data=csv,
                                    file_name=f"h1_counter_matches_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                    mime="text/csv"
                                )
                
        else:
            st.info("👆 Upload both datasets to start 404 matching! 🔗")
            
            # Show example of what the tool does
            with st.expander("💡 Enhanced Category-Specific 404 Matching Features"):
                st.markdown("""
                **🆕 NEW CATEGORY-SPECIFIC MATCHING LOGIC:**
                
                **A) Automatic Category Detection:**
                - ✅ **Iluma** → Matches only with Iluma products/PLPs
                - ✅ **Iluma i** → Matches only with Iluma i products/PLPs  
                - ✅ **Terea** → Matches only with Terea products/PLPs
                - ✅ **Bonds** → Matches only with Bonds products/PLPs
                - ✅ **Lil** → Matches only with Lil products/PLPs
                - ✅ **Delia** → Matches only with Delia products/PLPs
                - ✅ **Zyn** → Matches only with Zyn products/PLPs
                - ✅ **Veev One** → Matches only with Veev One products/PLPs
                - ✅ **Veev Now** → Matches only with Veev Now products/PLPs
                - ✅ **Veev** → Matches only with Veev products/PLPs
                
                **B) Two Matching Strategies:**
                
                **1. Parent > Child Architecture (DCS, DCE1):**
                - 🔍 Tries parent folder matching first
                - 🎯 Filters matches by same category
                - 🌍 Language-aware matching
                - ⚡ Fast and reliable
                - ⚠️ **NEW**: Shows 'PARTIAL MATCH' for confidence ≤ 0.98
                
                **2. Flat Architecture (DCX, DCE2):**
                - 🔢 Looks for PLPs with H1 counters like "Products (25)"
                - 📊 Matches 404s with relevant category PLPs
                - 🎯 Category-specific PLP matching
                - 📈 Shows product counts from H1s
                
                **C) Enhanced Features:**
                - 📊 **Auto-Sorted Results**: Output automatically sorted by confidence (high to low)
                - ⚠️ **Partial Match Detection**: Parent > Child architecture shows partial matches
                - 📈 **Category Statistics**: See match rates per category
                - 🌍 **Language Detection**: Matches within same language
                - 🎯 **Confidence Scoring**: Transparent matching confidence
                - 📈 **Match Type Tracking**: Understand how matches were found
                - ⏱️ **Performance Metrics**: Total time and URLs/second tracking
                
                **Example Category Matching:**
                ```
                404 URL: /it/shop/iluma-accessories/broken-link
                Category Detected: "iluma"
                
                Available Existing URLs:
                ✅ /it/shop/iluma-accessories/ (Same category: iluma)
                ❌ /it/shop/terea-products/ (Different category: terea)
                ❌ /it/shop/veev-devices/ (Different category: veev)
                
                Result: Matches with iluma category only!
                Status: ⚠️ PARTIAL MATCH (if confidence ≤ 0.98)
                ```
                """)
    
    # Usage instructions
    with st.expander("ℹ️ How to use this enhanced tool"):
        st.markdown("""
        **Two Modes Available:**
        
        ## 🔗 Web-migrations URL Matching (e.g. DCE1 > DCE2)
        **Best for:** Website migrations, content sites, blogs
        
        **Steps:**
        1. Upload Dataset A (original URLs) and Dataset B (new URLs)
        2. Map columns (URL, Title, H1)
        3. Adjust match threshold
        4. Click "Start Migrations Matching"
        
        ## 🤖 Enhanced PDP > PLP 404-Matching  
        **Best for:** Fixing broken links, 404 redirects, e-commerce sites
        
        **Steps:**
        1. Upload 404 URLs dataset and Existing URLs dataset
        2. Map URL columns and optional content columns (Title, H1)
        3. Choose matching strategy:
           - **Parent > Child Architecture**: Fast category-specific parent folder matching
           - **Flat Architecture**: Finds PLPs with H1 counters and matches by category
        4. Click "Start Enhanced PDP > PLP 404-Matching"
        
        **🆕 Enhanced Features:**
        - **🎯 Category-Specific Matching**: Ensures same-category matches
        - **📊 Auto-Sorted Output**: Results automatically sorted by confidence (high to low)
        - **⚠️ Partial Match Detection**: Shows 'PARTIAL MATCH' for Parent > Child with confidence ≤ 0.98
        - **🔢 H1 Counter Detection**: Finds PLPs with product counts
        - **📊 Category Statistics**: Track match rates per product category
        - **🌍 Language Awareness**: Matches within same language
        - **📈 Confidence Scoring**: Transparent matching decisions
        - **⏱️ Performance Tracking**: Shows total time and URLs/second processed
        
        **Expected CSV Format:**
        - Must include a URL column
        - Optional title and H1 columns enhance category detection
        - Additional columns are preserved in output
        """)

# Fixed main execution
if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"An unexpected error occurred: {str(e)}")
        st.error("Please check your data and column mappings, then try again.")
