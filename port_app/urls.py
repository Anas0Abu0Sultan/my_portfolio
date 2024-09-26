from django.urls import path
from . import views

urlpatterns = [
    path('Anas-Abu-Sultan/',views.home,name='home'),
    path('add-personal-info/', views.add_personal_information, name='personal_info'),
    path('contact/',views.contact,name='contact'),

 ]
