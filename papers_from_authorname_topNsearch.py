import pandas as pd
import requests
import time
from typing import Optional, List
from datetime import datetime

def search_author_top_matches(author_name: str, api_key: Optional[str] = None, top_n: int = 3) -> List[dict]:
    """Search for an author and return top N matches with their info."""
    url = "https://api.semanticscholar.org/graph/v1/author/search"
    params = {'query': author_name, 'limit': top_n, 'fields': 'name,paperCount,citationCount'}
    headers = {'x-api-key': api_key} if api_key else {}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            return data.get('data', [])
        else:
            return []
    
    except Exception as e:
        print(f"Error searching '{author_name}': {e}")
        return []

def get_recent_cs_papers(
    author_id: str,
    author_name: str,
    start_date: str = "2025-07-01",
    api_key: Optional[str] = None
) -> List[dict]:
    """Fetch recent CS papers for an author after a given date."""
    url = f"https://api.semanticscholar.org/graph/v1/author/{author_id}/papers"
    
    params = {
        'fields': 'title,year,abstract,url,authors,citationCount,publicationDate,s2FieldsOfStudy',
        'limit': 1000
    }
    
    headers = {'x-api-key': api_key} if api_key else {}
    
    papers = []
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            all_papers = data.get('data', [])
            
            for paper in all_papers:
                # Filter by date
                pub_date = paper.get('publicationDate')
                year = paper.get('year')
                
                # Must be 2025 or later
                if not year or year < 2025:
                    continue
                
                # Must be after July 2025 if we have the full date
                if pub_date and pub_date < start_date:
                    continue
                
                # Filter by Computer Science field
                fields = paper.get('s2FieldsOfStudy', [])
                if fields:
                    field_names = [f.get('category', '') for f in fields]
                    if 'Computer Science' not in field_names:
                        continue
                
                # Add the queried author name for tracking
                paper['queried_author'] = author_name
                papers.append(paper)
        
        return papers
    
    except Exception as e:
        print(f"  Error fetching papers for {author_name}: {e}")
        return []

def process_authors_csv(
    input_file: str,
    output_file: str,
    author_column: str = "Author Name",
    start_date: str = "2025-07-01",
    top_n_authors: int = 3,
    api_key: Optional[str] = None
):
    """Process CSV of author names and fetch their recent CS papers."""
    
    # Read input CSV
    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file)
    
    if author_column not in df.columns:
        raise ValueError(f"Column '{author_column}' not found. Available: {df.columns.tolist()}")
    
    author_names = df[author_column].dropna().unique().tolist()
    print(f"Processing {len(author_names)} unique authors...")
    print(f"Date filter: Papers after {start_date}")
    print(f"Field filter: Computer Science only")
    print(f"Checking top {top_n_authors} author matches per name\n")
    
    all_papers = []
    authors_with_papers = 0
    
    for idx, author_name in enumerate(author_names, 1):
        author_name = str(author_name).strip()
        if not author_name:
            continue
        
        print(f"[{idx}/{len(author_names)}] {author_name}")
        
        # Search for author matches
        matches = search_author_top_matches(author_name, api_key, top_n_authors)
        time.sleep(1.1)  # Rate limit
        
        if not matches:
            print(f"  No author found")
            continue
        
        # Try each match (usually just 1-2 relevant ones)
        author_papers_count = 0
        for match in matches:
            author_id = match.get('authorId')
            matched_name = match.get('name', '')
            
            # Get papers from this author
            papers = get_recent_cs_papers(author_id, author_name, start_date, api_key)
            
            if papers:
                author_papers_count += len(papers)
                all_papers.extend(papers)
                print(f"  ✓ {matched_name}: {len(papers)} paper(s)")
            
            time.sleep(1.1)  # Rate limit
        
        if author_papers_count > 0:
            authors_with_papers += 1
        else:
            print(f"  No recent CS papers")
    
    # Convert to DataFrame
    if not all_papers:
        print("\nNo papers found!")
        return
    
    print(f"\n{'='*60}")
    print(f"Total papers found: {len(all_papers)}")
    print(f"Authors with papers: {authors_with_papers}/{len(author_names)}")
    
    rows = []
    for paper in all_papers:
        # Extract author names
        authors = paper.get('authors', [])
        author_names_str = ', '.join([a.get('name', '') for a in authors if a.get('name')])
        
        # Extract fields
        fields = paper.get('s2FieldsOfStudy', [])
        field_names = ', '.join([f.get('category', '') for f in fields])
        
        rows.append({
            'queried_author': paper.get('queried_author'),
            'title': paper.get('title'),
            'all_authors': author_names_str,
            'year': paper.get('year'),
            'publication_date': paper.get('publicationDate'),
            'citation_count': paper.get('citationCount'),
            'fields_of_study': field_names,
            'abstract': paper.get('abstract'),
            'url': paper.get('url'),
            'paper_id': paper.get('paperId')
        })
    
    df_out = pd.DataFrame(rows)
    
    # Sort by publication date (most recent first)
    df_out = df_out.sort_values('publication_date', ascending=False)
    
    # Save to CSV
    df_out.to_csv(output_file, index=False)
    print(f"\nSaved to {output_file}")
    
    # Print summary stats
    print(f"\nBreakdown by month:")
    df_out['month'] = pd.to_datetime(df_out['publication_date']).dt.to_period('M')
    print(df_out['month'].value_counts().sort_index())
    
    print(f"\nTop cited papers:")
    top_cited = df_out.nlargest(5, 'citation_count')[['title', 'all_authors', 'citation_count']]
    for _, row in top_cited.iterrows():
        print(f"  [{row['citation_count']}] {row['title'][:60]}...")

# Usage
if __name__ == "__main__":
    # Configuration
    INPUT_FILE = "authors.csv" 
    OUTPUT_FILE = "cs_papers_july_dec_2025.csv"  
    AUTHOR_COLUMN = "Author Name" 
    START_DATE = "2025-07-01" 
    TOP_N_AUTHORS = 2  
    S2_API_KEY = os.getenv('S2_API_KEY')
    
    process_authors_csv(
        input_file=INPUT_FILE,
        output_file=OUTPUT_FILE,
        author_column=AUTHOR_COLUMN,
        start_date=START_DATE,
        top_n_authors=TOP_N_AUTHORS,
        api_key=S2_API_KEY
    )
