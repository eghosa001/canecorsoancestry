"""Build only immutable, fingerprinted, public Django static files for Cloudflare.

No media, HTML, manifests, source maps, unversioned paths, or private files
are copied. A missing fingerprinted file falls back to the existing Worker.
"""
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
import sys
sys.path.insert(0, str(ROOT))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.buildstatic"

import django
from django.conf import settings
from django.core.management import call_command

ALLOWED = {".css", ".js", ".png", ".jpg", ".jpeg", ".webp", ".avif",
           ".gif", ".svg", ".ico", ".woff", ".woff2", ".ttf", ".otf"}
HASHED = re.compile(r"\.[0-9a-f]{12}\.[a-z0-9]+$", re.I)

def main():
    with tempfile.TemporaryDirectory() as temp:
        static = Path(temp)
        settings.STATIC_ROOT = static
        settings.STORAGES = {
            **settings.STORAGES,
            "staticfiles": {
                "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
            },
        }
        django.setup()
        call_command("collectstatic", interactive=False, verbosity=0)
        paths = json.loads((static / "staticfiles.json").read_text())["paths"]
        output = ROOT / "worker_assets"
        if output.exists():
            shutil.rmtree(output)
        output.mkdir()
        count = 0
        for name in sorted(set(paths.values())):
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe static manifest path")
            if relative.suffix.lower() not in ALLOWED or not HASHED.search(relative.name):
                continue
            source = static / relative
            if not source.is_file() or not source.resolve().is_relative_to(static.resolve()):
                raise ValueError("Invalid static manifest entry")
            if source.stat().st_size > 25 * 1024 * 1024:
                continue
            dest = output / "static" / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
            count += 1
        if not count or count > 20000:
            raise RuntimeError(f"Unexpected native asset count: {count}")
        (output / "_headers").write_text(
            "/static/*\n  Cache-Control: public, max-age=31536000, immutable\n"
            "  X-Content-Type-Options: nosniff\n",
            encoding="utf-8",
        )
        print(f"Prepared {count} fingerprinted public assets; dynamic routes unchanged")

if __name__ == "__main__":
    main()
