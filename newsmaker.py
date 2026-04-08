import feedparser
import requests
import trafilatura
import json
from ebooklib import epub
from datetime import datetime
import re
from bs4 import BeautifulSoup
from db import log_article

def safe_filename(title):
    return re.sub(r'[^a-zA-Z0-9_-]', '_', title)[:50] + ".xhtml"

def normalize_headings(html):
    soup = BeautifulSoup(html, "html.parser")

    headings = soup.find_all(re.compile("^h[1-6]$"))
    if not headings:
        return html

    min_level = min(int(tag.name[1]) for tag in headings)

    shift = min_level - 2

    for tag in headings:
        level = int(tag.name[1])
        new_level = level - shift
        new_level = max(2, min(new_level, 6))
        tag.name = f"h{new_level}"

    return str(soup)

def fetch_article(url):
    try:

        html = requests.get(url, timeout=10).text
        content = trafilatura.extract(
        html,
        output_format="html",
        include_comments=False,
        include_tables=True,
        favor_precision=False,
        favor_recall=True
)
        if not content:
            return None
        
        article_exists = log_article(url)
        if article_exists["success"]==False:
            return None
        return normalize_headings(content)
    except Exception:
        return None

def build_epub():
    with open("sources.json") as f:
        SECTIONS = json.load(f)

    with open('newspaper.css', 'r') as file:
        css_content = file.read()

    nav_css = epub.EpubItem(
    uid="style_nav",
    file_name="style.css",
    media_type="text/css",
    content=css_content
)

    book = epub.EpubBook()
    today = datetime.now().strftime("%Y-%m-%d")
    book.set_title(f"Daily Reader - {today}")
    book.set_language("en")
    book.add_item(nav_css)

    chapters = []
    toc = []

    for section in SECTIONS.items():
        section_items = []
        title, sources, max_articles = section[0], section[1]["sources"], int(section[1]["max_articles"])
        counts = {source: 0 for source in sources}
        all_entries = []
        for source in sources:
            feed = feedparser.parse(source)
            all_entries.extend([{"source": source, "content": item} for item in feed.entries])
        all_entries.sort(
        key=lambda x: datetime(*x["content"].published_parsed[:6])
        if hasattr(x["content"], "published_parsed") and x["content"].published_parsed
        else datetime.min,
        reverse=True
)
        i=0
        while i < len(all_entries) and len(section_items) < max_articles:
            source, entry = all_entries[i]["source"], all_entries[i]["content"]
            if counts[source] >= 2:
                i += 1
                continue
            article_title = entry.title
            link = entry.link if "link" in entry else None
            if not link:
                i+=1
                continue
            author = entry.author if "author" in entry else "Unknown"
            published = entry.published if "published" in entry else "Unknown"
            content = fetch_article(link)
            if not content:
                i+=1 
                continue

            html = f"""
                    <div class="article">
                    <h2>{article_title}</h2>
                    <div class="meta">{link}</div>
                    <div class="meta">{published}</div>
                    <br />
                    <strong><div>{author}</div></strong>
                    <div class="content">
                        {content}
                    </div>
                    </div>
                    """

            chapter = epub.EpubHtml(
                title=article_title,
                file_name=safe_filename(article_title),
                content=html
        )
            chapter.add_item(nav_css)
            chapter.add_link(href="style.css", rel="stylesheet", type="text/css")
            book.add_item(chapter)         
            chapters.append(chapter)
            section_items.append(chapter)
            counts[source] += 1
            i+=1
        if section_items:
            toc.append((epub.Section(title), section_items))


    book.toc = toc
    book.spine = ["nav"] + chapters

    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    epub.write_epub(f"daily_{today}.epub", book)


if __name__ == "__main__":
    build_epub()