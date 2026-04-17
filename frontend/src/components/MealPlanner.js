import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { FiCheck } from 'react-icons/fi';

const API_BASE = 'http://localhost:8000/api';

function MealPlanner({ refreshTrigger }) {
  const [recipes, setRecipes] = useState([]);
  const [selectedRecipes, setSelectedRecipes] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [mealPlan, setMealPlan] = useState(null);
  const [error, setError] = useState('');
  const [generatingPlan, setGeneratingPlan] = useState(false);

  useEffect(() => {
    fetchRecipes();
  }, [refreshTrigger]);

  const fetchRecipes = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await axios.get(`${API_BASE}/recipes`);
      setRecipes(response.data);
      setSelectedRecipes(new Set());
      setMealPlan(null);
    } catch (err) {
      setError('Failed to load recipes. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRecipeToggle = (recipeId) => {
    const newSelected = new Set(selectedRecipes);
    if (newSelected.has(recipeId)) {
      newSelected.delete(recipeId);
    } else {
      newSelected.add(recipeId);
    }
    setSelectedRecipes(newSelected);
    setMealPlan(null);
  };

  const handleGenerateMealPlan = async () => {
    if (selectedRecipes.size < 3 || selectedRecipes.size > 5) {
      setError('Please select 3-5 recipes');
      return;
    }

    setGeneratingPlan(true);
    setError('');

    try {
      const response = await axios.post(`${API_BASE}/meal-plan`, {
        recipe_ids: Array.from(selectedRecipes)
      });
      setMealPlan(response.data);
    } catch (err) {
      setError('Failed to generate meal plan. Please try again.');
      console.error(err);
    } finally {
      setGeneratingPlan(false);
    }
  };

  const renderShoppingList = (shoppingList) => {
    if (!shoppingList) return null;

    return (
      <div className="shopping-list-card card">
        <h3 className="card-title">Combined Shopping List</h3>
        <div className="shopping-categories">
          {Object.entries(shoppingList).map(([category, items]) => {
            if (!items || items.length === 0) return null;

            return (
              <div key={category} className="shopping-category">
                <h4 className="category-title">
                  {category.charAt(0).toUpperCase() + category.slice(1)}
                </h4>
                <ul className="shopping-items">
                  {items.map((item, idx) => (
                    <li key={idx} className="shopping-item">
                      <input
                        type="checkbox"
                        id={`meal-item-${category}-${idx}`}
                      />
                      <label htmlFor={`meal-item-${category}-${idx}`}>{item}</label>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="loading-container">
        <span className="spinner"></span>
        <p>Loading recipes...</p>
      </div>
    );
  }

  if (recipes.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">🍽️</div>
        <h3>No Recipes Available</h3>
        <p>Extract some recipes first to create a meal plan!</p>
      </div>
    );
  }

  return (
    <div className="meal-planner-container">
      {error && (
        <div className="error-alert">
          <p className="error-text">{error}</p>
        </div>
      )}

      <div className="meal-planner-section">
        <h2>Select Recipes for Your Meal Plan</h2>
        <p className="section-subtitle">Choose 3-5 recipes to generate a combined shopping list</p>

        <div className="recipes-selection-grid">
          {recipes.map((recipe) => (
            <div
              key={recipe.id}
              className={`recipe-selection-card ${selectedRecipes.has(recipe.id) ? 'selected' : ''}`}
              onClick={() => handleRecipeToggle(recipe.id)}
            >
              <div className="selection-checkbox">
                {selectedRecipes.has(recipe.id) && <FiCheck size={20} />}
              </div>
              <h4>{recipe.title}</h4>
              <div className="recipe-info-small">
                <span className="cuisine">{recipe.cuisine || 'General'}</span>
                <span className={`difficulty-badge difficulty-${recipe.difficulty?.toLowerCase() || 'unknown'}`}>
                  {recipe.difficulty || 'Unknown'}
                </span>
              </div>
            </div>
          ))}
        </div>

        <div className="meal-planner-actions">
          <div className="selection-count">
            {selectedRecipes.size} recipe{selectedRecipes.size !== 1 ? 's' : ''} selected
          </div>
          <button
            onClick={handleGenerateMealPlan}
            disabled={selectedRecipes.size < 3 || selectedRecipes.size > 5 || generatingPlan}
            className="generate-button"
          >
            {generatingPlan ? (
              <>
                <span className="spinner"></span>
                Generating...
              </>
            ) : (
              'Generate Meal Plan'
            )}
          </button>
        </div>
      </div>

      {mealPlan && (
        <div className="meal-plan-results">
          <h2>Your Meal Plan</h2>

          {mealPlan.recipes && mealPlan.recipes.length > 0 && (
            <div className="meal-plan-card card">
              <h3 className="card-title">Selected Recipes</h3>
              <ul className="plan-recipe-list">
                {mealPlan.recipes.map((name, idx) => (
                  <li key={idx}>{name}</li>
                ))}
              </ul>
            </div>
          )}

          {renderShoppingList(mealPlan.combined_shopping_list)}
        </div>
      )}
    </div>
  );
}

export default MealPlanner;
