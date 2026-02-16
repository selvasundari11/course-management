from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    path('', views.home, name='home'),
    path('courses/', views.course_list, name='course_list'),
    path('courses/<slug:slug>/', views.course_detail, name='course_detail'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('enroll/<slug:slug>/', views.enroll_course, name='enroll_course'),
    path('verify-payment/', views.verify_payment, name='verify_payment'),
    path('course/<slug:course_slug>/module/<int:module_id>/', 
         views.module_detail, name='module_detail'),
]
