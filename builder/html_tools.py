"""Small HTML-parser helpers shared by build and source-analysis checks."""
from html.parser import HTMLParser


class _TagParser(HTMLParser):
    def __init__(self, capture_tags):
        super().__init__(convert_charrefs=False)
        self.capture_tags = {tag.lower() for tag in capture_tags}
        self.tags = []
        self.blocks = []
        self._active = []

    def handle_starttag(self, tag, attrs):
        values = {}
        for name, value in attrs:
            values.setdefault(name.lower(), value)
        self.tags.append((tag, values))
        if tag in self.capture_tags:
            block = {"tag": tag, "attrs": values, "chunks": [], "line": self.getpos()[0]}
            self.blocks.append(block)
            self._active.append(block)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        for block in self._active:
            block["chunks"].append(data)

    def handle_entityref(self, name):
        self.handle_data("&%s;" % name)

    def handle_charref(self, name):
        self.handle_data("&#%s;" % name)

    def handle_endtag(self, tag):
        for index in range(len(self._active) - 1, -1, -1):
            if self._active[index]["tag"] == tag:
                del self._active[index:]
                break


def parse_html(source, capture_tags=("script", "style", "template")):
    """Return actual start-tag attributes and text blocks captured by HTMLParser.

    Attribute dictionaries preserve the first value for duplicate names, as
    browsers do. Text from nested elements is included in parent captures such
    as a template containing a gzip payload.
    """
    parser = _TagParser(capture_tags)
    parser.feed(source)
    parser.close()
    blocks = [
        {"tag": block["tag"], "attrs": block["attrs"], "text": "".join(block["chunks"]), "line": block["line"]}
        for block in parser.blocks
    ]
    return parser.tags, blocks
