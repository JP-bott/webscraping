import unittest
from unittest.mock import patch
from scraper import parse_listing, matches, fetch_page, FIRST, LIST
class TestScraper(unittest.TestCase):
    def test_parse(self):
        row = '<tr><td><a href="/Indexes/viewLiveTenderDetails/123/OPEN_MORE">123</a></td><td>AI subscription</td><td>SVP</td><td>Goods</td><td>Agency</td><td>14-Dec-2026</td><td>20-Dec-2026 12:00 PM</td></tr>'
        result = parse_listing('<table>'+row+row+'</table>')
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['reference'],'123')
        self.assertTrue(matches(result[0],'SAP, AI'))
        self.assertFalse(matches(result[0],'air'))
    def test_unexpected(self):
        with self.assertRaises(ValueError):
            parse_listing('<html>Access denied</html>')
    @patch("scraper.parse_listing", return_value=[])
    @patch("scraper.get", return_value="<html></html>")
    def test_page_urls(self, get, parse):
        fetch_page(1)
        get.assert_called_once_with(FIRST)
        get.reset_mock()
        fetch_page(2)
        get.assert_called_once_with(LIST, {"direction":"Tenders.id desc","page":2})
if __name__ == '__main__':
    unittest.main()
