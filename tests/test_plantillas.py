"""Validación estática de todas las plantillas Jinja2 incluidas."""
import unittest
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

ROOT=Path(__file__).resolve().parents[1]

class TestTemplates(unittest.TestCase):
    def test_sintaxis_jinja_de_todas_las_paginas(self):
        env=Environment(loader=FileSystemLoader(str(ROOT/'templates')))
        files=sorted((ROOT/'templates').glob('*.html'))
        self.assertGreaterEqual(len(files),12)
        for filename in files:
            with self.subTest(filename=filename.name):
                env.parse(filename.read_text(encoding='utf-8'))

    def test_assets_locales(self):
        for name in ('bootstrap.min.css','style.css','app.js'):
            self.assertTrue((ROOT/'static'/name).is_file(),name)

if __name__=='__main__':
    unittest.main()
