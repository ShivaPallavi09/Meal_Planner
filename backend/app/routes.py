"""API route handlers."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import logging

from .database import get_db
from .models import Recipe
from .schemas import URLInput, RecipeResponse, RecipeListItem, MealPlanInput, MealPlanResponse
from .scraper import scrape_recipe_with_html, clean_url, parse_recipe_from_json_ld
from .llm_service import extract_recipe_data, enhance_recipe_data, generate_meal_plan

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["recipes"])


@router.post("/extract", response_model=RecipeResponse)
def extract_recipe(input_data: URLInput, db: Session = Depends(get_db)):
    """Extract recipe data from a URL."""
    # Clean URL: remove stray spaces and whitespace
    url = clean_url(str(input_data.url))

    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid URL. Must start with http:// or https://")

    # Check if URL already exists in database (caching)
    existing = db.query(Recipe).filter(Recipe.url == url).first()
    if existing:
        logger.info(f"Returning cached recipe for URL: {url}")
        return existing

    # Step 1: Scrape the page
    try:
        page_text, raw_html = scrape_recipe_with_html(url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to scrape URL: {str(e)}")

    if not page_text or len(page_text.strip()) < 50:
        raise HTTPException(status_code=400, detail="Could not extract meaningful content from the URL")

    # Step 2: Try JSON-LD direct parsing first (NO LLM call needed)
    recipe_data = parse_recipe_from_json_ld(raw_html)

    if recipe_data:
        logger.info(f"Extracted recipe from JSON-LD directly: {recipe_data.get('title')}")
        # Optionally enhance with LLM (will silently fail if quota exhausted)
        recipe_data = enhance_recipe_data(recipe_data)
    else:
        # Fallback: use full LLM extraction (only when no JSON-LD data)
        logger.info("No JSON-LD found, falling back to full LLM extraction")
        try:
            recipe_data = extract_recipe_data(page_text, url)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to extract recipe data: {str(e)}")

    # Step 3: Save to database
    try:
        recipe = Recipe(
            url=url,
            title=recipe_data.get("title", "Unknown Recipe"),
            cuisine=recipe_data.get("cuisine", "Unknown"),
            difficulty=recipe_data.get("difficulty", "medium"),
            prep_time=recipe_data.get("prep_time", "N/A"),
            cook_time=recipe_data.get("cook_time", "N/A"),
            total_time=recipe_data.get("total_time", "N/A"),
            servings=recipe_data.get("servings", "N/A"),
            ingredients=recipe_data.get("ingredients", []),
            instructions=recipe_data.get("instructions", []),
            nutrition=recipe_data.get("nutrition", {}),
            substitutions=recipe_data.get("substitutions", []),
            shopping_list=recipe_data.get("shopping_list", {}),
            related_recipes=recipe_data.get("related_recipes", []),
            raw_html=raw_html[:500000] if raw_html else None,  # Limit raw HTML size
        )
        db.add(recipe)
        db.commit()
        db.refresh(recipe)
        logger.info(f"Saved recipe: {recipe.title} (ID: {recipe.id})")
        return recipe

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to save recipe: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save recipe: {str(e)}")


@router.get("/recipes", response_model=list[RecipeListItem])
def list_recipes(db: Session = Depends(get_db)):
    """List all saved recipes."""
    recipes = db.query(Recipe).order_by(Recipe.created_at.desc()).all()
    return recipes


@router.get("/recipes/{recipe_id}", response_model=RecipeResponse)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    """Get full recipe details by ID."""
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@router.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    """Delete a recipe by ID."""
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    db.delete(recipe)
    db.commit()
    logger.info(f"Deleted recipe ID: {recipe_id}")
    return {"message": "Recipe deleted successfully"}


@router.post("/meal-plan", response_model=MealPlanResponse)
def create_meal_plan(input_data: MealPlanInput, db: Session = Depends(get_db)):
    """Generate a meal plan from selected recipes."""
    if len(input_data.recipe_ids) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 recipes for a meal plan")

    if len(input_data.recipe_ids) > 7:
        raise HTTPException(status_code=400, detail="Select at most 7 recipes for a meal plan")

    recipes = db.query(Recipe).filter(Recipe.id.in_(input_data.recipe_ids)).all()

    if len(recipes) != len(input_data.recipe_ids):
        raise HTTPException(status_code=404, detail="One or more recipes not found")

    recipes_data = []
    for recipe in recipes:
        recipes_data.append({
            "title": recipe.title,
            "ingredients": recipe.ingredients,
            "shopping_list": recipe.shopping_list,
        })

    result = generate_meal_plan(recipes_data)
    return result
