from django import forms
from .models import Category, Transaction

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["kind", "name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Например: Продукты"}),
            "kind": forms.Select(attrs={"class": "form-select"}),
        }

class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ["date", "category", "amount", "note"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"step": "0.01", "class": "form-control"}),
            "note": forms.TextInput(attrs={"class": "form-control", "placeholder": "Комментарий (необязательно)"}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user is not None:
            qs = Category.objects.filter(user=user).order_by("kind", "name")
            self.fields["category"].queryset = qs

            # Чтобы в выборе было видно тип (🟢 доход / 🔴 расход)
            def _label(c):
                return ("🟢 Доход · " if c.kind == Category.Kind.INCOME else "🔴 Расход · ") + c.name
            self.fields["category"].label_from_instance = _label