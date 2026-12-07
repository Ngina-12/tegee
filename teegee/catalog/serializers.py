from rest_framework import serializers

from .models import Product, ProductSource


class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSource
        fields = ["title", "publisher", "source_url", "source_type", "summary", "limitations", "review_status"]


class ProductSerializer(serializers.ModelSerializer):
    """Field names match what index.html already reads."""
    id = serializers.CharField(source="slug", read_only=True)
    category = serializers.SerializerMethodField()
    cover_url = serializers.SerializerMethodField()
    sources = SourceSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "slug", "name", "scientific_name", "aliases", "category", "product_type",
            "pack_details", "ingredients", "source_processing", "product_facts", "background",
            "wellness_description", "safety_notes", "keywords", "quick_overview",
            "review_status", "cover_url", "sources",
        ]

    def get_category(self, obj):
        return obj.category.name if obj.category else ""

    def get_cover_url(self, obj):
        return obj.image.url if obj.image else ""
