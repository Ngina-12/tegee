from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Must run before the Product index that uses gin_trgm_ops."""
    dependencies = []
    operations = [TrigramExtension()]
