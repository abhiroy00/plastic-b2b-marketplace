import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0001_initial"),
        ("quotations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="quotation",
            name="listing",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="quotations",
                to="inventory.sellerlisting",
                help_text=(
                    "The seller's exact listing being quoted from - Phase 8 reserves "
                    "inventory against this listing when the order is confirmed."
                ),
            ),
        ),
    ]
