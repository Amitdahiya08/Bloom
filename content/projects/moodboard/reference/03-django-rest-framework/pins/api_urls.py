from rest_framework.routers import DefaultRouter

from pins.api import BoardViewSet

router = DefaultRouter()
router.register("boards", BoardViewSet, basename="board")

urlpatterns = router.urls
