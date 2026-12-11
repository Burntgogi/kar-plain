import unittest

from render_readme import render_markdown


class ReadmePreviewTests(unittest.TestCase):
    def test_removes_scripts_and_embedded_html(self):
        rendered = render_markdown("""
<script>script content</script>

<iframe src="https://example.com/">frame content</iframe>

<form><input name="example"></form>

Ordinary text
""")
        self.assertNotRegex(rendered, r"(?i)<(?:script|iframe|form|input)\b")
        self.assertNotIn("script content", rendered)
        self.assertNotIn("frame content", rendered)
        self.assertIn("<p>Ordinary text</p>", rendered)

    def test_removes_event_handlers_from_allowed_elements(self):
        rendered = render_markdown("""
<img src="assets/banner.svg" alt="Banner" onerror="void(0)">

Click <a href="#heading" onclick="void(0)">here</a>.
""")
        self.assertNotRegex(rendered, r"(?i)\bon(?:error|click)\s*=")
        self.assertIn('<img src="assets/banner.svg" alt="Banner">', rendered)
        self.assertIn('<a href="#heading">here</a>', rendered)

    def test_neutralizes_javascript_links_and_images(self):
        rendered = render_markdown("""
[Markdown link](javascript:void%280%29)

<a href="javascript:void(0)">HTML link</a>

<img src="javascript:void(0)" alt="Example">
""")
        self.assertNotRegex(rendered, r'(?i)(?:href|src)\s*=\s*"javascript:')
        self.assertIn("Markdown link", rendered)
        self.assertIn("<a>HTML link</a>", rendered)
        self.assertIn('<img alt="Example">', rendered)

    def test_preserves_markdown_and_safe_readme_layout(self):
        rendered = render_markdown("""
<p align="center"><a href="README.en.md"><img src="assets/banner.svg" alt="Banner" width="100%"></a></p>

## Heading

**Bold** and [a link](https://example.com/).

![Example](assets/example.jpg)

| Format |
| :---: |
| Prose |

```html
<script>example</script>
```
""")
        self.assertIn('<p align="center"><a href="README.en.md">', rendered)
        self.assertIn('alt="Banner" width="100%"', rendered)
        self.assertIn('<h2 id="heading">Heading</h2>', rendered)
        self.assertIn("<strong>Bold</strong>", rendered)
        self.assertIn('<a href="https://example.com/">a link</a>', rendered)
        self.assertIn('<img src="assets/example.jpg" alt="Example">', rendered)
        self.assertIn('<th style="text-align:center">Format</th>', rendered)
        self.assertIn("<pre><code>&lt;script&gt;example&lt;/script&gt;", rendered)


if __name__ == "__main__":
    unittest.main()
