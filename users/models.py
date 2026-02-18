from django.db import models
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.fields import JSONField

# Create your models here.

# class RoleMaster(models.Model):
#     role = models.CharField(max_length=15, blank=True, null=True)
#     description = models.CharField(max_length=100, blank=True, null=True)
#     is_active = models.BooleanField(default=True, blank=True, null=True)
    
#     class Meta:
#         db_table = 'role_master'

class CustomUser(AbstractUser):

    username = None
    phonenumber = models.CharField(max_length=15, unique=True, blank=True, null=True)
    email = models.EmailField(max_length=50, blank=True, null=True)
    role = models.CharField(max_length=20, default='consumer')
    age = models.IntegerField(blank=True, null=True)
    gender = models.CharField(max_length=10, blank=True, null=True)
    # profile_picture = JSONField(default=dict, null=True, blank=True)
    is_married = models.BooleanField(default=None, null=True, blank=True)
    address = JSONField(default=dict, blank=True, null=True)
    is_active = models.BooleanField(default=True, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    created_by = models.IntegerField(blank=True, null=True)
    modified_at = models.DateTimeField(auto_now=True, blank=True, null=True)
    modified_by = models.IntegerField(blank=True, null=True)

    USERNAME_FIELD = 'phonenumber'
    REQUIRED_FIELDS = []
    class Meta:
        db_table = 'custom_user'
    def __str__(self):
        return str(self.phonenumber)
    def get_user_name(self):
        return f'{self.first_name if self.first_name else ""} {self.last_name if self.last_name else ""}'