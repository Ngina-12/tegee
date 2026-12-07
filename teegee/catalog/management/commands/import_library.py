import base64
import json
import re
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Category, Product, ProductSource

FIELDS = ["name", "scientific_name", "aliases", "product_type", "pack_details", "ingredients",
          "source_processing", "product_facts", "background", "wellness_description",
          "safety_notes", "keywords", "quick_overview", "review_status"]


class Command(BaseCommand):
    help = "One-off import of the products, sources and photos embedded in the original index.html"

    def add_arguments(self, parser):
        parser.add_argument("html_path")

    def handle(self, html_path, **options):
        text = Path(html_path).read_text(encoding="utf-8")
        m = re.search(r"const DATA=(\{.*?\});\s*const allProducts", text, re.S)
        if not m:
            raise CommandError("Could not find the DATA block in that file.")
        data = json.loads(m.group(1))

        created = skipped = 0
        for p in data["products"] + data["imageDrafts"]:
            if Product.objects.filter(slug=p["slug"]).exists():
                skipped += 1          # never overwrite edits made in the admin
                continue
            category = Category.objects.get_or_create(name=p["category"])[0] if p.get("category") else None
            product = Product(slug=p["slug"], category=category, **{f: p[f] for f in FIELDS if f in p})

            filename = data["productImages"].get(p["id"]) or p.get("image")
            uri = data["images"].get(filename or "")
            if uri:
                product.image.save(filename, ContentFile(base64.b64decode(uri.split(",", 1)[1])), save=False)
            product.save()

            for s in (x for x in data["sources"] if x["product_id"] == p["id"]):
                ProductSource.objects.create(
                    product=product, **{k: s[k] for k in
                    ["title", "publisher", "source_url", "source_type", "summary", "limitations", "review_status"]})
            created += 1

        self.stdout.write(self.style.SUCCESS(f"Imported {created} products, skipped {skipped} existing."))
