import re

from django.contrib.postgres.search import SearchQuery, SearchRank, TrigramSimilarity
from django.db.models import Exists, F, OuterRef, Q
from rest_framework import viewsets
from rest_framework.pagination import LimitOffsetPagination

from .models import SEARCH_CONFIG, Product, ProductSource
from .serializers import ProductSerializer


class LibraryPagination(LimitOffsetPagination):
    default_limit = 60
    max_limit = 200


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/products/                      all active products
    GET /api/products/?q=headache           search by name, alias, keyword/symptom or content
    GET /api/products/?section=safety       only products with that kind of information
                                            (evidence | wellness | safety)
    GET /api/products/<slug>/               one product
    """
    serializer_class = ProductSerializer
    pagination_class = LibraryPagination
    lookup_field = "slug"

    def get_queryset(self):
        qs = (Product.objects.filter(is_active=True)
              .select_related("category").prefetch_related("sources"))
        if self.action != "list":
            return qs

        section = self.request.query_params.get("section", "all")
        if section == "evidence":
            has_sources = Exists(ProductSource.objects.filter(product=OuterRef("pk")))
            qs = qs.annotate(has_sources=has_sources).filter(Q(has_sources=True) | ~Q(background=""))
        elif section == "wellness":
            qs = qs.exclude(wellness_description="")
        elif section == "safety":
            qs = qs.exclude(safety_notes="")

        q = self.request.query_params.get("q", "").strip()
        terms = re.findall(r"\w+", q.lower())
        if not terms:
            return qs.order_by("name")

        # Prefix match on every term so results appear while the user is still typing
        # ("lant" -> Lantana). \w+ only, so the raw tsquery cannot be injected into.
        query = SearchQuery(" & ".join(f"{t}:*" for t in terms), config=SEARCH_CONFIG, search_type="raw")
        return (qs.annotate(rank=SearchRank(F("search_vector"), query),
                            sim=TrigramSimilarity("name", q))
                  .filter(Q(search_vector=query) | Q(sim__gt=0.3))   # trigram catches typos
                  .order_by("-rank", "-sim", "name"))
