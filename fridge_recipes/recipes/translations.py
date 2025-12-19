INGREDIENT_TRANSLATION = {
    # Русские → Английские
    'яйца': 'eggs',
    'яйцо': 'egg',
    'молоко': 'milk',
    'мука': 'flour',
    'сахар': 'sugar',
    'масло': 'butter',
    'сливочное масло': 'butter',
    'помидор': 'tomato',
    'помидоры': 'tomatoes',
    'огурец': 'cucumber',
    'огурцы': 'cucumbers',
    'сыр': 'cheese',
    'курица': 'chicken',
    'куриное филе': 'chicken breast',
    'лук': 'onion',
    'чеснок': 'garlic',
    'соль': 'salt',
    'перец': 'pepper',
    'оливковое масло': 'olive oil',
    'уксус': 'vinegar',
    'сметана': 'sour cream',
    'свекла': 'beetroot',
    'картофель': 'potato',
    'картошка': 'potato',
    'морковь': 'carrot',
    'капуста': 'cabbage',
    'рис': 'rice',
    'макароны': 'pasta',
    'хлеб': 'bread',
    'вода': 'water',
    'укроп': 'dill',
    'петрушка': 'parsley',
}

def translate_ingredients(ingredient_list):
    translated = []
    for ing in ingredient_list:
        # Приводим к нижнему регистру и убираем лишние пробелы
        key = ing.strip().lower()
        # Сначала пробуем точное совпадение
        eng = INGREDIENT_TRANSLATION.get(key)
        if eng:
            translated.append(eng)
        else:
            # Если нет перевода — оставляем как есть (может быть уже на английском)
            translated.append(ing)
    return translated