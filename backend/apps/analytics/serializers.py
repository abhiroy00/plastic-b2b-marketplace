from rest_framework import serializers


class MonthlyRevenuePointSerializer(serializers.Serializer):
    month = serializers.CharField()
    revenue = serializers.DecimalField(max_digits=16, decimal_places=2)


class OrderKpisSerializer(serializers.Serializer):
    total_orders = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=16, decimal_places=2)
    orders_by_status = serializers.DictField(child=serializers.IntegerField())
    monthly_revenue = MonthlyRevenuePointSerializer(many=True)


class AdminKpisSerializer(OrderKpisSerializer):
    active_sellers_count = serializers.IntegerField()
    pending_rfqs_count = serializers.IntegerField()
