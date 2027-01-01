import tempfile, unittest
from pathlib import Path
from smoke import digest, redirect_ok, form_ok, local_target
class SmokeTests(unittest.TestCase):
    def test_redirect_mismatch(self):
        u="https://example.test/locked"
        html=f'<meta http-equiv="refresh" content="0;url={u}"><link rel="canonical" href="{u}"><a href="{u}">Continue</a><script>location.replace("{u}")</script>'
        self.assertTrue(redirect_ok(html,digest(u)))
        self.assertFalse(redirect_ok(html.replace(u,"https://example.test/wrong",1),digest(u)))
    def test_form_missing_key_or_required(self):
        html='<form id="custom-form" method="post" action="https://api.web3forms.com/submit"><input name="access_key" value="synthetic"><input name="email" type="email" required><input name="product" required><input name="botcheck"></form><a href="https://filamentandink.etsy.com">Etsy</a>'
        self.assertTrue(form_ok(html))
        self.assertFalse(form_ok(html.replace('value="synthetic"','value=""')))
        self.assertFalse(form_ok(html.replace('required','',1)))
    def test_missing_local_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); (root/"index.html").write_text("fixture")
            self.assertTrue(local_target(root,"index.html","/"))
            self.assertFalse(local_target(root,"index.html","/missing/"))
            self.assertIsNone(local_target(root,"index.html","https://example.test/missing"))
