import xml.etree.ElementTree as ET

from .http import get_text
from .parsing import clean, html_to_text


def feed_items(feed_url):
    root = ET.fromstring(get_text(feed_url))
    items = []
    for item in root.findall(".//item"):
        link = clean(item.findtext("link"))
        if link:
            items.append(
                {
                    "url": link,
                    "title": clean(item.findtext("title")),
                    "abstract": html_to_text(item.findtext("description")),
                    "publication_date": clean(item.findtext("pubDate")),
                }
            )
    return items
