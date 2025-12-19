from django.db import models


class Ingredient(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Recipe(models.Model):
    title = models.CharField(max_length=200)
    instructions = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('recipe', 'ingredient')


class LocalRecipe(models.Model):
    title = models.CharField(max_length=300)
    instructions = models.TextField()
    prep_time = models.IntegerField(null=True, blank=True)  # в минутах
    ingredients_text = models.TextField(help_text="Для поиска по строке")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class LocalIngredient(models.Model):
    name = models.CharField(max_length=100, unique=True, db_index=True)

    def __str__(self):
        return self.name

class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(LocalRecipe, on_delete=models.CASCADE, related_name='recipe_ingredients')
    ingredient = models.ForeignKey(LocalIngredient, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('recipe', 'ingredient')
