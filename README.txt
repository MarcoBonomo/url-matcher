# URL Matcher

A simple Streamlit app that automatically matches old URLs to new ones during website migrations by comparing URL structure, page titles, and H1 headings.

## What it does

- Upload two datasets (CSV or Excel files)
- Compares URLs using a weighted algorithm:
  - URL similarity: 40%
  - Page title similarity: 30% 
  - H1 heading similarity: 30%
- Finds the best match for each URL above a threshold
- Exports results as CSV

## How to use

1. Upload your "original URLs" dataset (Dataset A)
2. Upload your "destination URLs" dataset (Dataset B)  
3. Map the columns for URLs, titles, and H1s in both datasets
4. Adjust the match threshold if needed (default: 0.3)
5. Click "Start Matching" to run the comparison
6. Download the results

## Requirements

- Python 3.7+
- streamlit
- pandas
- openpyxl
- xlrd

## Installation

```bash
pip install -r requirements.txt
```

## Run locally

```bash
streamlit run url_matcher.py
```

## Notes

- Works best for content sites and blogs
- Less suitable for ecommerce sites (doesn't match products to categories)
- Requires at least URL columns in both datasets
- Title and H1 columns are optional but improve matching accuracy