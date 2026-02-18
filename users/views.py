from django.shortcuts import render
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.decorators import permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from main.custom_permission import IsAdminUserRole
from users.jwt import custom_jwt_encode_handler, custom_payload_handler
from users.models import CustomUser
from users.serializer import RegisterSerializer
from rest_framework.decorators import api_view

from users.utils import get_role_from_token, is_strong_password


# class RoleMasterDetailAPIView(APIView):

#     permission_classes = [IsAdminUserRole]


#     def get_object(self, role_id):
#         try:
#             return RoleMaster.objects.get(pk=role_id, is_active=True)
#         except RoleMaster.DoesNotExist:
#             return None

#     def get(self, request):

#         data = request.query_params
#         role_id = data.get("id", None)

#         if role_id is not None:
#             role_obj = self.get_object(role_id)
#             if not role_obj:
#                 return Response({"error": "Role not found"}, status=404)
#             serializer = RoleMasterSerializer(role_obj)
#         else:
#             roles = RoleMaster.objects.filter(is_active=True)
#             serializer = RoleMasterSerializer(roles, many=True)

#         return Response(serializer.data)

#     def post(self, request):

#         serializer = RoleMasterSerializer(data=request.data)
#         if serializer.is_valid():
#             serializer.save()

#             return Response(serializer.data, status=status.HTTP_201_CREATED)
        
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#     def put(self, request):

#         data = request.data
#         role_id = data.get("id", None)

#         role_obj = self.get_object(role_id)
#         if not role_obj:
#             return Response({"error": "Role not found"}, status=status.HTTP_404_NOT_FOUND)

#         serializer = RoleMasterSerializer(role_obj, data=request.data)
#         if serializer.is_valid():
#             serializer.save()
#             return Response(serializer.data)
        
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#     def delete(self, request):

#         data = request.data
#         role_id = data.get("id", None)

#         role_obj = self.get_object(role_id)
#         if not role_obj:
#             return Response({"error": "Role not found"}, status=status.HTTP_404_NOT_FOUND)

#         role_obj.is_active = False   # Soft delete
#         role_obj.save()

#         return Response({"message": "Role deleted"})

@permission_classes([AllowAny])
class RegisterAPIView(APIView):

    def post(self, request):
        try:
            user_data = request.data
            first_name = user_data.get('first_name', '')
            last_name = user_data.get('last_name', '')
            phonenumber = user_data.get('phonenumber')
            email = user_data.get('email')
            role = user_data.get('role', 'consumer')
            password= user_data.get('password')
            age = user_data.get('age', 0)
            gender = user_data.get('gender', '')
            is_married = user_data.get('is_married', False)
            address = user_data.get('address', {})

            user_role = get_role_from_token(request)

            if role not in ['admin', 'partner', 'consumer']:
                return Response({'status':'Error', "message": "INvalid role" }, status=status.HTTP_400_BAD_REQUEST)

            if role == 'partner' and user_role != 'admin':
                return Response({"status":"error", "message":"you are not allowed to perform this action"}, status=status.HTTP_401_UNAUTHORIZED)

            if CustomUser.objects.filter(phonenumber=phonenumber, is_active=True).exists():
                return Response({"status":"warning", "message":"Phone number already exists"}, status=status.HTTP_200_OK)

            password = is_strong_password(password)
            if not password:
                return Response({"status":"warning", "message": "Enter a valid password (e.g. A@strong123)"}, status=status.HTTP_200_OK)

            user = CustomUser(
                first_name = first_name,
                last_name = last_name,
                email = email,
                phonenumber = phonenumber,
                role = role,
                age = age,
                gender = gender,
                is_married = is_married,
                address = address
            )

            user.set_password(password)
            user.save()

            return Response({"message": "User registered successfully"})

        except Exception as e:
            return Response({'status':'Error', "message":str(e)}, status=status.HTTP_400_BAD_REQUEST)


@permission_classes([AllowAny, ])
class LoginApi(APIView):
    def get(self, request):
        try:
            phonenumber = request.data.get("phonenumber")
            password = request.data.get("password")
            try:
                user_obj = CustomUser.objects.get(phonenumber=phonenumber)
            except:
                return Response({"status":"error", "message": "Invalid Phonenumber"}, status=status.HTTP_400_BAD_REQUEST)

            if not user_obj.is_active:
                return Response({'status':"warning", "message":"You account was inactive. Please contact to the Admin...!"}, status=status.HTTP_400_BAD_REQUEST)

            is_valid = user_obj.check_password(password)
            
            if not is_valid:
                return Response({"status":"error", "message":"Incorret password"}, status=status.HTTP_400_BAD_REQUEST)

            payload = custom_payload_handler(user_obj)
            token = custom_jwt_encode_handler(payload)

            return Response({
                "status":"success", "message":"user login succesfully",
                "token":token,
                "role": user_obj.role,
                "user_id": user_obj.id
                }, status=status.HTTP_200_OK)

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"status":"error", "message":f"something went wrong {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        