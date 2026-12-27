import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer import render


class RendererTests(unittest.TestCase):
    def test_background_only_exports_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            Image.new("RGB",(320,180),"white").save(root/"bg.png")
            config={"_base_dir":str(root),"background":"bg.png","canvas":{"width":320,"height":180},"text_layers":[]}
            out=render(config,root/"out.png",(640,360))
            self.assertTrue(out.is_file())
            with Image.open(out) as result:self.assertEqual(result.size,(640,360))

    def test_missing_background_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            config={"_base_dir":tmp,"background":"missing.png","canvas":{"width":100,"height":100},"text_layers":[]}
            with self.assertRaises(FileNotFoundError):render(config,Path(tmp)/"out.png")

    def test_invalid_dimensions_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);Image.new("RGB",(10,10)).save(root/"bg.png")
            config={"_base_dir":tmp,"background":"bg.png","canvas":{"width":10,"height":10},"text_layers":[]}
            with self.assertRaises(ValueError):render(config,root/"out.png",(0,10))


if __name__=="__main__":unittest.main()
