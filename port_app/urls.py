from django.urls import path
from . import views
from django.contrib.auth import views as auth_view

urlpatterns = [
    path('Anas-Abu-Sultan/',views.home,name='home'),
    # path('add-personal-info/', views.add_personal_information, name='personal_info'),
    path('contact/',views.contact,name='contact'),
    path('update/<int:id>/', views.update, name='update_personal_info'),

    path('login/',auth_view.LoginView.as_view(template_name='my_registration/login.html'),name='login'),
    path('logout/',auth_view.LogoutView.as_view(template_name='my_registration/logged_out.html'),name='logout'),

     path('password-reset/',auth_view.PasswordResetView.as_view(template_name='my_registration/password_reset_form.html'),name='password_reset'),# تغيير كلمة السر من خارج الموقع بكون نسي كلمة المرور 
     path('password-reset/done/',auth_view.PasswordResetDoneView.as_view(template_name='my_registration/password_reset_done.html'),name='password_reset_done'),# تم تغيير كلمة السر بنجاح

     path('password-reset/<uidb64>/<token>',auth_view.PasswordResetConfirmView.as_view(template_name='my_registration/password_reset_confirm.html'),name='password_reset_confirm'),# uniqe intyfire to create url for reset password 
     path('password-reset/complete/',auth_view.PasswordResetCompleteView.as_view(template_name='my_registration/password_reset_complete.html'),name='password_reset_complete'),# تم تغيير كلمة السر بنجاح

     path('update-skills/<int:id>/',views.update_skills,name="update_skills"),
     path('add-skill/', views.add_skill, name='add_skill'),
     path('delete-skill/<int:id>/', views.delete_skill, name='delete_skill'),


 ]
