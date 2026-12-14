from django.db import migrations

DEFAULTS = ["Technology", "Finance", "Healthcare", "Marketing", "Design", "Sales", "Operations", "Education"]


def add_categories(apps, schema_editor):
    Category = apps.get_model("portal", "Category")
    for name in DEFAULTS:
        Category.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("portal", "0001_initial")]
    operations = [migrations.RunPython(add_categories, migrations.RunPython.noop)]
