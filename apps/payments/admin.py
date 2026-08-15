from django.contrib import admin

from .models import Payment, PaymentCallbackLog

admin.site.register(Payment)
admin.site.register(PaymentCallbackLog)
