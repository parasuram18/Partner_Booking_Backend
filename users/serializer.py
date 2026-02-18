from rest_framework import serializers

from users.models import CustomUser

# from users.models import RoleMaster




# class RoleMasterSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = RoleMaster
#         fields = "__all__"

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'phonenumber',
            'password',
            'role',
            'first_name',
            'last_name'
        ]

    def create(self, validated_data):
        password = validated_data.pop("password")

        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()

        return user
