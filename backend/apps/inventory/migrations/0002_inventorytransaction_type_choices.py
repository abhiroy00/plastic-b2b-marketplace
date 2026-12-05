from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="inventorytransaction",
            name="transaction_type",
            field=models.CharField(
                choices=[
                    ("restock", "Restock"),
                    ("adjustment", "Manual adjustment"),
                    ("reserve", "Reserved for order"),
                    ("release", "Released (order cancelled)"),
                ],
                max_length=20,
            ),
        ),
    ]
