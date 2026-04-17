# Recipe Extractor & Meal Planner - React Frontend

A complete, professional React frontend for the Recipe Extractor & Meal Planner application.

## Project Structure

```
frontend/
├── package.json           # Dependencies and scripts
├── public/
│   └── index.html        # Main HTML entry point
└── src/
    ├── index.js          # React entry point
    ├── App.js            # Main app component with tab navigation
    ├── components/
    │   ├── ExtractRecipe.js      # Recipe extraction form
    │   ├── SavedRecipes.js       # Saved recipes table view
    │   ├── RecipeDisplay.js      # Recipe detail display component
    │   ├── RecipeModal.js        # Modal for viewing full recipes
    │   └── MealPlanner.js        # Meal planning and selection
    └── styles/
        └── App.css       # Complete professional styling

```

## Features

### 1. Extract Recipe Tab
- URL input form for recipe extraction
- Loading spinner during extraction
- Error handling and display
- Displays extracted recipe on success
- Automatically switches to Saved Recipes tab after extraction

### 2. Saved Recipes Tab
- Table view of all extracted recipes
- Columns: Title, Cuisine, Difficulty, Date Extracted
- View button to open recipe details in modal
- Delete button with confirmation dialog
- Empty state when no recipes exist
- Formatted date display

### 3. Recipe Display Component
- Summary card with recipe metadata (cuisine, difficulty)
- Timing information (prep, cook, total time, servings)
- Ingredients table with quantity, unit, and item
- Step-by-step instructions
- Nutrition information with visual progress bars
- Ingredient substitutions
- Shopping list organized by category (dairy, produce, pantry, meat, grains, spices)
- Related recipes suggestions

### 4. Meal Planner Tab
- Grid of selectable recipe cards
- Multi-select functionality (3-5 recipes required)
- Selection counter
- Generate Meal Plan button
- Combined shopping list from selected recipes
- Meal plan display
- Notes section

### 5. Modal System
- Clean overlay design
- Close button and click-outside-to-close
- Displays full recipe details
- Smooth animations (fade-in, slide-up)
- Delete confirmation dialog

## Styling

### Design System
- **Primary Color**: #FF6B35 (warm orange)
- **Primary Dark**: #E85A2A
- **Background**: #F5F6FA (light gray)
- **Text**: #2D3436 (dark)
- **Accent**: Success (#00B894), Error (#D63031), Warning (#FDCB6E)

### Features
- Gradient header with icon animation
- Card-based layouts with hover effects
- CSS Grid and Flexbox responsive layouts
- Smooth transitions and animations
- Loading spinners
- Professional typography
- Mobile-responsive design (3 breakpoints: 768px, 480px)
- Styled tables with hover states
- Custom checkboxes and difficulty badges
- Nutrition progress bars

## Installation

```bash
cd frontend
npm install
```

## Running the App

```bash
npm start
```

The app will open at `http://localhost:3000`

## API Integration

The frontend connects to a FastAPI backend at `http://localhost:8000/api` with the following endpoints:

- `POST /extract` - Extract recipe from URL
- `GET /recipes` - Get list of all recipes
- `GET /recipes/{id}` - Get full recipe details
- `DELETE /recipes/{id}` - Delete a recipe
- `POST /meal-plan` - Generate meal plan from selected recipes

## State Management

Uses React hooks (useState, useEffect) for:
- Tab navigation
- Form input handling
- API data fetching
- Modal visibility
- Recipe selection
- Delete confirmation dialogs

## Component Communication

- Parent App component manages tab state and refresh triggers
- Callbacks for recipe extraction (switches tab)
- Prop-based state updates for recipe operations
- Modal receives recipe ID and fetches full details

## Responsive Breakpoints

- Desktop: Full layout with all features
- Tablet (768px): Adjusted grid columns, stacked actions
- Mobile (480px): Single column layouts, compact headers, hidden details

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

## Dependencies

- **react**: ^18.2.0 - UI library
- **react-dom**: ^18.2.0 - DOM rendering
- **react-scripts**: 5.0.1 - Build and dev tools
- **axios**: ^1.6.0 - HTTP client
- **react-icons**: ^4.11.0 - Icon library (Feather icons)
