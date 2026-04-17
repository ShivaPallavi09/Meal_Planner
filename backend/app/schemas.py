"""Pydantic models for request/response validation."""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime


class IngredientItem(BaseModel):
    quantity: str = ""
    unit: str = ""
    item: str = ""


class NutritionInfo(BaseModel):
    calories: str = "0"
    protein: str = "0g"
    carbs: str = "0g"
    fat: str = "0g"


class RelatedRecipe(BaseModel):
    title: str = ""
    description: str = ""


class RecipeBase(BaseModel):
    url: str
    title: str
    cuisine: str
    difficulty: str
    prep_time: str
    cook_time: str
    total_time: str
    servings: str
    ingredients: List[IngredientItem]
    instructions: List[str]
    nutrition: NutritionInfo
    substitutions: List[str]
    shopping_list: Dict[str, List[str]]
    related_recipes: List[RelatedRecipe]


class RecipeResponse(RecipeBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class RecipeListItem(BaseModel):
    id: int
    title: str
    cuisine: str
    difficulty: str
    created_at: datetime

    class Config:
        from_attributes = True


class URLInput(BaseModel):
    url: str


class MealPlanInput(BaseModel):
    recipe_ids: List[int]


class MealPlanResponse(BaseModel):
    recipes: List[str]
    combined_shopping_list: Dict[str, List[str]]
