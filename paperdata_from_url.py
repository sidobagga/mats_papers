import pandas as pd
import requests
import time
from typing import Optional

def extract_arxiv_id(url: str) -> Optional[str]:
    """Extract arXiv ID from URL."""
    if not url:
        return None
    
    # Handle various arXiv URL formats
    import re
    patterns = [
        r'arxiv\.org/abs/(\d+\.\d+)',
        r'arxiv\.org/pdf/(\d+\.\d+)',
        r'(\d{4}\.\d{4,5})',  # Just the ID itself
    ]
    
    for pattern in patterns:
        match = re.search(pattern, str(url))
        if match:
            return match.group(1)
    return None

def get_abstract_from_s2(arxiv_id: str, api_key: Optional[str] = None) -> dict:
    """Fetch abstract from Semantic Scholar using arXiv ID."""
    if not arxiv_id:
        return {'abstract': None, 'title': None, 'year': None, 'citations': None, 'error': 'No arXiv ID'}
    
    url = f"https://api.semanticscholar.org/graph/v1/paper/ARXIV:{arxiv_id}"
    params = {'fields': 'title,year,abstract,citationCount,publicationDate'}
    headers = {'x-api-key': api_key} if api_key else {}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            return {
                'abstract': data.get('abstract'),
                'title': data.get('title'),
                'year': data.get('year'),
                'publication_date': data.get('publicationDate'),
                'citations': data.get('citationCount'),
                'error': None
            }
        elif response.status_code == 404:
            return {'abstract': None, 'title': None, 'year': None, 'publication_date': None, 'citations': None, 'error': 'Not found in S2'}
        elif response.status_code == 429:
            return {'abstract': None, 'title': None, 'year': None, 'publication_date': None, 'citations': None, 'error': 'Rate limited'}
        else:
            return {'abstract': None, 'title': None, 'year': None, 'publication_date': None, 'citations': None, 'error': f'HTTP {response.status_code}'}
    
    except requests.exceptions.Timeout:
        return {'abstract': None, 'title': None, 'year': None, 'publication_date': None, 'citations': None, 'error': 'Timeout'}
    except Exception as e:
        return {'abstract': None, 'title': None, 'year': None, 'publication_date': None, 'citations': None, 'error': str(e)}

def process_csv(input_file: str, output_file: str, url_column: str = 'url', api_key: Optional[str] = None):
    """Process CSV file with arXiv URLs and add abstract information."""
    
    # Read input CSV
    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file)
    
    if url_column not in df.columns:
        raise ValueError(f"Column '{url_column}' not found. Available columns: {df.columns.tolist()}")
    
    print(f"Processing {len(df)} rows...")
    
    # Initialize new columns
    df['arxiv_id'] = None
    df['s2_abstract'] = None
    df['s2_title'] = None
    df['s2_year'] = None
    df['s2_publication_date'] = None
    df['s2_citations'] = None
    df['s2_error'] = None
    
    # Process each row
    for idx, row in df.iterrows():
        url = row[url_column]
        arxiv_id = extract_arxiv_id(url)
        df.at[idx, 'arxiv_id'] = arxiv_id
        
        if arxiv_id:
            result = get_abstract_from_s2(arxiv_id, api_key)
            df.at[idx, 's2_abstract'] = result['abstract']
            df.at[idx, 's2_title'] = result['title']
            df.at[idx, 's2_year'] = result['year']
            df.at[idx, 's2_publication_date'] = result['publication_date']
            df.at[idx, 's2_citations'] = result['citations']
            df.at[idx, 's2_error'] = result['error']
            
            abstract_preview = result['abstract'][:100] + "..." if result['abstract'] and len(result['abstract']) > 100 else result['abstract']
            print(f"Row {idx+1}/{len(df)}: {arxiv_id} - {abstract_preview if abstract_preview else result['error']}")
        else:
            df.at[idx, 's2_error'] = 'No arXiv ID found'
            print(f"Row {idx+1}/{len(df)}: No arXiv ID found in URL")
        
        # Rate limiting: 1 request per second for Semantic Scholar
        time.sleep(1.1)
    
    # Save output
    df.to_csv(output_file, index=False)
    print(f"\nDone! Output saved to {output_file}")
    print(f"Successfully fetched: {df['s2_abstract'].notna().sum()} / {len(df)}")

# Usage
if __name__ == "__main__":
    # Configuration
    INPUT_FILE = "papers.csv"  # Your input CSV file
    OUTPUT_FILE = "papers_with_abstracts.csv"  # Output file
    URL_COLUMN = "url"  # Name of the column containing arXiv URLs
    S2_API_KEY = None  # Optional: Add your Semantic Scholar API key here
    
    process_csv(INPUT_FILE, OUTPUT_FILE, URL_COLUMN, S2_API_KEY)