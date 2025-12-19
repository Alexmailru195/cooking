# recipes/views.py
import json
import requests
from io import BytesIO
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.template.loader import render_to_string
from xhtml2pdf import pisa

from .models import LocalRecipe
from .forms import IngredientForm
from .translations import translate_ingredients


# === Настройки ===
INGREDIENT_CATEGORIES = {
    "Мясо и птица": [
        ('курица', 'fas fa-drumstick-bite'),
        ('говядина', 'fas fa-drumstick-bite'),
        ('свинина', 'fas fa-drumstick-bite'),
        ('баранина', 'fas fa-drumstick-bite'),
        ('индейка', 'fas fa-drumstick-bite'),
        ('ветчина', 'fas fa-bacon'),
        ('колбаса', 'fas fa-hotdog'),
    ],
    "Рыба и морепродукты": [
        ('лосось', 'fas fa-fish'),
        ('тунец', 'fas fa-fish'),
        ('креветки', 'fas fa-shrimp'),
        ('кальмар', 'fas fa-seedling'),
        ('сельдь', 'fas fa-fish'),
    ],
    "Овощи": [
        ('помидоры', 'fas fa-tomato'),
        ('огурцы', 'fas fa-carrot'),
        ('лук', 'fas fa-onion'),
        ('чеснок', 'fas fa-seedling'),
        ('морковь', 'fas fa-carrot'),
        ('картофель', 'fas fa-carrot'),
        ('капуста', 'fas fa-seedling'),
        ('перец сладкий', 'fas fa-pepper-hot'),
        ('баклажан', 'fas fa-seedling'),
        ('цуккини', 'fas fa-seedling'),
    ],
    "Фрукты и ягоды": [
        ('яблоки', 'fas fa-apple-alt'),
        ('бананы', 'fas fa-apple-alt'),
        ('апельсины', 'fas fa-apple-alt'),
        ('клубника', 'fas fa-apple-alt'),
        ('лимоны', 'fas fa-apple-alt'),
        ('вишня', 'fas fa-apple-alt'),
    ],
    "Молочные продукты": [
        ('молоко', 'fas fa-glass-whiskey'),
        ('сыр', 'fas fa-cheese'),
        ('сливочное масло', 'fas fa-bread-slice'),
        ('сметана', 'fas fa-bowl-spoon'),
        ('йогурт', 'fas fa-bowl-spoon'),
        ('сливки', 'fas fa-bowl-spoon'),
    ],
    "Яйца и выпечка": [
        ('яйца', 'fas fa-egg'),
        ('мука', 'fas fa-wheat-alt'),
        ('сахар', 'fas fa-cube'),
        ('мед', 'fas fa-cube'),
        ('разрыхлитель', 'fas fa-cube'),
        ('ваниль', 'fas fa-seedling'),
    ],
    "Масла и жиры": [
        ('оливковое масло', 'fas fa-bottle-droplet'),
        ('подсолнечное масло', 'fas fa-bottle-droplet'),
        ('кокосовое масло', 'fas fa-bottle-droplet'),
    ],
    "Специи и приправы": [
        ('соль', 'fas fa-salt-shaker'),
        ('перец', 'fas fa-pepper-hot'),
        ('куркума', 'fas fa-seedling'),
        ('паприка', 'fas fa-pepper-hot'),
        ('кориандр', 'fas fa-seedling'),
        ('лавровый лист', 'fas fa-seedling'),
        ('чёрный перец горошком', 'fas fa-pepper-hot'),
    ],
    "Крупы и бобовые": [
        ('рис', 'fas fa-wheat-alt'),
        ('гречка', 'fas fa-wheat-alt'),
        ('овсянка', 'fas fa-wheat-alt'),
        ('чечевица', 'fas fa-seedling'),
        ('фасоль', 'fas fa-seedling'),
        ('горох', 'fas fa-seedling'),
    ],
    "Орехи и сухофрукты": [
        ('миндаль', 'fas fa-seedling'),
        ('грецкие орехи', 'fas fa-seedling'),
        ('фундук', 'fas fa-seedling'),
        ('изюм', 'fas fa-apple-alt'),
        ('курага', 'fas fa-apple-alt'),
    ],
}


# === Вспомогательные функции ===
def find_local_recipes(ingredient_list):
    """Ищет локальные рецепты по ингредиентам"""
    if not ingredient_list:
        return []
    queryset = LocalRecipe.objects.all()
    for ing in ingredient_list:
        queryset = queryset.filter(ingredients_text__icontains=ing)
    results = []
    for recipe in queryset[:100]:
        results.append({
            'id': f"local_{recipe.id}",
            'title': recipe.title,
            'image': recipe.image_url or 'https://via.placeholder.com/300x200?text=Local+Recipe',
            'usedIngredientCount': len(ingredient_list),
            'missedIngredientCount': 0,
            'totalIngredients': len(ingredient_list),
            'readyInMinutes': recipe.prep_time or 45,
            'is_local': True
        })
    return results


# === Основные представления ===
def recipe_search(request):
    results = []
    ingredients_display = []
    saved_fridge = request.session.get('fridge_ingredients', '')

    if request.method == 'POST':
        form = IngredientForm(request.POST)
        if form.is_valid():
            raw_input = form.cleaned_data['ingredients']
            request.session['fridge_ingredients'] = raw_input

            # Парсим ингредиенты
            if ',' in raw_input:
                ingredient_list = [x.strip().lower() for x in raw_input.split(',') if x.strip()]
            else:
                ingredient_list = [x.strip().lower() for x in raw_input.split('\n') if x.strip()]

            ingredients_display = ingredient_list
            translated_ingredients = translate_ingredients(ingredient_list)
            ingredients_str = ",".join(translated_ingredients)

            # 1. Получаем локальные рецепты
            local_results = find_local_recipes(ingredient_list)

            # 2. Получаем рецепты из Spoonacular
            api_results = []
            api_key = settings.SPOONACULAR_API_KEY
            url = "https://api.spoonacular.com/recipes/findByIngredients"
            params = {
                'ingredients': ingredients_str,
                'number': 100,
                'ranking': 1,
                'ignorePantry': True,
                'apiKey': api_key
            }

            try:
                response = requests.get(url, params=params, timeout=10)
                if response.status_code == 200:
                    api_results = response.json()

                    # Фильтр по времени
                    if form.cleaned_data.get('max_time'):
                        max_time = form.cleaned_data['max_time']
                        api_results = [r for r in api_results if r.get('readyInMinutes', 999) <= max_time]

                    # Добавляем totalIngredients и флаг
                    for recipe in api_results:
                        used = recipe.get('usedIngredientCount', 0)
                        missed = recipe.get('missedIngredientCount', 0)
                        recipe['totalIngredients'] = used + missed
                        recipe['is_local'] = False

            except Exception as e:
                print("API Error:", e)

            # 3. Объединяем и сортируем ВСЕ рецепты
            results = local_results + api_results

            # Строгая сортировка: сначала по missed, потом по времени
            def recipe_key(r):
                missed = r.get('missedIngredientCount', 999)
                time = r.get('readyInMinutes', 999)
                return (missed, time)

            results.sort(key=recipe_key)

    else:
        form = IngredientForm(initial={'ingredients': saved_fridge}) if saved_fridge else IngredientForm()

    recipes_json = json.dumps(results, ensure_ascii=False)
    return render(request, 'recipes/search.html', {
        'form': form,
        'results': results,
        'results_json': recipes_json,
        'ingredients_display': ingredients_display,
        'ingredient_categories': INGREDIENT_CATEGORIES,
    })


def recipe_detail(request, recipe_id):
    if str(recipe_id).startswith('local_'):
        local_id = recipe_id.replace('local_', '')
        recipe = get_object_or_404(LocalRecipe, id=local_id)
        return render(request, 'recipes/local_detail.html', {'recipe': recipe})
    else:
        api_key = settings.SPOONACULAR_API_KEY
        url = f"https://api.spoonacular.com/recipes/{recipe_id}/information"
        params = {'apiKey': api_key, 'language': 'ru', 'includeNutrition': False}
        try:
            response = requests.get(url, params=params, timeout=10)
            recipe = response.json() if response.status_code == 200 else None
        except Exception as e:
            print("Detail API error:", e)
            recipe = None
        return render(request, 'recipes/detail.html', {'recipe': recipe})


def local_recipe_detail(request, recipe_id):
    recipe = get_object_or_404(LocalRecipe, id=recipe_id)
    return render(request, 'recipes/local_detail.html', {'recipe': recipe})


def recipe_pdf(request, recipe_id):
    if str(recipe_id).startswith('local_'):
        local_id = recipe_id.replace('local_', '')
        recipe = get_object_or_404(LocalRecipe, id=local_id)
        html = render_to_string('recipes/recipe_pdf.html', {'recipe': {
            'title': recipe.title,
            'readyInMinutes': recipe.prep_time,
            'extendedIngredients': [{'original': ing} for ing in recipe.ingredients_text.split(',')],
            'instructions': recipe.instructions
        }})
    else:
        api_key = settings.SPOONACULAR_API_KEY
        try:
            response = requests.get(
                f"https://api.spoonacular.com/recipes/{recipe_id}/information",
                params={'apiKey': api_key, 'language': 'ru'},
                timeout=10
            )
            recipe = response.json() if response.status_code == 200 else None
            if not recipe:
                return HttpResponse("Рецепт не найден", status=404)
            html = render_to_string('recipes/recipe_pdf.html', {'recipe': recipe})
        except Exception as e:
            return HttpResponse("Ошибка загрузки рецепта", status=500)

    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)
    if not pdf.err:
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="recipe_{recipe_id}.pdf"'
        return response
    return HttpResponse("Ошибка генерации PDF", status=500)


def clear_fridge(request):
    if 'fridge_ingredients' in request.session:
        del request.session['fridge_ingredients']
    return redirect('recipe_search')


def toggle_favorite(request, recipe_id):
    favorites = request.session.get('favorites', [])
    if recipe_id in favorites:
        favorites.remove(recipe_id)
        is_favorite = False
    else:
        favorites.append(recipe_id)
        is_favorite = True
    request.session['favorites'] = favorites
    return JsonResponse({'is_favorite': is_favorite, 'count': len(favorites)})


def favorites_page(request):
    favorites = request.session.get('favorites', [])
    recipes = []
    api_key = settings.SPOONACULAR_API_KEY

    for rid in favorites:
        try:
            if str(rid).startswith('local_'):
                local_id = rid.replace('local_', '')
                local_recipe = LocalRecipe.objects.get(id=local_id)
                recipes.append({
                    'id': rid,
                    'title': local_recipe.title,
                    'image': local_recipe.image_url or 'https://via.placeholder.com/300x200?text=Local',
                    'is_local': True
                })
            else:
                url = f"https://api.spoonacular.com/recipes/{rid}/information"
                response = requests.get(url, params={'apiKey': api_key, 'language': 'ru'}, timeout=5)
                if response.status_code == 200:
                    recipes.append(response.json())
        except Exception as e:
            continue

    return render(request, 'recipes/favorites.html', {'recipes': recipes})
