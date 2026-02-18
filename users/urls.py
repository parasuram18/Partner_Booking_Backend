from django.urls import path

from users.views import RegisterAPIView, LoginApi

urlpatterns = [
    # path('roles/', RoleMasterDetailAPIView.as_view(), name = "role_master_detail"),

    path('register/', RegisterAPIView.as_view(), name="register_user"),

    path('login/', LoginApi.as_view(), name="login_user"),

]
