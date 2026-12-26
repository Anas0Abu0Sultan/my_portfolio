from django.urls import path
from . import views, academic_views
from django.contrib.auth import views as auth_view

urlpatterns = [
    path('dashboard/academic-support/reorder/',academic_views.reorder,name='academic_reorder'),
    path('dashboard/academic-support/public-copy/<int:asset_id>/edit/',academic_views.asset_edit,name='academic_asset_edit'),
    path('dashboard/academic-support/offer/<int:entry_id>/delete/',academic_views.offer_delete,name='academic_offer_delete'),
    path('dashboard/academic-support/public-copy/<int:asset_id>/approve/',academic_views.asset_approve,name='academic_asset_approve'),
    path('dashboard/academic-support/copy/',academic_views.copy_edit,name='academic_copy'),
    path('dashboard/academic-support/chapter/<int:entry_id>/images/',academic_views.gallery_edit,name='academic_gallery'),
    path('dashboard/academic-support/public-copy/<int:asset_id>/delete/',academic_views.asset_delete,name='academic_asset_delete'),
    path('academic-enquiry/',academic_views.academic_contact,name='academic_contact'),
    path('Anas-Abu-Sultan/', academic_views.public_page, name='academic_landing'),
    path('Anas-Abu-Sultan/academic-support/', academic_views.public_page, name='academic_support'),
    path('Anas-Abu-Sultan/academic-support/ar/', academic_views.public_page, {'lang':'ar'}, name='academic_support_ar'),
    path('Anas-Abu-Sultan/academic-support/preview/', academic_views.public_page, {'preview':True}, name='academic_preview'),
    path('Anas-Abu-Sultan/academic-support/preview/ar/', academic_views.public_page, {'preview':True,'lang':'ar'}, name='academic_preview_ar'),
    path('dashboard/academic-support/',academic_views.dashboard,name='academic_dashboard'),
    path('dashboard/academic-support/entry/<str:kind>/',academic_views.entry_edit,name='academic_entry_add'),
    path('dashboard/academic-support/entry/<str:kind>/<int:entry_id>/',academic_views.entry_edit,name='academic_entry_edit'),
    path('dashboard/academic-support/public-copy/',academic_views.asset_edit,name='academic_asset_add'),
    path('dashboard/academic-support/public-copy/<int:asset_id>/revoke/',academic_views.asset_revoke,name='academic_asset_revoke'),
    path('academic-evidence/<int:asset_id>/',academic_views.public_asset,name='academic_asset'),
    path('Anas-Abu-Sultan/portfolio/',views.home,name='home'),
    # path('add-personal-info/', views.add_personal_information, name='personal_info'),
    path('contact/',views.contact,name='contact'),
    path('update/<int:id>/', views.update, name='update_personal_info'),

    path('login/',auth_view.LoginView.as_view(template_name='my_registration/login.html'),name='login'),
    # path('logout/',auth_view.LogoutView.as_view(template_name='my_registration/logged_out.html'),name='logout'),
    path('logout/', views.logout_view, name='logout'),
     path('password-reset/',auth_view.PasswordResetView.as_view(template_name='my_registration/password_reset_form.html'),name='password_reset'),# تغيير كلمة السر من خارج الموقع بكون نسي كلمة المرور 
     path('password-reset/done/',auth_view.PasswordResetDoneView.as_view(template_name='my_registration/password_reset_done.html'),name='password_reset_done'),# تم تغيير كلمة السر بنجاح

     path('password-reset/<uidb64>/<token>',auth_view.PasswordResetConfirmView.as_view(template_name='my_registration/password_reset_confirm.html'),name='password_reset_confirm'),# uniqe intyfire to create url for reset password 
     path('password-reset/complete/',auth_view.PasswordResetCompleteView.as_view(template_name='my_registration/password_reset_complete.html'),name='password_reset_complete'),# تم تغيير كلمة السر بنجاح

     path('update-skills/<int:id>/',views.update_skills,name="update_skills"),
     path('add-skill/', views.add_skill, name='add_skill'),
     path('delete-skill/<int:id>/', views.delete_skill, name='delete_skill'),
     path('update-education/<int:id>/',views.update_education,name='update_education'),


    path('add-experience/', views.add_experiance, name='add_experience'),  
    path('update-experience/<int:id>/', views.update_experience, name='update_experience'),  
    path('delete-experience/<int:id>/', views.delete_experience, name='delete_experience'), 


    path('add_project/', views.add_project, name='add_project'),  # URL for adding a project
    path('add_project/<int:project_id>/add_image/', views.add_project_image, name='add_project_image'),
    path('update-project/<int:id>/', views.update_project, name='update_project'),  
    path('delete-project/<int:id>/', views.delete_project, name='delete_project'), 

    path('add-service/',views.add_service,name='add_service'),
    path('update-service/<int:id>/', views.update_service, name='update_service'),  
    path('delete-service/<int:id>/', views.delete_service, name='delete_service'), 
    path('add-can-do/<int:service_id>/',views.add_can_do,name='add_can_do'),

    path('project-detail/<int:id>/', views.project_detail, name='project_detail'), 


 ]
