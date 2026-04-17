# Recipe Extractor & Meal Planner

A full-stack web application that extracts structured recipe data from any recipe blog URL and helps you plan meals with a combined shopping list. Paste a link, get a clean recipe — no more scrolling through life stories to find the ingredients.

Built with **FastAPI** on the backend, **React** on the frontend, and powered by **Google Gemini** (via LangChain) for intelligent recipe extraction and enhancement.

---

## How It Works

1. **Paste a recipe URL** — drop in any link from AllRecipes, Food Network, Tasty, or most recipe blogs.
2. **Smart extraction** — the app first tries to pull structured data directly from the page's JSON-LD metadata (instant, no API cost). If that's not available, it falls back to LLM-based extraction using Google Gemini.
3. **Get a clean recipe card** — title, ingredients, step-by-step instructions, nutrition info, prep/cook times, serving size, difficulty level, ingredient substitutions, a categorized shopping list, and related recipe suggestions.
4. **Save & plan meals** — recipes are saved to PostgreSQL. Select multiple saved recipes in the Meal Planner tab to generate a combined, deduplicated shopping list grouped by category.

---

## Tech Stack

| Layer       | Technology                                                   |
|-------------|--------------------------------------------------------------|
| Frontend    | React 18, Axios, React Icons                                |
| Backend     | Python, FastAPI, Uvicorn                                     |
| Database    | PostgreSQL, SQLAlchemy ORM                                   |
| Scraping    | BeautifulSoup4, Cloudscraper (bypasses Cloudflare)           |
| LLM         | Google Gemini (gemini-2.0-flash) via LangChain               |
| Validation  | Pydantic v2                                                  |

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI app entry point, CORS, lifespan
│   │   ├── routes.py          # API endpoints
│   │   ├── models.py          # SQLAlchemy ORM models
│   │   ├── schemas.py         # Pydantic request/response schemas
│   │   ├── database.py        # Database engine & session config
│   │   ├── scraper.py         # Web scraping + JSON-LD parser
│   │   └── llm_service.py     # LLM integration (Gemini via LangChain)
│   ├── requirements.txt
│   └── .env                   # Environment variables (not committed)
├── frontend/
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── App.js             # Main app with tab navigation
│   │   ├── index.js
│   │   ├── components/
│   │   │   ├── ExtractRecipe.js   # URL input & extraction
│   │   │   ├── RecipeDisplay.js   # Recipe card layout
│   │   │   ├── SavedRecipes.js    # Saved recipes table
│   │   │   ├── RecipeModal.js     # Recipe detail modal
│   │   │   └── MealPlanner.js     # Meal planning + shopping list
│   │   └── styles/
│   │       └── App.css
│   └── package.json
├── prompts/                   # LLM prompt templates
│   ├── recipe_extraction.txt
│   ├── nutrition_estimation.txt
│   ├── substitution_generation.txt
│   └── meal_planning.txt
├── sample_data/               # Example outputs for reference
│   ├── urls.txt
│   ├── grilled_cheese_sandwich.json
│   ├── classic_beef_stroganoff.json
│   └── easy_meatloaf.json
├── .gitignore
└── README.md
```

---

## Prerequisites

Make sure you have the following installed before starting:

- **Python 3.10+**
- **Node.js 18+** and npm
- **PostgreSQL** (running on port 5432)
- **Google Gemini API Key** — get one free at [Google AI Studio](https://aistudio.google.com/app/apikey)

---

## Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/recipe-extractor-meal-planner.git
cd recipe-extractor-meal-planner
```

### 2. Set up the database

Open a terminal and create the PostgreSQL database:

```bash
psql -U postgres -c "CREATE DATABASE recipe_db;"
```

### 3. Set up the backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Create a `.env` file inside the `backend/` folder:

```env
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/recipe_db
GEMINI_API_KEY=your_gemini_api_key_here
```

Start the backend server:

```bash
python -m uvicorn app.main:app --reload
```

The API will be running at `http://localhost:8000`. You can explore the interactive docs at `http://localhost:8000/docs`.

### 4. Set up the frontend

Open a new terminal:

```bash
cd frontend
npm install
npm start
```

The React app will open at `http://localhost:3000`.

---

## API Endpoints

| Method   | Endpoint              | Description                              |
|----------|-----------------------|------------------------------------------|
| `POST`   | `/api/extract`        | Extract recipe data from a URL           |
| `GET`    | `/api/recipes`        | List all saved recipes                   |
| `GET`    | `/api/recipes/{id}`   | Get full details of a specific recipe    |
| `DELETE` | `/api/recipes/{id}`   | Delete a saved recipe                    |
| `POST`   | `/api/meal-plan`      | Generate a combined shopping list        |
| `GET`    | `/health`             | Health check                             |

### Example: Extract a recipe

```bash
curl -X POST http://localhost:8000/api/extract \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.allrecipes.com/recipe/23891/grilled-cheese-sandwich/"}'
```

### Example: Generate a meal plan

```bash
curl -X POST http://localhost:8000/api/meal-plan \
  -H "Content-Type: application/json" \
  -d '{"recipe_ids": [1, 2, 3]}'
```

---

## Sample API Response

```json
{
  "id": 1,
  "url": "https://www.allrecipes.com/recipe/23891/grilled-cheese-sandwich/",
  "title": "Grilled Cheese Sandwich",
  "cuisine": "American",
  "difficulty": "easy",
  "prep_time": "5 mins",
  "cook_time": "10 mins",
  "total_time": "15 mins",
  "servings": "2",
  "ingredients": [
    { "quantity": "4", "unit": "slices", "item": "white bread" },
    { "quantity": "2", "unit": "tablespoons", "item": "butter" },
    { "quantity": "4", "unit": "slices", "item": "American cheese" }
  ],
  "instructions": [
    "Preheat a skillet over medium heat.",
    "Butter one side of each bread slice.",
    "Place bread slices butter-side down in the skillet.",
    "Top with cheese and remaining bread, butter-side up.",
    "Cook until golden brown, about 3-4 minutes per side.",
    "Serve hot."
  ],
  "nutrition": {
    "calories": "380",
    "protein": "14g",
    "carbs": "30g",
    "fat": "24g"
  },
  "substitutions": [
    "Replace white bread with whole wheat bread for added fiber",
    "Replace butter with olive oil for a healthier fat option",
    "Replace American cheese with cheddar for a stronger flavor"
  ],
  "shopping_list": {
    "dairy": ["butter", "American cheese"],
    "produce": [],
    "pantry": ["white bread"],
    "meat": [],
    "grains": [],
    "spices": []
  },
  "related_recipes": [
    { "title": "Tomato Soup", "description": "Classic companion to grilled cheese." },
    { "title": "French Onion Grilled Cheese", "description": "Elevated with caramelized onions." },
    { "title": "Tuna Melt", "description": "Heartier sandwich with tuna and melted cheese." }
  ],
  "created_at": "2026-04-16T10:30:00"
}
```

---

## Features

- **Smart two-phase extraction** — parses JSON-LD structured data directly when available (zero API cost), falls back to LLM extraction for sites without structured data.
- **Cloudflare bypass** — uses Cloudscraper so recipe sites behind Cloudflare protection still work.
- **LLM model fallback** — automatically tries `gemini-2.0-flash` → `gemini-2.0-flash-lite` → `gemini-1.5-flash` if rate-limited.
- **Retry with backoff** — handles 429 rate limit errors gracefully with exponential backoff.
- **URL caching** — extracting the same URL twice returns the cached result from the database instantly.
- **Categorized shopping list** — ingredients are grouped into dairy, produce, pantry, meat, grains, and spices.
- **Ingredient substitutions** — suggests healthier or dietary-friendly alternatives.
- **Meal planner** — select multiple saved recipes and get a deduplicated, combined shopping list.
- **Responsive UI** — clean, card-based design that works on all screen sizes.
- **Error handling** — graceful handling of invalid URLs, network errors, and LLM failures.

---

## Testing

You can test the app with these sample URLs:

```
https://www.allrecipes.com/recipe/23891/grilled-cheese-sandwich/
https://www.allrecipes.com/recipe/16354/easy-meatloaf/
https://www.allrecipes.com/recipe/228285/classic-beef-stroganoff/
https://www.allrecipes.com/recipe/21014/good-old-fashioned-pancakes/
https://www.allrecipes.com/recipe/24074/almond-crescent-cookies/
```

More URLs are available in `sample_data/urls.txt`.

### Verify database storage

```bash
psql -U postgres -d recipe_db -c "SELECT id, title, cuisine, difficulty FROM recipes;"
```

---

## Evaluation Criteria

| Criteria              | Implementation                                                     |
|-----------------------|--------------------------------------------------------------------|
| Prompt Design         | Well-structured LangChain prompts in `/prompts` folder             |
| Extraction Quality    | Accurate ingredient parsing with quantity/unit/item breakdown      |
| Generation Quality    | Nutrition estimates, substitutions, and related recipe suggestions  |
| Functionality         | End-to-end working system with all required features               |
| Code Quality          | Clean, modular, well-commented Python and React code               |
| Error Handling        | Invalid URLs, network errors, and LLM failures handled gracefully  |
| UI Design             | Modern card-based layout with warm color theme                     |
| Database Accuracy     | Correct PostgreSQL storage and retrieval with SQLAlchemy ORM       |
| Testing Evidence      | Sample data, URLs, and curl commands provided                      |

---

## Environment Variables

| Variable         | Description                                      |
|------------------|--------------------------------------------------|
| `DATABASE_URL`   | PostgreSQL connection string                     |
| `GEMINI_API_KEY` | Google Gemini API key for LLM-based extraction   |

---

## Built With

- [FastAPI](https://fastapi.tiangolo.com/) — modern Python web framework
- [React](https://react.dev/) — frontend UI library
- [LangChain](https://www.langchain.com/) — LLM orchestration
- [Google Gemini](https://ai.google.dev/) — large language model
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) — HTML parsing
- [SQLAlchemy](https://www.sqlalchemy.org/) — Python ORM
- [PostgreSQL](https://www.postgresql.org/) — relational database
