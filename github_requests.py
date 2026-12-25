"""HTTP requests for public GitHub datasets and their repository metadata."""
import os
import urllib.request


def request(url, tree_url):
    req = urllib.request.Request(url, headers={"User-Agent": "Akam-Stats/1.0"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url == tree_url:
        req.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()
