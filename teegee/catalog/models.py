from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.db import models
from django.db.models import Value
from django.utils.text import slugify

SEARCH_CONFIG = "english"   # use "simple" if stemming mangles local/Swahili names


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ReviewStatus(models.TextChoices):
    NEEDS_REVIEW = "needs_review", "Needs review"
    CONFIRMED = "confirmed", "TeeGee confirmed"
    APPROVED = "approved", "Approved for reuse"


class Product(models.Model):
    # --- identity (matches the fields index.html reads) ---
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    name = models.CharField(max_length=200)
    scientific_name = models.CharField(max_length=200, blank=True)
    aliases = ArrayField(models.CharField(max_length=120), default=list, blank=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="products")
    product_type = models.CharField(max_length=200, blank=True)
    pack_details = models.CharField(max_length=200, blank=True)

    # --- knowledge content ---
    ingredients = models.TextField(blank=True)
    source_processing = models.TextField(blank=True)
    product_facts = models.TextField(blank=True)
    background = models.TextField(blank=True)
    wellness_description = models.TextField(blank=True)
    safety_notes = models.TextField(blank=True)
    quick_overview = models.TextField(blank=True)
    # Curated search terms, including symptoms/wellness topics ("headache", "sleep", "skin")
    keywords = ArrayField(models.CharField(max_length=60), default=list, blank=True)
    review_status = models.CharField(max_length=20, choices=ReviewStatus.choices,
                                     default=ReviewStatus.NEEDS_REVIEW)
    image = models.ImageField(upload_to="products/", blank=True)

    # --- commerce (for the sales/inventory apps) ---
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock_qty = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=10)
    is_active = models.BooleanField(default=True)   # soft delete / "cleared"

    search_vector = SearchVectorField(null=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        permissions = [("clear_product", "Can clear out a product after sale")]
        indexes = [
            GinIndex(fields=["search_vector"], name="product_search_gin"),
            GinIndex(fields=["name"], name="product_name_trgm", opclasses=["gin_trgm_ops"]),
        ]

    def __str__(self):
        return self.name

    @property
    def needs_restock(self):
        return self.stock_qty <= self.reorder_level

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
        self.refresh_search_vector()

    def refresh_search_vector(self):
        """Weights: A name/aliases, B keywords/category, C overview/wellness, D long-form + sources."""
        def vec(text, weight):
            return SearchVector(Value(text or ""), weight=weight, config=SEARCH_CONFIG)

        sources = " ".join(f"{s.title} {s.summary} {s.limitations}" for s in self.sources.all())
        vector = (
            vec(" ".join([self.name, self.scientific_name, *self.aliases]), "A")
            + vec(" ".join([*self.keywords, self.category.name if self.category else "", self.product_type]), "B")
            + vec(" ".join([self.quick_overview, self.wellness_description, self.ingredients, self.product_facts]), "C")
            + vec(" ".join([self.background, self.safety_notes, sources]), "D")
        )
        Product.objects.filter(pk=self.pk).update(search_vector=vector)


class ProductSource(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="sources")
    title = models.CharField(max_length=300)
    publisher = models.CharField(max_length=300, blank=True)
    source_url = models.URLField(blank=True)
    source_type = models.CharField(max_length=100, blank=True)
    summary = models.TextField(blank=True)
    limitations = models.TextField(blank=True)
    review_status = models.CharField(max_length=20, choices=ReviewStatus.choices,
                                     default=ReviewStatus.NEEDS_REVIEW)

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.product.refresh_search_vector()

    def delete(self, *args, **kwargs):
        product = self.product
        super().delete(*args, **kwargs)
        product.refresh_search_vector()
