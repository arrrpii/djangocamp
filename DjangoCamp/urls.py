"""
URL configuration for DjangoCamp project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from main.views import home, services, missions, actualites, contact, financement, clients, mentions, \
        confidentialite
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
        path('admin/', admin.site.urls),
        path('', home, name='home'),
        path('services/', services, name='services'),
        path('missions/', missions, name='missions'),
        path('actualites/', actualites, name='actualites'),
        path('contact/', contact, name='contact'),
        path('financement/', financement, name='financement'),
        path('clients/', clients, name='clients'),
        path('mentions/', mentions, name='mentions'),
        path('confidentialite/', confidentialite, name='confidentialite'),
        path('api/', include('creditcamp_bot.urls')),
]

