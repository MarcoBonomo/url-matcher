import streamlit as st
import pandas as pd
from difflib import SequenceMatcher
from urllib.parse import urlparse
import io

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
    st.set_page_config(page_title="URL Matchmaker 💘", layout="wide")
    
    # Sidebar content
    with st.sidebar:
        st.markdown("""
        # 🔍 The Tinder for URLs!
        
        Automatically finds and matches old URLs with their new destinations. Currently in beta (like all good relationships). CSV & Excel friendly! 💔➡️❤️
        
        ---
        
        **Settings:**
        """)
        
        threshold = st.slider("Match Threshold", 0.0, 1.0, 0.3, 0.05)
        
        st.markdown("""
        ---
        
        # 🎯 Matching Logic:
        
        ## 🔗 URL: 40% 📋 Meta Title: 30% 📝 H1: 30%
        
        Our scientific love formula for URL compatibility! 💘 Like a dating algorithm that actually works - we judge 40% on looks (URL) 👀, 30% on personality (title) ✨, and 30% on first impressions (H1) 💫
        """)
    
    # Main content
    st.title("🔗 URL Matchmaker 💘")
    st.markdown("Automatically matches old URLs to new ones during website migrations by comparing URL structure, titles, and headings. Best for content sites and blogs. Note: Doesn't match products to category pages, so less suitable for fixing ecommerce 404s.")
    
    # File upload
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📁 Dataset A (Original)")
        file_a = st.file_uploader("Upload Dataset A", type=['csv', 'xlsx', 'xls'], key="file_a")
    
    with col2:
        st.subheader("📁 Dataset B (Destination)")
        file_b = st.file_uploader("Upload Dataset B", type=['csv', 'xlsx', 'xls'], key="file_b")
    
    # Important notice with more subtle styling
    st.markdown("""
    ---
    <div style="border: 2px solid #ffa500; padding: 15px; border-radius: 8px; background-color: #fffaf0; margin: 15px 0;">
        <p style="color: #cc8800; margin: 0; font-size: 16px; font-weight: 500;">
            🚨 IMPORTANT NOTICE: Check your column mappings below like your life depends on it! One wrong match and this 'super advanced' app will crash harder than a Windows 95 computer. We built AI, not a mind reader! 🤖💥
        </p>
    </div>
    
    ---
    """, unsafe_allow_html=True)
    
    # Process files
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
                url_col_a = st.selectbox("URL Column", df_a.columns, key="url_a")
                title_col_a = st.selectbox("Page Title Column", ["None"] + list(df_a.columns), key="title_a")
                h1_col_a = st.selectbox("H1 Column", ["None"] + list(df_a.columns), key="h1_a")
            
            with col2:
                st.markdown("**Dataset B**")
                url_col_b = st.selectbox("URL Column", df_b.columns, key="url_b")
                title_col_b = st.selectbox("Page Title Column", ["None"] + list(df_b.columns), key="title_b")
                h1_col_b = st.selectbox("H1 Column", ["None"] + list(df_b.columns), key="h1_b")
            
            # Convert "None" selections to None
            title_col_a = None if title_col_a == "None" else title_col_a
            h1_col_a = None if h1_col_a == "None" else h1_col_a
            title_col_b = None if title_col_b == "None" else title_col_b
            h1_col_b = None if h1_col_b == "None" else h1_col_b
            
            # Match button
            if st.button("🚀 Start Matching", type="primary"):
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

if __name__ == "__main__":
    main()
