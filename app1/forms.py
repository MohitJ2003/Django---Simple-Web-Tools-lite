from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm


class MyForm(forms.Form):
    # Define your form fields here
    name = forms.CharField(label='Name')
    email = forms.EmailField(label='Email')
    # Add more fields as needed


class CreateNewBillFile(forms.Form):
    billprice = forms.NumberInput()
    custbillfilenm = forms.CharField(label='Email')


class PaymentHistoryFilterForm(forms.Form):
    transaction_id = forms.CharField(required=False, label="Transaction ID")
    account_name = forms.CharField(required=False, label="Account Name")
    payment_mode = forms.CharField(required=False, label="Payment Mode")
    from_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    to_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    