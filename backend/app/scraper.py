"""Web scraping module using BeautifulSoup + cloudscraper to bypass Cloudflare."""
from __future__ import annotations
import json
import re
import time
import logging
from urllib.parse import urlparse
from typing import Optional

import cloudscraper
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def clean_url(url: str) -> str:
    """Clean and normalize a URL — remove stray spaces, whitespace, etc."""
    url = re.sub(r'\s+', '', url.strip())
    # Remove trailing slash inconsistencies for caching
    return url


def _create_scraper():
    """Create a cloudscraper instance that bypasses Cloudflare protection."""
    scraper = cloudscraper.create_scraper(
        browser={
            "browser": "chrome",
            "platform": "windows",
            "desktop": True,
        }
    )
    return scraper


def _fetch_page(url: str) -> str:
    """Fetch a page using cloudscraper (handles Cloudflare 403s)."""
    scraper = _create_scraper()

    # Attempt to fetch the actual URL
    response = scraper.get(url, timeout=30)

    if response.status_code == 403:
        # Retry once after a short delay
        logger.warning(f"Got 403 on first try for {url}, retrying...")
        time.sleep(2)
        response = scraper.get(url, timeout=30)

    response.raise_for_status()

    if len(response.text) < 200:
        raise Exception("Page returned very little content — may be blocked or empty")

    return response.text


def _clean_html(html: str) -> str:
    """Parse HTML and return cleaned text content."""
    # First, extract JSON-LD structured data (many recipe sites embed this)
    # This is the BEST source of recipe info when available
    json_ld_text = ""
    ld_soup = BeautifulSoup(html, "html.parser")
    for script_tag in ld_soup.find_all("script", {"type": "application/ld+json"}):
        if script_tag.string:
            json_ld_text += "\n" + script_tag.string

    # Now clean the page for visible text
    soup = BeautifulSoup(html, "html.parser")

    # Remove unwanted elements
    for tag in soup.find_all([
        "script", "style", "nav", "footer", "header",
        "aside", "iframe", "noscript", "svg", "form",
    ]):
        tag.decompose()

    # Get visible text content
    text = soup.get_text(separator="\n", strip=True)

    # Clean up excessive whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned_text = "\n".join(lines)

    # Prepend JSON-LD data if found (the LLM can use this directly)
    if json_ld_text.strip():
        cleaned_text = (
            "STRUCTURED DATA (JSON-LD):\n"
            + json_ld_text.strip()
            + "\n\nPAGE TEXT:\n"
            + cleaned_text
        )

    # Limit text length to avoid LLM token limits
    if len(cleaned_text) > 10000:
        cleaned_text = cleaned_text[:10000]

    return cleaned_text


def scrape_recipe_page(url: str) -> str:
    """Scrape a recipe page and return cleaned text content."""
    url = clean_url(url)
    try:
        html = _fetch_page(url)
        cleaned = _clean_html(html)
        logger.info(f"Successfully scraped {url} ({len(cleaned)} chars)")
        return cleaned
    except Exception as e:
        logger.error(f"Failed to scrape {url}: {e}")
        raise Exception(f"Failed to scrape URL: {str(e)}")


def get_raw_html(url: str) -> str:
    """Get the raw HTML content of a page."""
    url = clean_url(url)
    try:
        return _fetch_page(url)
    except Exception as e:
        logger.error(f"Failed to fetch raw HTML from {url}: {e}")
        return ""


def scrape_recipe_with_html(url: str) -> tuple:
    """Scrape page and return both cleaned text and raw HTML."""
    url = clean_url(url)
    try:
        raw_html = _fetch_page(url)
    except Exception as e:
        logger.error(f"Failed to scrape {url}: {e}")
        raise Exception(f"Failed to scrape URL: {str(e)}")

    cleaned_text = _clean_html(raw_html)
    return cleaned_text, raw_html


# ---------------------------------------------------------------------------
# JSON-LD direct recipe parser — extracts structured data WITHOUT calling LLM
# ---------------------------------------------------------------------------

def _extract_json_ld_objects(html: str) -> list:
    """Extract all JSON-LD objects from script tags."""
    soup = BeautifulSoup(html, "html.parser")
    objects = []
    for tag in soup.find_all("script", {"type": "application/ld+json"}):
        if tag.string:
            try:
                data = json.loads(tag.string)
                if isinstance(data, list):
                    objects.extend(data)
                else:
                    objects.append(data)
            except json.JSONDecodeError:
                continue
    return objects


def _find_recipe_object(ld_objects: list) -> dict | None:
    """Find the Recipe schema object from JSON-LD data."""
    for obj in ld_objects:
        # Direct Recipe type
        obj_type = obj.get("@type", "")
        if isinstance(obj_type, list):
            if "Recipe" in obj_type:
                return obj
        elif obj_type == "Recipe":
            return obj
        # Check inside @graph arrays
        if "@graph" in obj:
            for item in obj["@graph"]:
                item_type = item.get("@type", "")
                if isinstance(item_type, list):
                    if "Recipe" in item_type:
                        return item
                elif item_type == "Recipe":
                    return item
    return None


def _parse_iso_duration(duration: str) -> str:
    """Convert ISO 8601 duration (PT30M, PT1H15M) to human-readable string."""
    if not duration or not isinstance(duration, str):
        return "N/A"
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
    if not match:
        return duration  # Return as-is if not ISO format
    hours, minutes, seconds = match.groups()
    parts = []
    if hours:
        parts.append(f"{hours} hr{'s' if int(hours) > 1 else ''}")
    if minutes:
        parts.append(f"{minutes} mins")
    if seconds:
        parts.append(f"{seconds} secs")
    return " ".join(parts) if parts else "N/A"


def _parse_ingredient(item) -> dict:
    """Parse a single ingredient entry into {quantity, unit, item}."""
    if isinstance(item, dict):
        return {
            "quantity": str(item.get("quantity", "")),
            "unit": str(item.get("unit", "")),
            "item": str(item.get("name", item.get("item", ""))),
        }
    # Plain string ingredient — do a simple parse
    text = str(item).strip()
    # Try to split "1 cup flour" style strings
    m = re.match(r'^([\d½¼¾⅓⅔⅛/.]+(?:\s*-\s*[\d½¼¾⅓⅔⅛/.]+)?)\s+(\w+(?:\.\s*)?)\s+(.+)$', text)
    if m:
        return {"quantity": m.group(1), "unit": m.group(2), "item": m.group(3)}
    # Try "1 item" (no unit)
    m2 = re.match(r'^([\d½¼¾⅓⅔⅛/.]+(?:\s*-\s*[\d½¼¾⅓⅔⅛/.]+)?)\s+(.+)$', text)
    if m2:
        return {"quantity": m2.group(1), "unit": "", "item": m2.group(2)}
    return {"quantity": "", "unit": "", "item": text}


def _parse_instructions(instructions) -> list:
    """Parse recipe instructions from JSON-LD format."""
    if not instructions:
        return []
    result = []
    for step in instructions:
        if isinstance(step, str):
            result.append(step)
        elif isinstance(step, dict):
            if step.get("@type") == "HowToSection":
                for sub in step.get("itemListElement", []):
                    if isinstance(sub, dict):
                        result.append(sub.get("text", str(sub)))
                    else:
                        result.append(str(sub))
            else:
                result.append(step.get("text", str(step)))
    return result


def _categorize_ingredients(ingredients: list) -> dict:
    """Categorize ingredients into shopping list groups."""
    categories = {
        "dairy": [], "produce": [], "pantry": [], "meat": [], "grains": [], "spices": []
    }
    dairy_kw = {"milk", "cream", "cheese", "butter", "yogurt", "sour cream", "egg", "eggs", "whipping cream", "half-and-half", "cheddar", "mozzarella", "parmesan", "ricotta"}
    meat_kw = {"chicken", "beef", "pork", "turkey", "lamb", "bacon", "sausage", "ham", "steak", "ground beef", "ground turkey", "shrimp", "fish", "salmon", "tuna"}
    grain_kw = {"flour", "bread", "pasta", "rice", "noodle", "oat", "tortilla", "crumb", "breadcrumb", "bun", "roll", "cornmeal", "quinoa", "couscous"}
    spice_kw = {"salt", "pepper", "cumin", "paprika", "oregano", "basil", "thyme", "rosemary", "cinnamon", "nutmeg", "garlic powder", "onion powder", "chili", "cayenne", "turmeric", "coriander", "parsley", "bay leaf", "clove"}
    produce_kw = {"onion", "garlic", "tomato", "potato", "carrot", "celery", "lettuce", "spinach", "broccoli", "pepper", "mushroom", "lemon", "lime", "avocado", "corn", "bean", "pea", "zucchini", "cucumber", "apple", "banana", "berry", "orange"}

    for ing in ingredients:
        item_lower = ing.get("item", "").lower()
        placed = False
        for kw in dairy_kw:
            if kw in item_lower:
                categories["dairy"].append(ing["item"])
                placed = True
                break
        if not placed:
            for kw in meat_kw:
                if kw in item_lower:
                    categories["meat"].append(ing["item"])
                    placed = True
                    break
        if not placed:
            for kw in grain_kw:
                if kw in item_lower:
                    categories["grains"].append(ing["item"])
                    placed = True
                    break
        if not placed:
            for kw in spice_kw:
                if kw in item_lower:
                    categories["spices"].append(ing["item"])
                    placed = True
                    break
        if not placed:
            for kw in produce_kw:
                if kw in item_lower:
                    categories["produce"].append(ing["item"])
                    placed = True
                    break
        if not placed:
            categories["pantry"].append(ing["item"])

    return categories


def parse_recipe_from_json_ld(html: str) -> dict | None:
    """Parse structured recipe data directly from JSON-LD in the HTML.

    Returns a full recipe dict if JSON-LD Recipe data is found, else None.
    This avoids calling the LLM entirely for basic recipe extraction.
    """
    ld_objects = _extract_json_ld_objects(html)
    recipe_obj = _find_recipe_object(ld_objects)
    if not recipe_obj:
        return None

    logger.info("Found JSON-LD Recipe data — extracting directly without LLM")

    # Parse ingredients
    raw_ingredients = recipe_obj.get("recipeIngredient", [])
    ingredients = [_parse_ingredient(i) for i in raw_ingredients]

    # Parse instructions
    raw_instructions = recipe_obj.get("recipeInstructions", [])
    instructions = _parse_instructions(raw_instructions)

    # Parse times
    prep_time = _parse_iso_duration(recipe_obj.get("prepTime", ""))
    cook_time = _parse_iso_duration(recipe_obj.get("cookTime", ""))
    total_time = _parse_iso_duration(recipe_obj.get("totalTime", ""))

    # Parse servings
    servings = recipe_obj.get("recipeYield", "N/A")
    if isinstance(servings, list):
        servings = servings[0] if servings else "N/A"
    servings = str(servings)

    # Parse nutrition if available
    nutrition_obj = recipe_obj.get("nutrition", {})
    nutrition = {
        "calories": str(nutrition_obj.get("calories", "N/A")).replace(" calories", ""),
        "protein": str(nutrition_obj.get("proteinContent", "N/A")),
        "carbs": str(nutrition_obj.get("carbohydrateContent", "N/A")),
        "fat": str(nutrition_obj.get("fatContent", "N/A")),
    }

    # Categorize into shopping list
    shopping_list = _categorize_ingredients(ingredients)

    # Cuisine and difficulty
    cuisine = recipe_obj.get("recipeCuisine", "Unknown")
    if isinstance(cuisine, list):
        cuisine = ", ".join(cuisine) if cuisine else "Unknown"

    category = recipe_obj.get("recipeCategory", "")
    if isinstance(category, list):
        category = ", ".join(category)

    # Estimate difficulty from total time
    difficulty = "medium"
    if total_time != "N/A":
        time_match = re.search(r'(\d+)', total_time)
        if time_match:
            mins = int(time_match.group(1))
            if "hr" in total_time:
                difficulty = "hard"
            elif mins <= 20:
                difficulty = "easy"
            elif mins <= 45:
                difficulty = "medium"
            else:
                difficulty = "hard"

    title = recipe_obj.get("name", "Unknown Recipe")

    # Generate basic substitutions (no LLM needed)
    substitutions = _generate_basic_substitutions(ingredients)

    # Generate basic related recipes (no LLM needed)
    related_recipes = _generate_basic_related(title, cuisine, category)

    return {
        "title": title,
        "cuisine": cuisine if cuisine else "Unknown",
        "difficulty": difficulty,
        "prep_time": prep_time,
        "cook_time": cook_time,
        "total_time": total_time,
        "servings": servings,
        "ingredients": ingredients,
        "instructions": instructions,
        "nutrition": nutrition,
        "substitutions": substitutions,
        "shopping_list": shopping_list,
        "related_recipes": related_recipes,
    }


def _generate_basic_substitutions(ingredients: list) -> list:
    """Generate common ingredient substitutions without LLM."""
    sub_map = {
        "butter": "Replace butter with olive oil or coconut oil for a dairy-free option",
        "cream": "Replace heavy cream with coconut cream for a dairy-free alternative",
        "milk": "Replace milk with almond milk, oat milk, or soy milk for a dairy-free option",
        "egg": "Replace eggs with flax eggs (1 tbsp ground flax + 3 tbsp water per egg) for a vegan option",
        "flour": "Replace all-purpose flour with almond flour or oat flour for a gluten-free option",
        "sugar": "Replace sugar with honey, maple syrup, or stevia for a healthier alternative",
        "sour cream": "Replace sour cream with Greek yogurt for a lighter option",
        "cheese": "Replace cheese with nutritional yeast for a vegan option",
        "bread": "Replace bread with lettuce wraps for a low-carb option",
        "pasta": "Replace pasta with zucchini noodles or spaghetti squash for a low-carb option",
        "rice": "Replace rice with cauliflower rice for a low-carb option",
        "ground beef": "Replace ground beef with ground turkey or plant-based meat for a leaner option",
        "chicken": "Replace chicken with tofu or tempeh for a vegetarian option",
        "bacon": "Replace bacon with turkey bacon or coconut bacon for a healthier option",
        "mayonnaise": "Replace mayonnaise with Greek yogurt or mashed avocado for a healthier option",
        "oil": "Replace vegetable oil with avocado oil or olive oil for a healthier fat",
        "salt": "Replace table salt with sea salt or use herbs and lemon juice for lower sodium",
    }
    subs = []
    for ing in ingredients:
        item_lower = ing.get("item", "").lower()
        for key, sub_text in sub_map.items():
            if key in item_lower and sub_text not in subs:
                subs.append(sub_text)
                if len(subs) >= 3:
                    return subs
    # Fill with generic subs if we don't have 3
    generic = [
        "Use low-sodium broth or stock to reduce sodium content",
        "Add a squeeze of lemon juice to brighten flavors without extra salt",
        "Use fresh herbs instead of dried for more vibrant flavor",
    ]
    for g in generic:
        if len(subs) >= 3:
            break
        if g not in subs:
            subs.append(g)
    return subs[:3]


def _generate_basic_related(title: str, cuisine: str, category: str) -> list:
    """Generate basic related recipe suggestions without LLM."""
    title_lower = title.lower()
    cuisine_lower = (cuisine or "").lower()

    suggestions = []

    # Based on cuisine
    cuisine_recipes = {
        "italian": [
            {"title": "Classic Bruschetta", "description": "A perfect Italian appetizer to complement your meal"},
            {"title": "Caesar Salad", "description": "A light side dish that pairs well with Italian mains"},
            {"title": "Tiramisu", "description": "A classic Italian dessert to finish the meal"},
        ],
        "mexican": [
            {"title": "Fresh Guacamole", "description": "A crowd-pleasing appetizer for any Mexican meal"},
            {"title": "Mexican Rice", "description": "A flavorful side dish that complements any Mexican entrée"},
            {"title": "Churros", "description": "A sweet treat to end your Mexican-themed dinner"},
        ],
        "indian": [
            {"title": "Naan Bread", "description": "Essential Indian flatbread to go with curries"},
            {"title": "Raita", "description": "A cooling yogurt side dish to balance spicy flavors"},
            {"title": "Mango Lassi", "description": "A refreshing Indian yogurt drink"},
        ],
        "american": [
            {"title": "Coleslaw", "description": "A classic American side dish for any main course"},
            {"title": "Cornbread", "description": "A warm, buttery side that complements American comfort food"},
            {"title": "Apple Pie", "description": "A quintessential American dessert"},
        ],
    }

    for key, recipes in cuisine_recipes.items():
        if key in cuisine_lower:
            suggestions = recipes[:3]
            break

    if not suggestions:
        suggestions = [
            {"title": "Garden Salad", "description": "A fresh side salad to balance the meal"},
            {"title": "Garlic Bread", "description": "A warm, savory side that goes with almost anything"},
            {"title": "Fruit Sorbet", "description": "A light dessert to finish the meal"},
        ]

    return suggestions
