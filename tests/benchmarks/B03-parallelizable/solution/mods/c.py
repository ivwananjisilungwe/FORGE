import re
def parse_tag(text):
    return re.sub(r'[^a-z0-9]+', '-', text.strip().lower()).strip('-')
