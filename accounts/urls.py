from django.urls import path
from accounts.views import *

app_name = 'accounts'

urlpatterns = [
    path('details/', account_details, name='account_details'), 
    path('edit/details/', edit_account_details, name='edit_account_details'), 
    
    path('store/<int:sid>/details/', store_details, name='store_details'), 

    path('log-in/', log_in, name='log_in'),
    path('sign-up/', sign_up, name='sign_up'),
    path('log-out/', log_out, name='log_out'),
    
    path('verify-registration/<uuid:registration_id>/', verify_registration, name='verify_registration' ),
    path('registration/complete/<uuid:registration_id>/', complete_pending_registration, name='complete_pending_registration' ),
    path( 'registration/finish/<uuid:registration_id>/', finish_registration, name='finish_registration'),
    
    path('check/username/', check_username, name='check_username'),
    path('check/phone-number/', check_phone_number, name='check_phone_number'),
    
    path('forget-password/', forget_password, name='forget_password'),
    path('forget-password/verify/', verify_password_reset, name='verify_password_reset' ),
    path('forget-password/resend/', resend_password_reset_code, name='resend_password_reset_code'),
    path( 'forget-password/new-password/', set_new_password, name='set_new_password'),
]