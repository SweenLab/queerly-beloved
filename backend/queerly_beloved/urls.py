from django.http import JsonResponse, FileResponse, HttpResponse
from django.conf import settings
from django.urls import include, path

def health(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [path("api/health/", health), path("api/auth/", include("accounts.urls")), path("api/", include("planning.urls"))]


def app_index(request):
    path = settings.STATIC_ROOT / "index.html"
    if not path.exists():
        return HttpResponse("Frontend has not been built.", status=503)
    response = FileResponse(path.open("rb"), content_type="text/html")
    response["Cache-Control"] = "no-cache"
    return response

urlpatterns += [path("", app_index)]
