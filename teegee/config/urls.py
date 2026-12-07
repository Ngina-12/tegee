from django.conf import settings
from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import include, path, re_path
from django.views.static import serve


@login_required
def library_page(request):
    return render(request, "index.html")


urlpatterns = [
    path("", library_page, name="home"),
    path("api/", include("catalog.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    path("admin/", admin.site.urls),
    # Product photos. Fine for a small private catalogue; use a Render disk or S3/Cloudinary as it grows.
    re_path(r"^media/(?P<path>.*)$", login_required(serve), {"document_root": settings.MEDIA_ROOT}),
]
