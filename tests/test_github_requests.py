import unittest
import urllib.request
from unittest.mock import MagicMock, patch

import github_requests
import openfootball


class GitHubRequestTests(unittest.TestCase):
    def test_token_is_sent_only_to_the_tree_request_and_not_redirected(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"{}"
        with patch.dict("os.environ", {"GITHUB_TOKEN": "test-token"}), \
             patch("urllib.request.urlopen", return_value=response) as urlopen:
            github_requests.request(openfootball.TREE_URL, openfootball.TREE_URL)
            tree_request = urlopen.call_args.args[0]
            self.assertEqual(tree_request.get_header("Authorization"), "Bearer test-token")
            redirected = urllib.request.HTTPRedirectHandler().redirect_request(
                tree_request, None, 302, "Found", {}, "https://example.com/")
            self.assertIsNone(redirected.get_header("Authorization"))
            github_requests.request(f"{openfootball.RAW_URL}/2026-27/en.1.json", openfootball.TREE_URL)
            self.assertIsNone(urlopen.call_args.args[0].get_header("Authorization"))

    def test_tree_request_works_without_a_token(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"{}"
        with patch.dict("os.environ", {}, clear=True), \
             patch("urllib.request.urlopen", return_value=response) as urlopen:
            self.assertEqual(github_requests.request(openfootball.TREE_URL, openfootball.TREE_URL), b"{}")
            self.assertIsNone(urlopen.call_args.args[0].get_header("Authorization"))
