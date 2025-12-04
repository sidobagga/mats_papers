There are two ways to use the scripts in this repo. 

**Method 1: Author Name -> Papers and Paper Data**

One uses the Semantic Scholar API to search for papers from a given author name. Since there is usually more than one author with the same name, it will first find the top N matches based on number of papers/citations. It will only return papers from the "computer science" category. It will then return fields like title, year, publication date, citations, and abstract for each paper. I strongly recommend manually reviewing the results of this since it is still possible that the script will return papers from the wrong author.


**Method 2: Paper URL -> Paper Data**

The other way it to use the Semantic Scholar API to search for paper data, including abstract, title, year, citations, publication date, and fields of study, from a given URL.


