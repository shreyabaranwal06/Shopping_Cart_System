from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile, Review

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    
class ProfileForm(forms.ModelForm):
   
     class Meta:
        model = Profile
        fields = [
            'phone',
            'address',
            'city',
            'pincode'
        ]

class ReviewForm(forms.ModelForm):

    class Meta:
        model = Review
        fields = ['rating', 'review']

        widgets = {
            'rating': forms.Select(
                choices=[
                    (1, '⭐ 1'),
                    (2, '⭐⭐ 2'),
                    (3, '⭐⭐⭐ 3'),
                    (4, '⭐⭐⭐⭐ 4'),
                    (5, '⭐⭐⭐⭐⭐ 5'),
                ]
            ),

            'review': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Write your review...'
                }
            ),
        }