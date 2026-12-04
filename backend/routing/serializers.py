from datetime import datetime, timedelta, timezone

from rest_framework import serializers

MAX_LOAD_LBS = 80_000  # US federal gross vehicle weight limit


class PlaceSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    label = serializers.CharField(required=False, allow_blank=True, max_length=200)


class PlanRequestSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.DateTimeField()
    load_lbs = serializers.IntegerField(min_value=1, max_value=MAX_LOAD_LBS)
    checkpoint_miles = serializers.ChoiceField(choices=[10, 25, 50], default=25)

    def validate_departure(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        if value < now - timedelta(hours=2):
            raise serializers.ValidationError("Departure cannot be in the past.")
        if value > now + timedelta(days=7):
            raise serializers.ValidationError("Forecasts are only reliable up to 7 days ahead.")
        return value

    def validate(self, attrs):
        o, d = attrs["origin"], attrs["destination"]
        if abs(o["lat"] - d["lat"]) < 0.01 and abs(o["lon"] - d["lon"]) < 0.01:
            raise serializers.ValidationError("Origin and destination are the same place.")
        return attrs


class HeatmapRequestSerializer(serializers.Serializer):
    # Display geometries of the candidate routes, each a list of [lon, lat].
    routes = serializers.ListField(
        child=serializers.ListField(child=serializers.ListField(child=serializers.FloatField(), min_length=2, max_length=2), min_length=2),
        min_length=1,
        max_length=3,
    )
    load_lbs = serializers.IntegerField(min_value=1, max_value=MAX_LOAD_LBS)
