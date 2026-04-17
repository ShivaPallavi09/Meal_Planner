"""LLM service using LangChain with Google Gemini with retry logic."""
import json
import re
import os
import time
import logging
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()
logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Models to try in order (fallback chain)
MODEL_CHAIN = [
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemini-1.5-flash",
]

# Retry configuration
MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 15  # Gemini suggests ~11s, we use 15 for safety


def _create_llm(model_name: str) -> ChatGoogleGenerativeAI:
    """Create a Gemini LLM instance for the given model."""
    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=GEMINI_API_KEY,
        temperature=0.3,
    )


# Maximum total time (seconds) to spend retrying before giving up
MAX_TOTAL_RETRY_SECONDS = 60


def _invoke_with_retry(chain_factory, invoke_args: dict) -> str:
    """Invoke an LLM chain with retry + exponential backoff + model fallback.

    Args:
        chain_factory: A callable(model_name) that returns a runnable chain.
        invoke_args: The dict to pass to chain.invoke().

    Returns:
        The LLM response content string.
    """
    last_error = None
    start_time = time.time()

    for model_name in MODEL_CHAIN:
        # Check if we've exceeded the total time budget
        elapsed = time.time() - start_time
        if elapsed > MAX_TOTAL_RETRY_SECONDS:
            break

        for attempt in range(1, MAX_RETRIES + 1):
            # Check time budget before each attempt
            elapsed = time.time() - start_time
            if elapsed > MAX_TOTAL_RETRY_SECONDS:
                logger.warning(f"Total retry time budget ({MAX_TOTAL_RETRY_SECONDS}s) exceeded after {elapsed:.1f}s")
                break

            try:
                chain = chain_factory(model_name)
                response = chain.invoke(invoke_args)
                logger.info(f"LLM call succeeded with model={model_name} on attempt {attempt}")
                return response.content
            except Exception as e:
                last_error = e
                error_str = str(e)
                is_rate_limit = "429" in error_str or "quota" in error_str.lower() or "rate" in error_str.lower()

                if is_rate_limit and attempt < MAX_RETRIES:
                    # Calculate backoff but respect total time budget
                    backoff = INITIAL_BACKOFF_SECONDS * (2 ** (attempt - 1))
                    retry_match = re.search(r'retry.*?(\d+(?:\.\d+)?)\s*s', error_str, re.IGNORECASE)
                    if retry_match:
                        suggested = float(retry_match.group(1))
                        backoff = max(backoff, suggested + 2)

                    # Don't wait longer than remaining time budget
                    remaining = MAX_TOTAL_RETRY_SECONDS - (time.time() - start_time)
                    if backoff > remaining:
                        logger.warning(f"Backoff {backoff:.1f}s exceeds remaining budget {remaining:.1f}s, skipping to next model")
                        break

                    logger.warning(
                        f"Rate limited on {model_name} (attempt {attempt}/{MAX_RETRIES}). "
                        f"Retrying in {backoff:.1f}s..."
                    )
                    time.sleep(backoff)
                elif is_rate_limit:
                    logger.warning(
                        f"Rate limited on {model_name} after {MAX_RETRIES} attempts. "
                        f"Trying next model..."
                    )
                    break
                else:
                    # Non-rate-limit error, re-raise immediately
                    raise

    raise Exception(
        "Gemini API quota exhausted. Your free tier limit has been reached. "
        "To fix this: (1) Wait a few minutes for the quota to reset, or "
        "(2) Generate a new API key at https://aistudio.google.com/apikey and "
        "update your .env file, or (3) Enable billing on your Google Cloud project."
    )

RECIPE_EXTRACTION_PROMPT = """You are an expert recipe analyst. Analyze the following text scraped from a recipe blog and extract structured recipe data.

URL: {url}

Scraped Content:
{page_text}

Extract and return a JSON object with EXACTLY this structure (no markdown, no code blocks, just raw JSON):
{{
    "title": "Recipe title",
    "cuisine": "Cuisine type (e.g., American, Italian, Mexican, Indian, etc.)",
    "difficulty": "easy, medium, or hard",
    "prep_time": "e.g., 15 mins",
    "cook_time": "e.g., 30 mins",
    "total_time": "e.g., 45 mins",
    "servings": "e.g., 4",
    "ingredients": [
        {{"quantity": "1", "unit": "cup", "item": "flour"}},
        {{"quantity": "2", "unit": "tablespoons", "item": "butter"}}
    ],
    "instructions": [
        "Step 1 description",
        "Step 2 description"
    ],
    "nutrition": {{
        "calories": "estimated calories per serving",
        "protein": "estimated protein (e.g., 15g)",
        "carbs": "estimated carbs (e.g., 30g)",
        "fat": "estimated fat (e.g., 10g)"
    }},
    "substitutions": [
        "Replace ingredient X with Y for Z benefit",
        "Replace ingredient A with B for C benefit",
        "Replace ingredient D with E for F benefit"
    ],
    "shopping_list": {{
        "dairy": ["item1", "item2"],
        "produce": ["item1", "item2"],
        "pantry": ["item1", "item2"],
        "meat": ["item1"],
        "grains": ["item1"],
        "spices": ["item1", "item2"]
    }},
    "related_recipes": [
        {{"title": "Related Recipe 1", "description": "Brief description of why it's related"}},
        {{"title": "Related Recipe 2", "description": "Brief description"}},
        {{"title": "Related Recipe 3", "description": "Brief description"}}
    ]
}}

IMPORTANT RULES:
1. Extract accurate data from the page content. Do not make up ingredients or steps that aren't mentioned.
2. If a field is not found in the content, provide a reasonable estimate or "N/A".
3. Nutrition values should be reasonable estimates per serving based on the ingredients.
4. Provide exactly 3 substitutions that are practical and helpful.
5. Shopping list should categorize ALL ingredients into the correct categories.
6. Provide exactly 3 related recipe suggestions that complement this recipe.
7. Return ONLY valid JSON - no markdown formatting, no code blocks, no extra text."""

ENHANCE_RECIPE_PROMPT = """Given this recipe title and ingredient list, provide enhancements.
Title: {title}
Ingredients: {ingredients}

Return JSON with EXACTLY this structure (no markdown, no code blocks):
{{
    "nutrition": {{
        "calories": "estimated calories per serving",
        "protein": "e.g. 15g",
        "carbs": "e.g. 30g",
        "fat": "e.g. 10g"
    }},
    "substitutions": [
        "substitution 1",
        "substitution 2",
        "substitution 3"
    ],
    "related_recipes": [
        {{"title": "Recipe 1", "description": "Why it's related"}},
        {{"title": "Recipe 2", "description": "Why it's related"}},
        {{"title": "Recipe 3", "description": "Why it's related"}}
    ]
}}
Return ONLY valid JSON."""

MEAL_PLAN_PROMPT = """You are a meal planning assistant. Given the following recipes, create a combined shopping list.

Recipes:
{recipes_text}

Combine all ingredients from these recipes into a single shopping list grouped by category.
Deduplicate items and combine quantities where possible.

Return a JSON object with EXACTLY this structure (no markdown, no code blocks, just raw JSON):
{{
    "combined_shopping_list": {{
        "dairy": ["item1", "item2"],
        "produce": ["item1", "item2"],
        "pantry": ["item1", "item2"],
        "meat": ["item1"],
        "grains": ["item1"],
        "spices": ["item1", "item2"]
    }}
}}

Return ONLY valid JSON."""


def _parse_llm_json(text: str) -> dict:
    """Parse JSON from LLM response, handling markdown code blocks."""
    text = text.strip()
    # Remove markdown code blocks if present
    if text.startswith("```"):
        text = re.sub(r'^```(?:json)?\s*\n?', '', text)
        text = re.sub(r'\n?```\s*$', '', text)
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON from LLM response: {e}")
        logger.error(f"Response text: {text[:500]}")
        raise Exception(f"Failed to parse LLM response as JSON: {str(e)}")


def extract_recipe_data(page_text: str, url: str) -> dict:
    """Extract structured recipe data from scraped page text using LLM."""
    # Truncate page text to reduce token usage on free tier
    if len(page_text) > 10000:
        page_text = page_text[:10000]

    try:
        prompt = ChatPromptTemplate.from_template(RECIPE_EXTRACTION_PROMPT)

        def chain_factory(model_name):
            return prompt | _create_llm(model_name)

        response_text = _invoke_with_retry(chain_factory, {"page_text": page_text, "url": url})
        result = _parse_llm_json(response_text)

        # Validate and ensure all required fields exist
        defaults = {
            "title": "Unknown Recipe",
            "cuisine": "Unknown",
            "difficulty": "medium",
            "prep_time": "N/A",
            "cook_time": "N/A",
            "total_time": "N/A",
            "servings": "N/A",
            "ingredients": [],
            "instructions": [],
            "nutrition": {"calories": "N/A", "protein": "N/A", "carbs": "N/A", "fat": "N/A"},
            "substitutions": [],
            "shopping_list": {"dairy": [], "produce": [], "pantry": [], "meat": [], "grains": [], "spices": []},
            "related_recipes": [],
        }
        for key, default in defaults.items():
            if key not in result:
                result[key] = default

        # Validate ingredients structure
        validated_ingredients = []
        for ing in result.get("ingredients", []):
            if isinstance(ing, dict):
                validated_ingredients.append({
                    "quantity": str(ing.get("quantity", "")),
                    "unit": str(ing.get("unit", "")),
                    "item": str(ing.get("item", "")),
                })
        result["ingredients"] = validated_ingredients

        # Ensure shopping_list has all categories
        shopping_categories = ["dairy", "produce", "pantry", "meat", "grains", "spices"]
        if not isinstance(result.get("shopping_list"), dict):
            result["shopping_list"] = {cat: [] for cat in shopping_categories}
        else:
            for cat in shopping_categories:
                if cat not in result["shopping_list"]:
                    result["shopping_list"][cat] = []

        # Validate related_recipes structure
        validated_related = []
        for rec in result.get("related_recipes", []):
            if isinstance(rec, dict):
                validated_related.append({
                    "title": str(rec.get("title", "")),
                    "description": str(rec.get("description", "")),
                })
        result["related_recipes"] = validated_related

        logger.info(f"Successfully extracted recipe data for: {result.get('title', 'Unknown')}")
        return result

    except Exception as e:
        logger.error(f"LLM extraction failed: {e}")
        raise Exception(f"Failed to extract recipe data: {str(e)}")


def enhance_recipe_data(recipe_data: dict) -> dict:
    """Optionally enhance a recipe with LLM-generated nutrition, substitutions, and related recipes.

    This uses a MUCH smaller prompt than full extraction.
    If the LLM call fails (e.g. quota exhausted), returns the recipe unchanged.
    """
    try:
        title = recipe_data.get("title", "Unknown")
        ingredients_list = [ing.get("item", "") for ing in recipe_data.get("ingredients", [])]
        ingredients_str = ", ".join(ingredients_list[:20])  # Limit to 20 ingredients

        prompt = ChatPromptTemplate.from_template(ENHANCE_RECIPE_PROMPT)

        def chain_factory(model_name):
            return prompt | _create_llm(model_name)

        response_text = _invoke_with_retry(
            chain_factory, {"title": title, "ingredients": ingredients_str}
        )
        enhancements = _parse_llm_json(response_text)

        # Merge enhancements into recipe data
        if "nutrition" in enhancements:
            recipe_data["nutrition"] = enhancements["nutrition"]
        if "substitutions" in enhancements:
            recipe_data["substitutions"] = enhancements["substitutions"]
        if "related_recipes" in enhancements:
            validated = []
            for r in enhancements["related_recipes"]:
                if isinstance(r, dict):
                    validated.append({
                        "title": str(r.get("title", "")),
                        "description": str(r.get("description", "")),
                    })
            recipe_data["related_recipes"] = validated

        logger.info(f"Successfully enhanced recipe: {title}")
        return recipe_data

    except Exception as e:
        logger.warning(f"LLM enhancement failed (quota?), using defaults: {e}")
        return recipe_data  # Return recipe as-is without enhancements


def generate_meal_plan(recipes_data: list) -> dict:
    """Generate a combined shopping list from multiple recipes."""
    recipe_titles = [r.get("title", "Unknown") for r in recipes_data]

    try:
        recipes_text = ""
        for i, recipe in enumerate(recipes_data, 1):
            recipes_text += f"\nRecipe {i}: {recipe.get('title', 'Unknown')}\n"
            recipes_text += f"Ingredients: {json.dumps(recipe.get('ingredients', []))}\n"
            recipes_text += f"Shopping List: {json.dumps(recipe.get('shopping_list', {}))}\n"

        prompt = ChatPromptTemplate.from_template(MEAL_PLAN_PROMPT)

        def chain_factory(model_name):
            return prompt | _create_llm(model_name)

        response_text = _invoke_with_retry(chain_factory, {"recipes_text": recipes_text})
        result = _parse_llm_json(response_text)

        combined = result.get("combined_shopping_list", {})
        for cat in ["dairy", "produce", "pantry", "meat", "grains", "spices"]:
            if cat not in combined:
                combined[cat] = []

        return {"recipes": recipe_titles, "combined_shopping_list": combined}

    except Exception as e:
        logger.error(f"Meal plan generation failed: {e}")
        # Fallback: manually merge shopping lists
        combined = {"dairy": [], "produce": [], "pantry": [], "meat": [], "grains": [], "spices": []}
        for recipe in recipes_data:
            sl = recipe.get("shopping_list", {})
            if isinstance(sl, dict):
                for cat in combined:
                    for item in sl.get(cat, []):
                        if item and item not in combined[cat]:
                            combined[cat].append(item)
        return {"recipes": recipe_titles, "combined_shopping_list": combined}
