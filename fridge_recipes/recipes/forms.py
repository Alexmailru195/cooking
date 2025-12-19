from django import forms


class IngredientForm(forms.Form):
    ingredients = forms.CharField(
        widget=forms.Textarea(attrs={'placeholder': 'яйца, молоко, сахар...'}),
        label="Ингредиенты"
    )
    max_time = forms.IntegerField(
        required=False,
        min_value=5,
        max_value=300,
        label="Макс. время готовки (минут)",
        widget=forms.NumberInput(attrs={'placeholder': 'Например: 30'})
    )
