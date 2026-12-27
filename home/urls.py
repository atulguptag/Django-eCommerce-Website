from django.urls import path
from home.views import *

urlpatterns = [
    path('', index, name="index"),
    path('catalogue/', catalogue, name='catalogue'),
    path('search/', catalogue, name='product_search'),
    path('contact/', information, name='contact'),
    path('about/', information, name='about'),
    path('terms-and-conditions/', information, name='terms-and-conditions'),
    path('privacy-policy/', information, name='privacy-policy'),
    path('design-system/', style_guide, name='style_guide'),
]
