from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .clients import geocode
from .errors import NoRouteError, UpstreamError
from .serializers import HeatmapRequestSerializer, PlanRequestSerializer
from . import services


def _error(message: str, code: int) -> Response:
    return Response({"error": message}, status=code)


class GeocodeView(APIView):
    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if len(q) < 3:
            return Response([])
        try:
            return Response(geocode.search(q))
        except UpstreamError as exc:
            return _error(str(exc), status.HTTP_502_BAD_GATEWAY)


class PlanView(APIView):
    def post(self, request):
        ser = PlanRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            result = services.plan(
                (data["origin"]["lon"], data["origin"]["lat"]),
                (data["destination"]["lon"], data["destination"]["lat"]),
                data["departure"],
                data["load_lbs"],
                data["checkpoint_miles"],
            )
        except NoRouteError as exc:
            return _error(str(exc), status.HTTP_422_UNPROCESSABLE_ENTITY)
        except UpstreamError as exc:
            return _error(str(exc), status.HTTP_502_BAD_GATEWAY)
        return Response(result)


class HeatmapView(APIView):
    """POST (not GET): the corridor is defined by route geometries, too large for a query string."""

    def post(self, request):
        ser = HeatmapRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        lines = [[(p[0], p[1]) for p in line] for line in data["routes"]]
        try:
            return Response(services.heatmap(lines, data["load_lbs"]))
        except UpstreamError as exc:
            return _error(str(exc), status.HTTP_502_BAD_GATEWAY)
