1. `python3 -m venv venv`
2. `pip3 install bs4 feedparser trafilatura ebooklib`
3. `source venv/bin/activate`
4. `python3 db.py`
5. `python3 newsmaker.py`

The database keeps track of unique URLs that have previously been added to an issue. Therefore running `python3 newsmaker.py` again will create a new issue with new articles.