from django.urls import path

from .views import (
    MyNotificationListView,
    MyNotificationMarkAllReadView,
    MyNotificationMarkReadView,
    MyUnreadCountView,
)

urlpatterns = [
    path("mine/", MyNotificationListView.as_view(), name="notifications-mine"),
    path("mine/unread-count/", MyUnreadCountView.as_view(), name="notifications-mine-unread-count"),
    path(
        "mine/<uuid:pk>/read/",
        MyNotificationMarkReadView.as_view(),
        name="notifications-mine-read",
    ),
    path(
        "mine/read-all/",
        MyNotificationMarkAllReadView.as_view(),
        name="notifications-mine-read-all",
    ),
]
